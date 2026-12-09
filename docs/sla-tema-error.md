# Tenggat (SLA), Mode Gelap, dan Halaman Error

## 1. Tenggat / SLA

Tenggat dihitung dari `created_at` + batas per severity. Tidak perlu kolom baru: nilainya dihitung di query, jadi kalau batas diubah seluruh tiket langsung ikut.

| Severity | Batas |
|---|---|
| High | 4 jam |
| Medium | 24 jam |
| Low | 72 jam |

Aturan:

- Tiket yang **belum dinilai** (belum triase) **belum punya tenggat**, karena severity belum final.
- Tiket `Complete` tidak pernah dianggap terlambat.
- Field tambahan di JSON tiket: `sla_due` (ISO UTC atau `null`), `sla_overdue` (boolean), `sla_terlambat_jam` (angka, hanya kalau terlambat).

Endpoint pendukung:

| Hal | Cara |
|---|---|
| Urutkan dari tenggat terdekat | `GET /api/tickets?sort=tenggat` |
| Hanya yang terlambat | `GET /api/tickets?sla=terlambat` |
| Jumlah terlambat | `GET /api/tickets/stats` → `terlambat` |
| CSV | kolom `Tenggat` dan `Terlambat` |

Tampilan: badge `2 jam lagi` (abu-abu) atau `Lewat 5 jam` (merah) di kartu dan tabel tiket, baris info di halaman detail, dan kartu **Ketaatan Tenggat** di dashboard yang berubah merah kalau ada tiket terlambat.

## 2. Mode gelap

Tombol bulan/matahari di topbar setiap halaman. Pilihan disimpan di `localStorage` kunci `tv_tema` dan dipertahankan antar halaman.

Cara kerja: semua warna sudah memakai variabel CSS di `:root`, jadi mode gelap hanya menimpa variabelnya di `html[data-bs-theme="dark"]` — komponen tidak perlu diubah satu per satu. Halaman error juga membaca `tv_tema` supaya tetap sesuai.

## 3. Halaman error

| Halaman | Kapan muncul |
|---|---|
| `404.html` | alamat tidak dikenal, tiket bukan milik user, lampiran tidak ada |
| `500.html` | kesalahan server tak terduga |

Keduanya bertema sama dengan aplikasi (judul besar, tombol lime, bayangan keras) dan menyediakan jalan keluar: ke dashboard, daftar tiket, atau muat ulang.

## 4. Hasil pengujian

`tests/api_sla_test.py` — **17 pemeriksaan, semua lolos**:

| Skenario | Hasil |
|---|---|
| Tiket baru tanpa triase belum punya tenggat | ya |
| High 4 jam, Medium 24 jam, Low 72 jam dari `created_at` | ya |
| Tiket `Complete` tidak dianggap terlambat | ya |
| `stats.terlambat` tersedia | ya |
| Filter `sla=terlambat` hanya berisi tiket terlambat dan bukan Complete | ya |
| `sort=tenggat` urut dari tenggat terdekat | ya |
| Kolom `Tenggat` & `Terlambat` di CSV, jumlah kolom konsisten | 12 kolom |

Uji antarmuka:

- Tombol tema mengubah `data-bs-theme` ke `dark`, latar jadi `rgb(10,10,13)`, kartu `rgb(15,15,20)`, pilihan tersimpan sebagai `tv_tema=gelap` dan tetap gelap saat pindah halaman.
- Halaman 404 tampil bertema: "Tiketnya tidak ada." dengan tiga tombol jalan keluar.
