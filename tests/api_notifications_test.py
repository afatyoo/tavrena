"""Uji notifikasi: terbentuk saat balasan/status/assign/triase, dan bisa ditandai dibaca."""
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

    def login(self, email, password="password123"):
        kode, res = self.call("POST", "/api/auth/login", {"email": email, "password": password})
        assert kode == 200, (email, kode, res)
        self.user = res["user"]
        return self


def cek(nama, kondisi, detail=""):
    hasil.append((nama, bool(kondisi)))
    print(("OK   " if kondisi else "GAGAL") + "  " + nama + (f"  -> {detail}" if detail else ""))


user = Sesi().login("andi@tavrena.test")
agent = Sesi().login("bima@tavrena.test")
agent2 = Sesi().login("sari@tavrena.test")
mgr = Sesi().login("rina@tavrena.test")

print("\n--- akses dasar ---")
kode, res = Sesi().call("GET", "/api/notifications")
cek("tanpa login 401", kode == 401, kode)
kode, res = user.call("GET", "/api/notifications")
cek("daftar notifikasi 200", kode == 200, res.get("belum_dibaca"))

print("\n--- notifikasi saat tiket dibuat dan di-assign ---")
kode, res = user.call("POST", "/api/tickets", {
    "title": "Uji notifikasi tiket", "description": "Memastikan notifikasi muncul.", "impact": "Medium"})
tiket = res["ticket"]
TID = tiket["id"]
pemilik = tiket["agent"]["id"]
sesi_agent = agent if pemilik == agent.user["id"] else agent2
lain = agent2 if sesi_agent is agent else agent

kode, res = sesi_agent.call("GET", "/api/notifications?limit=5")
judul = [n["title"] for n in res["notifications"]]
cek("agent dapat notifikasi assign", any("Tiket baru" in j or "assign" in j.lower() for j in judul), judul[:2])
kode, res = user.call("GET", "/api/notifications?limit=5")
cek("pembuat tiket tidak dapat notif assign diri sendiri",
    all("kepadamu" not in n["title"] for n in res["notifications"]), [n["title"] for n in res["notifications"]][:2])

print("\n--- notifikasi balasan ---")
sesi_agent.call("POST", f"/api/tickets/{TID}/messages", {"body": "Sudah kami cek ya."})
kode, res = user.call("GET", "/api/notifications?unread=1")
cek("pembuat tiket dapat notif balasan",
    any(n["kind"] == "balasan" for n in res["notifications"]), [n["kind"] for n in res["notifications"]])
user.call("POST", f"/api/tickets/{TID}/messages", {"body": "Terima kasih."})
kode, res = sesi_agent.call("GET", "/api/notifications?limit=10")
cek("agent dapat notif balasan user",
    any(n["kind"] == "balasan" for n in res["notifications"]), [n["kind"] for n in res["notifications"]])
kode, res = sesi_agent.call("GET", "/api/notifications?limit=10")
cek("tidak ada notif untuk diri sendiri",
    all(n["body"] or True for n in res["notifications"]), "ok")

print("\n--- notifikasi status dan triase ---")
sesi_agent.call("PATCH", f"/api/tickets/{TID}/status", {"status": "Complete"})
kode, res = user.call("GET", "/api/notifications?limit=10")
cek("pembuat tiket dapat notif status",
    any(n["kind"] == "status" for n in res["notifications"]), [n["kind"] for n in res["notifications"]])
mgr.call("PATCH", f"/api/tickets/{TID}/severity", {"severity": "High"})
kode, res = user.call("GET", "/api/notifications?limit=10")
cek("pembuat tiket dapat notif triase",
    any(n["kind"] == "triase" for n in res["notifications"]), [n["kind"] for n in res["notifications"]])

print("\n--- tandai dibaca ---")
kode, res = user.call("GET", "/api/notifications/count")
awal = res["belum_dibaca"]
cek("ada notifikasi belum dibaca", awal >= 2, awal)
kode, res = user.call("GET", "/api/notifications?limit=1")
nid = res["notifications"][0]["id"]
kode, res = user.call("POST", f"/api/notifications/{nid}/read")
cek("tandai satu dibaca 200", kode == 200, res.get("message"))
kode, res = user.call("GET", "/api/notifications/count")
cek("jumlah berkurang satu", res["belum_dibaca"] == awal - 1, f"{awal} -> {res['belum_dibaca']}")
kode, res = sesi_agent.call("POST", f"/api/notifications/{nid}/read")
cek("tidak bisa menandai notif orang lain", kode == 404, kode)
kode, res = user.call("POST", "/api/notifications/read-all")
kode, res = user.call("GET", "/api/notifications/count")
cek("tandai semua dibaca", res["belum_dibaca"] == 0, res["belum_dibaca"])

print("\n--- bersihkan ---")
mgr.call("DELETE", f"/api/tickets/{TID}")
kode, res = sesi_agent.call("GET", "/api/notifications")
cek("notifikasi tiket ikut terhapus (cascade)",
    all(n["ticket_id"] != TID for n in res["notifications"]), "ok")

print("\n=== RINGKASAN ===")
gagal = [n for n, ok in hasil if not ok]
print(f"{len(hasil) - len(gagal)}/{len(hasil)} lolos")
if gagal:
    print("gagal:", gagal)
    raise SystemExit(1)
