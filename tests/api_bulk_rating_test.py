"""Uji aksi massal tiket dan rating kepuasan."""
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
user2 = Sesi().login("dewi@tavrena.test")
mgr = Sesi().login("rina@tavrena.test")
agent = Sesi().login("bima@tavrena.test")

# tiga tiket untuk diuji massal
ids = []
for i in range(3):
    kode, res = user.call("POST", "/api/tickets", {
        "title": f"Uji massal {i}", "description": f"Tiket untuk uji aksi massal nomor {i}.", "impact": "Medium"})
    ids.append(res["ticket"]["id"])

print("\n--- aksi massal: validasi ---")
kode, res = mgr.call("POST", "/api/tickets/bulk", {"action": "hapus", "ids": ids})
cek("aksi tidak dikenal 400", kode == 400, res.get("message"))
kode, res = mgr.call("POST", "/api/tickets/bulk", {"action": "status", "ids": []})
cek("tanpa tiket 400", kode == 400, res.get("message"))
kode, res = mgr.call("POST", "/api/tickets/bulk", {"action": "status", "ids": ids, "status": "Hilang"})
cek("status tidak valid 400", kode == 400, res.get("message"))
kode, res = user.call("POST", "/api/tickets/bulk", {"action": "status", "ids": ids, "status": "Complete"})
cek("user tidak boleh aksi massal", kode == 403, res.get("message"))
kode, res = agent.call("POST", "/api/tickets/bulk", {"action": "assign", "ids": ids, "agent_id": 4})
cek("agent tidak boleh assign massal", kode == 403, res.get("message"))

print("\n--- aksi massal: status ---")
kode, res = mgr.call("POST", "/api/tickets/bulk", {"action": "status", "ids": ids, "status": "Complete"})
cek("status massal 200", kode == 200 and res["jumlah"] == 3, res.get("message"))
semua_complete = all(
    mgr.call("GET", f"/api/tickets/{t}")[1]["ticket"]["status"] == "Complete" for t in ids)
cek("semua tiket jadi Complete", semua_complete, "3 tiket")

print("\n--- aksi massal: assign ---")
kode, res = mgr.call("POST", "/api/tickets/bulk", {"action": "assign", "ids": ids, "agent_id": 4})
cek("assign massal 200", kode == 200, res.get("message"))
agen = [mgr.call("GET", f"/api/tickets/{t}")[1]["ticket"]["agent"]["id"] for t in ids]
cek("semua tiket ke Sari", agen == [4, 4, 4], agen)
kode, res = mgr.call("POST", "/api/tickets/bulk", {"action": "assign", "ids": ids, "agent_id": 5})
cek("assign ke user biasa 400", kode == 400, res.get("message"))

print("\n--- rating kepuasan ---")
TID = ids[0]
kode, res = user.call("POST", f"/api/tickets/{TID}/rating", {"satisfaction": 5})
cek("rating tiket Complete 200", kode == 200, res.get("message"))
kode, res = mgr.call("GET", f"/api/tickets/{TID}")
cek("nilai tersimpan", res["ticket"]["satisfaction"] == 5, res["ticket"]["satisfaction"])
kode, res = user.call("POST", f"/api/tickets/{TID}/rating", {"satisfaction": 4, "note": "Cepat ditangani"})
cek("bisa menilai ulang", kode == 200 and res["ticket"]["satisfaction"] == 4, res["ticket"]["satisfaction"])
cek("catatan tersimpan", res["ticket"]["satisfaction_note"] == "Cepat ditangani", res["ticket"]["satisfaction_note"])
kode, res = user.call("POST", f"/api/tickets/{TID}/rating", {"satisfaction": 9})
cek("nilai di luar 1-5 ditolak", kode == 400, res.get("message"))
kode, res = user.call("POST", f"/api/tickets/{TID}/rating", {"satisfaction": "lima"})
cek("nilai bukan angka ditolak", kode == 400, res.get("message"))
kode, res = user2.call("POST", f"/api/tickets/{TID}/rating", {"satisfaction": 3})
cek("bukan pembuat tiket 404", kode == 404, kode)
kode, res = mgr.call("POST", f"/api/tickets/{TID}/rating", {"satisfaction": 3})
cek("manager bukan pembuat ditolak", kode in (403, 404), kode)

kode, res = mgr.call("POST", "/api/tickets/bulk", {"action": "status", "ids": [TID], "status": "Open"})
kode, res = user.call("POST", f"/api/tickets/{TID}/rating", {"satisfaction": 5})
cek("rating saat belum Complete ditolak", kode == 400, res.get("message"))

print("\n--- statistik rating ---")
kode, res = mgr.call("GET", "/api/tickets/stats")
cek("stats punya rating", "rating" in res and "rata_rata" in res["rating"], res.get("rating"))

print("\n--- aksi massal: hapus ---")
kode, res = mgr.call("POST", "/api/tickets/bulk", {"action": "delete", "ids": ids})
cek("hapus massal 200", kode == 200 and res["jumlah"] == 3, res.get("message"))
sisa = [mgr.call("GET", f"/api/tickets/{t}")[0] for t in ids]
cek("semua tiket terhapus", sisa == [404, 404, 404], sisa)

print("\n--- tiket tidak ada akses dilewati ---")
kode, res = mgr.call("POST", "/api/tickets/bulk", {"action": "status", "ids": [999999], "status": "Open"})
cek("id tidak dikenal dibalas 404", kode == 404, res.get("message"))

print("\n=== RINGKASAN ===")
gagal = [n for n, ok in hasil if not ok]
print(f"{len(hasil) - len(gagal)}/{len(hasil)} lolos")
if gagal:
    print("gagal:", gagal)
    raise SystemExit(1)
