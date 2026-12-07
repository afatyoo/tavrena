# API Kelola User dan Role

Dokumentasi pendukung untuk fitur "Kelola user dan role" (Super Admin) yang dipakai halaman `users.html`.

Implementasi: `backend/users.py`. Semua endpoint wajib login dan dibatasi ke tenant user yang masuk.

## 1. Daftar endpoint

| Method | Path | Akses | Keterangan |
|---|---|---|---|
| GET | `/api/users` | super_admin, manager | Daftar user + jumlah tiket |
| POST | `/api/users` | super_admin | Tambah user (langsung aktif dan terverifikasi) |
| PATCH | `/api/users/<id>` | super_admin | Ubah nama, role, atau status aktif |
| POST | `/api/users/<id>/reset-password` | super_admin | Ganti password user lain |
| DELETE | `/api/users/<id>` | super_admin | Hapus user yang belum punya riwayat |

Manager hanya menerima daftar berisi role `agent` (untuk memantau beban tim). Role `agent` dan `user` dibalas 403.

## 2. Bentuk data user

```json
{ "id": 3, "name": "Bima Pratama", "email": "bima@tavrena.test",
  "role": "agent", "is_active": true, "is_verified": true,
  "created_at": "2026-12-04T09:12:00Z",
  "tiket_dibuat": 0, "tiket_ditangani": 2 }
```

`tiket_dibuat` = jumlah tiket yang dibuat user tersebut. `tiket_ditangani` = tiket yang di-assign ke dia dan belum `Complete` (dipakai sebagai beban kerja agent).

## 3. Parameter daftar user

| Parameter | Nilai | Keterangan |
|---|---|---|
| `role` | `super_admin`, `manager`, `agent`, `user` | filter role |
| `active` | `1` atau `0` | filter status akun |
| `q` | teks bebas | cari nama atau email |

Urutan hasil: super_admin → manager → agent → user, lalu nama A–Z.

## 4. Tambah user

```json
POST /api/users
{ "name": "Uji Agent", "email": "uji.agent@tavrena.test",
  "password": "rahasia123", "role": "agent" }
```

Aturan validasi sama dengan registrasi: nama minimal 3 karakter, email valid dan belum terdaftar, password minimal 8 karakter dengan huruf dan angka, role harus salah satu dari empat role.

## 5. Ubah user

```json
PATCH /api/users/7
{ "role": "manager", "is_active": false }
```

Pengaman yang dipasang:

| Aturan | Balasan |
|---|---|
| Tidak boleh mengubah role akun sendiri | 400 |
| Tidak boleh menonaktifkan akun sendiri | 400 |
| Tidak boleh menonaktifkan super admin aktif terakhir | 400 |
| Role tidak dikenal | 400 |

Akun yang dinonaktifkan langsung tidak bisa memakai API walaupun cookie session-nya masih ada, karena `current_user()` di `backend/roles.py` selalu memeriksa `is_active`.

## 6. Reset password dan hapus

- `POST /api/users/<id>/reset-password` dengan `{ "password": "..." }`. Reset untuk akun sendiri ditolak; gunakan menu profil nanti.
- `DELETE /api/users/<id>` hanya berhasil kalau user belum punya tiket dan belum pernah mengirim pesan. Kalau punya riwayat, balasannya 409 dengan saran menonaktifkan akun supaya data tiket tetap utuh.

## 7. Hasil pengujian

Diuji dengan `tests/api_users_test.py` (27 pemeriksaan, semua lolos):

| Skenario | Hasil |
|---|---|
| Super admin melihat semua user | 200, 8 user |
| Manager hanya melihat agent | 200, hanya role agent |
| Agent dan user membuka daftar user | 403 |
| Tambah user, email duplikat | 201, 409 |
| Nama/email/password/role tidak valid | 400 |
| Manager menambah atau mengubah user | 403 |
| Ubah role agent → manager, nonaktifkan, aktifkan | 200 |
| Ubah role/nonaktifkan akun sendiri | 400 |
| Reset password lalu login dengan password baru | 200 |
| Reset password akun sendiri, password lemah | 400 |
| Hapus user tanpa riwayat | 200 |
| Hapus user yang punya tiket | 409 |
| Halaman `users.html` di Chrome | 8 baris, badge role benar, tombol aksi sesuai role |
