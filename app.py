"""Food Delivery Management System - application entry point."""
import os
import secrets
from datetime import timedelta
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, session

from business.errors import Forbidden, NotFound, ServiceError
from business.timeutil import to_local
from data_access.database import Database
from models import order as order_model
from presentation import helpers
from presentation.customer_dashboard import bp as customer_bp
from presentation.login import bp as auth_bp
from presentation.restaurant_dashboard import bp as restaurant_bp
from presentation.rider_dashboard import bp as rider_bp


def _load_secret_key(app):
    if os.environ.get("FDMS_SECRET_KEY"):
        return os.environ["FDMS_SECRET_KEY"]
    key_file = Path(app.instance_path) / "secret_key"
    if not key_file.exists():
        key_file.write_text(secrets.token_hex(32))
        try:
            key_file.chmod(0o600)
        except OSError:
            pass
    return key_file.read_text().strip()


def create_app(test_config=None):
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder="presentation/templates",
        static_folder="presentation/static",
    )
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.config.update(
        DATABASE=os.environ.get("FDMS_DATABASE", os.path.join(app.instance_path, "fdms.sqlite3")),
        SITE_NAME=os.environ.get("FDMS_SITE_NAME", "Cafe Orders"),
        CURRENCY=os.environ.get("FDMS_CURRENCY", "Rs"),
        TIMEZONE=os.environ.get("FDMS_TIMEZONE", "Asia/Karachi"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("FDMS_HTTPS") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(days=14),
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = _load_secret_key(app)

    # Create tables on first start (safe to run every time).
    boot_db = Database(app.config["DATABASE"])
    boot_db.init_schema()
    boot_db.close()

    app.teardown_appcontext(helpers.close_db)
    app.before_request(helpers.csrf_protect)

    for bp in (auth_bp, customer_bp, restaurant_bp, rider_bp):
        app.register_blueprint(bp)

    # ---- template helpers ----------------------------------------------
    @app.template_filter("money")
    def money(value):
        value = float(value or 0)
        text = f"{value:,.0f}" if value == int(value) else f"{value:,.2f}"
        return f"{app.config['CURRENCY']} {text}"

    @app.template_filter("localtime")
    def localtime(value):
        return to_local(value, app.config["TIMEZONE"])

    @app.template_filter("slug")
    def slug(value):
        return str(value).lower().replace(" ", "-")

    app.jinja_env.globals.update(
        csrf_token=helpers.csrf_token,
        TRACK_STEPS=order_model.TRACK_STEPS,
        ADMIN_ACTIONS=order_model.ADMIN_ACTIONS,
        ACTIVE_STATUSES=order_model.ACTIVE_STATUSES,
    )

    @app.context_processor
    def inject_globals():
        user = helpers.current_user()
        cart_count = helpers.services().carts.count(session.get("cart")) if (not user or user.role == "customer") else 0
        return {"user": user, "site_name": app.config["SITE_NAME"], "cart_count": cart_count}

    # ---- security headers ----------------------------------------------
    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        return response

    # ---- errors ----------------------------------------------------------
    @app.errorhandler(ServiceError)
    def service_error(error):
        if isinstance(error, NotFound):
            return render_template("error.html", code=404, message=str(error)), 404
        if isinstance(error, Forbidden):
            return render_template("error.html", code=403, message=str(error)), 403
        flash(str(error), "error")
        return redirect(helpers.safe_back("/"))

    @app.errorhandler(400)
    def bad_request(error):
        return render_template("error.html", code=400, message=getattr(error, "description", "Bad request.")), 400

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", code=403, message="You don't have access to this page."), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, message="That page doesn't exist."), 404

    @app.errorhandler(413)
    def too_large(_error):
        return render_template("error.html", code=413, message="That request was too large."), 413

    return app


app = create_app()

if __name__ == "__main__":
    # Reachable from phones on the same Wi-Fi at http://<this-computer-ip>:5000
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
