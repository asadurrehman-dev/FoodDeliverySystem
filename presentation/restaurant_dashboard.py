"""Restaurant Admin web views: orders board, menu management, riders and settings."""
from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from business.errors import ServiceError
from presentation.helpers import current_user, login_required, services

bp = Blueprint("restaurant", __name__, url_prefix="/restaurant")


@bp.route("/orders")
@login_required("admin")
def orders():
    admin = current_user()
    tab = request.args.get("tab", "active")
    restaurant = services().restaurants.get(admin.restaurant_id)
    order_list = services().orders.board_for_admin(admin, tab=tab)
    stats = services().orders.stats_for_admin(admin)
    live_info = services().orders.live_version(admin)
    return render_template(
        "admin/dashboard.html",
        restaurant=restaurant,
        orders=order_list,
        stats=stats,
        tab=tab,
        live=live_info
    )


@bp.route("/live")
@login_required("admin")
def live():
    admin = current_user()
    return jsonify(services().orders.live_version(admin))


@bp.post("/toggle-open")
@login_required("admin")
def toggle_open():
    admin = current_user()
    restaurant = services().restaurants.get(admin.restaurant_id)
    if restaurant:
        services().restaurants.set_open(admin, not restaurant.is_open)
        status_str = "open" if not restaurant.is_open else "closed"
        flash(f"Restaurant is now {status_str}.", "info")
    return redirect(url_for("restaurant.orders"))


@bp.post("/orders/<int:order_id>/status")
@login_required("admin")
def order_status(order_id):
    admin = current_user()
    new_status = request.form.get("status")
    try:
        services().orders.change_status(admin, order_id, new_status)
        flash(f"Order #{order_id} marked as '{new_status}'.", "success")
    except ServiceError as err:
        flash(str(err), "error")
    return redirect(url_for("restaurant.orders"))


@bp.route("/menu", methods=["GET", "POST"])
@login_required("admin")
def menu():
    admin = current_user()
    form = {}
    if request.method == "POST":
        form = request.form
        try:
            services().menu.add_item(
                admin,
                form.get("name"),
                form.get("description", ""),
                form.get("category", "General"),
                form.get("price")
            )
            flash(f"Added '{form.get('name')}' to menu.", "success")
            return redirect(url_for("restaurant.menu"))
        except ServiceError as err:
            flash(str(err), "error")

    groups = services().menu.grouped_menu(admin.restaurant_id)
    return render_template("admin/menu.html", groups=groups, form=form)


@bp.post("/menu/<int:item_id>/toggle")
@login_required("admin")
def menu_toggle(item_id):
    admin = current_user()
    item = services().menu.menu.get(item_id)
    if item:
        services().menu.set_available(admin, item_id, not item.available)
    return redirect(url_for("restaurant.menu"))


@bp.route("/menu/<int:item_id>/edit", methods=["GET", "POST"])
@login_required("admin")
def menu_edit(item_id):
    admin = current_user()
    item = services().menu.menu.get(item_id)
    if not item or item.restaurant_id != admin.restaurant_id:
        flash("Item not found.", "error")
        return redirect(url_for("restaurant.menu"))

    if request.method == "POST":
        try:
            services().menu.update_item(
                admin,
                item_id,
                request.form.get("name"),
                request.form.get("description", ""),
                request.form.get("category", "General"),
                request.form.get("price")
            )
            flash(f"Updated '{item.name}'.", "success")
            return redirect(url_for("restaurant.menu"))
        except ServiceError as err:
            flash(str(err), "error")

    return render_template("admin/menu_edit.html", item=item)


@bp.post("/menu/<int:item_id>/delete")
@login_required("admin")
def menu_delete(item_id):
    admin = current_user()
    try:
        services().menu.delete_item(admin, item_id)
        flash("Item removed from menu.", "info")
    except ServiceError as err:
        flash(str(err), "error")
    return redirect(url_for("restaurant.menu"))


@bp.route("/riders", methods=["GET", "POST"])
@login_required("admin")
def riders():
    form = {}
    if request.method == "POST":
        form = request.form
        try:
            services().auth.create_rider(
                form.get("name"),
                form.get("email"),
                form.get("password"),
                form.get("phone", "")
            )
            flash("Rider account created.", "success")
            return redirect(url_for("restaurant.riders"))
        except ServiceError as err:
            flash(str(err), "error")

    rider_list = services().auth.list_riders()
    return render_template("admin/riders.html", riders=rider_list, form=form)


@bp.post("/riders/<int:rider_id>/toggle")
@login_required("admin")
def rider_toggle(rider_id):
    rider = services().users_repo.get(rider_id)
    if rider:
        services().auth.set_rider_active(rider_id, not rider.is_active)
        flash(f"Rider status updated.", "info")
    return redirect(url_for("restaurant.riders"))


@bp.route("/settings", methods=["GET", "POST"])
@login_required("admin")
def settings():
    admin = current_user()
    restaurant = services().restaurants.get(admin.restaurant_id)

    if request.method == "POST":
        try:
            services().restaurants.update_settings(
                admin,
                request.form.get("name"),
                request.form.get("address", ""),
                request.form.get("phone", ""),
                request.form.get("delivery_fee", "0"),
                request.form.get("min_order", "0")
            )
            flash("Restaurant settings saved.", "success")
            return redirect(url_for("restaurant.settings"))
        except ServiceError as err:
            flash(str(err), "error")

    return render_template("admin/settings.html", restaurant=restaurant)
