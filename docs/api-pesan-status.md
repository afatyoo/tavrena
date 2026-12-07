# API Riwayat Pesan dan Transisi Status

PIC: Zalfa Aisyah Putri · Issue #13

Implementasi: `backend/messages.py`. Aturan alur diambil dari `docs/flowchart/flowchart.md` bagian 3.

## 1. Daftar endpoint

| Method | Path | Akses | Keterangan |
|---|---|---|---|
| GET | `/api/tickets/<id>/messages` | login | Riwayat pesan tiket, urut dari paling lama |
| POST | `/api/tickets/<id>/messages` | login | Kirim pesan baru |
| PATCH | `/api/tickets/<id>/status` | agent, manager, super_admin | Pindahkan status tiket |

Siapa yang boleh membuka tiket ditentukan `ambil_tiket()` di `backend/tickets.py`: user hanya tiketnya sendiri, agent hanya tiket yang di-assign ke dia, manager dan super_admin semua tiket di tenant.

## 2. Bentuk pesan

```json
GET /api/tickets/4/messages

{ "status": "success", "total": 2,
  "ticket": { "id": 4, "status": "Open", "...": "..." },
  "messages": [
    { "id": 11, "ticket_id": 4, "body": "Tolong dibantu.",
      "created_at": "2026-12-07 13:42:11",
      "sender": { "id": 5, "name": "Andi Wijaya", "role": "user" } }
  ] }
```

Nama dan role pengirim ikut dikirim supaya frontend tidak perlu request tambahan.

## 3. Kirim pesan

```json
POST /api/tickets/4/messages
{ "body": "Sudah saya cek, adaptor perlu diganti." }
```

| Aturan | Nilai |
|---|---|
| `body` wajib diisi | pesan kosong atau spasi saja → 400 |
| Panjang maksimal | 2000 karakter |
| Tiket `Complete` | ditolak 409, harus dibuka kembali dulu |

Balasan 201 memuat `status_tiket` terbaru, jadi frontend bisa langsung memperbarui badge status tanpa request ulang.

## 4. Alur status

```
Open ──agent──> Pending ──user balas──> Open
  │                 │                     │
  └─────────────────┴──agent/manager──> Complete ──buka kembali──> Open
```

| Status sekarang | Boleh pindah ke |
|---|---|
| `Open` | `Pending`, `Complete` |
| `Pending` | `Open`, `Complete` |
| `Complete` | `Open` |

Aturan tambahan:

- User tidak boleh mengubah status (403). Status berubah otomatis hanya saat user membalas tiket `Pending` → kembali `Open`.
- Agent hanya boleh mengubah status tiket yang di-assign ke dia; tiket agent lain dibalas 404.
- Manager dan super_admin boleh mengubah semua tiket di tenant.
- Pindah ke status yang sama, atau transisi di luar tabel di atas, dibalas 400 dengan penjelasan.

## 5. Hasil pengujian

Termasuk dalam `tests/api_tickets_test.py` (52 pemeriksaan, semuanya lolos):

| Skenario | Hasil |
|---|---|
| Thread tiket baru | kosong |
| Kirim pesan oleh user dan agent | 201, urutan pesan benar |
| Pesan kosong | 400 |
| User lain membuka thread | 404 |
| User mengubah status | 403 |
| Agent lain mengubah status tiket bukan miliknya | 404 |
| `Open` → `Pending` | 200 |
| `Pending` → `Pending` | 400 |
| User membalas saat `Pending` | status jadi `Open` |
| `Open` → `Complete` | 200 |
| `Complete` → `Pending` | 400 |
| Kirim pesan di tiket `Complete` | 409 |
| `Complete` → `Open` | 200 |
