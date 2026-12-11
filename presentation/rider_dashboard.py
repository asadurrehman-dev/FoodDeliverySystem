"""Delivery Rider web views: active assignments, pickup and delivery completion."""
from flask import Blueprint, flash, redirect, render_template, url_for

from business.errors import ServiceError
from presentation.helpers import current_user, login_required, services

bp = Blueprint("rider", __name__, url_prefix="/rider")


@bp.route("/dashboard")
@login_required("rider")
def dashboard():
    rider = current_user()
    board = services().delivery.dashboard(rider)
    return render_template("rider/dashboard.html", board=board, user=rider)


@bp.post("/accept/<int:order_id>")
@login_required("rider")
def accept(order_id):
    rider = current_user()
    try:
        services().delivery.accept(rider, order_id)
        flash(f"You have accepted delivery for order #{order_id}.", "success")
    except ServiceError as err:
        flash(str(err), "error")
    return redirect(url_for("rider.dashboard"))


@bp.post("/pickup/<int:order_id>")
@login_required("rider")
def pickup(order_id):
    rider = current_user()
    try:
        services().delivery.pick_up(rider, order_id)
        flash(f"Order #{order_id} is now out for delivery.", "info")
    except ServiceError as err:
        flash(str(err), "error")
    return redirect(url_for("rider.dashboard"))


@bp.post("/deliver/<int:order_id>")
@login_required("rider")
def deliver(order_id):
    rider = current_user()
    try:
        services().delivery.mark_delivered(rider, order_id)
        flash(f"Order #{order_id} marked as delivered and payment collected!", "success")
    except ServiceError as err:
        flash(str(err), "error")
    return redirect(url_for("rider.dashboard"))
