# Laporan Pengujian Fungsional

PIC: Said Anwari · Issue #21

Pengujian dilakukan pada aplikasi yang berjalan lewat Docker Compose (Flask + gunicorn 2 worker, MySQL 8) dan pada browser Chrome.

## 1. Lingkungan pengujian

| Hal | Nilai |
|---|---|
| Alamat aplikasi | `http://localhost:8000` |
| Cara menjalankan | `docker compose up -d --build` |
| Database | MySQL 8, skema dari `database/schema.sql`, data dari `database/seed.sql` |
| Akun uji | semua akun seed memakai password `password123` |
| Alat bantu | `curl`, 10 skrip di folder `tests/`, Chrome headless |
| Waktu | 7 Desember 2026, diulang untuk semua fitur pada 18 Desember 2026 |

Akun seed yang dipakai:

| Email | Role |
|---|---|
| `admin@tavrena.test` | super_admin |
| `rina@tavrena.test` | manager |
| `bima@tavrena.test`, `sari@tavrena.test` | agent |
| `andi@tavrena.test`, `dewi@tavrena.test` | user |

## 2. Cara menjalankan pengujian otomatis

```bash
docker compose up -d --build
for t in tests/*.py; do python3 "$t"; done
```

Jalankan di database baru supaya akun seed masih lengkap. Setiap skrip memanggil API seperti browser (cookie session per role) dan mencetak `OK` / `GAGAL` untuk setiap pemeriksaan, lalu ringkasan di akhir.

## 3. Hasil pengujian API

Ringkasan pada 18 Desember 2026: **238 pemeriksaan, 238 lolos, 0 gagal**.

| Berkas | Cakupan | Hasil |
|---|---|---|
| `api_tickets_test.py` | CRUD, filter, hak akses, triase, status, pesan | 67/67 |
| `api_users_test.py` | kelola user dan role | 27/27 |
| `api_attachments_test.py` | lampiran dan hak unduh | 25/25 |
| `api_bulk_rating_test.py` | aksi massal dan rating | 23/23 |
| `api_sla_test.py` | tenggat dan kolom Terlambat di CSV | 20/20 |
| `api_events_test.py` | riwayat aktivitas dan ekspor CSV | 19/19 |
| `api_profile_test.py` | profil dan ganti password | 17/17 |
| `api_reset_test.py` | lupa password | 17/17 |
| `api_notifications_test.py` | notifikasi | 15/15 |
| `api_ratelimit_test.py` | batas percobaan login | 8/8 |

Tabel di bawah menjelaskan skenario utama dari pengujian 7 Desember.

### 3.1 Registrasi, login, dan session (#9)

| No | Skenario | Hasil diharapkan | Hasil |
|---|---|---|---|
| 1 | Daftar dengan nama, email, password valid | 201, akun dibuat `is_verified` = 0 | Sesuai |
| 2 | Daftar dengan email yang sudah ada | 409 "Email sudah terdaftar" | Sesuai |
| 3 | Daftar dengan email salah format | 400 | Sesuai |
| 4 | Daftar dengan password kurang dari 8 karakter | 400 | Sesuai |
| 5 | Login sebelum konfirmasi email | 403 | Sesuai |
| 6 | Buka link konfirmasi dari email | redirect `?verified=1`, token jadi NULL | Sesuai |
| 7 | Buka link konfirmasi untuk kedua kali | redirect `?verified=0` | Sesuai |
| 8 | Login dengan password benar | 200 + cookie session | Sesuai |
| 9 | Login dengan password salah | 401 | Sesuai |
| 10 | `GET /api/auth/me` tanpa session | 401 | Sesuai |
| 11 | Logout lalu `me` lagi | 401 | Sesuai |
| 12 | Login akun seed `rina@tavrena.test` | 200, role `manager` | Sesuai |

### 3.2 Pembatasan akses per role (#14)

| No | Skenario | Hasil diharapkan | Hasil |
|---|---|---|---|
| 13 | Endpoint ber-`@login_required` tanpa session | 401 | Sesuai |
| 14 | Role `user` membuka endpoint manager | 403 | Sesuai |
| 15 | Role `agent` membuka endpoint manager | 403 | Sesuai |
| 16 | Role `manager` dan `super_admin` | 200 | Sesuai |
| 17 | Akun dinonaktifkan (`is_active` = 0) memakai session lama | 401 | Sesuai |

### 3.3 CRUD tiket (#12)

