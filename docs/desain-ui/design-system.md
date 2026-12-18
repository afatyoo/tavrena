# Design System Tavrena

PIC: Devani Arlenia · Issue #7

Acuan tampilan untuk semua halaman. Nilai di bawah sama dengan variabel CSS di `mockup/assets/style.css`.

## 1. Arah desain

Gaya brutalist bertema karcis tiket. Sudut tegas, garis tepi tebal, bayangan solid tanpa blur, dan garis putus-putus seperti sobekan karcis. Semua warna dipakai solid, tanpa gradasi.

## 2. Warna

### Warna dasar

| Nama | Kode | Variabel | Dipakai untuk |
|---|---|---|---|
| Blanche White | `#FEFFFC` | `--white`, `--ink` | Latar halaman, sidebar |
| Ink | `#0A0A0D` | `--dark`, `--paper` | Teks utama, garis tepi tegas, bayangan |
| Plum Violet | `#8116E0` | `--violet` | Kotak ringkasan, status Open, balon chat milik sendiri, link |
| Banana Yellow | `#D0FF00` | `--lime` | Menu aktif, tombol utama, status Complete, severity Low |

### Warna pendukung

| Nama | Kode | Variabel | Dipakai untuk |
|---|---|---|---|
| Putih kartu | `#FFFFFF` | `--ink-2` | Latar kartu |
| Abu terang | `#F2F2EC` | `--ink-3` | Latar input, baris tabel saat disorot |
| Garis | `#DEDED6` | `--line` | Garis tepi kartu dan tabel |
| Teks redup | `#6B6A76` | `--mute` | Label, waktu, keterangan |
| Violet gelap | `#6A0FBD` | `--violet-d` | Bayangan panel mode gelap |

### Warna severity dan status

| Label | Kode | Tampilan badge |
|---|---|---|
| High | `#E5213F` | Teks dan garis merah |
| Medium | `#C77800` | Teks dan garis oranye |
| Low | `#D0FF00` | Latar kuning, teks hitam |
| Open | `#8116E0` | Violet |
| Pending | `#FFB020` | Oranye terang |
| Complete | `#D0FF00` | Kuning |

Severity High memakai merah karena paling mendesak. Low memakai warna merek supaya tetap terlihat tanpa terkesan darurat.

## 3. Tipografi

| Font | Dipakai untuk | Ketebalan |
|---|---|---|
| Bricolage Grotesque | Judul, angka statistik, teks isi, tombol | 400, 600, 800 |
| IBM Plex Mono | Nomor tiket, label, waktu, badge, kolom tabel | 400, 500, 600 |

| Elemen | Ukuran |
|---|---|
| Judul halaman | 1.75rem, tebal 800 |
| Angka statistik | 2.2rem, tebal 800 |
| Teks isi | 1rem |
| Label dan badge | 0.66 sampai 0.78rem, huruf kapital, jarak huruf lebar |

Kedua font dimuat dari Google Fonts.

## 4. Bentuk dan efek

| Token | Nilai |
|---|---|
| Garis tepi | 1.5px solid |
| Sudut kartu | 4px |
| Sudut badge | 2px |
| Bayangan | Solid tanpa blur, geser 4px ke kanan bawah, contoh `4px 4px 0 var(--violet)` |
| Hover kartu | Bergeser 2 sampai 3px ke kiri atas dan bayangan membesar |

## 5. Komponen

| Komponen | Class | Ciri |
|---|---|---|
| Kartu | `.glass` | Latar putih, garis `--line`, sudut 4px |
| Kartu tiket | `#list > div` | Takik bulat di kiri dan kanan seperti karcis |
| Kotak ringkasan | `.overview` | Latar violet penuh, kartu statistik putih di dalamnya |
| Kartu statistik | `.stat` | Angka besar, label mono kecil di bawah |
| Badge severity | `.sev .sev-High` dan seterusnya | Mono kapital, garis atau latar sesuai warna severity |
| Badge status | `.st .st-Open` dan seterusnya | Sama dengan badge severity |
| Tombol utama | `.btn-tv` | Latar kuning, garis hitam, bayangan solid |
| Menu aktif | `.sidebar .nav-link.active` | Latar kuning, bayangan violet |
| Halaman tiket | `.detail-grid` | Chat di kolom utama. Info, aksi, lampiran, dan riwayat di kolom samping 320px. Di bawah 1200px kolom samping turun ke bawah chat |
| Bubble chat | `.bubble.me`, `.bubble.them` | Pesan sendiri violet di kanan, pesan orang lain di kiri dengan avatar, nama, dan role. Ada pemisah tanggal dan jam kirim |
| Chip role | `.role-chip` | Kuning kecil di samping nama |

## 6. Layout

| Layar | Lebar | Susunan |
|---|---|---|
| Desktop | 992px ke atas | Sidebar kiri 264px, konten di kanan |
| Tablet | 768 sampai 991px | Sidebar disembunyikan, konten satu kolom lebar |
| Ponsel | di bawah 768px | Header atas dengan logo, navigasi bawah, konten satu kolom |

## 7. Logo

Logo **Tiles**: empat ubin, ubin keempat bergeser dan berwarna aksen sebagai tiket yang sedang ditangani.

| File | Dipakai di |
|---|---|
| `logo-mark.svg` | Latar terang |
| `logo-mark-white.svg` | Latar gelap atau violet |
| `logo-mark-animated.svg` | Sidebar dan header, animasi saat halaman dibuka |
| `logo-mark-white-animated.svg` | Panel violet di halaman login |
| `favicon.svg` | Ikon tab browser |

Tulisan TAVRENA memakai Bricolage Grotesque tebal 800, huruf kapital, warna violet. Di atas latar violet, tulisannya putih.

## 8. Aksesibilitas

- Animasi dimatikan jika pengguna memilih kurangi gerakan (`prefers-reduced-motion`).
- Teks hitam di atas kuning dan putih di atas violet sama-sama punya kontras tinggi.
- Severity tidak hanya dibedakan dengan warna, tetapi juga dengan tulisan High, Medium, Low di badge.
