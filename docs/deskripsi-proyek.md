# Deskripsi Proyek Tavrena

PIC: Muhammad Afatyo Ikhsan · Issue #1

## 1. Identitas proyek

| | |
|---|---|
| Nama aplikasi | Tavréna |
| Jenis | Aplikasi helpdesk ticketing berbasis web |
| Periode | 24 November sampai 21 Desember 2026 |
| Repository | https://github.com/afatyoo/tavrena |
| Mockup | https://tavrena.afatyo.web.id |

## 2. Arti nama

Tavréna adalah gabungan kata kreasi dari beberapa istilah:

| Unsur | Kata dasar | Arti |
|---|---|---|
| TA | Talk | Berkomunikasi |
| V | Voice | Suara pelanggan |
| R | Response | Tanggapan |
| É | Empathy | Kepedulian |
| NA | Navigate | Mengarahkan menuju solusi |

Tavréna menggambarkan sistem penghubung komunikasi antara pelanggan dan perusahaan, yang mengutamakan suara pelanggan, tanggapan cepat, kepedulian, dan penyelesaian pengaduan.

## 3. Latar belakang masalah

Banyak tim support kecil masih menerima keluhan pelanggan lewat chat pribadi, email terpisah, atau spreadsheet. Cara ini menimbulkan beberapa masalah:

1. Keluhan tercecer di banyak tempat dan statusnya sulit dilacak.
2. Tidak ada urutan prioritas, sehingga keluhan yang mendesak bisa tertangani belakangan.
3. Riwayat percakapan dengan pelanggan hilang saat agent berganti.
4. Tidak ada pembagian hak akses antara admin, manajer, dan agent.

## 4. Rumusan masalah

1. Bagaimana mengumpulkan semua keluhan pelanggan dalam satu sistem yang statusnya bisa dilacak?
2. Bagaimana menentukan urutan penanganan berdasarkan tingkat severity?
3. Bagaimana menyimpan riwayat percakapan di setiap keluhan?
4. Bagaimana membatasi akses sesuai peran pengguna?

## 5. Tujuan

1. Membuat sistem tiket dengan status Open, Pending, dan Complete.
2. Menerapkan severity High, Medium, Low dan algoritma antrean berdasarkan bobot severity.
3. Menyediakan riwayat pesan di setiap tiket.
4. Menerapkan tiga level akses agent: Super Admin, Manager, dan Agent.
5. Menerapkan HTML, CSS, Bootstrap, JavaScript, AJAX, dan JSON sesuai materi kuliah.

## 6. Manfaat

| Pihak | Manfaat |
|---|---|
| Pelanggan | Tahu keluhannya sudah sampai mana tanpa harus bertanya berulang kali |
| Agent | Punya antrean yang jelas dan riwayat percakapan lengkap |
| Manager | Bisa melihat kondisi tim dan membagi tiket secara adil |
| Perusahaan | Keluhan tidak hilang dan waktu penanganan bisa dipantau |

## 7. Ruang lingkup

Termasuk dalam proyek:
- Registrasi akun dengan konfirmasi link email, login, logout.
- Buat, lihat, ubah, hapus tiket.
- Riwayat pesan per tiket.
- Ringkasan tiket per severity dan per status.
- Pencarian dan filter tiket via AJAX.
- Tampilan desktop dan mobile.

Belum termasuk:
- Halaman pengelolaan banyak perusahaan (multi-tenant). Database sudah disiapkan untuk itu.
- Notifikasi real time dan aplikasi mobile.

## 8. Teknologi

| Bagian | Teknologi |
|---|---|
| Tampilan | HTML5, CSS3, Bootstrap 5 |
| Interaksi | JavaScript, AJAX (fetch), JSON |
| Backend | Python Flask |
| Database | MySQL 8 |
| Menjalankan aplikasi | Docker Compose |
