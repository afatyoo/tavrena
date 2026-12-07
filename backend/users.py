# API kelola user dan role
# Super admin boleh mengelola semua user di tenant-nya. Manager hanya boleh
# melihat daftar agent beserta beban tiketnya (sesuai tabel hak akses di README).

import re

from flask import Blueprint, g, jsonify, request
from werkzeug.security import generate_password_hash

from .db import execute, query, to_json
from .roles import login_required

bp = Blueprint("users", __name__, url_prefix="/api/users")

ROLES = ("super_admin", "manager", "agent", "user")
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

SELECT_USER = """
SELECT u.id, u.name, u.email, u.role, u.is_active, u.is_verified, u.created_at,
       (SELECT COUNT(*) FROM tickets t WHERE t.created_by = u.id) AS tiket_dibuat,
       (SELECT COUNT(*) FROM tickets t
         WHERE t.assigned_to = u.id AND t.status <> 'Complete') AS tiket_ditangani
FROM users u
"""


def user_json(row):
    data = to_json(row)
    data["is_active"] = bool(row["is_active"])
    data["is_verified"] = bool(row["is_verified"])
    return data


def cek_password(password):
    return len(password) >= 8 and re.search(r"[A-Za-z]", password) and re.search(r"\d", password)


def ambil_user(user_id, tenant_id):
    return query(
        SELECT_USER + " WHERE u.tenant_id = %s AND u.id = %s",
        (tenant_id, user_id), one=True)


def jumlah_super_admin_aktif(tenant_id):
    row = query(
        "SELECT COUNT(*) AS jumlah FROM users "
        "WHERE tenant_id = %s AND role = 'super_admin' AND is_active = 1",
        (tenant_id,), one=True)
    return row["jumlah"]


@bp.get("")
@login_required
def daftar_user():
    user = g.user
    if user["role"] not in ("super_admin", "manager"):
        return jsonify(status="error", message="Kamu tidak punya akses ke daftar user"), 403

    where = ["u.tenant_id = %s"]
    params = [user["tenant_id"]]

    # Manager hanya melihat tim agent
    if user["role"] == "manager":
        where.append("u.role = 'agent'")

    role = request.args.get("role")
    if role:
        if role not in ROLES:
            return jsonify(status="error", message="Role tidak dikenal"), 400
        where.append("u.role = %s")
        params.append(role)

    kata_kunci = (request.args.get("q") or "").strip()
    if kata_kunci:
        pola = "%" + kata_kunci.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        where.append("(u.name LIKE %s OR u.email LIKE %s)")
        params.extend([pola, pola])

    if request.args.get("active") in ("0", "1"):
        where.append("u.is_active = %s")
        params.append(int(request.args["active"]))

    klausa = " AND ".join(where)
    rows = query(
        SELECT_USER + f" WHERE {klausa}"
        + " ORDER BY FIELD(u.role, 'super_admin', 'manager', 'agent', 'user'), u.name ASC",
        tuple(params))

    return jsonify(status="success", total=len(rows), users=[user_json(row) for row in rows])


@bp.post("")
@login_required
def tambah_user():
    if g.user["role"] != "super_admin":
        return jsonify(status="error", message="Hanya super admin yang boleh menambah user"), 403

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    role = data.get("role") or "user"

    if len(name) < 3:
        return jsonify(status="error", message="Nama minimal 3 karakter"), 400
    if not EMAIL_RE.match(email):
        return jsonify(status="error", message="Format email tidak valid"), 400
    if not cek_password(password):
        return jsonify(status="error", message="Password minimal 8 karakter, ada huruf dan angka"), 400
    if role not in ROLES:
        return jsonify(status="error", message="Role harus super_admin, manager, agent, atau user"), 400

    if query("SELECT id FROM users WHERE tenant_id = %s AND email = %s",
             (g.user["tenant_id"], email), one=True):
        return jsonify(status="error", message="Email sudah terdaftar"), 409

    user_id, _ = execute(
        "INSERT INTO users (tenant_id, name, email, password_hash, role, is_verified, is_active) "
        "VALUES (%s, %s, %s, %s, %s, 1, 1)",
        (g.user["tenant_id"], name, email, generate_password_hash(password), role))

    return jsonify(
        status="success", message=f"User {name} dibuat",
        user=user_json(ambil_user(user_id, g.user["tenant_id"]))), 201


