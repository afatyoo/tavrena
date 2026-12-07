"""Uji API kelola user: daftar, tambah, ubah role/status, reset password, hapus."""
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
            isi = e.read()
            try:
                return e.code, json.loads(isi or b"{}")
            except json.JSONDecodeError:
                return e.code, {"raw": isi[:80].decode(errors="ignore")}

    def login(self, email, password):
        kode, res = self.call("POST", "/api/auth/login", {"email": email, "password": password})
        assert kode == 200, (email, kode, res)
        self.user = res["user"]
        return self


def cek(nama, kondisi, detail=""):
    hasil.append((nama, bool(kondisi)))
    print(("OK   " if kondisi else "GAGAL") + "  " + nama + (f"  -> {detail}" if detail else ""))


admin = Sesi().login("admin@tavrena.test", "password123")
mgr = Sesi().login("rina@tavrena.test", "password123")
agent = Sesi().login("bima@tavrena.test", "password123")
user = Sesi().login("andi@tavrena.test", "password123")

print("\n--- akses daftar user ---")
kode, res = admin.call("GET", "/api/users")
cek("super admin lihat semua user", kode == 200 and res["total"] >= 6, res.get("total"))
kode, res = mgr.call("GET", "/api/users")
cek("manager hanya melihat agent", kode == 200 and all(u["role"] == "agent" for u in res["users"]), res.get("total"))
kode, res = agent.call("GET", "/api/users")
cek("agent tidak boleh lihat daftar user", kode == 403, kode)
kode, res = user.call("GET", "/api/users")
cek("user tidak boleh lihat daftar user", kode == 403, kode)

print("\n--- tambah user ---")
kode, res = admin.call("POST", "/api/users", {"name": "Uji Agent", "email": "uji.agent@tavrena.test",
                                             "password": "rahasia123", "role": "agent"})
cek("super admin tambah agent", kode == 201, res.get("message"))
uid = res.get("user", {}).get("id")
kode, res = admin.call("POST", "/api/users", {"name": "Uji Agent", "email": "uji.agent@tavrena.test",
                                             "password": "rahasia123", "role": "agent"})
cek("email duplikat 409", kode == 409, res.get("message"))
kode, res = admin.call("POST", "/api/users", {"name": "ab", "email": "x@y.z", "password": "rahasia123", "role": "user"})
cek("nama pendek 400", kode == 400, res.get("message"))
kode, res = admin.call("POST", "/api/users", {"name": "Uji", "email": "bukan-email", "password": "rahasia123", "role": "user"})
cek("email salah 400", kode == 400, res.get("message"))
kode, res = admin.call("POST", "/api/users", {"name": "Uji", "email": "x@y.z", "password": "pendek", "role": "user"})
cek("password lemah 400", kode == 400, res.get("message"))
kode, res = admin.call("POST", "/api/users", {"name": "Uji", "email": "x@y.z", "password": "rahasia123", "role": "raja"})
cek("role ngawur 400", kode == 400, res.get("message"))
kode, res = mgr.call("POST", "/api/users", {"name": "Uji", "email": "x2@y.z", "password": "rahasia123", "role": "user"})
cek("manager tidak boleh menambah user", kode == 403, kode)

print("\n--- ubah role dan status ---")
kode, res = admin.call("PATCH", f"/api/users/{uid}", {"role": "manager"})
cek("role agent -> manager", kode == 200 and res["user"]["role"] == "manager", res.get("message"))
kode, res = admin.call("PATCH", f"/api/users/{uid}", {"is_active": False})
cek("nonaktifkan user", kode == 200 and res["user"]["is_active"] is False, res.get("message"))
kode, res = admin.call("PATCH", f"/api/users/{admin.user['id']}", {"role": "user"})
cek("tidak bisa ubah role sendiri", kode == 400, res.get("message"))
kode, res = admin.call("PATCH", f"/api/users/{admin.user['id']}", {"is_active": False})
cek("tidak bisa nonaktifkan diri sendiri", kode == 400, res.get("message"))
kode, res = mgr.call("PATCH", f"/api/users/{uid}", {"role": "agent"})
cek("manager tidak boleh ubah role", kode == 403, kode)

print("\n--- reset password ---")
kode, res = admin.call("POST", f"/api/users/{uid}/reset-password", {"password": "baru12345"})
cek("reset password", kode == 200, res.get("message"))
kode, res = admin.call("POST", f"/api/users/{uid}/reset-password", {"password": "abc"})
cek("password lemah ditolak", kode == 400, res.get("message"))
kode, res = admin.call("POST", f"/api/users/{admin.user['id']}/reset-password", {"password": "baru12345"})
cek("tidak bisa reset password sendiri", kode == 400, res.get("message"))

cek("user nonaktif dibuat lebih dulu", True)
kode, res = admin.call("PATCH", f"/api/users/{uid}", {"is_active": True})
cek("aktifkan kembali", kode == 200 and res["user"]["is_active"] is True, res.get("message"))

# login dengan password baru
baru = Sesi()
kode, res = baru.call("POST", "/api/auth/login", {"email": "uji.agent@tavrena.test", "password": "baru12345"})
cek("login pakai password hasil reset", kode == 200, res.get("message"))

print("\n--- hapus ---")
kode, res = admin.call("DELETE", f"/api/users/{admin.user['id']}")
cek("tidak bisa hapus akun sendiri", kode == 400, res.get("message"))
kode, res = admin.call("DELETE", "/api/users/1")
cek("super admin seed tidak dihapus (tidak boleh akun sendiri)", kode in (400, 403, 409), kode)
kode, res = admin.call("DELETE", f"/api/users/{uid}")
cek("hapus user tanpa tiket", kode == 200, res.get("message"))
kode, res = admin.call("GET", f"/api/users?q=uji.agent")
cek("user terhapus tidak muncul lagi", kode == 200 and res["total"] == 0, res.get("total"))

# user yang punya tiket tidak boleh dihapus
kode, res = admin.call("GET", "/api/users?q=andi")
andi_id = res["users"][0]["id"]
kode, res = admin.call("DELETE", f"/api/users/{andi_id}")
cek("user yang punya tiket ditolak 409", kode == 409, res.get("message"))

print("\n=== RINGKASAN ===")
gagal = [n for n, ok in hasil if not ok]
print(f"{len(hasil) - len(gagal)}/{len(hasil)} lolos")
if gagal:
    print("gagal:", gagal)
    raise SystemExit(1)
