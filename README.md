<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="mockup/assets/logo-mark-white.svg">
    <img src="mockup/assets/logo-mark.svg" alt="Logo Tavrena" width="96">
  </picture>
</p>

<h1 align="center">Tavrena</h1>

<p align="center">Helpdesk ticketing berbasis web · <a href="https://tavrena.afatyo.web.id">Buka aplikasi</a></p>

**Tavrena** adalah aplikasi helpdesk ticketing berbasis web. Pengguna bisa membuat tiket keluhan, agent menangani tiket sesuai level akses, dan semua percakapan tersimpan sebagai riwayat pesan. Tampilan dibuat responsif untuk desktop dan mobile.

## Latar Belakang Masalah

Banyak tim support kecil masih menerima keluhan lewat chat pribadi, email terpisah, atau spreadsheet. Akibatnya:

- Keluhan tercecer dan sulit dilacak statusnya.
- Tidak ada prioritas yang jelas, keluhan kritis bisa tertangani belakangan.
- Riwayat percakapan dengan pelanggan hilang saat agent berganti.
- Tidak ada pembagian hak akses antara admin, manajer, dan agent.

Tavrena menyatukan semua keluhan dalam satu sistem tiket dengan status, tingkat severity, riwayat pesan, dan hak akses berlapis.

## Fitur Aplikasi

| Fitur | Keterangan |
|---|---|
| Registrasi akun + konfirmasi link | Akun baru aktif setelah pengguna klik link verifikasi di email |
| Lupa password | Link reset dikirim lewat email |
| Profil | Ubah nama dan ganti password sendiri |
| Kelola user | Super Admin menambah akun, mengubah role, menonaktifkan, dan mereset password |
| Riwayat pesan | Setiap tiket punya thread percakapan antara pengguna dan agent |
| Ringkasan tiket per severity | Dashboard menampilkan jumlah tiket per severity: **High**, **Medium**, **Low** |
| Severity oleh staf | Pelapor mengisi tingkat gangguan, agent atau manager menetapkan severity |
| Status tiket | **Open**, **Pending**, **Complete**. Tiket Complete bisa dibuka kembali oleh staf |
| SLA | Tenggat 4 jam (High), 24 jam (Medium), 72 jam (Low) |
| Lampiran | Gambar atau PDF, maksimal 5 MB per file |
| Notifikasi | Di dalam aplikasi dan lewat email |
| Aksi massal dan ekspor CSV | Untuk staf, sesuai hak akses |
| Rating kepuasan | Pelapor menilai 1 sampai 5 setelah tiket Complete |
| Riwayat aktivitas | Mencatat siapa melakukan apa di setiap tiket |
| Auto assign dan antrean prioritas | Tiket baru diberikan ke agent dengan tiket Open paling sedikit, antrean diurutkan menurut severity lalu umur tiket |
| Hak akses | Empat role: **Super Admin**, **Manager**, **Agent**, **User** |
| Antarmuka responsif | Layout desktop (sidebar) dan mobile (bottom nav / offcanvas) |
| Mode gelap | Bisa dipilih dari tombol tema |
| CRUD tiket | Tampil, tambah, ubah, hapus tiket |
| Pencarian dan filter | Cari kata kunci, filter status, severity, dan agent |

### Hak Akses

| Aksi | Super Admin | Manager | Agent | User |
|---|:---:|:---:|:---:|:---:|
| Kelola user dan role | ✅ | ❌ | ❌ | ❌ |
| Membuat tiket | ✅ | ✅ | ✅ | ✅ |
| Assign tiket ke agent | ✅ | ✅ | ❌ | ❌ |
| Menetapkan severity | ✅ | ✅ | ✅ (tiket miliknya) | ❌ |
| Ubah status tiket | ✅ | ✅ | ✅ (tiket miliknya) | ❌ |
| Hapus tiket | ✅ | ✅ | ❌ | ❌ |
| Ekspor CSV | ✅ | ✅ | ✅ (tiket miliknya) | ❌ |
| Lihat ringkasan | ✅ | ✅ | ✅ (tiket miliknya) | ✅ (tiket buatannya) |

