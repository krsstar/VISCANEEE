from functools import wraps

from flask import redirect, session, url_for

from .models import Admin


def farmer_login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth", mode="login"))
        return view(*args, **kwargs)

    return wrapped


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)

    return wrapped


def role_required(required_role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            admin_id = session.get("admin_id")
            if not admin_id:
                return redirect(url_for("admin_login"))
            admin = Admin.query.get(admin_id)
            if not admin or admin.role != required_role:
                return redirect(url_for("admin_portal"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def get_current_admin():
    admin_id = session.get("admin_id")
    if not admin_id:
        return None
    return Admin.query.get(admin_id)
