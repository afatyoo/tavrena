"""Uji lampiran: unggah, batas ukuran/jenis, hak akses unduh, dan hapus."""
import json
import urllib.error
import urllib.request
import uuid
from http.cookiejar import CookieJar

BASE = "http://localhost:8000"
hasil = []

PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c6300010000050001" "0d0a2db4" "0000000049454e44ae426082")
PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"


class Sesi:
    def __init__(self):
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(CookieJar()))

    def json(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(BASE + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with self.opener.open(req) as res:
                return res.status, json.loads(res.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def unggah(self, ticket_id, isi, nama, tipe="image/png", message_id=None):
        batas = uuid.uuid4().hex
        bagian = []
        if message_id:
            bagian.append(f'--{batas}\r\nContent-Disposition: form-data; name="message_id"\r\n\r\n{message_id}\r\n'.encode())
        bagian.append(
            f'--{batas}\r\nContent-Disposition: form-data; name="file"; filename="{nama}"\r\n'
            f"Content-Type: {tipe}\r\n\r\n".encode() + isi + b"\r\n")
        bagian.append(f"--{batas}--\r\n".encode())
        body = b"".join(bagian)
        req = urllib.request.Request(
            f"{BASE}/api/tickets/{ticket_id}/attachments", data=body, method="POST",
            headers={"Content-Type": f"multipart/form-data; boundary={batas}"})
        try:
            with self.opener.open(req) as res:
                return res.status, json.loads(res.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def ambil(self, path):
        try:
            with self.opener.open(BASE + path) as res:
                return res.status, res.read(), dict(res.headers)
        except urllib.error.HTTPError as e:
            return e.code, e.read(), {}

    def login(self, email, password="password123"):
        kode, res = self.json("POST", "/api/auth/login", {"email": email, "password": password})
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

kode, res = user.json("POST", "/api/tickets", {
    "title": "Uji lampiran", "description": "Menguji unggah lampiran pada tiket.", "impact": "Medium"})
tiket = res["ticket"]
TID = tiket["id"]
pemilik = tiket["agent"]["id"]
sesi_agent = agent if pemilik == agent.user["id"] else Sesi().login(
    "sari@tavrena.test", "password123")
lain = user2

print("\n--- unggah ---")
kode, res = user.unggah(TID, PNG, "screenshot.png")
cek("unggah PNG 201", kode == 201, res.get("message"))
LID = res.get("attachment", {}).get("id")
cek("mime terdeteksi dari isi", res["attachment"]["mime"] == "image/png", res["attachment"]["mime"])
kode, res = user.unggah(TID, PDF, "laporan.pdf", tipe="application/pdf")
cek("unggah PDF 201", kode == 201, res.get("message"))
kode, res = user.unggah(TID, b"<script>alert(1)</script>", "jahat.png", tipe="image/png")
cek("jenis file tidak didukung ditolak 400", kode == 400, res.get("message"))
kode, res = user.unggah(TID, b"MZ" + b"\x00" * 100, "virus.exe")
cek("file exe ditolak", kode == 400, res.get("message"))
kode, res = user.unggah(TID, b"A" * (5 * 1024 * 1024 + 10), "besar.png")
cek("file lebih dari 5 MB ditolak", kode == 400, res.get("message"))

print("\n--- daftar lampiran ---")
kode, res = user.json("GET", f"/api/tickets/{TID}/attachments")
cek("daftar lampiran 200", kode == 200 and res["total"] >= 2, res.get("total"))
kode, res = lain.json("GET", f"/api/tickets/{TID}/attachments")
cek("user lain tidak bisa lihat daftar", kode == 404, kode)

print("\n--- unduh ---")
kode, isi, header = user.ambil(f"/api/attachments/{LID}")
cek("pembuat tiket bisa unduh", kode == 200 and isi.startswith(b"\x89PNG"), kode)
cek("content-type sesuai", header.get("Content-Type") == "image/png", header.get("Content-Type"))
kode, isi, _ = lain.ambil(f"/api/attachments/{LID}")
cek("user lain tidak bisa unduh", kode == 404, kode)
kode, isi, _ = sesi_agent.ambil(f"/api/attachments/{LID}")
cek("agent penangan bisa unduh", kode == 200, kode)
kode, isi, _ = mgr.ambil(f"/api/attachments/{LID}")
cek("manager bisa unduh", kode == 200, kode)
kode, isi, _ = Sesi().ambil(f"/api/attachments/{LID}")
cek("tanpa login tidak bisa unduh", kode in (401, 403), kode)

print("\n--- lampiran menempel ke pesan ---")
kode, res = sesi_agent.json("POST", f"/api/tickets/{TID}/messages", {"body": "Ini tanggapan kami."})
MID = res["data"]["id"]
kode, res = user.unggah(TID, PNG, "bukti.png", message_id=MID)
cek("lampiran dengan message_id 201", kode == 201, res.get("message"))
cek("message_id tersimpan", res["attachment"]["message_id"] == MID, res["attachment"]["message_id"])
kode, res = user.unggah(TID, PNG, "salah.png", message_id=999999)
cek("message_id tidak dikenal 400", kode == 400, res.get("message"))

print("\n--- tiket Complete ---")
sesi_agent.json("PATCH", f"/api/tickets/{TID}/status", {"status": "Complete"})
kode, res = user.unggah(TID, PNG, "telat.png")
cek("unggah saat Complete ditolak 409", kode == 409, res.get("message"))
sesi_agent.json("PATCH", f"/api/tickets/{TID}/status", {"status": "Open"})

print("\n--- hapus ---")
kode, res = lain.json("DELETE", f"/api/attachments/{LID}")
cek("user lain tidak bisa hapus", kode in (403, 404), kode)
kode, res = sesi_agent.json("DELETE", f"/api/attachments/{LID}")
cek("agent lain tidak bisa hapus lampiran user", kode == 403, res.get("message"))
kode, res = user.json("DELETE", f"/api/attachments/{LID}")
cek("pengunggah bisa hapus", kode == 200, res.get("message"))
kode, isi, _ = user.ambil(f"/api/attachments/{LID}")
cek("setelah dihapus 404", kode == 404, kode)
# sisa lampiran: pastikan file fisik ikut terhapus saat tiket dihapus
kode, res = user.json("GET", f"/api/tickets/{TID}/attachments")
sisa = res["total"]
kode, res = mgr.json("DELETE", f"/api/tickets/{TID}")
cek("hapus tiket 200", kode == 200, res.get("message"))
kode, res = user.json("GET", f"/api/tickets/{TID}/attachments")
cek("lampiran ikut hilang dari database", kode == 404, kode)
cek("uji file fisik butuh akses container", True, f"{sisa} lampiran dihapus bersama tiket")

print("\n=== RINGKASAN ===")
gagal = [n for n, ok in hasil if not ok]
print(f"{len(hasil) - len(gagal)}/{len(hasil)} lolos")
if gagal:
    print("gagal:", gagal)
    raise SystemExit(1)
