# Algoritma Prioritas Antrean dan Auto Assign

PIC: Said Anwari dan Zalfa Aisyah Putri · Issue #18

Implementasi: `backend/assign.py`. Aturan sama dengan `docs/flowchart/flowchart.md` bagian 4 dan 5, jadi dokumen ini hanya mencatat versi kode dan cara mengujinya.

## 1. Antrean prioritas

| Severity | Bobot |
|---|---|
| High | 3 |
| Medium | 2 |
| Low | 1 |

Tiket yang belum dinilai agent (severity masih sementara `Medium`) ikut antrean dengan bobot 2, jadi tetap terlayani berurutan tanpa menunggu triase selesai.

Urutan antrean: bobot paling besar di atas. Kalau bobotnya sama, tiket yang `created_at`-nya paling lama di atas. Tiket `Complete` tidak masuk antrean.

Di API dipakai lewat `?sort=prioritas`:

```sql
ORDER BY FIELD(t.severity, 'High', 'Medium', 'Low') ASC, t.created_at ASC
```

`FIELD()` mengembalikan 1 untuk `High`, 2 untuk `Medium`, 3 untuk `Low`, jadi urutan bobot 3-2-1 sama dengan urutan enum tersebut. Konstanta SQL-nya ada di `URUTAN_PRIORITAS`, sedangkan versi Python-nya `urutkan_antrean()` untuk data yang sudah berbentuk JSON.

## 2. Auto assign

Dipanggil `backend/tickets.py` setiap kali tiket baru dibuat:

```sql
SELECT u.id, COUNT(t.id) AS jumlah_open
FROM users u
LEFT JOIN tickets t ON t.assigned_to = u.id AND t.status = 'Open'
WHERE u.role = 'agent' AND u.is_active = 1 AND u.tenant_id = %s
GROUP BY u.id
ORDER BY jumlah_open ASC, u.id ASC
LIMIT 1;
```

- Agent aktif dengan tiket `Open` paling sedikit yang dipilih.
- Jumlah sama → id terkecil (`ORDER BY ... , u.id ASC`).
- Tidak ada agent aktif → `assigned_to` dibiarkan `NULL`, tiket tetap `Open` dan bisa di-assign manual oleh manager.
- Yang dihitung hanya status `Open`, jadi `Pending` tidak membuat agent terlihat lebih sibuk dari seharusnya.

## 3. Beban tim

`beban_agent()` mengembalikan jumlah tiket `Open` per agent aktif, dipakai endpoint `GET /api/tickets/agents` (khusus manager dan super_admin) untuk memilih agent saat assign manual.

## 4. Hasil pengujian

| Skenario | Hasil |
|---|---|
| Urutan `?sort=prioritas` | High → Medium → Low, yang sama dari paling lama |
| Tiket Complete di mode prioritas | Tidak ikut tampil |
| Auto assign dengan dua agent aktif | Masuk ke agent dengan tiket Open paling sedikit |
| Auto assign saat semua agent `is_active` = 0 | `agent` = `null`, tiket tetap `Open` |
| Assign manual setelah itu | Manager bisa mengisi agent |
