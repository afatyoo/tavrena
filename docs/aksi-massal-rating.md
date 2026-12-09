# Aksi Massal dan Rating Kepuasan

## 1. Aksi massal tiket

**Endpoint:** `POST /api/tickets/bulk`

```json
{ "action": "status",  "ids": [12, 13, 14], "status": "Complete" }
{ "action": "assign",  "ids": [12, 13], "agent_id": 4 }
{ "action": "delete",  "ids": [12, 13] }
```

| Aksi | Akses | Keterangan |
|---|---|---|
| `status` | agent (tiketnya), manager, super_admin | satu status untuk semua tiket terpilih |
| `assign` | manager, super_admin | `agent_id` boleh `null` untuk melepas agent |
| `delete` | manager, super_admin | lampiran dan riwayat ikut terhapus |

Aturan:

- Maksimal 100 tiket sekali proses.
- Tiket yang tidak boleh disentuh user tersebut **dilewati**, bukan menggagalkan seluruh aksi. Balasan menyebutkan `dilewati` berisi id-nya.
- Setiap tiket yang diproses tetap mendapat catatan di `ticket_events` dan (untuk assign) notifikasi ke agent.
- Hapus massal membersihkan file lampiran lebih dulu lewat `storage.hapus_semua_tiket()`.

Di halaman daftar tiket (tampilan tabel untuk manager/super_admin) ada checkbox per baris, **checkbox pilih semua** di header, dan bilah aksi yang muncul setelah ada tiket dipilih. Aksi hapus memakai dialog konfirmasi bertema.

## 2. Rating kepuasan

Setelah tiket `Complete`, pembuat tiket dapat memberi nilai 1–5 bintang beserta catatan opsional.

**Endpoint:** `POST /api/tickets/<id>/rating` dengan `{ "satisfaction": 5, "note": "Cepat dan jelas" }`

| Aturan | Balasan |
|---|---|
| Hanya pembuat tiket | 403 |
| Hanya setelah status `Complete` | 400 |
| Nilai harus 1–5 angka | 400 |
| Boleh menilai ulang | 200, nilai terakhir yang dipakai |

Kolom baru di `tickets`: `satisfaction`, `satisfaction_note`, `satisfaction_at` (migrasi `008-rating.sql`).

`GET /api/tickets/stats` sekarang menambahkan:

```json
"rating": { "jumlah": 3, "rata_rata": 4.7 }
```

Di halaman detail tiket muncul kartu rating: pembuat tiket melihat 5 bintang yang bisa diklik + kolom catatan; setelah dinilai kartu berubah menjadi "Penilaian pelapor: 5/5" beserta catatannya. Staf ikut melihat hasilnya.

## 3. Hasil pengujian

`tests/api_bulk_rating_test.py` — **23 pemeriksaan, semua lolos**:

| Skenario | Hasil |
|---|---|
| Aksi tidak dikenal / daftar kosong / status tidak valid | 400 |
| User melakukan aksi massal | 403 |
| Agent melakukan assign massal | 403 |
| Status massal 3 tiket | 200, semua berubah |
| Assign massal ke agent | 200, semua tiket pindah agent |
| Assign ke user biasa | 400 |
| Rating tiket `Complete` | 200, nilai tersimpan |
| Menilai ulang + catatan | 200, nilai dan catatan diperbarui |
| Nilai 9 / bukan angka | 400 |
| Bukan pembuat tiket / manager | 404 / 403 |
| Rating saat tiket belum `Complete` | 400 |
| Statistik rating | `{ jumlah, rata_rata }` |
| Hapus massal 3 tiket | 200, semuanya 404 setelahnya |
| Id tanpa akses | 404 |

Uji antarmuka di Chrome headless:

- Centang 2 tiket → bilah aksi muncul "2 dipilih" → pilih **Tandai selesai** → alert "Status 2 tiket diubah ke Complete" dan status tiket benar-benar berubah.
- Tiket `Complete` dibuka sebagai pembuat → kartu rating muncul, klik bintang ke-5, isi catatan, kirim → "Terima kasih, penilaian 5/5 tersimpan", kartu berubah jadi "Penilaian pelapor: 5/5" dan form hilang.

## 4. Bug yang ditemukan saat pengembangan

Klik pada checkbox di tabel ikut memicu handler baris sehingga halaman langsung pindah ke detail tiket dan aksi massal tidak pernah jalan. Perbaikannya: handler klik dan keydown pada baris mengabaikan elemen `input`, `button`, `select`, dan `a` di dalam baris.
