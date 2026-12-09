# Lampiran tiket
# File disimpan di folder UPLOAD_DIR (di Docker: volume /data/uploads), bukan di
# dalam folder kode, dan hanya bisa diunduh lewat endpoint yang memeriksa hak
# akses tiket. Nama file di disk diacak supaya tidak bisa ditebak.

import io
import os
import re
import secrets

from flask import Blueprint, abort, g, jsonify, request, send_file

from . import storage
from .db import execute, query, to_json
from .events import catat
from .roles import login_required
from .tickets import ambil_tiket

bp = Blueprint("attachments", __name__, url_prefix="/api")

BATAS_UKURAN = 5 * 1024 * 1024  # 5 MB
BATAS_PER_TIKET = 10

# Jenis file yang boleh diunggah, dicek dari isi file (bukan dari nama).
# Signature ini yang dipakai untuk menentukan mime sebenarnya.
SIGNATURES = [
    (b"\x89PNG\r\n\x1a\n", "image/png", "png"),
    (b"\xff\xd8\xff", "image/jpeg", "jpg"),
    (b"GIF87a", "image/gif", "gif"),
    (b"GIF89a", "image/gif", "gif"),
    (b"%PDF-", "application/pdf", "pdf"),
]


def deteksi_jenis(isi):
    """Kenali jenis file dari beberapa byte pertama. None kalau tidak diizinkan."""
    for signature, mime, ext in SIGNATURES:
        if isi.startswith(signature):
            if mime == "image/jpeg":
                return mime, ext
            return mime, ext
    # WEBP: "RIFF" + 4 byte ukuran + "WEBP"
    if isi[:4] == b"RIFF" and isi[8:12] == b"WEBP":
        return "image/webp", "webp"
    return None, None


def bersihkan_nama(nama):
    """Ambil nama asli tanpa folder, batasi karakternya."""
    nama = os.path.basename(nama or "lampiran")
    nama = re.sub(r"[^\w.\-() ]+", "_", nama).strip() or "lampiran"
    return nama[:180]


def lampiran_json(row):
    data = to_json(row)
    data["url"] = f"/api/attachments/{row['id']}"
    data["ukuran_kb"] = round(row["ukuran"] / 1024, 1)
    return data


def ambil_lampiran_tiket(ticket_id):
    return query(
        "SELECT a.id, a.ticket_id, a.message_id, a.nama_asli, a.mime, a.ukuran, a.created_at, "
        "       u.name AS pengunggah "
        "FROM attachments a JOIN users u ON u.id = a.uploaded_by "
        "WHERE a.ticket_id = %s ORDER BY a.created_at ASC, a.id ASC",
        (ticket_id,))


