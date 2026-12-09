-- Migrasi 008: rating kepuasan pelapor
--   docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" tavrena' \
--     < database/migrations/008-rating.sql
--
-- Hanya pembuat tiket yang mengisi, dan hanya setelah tiket Complete.
-- Nilai 1-5, catatan opsional.

ALTER TABLE tickets
  ADD COLUMN satisfaction TINYINT NULL AFTER status,
  ADD COLUMN satisfaction_note VARCHAR(255) NULL AFTER satisfaction,
  ADD COLUMN satisfaction_at TIMESTAMP NULL AFTER satisfaction_note;
