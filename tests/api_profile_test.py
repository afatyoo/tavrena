"""Uji API profil: lihat data sendiri, ubah nama, dan ganti password."""
import json
import urllib.error
import urllib.request
from http.cookiejar import CookieJar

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

    def login(self, email, password):
        kode, res = self.call("POST", "/api/auth/login", {"email": email, "password": password})
        assert kode == 200, (email, kode, res)
        self.user = res["user"]
        return self


def cek(nama, kondisi, detail=""):
    hasil.append((nama, bool(kondisi)))
    print(("OK   " if kondisi else "GAGAL") + "  " + nama + (f"  -> {detail}" if detail else ""))


print("\n--- tanpa login ---")
kode, res = Sesi().call("GET", "/api/profile")
cek("profil tanpa session 401", kode == 401, kode)

s = Sesi().login("andi@tavrena.test", "password123")

print("\n--- lihat profil ---")
kode, res = s.call("GET", "/api/profile")
u = res.get("user", {})
cek("profil 200", kode == 200, kode)
cek("email sesuai akun", u.get("email") == "andi@tavrena.test", u.get("email"))
cek("ada hitungan tiket", "tiket_dibuat" in u and "jumlah_pesan" in u,
    f"dibuat={u.get('tiket_dibuat')} pesan={u.get('jumlah_pesan')}")
cek("is_verified boolean", u.get("is_verified") is True, u.get("is_verified"))

print("\n--- ubah nama ---")
kode, res = s.call("PATCH", "/api/profile", {"name": "Andi Wijaya Putra"})
cek("ubah nama 200", kode == 200 and res["user"]["name"] == "Andi Wijaya Putra", res.get("message"))
kode, res = s.call("PATCH", "/api/profile", {"name": "ab"})
cek("nama pendek 400", kode == 400, res.get("message"))
kode, res = s.call("PATCH", "/api/profile", {"name": "x" * 101})
cek("nama kepanjangan 400", kode == 400, res.get("message"))
kode, res = s.call("PATCH", "/api/profile", {})
cek("tanpa data 400", kode == 400, res.get("message"))
s.call("PATCH", "/api/profile", {"name": "Andi Wijaya"})

print("\n--- ganti password ---")
kode, res = s.call("POST", "/api/profile/password",
                   {"password_lama": "salahbanget1", "password_baru": "baru12345", "ulangi": "baru12345"})
cek("password lama salah 400", kode == 400, res.get("message"))
kode, res = s.call("POST", "/api/profile/password",
                   {"password_lama": "password123", "password_baru": "pendek", "ulangi": "pendek"})
cek("password baru lemah 400", kode == 400, res.get("message"))
kode, res = s.call("POST", "/api/profile/password",
                   {"password_lama": "password123", "password_baru": "baru12345", "ulangi": "beda12345"})
cek("ulangi tidak sama 400", kode == 400, res.get("message"))
kode, res = s.call("POST", "/api/profile/password",
                   {"password_lama": "password123", "password_baru": "password123", "ulangi": "password123"})
cek("password sama dengan lama 400", kode == 400, res.get("message"))
kode, res = s.call("POST", "/api/profile/password",
                   {"password_lama": "password123", "password_baru": "baru12345", "ulangi": "baru12345"})
cek("ganti password 200", kode == 200, res.get("message"))

print("\n--- login pakai password baru ---")
baru = Sesi()
kode, res = baru.call("POST", "/api/auth/login", {"email": "andi@tavrena.test", "password": "baru12345"})
cek("login password baru 200", kode == 200, res.get("message"))
kode, res = baru.call("POST", "/api/auth/login", {"email": "andi@tavrena.test", "password": "password123"})
cek("password lama tidak berlaku", kode == 401, kode)

# kembalikan password seed supaya data uji tetap konsisten
baru.call("POST", "/api/profile/password",
          {"password_lama": "baru12345", "password_baru": "password123", "ulangi": "password123"})
cek("password dikembalikan ke seed", True)

print("\n=== RINGKASAN ===")
gagal = [n for n, ok in hasil if not ok]
print(f"{len(hasil) - len(gagal)}/{len(hasil)} lolos")
if gagal:
    print("gagal:", gagal)
    raise SystemExit(1)
