-- Data contoh Tavrena untuk pengembangan dan presentasi
-- PIC: Zalfa Aisyah Putri (issue #8)
-- Semua akun contoh memakai password: password123
-- Hash dibuat dengan format werkzeug.security (pbkdf2:sha256), cocok dengan check_password_hash di Flask

SET NAMES utf8mb4;

INSERT INTO tenants (id, name, slug) VALUES
  (1, 'Tavrena Demo', 'demo');

INSERT INTO users (id, tenant_id, name, email, password_hash, role, is_verified) VALUES
  (1, 1, 'Admin Tavrena', 'admin@tavrena.test',   'pbkdf2:sha256:600000$tavrenaSeedSalt1$c7be2d26fee4f6ea6630d3a89a7ae151636f66c8f7a0a7dfdd127f1ee8f01ddb', 'super_admin', 1),
  (2, 1, 'Rina Putri',    'rina@tavrena.test',    'pbkdf2:sha256:600000$tavrenaSeedSalt1$c7be2d26fee4f6ea6630d3a89a7ae151636f66c8f7a0a7dfdd127f1ee8f01ddb', 'manager',     1),
  (3, 1, 'Bima Pratama',  'bima@tavrena.test',    'pbkdf2:sha256:600000$tavrenaSeedSalt1$c7be2d26fee4f6ea6630d3a89a7ae151636f66c8f7a0a7dfdd127f1ee8f01ddb', 'agent',       1),
  (4, 1, 'Sari Lestari',  'sari@tavrena.test',    'pbkdf2:sha256:600000$tavrenaSeedSalt1$c7be2d26fee4f6ea6630d3a89a7ae151636f66c8f7a0a7dfdd127f1ee8f01ddb', 'agent',       1),
  (5, 1, 'Andi Wijaya',   'andi@tavrena.test',    'pbkdf2:sha256:600000$tavrenaSeedSalt1$c7be2d26fee4f6ea6630d3a89a7ae151636f66c8f7a0a7dfdd127f1ee8f01ddb', 'user',        1),
  (6, 1, 'Dewi Anggraini','dewi@tavrena.test',    'pbkdf2:sha256:600000$tavrenaSeedSalt1$c7be2d26fee4f6ea6630d3a89a7ae151636f66c8f7a0a7dfdd127f1ee8f01ddb', 'user',        1);

INSERT INTO tickets (id, tenant_id, title, description, severity, impact, is_triaged, triaged_by, triaged_at, status, created_by, assigned_to, created_at) VALUES
  (1, 1, 'Tidak bisa login ke email kantor', 'Muncul pesan password salah padahal baru diganti kemarin.', 'High',   'High',   1, 3, NOW() - INTERVAL 3 HOUR,    'Open',     5, 3, NOW() - INTERVAL 3 HOUR),
  (2, 1, 'Printer lantai 2 tidak terdeteksi', 'Printer tidak muncul di daftar perangkat sejak pagi.',      'Medium', 'Medium', 1, 4, NOW() - INTERVAL 23 HOUR,   'Pending',  6, 4, NOW() - INTERVAL 1 DAY),
  (3, 1, 'Minta akses folder laporan',        'Butuh akses baca ke folder laporan keuangan bulan ini.',    'Low',    'Low',    1, 4, NOW() - INTERVAL 47 HOUR,   'Open',     5, 4, NOW() - INTERVAL 2 DAY),
  (4, 1, 'Aplikasi kasir error saat bayar',   'Transaksi gagal dengan kode error 500 di semua kasir.',     'High',   'High',   1, 3, NOW() - INTERVAL 29 MINUTE, 'Open',     6, 3, NOW() - INTERVAL 30 MINUTE),
  (5, 1, 'Ganti nama tampilan akun',          'Nama di akun masih salah ketik.',                           'Low',    'Low',    1, 3, NOW() - INTERVAL 95 HOUR,   'Complete', 5, 3, NOW() - INTERVAL 4 DAY);

INSERT INTO messages (ticket_id, sender_id, body, created_at) VALUES
  (1, 5, 'Halo, saya tidak bisa login sejak pagi.',                         NOW() - INTERVAL 3 HOUR),
  (1, 3, 'Halo Pak Andi, apakah Bapak baru mengganti password?',           NOW() - INTERVAL 170 MINUTE),
  (1, 5, 'Iya, kemarin sore.',                                              NOW() - INTERVAL 160 MINUTE),
  (2, 4, 'Bu Dewi, boleh kirim foto layar daftar perangkatnya?',           NOW() - INTERVAL 20 HOUR),
  (5, 3, 'Nama akun sudah diperbaiki, silakan cek kembali.',               NOW() - INTERVAL 4 DAY);
