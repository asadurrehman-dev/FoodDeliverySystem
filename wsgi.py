"""WSGI entry point for hosting services (PythonAnywhere, gunicorn, waitress, ...)."""
from app import app as application  # noqa: F401