| No | Skenario | Hasil diharapkan | Hasil |
|---|---|---|---|
| 18 | Buat tiket valid | 201, status `Open`, langsung dapat agent | Sesuai |
| 19 | Judul kurang dari 3 karakter | 400 | Sesuai |
| 20 | Deskripsi kurang dari 10 karakter | 400 | Sesuai |
| 21 | Tingkat gangguan di luar High/Medium/Low | 400 | Sesuai |
| 22 | User melihat daftar tiket | hanya tiket yang dia buat | Sesuai |
| 23 | Agent melihat daftar tiket | hanya tiket yang di-assign ke dia | Sesuai |
| 24 | Manager melihat daftar tiket | semua tiket tenant | Sesuai |
| 25 | User membuka tiket milik orang lain | 404 | Sesuai |
| 26 | Agent membuka tiket agent lain | 404 | Sesuai |
| 27 | Filter `status`, `severity`, `q` | hasil sesuai filter | Sesuai |
| 28 | Filter status tidak dikenal | 400 | Sesuai |
| 29 | `limit` bukan angka | 400 | Sesuai |
| 30 | Urutan `sort=prioritas` | High → Medium → Low, seri dari yang paling lama | Sesuai |
| 31 | Tiket `Complete` pada mode prioritas | tidak ikut tampil | Sesuai |
| 32 | `GET /api/tickets/agents` oleh manager | daftar agent + jumlah Open | Sesuai |
| 33 | `GET /api/tickets/agents` oleh agent | 403 | Sesuai |
| 34 | `GET /api/tickets/stats` manager dan user | jumlah cocok dengan daftar role tersebut | Sesuai |
| 35 | Assign oleh agent | 403 | Sesuai |
| 36 | Assign ke user yang bukan agent | 400 | Sesuai |
| 37 | Manager assign dan lepas agent | 200 | Sesuai |
| 38 | Super admin assign | 200 | Sesuai |
| 39 | Pembuat tiket mengubah tiket saat `Open` | 200 | Sesuai |
| 40 | Ubah `status` lewat `PATCH` biasa | 400 (diarahkan ke endpoint status) | Sesuai |
| 41 | Manager menetapkan severity lewat endpoint triase | 200 | Sesuai |
| 42 | User menghapus tiket | 403 | Sesuai |
| 43 | Agent menghapus tiket | 403 | Sesuai |
| 44 | Manager menghapus tiket | 200, detail berikutnya 404 | Sesuai |

### 3.4 Riwayat pesan dan transisi status (#13)

| No | Skenario | Hasil diharapkan | Hasil |
|---|---|---|---|
| 45 | Thread tiket baru | kosong | Sesuai |
| 46 | User dan agent mengirim pesan | 201, urutan pesan benar | Sesuai |
| 47 | Pesan kosong / spasi saja | 400 | Sesuai |
| 48 | User lain membuka thread | 404 | Sesuai |
| 49 | User mengubah status | 403 | Sesuai |
| 50 | Agent lain mengubah status tiket bukan miliknya | 404 | Sesuai |
| 51 | `Open` → `Pending`, `Pending` → `Pending` | 200 / 400 | Sesuai |
| 52 | User membalas tiket `Pending` | status kembali `Open` | Sesuai |
| 53 | `Open` → `Complete`, lalu `Complete` → `Pending` | 200 / 400 | Sesuai |
| 54 | Kirim pesan pada tiket `Complete` | 409 | Sesuai |
| 55 | `Complete` → `Open` | 200 | Sesuai |

### 3.5 Algoritma prioritas dan auto assign (#18)

| No | Skenario | Hasil diharapkan | Hasil |
|---|---|---|---|
| 56 | Auto assign saat dua agent aktif | agent dengan tiket `Open` paling sedikit | Sesuai |
| 57 | Dua agent dengan jumlah Open sama | dipilih id terkecil | Sesuai |
| 58 | Semua agent `is_active` = 0 | tiket tetap `Open`, `agent` = null | Sesuai |
| 59 | Assign manual setelah tiket tanpa agent | manager bisa mengisi agent | Sesuai |

## 4. Hasil pengujian antarmuka

Diuji dengan Chrome headless: halaman dimuat, DOM diperiksa, dan untuk tampilan mobile diambil screenshot 390×844.

