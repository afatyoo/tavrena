# Operasional Produksi Tavrena

Panduan singkat untuk server produksi (`tavrena.afatyo.web.id`).

## 1. Lokasi dan perintah harian

| Hal | Nilai |
|---|---|
| Server | `ssh root@139.144.127.223` |
| Folder aplikasi | `/opt/tavrena` |
| Container | `tavrena-app-1` (Flask/gunicorn), `tavrena-db-1` (MySQL 8) |
| Reverse proxy | nginx → `127.0.0.1:8000`, HTTPS dari Let's Encrypt |
| Volume data | `tavrena_db_data` (MySQL), `tavrena_uploads` (lampiran) |
| Backup | `/root/backup/tavrena`, cron harian 02:15 |
| Skrip bantu | `/root/tavrena-tools/backup-tavrena.sh` |

```bash
cd /opt/tavrena
git pull --ff-only
docker compose up -d --build          # setelah kode berubah
docker compose logs -f app            # log aplikasi
docker compose ps                     # status container
curl -s localhost:8000/api/health     # cek cepat
```

**Penting:** setelah mengubah file HTML/JS/Python, selalu `docker compose up -d --build`. File disalin ke image saat build, bukan di-mount.

## 2. Migrasi database

Migrasi ada di `database/migrations/` dan dijalankan **sekali** per server, berurutan:

```bash
cd /opt/tavrena
docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" tavrena' \
  < database/migrations/002-triase-severity.sql
```

Yang sudah ada:

| Berkas | Isi |
|---|---|
| `002-triase-severity.sql` | kolom `impact`, `is_triaged`, `triaged_by`, `triaged_at` |
| `003-notifikasi.sql` | tabel `notifications` |
| `004-lampiran.sql` | tabel `attachments` |
| `005-rate-limit.sql` | tabel `login_attempts` |

Migrasi tidak dijalankan otomatis supaya aman untuk data yang sudah berisi. `database/schema.sql` sudah memuat semuanya untuk instalasi baru.

## 3. Backup database

Skrip: `/root/tavrena-tools/backup-tavrena.sh`, dijalankan cron setiap hari pukul 02:15.

- Hasil: `/root/backup/tavrena/tavrena-YYYYmmdd-HHMMSS.sql.gz`
- Menyimpan **7 hari** terakhir, sisanya dihapus otomatis
- Memakai `mysqldump --single-transaction` sehingga tidak mengunci tabel saat aplikasi dipakai
- Berkas kosong dianggap gagal dan dihapus (tidak menimpa dengan dump rusak)

```bash
# jalankan manual
/root/tavrena-tools/backup-tavrena.sh

# lihat daftar backup
ls -lh /root/backup/tavrena/

# cek isi backup (harus ada CREATE TABLE)
zcat /root/backup/tavrena/tavrena-TERBARU.sql.gz | less

# pulihkan dari backup
zcat /root/backup/tavrena/tavrena-TERBARU.sql.gz | \
  docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD"'
```

Saran: sekali-sebulan salin satu dump ke luar server (laptop atau storage lain), karena backup di server yang sama tidak menolong kalau server hilang.

## 4. Lampiran

- Disimpan di volume `uploads` → di dalam container `/data/uploads`
- **nginx wajib punya `client_max_body_size 8m`** di blok `location /`. Batas bawaan nginx hanya 1 MB, sehingga unggahan di atas 1 MB dibalas `413 Request Entity Too Large` walaupun aplikasi mengizinkan sampai 5 MB. Nilai 8m memberi ruang untuk berkas 5 MB ditambah overhead `multipart/form-data`
- Jangan mengubah volume ini tanpa memindahkan isinya, karena baris `attachments` di database hanya menyimpan nama file acak
- Batas: 5 MB per file, 10 file per tiket, jenis PNG/JPEG/GIF/WEBP/PDF

```bash
# lihat isi folder lampiran
docker compose exec app ls -la /data/uploads

# ukuran total
docker compose exec app du -sh /data/uploads
```

Kalau folder lampiran dan database tidak sinkron, barisnya berjumlah lebih banyak dari file (file hilang) atau sebaliknya. Endpoint unduh akan membalas 404 kalau filenya tidak ada.

## 5. Keamanan yang sudah dipasang

| Hal | Kondisi |
|---|---|
| Firewall (ufw) | **aktif**, default deny incoming; hanya 22, 80, 443 dibuka |
| Login SSH | **hanya kunci SSH**; password dimatikan (`PasswordAuthentication no`) |
| Port terbuka | 22, 80, 443 saja; 8000 dan 3306 hanya `127.0.0.1` |
| Cookie session | `Secure`, `HttpOnly`, `SameSite=Lax` |
| File sensitif | `backend/`, `database/`, `docs/`, `.env` → 404 |
| Rate limit login | 5 gagal / 15 menit per email, 20 per IP |
| DKIM | `wallet._domainkey.tavrena.afatyo.web.id`, `rsa-sha256` |
| SPF | `v=spf1 ip4:217.15.166.48 ~all` |
| DMARC | `p=none`, laporan ke `admin@afatyo.web.id` |
| HSTS | aktif di nginx |

### 5.1 Firewall dan SSH (dipasang 9 Des 2026)

Aturan firewall memakai ufw:

```bash
ufw status verbose                 # lihat aturan
ufw allow 443/tcp                  # tambah izin kalau perlu port baru
ufw delete allow 443/tcp           # cabut izin
```

Konfigurasi SSH ada di drop-in `/etc/ssh/sshd_config.d/99-tavrena-hardening.conf`:
`PermitRootLogin prohibit-password`, `PasswordAuthentication no`, `MaxAuthTries 4`.
Setelah mengubahnya, selalu:

```bash
sshd -t && systemctl reload ssh    # validasi dulu, baru reload
ssh -o PreferredAuthentications=publickey root@139.144.127.223   # uji dari terminal lain
```

> [!important] Kalau sampai terkunci
> Server punya konsol darurat di panel Linode (Lish / Glish). Dari situ:
> `systemctl status ssh`, `sshd -T`, atau kembalikan konfigurasi dari
> `/root/ssh-backup/` dan `/root/firewall-backup/`, lalu `systemctl reload ssh` dan `ufw disable`.

Backup konfigurasi sebelum perubahan: `/root/ssh-backup/sshd_config.*` dan `/root/firewall-backup/ufw-*`.

## 6. Kalau ada masalah

| Gejala | Periksa |
|---|---|
| Halaman 502 | `docker compose ps`, `docker compose logs app` |
| `database: tidak terhubung` | `docker compose logs db`, pastikan `.env` benar |
| Login selalu 429 | terlalu banyak percobaan; tunggu 15 menit atau kosongkan `login_attempts` |
| Email tidak terkirim | `docker compose logs app \| grep mailer`, cek port 587 ke `wallet` |
| Lampiran 404 | file di volume hilang; cek `docker compose exec app ls /data/uploads` |
| Tampilan tidak berubah setelah update | lupa `--build` pada `docker compose up` |
| Unggah lampiran 413 Request Entity Too Large | `client_max_body_size` nginx belum disetel (bawaan 1 MB) |
| Pesan/status tidak berubah di layar | halaman memeriksa tiap 7 detik; kalau macet, cek `/api/tickets/<id>/messages` dan tab Network |
