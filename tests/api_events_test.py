"""Uji riwayat aktivitas tiket dan ekspor CSV."""
import json
import urllib.error
import urllib.parse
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

    def mentah(self, path):
        with self.opener.open(BASE + path) as res:
            return res.status, res.read(), dict(res.headers)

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

print("\n--- riwayat aktivitas ---")
kode, res = user.call("POST", "/api/tickets", {
    "title": "Uji riwayat", "description": "Memastikan setiap aksi tercatat.", "impact": "Medium"})
tiket = res["ticket"]
TID = tiket["id"]
agent_id = tiket["agent"]["id"]
agent = Sesi().login("bima@tavrena.test" if agent_id == 3 else "sari@tavrena.test")

kode, res = user.call("GET", f"/api/tickets/{TID}/events")
jenis = [e["kind"] for e in res["events"]]
cek("tiket baru punya event 'tiket'", jenis == ["tiket"], jenis)
cek("event menyebut pelaku", res["events"][0]["pelaku"] == user.user["name"], res["events"][0]["pelaku"])

agent.call("POST", f"/api/tickets/{TID}/messages", {"body": "Sudah kami cek."})
agent.call("PATCH", f"/api/tickets/{TID}/status", {"status": "Pending"})
mgr.call("PATCH", f"/api/tickets/{TID}/severity", {"severity": "High"})
mgr.call("PATCH", f"/api/tickets/{TID}/assign", {"agent_id": 4})

kode, res = user.call("GET", f"/api/tickets/{TID}/events")
jenis = [e["kind"] for e in res["events"]]
cek("status tercatat", "status" in jenis, jenis)
cek("triase tercatat", "triase" in jenis, jenis)
cek("assign tercatat", "assign" in jenis, jenis)
cek("urutan kronologis", jenis[0] == "tiket" and len(jenis) == 4, jenis)
kode, res = user2.call("GET", f"/api/tickets/{TID}/events")
cek("user lain tidak bisa lihat riwayat", kode == 404, kode)
kode, res = Sesi().call("GET", f"/api/tickets/{TID}/events")
cek("tanpa login 401", kode == 401, kode)

print("\n--- ekspor CSV ---")
kode, isi, header = mgr.mentah("/api/tickets/export.csv")
teks = isi.decode("utf-8")
cek("ekspor 200", kode == 200, kode)
cek("content-type csv", "text/csv" in header.get("Content-Type", ""), header.get("Content-Type"))
cek("dikirim sebagai lampiran", "attachment" in header.get("Content-Disposition", ""),
    header.get("Content-Disposition"))
cek("ada BOM UTF-8", isi.startswith("\ufeff".encode()), "ya")
baris = teks.strip().splitlines()
cek("ada header kolom", baris[0].lstrip("\ufeff").startswith("ID;Judul;Severity"), baris[0][:40])
cek("jumlah baris sesuai data", len(baris) > 5, len(baris))
cek("tiket uji ikut terekspor", any("Uji riwayat" in b for b in baris), "ya")

kode, isi, _ = mgr.mentah("/api/tickets/export.csv?status=Open")
baris_open = isi.decode("utf-8").strip().splitlines()
cek("filter status ikut terbawa", all(";Open;" in b for b in baris_open[1:]), f"{len(baris_open)-1} baris")

kode, isi, _ = mgr.mentah(f"/api/tickets/export.csv?q={urllib.parse.quote('Uji riwayat')}")
baris_q = isi.decode("utf-8").lstrip("\ufeff").strip().splitlines()
cek("pencarian ikut terbawa",
    len(baris_q) >= 2 and all("Uji riwayat" in b for b in baris_q[1:]),
    f"{len(baris_q)-1} tiket cocok")

kode, res = user.call("GET", "/api/tickets/export.csv")
cek("user biasa tidak boleh ekspor", kode == 403, res.get("message"))

print("\n--- bersih-bersih ---")
mgr.call("DELETE", f"/api/tickets/{TID}")
kode, res = mgr.call("GET", f"/api/tickets/{TID}/events")
cek("riwayat ikut terhapus bersama tiket", kode == 404, kode)

print("\n=== RINGKASAN ===")
gagal = [n for n, ok in hasil if not ok]
print(f"{len(hasil) - len(gagal)}/{len(hasil)} lolos")
if gagal:
    print("gagal:", gagal)
    raise SystemExit(1)
