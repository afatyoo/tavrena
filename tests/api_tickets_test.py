"""Uji API tiket, pesan, dan status (#12, #13, #18) langsung ke server lokal."""
import json
import urllib.request
import urllib.error
from http.cookiejar import CookieJar

BASE = "http://localhost:8000"
hasil = []


class Sesi:
    def __init__(self):
        self.jar = CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar))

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

    def login(self, email, password="password123"):
        kode, res = self.call("POST", "/api/auth/login",
                              {"email": email, "password": password})
        assert kode == 200, (email, kode, res)
        self.user = res["user"]
        return self


def cek(nama, kondisi, detail=""):
    hasil.append((nama, bool(kondisi), detail))
    print(("OK   " if kondisi else "GAGAL") + "  " + nama + (("  -> " + str(detail)) if detail else ""))


user = Sesi().login("andi@tavrena.test")
user2 = Sesi().login("dewi@tavrena.test")
agent = Sesi().login("bima@tavrena.test")
agent2 = Sesi().login("sari@tavrena.test")
mgr = Sesi().login("rina@tavrena.test")
adm = Sesi().login("admin@tavrena.test")

print("\n--- #12 buat tiket dan auto assign ---")
kode, res = user.call("POST", "/api/tickets", {
    "title": "Laptop tidak bisa nyala",
    "description": "Laptop mati total sejak pagi tadi.",
    "impact": "High"})
tiket = res.get("ticket", {})
TID = tiket.get("id")
cek("buat tiket 201", kode == 201, kode)
cek("status awal Open", tiket.get("status") == "Open", tiket.get("status"))
cek("severity belum dinilai", tiket.get("is_triaged") is False, tiket.get("is_triaged"))
cek("tingkat gangguan tersimpan", tiket.get("impact") == "High", tiket.get("impact"))
cek("langsung dapat agent", bool(tiket.get("agent")), tiket.get("agent"))
cek("creator benar", tiket.get("creator", {}).get("id") == user.user["id"])

# Auto assign bisa memilih Bima (3) atau Sari (4). Sesi agent pemilik tiket
# dipakai untuk pengujian berikutnya, agent satunya dipakai untuk uji tolak akses.
sesi_agent = {3: agent, 4: agent2}
pemilik = sesi_agent[tiket["agent"]["id"]]
lain = agent2 if pemilik is agent else agent
cek("auto assign ke agent aktif", tiket["agent"]["id"] in sesi_agent, tiket["agent"])

kode, res = user.call("POST", "/api/tickets", {"title": "ab", "description": "deskripsi cukup panjang"})
cek("judul pendek ditolak", kode == 400, res.get("message"))
kode, res = user.call("POST", "/api/tickets", {"title": "Judul oke", "description": "pendek"})
cek("deskripsi pendek ditolak", kode == 400, res.get("message"))
kode, res = user.call("POST", "/api/tickets", {"title": "Judul oke", "description": "deskripsi cukup panjang", "impact": "Urgent"})
cek("tingkat gangguan salah ditolak", kode == 400, res.get("message"))
kode, res = user.call("POST", "/api/tickets", {"title": "Tanpa impact", "description": "Deskripsi tanpa tingkat gangguan."})
cek("tiket tanpa impact tetap boleh", kode == 201, res.get("message"))

kode, res = mgr.call("GET", "/api/tickets?q=Tanpa%20impact")
if res.get("total"):
    mgr.call("DELETE", f"/api/tickets/{res['tickets'][0]['id']}")

print("\n--- triase severity (agent dan manager) ---")
kode, res = user.call("PATCH", f"/api/tickets/{TID}/severity", {"severity": "High"})
cek("user tidak boleh menilai severity", kode == 403, res.get("message"))
kode, res = lain.call("PATCH", f"/api/tickets/{TID}/severity", {"severity": "High"})
cek("agent lain tidak boleh menilai severity", kode in (403, 404), kode)
kode, res = pemilik.call("PATCH", f"/api/tickets/{TID}/severity", {"severity": "Urgent"})
cek("severity tidak dikenal 400", kode == 400, res.get("message"))
kode, res = pemilik.call("PATCH", f"/api/tickets/{TID}/severity", {"severity": "High"})
cek("agent menilai severity 200", kode == 200 and res["ticket"]["severity"] == "High", res.get("message"))
cek("tercatat sudah dinilai", res["ticket"]["is_triaged"] is True and res["ticket"]["triager"], res["ticket"].get("triager"))
kode, res = mgr.call("PATCH", f"/api/tickets/{TID}/severity", {"severity": "Low"})
cek("manager boleh menimpa severity", kode == 200 and res["ticket"]["severity"] == "Low", res.get("message"))
kode, res = mgr.call("PATCH", f"/api/tickets/{TID}/severity", {"severity": "High"})

