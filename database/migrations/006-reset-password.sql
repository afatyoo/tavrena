-- Migrasi 006: reset password mandiri lewat email
--   docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" tavrena' \
--     < database/migrations/006-reset-password.sql
--
-- Token disimpan sebagai hash SHA-256, bukan teks asli: kalau isi database
-- bocor, token yang ada di tabel tidak bisa dipakai untuk membajak akun.

CREATE TABLE IF NOT EXISTS password_resets (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  token_hash CHAR(64) NOT NULL,
  kedaluwarsa TIMESTAMP NOT NULL,
  dipakai TINYINT(1) NOT NULL DEFAULT 0,
  dibuat_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_password_resets_token (token_hash),
  KEY idx_password_resets_user (user_id, dipakai),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
