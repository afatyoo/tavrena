# API Lampiran Tiket

Implementasi: `backend/attachments.py` (endpoint) dan `backend/storage.py` (penyimpanan file).

## 1. Endpoint

| Method | Path | Akses | Keterangan |
|---|---|---|---|
| POST | `/api/tickets/<id>/attachments` | login (sesuai akses tiket) | Unggah satu file, `multipart/form-data` field `file` |
| GET | `/api/tickets/<id>/attachments` | login | Daftar lampiran tiket |
| GET | `/api/attachments/<id>` | login | Unduh/tampilkan file |
| DELETE | `/api/attachments/<id>` | pengunggah, manager, super_admin | Hapus lampiran beserta filenya |

```json
{ "status": "success",
  "attachment": { "id": 7, "ticket_id": 33, "message_id": null,
                  "nama_asli": "bukti-layar.png", "mime": "image/png",
                  "ukuran": 68, "ukuran_kb": 0.1, "pengunggah": "Andi Wijaya",
                  "url": "/api/attachments/7",
                  "created_at": "2026-12-08T02:16:51Z" } }
```

## 2. Aturan unggah

| Aturan | Nilai |
|---|---|
| Ukuran maksimal | 5 MB per file |
| Jumlah maksimal | 10 lampiran per tiket |
| Jenis yang diterima | PNG, JPEG, GIF, WEBP, PDF |
| Deteksi jenis | dari **isi file** (magic bytes), bukan dari nama atau `Content-Type` kiriman browser |
| Nama file di disk | 32 karakter acak + ekstensi, disimpan di `/data/uploads` (volume Docker) |
| Nama asli | disimpan di database dan dipakai saat diunduh |
| Tiket `Complete` | unggah ditolak 409, buka kembali dulu |

Deteksi dari isi file penting: file `jahat.png` yang isinya skrip akan ditolak walaupun namanya berekstensi gambar. Ini sudah diuji.

## 3. Hak akses

Mengikuti hak akses tiket induk (`ambil_tiket` di `backend/tickets.py`):

| Role | Yang bisa diakses |
|---|---|
| `user` | lampiran pada tiket yang dia buat |
| `agent` | lampiran pada tiket yang di-assign ke dia |
| `manager`, `super_admin` | semua lampiran di tenant |

File **tidak** disajikan sebagai file statis. `/data/uploads` berada di luar folder kode dan tidak pernah dilayani `public_file()` di `app.py`, jadi satu-satunya jalan mengambil file adalah endpoint ber-`@login_required` di atas. Nama file di disk acak, sehingga menebak URL tidak berguna.

## 4. Menempelkan lampiran ke pesan

Field opsional `message_id` pada form unggah menempelkan lampiran ke pesan tertentu di thread:

```bash
curl -b jar -X POST localhost:8000/api/tickets/33/attachments \
  -F "file=@bukti.png" -F "message_id=44"
```

`message_id` wajib milik tiket yang sama, kalau tidak dibalas 400.

## 5. Pembersihan file

File di disk harus dihapus **sebelum** baris tiket dihapus. Kalau tidak, baris lampiran ikut hilang lewat `ON DELETE CASCADE` sehingga nama file di disk tidak bisa diketahui lagi dan menjadi sampah.

Karena itu `DELETE /api/tickets/<id>` memanggil `storage.hapus_semua_tiket(ticket_id)` lebih dulu. Bug ini sempat terjadi saat pengembangan (dua file tertinggal di volume) dan sudah diperbaiki.

## 6. Hasil pengujian

`tests/api_attachments_test.py` — **25 pemeriksaan, semua lolos**:

| Skenario | Hasil |
|---|---|
| Unggah PNG dan PDF | 201, mime terdeteksi dari isi |
| File berisi skrip dengan nama `.png` | 400 |
| File `.exe` | 400 |
| File lebih dari 5 MB | 400 |
| Daftar lampiran oleh pembuat tiket / orang lain | 200 / 404 |
| Unduh oleh pembuat, agent penangan, manager | 200, `Content-Type` sesuai |
| Unduh oleh user lain / tanpa login | 404 / 401 |
| Lampiran dengan `message_id` pesan lain | 400 |
| Unggah saat tiket `Complete` | 409 |
| Hapus oleh orang lain / agent lain / pengunggah | 400–404 / 403 / 200 |
| Hapus tiket | baris lampiran dan file fisik ikut terhapus |

Uji antarmuka di Chrome headless: form unggah jalan, kartu lampiran muncul dengan gambar yang benar-benar termuat (`naturalWidth > 0`), nama file tampil, dan tombol hapus memakai dialog konfirmasi bertema.
