# Aksi massal tiket
# Dipakai manager dan super_admin untuk assign, ubah status, atau menghapus
# beberapa tiket sekaligus. Agent hanya boleh mengubah status tiket miliknya.

from flask import Blueprint, g, jsonify, request

from .db import execute, query
from .events import catat
from .notifications import kirim
from .roles import login_required
from .storage import hapus_semua_tiket

bp = Blueprint("bulk", __name__, url_prefix="/api/tickets")

AKSI = ("assign", "status", "delete")
BATAS = 100


def tiket_terlihat(user, ids):
    """Ambil tiket yang boleh disentuh user ini, sesuai cakupan role."""
    if not ids:
        return []
    tempat = ",".join(["%s"] * len(ids))
    where = [f"t.id IN ({tempat})", "t.tenant_id = %s"]
    params = list(ids) + [user["tenant_id"]]
    if user["role"] == "agent":
        where.append("t.assigned_to = %s")
        params.append(user["id"])
    elif user["role"] == "user":
        return []
    return query(
        "SELECT t.id, t.title, t.status, t.assigned_to FROM tickets t WHERE "
        + " AND ".join(where), tuple(params))


@bp.post("/bulk")
@login_required
def aksi_massal():
    user = g.user
    if user["role"] == "user":
        return jsonify(status="error", message="User tidak bisa melakukan aksi massal"), 403

    data = request.get_json(silent=True) or {}
    aksi = data.get("action")
    ids = data.get("ids") or []

    if aksi not in AKSI:
        return jsonify(status="error", message="Aksi harus assign, status, atau delete"), 400
    if not isinstance(ids, list) or not ids:
        return jsonify(status="error", message="Pilih minimal satu tiket"), 400
    try:
        ids = [int(i) for i in ids][:BATAS]
    except (TypeError, ValueError):
        return jsonify(status="error", message="ids harus daftar angka"), 400

    # Hanya manager dan super_admin yang boleh assign dan hapus
    if aksi in ("assign", "delete") and user["role"] not in ("manager", "super_admin"):
        return jsonify(status="error", message="Hanya manager yang boleh melakukan aksi ini"), 403

    tiket = tiket_terlihat(user, ids)
    if not tiket:
        return jsonify(status="error", message="Tidak ada tiket yang bisa diproses"), 404

    diproses = [row["id"] for row in tiket]
    dilewati = sorted(set(ids) - set(diproses))

    if aksi == "assign":
        agent_id = data.get("agent_id")
        if agent_id is not None:
            agent = query(
                "SELECT id, name FROM users WHERE id = %s AND tenant_id = %s "
                "AND role = 'agent' AND is_active = 1",
                (agent_id, user["tenant_id"]), one=True)
            if not agent:
                return jsonify(status="error", message="Agent tidak ditemukan atau tidak aktif"), 400
        else:
            agent = None

        execute(
            f"UPDATE tickets SET assigned_to = %s WHERE id IN ({','.join(['%s'] * len(diproses))})",
            tuple([agent_id] + diproses))
        for tid in diproses:
            catat(tid, user["tenant_id"], user["id"], "assign",
                  f"Assign massal ke {agent['name'] if agent else 'tanpa agent'}")
            if agent:
                kirim(agent["id"], user["tenant_id"], "assign",
                      "Tiket di-assign kepadamu", f"#{tid} tiket dari assign massal", tid,
                      email=False)
        pesan = (f"{len(diproses)} tiket di-assign ke {agent['name']}"
                 if agent else f"{len(diproses)} tiket dilepas dari agent")

    elif aksi == "status":
        tujuan = data.get("status")
        if tujuan not in ("Open", "Pending", "Complete"):
            return jsonify(status="error", message="Status harus Open, Pending, atau Complete"), 400

        # Agent hanya boleh mengubah status tiket miliknya (sudah dibatasi query)
        execute(
            f"UPDATE tickets SET status = %s WHERE id IN ({','.join(['%s'] * len(diproses))})",
            tuple([tujuan] + diproses))
        for row in tiket:
            catat(row["id"], user["tenant_id"], user["id"], "status",
                  f"Status diubah {row['status']} -> {tujuan} (aksi massal)")
        pesan = f"Status {len(diproses)} tiket diubah ke {tujuan}"

    else:  # delete
        for tid in diproses:
            # File lampiran harus dibersihkan sebelum baris tiket dihapus
            hapus_semua_tiket(tid)
        execute(
            f"DELETE FROM tickets WHERE id IN ({','.join(['%s'] * len(diproses))})",
            tuple(diproses))
        pesan = f"{len(diproses)} tiket dihapus"

    hasil = {
        "status": "success",
        "message": pesan,
        "diproses": diproses,
        "jumlah": len(diproses),
    }
    if dilewati:
        hasil["dilewati"] = dilewati
        hasil["message"] += f", {len(dilewati)} dilewati karena tidak ada akses"
    return jsonify(hasil)
