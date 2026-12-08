-- Migrasi 004: lampiran tiket
-- Jalankan sekali pada database yang sudah berisi data:
--   docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" tavrena' \
--     < database/migrations/004-lampiran.sql
--
-- File fisik disimpan di luar folder kode (volume uploads) dan hanya bisa
-- diunduh lewat endpoint yang memeriksa hak akses tiket.

CREATE TABLE IF NOT EXISTS attachments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  tenant_id INT NOT NULL,
  ticket_id INT NOT NULL,
  message_id INT NULL,
  uploaded_by INT NOT NULL,
  nama_asli VARCHAR(180) NOT NULL,
  nama_simpan VARCHAR(80) NOT NULL,
  mime VARCHAR(80) NOT NULL,
  ukuran INT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  KEY idx_attachments_ticket (ticket_id, created_at),
  UNIQUE KEY uq_attachments_simpan (nama_simpan),
  FOREIGN KEY (tenant_id) REFERENCES tenants(id),
  FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
  FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE CASCADE,
  FOREIGN KEY (uploaded_by) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
