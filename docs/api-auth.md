# API Registrasi, Login, dan Konfirmasi Email

PIC: Zalfa Aisyah Putri · Issue #9 dan #14

Semua endpoint mengembalikan JSON dengan bentuk dasar:

```json
{ "status": "success", "message": "...", "user": { } }
```

Kalau gagal, `status` berisi `error`, `message` berisi alasan yang aman ditampilkan ke pengguna, dan kode HTTP menyesuaikan (400, 401, 403, 409).

## 1. Daftar endpoint

| Method | Path | Akses | Keterangan |
|---|---|---|---|
| POST | `/api/auth/register` | publik | Buat akun baru, kirim link konfirmasi ke email |
| GET | `/api/auth/verify?token=...` | publik | Aktifkan akun, lalu redirect ke `index.html?verified=1` |
| POST | `/api/auth/login` | publik | Masuk, session disimpan di cookie |
| POST | `/api/auth/logout` | login | Hapus session |
| GET | `/api/auth/me` | login | Data user yang sedang masuk |
| GET | `/api/health` | publik | Cek server dan koneksi database |

## 2. Aturan validasi

Aturan di server dibuat sama dengan `assets/js/validator.js`, jadi data yang lolos di browser tetap diperiksa ulang:

| Field | Aturan |
|---|---|
| `name` | minimal 3 karakter |
| `email` | format email, disimpan huruf kecil |
| `password` | minimal 8 karakter, mengandung huruf dan angka |

Email harus unik per tenant. Pendaftar baru otomatis masuk role `user` di tenant demo (id 1) dan `is_verified` = 0.

## 3. Alur konfirmasi email

1. `POST /api/auth/register` membuat baris di tabel `users` dengan `verify_token` acak (64 karakter hex).
2. Server mengirim email berisi link `{APP_URL}/api/auth/verify?token=...`.
   Kalau `SMTP_HOST` kosong, link dicetak di log container: `docker compose logs app | grep verify`.
3. Link dibuka → `is_verified` jadi 1 dan `verify_token` dikosongkan, jadi link hanya bisa dipakai sekali.
4. Login sebelum konfirmasi ditolak dengan kode 403.

## 4. Session

- Disimpan di cookie Flask (`HttpOnly`, `SameSite=Lax`).
- Di produksi (HTTPS) set `SESSION_COOKIE_SECURE=1` agar cookie hanya dikirim lewat HTTPS
- `session.clear()` dipanggil sebelum login supaya session lama tidak bisa dipakai ulang (session fixation).
- Logout mengosongkan session, sehingga `/api/auth/me` berikutnya membalas 401.

## 5. Pembatasan akses per role (issue #14)

`backend/roles.py` menyediakan tiga hal:

| Fungsi / dekorator | Fungsi |
|---|---|
| `current_user()` | Ambil user dari session, dicek ulang ke database |
| `@login_required` | Endpoint hanya untuk user yang sudah masuk, hasilnya ada di `g.user` |
| `@role_required("manager", "super_admin")` | Endpoint hanya untuk role yang disebutkan |

Catatan penting: user diambil ulang dari database setiap request, jadi akun yang `is_active` = 0 langsung tidak bisa memakai API walaupun cookie session-nya masih ada.

Contoh pemakaian untuk issue berikutnya:

```python
from backend.roles import login_required, role_required

@bp.delete("/tickets/<int:ticket_id>")
@role_required("manager", "super_admin")
def delete_ticket(ticket_id):
    ...
```

## 6. Cara menguji manual

```bash
# daftar
curl -s -X POST localhost:8000/api/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"name":"Uji Coba","email":"uji@tavrena.test","password":"rahasia123"}'

# salin link konfirmasi dari log, lalu buka linknya
docker compose logs app | grep -o 'http://[^ ]*verify?token=[a-f0-9]*' | tail -1

# login (simpan cookie), cek session, logout
curl -s -c /tmp/tv.jar -X POST localhost:8000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"uji@tavrena.test","password":"rahasia123"}'
curl -s -b /tmp/tv.jar localhost:8000/api/auth/me
curl -s -b /tmp/tv.jar -X POST localhost:8000/api/auth/logout
```

Hasil pengujian di Docker Compose (MySQL 8, gunicorn 2 worker):

| Skenario | Hasil |
|---|---|
| Register valid | 201, akun masuk dengan `is_verified` = 0 |
| Register email duplikat | 409 |
| Register email/password tidak valid | 400 |
| Login sebelum konfirmasi | 403 |
| Buka link konfirmasi | redirect `?verified=1`, token jadi NULL |
| Buka link konfirmasi dua kali | redirect `?verified=0` |
| Login benar / password salah | 200 / 401 |
| `/me` tanpa session, setelah logout | 401 |
| `@role_required` untuk role lain | 403 |
| Akun `is_active` = 0 | 401 walau session masih ada |
| Akun seed `rina@tavrena.test` / `password123` | login berhasil, role `manager` |
