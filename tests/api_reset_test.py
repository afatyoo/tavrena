"""Uji alur lupa password: minta tautan, cek token, atur password baru."""
import json
import re
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from subprocess import run

BASE = "http://localhost:8000"
hasil = []


class Sesi:
    def __init__(self):
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(CookieJar()))

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(BASE + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with self.opener.open(req) as res:
                return res.status, json.loads(res.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")


def cek(nama, kondisi, detail=""):
    hasil.append((nama, bool(kondisi)))
    print(("OK   " if kondisi else "GAGAL") + "  " + nama + (f"  -> {detail}" if detail else ""))


def db(sql):
    return run(["docker", "compose", "exec", "-T", "db", "sh", "-c",
                f'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" tavrena -e "{sql}"'],
               capture_output=True, text=True)


def token_terakhir(email):
    """Ambil token asli dari log aplikasi (di lokal SMTP kosong, link dicetak)."""
    r = run(["docker", "compose", "logs", "--tail=200", "app"],
            capture_output=True, text=True)
    cocok = re.findall(rf"reset-password\.html\?token=([A-Za-z0-9_\-]+) untuk {re.escape(email)}", r.stdout)
    if not cocok:
        cocok = re.findall(r"reset-password\.html\?token=([A-Za-z0-9_\-]+)", r.stdout)
    return cocok[-1] if cocok else None


EMAIL = "andi@tavrena.test"
db("DELETE FROM password_resets")

print("\n--- minta tautan ---")
s = Sesi()
kode, res = s.call("POST", "/api/auth/forgot-password", {"email": EMAIL})
cek("permintaan 200 dengan pesan umum", kode == 200 and "Kalau email itu terdaftar" in res["message"], res.get("message"))
kode, res = s.call("POST", "/api/auth/forgot-password", {"email": "tidak.ada@tavrena.test"})
cek("email tidak terdaftar dibalas sama", kode == 200 and "Kalau email itu terdaftar" in res["message"], "tidak membocorkan")
kode, res = s.call("POST", "/api/auth/forgot-password", {"email": "bukan-email"})
cek("format email salah 400", kode == 400, res.get("message"))

token = token_terakhir(EMAIL)
cek("token dibuat", bool(token), (token or "")[:12] + "..." if token else "-")

print("\n--- token di database berupa hash, bukan teks asli ---")
baris = db('SELECT token_hash FROM password_resets ORDER BY id DESC LIMIT 1')
cek("token asli tidak tersimpan", token not in baris.stdout, "hash sha256")

print("\n--- cek token ---")
kode, res = s.call("GET", f"/api/auth/reset-password/check?token={token}")
cek("token valid", kode == 200, res.get("message"))
kode, res = s.call("GET", "/api/auth/reset-password/check?token=salah")
cek("token salah ditolak", kode == 400, res.get("message"))

print("\n--- atur password baru ---")
kode, res = s.call("POST", "/api/auth/reset-password",
                   {"token": token, "password": "pendek", "ulangi": "pendek"})
cek("password lemah 400", kode == 400, res.get("message"))
kode, res = s.call("POST", "/api/auth/reset-password",
                   {"token": token, "password": "baru12345", "ulangi": "beda12345"})
cek("ulangi tidak sama 400", kode == 400, res.get("message"))
kode, res = s.call("POST", "/api/auth/reset-password",
                   {"token": token, "password": "baru12345", "ulangi": "baru12345"})
cek("password baru tersimpan", kode == 200, res.get("message"))

print("\n--- login dengan password baru ---")
baru = Sesi()
kode, res = baru.call("POST", "/api/auth/login", {"email": EMAIL, "password": "baru12345"})
cek("login password baru 200", kode == 200, res.get("message"))
kode, res = Sesi().call("POST", "/api/auth/login", {"email": EMAIL, "password": "password123"})
cek("password lama tidak berlaku", kode == 401, kode)

print("\n--- token sekali pakai ---")
kode, res = s.call("POST", "/api/auth/reset-password",
                   {"token": token, "password": "lagi12345", "ulangi": "lagi12345"})
cek("token tidak bisa dipakai dua kali", kode == 400, res.get("message"))

print("\n--- tautan lama batal saat minta baru ---")
db("DELETE FROM password_resets")
s.call("POST", "/api/auth/forgot-password", {"email": EMAIL})
t1 = token_terakhir(EMAIL)
s.call("POST", "/api/auth/forgot-password", {"email": EMAIL})
t2 = token_terakhir(EMAIL)
kode, res = s.call("GET", f"/api/auth/reset-password/check?token={t1}")
cek("token pertama batal", kode == 400, res.get("message"))
kode, res = s.call("GET", f"/api/auth/reset-password/check?token={t2}")
cek("token terbaru berlaku", kode == 200, res.get("message"))

print("\n--- kembalikan password seed ---")
kode, res = s.call("POST", "/api/auth/reset-password",
                   {"token": t2, "password": "password123", "ulangi": "password123"})
cek("password dikembalikan", kode == 200, res.get("message"))
kode, res = Sesi().call("POST", "/api/auth/login", {"email": EMAIL, "password": "password123"})
cek("login dengan password seed", kode == 200, kode)
db("DELETE FROM password_resets")

print("\n=== RINGKASAN ===")
gagal = [n for n, ok in hasil if not ok]
print(f"{len(hasil) - len(gagal)}/{len(hasil)} lolos")
if gagal:
    print("gagal:", gagal)
    raise SystemExit(1)
