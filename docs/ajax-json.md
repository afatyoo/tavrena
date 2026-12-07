# Dokumentasi AJAX dan JSON

PIC: Said Anwari · Issue #22

Dokumen ini menjelaskan bagaimana halaman Tavrena mengambil dan mengirim data ke server Flask tanpa memuat ulang halaman, termasuk bentuk JSON yang dipakai.

## 1. Alur singkat

```
Klik / ketik di halaman
        │
        ▼
assets/js/api.js  →  apiRequest(path, method, body)
        │
        ▼
fetch("/api..." )  ──JSON──▶  Flask (backend/)
        │                          │
        │                          ▼
        │                     MySQL (utf8mb4)
        ▼
respons JSON → render.js mengubahnya jadi HTML
```

Semua permintaan memakai `fetch()` bawaan browser, tanpa jQuery dan tanpa library tambahan.

## 2. Helper `apiRequest`

`assets/js/api.js`:

```js
async function apiRequest(path, method = "GET", body = null) {
  const opts = { method, headers: { "Content-Type": "application/json" }, credentials: "same-origin" };
  if (body) opts.body = JSON.stringify(body);

  const res = await fetch(`/api${path}`, opts);

  let data;
  try {
    data = await res.json();
  } catch (e) {
    throw new Error(`Server membalas ${res.status} tanpa JSON`);
  }

  if (res.status === 401 && !path.startsWith("/auth/")) {
    localStorage.removeItem("tv_user");
    location.href = "index.html?expired=1";
    throw new Error("Sesi berakhir, silakan masuk lagi");
  }
  return data;
}
```

Yang penting dari helper ini:

| Hal | Alasan |
|---|---|
| `credentials: "same-origin"` | cookie session ikut dikirim, jadi API tahu siapa yang sedang masuk |
| `Content-Type: application/json` | server membaca data lewat `request.get_json()` |
| JSON.parse dibungkus `try` | error 500 bisa membalas HTML, bukan JSON |
| 401 di luar `/auth/*` | session habis → kembali ke halaman masuk; 401 di `/auth/login` berarti password salah dan **tidak** boleh me-redirect |

## 3. Bentuk JSON yang dipakai

### Berhasil

```json
{ "status": "success", "message": "Tiket dibuat dan di-assign ke Bima Pratama",
  "ticket": { "id": 7, "title": "...", "status": "Open" } }
```

### Gagal

```json
{ "status": "error", "message": "Judul minimal 3 karakter" }
```

Aturan yang dipegang semua endpoint:

1. Field `status` selalu ada, isinya `success` atau `error`.
2. `message` berbahasa Indonesia dan aman ditampilkan langsung ke pengguna.
3. Kode HTTP menyesuaikan: `400` data salah, `401` belum masuk, `403` tidak berhak, `404` tidak ditemukan atau bukan miliknya, `409` konflik (email sudah ada, tiket sudah Complete), `201` berhasil membuat data.
4. Nama field memakai `snake_case` (sama dengan kolom database): `created_at`, `assigned_to`, `per_status`.
5. Waktu dikirim dalam ISO 8601 UTC, contoh `2026-12-07T13:42:11Z`, supaya bisa langsung dipakai `new Date()`.

## 4. Daftar endpoint

### Autentikasi (`backend/auth.py`)

| Method | Path | Akses | Body / Query | Balasan penting |
|---|---|---|---|---|
| POST | `/api/auth/register` | publik | `name`, `email`, `password` | 201 `{status, message}` |
| GET | `/api/auth/verify` | publik | `?token=...` | redirect ke `index.html?verified=1` atau `0` |
| POST | `/api/auth/login` | publik | `email`, `password` | `{status, user:{id,name,email,role}}` + cookie session |
| POST | `/api/auth/logout` | login | – | `{status: "success"}` |
| GET | `/api/auth/me` | login | – | `{status, user}` |

Contoh login:

