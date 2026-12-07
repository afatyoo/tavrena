# API CRUD Tiket

PIC: Zalfa Aisyah Putri · Issue #12 (algoritma di dalamnya dari issue #18)

Implementasi: `backend/tickets.py`. Semua endpoint wajib login dan otomatis dibatasi ke tenant user yang masuk.

## 1. Daftar endpoint

| Method | Path | Akses | Keterangan |
|---|---|---|---|
| GET | `/api/tickets` | login | Daftar tiket dengan filter dan urutan |
| GET | `/api/tickets/<id>` | login | Detail satu tiket |
| POST | `/api/tickets` | login | Buat tiket baru, otomatis di-assign |
| PATCH | `/api/tickets/<id>` | login | Ubah judul atau deskripsi |
| PATCH | `/api/tickets/<id>/severity` | agent (tiketnya), manager, super_admin | Triase: tetapkan severity final |
| PATCH | `/api/tickets/<id>/assign` | manager, super_admin | Tentukan atau lepas agent |
| DELETE | `/api/tickets/<id>` | manager, super_admin | Hapus tiket beserta pesannya |
| GET | `/api/tickets/stats` | login | Jumlah tiket per status dan severity |
| GET | `/api/tickets/agents` | manager, super_admin | Beban tiket Open tiap agent |

## 2. Cakupan data per role

| Role | Yang terlihat |
|---|---|
| `user` | hanya tiket yang dia buat |
| `agent` | hanya tiket yang di-assign ke dia |
| `manager`, `super_admin` | semua tiket di tenant-nya |

Tiket yang tidak boleh dilihat dibalas **404** (bukan 403), supaya keberadaan tiket orang lain tidak bocor.

## 3. Membuat tiket

```json
POST /api/tickets
{ "title": "Laptop tidak bisa nyala",
  "description": "Laptop mati total sejak pagi tadi.",
  "impact": "High" }
```

Aturan validasi sama dengan `RULES.ticket` di `assets/js/validator.js`:

| Field | Aturan |
|---|---|
| `title` | 3 sampai 200 karakter |
| `description` | minimal 10 karakter |
| `impact` | opsional, `High`/`Medium`/`Low` (tingkat gangguan menurut pelapor) |

### Severity ditetapkan agent, bukan pelapor

Kalau pelapor yang memilih severity, hampir semua tiket akan dikirim sebagai `High` karena dari sisi pelapor semuanya terasa urgent, sehingga antrean prioritas kehilangan arti. Karena itu:

- Tiket baru masuk dengan `severity` sementara `Medium`, `is_triaged = 0`, dan `impact` berisi tingkat gangguan dari pelapor sebagai konteks.
- Agent yang di-assign, manager, atau super_admin menetapkan severity final lewat `PATCH /api/tickets/<id>/severity`. Setelah itu `is_triaged = 1`, `triaged_by`, dan `triaged_at` terisi.
- Pelapor tidak bisa mengirim maupun mengubah severity (403).

```json
PATCH /api/tickets/4/severity  { "severity": "High" }
```

Setelah tersimpan, tiket berstatus `Open` dan langsung di-assign memakai algoritma issue #18 (`docs/algoritma-antrean.md`). Balasan 201 berisi tiket lengkap dengan `creator`, `agent`, `impact`, dan `is_triaged`.

## 4. Filter dan urutan

| Parameter | Nilai | Keterangan |
|---|---|---|
| `status` | `Open`, `Pending`, `Complete` | filter status |
| `severity` | `High`, `Medium`, `Low` | filter severity |
| `q` | teks bebas | cari di judul dan deskripsi |
| `assigned` | id agent atau `none` | khusus manager dan super_admin |
| `mine` | `1` | hanya tiket yang saya buat |
| `sort` | `baru` (default), `terlama`, `prioritas` | urutan hasil |
| `limit` | 1 sampai 100, default 50 | jumlah per halaman |
| `offset` | 0 ke atas, default 0 | halaman |

