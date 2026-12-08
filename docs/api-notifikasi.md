# API Notifikasi

Implementasi: `backend/notifications.py`. Notifikasi dibuat otomatis oleh backend, bukan oleh browser, supaya tidak bisa dipalsukan.

## 1. Endpoint

| Method | Path | Akses | Keterangan |
|---|---|---|---|
| GET | `/api/notifications` | login | Daftar notifikasi milik sendiri (default 20 terbaru) |
| GET | `/api/notifications?unread=1` | login | Hanya yang belum dibaca |
| GET | `/api/notifications/count` | login | Jumlah belum dibaca (dipakai badge lonceng) |
| POST | `/api/notifications/<id>/read` | login | Tandai satu sudah dibaca |
| POST | `/api/notifications/read-all` | login | Tandai semua sudah dibaca |

```json
{ "status": "success", "belum_dibaca": 2,
  "notifications": [
    { "id": 12, "ticket_id": 30, "kind": "balasan",
      "title": "Balasan baru dari Bima Pratama",
      "body": "#30 Sudah kami periksa, teknisi datang besok pagi.",
      "is_read": false, "created_at": "2026-12-07T22:10:05Z" } ] }
```

Jenis (`kind`): `balasan`, `status`, `assign`, `triase`, `sistem`.

## 2. Kapan notifikasi dibuat

| Kejadian | Penerima |
|---|---|
| Tiket baru dibuat dan di-assign | agent yang menerima |
| Manager melakukan assign manual | agent yang dipilih |
| Ada pesan baru di tiket | pembuat tiket dan agent penangan, **kecuali** pengirim |
| Status tiket berubah | pihak lain di tiket |
| Severity ditetapkan (triase) | pembuat tiket dan agent lain |

Aturan penting: **pelaku aksi tidak menerima notifikasi atas aksinya sendiri**. Kalau agent membalas, yang diberi tahu adalah pembuat tiket, bukan agent itu sendiri.

## 3. Email pemberitahuan

Notifikasi `balasan` juga dikirim ke email penerima lewat `kirim_pemberitahuan()` di `backend/mailer.py`, memakai template HTML yang sama temanya dengan email konfirmasi akun.

- Email dikirim di thread terpisah (`threading.Thread`), jadi API tidak menunggu SMTP. Kalau gateway email lambat atau mati, permintaan tetap selesai.
- Gagal kirim email hanya dicatat di log (`[notifikasi] email gagal: ...`), tidak menggagalkan aksi tiket.
- Notifikasi `assign` tidak dikirim lewat email supaya kotak masuk agent tidak penuh.
- Kalau `SMTP_HOST` kosong, isi pemberitahuan dicetak ke log container.

## 4. Pemeriksaan berkala di browser

`assets/js/notifications.js` memasang lonceng di topbar setiap halaman:

- Badge angka merah di pojok lonceng selama ada yang belum dibaca (maksimal `9+`).
- Panel berisi 15 notifikasi terbaru; yang belum dibaca diberi latar terang dan garis lime di kiri.
- Klik satu notifikasi → ditandai dibaca → langsung membuka halaman tiket terkait.
- Tombol **Tandai semua** menandai seluruh notifikasi sebagai dibaca.
- Jumlah diperiksa tiap **30 detik**, plus sekali setiap kali tab kembali aktif (`visibilitychange`), tanpa memuat ulang halaman.

## 5. Hasil pengujian

`tests/api_notifications_test.py` — **15 pemeriksaan, semua lolos**:

| Skenario | Hasil |
|---|---|
| Tanpa login membuka daftar notifikasi | 401 |
| Agent menerima notifikasi saat tiket di-assign | ya |
| Pembuat tiket tidak menerima notifikasi assign untuk dirinya | ya |
| Pembuat tiket menerima notifikasi balasan agent | ya |
| Agent menerima notifikasi balasan user | ya |
| Notifikasi status dan triase | ya |
| Tandai satu dibaca, jumlah berkurang | ya |
| Menandai notifikasi milik orang lain | 404 |
| Tandai semua dibaca | jumlah jadi 0 |
| Hapus tiket → notifikasinya ikut terhapus | cascade |

Uji antarmuka di Chrome headless: badge muncul (`2`), panel terbuka dengan 2 baris, klik notifikasi berpindah ke `ticket-detail.html?id=...` dan jumlah belum dibaca turun ke 0, tombol **Tandai semua** berhasil mengosongkan badge.