print("\n--- #12 daftar dan filter ---")
kode, res = user.call("GET", "/api/tickets")
cek("user lihat tiket sendiri", all(t["created_by"] == user.user["id"] for t in res["tickets"]), res["total"])
kode, res = agent.call("GET", "/api/tickets")
cek("agent lihat tiket yang di-assign", all((t["assigned_to"] == agent.user["id"]) for t in res["tickets"]), res["total"])
kode, res = mgr.call("GET", "/api/tickets")
total_mgr = res["total"]
cek("manager lihat semua tiket tenant", total_mgr >= 6, total_mgr)
kode, res = mgr.call("GET", "/api/tickets?status=Pending")
cek("filter status", all(t["status"] == "Pending" for t in res["tickets"]), res["total"])
kode, res = mgr.call("GET", "/api/tickets?severity=High")
cek("filter severity", all(t["severity"] == "High" for t in res["tickets"]), res["total"])
kode, res = mgr.call("GET", "/api/tickets?q=printer")
cek("pencarian kata kunci", res["total"] >= 1 and "Printer" in res["tickets"][0]["title"], res["total"])
kode, res = mgr.call("GET", "/api/tickets?status=Hilang")
cek("status tidak dikenal 400", kode == 400, res.get("message"))
kode, res = user.call("GET", "/api/tickets?limit=abc")
cek("limit bukan angka 400", kode == 400, res.get("message"))

print("\n--- #12 batas akses antar role ---")
kode, res = user.call("GET", "/api/tickets/2")   # tiket milik Dewi
cek("user buka tiket orang lain 404", kode == 404, kode)
kode, res = agent.call("GET", "/api/tickets/3")  # tiket milik Sari
cek("agent buka tiket agent lain 404", kode == 404, kode)
kode, res = mgr.call("GET", "/api/tickets/2")
cek("manager buka tiket siapa saja 200", kode == 200, kode)

print("\n--- #18 urutan prioritas ---")
kode, res = mgr.call("GET", "/api/tickets?sort=prioritas&limit=20")
urut = [(t["severity"], t["id"], t["created_at"]) for t in res["tickets"]]
bobot = {"High": 3, "Medium": 2, "Low": 1}
kunci = [(-bobot[s], c) for s, _, c in urut]
cek("High dulu lalu Medium lalu Low", kunci == sorted(kunci), urut[:5])
cek("tiket Complete tidak masuk antrean", all(t["status"] != "Complete" for t in res["tickets"]))

kode, res = mgr.call("GET", "/api/tickets/agents")
beban = {a["name"]: a["jumlah_open"] for a in res["agents"]}
cek("daftar agent + beban Open", kode == 200 and beban, beban)
kode, res = agent.call("GET", "/api/tickets/agents")
cek("agent tidak boleh lihat daftar agent", kode == 403, kode)

print("\n--- #12 stats ---")
kode, res = mgr.call("GET", "/api/tickets/stats")
cek("stats manager", kode == 200 and sum(res["per_status"].values()) == res["total"], res)
cek("stats memisahkan yang belum dinilai",
    sum(res["per_severity"].values()) + res.get("belum_dinilai", 0) == res["total"],
    f"dinilai={sum(res['per_severity'].values())} belum={res.get('belum_dinilai')} total={res['total']}")
kode, res = user.call("GET", "/api/tickets/stats")
cek("stats user hanya tiketnya", res["total"] == len(user.call("GET", "/api/tickets")[1]["tickets"]), res["total"])

print("\n--- #13 riwayat pesan ---")
kode, res = user.call("GET", f"/api/tickets/{TID}/messages")
cek("thread baru kosong", kode == 200 and res["total"] == 0, res["total"])
kode, res = user.call("POST", f"/api/tickets/{TID}/messages", {"body": "Tolong dibantu, ini laptop kantor."})
cek("user kirim pesan 201", kode == 201, res.get("message"))
kode, res = user.call("POST", f"/api/tickets/{TID}/messages", {"body": "   "})
cek("pesan kosong ditolak", kode == 400, res.get("message"))
kode, res = user2.call("GET", f"/api/tickets/{TID}/messages")
cek("user lain tidak bisa baca thread 404", kode == 404, kode)
kode, res = pemilik.call("POST", f"/api/tickets/{TID}/messages", {"body": "Sudah saya cek, adaptor perlu diganti. Ada cadangan?"})
cek("agent kirim pesan 201", kode == 201, res.get("status_tiket"))
kode, res = user.call("GET", f"/api/tickets/{TID}/messages")
cek("thread berisi 2 pesan berurutan", res["total"] == 2 and res["messages"][0]["sender"]["role"] == "user", [m["sender"]["name"] for m in res["messages"]])