## Teknologi

| Lapisan | Teknologi |
|---|---|
| Struktur halaman | HTML5 |
| Tampilan | CSS3 + Bootstrap 5 |
| Interaksi | JavaScript (vanilla) |
| Komunikasi data | AJAX (`fetch` API) |
| Format data | JSON |
| Backend | Python 3 + Flask (REST API sederhana) |
| Database | MySQL 8 |
| Container | Docker + Docker Compose |

### Arsitektur Stack

```mermaid
flowchart LR
    U["Pengguna<br/>(Desktop / Mobile)"] --> B

    subgraph B["Browser (Frontend)"]
        H["HTML5"] --- C["CSS3 + Bootstrap 5"]
        H --- J["JavaScript"]
        J --> A["AJAX (fetch API)"]
    end

    subgraph D["Docker Compose"]
        subgraph APP["Container app :8000"]
            F["Python 3 + Flask<br/>REST API /api/*"]
        end
        subgraph DB["Container db :3306"]
            M[("MySQL 8<br/>9 tabel")]
        end
    end

    A -- "Request JSON" --> F
    F -- "Response JSON" --> A
    F -- "SQL" --> M
    F -. "Email konfirmasi" .-> E["SMTP"]
```


## Desain

Aplikasi berjalan di **https://tavrena.afatyo.web.id**. Mockup statis dari tahap desain ada di folder [`mockup/`](mockup/) dan bisa dibuka langsung di browser.

| Halaman | Isi |
|---|---|
| [Login](mockup/login.html) | Masuk, validasi form, daftar akun dengan konfirmasi link email |
| [User](mockup/user.html) | Daftar tiket per status, buat tiket, riwayat pesan |
| [Agent](mockup/staff.html) | Antrean urut prioritas, balas pesan, ubah status |
| [Manager](mockup/manager.html) | Ringkasan severity, beban per agent, assign, cari dan filter tiket |
| [Super Admin](mockup/admin.html) | Kelola user, role, dan permission |

### Palet warna

Semua warna dipakai solid, tanpa gradasi.

| Warna | Kode | Dipakai untuk |
|---|---|---|
| Blanche White | `#FEFFFC` | Latar halaman, sidebar, kartu |
| Ink | `#0A0A0D` | Teks, garis tepi, bayangan |
| Plum Violet | `#8116E0` | Kotak ringkasan, status Open, bubble chat agent, link |
| Banana Yellow | `#D0FF00` | Menu aktif, tombol utama, status Complete, severity Low |

Warna severity: High `#E5213F`, Medium `#FFB020`, Low `#D0FF00`.

### Tipografi dan gaya

- **Bricolage Grotesque** untuk judul, angka, dan teks utama.
- **IBM Plex Mono** untuk nomor tiket, label, waktu, dan badge.
- Gaya brutalist bertema tiket: sudut tegas, garis tepi 1.5px, bayangan solid tanpa blur, kartu tiket bertakik, dan garis putus-putus seperti perforasi karcis.

### Logo

<picture>
    <source media="(prefers-color-scheme: dark)" srcset="mockup/assets/logo-mark-white.svg">
    <img src="mockup/assets/logo-mark.svg" alt="Logo Tavrena" width="64">
  </picture>

Logo **Tiles**: empat ubin tiket, satu bergeser keluar sebagai tiket yang sedang ditangani. File ada di [`mockup/assets/`](mockup/assets/): `logo-mark.svg` untuk latar terang, `logo-mark-white.svg` untuk latar gelap atau violet, versi beranimasi `logo-mark-animated.svg` dan `logo-mark-white-animated.svg`, serta `favicon.svg`. Referensi logo lain ada di [`mockup/logo-referensi/`](mockup/logo-referensi/).

