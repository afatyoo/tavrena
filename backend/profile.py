# API profil akun sendiri
# Dipakai halaman profile.html: melihat data akun, mengubah nama,
# dan mengganti password sendiri.

import re

from flask import Blueprint, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from .db import execute, query, to_json
from .roles import login_required

bp = Blueprint("profile", __name__, url_prefix="/api/profile")


def profil_json(row):
    data = to_json(row)
    data["is_active"] = bool(row["is_active"])
    data["is_verified"] = bool(row["is_verified"])
    return data


def ambil_profil(user_id):
    return query(
        """
        SELECT u.id, u.name, u.email, u.role, u.is_active, u.is_verified, u.created_at,
               (SELECT COUNT(*) FROM tickets t WHERE t.created_by = u.id) AS tiket_dibuat,
               (SELECT COUNT(*) FROM tickets t
                 WHERE t.assigned_to = u.id AND t.status <> 'Complete') AS tiket_ditangani,
               (SELECT COUNT(*) FROM messages m WHERE m.sender_id = u.id) AS jumlah_pesan
        FROM users u WHERE u.id = %s
        """,
        (user_id,), one=True)


def cek_password(password):
    return len(password) >= 8 and re.search(r"[A-Za-z]", password) and re.search(r"\d", password)


@bp.get("")
@login_required
def profil():
    return jsonify(status="success", user=profil_json(ambil_profil(g.user["id"])))


@bp.patch("")
@login_required
def ubah_profil():
    """Hanya nama yang bisa diubah di sini. Email tidak diubah karena terkait
    link konfirmasi dan keunikan per tenant."""
    data = request.get_json(silent=True) or {}
    if "name" not in data:
        return jsonify(status="error", message="Tidak ada data yang diubah"), 400

    nama = (data.get("name") or "").strip()
    if len(nama) < 3:
        return jsonify(status="error", message="Nama minimal 3 karakter"), 400
    if len(nama) > 100:
        return jsonify(status="error", message="Nama maksimal 100 karakter"), 400

    execute("UPDATE users SET name = %s WHERE id = %s", (nama, g.user["id"]))
    return jsonify(
        status="success", message="Nama diperbarui",
        user=profil_json(ambil_profil(g.user["id"])))


@bp.post("/password")
@login_required
def ganti_password():
    data = request.get_json(silent=True) or {}
    lama = data.get("password_lama") or ""
    baru = data.get("password_baru") or ""
    ulangi = data.get("ulangi") or ""

    row = query("SELECT password_hash FROM users WHERE id = %s", (g.user["id"],), one=True)
    if not row or not check_password_hash(row["password_hash"], lama):
        return jsonify(status="error", message="Password lama salah"), 400
    if not cek_password(baru):
        return jsonify(
            status="error",
            message="Password baru minimal 8 karakter, ada huruf dan angka"), 400
    if baru != ulangi:
        return jsonify(status="error", message="Ulangi password tidak sama"), 400
    if baru == lama:
        return jsonify(status="error", message="Password baru sama dengan yang lama"), 400

    execute(
        "UPDATE users SET password_hash = %s WHERE id = %s",
        (generate_password_hash(baru), g.user["id"]))
    return jsonify(status="success", message="Password berhasil diganti")
