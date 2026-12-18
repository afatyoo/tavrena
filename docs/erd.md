# ERD dan Rancangan Tabel Tavrena

PIC: Said Anwari, Zalfa Aisyah Putri · Issue #5

## 1. Diagram relasi

```mermaid
erDiagram
    TENANTS ||--o{ USERS : "punya"
    TENANTS ||--o{ TICKETS : "punya"
    USERS ||--o{ TICKETS : "membuat (created_by)"
    USERS |o--o{ TICKETS : "menangani (assigned_to)"
    TICKETS ||--o{ MESSAGES : "berisi"
    USERS ||--o{ MESSAGES : "mengirim"
    TICKETS ||--o{ ATTACHMENTS : "punya"
    MESSAGES |o--o{ ATTACHMENTS : "ditempeli"
    USERS ||--o{ ATTACHMENTS : "mengunggah"
    USERS ||--o{ NOTIFICATIONS : "menerima"
    TICKETS |o--o{ NOTIFICATIONS : "memicu"
    TICKETS ||--o{ TICKET_EVENTS : "mencatat"
    USERS |o--o{ TICKET_EVENTS : "melakukan"
    USERS ||--o{ PASSWORD_RESETS : "meminta"

    TENANTS {
        int id PK
        varchar name
        varchar slug UK
        timestamp created_at
    }
    USERS {
        int id PK
        int tenant_id FK
        varchar name
        varchar email
        varchar password_hash
        enum role
        tinyint is_verified
        tinyint is_active
        varchar verify_token
        timestamp created_at
    }
    TICKETS {
        int id PK
        int tenant_id FK
        varchar title
        text description
        enum severity
        enum impact
        tinyint is_triaged
        int triaged_by FK
        timestamp triaged_at
        enum status
        tinyint satisfaction
        varchar satisfaction_note
        timestamp satisfaction_at
        int created_by FK
        int assigned_to FK
        timestamp created_at
        timestamp updated_at
    }
    MESSAGES {
        int id PK
        int ticket_id FK
        int sender_id FK
        text body
        timestamp created_at
    }
    ATTACHMENTS {
        int id PK
        int tenant_id FK
        int ticket_id FK
        int message_id FK
        int uploaded_by FK
        varchar nama_asli
        varchar nama_simpan UK
        varchar mime
        int ukuran
        timestamp created_at
    }
    NOTIFICATIONS {
        int id PK
        int tenant_id FK
        int user_id FK
        int ticket_id FK
        enum kind
        varchar title
        varchar body
        tinyint is_read
        timestamp created_at
    }
    TICKET_EVENTS {
        int id PK
        int tenant_id FK
        int ticket_id FK
        int actor_id FK
        enum kind
        varchar detail
        timestamp created_at
    }
    PASSWORD_RESETS {
        int id PK
        int user_id FK
        char token_hash UK
        timestamp kedaluwarsa
        tinyint dipakai
        timestamp dibuat_pada
    }
    LOGIN_ATTEMPTS {
        bigint id PK
        varchar email
        varchar ip
        timestamp dicoba_pada
    }
```

Tabel `login_attempts` tidak punya relasi karena mencatat email yang dicoba, termasuk yang tidak terdaftar.

## 2. Penjelasan relasi

| Relasi | Jenis | Arti |
|---|---|---|
| tenants ke users | Satu ke banyak | Satu perusahaan klien punya banyak akun |
| tenants ke tickets | Satu ke banyak | Tiket selalu milik satu perusahaan, sehingga data antar klien tidak tercampur |
| users ke tickets (created_by) | Satu ke banyak | Satu user bisa membuat banyak tiket |
| users ke tickets (assigned_to) | Nol atau satu ke banyak | Tiket boleh belum punya agent, satu agent menangani banyak tiket |
| tickets ke messages | Satu ke banyak | Satu tiket punya banyak pesan (riwayat pesan). Pesan ikut terhapus jika tiket dihapus |
| users ke messages | Satu ke banyak | Satu akun bisa mengirim banyak pesan |

## 3. Kamus data

### tenants
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | INT, PK | Nomor unik perusahaan |
| name | VARCHAR(120) | Nama perusahaan |
| slug | VARCHAR(60), unik | Nama pendek untuk subdomain, misalnya `acme` |
| created_at | TIMESTAMP | Waktu dibuat |

### users
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | INT, PK | Nomor unik akun |
| tenant_id | INT, FK | Perusahaan pemilik akun |
| name | VARCHAR(100) | Nama lengkap |
| email | VARCHAR(150) | Unik di dalam satu tenant |
| password_hash | VARCHAR(255) | Password yang sudah di-hash |
| role | ENUM | `super_admin`, `manager`, `agent`, `user` |
| is_verified | TINYINT(1) | 1 jika link konfirmasi sudah diklik |
| is_active | TINYINT(1) | 0 jika akun dinonaktifkan Super Admin |
| verify_token | VARCHAR(64) | Token di link konfirmasi, dikosongkan setelah dipakai |
| created_at | TIMESTAMP | Waktu daftar |

### tickets
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | INT, PK | Nomor tiket |
| tenant_id | INT, FK | Perusahaan pemilik tiket |
| title | VARCHAR(200) | Judul keluhan |
| description | TEXT | Isi keluhan |
| severity | ENUM | `High`, `Medium`, `Low`. Bawaan `Medium` sampai dinilai staf |
| impact | ENUM, boleh kosong | Tingkat gangguan dari pelapor |
| is_triaged | TINYINT(1) | 1 jika severity sudah dinilai staf |
| triaged_by, triaged_at | INT FK dan TIMESTAMP, boleh kosong | Penilai dan waktu penilaian |
| status | ENUM | `Open`, `Pending`, `Complete` |
| satisfaction | TINYINT, boleh kosong | Rating 1 sampai 5 |
| satisfaction_note, satisfaction_at | VARCHAR(255) dan TIMESTAMP, boleh kosong | Catatan dan waktu rating |
| created_by | INT, FK | User yang membuat |
| assigned_to | INT, FK, boleh kosong | Agent yang menangani |
| created_at | TIMESTAMP | Dipakai untuk urutan antrean |
| updated_at | TIMESTAMP | Berubah otomatis setiap tiket diubah |

### messages
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | INT, PK | Nomor pesan |
| ticket_id | INT, FK | Tiket tempat pesan dikirim |
| sender_id | INT, FK | Pengirim, bisa user atau agent |
| body | TEXT | Isi pesan |
| created_at | TIMESTAMP | Waktu kirim |

### Tabel pendukung
| Tabel | Isi |
|---|---|
| attachments | Data file lampiran. `nama_simpan` adalah nama acak di disk |
| notifications | Pemberitahuan per akun. `kind`: `balasan`, `status`, `assign`, `triase`, `sistem` |
| ticket_events | Riwayat aktivitas tiket. `kind`: `tiket`, `status`, `assign`, `triase`, `lampiran`, `pesan` |
| password_resets | Hash token lupa password, masa berlaku, dan tanda sudah dipakai |
| login_attempts | Email, alamat IP, dan waktu login gagal |

## 4. Index

| Tabel | Index | Dipakai untuk |
|---|---|---|
| users | (tenant_id, email) unik | Login dan cek email ganda |
| tickets | (tenant_id, status, severity) | Ringkasan dan filter di dashboard |
| tickets | (assigned_to, status) | Antrean agent dan hitung beban untuk auto assign |
| messages | (ticket_id, created_at) | Menampilkan riwayat pesan berurutan |
