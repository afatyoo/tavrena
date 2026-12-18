# API CRUD tiket (issue #12)
# Semua endpoint memakai /api/tickets dan wajib login.
# Hak akses mengikuti README: user hanya tiketnya sendiri, agent hanya tiket
# yang di-assign ke dia, manager dan super_admin melihat semua tiket di tenant.

from datetime import datetime

from flask import Blueprint, g, jsonify, request

from .assign import URUTAN_PRIORITAS, beban_agent, pilih_agent
from .notifications import beri_tahu_tiket, kirim
from .storage import hapus_semua_tiket
from .db import execute, query, to_json
from .events import catat
from .roles import login_required

bp = Blueprint("tickets", __name__, url_prefix="/api/tickets")

SEVERITIES = ("High", "Medium", "Low")
STATUSES = ("Open", "Pending", "Complete")
MANAGERS = ("manager", "super_admin")

SELECT_TIKET = """
SELECT t.id, t.tenant_id, t.title, t.description, t.severity, t.impact,
       t.is_triaged, t.triaged_by, t.triaged_at, t.status,
       t.satisfaction, t.satisfaction_note, t.satisfaction_at,
       t.created_by, t.assigned_to, t.created_at, t.updated_at,
       CASE
         WHEN t.is_triaged = 0 THEN NULL
         WHEN t.severity = 'High' THEN DATE_ADD(t.created_at, INTERVAL 4 HOUR)
         WHEN t.severity = 'Medium' THEN DATE_ADD(t.created_at, INTERVAL 24 HOUR)
         ELSE DATE_ADD(t.created_at, INTERVAL 72 HOUR)
       END AS sla_due,
       u.name AS creator_name, a.name AS agent_name, tr.name AS triager_name
FROM tickets t
JOIN users u ON u.id = t.created_by
LEFT JOIN users a ON a.id = t.assigned_to
LEFT JOIN users tr ON tr.id = t.triaged_by
"""


def ticket_json(row):
    """Ubah baris hasil query jadi bentuk yang dipakai frontend."""
    if row is None:
        return None
    data = to_json(row)

    # SLA: tenggat dihitung dari created_at + batas per severity.
    # Tiket yang belum dinilai belum punya tenggat. Tiket Complete tidak
    # pernah dianggap terlambat.
    batas = row.get("sla_due")
    if batas is not None:
        data["sla_due"] = batas.strftime("%Y-%m-%dT%H:%M:%SZ")
        terlambat = (
            row["status"] != "Complete"
            and batas < datetime.utcnow()
        )
        data["sla_overdue"] = terlambat
        if terlambat:
            data["sla_terlambat_jam"] = round(
                (datetime.utcnow() - batas).total_seconds() / 3600, 1)
    else:
        data["sla_due"] = None
        data["sla_overdue"] = False
    data.pop("sla_due_raw", None)
    data["is_triaged"] = bool(row["is_triaged"])
    data["creator"] = {"id": row["created_by"], "name": row["creator_name"]}
    data["triager"] = (
        {"id": row["triaged_by"], "name": row["triager_name"]}
        if row["triaged_by"] else None
    )
    data["agent"] = (
        {"id": row["assigned_to"], "name": row["agent_name"]}
        if row["assigned_to"] else None
    )
    data.pop("creator_name")
    data.pop("agent_name")
    data.pop("triager_name")
    return data


def scope_where(user):
    """Batasi query sesuai role yang sedang masuk."""
    where = ["t.tenant_id = %s"]
    params = [user["tenant_id"]]
    if user["role"] == "agent":
        where.append("t.assigned_to = %s")
        params.append(user["id"])
    elif user["role"] == "user":
        where.append("t.created_by = %s")
        params.append(user["id"])
    return where, params


def ambil_tiket(ticket_id, user):
    """Ambil satu tiket yang boleh dilihat user ini, selain itu None."""
    where, params = scope_where(user)
    where.append("t.id = %s")
    params.append(ticket_id)
    return query(
        SELECT_TIKET + " WHERE " + " AND ".join(where), tuple(params), one=True)



def cek_severity(value):
    return value in SEVERITIES


