# API riwayat pesan dan transisi status tiket (issue #13)
# Aturan alur status mengikuti docs/flowchart/flowchart.md bagian 3:
#   Open -> Pending (agent butuh jawaban user)
#   Pending -> Open (user membalas)
#   Open/Pending -> Complete (selesai)
#   Complete -> Open (dibuka kembali oleh agent atau manager)

from flask import Blueprint, g, jsonify, request

from .db import execute, query, to_json
from .events import catat
from .notifications import beri_tahu_tiket
from .roles import login_required
from .tickets import ambil_tiket, ticket_json

bp = Blueprint("messages", __name__, url_prefix="/api/tickets")

# Status tujuan yang diizinkan dari status sekarang
TRANSISI = {
    "Open": ("Pending", "Complete"),
    "Pending": ("Open", "Complete"),
    "Complete": ("Open",),
}

BATAS_PESAN = 2000


def pesan_json(row):
    data = to_json(row)
    data["sender"] = {
        "id": row["sender_id"],
        "name": row["sender_name"],
        "role": row["sender_role"],
    }
    data.pop("sender_name")
    data.pop("sender_role")
    return data


def ambil_pesan(ticket_id):
    return query(
        "SELECT m.id, m.ticket_id, m.sender_id, m.body, m.created_at, "
        "       u.name AS sender_name, u.role AS sender_role "
        "FROM messages m JOIN users u ON u.id = m.sender_id "
        "WHERE m.ticket_id = %s ORDER BY m.created_at ASC, m.id ASC",
        (ticket_id,))


@bp.get("/<int:ticket_id>/messages")
@login_required
def riwayat_pesan(ticket_id):
    tiket = ambil_tiket(ticket_id, g.user)
    if not tiket:
        return jsonify(status="error", message="Tiket tidak ditemukan"), 404
    rows = ambil_pesan(ticket_id)
    return jsonify(
        status="success",
        total=len(rows),
        ticket=ticket_json(tiket),
        messages=[pesan_json(row) for row in rows])


@bp.post("/<int:ticket_id>/messages")
@login_required
def kirim_pesan(ticket_id):
    user = g.user
    tiket = ambil_tiket(ticket_id, user)
    if not tiket:
        return jsonify(status="error", message="Tiket tidak ditemukan"), 404

    if tiket["status"] == "Complete":
        return jsonify(
            status="error",
            message="Tiket sudah Complete. Minta agent atau manager membuka kembali."), 409

    data = request.get_json(silent=True) or {}
    body = (data.get("body") or "").strip()
    if not body:
        return jsonify(status="error", message="Pesan tidak boleh kosong"), 400
    if len(body) > BATAS_PESAN:
        return jsonify(status="error", message=f"Pesan maksimal {BATAS_PESAN} karakter"), 400

    pesan_id, _ = execute(
        "INSERT INTO messages (ticket_id, sender_id, body) VALUES (%s, %s, %s)",
        (ticket_id, user["id"], body))

    # User membalas tiket yang sedang Pending: status kembali Open supaya
    # tiketnya masuk antrean agent lagi.
    status_baru = tiket["status"]
    if user["id"] == tiket["created_by"] and tiket["status"] == "Pending":
        status_baru = "Open"
        execute(
            "UPDATE tickets SET status = 'Open' WHERE id = %s AND tenant_id = %s",
            (ticket_id, user["tenant_id"]))

    row = query(
        "SELECT m.id, m.ticket_id, m.sender_id, m.body, m.created_at, "
        "       u.name AS sender_name, u.role AS sender_role "
        "FROM messages m JOIN users u ON u.id = m.sender_id WHERE m.id = %s",
        (pesan_id,), one=True)

    tiket_terbaru = ambil_tiket(ticket_id, user)
    beri_tahu_tiket(tiket, user["id"], "balasan",
                    f"Balasan baru dari {user['name']}",
                    f"#{ticket_id} {body[:80]}")
    return jsonify(
        status="success",
        message="Pesan terkirim",
        status_tiket=status_baru,
        ticket=ticket_json(tiket_terbaru),
        data=pesan_json(row)), 201


@bp.patch("/<int:ticket_id>/status")
@login_required
def ubah_status(ticket_id):
    user = g.user
    if user["role"] == "user":
        return jsonify(status="error", message="User tidak bisa mengubah status tiket"), 403

    tiket = ambil_tiket(ticket_id, user)
    if not tiket:
        return jsonify(status="error", message="Tiket tidak ditemukan"), 404

    data = request.get_json(silent=True) or {}
    tujuan = data.get("status")
    sekarang = tiket["status"]

    if tujuan == sekarang:
        return jsonify(status="error", message=f"Status tiket sudah {sekarang}"), 400
    if tujuan not in TRANSISI.get(sekarang, ()):
        return jsonify(
            status="error",
            message=f"Status tidak bisa berubah dari {sekarang} ke {tujuan}"), 400

    # Agent hanya boleh mengubah status tiket yang di-assign ke dia,
    # manager dan super_admin boleh semua tiket di tenant-nya.
    if user["role"] == "agent" and tiket["assigned_to"] != user["id"]:
        return jsonify(status="error", message="Ini bukan tiket kamu"), 403

    execute(
        "UPDATE tickets SET status = %s WHERE id = %s AND tenant_id = %s",
        (tujuan, ticket_id, user["tenant_id"]))

    tiket_terbaru = ambil_tiket(ticket_id, user)
    catat(ticket_id, user["tenant_id"], user["id"], "status",
          f"Status diubah {sekarang} -> {tujuan}")
    beri_tahu_tiket(tiket, user["id"], "status",
                    f"Status tiket jadi {tujuan}",
                    f"#{ticket_id} diubah oleh {user['name']}")
    return jsonify(
        status="success",
        message=f"Status tiket berubah dari {sekarang} ke {tujuan}",
        ticket=ticket_json(tiket_terbaru))
