# API registrasi, login, dan konfirmasi link email (issue #9)

import os
import re
import secrets

from flask import Blueprint, g, jsonify, redirect, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from .db import execute, query
from .mailer import send_verification
from .ratelimit import catat_gagal, cek_batas, hapus_catatan_email
from .roles import login_required

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
DEFAULT_TENANT = 1  # semua pendaftar masuk tenant demo sampai fitur multi tenant dibuat


def public_user(u):
    return {"id": u["id"], "name": u["name"], "email": u["email"], "role": u["role"]}


@bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    # Validasi ulang di server, sama dengan aturan di validator.js
    if len(name) < 3:
        return jsonify(status="error", message="Nama minimal 3 karakter"), 400
    if not EMAIL_RE.match(email):
        return jsonify(status="error", message="Format email tidak valid"), 400
    if len(password) < 8 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return jsonify(status="error", message="Password minimal 8 karakter, ada huruf dan angka"), 400

    if query("SELECT id FROM users WHERE tenant_id=%s AND email=%s", (DEFAULT_TENANT, email), one=True):
        return jsonify(status="error", message="Email sudah terdaftar"), 409

    token = secrets.token_hex(32)
    execute(
        "INSERT INTO users (tenant_id, name, email, password_hash, role, is_verified, verify_token) "
        "VALUES (%s, %s, %s, %s, 'user', 0, %s)",
        (DEFAULT_TENANT, name, email, generate_password_hash(password), token))

    link = f"{os.getenv('APP_URL', request.host_url.rstrip('/'))}/api/auth/verify?token={token}"
    try:
        send_verification(email, name, link)
    except Exception as e:  # akun tetap dibuat, email bisa dikirim ulang nanti
        print(f"[mailer] Gagal kirim ke {email}: {e}", flush=True)

    return jsonify(status="success", message="Akun dibuat. Cek email untuk link konfirmasi."), 201


@bp.get("/verify")
def verify():
    token = request.args.get("token", "")
    user = query("SELECT id FROM users WHERE verify_token=%s", (token,), one=True) if token else None
    if not user:
        return redirect("/index.html?verified=0")
    execute("UPDATE users SET is_verified=1, verify_token=NULL WHERE id=%s", (user["id"],))
    return redirect("/index.html?verified=1")


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    # Di belakang nginx, alamat asli pengunjung ada di X-Forwarded-For
    ip = (request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
          or request.remote_addr or "")

    # Batas diperiksa lebih dulu: percobaan yang sudah kelewat batas ditolak
    # sebelum password diperiksa, termasuk kalau passwordnya kebetulan benar.
    boleh, pesan = cek_batas(email, ip)
    if not boleh:
        return jsonify(status="error", message=pesan), 429

    user = query("SELECT * FROM users WHERE email=%s ORDER BY tenant_id LIMIT 1", (email,), one=True)
    if not user or not check_password_hash(user["password_hash"], password):
        catat_gagal(email, ip)
        return jsonify(status="error", message="Email atau password salah"), 401

    # Password benar: riwayat gagal untuk email ini direset
    hapus_catatan_email(email)
    if not user["is_active"]:
        return jsonify(status="error", message="Akun dinonaktifkan. Hubungi admin."), 403
    if not user["is_verified"]:
        return jsonify(status="error", message="Email belum dikonfirmasi. Klik link di email kamu."), 403

    session.clear()
    session["user_id"] = user["id"]
    return jsonify(status="success", message="Berhasil masuk", user=public_user(user))


@bp.post("/logout")
def logout():
    session.clear()
    return jsonify(status="success", message="Berhasil keluar")


@bp.get("/me")
@login_required
def me():
    return jsonify(status="success", user=public_user(g.user))
