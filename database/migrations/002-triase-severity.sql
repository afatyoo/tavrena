-- Migrasi 002: triase severity oleh agent dan manager
-- Jalankan sekali pada database yang sudah berisi data:
--   docker compose exec -T db mysql -uroot -p"$DB_ROOT_PASSWORD" tavrena < database/migrations/002-triase-severity.sql
--
-- Setelah migrasi ini:
--   - user hanya mengisi "tingkat gangguan" (kolom impact) sebagai konteks
--   - severity final ditetapkan agent yang di-assign, manager, atau super_admin
--   - tiket lama dianggap sudah dinilai supaya statistiknya tetap wajar

ALTER TABLE tickets
  ADD COLUMN impact ENUM('High','Medium','Low') NULL AFTER severity,
  ADD COLUMN is_triaged TINYINT(1) NOT NULL DEFAULT 0 AFTER impact,
  ADD COLUMN triaged_by INT NULL AFTER is_triaged,
  ADD COLUMN triaged_at TIMESTAMP NULL AFTER triaged_by,
  ADD KEY idx_tickets_triase (tenant_id, is_triaged),
  ADD CONSTRAINT fk_tickets_triaged_by FOREIGN KEY (triaged_by) REFERENCES users(id) ON DELETE SET NULL;

UPDATE tickets
   SET is_triaged = 1,
       triaged_by = assigned_to,
       triaged_at = created_at
 WHERE is_triaged = 0;
