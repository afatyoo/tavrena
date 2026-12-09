# Riwayat aktivitas tiket
# Setiap perubahan penting dicatat di tabel ticket_events: siapa, aksi apa,
# kapan. Dipakai untuk audit dan ditampilkan di halaman detail tiket.

from flask import Blueprint, g, jsonify

from .db import execute, query, to_json
from .roles import login_required

bp = Blueprint("events", __name__, url_prefix="/api/tickets")

LABEL_KIND = {
    "tiket": "Tiket",
    "status": "Status",
    "assign": "Assign",
    "triase": "Severity",
    "lampiran": "Lampiran",
    "pesan": "Pesan",
}


def catat(ticket_id, tenant_id, actor_id, kind, detail):
    """Simpan satu baris riwayat. Tidak boleh menggagalkan aksi utama,
    jadi pemanggil cukup memanggil tanpa menangani error khusus."""
    execute(
        "INSERT INTO ticket_events (tenant_id, ticket_id, actor_id, kind, detail) "
        "VALUES (%s, %s, %s, %s, %s)",
        (tenant_id, ticket_id, actor_id, kind, (detail or "")[:255]))


def riwayat_tiket(ticket_id):
    return query(
        "SELECT e.id, e.kind, e.detail, e.created_at, e.actor_id, u.name AS pelaku "
        "FROM ticket_events e LEFT JOIN users u ON u.id = e.actor_id "
        "WHERE e.ticket_id = %s ORDER BY e.created_at ASC, e.id ASC",
        (ticket_id,))


def event_json(row):
    data = to_json(row)
    data["label"] = LABEL_KIND.get(row["kind"], row["kind"])
    data["pelaku"] = row["pelaku"] or "sistem"
    return data


@bp.get("/<int:ticket_id>/events")
@login_required
def daftar_event(ticket_id):
    # Impor di dalam fungsi supaya tidak terjadi impor melingkar dengan
    # backend/tickets.py yang juga memakai catat() dari modul ini.
    from .tickets import ambil_tiket

    if not ambil_tiket(ticket_id, g.user):
        return jsonify(status="error", message="Tiket tidak ditemukan"), 404
    rows = riwayat_tiket(ticket_id)
    return jsonify(
        status="success", total=len(rows),
        events=[event_json(row) for row in rows])
