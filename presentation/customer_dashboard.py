"""Customer web views: restaurants, menus, cart, checkout and tracking."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from business.errors import ServiceError
from presentation.helpers import current_user, login_required, services

bp = Blueprint("customer", __name__)


@bp.route("/")
def home():
    restaurants = services().restaurants.list_all()
    return render_template("customer/home.html", restaurants=restaurants)


@bp.route("/menu/<int:restaurant_id>")
def menu(restaurant_id):
    restaurant = services().restaurants.get(restaurant_id)
    if not restaurant:
        flash("Restaurant not found.", "error")
        return redirect(url_for("customer.home"))

    query = request.args.get("q", "").strip()
    groups = services().menu.grouped_menu(restaurant_id, query)
    cart = session.get("cart")
    summary = services().carts.summarize(cart)
    return render_template(
        "customer/menu.html",
        restaurant=restaurant,
        groups=groups,
        q=query,
        summary=summary
    )


@bp.route("/cart")
def cart():
    cart_data = session.get("cart")
    summary = services().carts.summarize(cart_data)
    return render_template("customer/cart.html", summary=summary)


@bp.post("/cart/add")
def cart_add():
    item_id = request.form.get("item_id", type=int)
    cart_data = session.get("cart")
    try:
        session["cart"] = services().carts.add(cart_data, item_id, 1)
        session.modified = True
    except ServiceError as err:
        flash(str(err), "error")
    return redirect(request.referrer or url_for("customer.cart"))


@bp.post("/cart/update")
def cart_update():
    item_id = request.form.get("item_id", type=int)
    qty = request.form.get("qty", type=int, default=0)
    cart_data = session.get("cart")
    try:
        session["cart"] = services().carts.set_quantity(cart_data, item_id, qty)
        session.modified = True
    except ServiceError as err:
        flash(str(err), "error")
    return redirect(url_for("customer.cart"))


@bp.post("/cart/clear")
def cart_clear():
    session.pop("cart", None)
    return redirect(url_for("customer.cart"))


@bp.route("/checkout", methods=["GET", "POST"])
@login_required("customer")
def checkout():
    user = current_user()
    cart_data = session.get("cart")
    summary = services().carts.summarize(cart_data)

    if summary.is_empty:
        flash("Your cart is empty.", "warn")
        return redirect(url_for("customer.home"))

    form = {
        "address": request.form.get("address", user.address or ""),
        "phone": request.form.get("phone", user.phone or ""),
        "notes": request.form.get("notes", "")
    }

    if request.method == "POST":
        try:
            order_id = services().orders.place_order(
                user,
                cart_data,
                form["address"],
                form["phone"],
                form["notes"]
            )
            # Remember contact info for next time
            services().auth.remember_contact(user, form["phone"], form["address"])
            session.pop("cart", None)
            flash("Your order has been placed!", "success")
            return redirect(url_for("customer.order_detail", order_id=order_id))
        except ServiceError as err:
            flash(str(err), "error")

    return render_template("customer/checkout.html", summary=summary, form=form)


@bp.route("/orders")
@login_required("customer")
def orders():
    user = current_user()
    user_orders = services().orders.history_for_customer(user)
    return render_template("customer/orders.html", orders=user_orders)


@bp.route("/orders/<int:order_id>")
@login_required("customer")
def order_detail(order_id):
    user = current_user()
    try:
        order = services().orders.get_for_customer(user, order_id)
    except ServiceError:
        flash("Order not found.", "error")
        return redirect(url_for("customer.orders"))
    return render_template("customer/order_detail.html", order=order)


@bp.post("/orders/<int:order_id>/cancel")
@login_required("customer")
def order_cancel(order_id):
    user = current_user()
    try:
        services().orders.change_status(user, order_id, "Cancelled")
        flash(f"Order #{order_id} has been cancelled.", "info")
    except ServiceError as err:
        flash(str(err), "error")
    return redirect(url_for("customer.order_detail", order_id=order_id))
