"""Custom decorators for role-based access."""
from functools import wraps
from flask import flash, redirect, url_for
from flask_login import current_user


def advisor_required(f):
    """Require current user to be an advisor."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if not current_user.is_advisor:
            flash("Advisor access required.", "danger")
            return redirect(url_for("main.dashboard"))
        return f(*args, **kwargs)
    return decorated


def client_required(f):
    """Require current user to be a client."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if not current_user.is_client:
            flash("Client portal access only.", "danger")
            return redirect(url_for("main.dashboard"))
        return f(*args, **kwargs)
    return decorated
