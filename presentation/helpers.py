"""Small web helpers: per-request services, current user, login/role decorator, CSRF."""
import secrets
from functools import wraps
from urllib.parse import urlparse

from flask import abort, current_app, flash, g, redirect, request, session, url_for

from container import ServiceContainer
from data_access.database import Database


def services():
    if "services" not in g:
        g.db = Database(current_app.config["DATABASE"])
        g.services = ServiceContainer(g.db, current_app.config["TIMEZONE"])
    return g.services


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def current_user():
    if "user" not in g:
        user_id = session.get("user_id")
        g.user = services().auth.get_user(user_id) if user_id else None
        if user_id and g.user is None:
            session.clear()  # account was deleted or deactivated
    return g.user


def login_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user()
            if user is None:
                flash("Please log in to continue.", "info")
                target = request.full_path.rstrip("?") if request.method == "GET" else None
                return redirect(url_for("auth.login", next=target))
            if roles and user.role not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapper

    return decorator


def is_safe_redirect(target):
    """Only allow relative, same-site paths (blocks open-redirect tricks)."""
    if not target or not target.startswith("/") or target.startswith("//") or "\\" in target:
        return False
    return not urlparse(target).netloc


def safe_back(default="/"):
    ref = request.referrer
    if ref:
        parsed = urlparse(ref)
        if parsed.netloc == request.host:
            return ref
    return default


# ---- CSRF ------------------------------------------------------------
def csrf_token():
    token = session.get("_csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf"] = token
    return token


def csrf_protect():
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        sent = request.form.get("_csrf") or request.headers.get("X-CSRF-Token") or ""
        expected = session.get("_csrf") or ""
        if not expected or not secrets.compare_digest(sent, expected):
            abort(400, "Your session expired or the form was invalid. Please go back, refresh and try again.")
