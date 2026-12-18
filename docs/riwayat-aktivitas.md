# Riwayat Aktivitas Tiket dan Ekspor CSV

## 1. Riwayat aktivitas

Implementasi: `backend/events.py`. Setiap perubahan penting pada tiket dicatat ke tabel `ticket_events`.

| Jenis (`kind`) | Kapan dicatat |
|---|---|
| `tiket` | tiket dibuat |
| `status` | status diubah (Open → Pending → Complete) |
| `assign` | tiket di-assign atau dilepas dari agent |
| `triase` | severity ditetapkan agent/manager |
| `lampiran` | lampiran diunggah atau dihapus |
| `pesan` | disediakan untuk pemakaian berikutnya |

Isi tabel: `ticket_id`, `actor_id` (pelaku), `kind`, `detail` (kalimat yang enak dibaca), `created_at`. Pelaku yang akunnya dihapus menjadi `NULL` dan ditampilkan sebagai `sistem`, sedangkan riwayat tetap ada.

**Endpoint:** `GET /api/tickets/<id>/events` — hanya untuk yang boleh melihat tiket tersebut (user pembuat, agent penangan, manager, super_admin).

```json
{ "status": "success", "total": 4,
  "events": [
    { "id": 12, "kind": "tiket", "label": "Tiket",
      "detail": "Tiket dibuat dengan tingkat gangguan High",
      "pelaku": "Andi Wijaya", "created_at": "2026-12-09T13:10:59Z" } ] }
```

Di halaman detail tiket ada kartu **Riwayat Aktivitas** berisi ikon per jenis, kalimat aktivitas, pelaku, dan waktu relatif. Halaman menampilkan 5 aktivitas terbaru. Tombol **Lihat sebelumnya** membuka 5 berikutnya.

Catatan: tabel memakai `ON DELETE CASCADE`, jadi riwayat ikut terhapus saat tiket dihapus (sudah diuji).

## 2. Ekspor CSV

**Endpoint:** `GET /api/tickets/export.csv` — khusus `agent`, `manager`, dan `super_admin`. `user` dibalas 403.

Parameter sama dengan daftar tiket: `status`, `severity`, `q`. Hasil mengikuti cakupan role (agent hanya tiketnya, manager semua tiket tenant).

| Hal | Nilai |
|---|---|
| Pemisah kolom | `;` (titik koma, cocok untuk Excel lokal Indonesia) |
| Encoding | UTF-8 dengan BOM supaya huruf beraksen tidak rusak di Excel |
| Header | `ID;Judul;Severity;Sudah Dinilai;Tingkat Gangguan;Status;Pembuat;Agent;Dibuat;Diperbarui` |
| Nama berkas | `tavrena-tiket-YYYY-MM-DD.csv` |
| Waktu | ISO 8601 UTC |

Di halaman daftar tiket ada tombol **Ekspor CSV** (hanya muncul untuk staf) yang membawa filter yang sedang aktif.

## 3. Hasil pengujian

`tests/api_events_test.py` — **19 pemeriksaan, semua lolos**:

| Skenario | Hasil |
|---|---|
| Tiket baru punya event `tiket` | ya |
| Event menyebut nama pelaku | ya |
| Perubahan status, triase, dan assign tercatat | ya |
| Urutan kronologis | ya |
| User lain membuka riwayat | 404 |
| Tanpa login | 401 |
| Ekspor CSV 200, `text/csv`, `attachment` | ya |
| BOM UTF-8 | ya |
| Header kolom lengkap | ya |
| Filter `status` dan `q` ikut terbawa | ya |
| User biasa mengekspor | 403 |
| Riwayat hilang saat tiket dihapus | 404 |

Uji UI: kartu riwayat tampil di halaman detail (2 baris: pembuatan tiket dan perubahan status), dan tombol **Ekspor CSV** muncul untuk manager.

## 4. Catatan teknis

`backend/events.py` mengimpor `ambil_tiket` **di dalam fungsi** endpoint, bukan di bagian atas modul. Tanpa itu terjadi impor melingkar (`tickets.py` juga memakai `catat` dari `events.py`) dan gunicorn gagal boot. Ini sempat terjadi saat pengembangan dan sudah diperbaiki.