@bp.get("")
@login_required
def daftar_tiket():
    user = g.user
    where, params = scope_where(user)

    status = request.args.get("status")
    if status:
        if status not in STATUSES:
            return jsonify(status="error", message="Status tidak dikenal"), 400
        where.append("t.status = %s")
        params.append(status)

    severity = request.args.get("severity")
    if severity:
        if not cek_severity(severity):
            return jsonify(status="error", message="Severity tidak dikenal"), 400
        where.append("t.severity = %s")
        params.append(severity)

    kata_kunci = (request.args.get("q") or "").strip()
    if kata_kunci:
        pola = "%" + kata_kunci.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        where.append("(t.title LIKE %s OR t.description LIKE %s)")
        params.extend([pola, pola])

    # Manager dan super_admin boleh menyaring per agent: assigned=<id> atau none
    assigned = request.args.get("assigned")
    if assigned and user["role"] in MANAGERS:
        if assigned == "none":
            where.append("t.assigned_to IS NULL")
        else:
            try:
                where.append("t.assigned_to = %s")
                params.append(int(assigned))
            except ValueError:
                return jsonify(status="error", message="assigned harus id agent atau none"), 400

    if request.args.get("sla") == "terlambat":
        where.append(
            "t.status <> 'Complete' AND t.is_triaged = 1 AND "
            "DATE_ADD(t.created_at, INTERVAL CASE t.severity "
            "WHEN 'High' THEN 4 WHEN 'Medium' THEN 24 ELSE 72 END HOUR) < UTC_TIMESTAMP()")

    if request.args.get("mine") == "1":
        where.append("t.created_by = %s")
        params.append(user["id"])

    urutan = request.args.get("sort", "baru")
    if urutan == "prioritas":
        # Antrean agent: bobot High 3, Medium 2, Low 1; yang sama diurutkan
        # dari created_at paling lama. Tiket Complete tidak masuk antrean.
        if not status:
            where.append("t.status <> 'Complete'")
        order = URUTAN_PRIORITAS
    elif urutan == "terlama":
        order = "t.created_at ASC"
    elif urutan == "tenggat":
        order = "sla_due IS NULL, sla_due ASC"
    elif urutan == "baru":
        order = "t.created_at DESC"
    else:
        return jsonify(status="error", message="sort harus baru, terlama, atau prioritas"), 400

    try:
        limit = min(max(int(request.args.get("limit", 50)), 1), 100)
        offset = max(int(request.args.get("offset", 0)), 0)
    except ValueError:
        return jsonify(status="error", message="limit dan offset harus angka"), 400

    klausa = " AND ".join(where)
    rows = query(
        SELECT_TIKET + f" WHERE {klausa} ORDER BY {order} LIMIT %s OFFSET %s",
        tuple(params + [limit, offset]))
    total = query(f"SELECT COUNT(*) AS jumlah FROM tickets t WHERE {klausa}", tuple(params), one=True)

    return jsonify(
        status="success",
        total=total["jumlah"],
        limit=limit,
        offset=offset,
        tickets=[ticket_json(row) for row in rows])


@bp.get("/agents")
@login_required
def daftar_agent():
    """Daftar agent aktif beserta jumlah tiket Open, untuk pilihan assign.
    Hanya manager dan super_admin yang boleh melihat."""
    if g.user["role"] not in MANAGERS:
        return jsonify(status="error", message="Hanya manager yang boleh melihat daftar agent"), 403
    return jsonify(status="success", agents=beban_agent(g.user["tenant_id"]))


@bp.get("/export.csv")
@login_required
def ekspor_csv():
    """Ekspor daftar tiket ke CSV dengan filter yang sama seperti daftar tiket.
    Hanya staf yang boleh mengekspor seluruh data."""
    import csv
    import io

    from flask import Response

    user = g.user
    if user["role"] == "user":
        return jsonify(
            status="error",
            message="Ekspor hanya untuk agent, manager, dan super admin"), 403

    where, params = scope_where(user)

    status = request.args.get("status")
    if status:
        if status not in STATUSES:
            return jsonify(status="error", message="Status tidak dikenal"), 400
        where.append("t.status = %s")
        params.append(status)

    severity = request.args.get("severity")
    if severity:
        if not cek_severity(severity):
            return jsonify(status="error", message="Severity tidak dikenal"), 400
        where.append("t.severity = %s")
        params.append(severity)

    kata_kunci = (request.args.get("q") or "").strip()
    if kata_kunci:
        pola = "%" + kata_kunci.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        where.append("(t.title LIKE %s OR t.description LIKE %s)")
        params.extend([pola, pola])

    klausa = " AND ".join(where)
    rows = query(
        SELECT_TIKET + f" WHERE {klausa} ORDER BY t.created_at DESC",
        tuple(params))

    penampung = io.StringIO()
    penulis = csv.writer(penampung, delimiter=";", lineterminator="\r\n")
    penulis.writerow([
        "ID", "Judul", "Severity", "Sudah Dinilai", "Tingkat Gangguan", "Status",
        "Pembuat", "Agent", "Dibuat", "Diperbarui", "Tenggat", "Terlambat",
    ])
    for row in rows:
        # ticket_json() yang menghitung tenggat dan status terlambat
        tiket = ticket_json(row)
        penulis.writerow([
            row["id"],
            row["title"],
            row["severity"],
            "ya" if row["is_triaged"] else "belum",
            row["impact"] or "",
            row["status"],
            row["creator_name"],
            row["agent_name"] or "",
            tiket["created_at"],
            tiket["updated_at"],
            tiket["sla_due"] or "",
            "ya" if tiket["sla_overdue"] else "tidak",
        ])

    isi = penampung.getvalue()
    # BOM supaya Excel membaca UTF-8 dengan benar (huruf beraksen tidak rusak)
    data = "\ufeff" + isi
    nama = f"tavrena-tiket-{__import__('datetime').date.today().isoformat()}.csv"
    return Response(
        data,
        mimetype="text/csv",
        content_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nama}"'})


