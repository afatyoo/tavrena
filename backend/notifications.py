# Notifikasi dalam aplikasi
# Notifikasi dibuat otomatis oleh backend saat ada kejadian pada tiket:
# balasan baru, perubahan status, assign, dan triase severity.
# Endpoint di sini dipakai untuk menampilkan pemberitahuan dan menandainya
# sudah dibaca.

import os
from threading import Thread

from flask import Blueprint, g, jsonify, request

from .db import execute, query, to_json
from .mailer import kirim_pemberitahuan
from .roles import login_required

bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


def _kirim_email_belakangan(penerima, judul, body, ticket_id):
    """Email dikirim di thread terpisah supaya permintaan API tidak menunggu
    SMTP. Kalau gateway email lambat atau mati, aplikasi tetap responsif."""
    try:
        baris = query(
            "SELECT u.email, u.name, t.title FROM users u "
            "LEFT JOIN tickets t ON t.id = %s WHERE u.id = %s",
            (ticket_id, penerima), one=True)
        if not baris or not baris["email"]:
            return
        dasar = os.getenv("APP_URL", "").rstrip("/")
        tautan = f"{dasar}/ticket-detail.html?id={ticket_id}" if dasar else ""
        kirim_pemberitahuan(baris["email"], baris["name"], judul, body,
                            f"#{ticket_id} {baris['title'] or ''}".strip(), tautan)
    except Exception as e:  # email gagal tidak boleh mengganggu alur tiket
        print(f"[notifikasi] email gagal: {e}", flush=True)


def kirim(user_id, tenant_id, kind, title, body, ticket_id=None, email=True):
    """Buat satu notifikasi. Dipanggil dari modul lain (pesan, tiket, triase).

    Notifikasi untuk diri sendiri tidak dibuat supaya tidak mengganggu:
    kalau A membalas, yang diberi tahu adalah pihak lain di tiket itu.
    Notifikasi jenis "balasan" juga dikirim ke email penerima.
    """
    if not user_id:
        return None
    execute(
        "INSERT INTO notifications (tenant_id, user_id, ticket_id, kind, title, body) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (tenant_id, user_id, ticket_id, kind, title[:160], body[:255]))

    if email and ticket_id:
        Thread(target=_kirim_email_belakangan,
               args=(user_id, title, body, ticket_id), daemon=True).start()


def beri_tahu_tiket(row, pelaku_id, kind, title, body, kecuali=(), email=True):
    """Kirim notifikasi ke pembuat tiket dan agent yang menangani,
    kecuali pelaku aksi itu sendiri dan id yang dikecualikan."""
    penerima = {row.get("created_by"), row.get("assigned_to")}
    for user_id in penerima - set(kecuali) - {pelaku_id, None}:
        kirim(user_id, row["tenant_id"], kind, title, body, row["id"], email=email)


@bp.get("")
@login_required
def daftar_notifikasi():
    user = g.user
    batas = request.args.get("limit", "20")
    try:
        limit = min(max(int(batas), 1), 100)
    except ValueError:
        return jsonify(status="error", message="limit harus angka"), 400

    hanya_belum = request.args.get("unread") == "1"
    where = ["n.user_id = %s"]
    params = [user["id"]]
    if hanya_belum:
        where.append("n.is_read = 0")

    klausa = " AND ".join(where)
    rows = query(
        "SELECT n.id, n.ticket_id, n.kind, n.title, n.body, n.is_read, n.created_at "
        f"FROM notifications n WHERE {klausa} ORDER BY n.created_at DESC, n.id DESC LIMIT %s",
        tuple(params + [limit]))

    jumlah = query(
        "SELECT COUNT(*) AS jumlah FROM notifications WHERE user_id = %s AND is_read = 0",
        (user["id"],), one=True)["jumlah"]

    return jsonify(
        status="success",
        belum_dibaca=jumlah,
        notifications=[
            {**to_json(row), "is_read": bool(row["is_read"])} for row in rows
        ])


@bp.get("/count")
@login_required
def jumlah_belum_dibaca():
    """Dipanggil berkala oleh browser untuk memperbarui badge lonceng."""
    row = query(
        "SELECT COUNT(*) AS jumlah FROM notifications WHERE user_id = %s AND is_read = 0",
        (g.user["id"],), one=True)
    return jsonify(status="success", belum_dibaca=row["jumlah"])


@bp.post("/<int:notif_id>/read")
@login_required
def tandai_dibaca(notif_id):
    _, terpengaruh = execute(
        "UPDATE notifications SET is_read = 1 WHERE id = %s AND user_id = %s",
        (notif_id, g.user["id"]))
    if not terpengaruh:
        return jsonify(status="error", message="Notifikasi tidak ditemukan"), 404
    return jsonify(status="success", message="Ditandai sudah dibaca")


@bp.post("/read-all")
@login_required
def tandai_semua_dibaca():
    execute("UPDATE notifications SET is_read = 1 WHERE user_id = %s AND is_read = 0",
            (g.user["id"],))
    return jsonify(status="success", message="Semua notifikasi ditandai sudah dibaca")
