-- Migrasi 007: riwayat aktivitas tiket
--   docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" tavrena' \
--     < database/migrations/007-ticket-events.sql
--
-- Mencatat perubahan penting pada tiket (dibuat, status, assign, triase,
-- lampiran) supaya bisa diaudit: siapa melakukan apa dan kapan.

CREATE TABLE IF NOT EXISTS ticket_events (
  id INT AUTO_INCREMENT PRIMARY KEY,
  tenant_id INT NOT NULL,
  ticket_id INT NOT NULL,
  actor_id INT NULL,
  kind ENUM('tiket','status','assign','triase','lampiran','pesan') NOT NULL,
  detail VARCHAR(255) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  KEY idx_ticket_events_ticket (ticket_id, created_at),
  FOREIGN KEY (tenant_id) REFERENCES tenants(id),
  FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
  FOREIGN KEY (actor_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
