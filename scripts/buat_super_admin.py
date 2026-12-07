"""Buat atau ubah satu akun menjadi super admin.

Dipakai dari dalam container, contoh:

    docker compose exec app python scripts/buat_super_admin.py \
        afatyo.ajeung@gmail.com "Muhammad Afatyo Ikhsan"

Kalau password tidak ditulis, skrip membuat password acak dan menampilkannya
sekali di terminal. Kalau emailnya sudah terdaftar, akun itu yang diubah
(role jadi super_admin, email dianggap terverifikasi, akun diaktifkan).
"""

import os
import secrets
import string
import sys

# Supaya skrip bisa dijalankan langsung dari folder mana pun di dalam container
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from werkzeug.security import generate_password_hash  # noqa: E402

from backend.db import execute, query  # noqa: E402

TENANT_ID = 1  # sama dengan DEFAULT_TENANT di backend/auth.py


def password_acak(panjang=16):
    """Password acak yang pasti memenuhi aturan: ada huruf dan angka."""
    huruf = string.ascii_letters
    angka = string.digits
    semua = huruf + angka
    isi = [secrets.choice(huruf), secrets.choice(angka)]
    isi += [secrets.choice(semua) for _ in range(panjang - 2)]
    secrets.SystemRandom().shuffle(isi)
    return "".join(isi)


def main():
    if len(sys.argv) < 3:
        print(__doc__.strip())
        return 1

    email = sys.argv[1].strip().lower()
    nama = sys.argv[2].strip()
    password = sys.argv[3] if len(sys.argv) > 3 else password_acak()

    if "@" not in email:
        print("Email tidak valid")
        return 1
    if len(password) < 8 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        print("Password minimal 8 karakter, harus ada huruf dan angka")
        return 1

    tenant = query("SELECT id, name FROM tenants WHERE id = %s", (TENANT_ID,), one=True)
    if not tenant:
        print(f"Tenant id {TENANT_ID} belum ada. Jalankan database/seed.sql dulu.")
        return 1

    lama = query(
        "SELECT id, role FROM users WHERE tenant_id = %s AND email = %s",
        (TENANT_ID, email), one=True)

    if lama:
        execute(
            "UPDATE users SET role = 'super_admin', is_verified = 1, is_active = 1, "
            "verify_token = NULL, password_hash = %s WHERE id = %s",
            (generate_password_hash(password), lama["id"]))
        print(f"Akun id {lama['id']} ({email}) diubah dari {lama['role']} jadi super_admin.")
    else:
        user_id, _ = execute(
            "INSERT INTO users (tenant_id, name, email, password_hash, role, is_verified, is_active) "
            "VALUES (%s, %s, %s, %s, 'super_admin', 1, 1)",
            (TENANT_ID, nama, email, generate_password_hash(password)))
        print(f"Akun super_admin dibuat dengan id {user_id}.")

    print(f"Email    : {email}")
    print(f"Password : {password}")
    print("Simpan password ini, lalu segera ganti kalau fitur ubah password sudah ada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
