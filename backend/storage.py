# Penyimpanan file lampiran
# Dipisah dari backend/attachments.py supaya bisa dipakai juga oleh modul
# tiket (mis. saat tiket dihapus, file lampirannya ikut dibersihkan) tanpa
# menimbulkan impor melingkar.

import os

from werkzeug.utils import safe_join

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "/data/uploads")


def folder_siap():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    return UPLOAD_DIR


def simpan(nama_simpan, isi):
    """Tulis file ke folder unggahan. Nama file sudah diacak pemanggil."""
    folder_siap()
    jalur = safe_join(UPLOAD_DIR, nama_simpan)
    with open(jalur, "wb") as f:
        f.write(isi)
    return jalur


def baca(nama_simpan):
    jalur = safe_join(UPLOAD_DIR, nama_simpan)
    if not jalur or not os.path.isfile(jalur):
        return None
    with open(jalur, "rb") as f:
        return f.read()


def hapus(nama_simpan):
    """Hapus satu file. Tidak melempar error kalau file sudah tidak ada."""
    jalur = safe_join(UPLOAD_DIR, nama_simpan)
    if jalur and os.path.isfile(jalur):
        try:
            os.remove(jalur)
        except OSError:
            pass


def hapus_semua_tiket(ticket_id):
    """Hapus seluruh file lampiran milik satu tiket.

    Dipanggil sebelum baris tiket dihapus, karena setelah dihapus baris
    lampiran ikut hilang lewat ON DELETE CASCADE sehingga nama file di disk
    tidak bisa diketahui lagi dan menjadi sampah.
    """
    from .db import query

    rows = query("SELECT nama_simpan FROM attachments WHERE ticket_id = %s", (ticket_id,))
    for row in rows:
        hapus(row["nama_simpan"])
    return len(rows)
