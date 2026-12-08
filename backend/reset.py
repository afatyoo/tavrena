# Lupa password mandiri lewat email
# Alur:
#   1. user memasukkan email di lupa-password.html
#   2. server membuat token acak, menyimpan HASH-nya, lalu mengirim link ke email
#   3. user membuka link, mengisi password baru di reset-password.html
#
# Catatan keamanan:
#   - balasan langkah 1 selalu sama, baik email terdaftar maupun tidak, supaya
#     tidak bisa dipakai menebak email mana yang punya akun (user enumeration)
#   - token disimpan sebagai hash SHA-256, berlaku 60 menit, sekali pakai
#   - permintaan baru untuk email yang sama membatalkan token sebelumnya
#   - akun nonaktif tidak bisa direset

import hashlib
import os
import re
import secrets

from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash

from .db import execute, query
from .mailer import kirim_reset_password

bp = Blueprint("reset", __name__, url_prefix="/api/auth")

BERLAKU_MENIT = int(os.getenv("RESET_BERLAKU_MENIT", "60"))
PESAN_UMUM = "Kalau email itu terdaftar, kami sudah mengirim link untuk mengatur ulang password."


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def cek_password(password):
    return len(password) >= 8 and re.search(r"[A-Za-z]", password) and re.search(r"\d", password)


@bp.post("/forgot-password")
def lupa_password():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()

    # Balasan selalu sama, apa pun hasilnya
    if not email or "@" not in email:
        return jsonify(status="error", message="Format email tidak valid"), 400

    user = query(
        "SELECT id, name, email, is_active FROM users WHERE email = %s ORDER BY tenant_id LIMIT 1",
        (email,), one=True)

    if not user or not user["is_active"]:
        return jsonify(status="success", message=PESAN_UMUM)

    # Token baru membatalkan token lama untuk user ini
    execute("UPDATE password_resets SET dipakai = 1 WHERE user_id = %s AND dipakai = 0",
            (user["id"],))
    execute("DELETE FROM password_resets WHERE kedaluwarsa < UTC_TIMESTAMP()")

    token = secrets.token_urlsafe(32)
    execute(
        "INSERT INTO password_resets (user_id, token_hash, kedaluwarsa) "
        "VALUES (%s, %s, UTC_TIMESTAMP() + INTERVAL %s MINUTE)",
        (user["id"], hash_token(token), BERLAKU_MENIT))

    dasar = os.getenv("APP_URL", "").rstrip("/")
    tautan = f"{dasar}/reset-password.html?token={token}"
    try:
        kirim_reset_password(user["email"], user["name"], tautan, BERLAKU_MENIT)
    except Exception as e:  # email gagal tidak boleh membocorkan apa pun
        print(f"[reset] gagal kirim ke {user['email']}: {e}", flush=True)

    return jsonify(status="success", message=PESAN_UMUM)


@bp.get("/reset-password/check")
def cek_token():
    """Dipakai halaman reset untuk memastikan token masih berlaku sebelum
    user mengisi form."""
    token = request.args.get("token", "")
    if not token:
        return jsonify(status="error", message="Token tidak ada"), 400

    row = query(
        "SELECT id, kedaluwarsa FROM password_resets "
        "WHERE token_hash = %s AND dipakai = 0 AND kedaluwarsa >= UTC_TIMESTAMP()",
        (hash_token(token),), one=True)
    if not row:
        return jsonify(
            status="error",
            message="Link sudah kedaluwarsa atau sudah dipakai. Minta link baru."), 400
    return jsonify(status="success", message="Token berlaku")


@bp.post("/reset-password")
def reset_password():
    data = request.get_json(silent=True) or {}
    token = (data.get("token") or "").strip()
    password = data.get("password") or ""
    ulangi = data.get("ulangi") or ""

    if not token:
        return jsonify(status="error", message="Token tidak ada"), 400
    if not cek_password(password):
        return jsonify(
            status="error",
            message="Password minimal 8 karakter, ada huruf dan angka"), 400
    if password != ulangi:
        return jsonify(status="error", message="Ulangi password tidak sama"), 400

    row = query(
        "SELECT id, user_id FROM password_resets "
        "WHERE token_hash = %s AND dipakai = 0 AND kedaluwarsa >= UTC_TIMESTAMP()",
        (hash_token(token),), one=True)
    if not row:
        return jsonify(
            status="error",
            message="Link sudah kedaluwarsa atau sudah dipakai. Minta link baru."), 400

    execute(
        "UPDATE users SET password_hash = %s WHERE id = %s",
        (generate_password_hash(password), row["user_id"]))
    # Token sekali pakai: ditandai terpakai, dan token lain milik user ini
    # juga dibatalkan supaya link lama tidak bisa dipakai lagi.
    execute("UPDATE password_resets SET dipakai = 1 WHERE user_id = %s", (row["user_id"],))

    return jsonify(
        status="success",
        message="Password berhasil diatur ulang. Silakan masuk dengan password baru.")