print("\n--- #13 transisi status ---")
kode, res = user.call("PATCH", f"/api/tickets/{TID}/status", {"status": "Pending"})
cek("user tidak boleh ubah status", kode == 403, res.get("message"))
kode, res = lain.call("PATCH", f"/api/tickets/{TID}/status", {"status": "Pending"})
cek("agent lain tidak boleh ubah status", kode == 404, kode)
kode, res = pemilik.call("PATCH", f"/api/tickets/{TID}/status", {"status": "Pending"})
cek("Open -> Pending", kode == 200 and res["ticket"]["status"] == "Pending", res.get("message"))
kode, res = pemilik.call("PATCH", f"/api/tickets/{TID}/status", {"status": "Pending"})
cek("status sama ditolak", kode == 400, res.get("message"))
kode, res = user.call("POST", f"/api/tickets/{TID}/messages", {"body": "Ada adaptor cadangan di lemari."})
cek("user balas saat Pending -> Open", res.get("status_tiket") == "Open", res.get("status_tiket"))
kode, res = pemilik.call("PATCH", f"/api/tickets/{TID}/status", {"status": "Complete"})
cek("Open -> Complete", kode == 200 and res["ticket"]["status"] == "Complete", res.get("message"))
kode, res = pemilik.call("PATCH", f"/api/tickets/{TID}/status", {"status": "Pending"})
cek("Complete -> Pending ditolak", kode == 400, res.get("message"))
kode, res = user.call("POST", f"/api/tickets/{TID}/messages", {"body": "halo lagi"})
cek("pesan di tiket Complete ditolak 409", kode == 409, res.get("message"))
kode, res = pemilik.call("PATCH", f"/api/tickets/{TID}/status", {"status": "Open"})
cek("Complete -> Open (buka kembali)", kode == 200, res.get("message"))

print("\n--- #12 assign ---")
kode, res = agent.call("PATCH", f"/api/tickets/{TID}/assign", {"agent_id": 4})
cek("agent tidak boleh assign", kode == 403, kode)
kode, res = mgr.call("PATCH", f"/api/tickets/{TID}/assign", {"agent_id": 5})
cek("assign ke user biasa ditolak", kode == 400, res.get("message"))
kode, res = mgr.call("PATCH", f"/api/tickets/{TID}/assign", {"agent_id": 4})
cek("manager assign ke Sari", kode == 200 and res["ticket"]["agent"]["id"] == 4, res.get("message"))
kode, res = mgr.call("PATCH", f"/api/tickets/{TID}/assign", {"agent_id": None})
cek("lepas agent", kode == 200 and res["ticket"]["agent"] is None, res.get("message"))
kode, res = adm.call("PATCH", f"/api/tickets/{TID}/assign", {"agent_id": 3})
cek("super_admin assign", kode == 200 and res["ticket"]["agent"]["id"] == 3, res.get("message"))

print("\n--- #12 ubah dan hapus ---")
kode, res = user.call("PATCH", f"/api/tickets/{TID}", {"title": "Laptop mati total"})
cek("user ubah tiket sendiri (Open)", kode == 200, res.get("message"))
kode, res = user.call("PATCH", f"/api/tickets/{TID}", {"status": "Complete"})
cek("status lewat PATCH biasa ditolak", kode == 400, res.get("message"))
kode, res = mgr.call("PATCH", f"/api/tickets/{TID}", {"severity": "Medium"})
cek("severity lewat PATCH biasa ditolak", kode == 400, res.get("message"))
kode, res = mgr.call("PATCH", f"/api/tickets/{TID}", {"title": "Laptop mati total (diperbarui)"})
cek("manager tetap bisa ubah judul", kode == 200, res.get("message"))
kode, res = user.call("DELETE", f"/api/tickets/{TID}")
cek("user tidak boleh hapus", kode == 403, kode)
kode, res = pemilik.call("DELETE", f"/api/tickets/{TID}")
cek("agent tidak boleh hapus", kode == 403, kode)
kode, res = mgr.call("DELETE", f"/api/tickets/{TID}")
cek("manager hapus tiket", kode == 200, res.get("message"))
kode, res = mgr.call("GET", f"/api/tickets/{TID}")
cek("tiket terhapus 404", kode == 404, kode)

print("\n--- agent membuat tiket yang jatuh ke agent lain ---")
# Auto assign memilih agent dengan tiket Open paling sedikit, jadi pembuatnya
# harus agent yang bukan pilihan berikutnya.
kode, res = mgr.call("GET", "/api/tickets/agents")
terpilih = res["agents"][0]["id"]
pembuat = agent2 if terpilih == agent.user["id"] else agent
kode, res = pembuat.call("POST", "/api/tickets", {
    "title": "Uji tiket dari agent", "description": "Dibuat agent, ditangani agent lain."})
baru = res.get("ticket") or {}
cek("agent buat tiket 201", kode == 201, kode)
cek("tiket jatuh ke agent lain", (baru.get("agent") or {}).get("id") == terpilih, baru.get("agent"))
cek("pesan menyebut nama agent", (baru.get("agent") or {}).get("name", "-") in res.get("message", ""), res.get("message"))
if baru:
    kode, res = pembuat.call("GET", f"/api/tickets/{baru['id']}")
    cek("cakupan agent tidak melebar", kode == 404, kode)
    mgr.call("DELETE", f"/api/tickets/{baru['id']}")

print("\n=== RINGKASAN ===")
gagal = [n for n, ok, _ in hasil if not ok]
print(f"{len(hasil) - len(gagal)}/{len(hasil)} lolos")
if gagal:
    print("gagal:", gagal)
    raise SystemExit(1)
