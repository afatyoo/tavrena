# Pembatasan percobaan login (rate limit)
# Supaya password tidak bisa ditebak berulang kali (brute force).
#
# Batasnya disimpan di tabel login_attempts di database, bukan di memori,
# karena aplikasi berjalan dengan 2 worker gunicorn: kalau disimpan di memori
# tiap worker punya hitungan sendiri dan batasnya jadi tidak akurat.

import os
import time

from .db import execute, query

# Batas bawaan: 5 percobaan gagal per 15 menit untuk satu email,
# dan 20 percobaan gagal per 15 menit untuk satu alamat IP.
BATAS_EMAIL = int(os.getenv("LOGIN_BATAS_EMAIL", "5"))
BATAS_IP = int(os.getenv("LOGIN_BATAS_IP", "20"))
JENDELA_MENIT = int(os.getenv("LOGIN_JENDELA_MENIT", "15"))


def catat_gagal(email, ip):
    execute(
        "INSERT INTO login_attempts (email, ip) VALUES (%s, %s)",
        ((email or "")[:150], (ip or "")[:64]))
    # Pembersihan dijalankan saat ada kegagalan saja, supaya login yang
    # berhasil tidak melakukan DELETE ke database setiap kali.
    bersihkan_lama()


def bersihkan_lama():
    """Hapus catatan yang sudah lewat jendela waktu supaya tabel tidak membengkak."""
    execute(
        f"DELETE FROM login_attempts WHERE dicoba_pada < (UTC_TIMESTAMP() - INTERVAL {JENDELA_MENIT} MINUTE)")


def cek_batas(email, ip):
    """Kembalikan (boleh_masuk, pesan).

    Dipanggil SEBELUM password diperiksa. Kalau dipanggil sesudahnya, akun
    yang sudah melewati batas masih bisa masuk dengan password yang benar
    pada percobaan berikutnya, sehingga brute force tetap mungkin.
    """
    per_email = query(
        f"SELECT COUNT(*) AS jumlah FROM login_attempts "
        f"WHERE email = %s AND dicoba_pada >= (UTC_TIMESTAMP() - INTERVAL {JENDELA_MENIT} MINUTE)",
        (email or "",), one=True)["jumlah"]
    if per_email >= BATAS_EMAIL:
        return False, (f"Terlalu banyak percobaan masuk untuk email ini. "
                       f"Coba lagi dalam {JENDELA_MENIT} menit.")

    if ip:
        per_ip = query(
            f"SELECT COUNT(*) AS jumlah FROM login_attempts "
            f"WHERE ip = %s AND dicoba_pada >= (UTC_TIMESTAMP() - INTERVAL {JENDELA_MENIT} MINUTE)",
            (ip,), one=True)["jumlah"]
        if per_ip >= BATAS_IP:
            return False, (f"Terlalu banyak percobaan masuk dari jaringan ini. "
                           f"Coba lagi dalam {JENDELA_MENIT} menit.")

    return True, ""


def hapus_catatan_email(email):
    """Setelah berhasil masuk, riwayat gagal untuk email itu dibersihkan."""
    execute("DELETE FROM login_attempts WHERE email = %s", ((email or "")[:150],))