| Halaman | Skenario | Hasil |
|---|---|---|
| `index.html` | Login benar | pindah ke `dashboard.html`, data user tersimpan |
| `index.html` | Login salah / belum konfirmasi | pesan error tampil, tidak pindah halaman |
| `index.html?verified=1` | Setelah klik link konfirmasi | muncul pesan "Email berhasil dikonfirmasi" |
| `index.html?expired=1` | Session habis | muncul pesan "Sesi kamu sudah berakhir" |
| `register.html` | Validasi nama, email, password, ulangi password | tanda merah + pesan di bawah input |
| `dashboard.html` | Manager | 5 tiket, donut High 40% / Medium 20% / Low 40% |
| `dashboard.html` | Agent | 3 tiket, judul panel "Antrean Prioritas" |
| `dashboard.html` | User | 3 tiket miliknya sendiri |
| `dashboard.html` | Cari "printer" lalu Enter | pindah ke `tickets.html?q=printer`, hasil 1 tiket |
| `tickets.html` | Manager | tabel 5 baris, tab status aktif |
| `tickets.html` | User | 3 kartu, tabel disembunyikan |
| `tickets.html` | Buat tiket dari modal | tiket masuk daftar, ringkasan ikut berubah |
| `tickets.html` | Kotak cari mengetik | jeda 300 ms lalu hasil menyempit |
| `tickets.html` | Muat lagi | 20 tiket tambahan ditambahkan di bawah |
| `ticket-detail.html` | Agent klik "Tunggu jawaban user" | badge dan tombol berubah, pesan sukses muncul |
| `ticket-detail.html` | Kirim balasan | pesan masuk thread, input dikosongkan |
| `ticket-detail.html` | Manager | pilihan assign terisi beban agent |
| `ticket-detail.html` | User bukan pembuat | "Tiket tidak ditemukan" + tautan kembali |
| `ticket-detail.html` | Tiket `Complete` | form balasan hilang, muncul catatan |
| Semua halaman | Tombol Keluar | session di server dihapus, kembali ke halaman masuk |
| Semua halaman (390×844) | Overflow horizontal | tidak ada (`scrollWidth` = `innerWidth`) |
| Semua halaman (390×844) | Bottom nav dan tombol | tidak menutupi isi terakhir, tombol mudah disentuh |

### Uji semua fitur lewat browser, 18 Desember 2026

Skrip Chrome headless mengisi form dan menekan tombol dengan lima akun (user, dua agent, manager, super admin) di database contoh. Cakupannya registrasi, login, lupa password, profil, tiket, pesan, lampiran, rating, severity, status, assign, aksi massal, CSV, riwayat, dashboard, kelola user, notifikasi, dan tampilan ponsel.

Hasil: 67 dari 68 pemeriksaan lolos pada putaran pertama. Satu kegagalan, ganti password oleh super admin, berasal dari skrip yang mengetik sebelum jendela lama tertutup. Pemeriksaan itu lolos saat diulang terpisah. Tidak ada error JavaScript atau balasan 500.

## 5. Pengujian keamanan dasar

| No | Skenario | Hasil diharapkan | Hasil |
|---|---|---|---|
| 60 | Buka `/.env` dari browser | 404 | Sesuai |
| 61 | Buka `/backend/auth.py`, `/database/seed.sql`, `/docs/*` | 404 | Sesuai |
| 62 | Judul tiket berisi `<b>x</b>` | tampil sebagai teks, bukan HTML | Sesuai |
| 63 | Query pencarian berisi `%` atau `_` | di-escape, tidak mengubah pola SQL | Sesuai |
| 64 | Semua query memakai parameter `%s` | tidak ada string SQL yang disambung nilai pengguna | Sesuai |
| 65 | Password di database | hash `generate_password_hash`, bukan teks asli | Sesuai |
| 66 | Session lama setelah login ulang | `session.clear()` dulu (anti session fixation) | Sesuai |

## 6. Batasan yang diketahui

| Hal | Keterangan |
|---|---|
| Email konfirmasi | kalau `SMTP_HOST` kosong, link dicetak di log container (`docker compose logs app`). Di produksi email dikirim lewat SMTP. Belum ada tombol kirim ulang link |
| Multi tenant | semua pendaftar masuk tenant 1; kolom `tenant_id` sudah disiapkan tapi belum ada UI pengelolaan |
| Notifikasi | diperiksa berkala setiap 15 detik, belum realtime |
| Ubah status massal | tidak memeriksa aturan perpindahan status dan tidak mengirim notifikasi |

## 7. Kesimpulan

- Semua alur utama berjalan: daftar → konfirmasi → login → buat tiket → auto assign → balas → ubah status → selesai.
- Pembatasan akses konsisten antara server dan tampilan: user, agent, manager, dan super_admin hanya melihat data sesuai haknya.
- Dua bug yang ditemukan pada 18 Desember sudah diperbaiki di commit `826e16c`: error 500 saat agent membuat tiket untuk agent lain, dan kolom Terlambat di CSV yang selalu berisi "tidak".
- Empat temuan selama pengembangan sudah diperbaiki: file sensitif yang bisa diunduh, session yang tidak terhapus saat keluar, waktu yang tidak memakai zona UTC, dan logika tombol keluar yang hanya membersihkan `localStorage`.