```js
const res = await apiRequest("/auth/login", "POST",
  { email: "andi@tavrena.test", password: "password123" });
if (res.status === "success") {
  localStorage.setItem("tv_user", JSON.stringify(res.user));
  location.href = "dashboard.html";
}
```

### Tiket (`backend/tickets.py`)

| Method | Path | Akses | Keterangan |
|---|---|---|---|
| GET | `/api/tickets` | login | daftar tiket + filter |
| GET | `/api/tickets/<id>` | login | detail satu tiket |
| POST | `/api/tickets` | login | buat tiket, otomatis di-assign |
| PATCH | `/api/tickets/<id>` | login | ubah judul, deskripsi, severity |
| PATCH | `/api/tickets/<id>/assign` | manager, super_admin | `{agent_id}` atau `{agent_id: null}` |
| DELETE | `/api/tickets/<id>` | manager, super_admin | hapus tiket + pesannya |
| GET | `/api/tickets/stats` | login | jumlah per status dan severity |
| GET | `/api/tickets/agents` | manager, super_admin | beban tiket Open tiap agent |

Parameter daftar tiket:

| Parameter | Nilai | Contoh |
|---|---|---|
| `status` | `Open`, `Pending`, `Complete` | `?status=Open` |
| `severity` | `High`, `Medium`, `Low` | `?severity=High` |
| `q` | teks bebas | `?q=printer` |
| `assigned` | id agent atau `none` | `?assigned=3` |
| `mine` | `1` | `?mine=1` |
| `sort` | `baru`, `terlama`, `prioritas` | `?sort=prioritas` |
| `limit` | 1–100 (default 50) | `?limit=20` |
| `offset` | 0 ke atas | `?offset=20` |

Contoh memuat daftar tiket dengan filter (dipakai `assets/js/tickets.js`):

```js
const q = new URLSearchParams({ sort: "prioritas", limit: 20, offset: 0 });
if (status) q.set("status", status);
const res = await apiRequest(`/tickets?${q}`);
renderDaftarTiket(document.getElementById("list"), res.tickets, "kartu");
```

Bentuk satu tiket:

```json
{ "id": 4, "tenant_id": 1, "title": "Aplikasi kasir error saat bayar",
  "description": "Transaksi gagal dengan kode error 500 di semua kasir.",
  "severity": "High", "status": "Open",
  "created_by": 6, "assigned_to": 3,
  "created_at": "2026-12-07T13:01:22Z", "updated_at": "2026-12-07T13:01:22Z",
  "creator": { "id": 6, "name": "Dewi Anggraini" },
  "agent":   { "id": 3, "name": "Bima Pratama" } }
```

Kalau tiket belum punya agent, `assigned_to` dan `agent` bernilai `null`.

Contoh ringkasan dashboard:

```json
{ "status": "success", "total": 5,
  "per_status":   { "Open": 3, "Pending": 1, "Complete": 1 },
  "per_severity": { "High": 2, "Medium": 1, "Low": 2 } }
```

### Pesan dan status (`backend/messages.py`)

| Method | Path | Akses | Body | Balasan penting |
|---|---|---|---|---|
| GET | `/api/tickets/<id>/messages` | login | – | `{ticket, messages[], total}` |
| POST | `/api/tickets/<id>/messages` | login | `{body}` | 201 `{data, status_tiket, ticket}` |
| PATCH | `/api/tickets/<id>/status` | agent, manager, super_admin | `{status}` | `{ticket}` |

Bentuk pesan:

```json
{ "id": 11, "ticket_id": 4, "body": "Sudah saya cek, adaptor perlu diganti.",
  "created_at": "2026-12-07T13:42:11Z",
  "sender": { "id": 3, "name": "Bima Pratama", "role": "agent" } }
```

Contoh kirim balasan (`assets/js/detail.js`):

```js
const res = await apiRequest(`/tickets/${id}/messages`, "POST", { body: teks });
if (res.status === "success") await muatDetail();   // thread langsung diperbarui
```

## 5. Bagaimana JSON diubah jadi HTML

`assets/js/render.js` mengubah data jadi potongan HTML. Tiga hal yang selalu dijaga:

