# Middleware role (issue #14)
# Dekorator untuk membatasi endpoint: harus login, atau harus punya role tertentu.

from functools import wraps

from flask import g, jsonify, session

from .db import query

STAFF_ROLES = ("agent", "manager", "super_admin")
ADMIN_ROLES = ("manager", "super_admin")


def current_user():
    """Ambil user dari session. Dicek ulang ke database supaya akun yang
    dinonaktifkan langsung tidak bisa dipakai."""
    uid = session.get("user_id")
    if not uid:
        return None
    return query(
        "SELECT id, tenant_id, name, email, role FROM users WHERE id=%s AND is_active=1",
        (uid,), one=True)


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            return jsonify(status="error", message="Silakan masuk terlebih dahulu"), 401
        g.user = user
        return view(*args, **kwargs)
    return wrapper


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(*args, **kwargs):
            if g.user["role"] not in roles:
                return jsonify(status="error", message="Kamu tidak punya akses ke fitur ini"), 403
            return view(*args, **kwargs)
        return wrapper
    return decorator
