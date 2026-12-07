# Koneksi MySQL dan helper query (issue #24)
# Semua query memakai parameter %s supaya aman dari SQL injection.

import os
import time

import mysql.connector


def get_connection(retries=10, delay=3):
    """Buka koneksi baru. Saat container baru jalan, MySQL butuh waktu siap,
    jadi koneksi dicoba ulang beberapa kali."""
    last_error = None
    for _ in range(retries):
        try:
            return mysql.connector.connect(
                host=os.getenv("DB_HOST", "localhost"),
                port=int(os.getenv("DB_PORT", "3306")),
                user=os.getenv("DB_USER", "root"),
                password=os.getenv("DB_PASSWORD") or os.getenv("DB_ROOT_PASSWORD", ""),
                database=os.getenv("DB_NAME", "tavrena"),
                charset="utf8mb4",
                collation="utf8mb4_unicode_ci",
            )
        except mysql.connector.Error as e:
            last_error = e
            time.sleep(delay)
    raise last_error


def query(sql, params=(), one=False):
    """Jalankan SELECT dan kembalikan list of dict (atau satu dict)."""
    conn = get_connection(retries=1)
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        rows = cur.fetchall()
        return (rows[0] if rows else None) if one else rows
    finally:
        conn.close()


def execute(sql, params=()):
    """Jalankan INSERT, UPDATE, atau DELETE. Mengembalikan id baru dan jumlah baris."""
    conn = get_connection(retries=1)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid, cur.rowcount
    finally:
        conn.close()


def to_json(row):
    """Ubah datetime jadi string ISO supaya bisa dikirim sebagai JSON."""
    if row is None:
        return None
    out = {}
    for key, value in row.items():
        out[key] = value.isoformat(sep=" ") if hasattr(value, "isoformat") else value
    return out
