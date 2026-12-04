# Wireframe Tavrena

PIC: Devani Arlenia · Issue #6

Wireframe hitam putih untuk menentukan susunan halaman sebelum warna dan gaya diterapkan. Hasil akhirnya bisa dilihat di mockup https://tavrena.afatyo.web.id.

## Desktop

### Dashboard manager
![Wireframe desktop manager](wireframe-desktop-manager.svg)

Sidebar menu di kiri. Bagian atas berisi ringkasan jumlah tiket per severity. Di bawahnya daftar tiket dengan filter status, severity, dan agent, serta grafik beban tiap agent di kanan.

### Antrean dan detail tiket agent
![Wireframe desktop agent](wireframe-desktop-agent.svg)

Kolom kiri berisi antrean tiket yang sudah diurutkan berdasarkan prioritas. Kolom kanan menampilkan detail tiket yang dipilih, pilihan status, riwayat pesan, dan kolom balasan.

## Mobile

| Daftar tiket user | Riwayat pesan |
|---|---|
| ![Wireframe mobile user](wireframe-mobile-user.svg) | ![Wireframe mobile chat](wireframe-mobile-chat.svg) |

Di ponsel, sidebar diganti navigasi bawah dengan tiga menu. Status tiket dipilih lewat tab di atas daftar. Detail tiket dibuka di halaman sendiri dengan tombol kembali.

## Keputusan desain

| Keputusan | Alasan |
|---|---|
| Ringkasan severity diletakkan paling atas di dashboard manager | Manager perlu tahu kondisi tim sebelum membaca detail |
| Antrean dan detail tiket berdampingan di desktop | Agent bisa pindah tiket tanpa kembali ke halaman daftar |
| Navigasi bawah di ponsel | Mudah dijangkau ibu jari |
| Kolom balasan menempel di bawah layar chat | Selalu terlihat walau riwayat pesan panjang |
