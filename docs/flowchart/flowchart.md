# Flowchart Tavrena

PIC: Said Anwari · Issue #4

Diagram ditulis dengan Mermaid, jadi langsung tampil sebagai gambar di GitHub.

## 1. Registrasi dan konfirmasi email

```mermaid
flowchart TD
    A([Mulai]) --> B[Isi nama, email, password]
    B --> C{Format valid?<br/>email benar, password minimal 8}
    C -- Tidak --> B
    C -- Ya --> D{Email sudah terdaftar?}
    D -- Ya --> E[Tampilkan pesan email sudah dipakai] --> B
    D -- Tidak --> F[Simpan akun, is_verified = 0<br/>buat verify_token]
    F --> G[Kirim email berisi link konfirmasi]
    G --> H[User klik link]
    H --> I{Token cocok?}
    I -- Tidak --> J[Tampilkan link tidak valid] --> K([Selesai])
    I -- Ya --> L[is_verified = 1, hapus token] --> M[Arahkan ke halaman login] --> K
```

## 2. Login

```mermaid
flowchart TD
    A([Mulai]) --> B[Isi email dan password]
    B --> C{Email ditemukan dan<br/>password cocok?}
    C -- Tidak --> D[Tampilkan email atau password salah] --> B
    C -- Ya --> E{Akun sudah dikonfirmasi?}
    E -- Tidak --> F[Minta user cek email konfirmasi] --> Z([Selesai])
    E -- Ya --> G{Role?}
    G -- user --> H[Halaman tiket user]
    G -- agent --> I[Halaman antrean agent]
    G -- manager --> J[Dashboard manager]
    G -- super_admin --> K[Halaman kelola user]
    H & I & J & K --> Z
```

## 3. Alur tiket

```mermaid
flowchart TD
    A([User buat tiket]) --> B{Judul dan deskripsi<br/>valid?}
    B -- Tidak --> A
    B -- Ya --> C[Simpan tiket, status Open]
    C --> D[Auto assign ke agent<br/>dengan tiket Open paling sedikit]
    D --> S[Agent menetapkan severity]
    S --> E[Agent membaca dan membalas]
    E --> F{Butuh jawaban user?}
    F -- Ya --> G[Status Pending]
    G --> H{User membalas?}
    H -- Ya --> I[Status kembali Open] --> E
    H -- Tidak --> G
    F -- Tidak, sudah selesai --> J[Status Complete]
    J --> L{Dibuka kembali oleh staf?}
    L -- Ya --> I
    L -- Tidak --> K([Selesai])
```

## 4. Algoritma prioritas antrean

```mermaid
flowchart TD
    A([Mulai]) --> B[Ambil semua tiket milik agent<br/>yang statusnya bukan Complete]
    B --> C[Untuk setiap tiket:<br/>bobot = 3 jika High, 2 jika Medium, 1 jika Low]
    C --> D[Urutkan bobot dari besar ke kecil]
    D --> E{Ada bobot yang sama?}
    E -- Ya --> F[Urutkan berdasarkan created_at,<br/>yang paling lama di atas]
    E -- Tidak --> G[Tampilkan antrean]
    F --> G --> H([Selesai])
```

Contoh kode JavaScript:

```js
const BOBOT = { High: 3, Medium: 2, Low: 1 };

function urutkanAntrean(tiket) {
  return tiket
    .filter(t => t.status !== "Complete")
    .sort((a, b) => {
      if (BOBOT[b.severity] !== BOBOT[a.severity]) {
        return BOBOT[b.severity] - BOBOT[a.severity];
      }
      return new Date(a.created_at) - new Date(b.created_at);
    });
}
```

## 5. Algoritma auto assign

```mermaid
flowchart TD
    A([Tiket baru masuk]) --> B[Ambil semua agent yang aktif]
    B --> C[Hitung jumlah tiket Open tiap agent]
    C --> D[Pilih agent dengan jumlah paling sedikit]
    D --> E{Lebih dari satu agent<br/>jumlahnya sama?}
    E -- Ya --> F[Pilih agent dengan id terkecil]
    E -- Tidak --> G[Isi assigned_to dengan agent itu]
    F --> G --> H([Selesai])
```

Contoh query SQL:

```sql
SELECT u.id, COUNT(t.id) AS jumlah_open
FROM users u
LEFT JOIN tickets t ON t.assigned_to = u.id AND t.status = 'Open'
WHERE u.role = 'agent' AND u.is_active = 1
GROUP BY u.id
ORDER BY jumlah_open ASC, u.id ASC
LIMIT 1;
```
