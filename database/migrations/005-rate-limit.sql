-- Migrasi 005: pembatasan percobaan login
--   docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" tavrena' \
--     < database/migrations/005-rate-limit.sql

CREATE TABLE IF NOT EXISTS login_attempts (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(150) NOT NULL,
  ip VARCHAR(64) NOT NULL DEFAULT '',
  dicoba_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  KEY idx_login_attempts_email (email, dicoba_pada),
  KEY idx_login_attempts_ip (ip, dicoba_pada)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
