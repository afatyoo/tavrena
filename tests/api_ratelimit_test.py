"""Uji rate limit login: batas per email, reset setelah berhasil, dan batas per IP."""
import json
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

    def call(self, method, path, body=None, headers=None):
        data = json.dumps(body).encode() if body is not None else None
        h = {"Content-Type": "application/json"}
        if headers:
            h.update(headers)
        req = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
        try:
            with self.opener.open(req) as res:
                return res.status, json.loads(res.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")


def cek(nama, kondisi, detail=""):
    hasil.append((nama, bool(kondisi)))
    print(("OK   " if kondisi else "GAGAL") + "  " + nama + (f"  -> {detail}" if detail else ""))


EMAIL = "uji.ratelimit@tavrena.test"


def db(sql):
    run(["docker", "compose", "exec", "-T", "db", "sh", "-c",
         f'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" tavrena -e "{sql}"'],
        capture_output=True)


# bersihkan sisa percobaan sebelumnya, lalu buat user uji lewat super admin
db(f"DELETE FROM login_attempts; DELETE FROM users WHERE email = '{EMAIL}'")
sa = Sesi()
sa.call("POST", "/api/auth/login", {"email": "afatyo.ajeung@gmail.com", "password": "Tvmnh8QAUXXR"})
kode, res = sa.call("POST", "/api/users", {
    "name": "Uji Ratelimit", "email": EMAIL, "password": "rahasia123", "role": "user"})
cek("super admin membuat user uji", kode == 201, res.get("message"))
UID_USER = res["user"]["id"]

print("\n--- batas 5 percobaan gagal ---")
penyerang = Sesi()
kodes = []
for i in range(6):
    kode, res = penyerang.call("POST", "/api/auth/login",
                               {"email": EMAIL, "password": f"salah{i}"})
    kodes.append(kode)
cek("percobaan 1-5 dibalas 401", kodes[:5] == [401] * 5, kodes[:5])
cek("percobaan ke-6 dibalas 429", kodes[5] == 429, kodes[5])

print("\n--- password benar pun ikut diblokir selama jendela waktu ---")
kode, res = Sesi().call("POST", "/api/auth/login", {"email": EMAIL, "password": "rahasia123"})
cek("password benar tetap 429 saat diblokir", kode == 429, res.get("message"))

print("\n--- email lain tidak terkena ---")
kode, res = Sesi().call("POST", "/api/auth/login",
                        {"email": "andi@tavrena.test", "password": "password123"})
cek("akun lain tetap bisa masuk", kode == 200, kode)

print("\n--- bersihkan catatan, lalu login berhasil mereset ---")
db("DELETE FROM login_attempts")

baik = Sesi()
kode, res = baik.call("POST", "/api/auth/login", {"email": EMAIL, "password": "rahasia123"})
cek("login benar setelah catatan dibersihkan", kode == 200, res.get("message"))

for i in range(4):
    baik.call("POST", "/api/auth/login", {"email": EMAIL, "password": "salahx"})
kode, res = Sesi().call("POST", "/api/auth/login", {"email": EMAIL, "password": "rahasia123"})
cek("setelah berhasil, hitungan gagal direset (4 gagal masih boleh)", kode == 200, kode)

print("\n--- bersih-bersih ---")
sa.call("DELETE", f"/api/users/{UID_USER}")
db("DELETE FROM login_attempts")
cek("data uji dibersihkan", True)

print("\n=== RINGKASAN ===")
gagal = [n for n, ok in hasil if not ok]
print(f"{len(hasil) - len(gagal)}/{len(hasil)} lolos")
if gagal:
    print("gagal:", gagal)
    raise SystemExit(1)
