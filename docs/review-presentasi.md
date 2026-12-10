# Review Akhir dan Panduan Presentasi

PIC: Muhammad Afatyo Ikhsan · Issue #23

## 1. Checklist review akhir

| Aspek | Yang diperiksa | Status |
|---|---|---|
| Roadmap | 24 issue (#1–#24) tertutup, tidak ada pekerjaan menggantung | ✅ |
| Repo | hanya branch `main`, `main` = `origin/main`, working tree bersih | ✅ |
| Kode | tidak ada kredensial di repo (`.env` masuk `.gitignore`) | ✅ |
| Database | 7 migrasi (`002`–`008`) terdokumentasi dan sudah dijalankan di lokal + produksi | ✅ |
| Pengujian | 10 berkas tes, 231 pemeriksaan, semua lolos | ✅ |
| Dokumentasi | 23 berkas di `docs/`, termasuk kontrak API dan panduan operasional | ✅ |
| Tampilan | desktop & mobile (390 px) tanpa overflow horizontal; mode gelap berfungsi | ✅ |
| Keamanan | query berparameter, escape HTML, rate limit, cookie `Secure`, file sensitif 404 | ✅ |
| Produksi | HTTPS, health check, backup harian, DKIM/SPF/DMARC | ✅ |
| Presentasi | `presentasi.html` (12 slide) + panduan demo di bawah | ✅ |

Yang **belum** ada dan sebaiknya disebut jujur saat sidang: UI multi-tenant, notifikasi realtime, integrasi WhatsApp, lampiran lebih dari 5 MB, dua faktor (2FA).

## 2. Persiapan 15 menit sebelum tampil

```bash
# 1. pastikan aplikasi hidup
curl -s https://tavrena.afatyo.web.id/api/health

# 2. reset data demo supaya bersih (opsional, hati-hati menghapus data)
ssh root@139.144.127.223
cd /opt/tavrena && docker compose restart app

# 3. siapkan akun demo di browser lain (mode incognito)
#    rina@tavrena.test / password123      (manager)
#    bima@tavrena.test / password123      (agent)
#    andi@tavrena.test / password123      (user)
#    afatyo.ajeung@gmail.com              (super admin — password pribadi)

# 4. buka slide presentasi
#    https://tavrena.afatyo.web.id/presentasi.html
```

Tips: pakai dua jendela browser (user dan agent) supaya alur balasan terlihat hidup. Nyalakan mode gelap di satu jendela untuk menunjukkan tema.

## 3. Skrip demo 10 menit

| Waktu | Siapa | Yang dilakukan |
|---|---|---|
| 0:00–1:30 | Afatyo | Slide 1–2: masalah, solusi, tim. Sebut aplikasi sudah live, bukan mockup |
| 1:30–3:00 | **Andi (user)** | Login → buat tiket ("Printer lantai 3 macet", tingkat gangguan Menghambat) → tunjukkan tiket langsung dapat agent dan badge **Belum dinilai** |
| 3:00–5:00 | **Bima (agent)** | Antrean prioritas → buka tiket → **nilai severity High** → balas → ubah status Pending. Tunjukkan notifikasi lonceng di jendela user |
| 5:00–6:30 | **Andi (user)** | Baca notifikasi → balas tiket (status otomatis kembali Open) → lampirkan screenshot → rating bintang setelah agent menutup tiket |
| 6:30–8:00 | **Rina (manager)** | Dashboard (severity, ketaatan tenggat) → tabel semua tiket → assign massal 2 tiket → ekspor CSV → buka file CSV di Excel |
| 8:00–9:00 | **Afatyo (super admin)** | Kelola user: ubah role, nonaktifkan akun → tunjukkan akun nonaktif langsung tidak bisa masuk |
| 9:00–10:00 | Afatyo | Slide 8–12: keamanan, 231 pengujian, produksi (HTTPS + email DKIM), pembagian tugas, penutup |

Cadangan kalau waktu mepet: lewati bagian super admin dan ekspor CSV, langsung ke slide penutup.

## 4. Antisipasi pertanyaan dosen

| Pertanyaan | Jawaban singkat |
|---|---|
| Kenapa severity tidak dipilih pelapor? | Dari sisi pelapor semua terasa urgent, jadi hampir semua tiket akan High dan bobot antrean kehilangan arti. Severity adalah hasil penilaian tim, pelapor hanya memberi tingkat gangguan sebagai konteks. |
| Bagaimana keamanan antar user? | Setiap query difilter `tenant_id` dan cakupan role; tiket yang bukan miliknya dibalas 404, bukan 403, supaya keberadaannya tidak bocor. |
| Kalau dua agent punya beban sama? | Auto assign memilih id terkecil (sudah dites). |
| Bagaimana kalau SMTP mati? | Email dikirim di thread terpisah; kalau gagal hanya dicatat di log, aksi tiket tetap berhasil. Kalau `SMTP_HOST` kosong, tautan dicetak di log. |
| Kenapa pakai Docker? | Lingkungan sama di laptop dan server, deploy satu perintah, MySQL dan versi Python konsisten. |
| Bagaimana kalau data hilang? | Backup harian `mysqldump` jam 02:15, simpan 7 hari, dengan rotasi dan pengecekan file kosong. Ada panduan restore di dokumentasi. |
| Apa yang belum selesai? | UI multi-tenant, notifikasi realtime, integrasi WhatsApp. Semuanya sudah dicatat sebagai langkah lanjut. |
| Bagian mana yang paling sulit? | Triase severity dan transisi status: harus konsisten di API, di UI, dan di riwayat aktivitas, tanpa membocorkan data antar user. |

## 5. Pembagian menjawab

- **Afatyo**: alur kerja tim, roadmap, deploy, keputusan desain (triase severity), presentasi umum.
- **Zalfa**: API, database, autentikasi, keamanan, Docker.
- **Fikri**: halaman, AJAX, validasi, tampilan mobile.
- **Devani**: design system, warna, tipografi, mode gelap, aksesibilitas.
- **Said**: analisis kebutuhan, flowchart, ERD, pengujian, dokumentasi AJAX/JSON.

## 6. Berkas pendukung

| Berkas | Isi |
|---|---|
| `presentasi.html` | Deck 12 slide, navigasi panah/klik/geser, bisa dibuka `#9` untuk lompat ke slide tertentu |
| `docs/pengujian.md` | Laporan pengujian lengkap per skenario |
| `docs/operasional-produksi.md` | Perintah harian, backup, restore, pemecahan masalah |
| `docs/ajax-json.md` | Kontrak JSON semua endpoint + contoh `fetch` |
| `docs/analisis-kebutuhan.md`, `docs/flowchart/`, `docs/erd.md` | Dokumen analisis tim |