1. **Escape** — semua teks dari server lewat `esc()`:

   ```js
   esc("<b>halo</b>")  // "&lt;b&gt;halo&lt;/b&gt;"
   ```

   Tanpa ini, judul tiket berisi `<script>` bisa dijalankan di browser pengguna lain (XSS).

2. **Badge** — `sevBadge("High")` → `<span class="sev sev-High">High</span>`, `stBadge("Open")` → class `st-Open`.

3. **Waktu relatif** — `waktuRelatif("2026-12-07T13:42:11Z")` → `"3 jam lalu"`.

Fungsi render per halaman:

| Halaman | Fungsi | Keluaran |
|---|---|---|
| `tickets.html` | `renderDaftarTiket(wadah, daftar, "kartu")` | kartu tiket untuk user dan agent |
| `tickets.html` | `renderDaftarTiket(wadah, daftar, "tabel")` | baris tabel untuk manager dan super_admin |
| `dashboard.html` | `gambarRingkasan()` + `gambarTiketTerbaru()` | angka, donut severity, 5 tiket terakhir |
| `ticket-detail.html` | `gambarThread()` | gelembung pesan `me` / `them` |

## 6. Pola AJAX yang dipakai di halaman

| Pola | Tempat | Penjelasan |
|---|---|---|
| Tombol submit form | `app.js` (login, daftar), `tickets.js` (buat tiket), `detail.js` (balasan) | `e.preventDefault()`, validasi, `apiRequest`, lalu render ulang |
| Pencarian dengan jeda | `tickets.js` | `setTimeout` 300 ms supaya tidak memanggil API tiap ketukan |
| Muat bertahap | `tickets.js` | `offset += 20` lalu gabungkan hasil (`tambah: true`) |
| Ambil dua endpoint sekaligus | `dashboard.js` | `Promise.all([stats, daftar])` agar cepat |
| Perubahan status tanpa reload | `detail.js` | setelah `PATCH`, muat ulang detail lalu gambar ulang tombol |
| Session berakhir | `api.js` | 401 → hapus `tv_user` → `index.html?expired=1` |

## 7. Cara memeriksa di browser

1. Buka DevTools → tab **Network** → filter **Fetch/XHR**.
2. Lakukan aksi (mis. klik "Muat lagi"). Setiap permintaan muncul dengan nama `tickets?sort=...`.
3. Klik salah satu → tab **Response** untuk melihat JSON, tab **Headers** untuk kode status dan cookie.
4. Kalau balasannya `{"status":"error","message":"..."}`, pesan itu yang seharusnya muncul di halaman (bukan teks mentah JSON).

Contoh lewat terminal:

```bash
curl -s -c /tmp/tv.jar -X POST localhost:8000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"rina@tavrena.test","password":"password123"}'

curl -s -b /tmp/tv.jar 'localhost:8000/api/tickets?status=Open&sort=prioritas&limit=3' | python3 -m json.tool
```

## 8. Kesalahan yang sering terjadi

| Gejala | Penyebab | Solusi |
|---|---|---|
| `{"status":"error","message":"Silakan masuk terlebih dahulu"}` | cookie session tidak ikut terkirim | pastikan memakai `apiRequest`, bukan `fetch` langsung |
| Halaman langsung pindah ke `index.html?expired=1` | session habis (lebih dari waktu cookie) | masuk lagi |
| `Server membalas 500 tanpa JSON` | error di server (biasanya koneksi / query database) | lihat `docker compose logs app` |
| Tanggal "7 jam lalu" padahal baru dibuat | server mengirim waktu lokal, bukan UTC | `backend/db.py` sudah menjalankan `SET time_zone = '+00:00'` |
| Teks judul tiket tampil sebagai tag HTML | lupa `esc()` saat render | bungkus semua teks server dengan `esc()` |
| Filter tidak jalan setelah pindah dari dashboard | parameter URL tidak dibaca | `tickets.js` membaca `q`, `status`, `severity`, `sort` dari `location.search` |