@bp.get("/stats")
@login_required
def statistik():
    """Ringkasan jumlah tiket per status dan per severity (dipakai dashboard,
    issue #19). Isinya mengikuti role yang sedang masuk."""
    where, params = scope_where(g.user)
    klausa = " AND ".join(where)

    per_status = {"Open": 0, "Pending": 0, "Complete": 0}
    for row in query(
            f"SELECT t.status, COUNT(*) AS jumlah FROM tickets t WHERE {klausa} GROUP BY t.status",
            tuple(params)):
        per_status[row["status"]] = row["jumlah"]

    per_severity = {"High": 0, "Medium": 0, "Low": 0}
    for row in query(
            f"SELECT t.severity, COUNT(*) AS jumlah FROM tickets t "
            f"WHERE {klausa} AND t.is_triaged = 1 GROUP BY t.severity",
            tuple(params)):
        per_severity[row["severity"]] = row["jumlah"]

    belum_dinilai = query(
        f"SELECT COUNT(*) AS jumlah FROM tickets t WHERE {klausa} AND t.is_triaged = 0",
        tuple(params), one=True)["jumlah"]

    terlambat = query(
        f"SELECT COUNT(*) AS jumlah FROM tickets t WHERE {klausa} "
        f"AND t.status <> 'Complete' AND t.is_triaged = 1 AND "
        f"DATE_ADD(t.created_at, INTERVAL CASE t.severity "
        f"WHEN 'High' THEN 4 WHEN 'Medium' THEN 24 ELSE 72 END HOUR) < UTC_TIMESTAMP()",
        tuple(params), one=True)["jumlah"]

    rating = query(
        f"SELECT COUNT(t.satisfaction) AS jumlah, ROUND(AVG(t.satisfaction), 1) AS rata "
        f"FROM tickets t WHERE {klausa} AND t.satisfaction IS NOT NULL",
        tuple(params), one=True)

    return jsonify(
        status="success",
        total=sum(per_status.values()),
        per_status=per_status,
        per_severity=per_severity,
        belum_dinilai=belum_dinilai,
        terlambat=terlambat,
        rating={"jumlah": rating["jumlah"], "rata_rata": float(rating["rata"] or 0)})


@bp.get("/<int:ticket_id>")
@login_required
def detail_tiket(ticket_id):
    row = ambil_tiket(ticket_id, g.user)
    if not row:
        return jsonify(status="error", message="Tiket tidak ditemukan"), 404
    return jsonify(status="success", ticket=ticket_json(row))


