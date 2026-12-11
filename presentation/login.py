"""Registration, login and logout."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from business.errors import ServiceError
from presentation.helpers import current_user, is_safe_redirect, services

bp = Blueprint("auth", __name__)


def _home_for(user):
    return {"admin": "restaurant.orders", "rider": "rider.dashboard"}.get(user.role, "customer.home")


@bp.route("/login", methods=["GET", "POST"])
def login():
    next_url = request.values.get("next", "")
    if current_user():
        return redirect(url_for(_home_for(current_user())))
    if request.method == "POST":
        try:
            user = services().auth.login(request.form.get("email"), request.form.get("password"))
        except ServiceError as error:
            flash(str(error), "error")
        else:
            session.clear()
            session["user_id"] = user.user_id
            session.permanent = True
            if is_safe_redirect(next_url) and user.role == "customer":
                return redirect(next_url)
            return redirect(url_for(_home_for(user)))
    return render_template("auth/login.html", next_url=next_url)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user():
        return redirect(url_for("customer.home"))
    form = {}
    if request.method == "POST":
        form = request.form
        try:
            user = services().auth.register_customer(
                form.get("name"), form.get("email"), form.get("password"), form.get("phone"), form.get("address")
            )
        except ServiceError as error:
            flash(str(error), "error")
        else:
            cart = session.get("cart")  # keep a cart built before registering
            session.clear()
            if cart:
                session["cart"] = cart
            session["user_id"] = user.user_id
            session.permanent = True
            flash(f"Welcome, {user.name}! Your account is ready.", "success")
            next_url = request.form.get("next", "")
            return redirect(next_url if is_safe_redirect(next_url) else url_for("customer.home"))
    return render_template("auth/register.html", form=form, next_url=request.values.get("next", ""))


@bp.post("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("customer.home"))