Contoh: `GET /api/tickets?status=Open&severity=High&sort=prioritas&limit=10`

Balasan:

```json
{ "status": "success", "total": 6, "limit": 50, "offset": 0,
  "tickets": [ { "id": 4, "title": "...", "severity": "High", "status": "Open",
                 "creator": {"id": 6, "name": "Dewi Anggraini"},
                 "agent":   {"id": 3, "name": "Bima Pratama"} } ] }
```

`total` adalah jumlah seluruh tiket yang cocok filter, bukan jumlah baris di halaman itu.

## 5. Mengubah tiket

`PATCH /api/tickets/<id>` menerima `title` dan `description` (boleh sebagian).

- Pembuat tiket boleh memperbaiki isinya selama status masih `Open`.
- `manager` dan `super_admin` boleh mengubah kapan saja.
- Kolom `status` sengaja ditolak di sini; ubah status lewat `PATCH /api/tickets/<id>/status` (issue #13).
- Kolom `severity` juga ditolak di sini; gunakan `PATCH /api/tickets/<id>/severity` supaya tercatat siapa yang menilai.

## 6. Assign dan hapus

```json
PATCH /api/tickets/4/assign  { "agent_id": 3 }   // assign ke Bima
PATCH /api/tickets/4/assign  { "agent_id": null } // lepas dari agent
DELETE /api/tickets/4
```

`agent_id` harus user aktif dengan role `agent` di tenant yang sama. Hapus tiket ikut menghapus seluruh pesannya lewat `ON DELETE CASCADE` di `database/schema.sql`.

## 7. Ringkasan dashboard

`GET /api/tickets/stats` mengembalikan angka yang siap dipakai halaman dashboard (issue #19):

```json
{ "status": "success", "total": 6,
  "per_status":   { "Open": 4, "Pending": 1, "Complete": 1 },
  "per_severity": { "High": 2, "Medium": 1, "Low": 2 },
  "belum_dinilai": 1 }
```

`per_severity` hanya menghitung tiket yang sudah dinilai, sedangkan `belum_dinilai` dipisah supaya angka keparahan tidak menyesatkan.

Isinya mengikuti role: user hanya menghitung tiketnya sendiri, agent hanya tiket yang di-assign ke dia.

## 8. Hasil pengujian

Diuji dengan `tests/api_tickets_test.py` (63 pemeriksaan, semuanya lolos) ke server Docker Compose:

| Skenario | Hasil |
|---|---|
| Buat tiket valid / judul pendek / deskripsi pendek / severity salah | 201 / 400 / 400 / 400 |
| Tiket baru langsung dapat agent | ya, sesuai agent dengan Open paling sedikit |
| Daftar tiket per role | user dan agent hanya melihat miliknya, manager melihat semua |
| Buka tiket milik orang lain | 404 |
| Filter status, severity, kata kunci | sesuai |
| `status` atau `limit` tidak valid | 400 |
| Urutan prioritas | High → Medium → Low, yang sama dari paling lama |
| Stats per role | jumlahnya cocok dengan daftar tiket role tersebut |
| Assign oleh agent / assign ke user biasa | 403 / 400 |
| Assign dan lepas oleh manager, assign oleh super_admin | 200 |
| Ubah tiket oleh pembuat saat Open / manager kapan saja | 200 |
| Ubah `status` lewat PATCH biasa | 400 |
| Hapus tiket oleh user, agent, manager | 403, 403, 200 |
| Tiket baru: `is_triaged` = false, severity sementara Medium | ya |
| User menilai severity / agent lain menilai | 403 / 403 atau 404 |
| Agent pemilik dan manager menilai severity | 200, `triaged_by` terisi |
| Severity lewat `PATCH` biasa | 400 |
| Stats: `per_severity` + `belum_dinilai` = `total` | ya |
