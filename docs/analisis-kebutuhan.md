# Analisis Kebutuhan Tavrena

PIC: Said Anwari · Issue #3

## 1. Aktor

| Aktor | Siapa | Tujuan utama |
|---|---|---|
| User | Pelanggan yang punya keluhan | Melaporkan masalah dan tahu perkembangannya |
| Agent | Petugas support | Menyelesaikan tiket yang diberikan kepadanya |
| Manager | Kepala tim support | Membagi tiket dan memantau beban kerja agent |
| Super Admin | Pengelola sistem | Mengelola akun, role, dan hak akses |

## 2. Kebutuhan fungsional

| Kode | Kebutuhan | Aktor |
|---|---|---|
| F01 | Daftar akun dengan nama, email, dan password | User |
| F02 | Akun aktif setelah link konfirmasi di email diklik | User |
| F03 | Login dan logout | Semua |
| F04 | Membuat tiket berisi judul, deskripsi, dan tingkat gangguan (opsional) | User |
| F05 | Melihat daftar tiket sendiri beserta statusnya | User |
| F06 | Mengirim dan membaca pesan di setiap tiket (riwayat pesan) | User, Agent |
| F07 | Melihat antrean tiket yang diurutkan berdasarkan prioritas | Agent |
| F08 | Mengubah status tiket: Open, Pending, Complete | Agent, Manager |
| F09 | Tiket baru otomatis diberikan ke agent dengan tiket Open paling sedikit | Sistem |
| F10 | Memindahkan tiket ke agent lain (assign manual) | Manager |
| F11 | Melihat ringkasan jumlah tiket per severity dan per status | Manager, Super Admin |
| F12 | Mencari tiket dengan kata kunci dan filter status, severity, agent | Agent, Manager |
| F13 | Mengubah dan menghapus tiket | Manager, Super Admin |
| F14 | Menambah, mengubah role, dan menonaktifkan akun | Super Admin |
| F15 | Menetapkan severity (High, Medium, Low) | Agent, Manager, Super Admin |

## 3. Kebutuhan non fungsional

| Kode | Kebutuhan |
|---|---|
| N01 | Tampilan responsif: sidebar di desktop, navigasi bawah di ponsel |
| N02 | Data dikirim antara browser dan server dalam format JSON lewat AJAX, tanpa reload halaman |
| N03 | Password disimpan dalam bentuk hash, tidak pernah dalam teks asli |
| N04 | Setiap endpoint API memeriksa role sebelum menjalankan aksi |
| N05 | Form divalidasi di browser (JavaScript) dan diperiksa ulang di server |
| N06 | Aplikasi dan database berjalan dengan Docker Compose |

## 4. User story

### User
- Sebagai user, saya ingin mendaftar dengan email supaya bisa membuat tiket.
- Sebagai user, saya ingin menerima link konfirmasi supaya akun saya tidak dipakai orang lain.
- Sebagai user, saya ingin menyebutkan tingkat gangguan supaya staf tahu dampak masalah saya.
- Sebagai user, saya ingin melihat status tiket supaya tahu keluhan saya sudah sampai mana.
- Sebagai user, saya ingin membalas pesan agent di tiket yang sama supaya percakapan tidak tercecer.

### Agent
- Sebagai agent, saya ingin melihat antrean yang sudah diurutkan supaya tahu tiket mana yang dikerjakan dulu.
- Sebagai agent, saya ingin menetapkan severity supaya antrean mengikuti tingkat keparahan yang sebenarnya.
- Sebagai agent, saya ingin membaca riwayat pesan supaya tidak menanyakan ulang hal yang sudah dijawab.
- Sebagai agent, saya ingin mengubah status menjadi Pending saat menunggu jawaban user.
- Sebagai agent, saya ingin menandai tiket Complete setelah masalah selesai.

### Manager
- Sebagai manager, saya ingin melihat jumlah tiket per severity supaya tahu kondisi tim hari ini.
- Sebagai manager, saya ingin melihat beban tiap agent supaya pembagian tiket adil.
- Sebagai manager, saya ingin memindahkan tiket ke agent lain saat seorang agent sedang penuh.
- Sebagai manager, saya ingin mencari dan memfilter tiket supaya cepat menemukan kasus tertentu.

### Super Admin
- Sebagai super admin, saya ingin menambah akun agent dan manager.
- Sebagai super admin, saya ingin mengubah role atau menonaktifkan akun yang tidak dipakai lagi.

## 5. Aturan bisnis

1. Open bisa berpindah ke Pending atau Complete. Pending bisa berpindah ke Open atau Complete, dan otomatis kembali ke Open saat user membalas.
2. Tiket Complete tidak bisa dibalas. Staf bisa membukanya kembali ke Open.
3. Urutan antrean: bobot severity (High=3, Medium=2, Low=1) dari besar ke kecil, lalu tiket paling lama lebih dulu.
4. Agent hanya bisa melihat dan mengubah tiket yang diberikan kepadanya.
5. Akun yang belum dikonfirmasi tidak bisa login.
6. Severity ditetapkan staf, bukan pelapor. Tiket yang belum dinilai diperlakukan sebagai Medium di antrean.

## 6. Batasan proyek

- Pengiriman email konfirmasi memakai SMTP. Saat pengembangan lokal, link konfirmasi boleh ditampilkan di log server.
- Fitur multi-tenant (satu aplikasi untuk banyak perusahaan) disiapkan di rancangan database, tetapi tampilan pengelolaan tenant belum termasuk tugas kuliah.
