# API Profil Akun

Dokumentasi pendukung halaman `profile.html`. Implementasi: `backend/profile.py`.

| Method | Path | Akses | Keterangan |
|---|---|---|---|
| GET | `/api/profile` | login | Data akun sendiri + jumlah tiket dan pesan |
| PATCH | `/api/profile` | login | Ubah nama sendiri |
| POST | `/api/profile/password` | login | Ganti password sendiri |

```json
POST /api/profile/password
{ "password_lama": "password123", "password_baru": "baru12345", "ulangi": "baru12345" }
```

Aturan:

- Nama 3–100 karakter.
- Password baru minimal 8 karakter, mengandung huruf dan angka, harus sama dengan `ulangi`, dan tidak boleh sama dengan password lama.
- Password lama wajib benar (`check_password_hash`), password baru disimpan sebagai hash.
- Email sengaja tidak bisa diubah sendiri karena terkait link konfirmasi; perubahan email dilakukan super admin.

Hasil pengujian (`tests/api_profile_test.py`, 17 pemeriksaan, semua lolos): profil tanpa session 401, data akun sesuai, ubah nama 200, nama pendek/kepanjangan 400, password lama salah 400, password lemah 400, ulangi tidak sama 400, password sama dengan lama 400, ganti password 200, login memakai password baru 200, password lama tidak berlaku 401.