## Penerapan Logika dan Algoritma

- **Percabangan (`if/else`)**: cek role sebelum menampilkan menu, transisi status yang valid, badge warna severity.
- **Perulangan (`for/while`)**: render daftar tiket dan riwayat pesan dari array JSON, hitung ringkasan per severity.
- **Fungsi**: modul `api.js` (request AJAX), `validator.js`, `render.js`.
- **Validasi data**: email valid, password minimal 8 karakter, judul dan deskripsi tiket wajib, severity harus salah satu dari daftar.
- **Algoritma inti**:
  - *Prioritas antrean*: tiket diurutkan berdasarkan bobot severity (High=3, Medium=2, Low=1) lalu umur tiket.
  - *Auto assign*: tiket baru diberikan ke agent dengan jumlah tiket Open paling sedikit (round robin berbasis beban).
  - *Transisi status*: Open → Pending atau Complete, Pending → Open atau Complete, dan Complete → Open oleh staf. Balasan pelapor pada tiket Pending mengembalikan status ke Open.

## Contoh AJAX + JSON

```js
// Contoh ringkas. Versi lengkapnya fungsi muatTiket() di assets/js/tickets.js
async function loadTickets(filter) {
  const params = new URLSearchParams(filter);
  const res = await fetch(`/api/tickets?${params}`);
  const data = await res.json();
  renderTickets(data.tickets);
}
```

Respons JSON:

```json
{
  "status": "success",
  "tickets": [
    { "id": 12, "title": "Email tidak bisa login", "severity": "High", "status": "Open", "agent": { "id": 3, "name": "Bima Pratama" } }
  ]
}
```

## Struktur Folder

```
tavrena/
├── index.html            # login
├── register.html
├── dashboard.html
├── tickets.html
├── ticket-detail.html
├── users.html
├── profile.html
├── lupa-password.html
├── reset-password.html
├── 404.html, 500.html    # halaman error
├── presentasi.html        # deck presentasi akhir (12 slide)
├── presentasi/index.html  # salinan deck yang berdiri sendiri
├── assets/
│   ├── css/style.css
│   ├── img/              # logo dan favicon
│   └── js/ (api.js, validator.js, render.js, layout.js,
│            app.js, tickets.js, detail.js, dashboard.js,
│            users.js, profile.js, notifications.js, reset.js, dialog.js)
├── mockup/               # mockup statis (HTML, CSS, JS, data dummy, logo)
├── app.py                # server Flask, endpoint /api/*, keluaran JSON
├── backend/
│   ├── auth.py           # API registrasi, login, konfirmasi email
│   ├── tickets.py        # API CRUD tiket, filter, assign, ringkasan
│   ├── messages.py       # API riwayat pesan dan transisi status
│   ├── users.py          # API kelola user dan role (super admin)
│   ├── profile.py        # API profil akun sendiri
│   ├── notifications.py  # API notifikasi dalam aplikasi
│   ├── attachments.py    # API unggah dan unduh lampiran
│   ├── storage.py        # penyimpanan file lampiran
│   ├── ratelimit.py      # pembatasan percobaan login
│   ├── reset.py          # lupa password lewat email
│   ├── events.py         # riwayat aktivitas tiket
│   ├── bulk.py           # aksi massal tiket
│   ├── assign.py         # algoritma prioritas antrean dan auto assign
│   ├── roles.py          # middleware login dan pembatasan role
│   ├── mailer.py         # kirim email konfirmasi (SMTP)
│   └── db.py             # koneksi MySQL dan helper query
├── tests/
│   ├── api_tickets_test.py     # uji API tiket, pesan, dan status
│   ├── api_users_test.py       # uji API kelola user dan role
│   ├── api_profile_test.py     # uji API profil akun
│   ├── api_notifications_test.py  # uji API notifikasi
│   ├── api_attachments_test.py  # uji API lampiran
│   ├── api_ratelimit_test.py    # uji rate limit login
│   ├── api_reset_test.py        # uji lupa password
│   ├── api_events_test.py       # uji riwayat aktivitas & ekspor CSV
│   ├── api_bulk_rating_test.py  # uji aksi massal & rating kepuasan
│   └── api_sla_test.py          # uji tenggat (SLA)
├── scripts/buat_super_admin.py # buat atau ubah akun super admin
├── requirements.txt
├── LICENSE               # lisensi MIT
├── Dockerfile            # image backend Flask
├── docker-compose.yml    # service app + db (MySQL)
├── .env.example          # variabel DB, SMTP, secret
├── database/
│   ├── schema.sql
│   ├── seed.sql
│   └── migrations/     # migrasi untuk database yang sudah berisi data
└── docs/                 # dokumen, flowchart, desain UI
```

