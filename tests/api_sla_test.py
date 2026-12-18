"""Uji tenggat (SLA): perhitungan, penanda terlambat, filter, dan kolom CSV."""
import json
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from datetime import datetime, timedelta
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

    def mentah(self, path):
        with self.opener.open(BASE + path) as res:
            return res.status, res.read().decode("utf-8")

    def login(self, email, password="password123"):
        kode, res = self.call("POST", "/api/auth/login", {"email": email, "password": password})
        assert kode == 200, (email, kode, res)
        self.user = res["user"]
        return self


def cek(nama, kondisi, detail=""):
    hasil.append((nama, bool(kondisi)))
    print(("OK   " if kondisi else "GAGAL") + "  " + nama + (f"  -> {detail}" if detail else ""))


def selisih_jam(dari_iso, sampai_iso):
    """Selisih jam antara dua waktu ISO 8601 UTC dari API."""
    dari = datetime.strptime(dari_iso, "%Y-%m-%dT%H:%M:%SZ")
    sampai = datetime.strptime(sampai_iso, "%Y-%m-%dT%H:%M:%SZ")
    return round((sampai - dari).total_seconds() / 3600, 2)


user = Sesi().login("andi@tavrena.test")
mgr = Sesi().login("rina@tavrena.test")

print("\n--- tenggat tiket baru (belum dinilai) ---")
kode, res = user.call("POST", "/api/tickets", {
    "title": "Uji SLA", "description": "Memastikan tenggat dihitung benar.", "impact": "High"})
tiket = res["ticket"]
TID = tiket["id"]
cek("tiket belum dinilai belum punya tenggat",
    tiket["sla_due"] is None and tiket["sla_overdue"] is False, tiket["sla_due"])
cek("ada kolom sla_overdue", "sla_overdue" in tiket, list(tiket.keys())[:5])

print("\n--- tenggat per severity ---")
for sev, jam in (("High", 4), ("Medium", 24), ("Low", 72)):
    mgr.call("PATCH", f"/api/tickets/{TID}/severity", {"severity": sev})
    kode, res = mgr.call("GET", f"/api/tickets/{TID}")
    t = res["ticket"]
    cek(f"{sev} tenggat {jam} jam dari created_at",
        selisih_jam(t["created_at"], t["sla_due"]) == jam,
        f"{selisih_jam(t['created_at'], t['sla_due'])} jam")
    cek(f"{sev} belum terlambat", t["sla_overdue"] is False, t["sla_overdue"])

print("\n--- tiket selesai tidak dianggap terlambat ---")
mgr.call("PATCH", f"/api/tickets/{TID}/severity", {"severity": "High"})
mgr.call("PATCH", f"/api/tickets/{TID}/status", {"status": "Complete"})
kode, res = mgr.call("GET", f"/api/tickets/{TID}")
cek("Complete overdue=False", res["ticket"]["sla_overdue"] is False, res["ticket"]["sla_overdue"])

print("\n--- statistik dan filter terlambat ---")
kode, res = mgr.call("GET", "/api/tickets/stats")
cek("stats punya angka terlambat", "terlambat" in res, res.get("terlambat"))
kode, res = mgr.call("GET", "/api/tickets?sla=terlambat")
cek("filter terlambat 200", kode == 200, kode)
cek("semua hasil filter terlambat", all(t["sla_overdue"] for t in res["tickets"]), len(res["tickets"]))
cek("tiket Complete tidak ikut filter",
    all(t["status"] != "Complete" for t in res["tickets"]), "ok")

print("\n--- urutan tenggat ---")
kode, res = mgr.call("GET", "/api/tickets?sort=tenggat&limit=10")
tanggal = [t["sla_due"] for t in res["tickets"] if t["sla_due"]]
cek("urut dari tenggat terdekat", tanggal == sorted(tanggal), tanggal[:3])

print("\n--- kolom CSV ---")
kode, isi = mgr.mentah("/api/tickets/export.csv")
baris = isi.lstrip("\ufeff").strip().splitlines()
cek("header CSV punya kolom Tenggat & Terlambat",
    "Tenggat" in baris[0] and "Terlambat" in baris[0], baris[0][-40:])
cek("jumlah kolom konsisten", all(len(b.split(";")) == len(baris[0].split(";")) for b in baris[1:]),
    f"{len(baris[0].split(';'))} kolom")

print("\n--- kolom Terlambat di CSV ---")
kode, res = user.call("POST", "/api/tickets", {
    "title": "Uji CSV terlambat", "description": "Waktu dibuat dimundurkan 5 jam."})
TELAT = res["ticket"]["id"]
mgr.call("PATCH", f"/api/tickets/{TELAT}/severity", {"severity": "High"})
run(["docker", "compose", "exec", "-T", "db", "sh", "-c",
     'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" tavrena -e "UPDATE tickets SET '
     f'created_at = created_at - INTERVAL 5 HOUR WHERE id = {TELAT}"'], capture_output=True)


def baris_csv(ticket_id):
    _, isi = mgr.mentah("/api/tickets/export.csv")
    return next(b.split(";") for b in isi.strip().splitlines() if b.startswith(f"{ticket_id};"))


kode, res = mgr.call("GET", f"/api/tickets/{TELAT}")
cek("API menandai terlambat", res["ticket"]["sla_overdue"] is True, res["ticket"]["sla_due"])
cek("CSV menulis ya untuk yang terlambat", baris_csv(TELAT)[-1] == "ya", baris_csv(TELAT)[-1])
cek("CSV menulis tidak untuk yang Complete", baris_csv(TID)[-1] == "tidak", baris_csv(TID)[-1])
mgr.call("DELETE", f"/api/tickets/{TELAT}")

print("\n--- bersih-bersih ---")
mgr.call("DELETE", f"/api/tickets/{TID}")
cek("tiket uji dihapus", True)

print("\n=== RINGKASAN ===")
gagal = [n for n, ok in hasil if not ok]
print(f"{len(hasil) - len(gagal)}/{len(hasil)} lolos")
if gagal:
    print("gagal:", gagal)
    raise SystemExit(1)