@bp.post("")
@login_required
def buat_tiket():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    impact = data.get("impact") or None

    # Aturan sama dengan RULES.ticket di assets/js/validator.js
    if len(title) < 3:
        return jsonify(status="error", message="Judul minimal 3 karakter"), 400
    if len(title) > 200:
        return jsonify(status="error", message="Judul maksimal 200 karakter"), 400
    if len(description) < 10:
        return jsonify(status="error", message="Deskripsi minimal 10 karakter"), 400
    if impact is not None and not cek_severity(impact):
        return jsonify(status="error", message="Tingkat gangguan harus High, Medium, atau Low"), 400

    user = g.user
    agent_id = pilih_agent(user["tenant_id"])
    # Severity belum ditentukan user: tiket masuk dengan severity sementara
    # Medium (bobot 2) dan ditandai belum dinilai sampai agent melakukan triase.
    ticket_id, _ = execute(
        "INSERT INTO tickets (tenant_id, title, description, severity, impact, is_triaged, "
        "status, created_by, assigned_to) "
        "VALUES (%s, %s, %s, 'Medium', %s, 0, 'Open', %s, %s)",
        (user["tenant_id"], title, description, impact, user["id"], agent_id))

    # Tidak memakai ambil_tiket(): agent hanya bisa melihat tiket yang
    # ditangani sendiri, padahal tiket buatannya bisa jatuh ke agent lain.
    row = query(
        SELECT_TIKET + " WHERE t.id = %s AND t.tenant_id = %s",
        (ticket_id, user["tenant_id"]), one=True)
    catat(ticket_id, user["tenant_id"], user["id"], "tiket",
          f"Tiket dibuat dengan tingkat gangguan {impact or 'tidak diisi'}")
    pesan = "Tiket dibuat"
    if row["agent_name"]:
        pesan = f"Tiket dibuat dan di-assign ke {row['agent_name']}"
        kirim(row["assigned_to"], user["tenant_id"], "assign",
              "Tiket baru untukmu",
              f"#{row['id']} {row['title'][:80]}", row["id"], email=False)
    return jsonify(status="success", message=pesan, ticket=ticket_json(row)), 201


@bp.patch("/<int:ticket_id>")
@login_required
def ubah_tiket(ticket_id):
    user = g.user
    row = ambil_tiket(ticket_id, user)
    if not row:
        return jsonify(status="error", message="Tiket tidak ditemukan"), 404

    # Pembuat tiket boleh memperbaiki isinya selama masih Open.
    # Manager dan super_admin boleh mengubah kapan saja.
    if user["role"] not in MANAGERS:
        if row["created_by"] != user["id"] or row["status"] != "Open":
            return jsonify(
                status="error",
                message="Tiket yang sudah diproses tidak bisa diubah"), 403

    data = request.get_json(silent=True) or {}
    perubahan = {}

    if "title" in data:
        title = (data.get("title") or "").strip()
        if len(title) < 3 or len(title) > 200:
            return jsonify(status="error", message="Judul 3 sampai 200 karakter"), 400
        perubahan["title"] = title

    if "description" in data:
        description = (data.get("description") or "").strip()
        if len(description) < 10:
            return jsonify(status="error", message="Deskripsi minimal 10 karakter"), 400
        perubahan["description"] = description

    if "severity" in data:
        return jsonify(
            status="error",
            message="Severity ditetapkan agent lewat PATCH /api/tickets/<id>/severity"), 400

    if "status" in data:
        return jsonify(
            status="error",
            message="Ubah status lewat PATCH /api/tickets/<id>/status"), 400

    if not perubahan:
        return jsonify(status="error", message="Tidak ada data yang diubah"), 400

    set_sql = ", ".join(f"{kolom} = %s" for kolom in perubahan)
    execute(
        f"UPDATE tickets SET {set_sql} WHERE id = %s AND tenant_id = %s",
        tuple(perubahan.values()) + (ticket_id, user["tenant_id"]))

    row = ambil_tiket(ticket_id, user)
    return jsonify(status="success", message="Tiket diperbarui", ticket=ticket_json(row))


@bp.patch("/<int:ticket_id>/assign")
@login_required
def assign_tiket(ticket_id):
    user = g.user
    if user["role"] not in MANAGERS:
        return jsonify(status="error", message="Hanya manager yang boleh assign tiket"), 403

    row = ambil_tiket(ticket_id, user)
    if not row:
        return jsonify(status="error", message="Tiket tidak ditemukan"), 404

    data = request.get_json(silent=True) or {}
    agent_id = data.get("agent_id")
    if agent_id is not None:
        agent = query(
            "SELECT id FROM users WHERE id = %s AND tenant_id = %s "
            "AND role = 'agent' AND is_active = 1",
            (agent_id, user["tenant_id"]), one=True)
        if not agent:
            return jsonify(status="error", message="Agent tidak ditemukan atau tidak aktif"), 400

    execute(
        "UPDATE tickets SET assigned_to = %s WHERE id = %s AND tenant_id = %s",
        (agent_id, ticket_id, user["tenant_id"]))

    row = ambil_tiket(ticket_id, user)
    pesan = f"Tiket di-assign ke {row['agent_name']}" if row["agent_name"] else "Tiket dilepas dari agent"
    catat(ticket_id, user["tenant_id"], user["id"], "assign", pesan)
    if agent_id:
        kirim(agent_id, user["tenant_id"], "assign",
              "Tiket di-assign kepadamu",
              f"#{row['id']} {row['title'][:80]}", row["id"], email=False)
    return jsonify(status="success", message=pesan, ticket=ticket_json(row))