## Tim

| Peran | Nama | Tanggung Jawab |
|---|---|---|
| Project Manager | Muhammad Afatyo Ikhsan | Jadwal, koordinasi tim, review, dokumen deskripsi proyek |
| UI/UX Designer | Devani Arlenia | Wireframe, mockup desktop dan mobile, design system |
| Frontend Developer | Fikri Nabhan | HTML, CSS, Bootstrap, JavaScript, integrasi AJAX |
| Backend Developer | Zalfa Aisyah Putri | Database, REST API Python (Flask), auth, konfirmasi email |
| System Analyst | Said Anwari | Analisis kebutuhan, flowchart, ERD, dokumentasi AJAX/JSON, pengujian |

## Timeline (1 Bulan)

| Minggu | Tanggal | Fokus | Output |
|---|---|---|---|
| 1 | 24 – 30 Nov 2026 | Analisis dan desain | Dokumen deskripsi proyek, pembagian tugas, flowchart, ERD, wireframe |
| 2 | 1 – 7 Des 2026 | Fondasi | Mockup final, schema database, auth + konfirmasi link, layout dasar |
| 3 | 8 – 14 Des 2026 | Fitur inti | CRUD tiket, riwayat pesan, status, severity, role, pencarian dan filter |
| 4 | 15 – 21 Des 2026 | Finalisasi | Dashboard ringkasan, mobile polish, pengujian, dokumentasi AJAX/JSON, presentasi |

Rincian task ada di GitHub Project **Tavrena Roadmap**.

## Deliverable

1. Dokumen deskripsi proyek dan latar belakang masalah
2. Pembagian tugas anggota kelompok
3. Flowchart / diagram alur algoritma
4. Desain antarmuka aplikasi
5. Source code aplikasi
6. Dokumentasi penerapan AJAX dan JSON

## Menjalankan Secara Lokal

```bash
git clone https://github.com/afatyoo/tavrena.git
cd tavrena
cp .env.example .env
docker compose up -d --build
```

Service yang jalan:

| Service | Isi | Port |
|---|---|---|
| `app` | Flask (API + file HTML statis) | 8000 |
| `db` | MySQL 8, `database/schema.sql` otomatis di-import saat pertama jalan | 3306 |

Perintah berguna:

```bash
docker compose logs -f app   # lihat log backend
docker compose down          # hentikan semua service
```

Buka `http://localhost:8000`.

Akun contoh untuk percobaan lokal, semuanya memakai password `password123`:

| Role | Email |
|---|---|
| Super Admin | `admin@tavrena.test` |
| Manager | `rina@tavrena.test` |
| Agent | `bima@tavrena.test`, `sari@tavrena.test` |
| User | `andi@tavrena.test`, `dewi@tavrena.test` |

Akun ini hanya untuk komputer sendiri. Jangan dipakai di server publik.

## Lisensi

Tavrena memakai [lisensi MIT](LICENSE). Hak cipta dipegang bersama oleh kelima anggota tim.
