# Koneksi MySQL dan helper query (issue #24)
# Semua query memakai parameter %s supaya aman dari SQL injection.

import datetime
import os
import time

import mysql.connector


def get_connection(retries=10, delay=3):
    """Buka koneksi baru. Saat container baru jalan, MySQL butuh waktu siap,
    jadi koneksi dicoba ulang beberapa kali."""
    last_error = None
    for _ in range(retries):
        try:
            conn = mysql.connector.connect(
                host=os.getenv("DB_HOST", "localhost"),
                port=int(os.getenv("DB_PORT", "3306")),
                user=os.getenv("DB_USER", "root"),
                password=os.getenv("DB_PASSWORD") or os.getenv("DB_ROOT_PASSWORD", ""),
                database=os.getenv("DB_NAME", "tavrena"),
                charset="utf8mb4",
                collation="utf8mb4_unicode_ci",
            )
            # Semua waktu dibaca sebagai UTC, jadi created_at bisa dikirim ke
            # browser dalam ISO 8601 dan dihitung mundur dengan benar (WIB = +7).
            conn.cursor().execute("SET time_zone = '+00:00'")
            return conn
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
    """Ubah datetime jadi string ISO 8601 UTC supaya bisa dikirim sebagai JSON.
    Contoh: 2026-12-07T13:42:11Z. Browser tinggal new Date() untuk menghitung
    "3 jam lalu" tanpa perlu tahu zona waktu server."""
    if row is None:
        return None
    out = {}
    for key, value in row.items():
        if isinstance(value, datetime.datetime):
            out[key] = value.strftime("%Y-%m-%dT%H:%M:%SZ")
        elif isinstance(value, datetime.date):
            out[key] = value.isoformat()
        elif isinstance(value, datetime.timedelta):
            out[key] = str(value)
        else:
            out[key] = value
    return out