@bp.patch("/<int:ticket_id>/severity")
@login_required
def nilai_severity(ticket_id):
    """Triase: hanya agent yang di-assign, manager, dan super_admin yang boleh
    menentukan severity. User tidak boleh karena penilaian keparahan adalah
    tugas tim support, bukan pelapor."""
    user = g.user
    if user["role"] == "user":
        return jsonify(
            status="error",
            message="Severity dinilai oleh agent atau manager, bukan pembuat tiket"), 403

    row = ambil_tiket(ticket_id, user)
    if not row:
        return jsonify(status="error", message="Tiket tidak ditemukan"), 404
    if user["role"] == "agent" and row["assigned_to"] != user["id"]:
        return jsonify(status="error", message="Ini bukan tiket kamu"), 403

    data = request.get_json(silent=True) or {}
    severity = data.get("severity")
    if not cek_severity(severity):
        return jsonify(status="error", message="Severity harus High, Medium, atau Low"), 400

    execute(
        "UPDATE tickets SET severity = %s, is_triaged = 1, triaged_by = %s, "
        "triaged_at = UTC_TIMESTAMP() WHERE id = %s AND tenant_id = %s",
        (severity, user["id"], ticket_id, user["tenant_id"]))

    row = ambil_tiket(ticket_id, user)
    catat(ticket_id, user["tenant_id"], user["id"], "triase",
          f"Severity ditetapkan {row['severity']}")
    beri_tahu_tiket(row, user["id"], "triase",
                    "Severity tiket sudah dinilai",
                    f"#{row['id']} dinilai {severity} oleh {user['name']}")
    return jsonify(
        status="success",
        message=f"Severity ditetapkan {severity}",
        ticket=ticket_json(row))


@bp.post("/<int:ticket_id>/rating")
@login_required
def nilai_kepuasan(ticket_id):
    """Rating kepuasan hanya dari pembuat tiket, dan hanya setelah Complete."""
    user = g.user
    row = ambil_tiket(ticket_id, user)
    if not row:
        return jsonify(status="error", message="Tiket tidak ditemukan"), 404
    if row["created_by"] != user["id"]:
        return jsonify(
            status="error",
            message="Hanya pembuat tiket yang boleh memberi penilaian"), 403
    if row["status"] != "Complete":
        return jsonify(
            status="error",
            message="Penilaian bisa diberikan setelah tiket Complete"), 400

    data = request.get_json(silent=True) or {}
    try:
        nilai = int(data.get("satisfaction"))
    except (TypeError, ValueError):
        return jsonify(status="error", message="Nilai harus 1 sampai 5"), 400
    if not 1 <= nilai <= 5:
        return jsonify(status="error", message="Nilai harus 1 sampai 5"), 400

    catatan = (data.get("note") or "").strip()[:255] or None
    execute(
        "UPDATE tickets SET satisfaction = %s, satisfaction_note = %s, "
        "satisfaction_at = UTC_TIMESTAMP() WHERE id = %s AND tenant_id = %s",
        (nilai, catatan, ticket_id, user["tenant_id"]))
    catat(ticket_id, user["tenant_id"], user["id"], "tiket",
          f"Penilaian kepuasan {nilai}/5" + (f": {catatan}" if catatan else ""))

    row = ambil_tiket(ticket_id, user)
    return jsonify(
        status="success",
        message=f"Terima kasih, penilaian {nilai}/5 tersimpan",
        ticket=ticket_json(row))


@bp.delete("/<int:ticket_id>")
@login_required
def hapus_tiket(ticket_id):
    user = g.user
    if user["role"] not in MANAGERS:
        return jsonify(status="error", message="Hanya manager yang boleh menghapus tiket"), 403

    row = ambil_tiket(ticket_id, user)
    if not row:
        return jsonify(status="error", message="Tiket tidak ditemukan"), 404

    # File lampiran harus dihapus lebih dulu: setelah baris tiket dihapus,
    # baris lampiran ikut hilang lewat ON DELETE CASCADE sehingga nama file
    # di disk tidak bisa diketahui lagi dan menjadi sampah.
    hapus_semua_tiket(ticket_id)
    execute("DELETE FROM tickets WHERE id = %s AND tenant_id = %s", (ticket_id, user["tenant_id"]))
    print(f"[tiket] #{ticket_id} dihapus oleh {user['email']}", flush=True)
    return jsonify(status="success", message="Tiket dihapus")
