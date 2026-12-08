# Lupa Password (Mandiri)

Implementasi: `backend/reset.py`, halaman `lupa-password.html` dan `reset-password.html`.

## 1. Alur

```
lupa-password.html  →  POST /api/auth/forgot-password
                      server buat token acak, simpan HASH-nya,
                      kirim tautan lewat email
                            ↓
                      email berisi reset-password.html?token=...
                            ↓
reset-password.html →  GET  /api/auth/reset-password/check?token=...   (validasi)
                    →  POST /api/auth/reset-password                  (simpan)
                            ↓
                      password baru aktif, tautan tidak bisa dipakai lagi
```

## 2. Endpoint

| Method | Path | Keterangan |
|---|---|---|
| POST | `/api/auth/forgot-password` | minta tautan, body `{ "email": "..." }` |
| GET | `/api/auth/reset-password/check?token=...` | pastikan token masih berlaku |
| POST | `/api/auth/reset-password` | body `{ token, password, ulangi }` |

## 3. Pengamanan

| Hal | Cara |
|---|---|
| **Tidak bisa menebak email terdaftar** | balasan selalu sama: *"Kalau email itu terdaftar, kami sudah mengirim link…"*, baik email ada maupun tidak |
| Token tidak bisa dipakai kalau DB bocor | yang disimpan hanya **hash SHA-256**, token asli hanya ada di email |
| Berlaku terbatas | 60 menit (`RESET_BERLAKU_MENIT`) |
| Sekali pakai | setelah dipakai, `dipakai = 1` untuk seluruh token user itu |
| Tautan lama batal | permintaan baru menandai semua token lama user sebagai terpakai |
| Akun nonaktif | tidak dibuatkan token |
| Aturan password | minimal 8 karakter, ada huruf dan angka, `ulangi` harus sama |
| Token kedaluwarsa dibersihkan | `DELETE FROM password_resets WHERE kedaluwarsa < NOW()` saat ada permintaan baru |

## 4. Halaman

- `index.html` mendapat tautan **Lupa password?** di bawah tombol Masuk.
- `lupa-password.html`: form email. Setelah berhasil, form disembunyikan dan diganti pemberitahuan supaya tidak terkirim berulang.
- `reset-password.html`: memeriksa token dulu lewat `check`; kalau token tidak ada/kedaluwarsa, form tidak ditampilkan dan user diarahkan meminta tautan baru. Setelah password tersimpan, otomatis kembali ke halaman masuk dalam 2,5 detik.

## 5. Hasil pengujian

`tests/api_reset_test.py` — **17 pemeriksaan, semua lolos**:

| Skenario | Hasil |
|---|---|
| Permintaan untuk email terdaftar | 200, pesan umum |
| Permintaan untuk email tidak terdaftar | 200, pesan sama (tidak membocorkan) |
| Format email salah | 400 |
| Token di database berupa hash | ya (token asli tidak tersimpan) |
| Cek token valid / salah | 200 / 400 |
| Password lemah, ulangi tidak sama | 400 |
| Password baru tersimpan | 200, login dengan password baru berhasil |
| Password lama setelah reset | 401 |
| Token dipakai dua kali | 400 |
| Minta tautan baru | token lama batal, token baru berlaku |

Uji antarmuka: form lupa password berubah jadi pemberitahuan "Cek email kamu", halaman reset tanpa token menampilkan "Tautan tidak memuat token", dan token salah menampilkan pesan kedaluwarsa tanpa menampilkan form.

## 6. Catatan operasional

- `APP_URL` di `.env` harus berisi alamat publik (`https://tavrena.afatyo.web.id`) supaya tautan di email benar.
- Di lokal (`SMTP_HOST` kosong) tautan dicetak di log: `docker compose logs app | grep reset-password`.
- Untuk membersihkan token kedaluwarsa secara berkala, jalankan
  `DELETE FROM password_resets WHERE kedaluwarsa < UTC_TIMESTAMP();`
  (aman dijalankan kapan saja).