@bp.post("/tickets/<int:ticket_id>/attachments")
@login_required
def unggah_lampiran(ticket_id):
    user = g.user
    tiket = ambil_tiket(ticket_id, user)
    if not tiket:
        return jsonify(status="error", message="Tiket tidak ditemukan"), 404
    if tiket["status"] == "Complete":
        return jsonify(
            status="error",
            message="Tiket sudah Complete. Buka kembali dulu kalau mau menambah lampiran."), 409

    berkas = request.files.get("file")
    if not berkas or not berkas.filename:
        return jsonify(status="error", message="File belum dipilih"), 400

    isi = berkas.read(BATAS_UKURAN + 1)
    if not isi:
        return jsonify(status="error", message="File kosong"), 400
    if len(isi) > BATAS_UKURAN:
        return jsonify(
            status="error",
            message=f"Ukuran file maksimal {BATAS_UKURAN // (1024 * 1024)} MB"), 400

    mime, ext = deteksi_jenis(isi)
    if not mime:
        return jsonify(
            status="error",
            message="Jenis file tidak didukung. Gunakan gambar (PNG/JPG/GIF/WEBP) atau PDF."), 400

    jumlah = query(
        "SELECT COUNT(*) AS jumlah FROM attachments WHERE ticket_id = %s",
        (ticket_id,), one=True)["jumlah"]
    if jumlah >= BATAS_PER_TIKET:
        return jsonify(
            status="error",
            message=f"Maksimal {BATAS_PER_TIKET} lampiran per tiket"), 400

    # Pesan opsional: lampiran bisa ditempel ke pesan tertentu di thread
    message_id = request.form.get("message_id") or None
    if message_id:
        pesan = query(
            "SELECT id FROM messages WHERE id = %s AND ticket_id = %s",
            (message_id, ticket_id), one=True)
        if not pesan:
            return jsonify(status="error", message="Pesan tidak ditemukan di tiket ini"), 400
        message_id = pesan["id"]

    nama_simpan = f"{secrets.token_hex(16)}.{ext}"
    storage.simpan(nama_simpan, isi)

    lampiran_id, _ = execute(
        "INSERT INTO attachments (tenant_id, ticket_id, message_id, uploaded_by, "
        "nama_asli, nama_simpan, mime, ukuran) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        (user["tenant_id"], ticket_id, message_id, user["id"],
         bersihkan_nama(berkas.filename), nama_simpan, mime, len(isi)))

    row = query(
        "SELECT a.id, a.ticket_id, a.message_id, a.nama_asli, a.mime, a.ukuran, a.created_at, "
        "       u.name AS pengunggah "
        "FROM attachments a JOIN users u ON u.id = a.uploaded_by WHERE a.id = %s",
        (lampiran_id,), one=True)
    catat(ticket_id, user["tenant_id"], user["id"], "lampiran",
          f"Lampiran diunggah: {row['nama_asli']}")
    return jsonify(
        status="success", message="Lampiran diunggah",
        attachment=lampiran_json(row)), 201


@bp.get("/tickets/<int:ticket_id>/attachments")
@login_required
def daftar_lampiran(ticket_id):
    if not ambil_tiket(ticket_id, g.user):
        return jsonify(status="error", message="Tiket tidak ditemukan"), 404
    rows = ambil_lampiran_tiket(ticket_id)
    return jsonify(
        status="success", total=len(rows),
        attachments=[lampiran_json(row) for row in rows])


@bp.get("/attachments/<int:lampiran_id>")
@login_required
def unduh_lampiran(lampiran_id):
    """Hak akses mengikuti tiket induknya: user hanya tiketnya, agent hanya
    tiket yang di-assign ke dia, manager dan super_admin semua tiket tenant."""
    row = query(
        "SELECT id, ticket_id, nama_asli, nama_simpan, mime FROM attachments WHERE id = %s",
        (lampiran_id,), one=True)
    if not row:
        abort(404)
    if not ambil_tiket(row["ticket_id"], g.user):
        abort(404)

    data = storage.baca(row["nama_simpan"])
    if data is None:
        return jsonify(status="error", message="File lampiran tidak ditemukan"), 404

    # inline untuk gambar/pdf supaya bisa dilihat langsung di browser,
    # selalu dikirim dengan nama aslinya saat diunduh
    return send_file(
        io.BytesIO(data),
        mimetype=row["mime"],
        download_name=row["nama_asli"],
        as_attachment=False,
        max_age=0)


@bp.delete("/attachments/<int:lampiran_id>")
@login_required
def hapus_lampiran(lampiran_id):
    user = g.user
    row = query(
        "SELECT id, ticket_id, nama_simpan, uploaded_by FROM attachments WHERE id = %s",
        (lampiran_id,), one=True)
    if not row:
        return jsonify(status="error", message="Lampiran tidak ditemukan"), 404
    if not ambil_tiket(row["ticket_id"], user):
        return jsonify(status="error", message="Lampiran tidak ditemukan"), 404

    # Yang boleh menghapus: pengunggah, manager, dan super_admin
    if user["role"] not in ("manager", "super_admin") and row["uploaded_by"] != user["id"]:
        return jsonify(status="error", message="Kamu tidak bisa menghapus lampiran ini"), 403

    execute("DELETE FROM attachments WHERE id = %s", (lampiran_id,))
    storage.hapus(row["nama_simpan"])
    catat(row["ticket_id"], user["tenant_id"], user["id"], "lampiran",
          "Satu lampiran dihapus")
    return jsonify(status="success", message="Lampiran dihapus")