@bp.patch("/<int:user_id>")
@login_required
def ubah_user(user_id):
    if g.user["role"] != "super_admin":
        return jsonify(status="error", message="Hanya super admin yang boleh mengubah user"), 403

    row = ambil_user(user_id, g.user["tenant_id"])
    if not row:
        return jsonify(status="error", message="User tidak ditemukan"), 404

    data = request.get_json(silent=True) or {}
    perubahan = {}

    if "name" in data:
        name = (data.get("name") or "").strip()
        if len(name) < 3:
            return jsonify(status="error", message="Nama minimal 3 karakter"), 400
        perubahan["name"] = name

    if "role" in data:
        role = data.get("role")
        if role not in ROLES:
            return jsonify(status="error", message="Role tidak dikenal"), 400
        if user_id == g.user["id"] and role != row["role"]:
            return jsonify(status="error", message="Tidak bisa mengubah role akun sendiri"), 400
        perubahan["role"] = role

    if "is_active" in data:
        aktif = bool(data.get("is_active"))
        if user_id == g.user["id"] and not aktif:
            return jsonify(status="error", message="Tidak bisa menonaktifkan akun sendiri"), 400
        if not aktif and row["role"] == "super_admin" and row["is_active"] and jumlah_super_admin_aktif(g.user["tenant_id"]) <= 1:
            return jsonify(
                status="error",
                message="Harus ada minimal satu super admin yang aktif"), 400
        perubahan["is_active"] = 1 if aktif else 0

    if not perubahan:
        return jsonify(status="error", message="Tidak ada data yang diubah"), 400

    set_sql = ", ".join(f"{kolom} = %s" for kolom in perubahan)
    execute(
        f"UPDATE users SET {set_sql} WHERE id = %s AND tenant_id = %s",
        tuple(perubahan.values()) + (user_id, g.user["tenant_id"]))

    # Akun yang dinonaktifkan tidak boleh tetap punya session aktif
    return jsonify(
        status="success", message=f"User {row['name']} diperbarui",
        user=user_json(ambil_user(user_id, g.user["tenant_id"])))


@bp.post("/<int:user_id>/reset-password")
@login_required
def reset_password(user_id):
    if g.user["role"] != "super_admin":
        return jsonify(status="error", message="Hanya super admin yang boleh mengganti password"), 403

    row = ambil_user(user_id, g.user["tenant_id"])
    if not row:
        return jsonify(status="error", message="User tidak ditemukan"), 404

    data = request.get_json(silent=True) or {}
    password = (data.get("password") or "").strip()
    if not password:
        return jsonify(status="error", message="Password baru wajib diisi"), 400
    if not cek_password(password):
        return jsonify(status="error", message="Password minimal 8 karakter, ada huruf dan angka"), 400
    if user_id == g.user["id"]:
        return jsonify(status="error", message="Ganti password akun sendiri lewat menu profil"), 400

    execute(
        "UPDATE users SET password_hash = %s WHERE id = %s AND tenant_id = %s",
        (generate_password_hash(password), user_id, g.user["tenant_id"]))

    return jsonify(status="success", message=f"Password {row['name']} sudah diganti")


@bp.delete("/<int:user_id>")
@login_required
def hapus_user(user_id):
    if g.user["role"] != "super_admin":
        return jsonify(status="error", message="Hanya super admin yang boleh menghapus user"), 403
    if user_id == g.user["id"]:
        return jsonify(status="error", message="Tidak bisa menghapus akun sendiri"), 400

    row = ambil_user(user_id, g.user["tenant_id"])
    if not row:
        return jsonify(status="error", message="User tidak ditemukan"), 404

    if row["tiket_dibuat"] or row["tiket_ditangani"]:
        return jsonify(
            status="error",
            message="User ini punya tiket. Nonaktifkan saja supaya riwayat tiket tetap utuh."), 409

    pesan = query("SELECT COUNT(*) AS jumlah FROM messages WHERE sender_id = %s",
                  (user_id,), one=True)
    if pesan["jumlah"]:
        return jsonify(
            status="error",
            message="User ini punya riwayat pesan. Nonaktifkan saja supaya riwayat tetap ada."), 409

    execute("DELETE FROM users WHERE id = %s AND tenant_id = %s", (user_id, g.user["tenant_id"]))
    return jsonify(status="success", message=f"User {row['name']} dihapus")
