# Algoritma prioritas antrean dan auto assign (issue #18)
# Aturan diambil dari docs/flowchart/flowchart.md bagian 4 dan 5:
#   - bobot antrean: High 3, Medium 2, Low 1
#   - bobot sama diurutkan dari created_at paling lama (paling atas)
#   - auto assign: agent aktif dengan tiket Open paling sedikit,
#     kalau jumlahnya sama dipilih id terkecil

from .db import query

BOBOT = {"High": 3, "Medium": 2, "Low": 1}

# Dipakai di ORDER BY query daftar tiket (mode sort=prioritas).
# FIELD() mengikuti urutan bobot dari besar ke kecil.
URUTAN_PRIORITAS = "FIELD(t.severity, 'High', 'Medium', 'Low') ASC, t.created_at ASC"


def bobot(severity):
    return BOBOT.get(severity, 0)


def urutkan_antrean(baris):
    """Urutkan tiket di memori dengan aturan yang sama seperti URUTAN_PRIORITAS.
    Dipakai untuk pengujian dan untuk halaman yang sudah punya data JSON."""
    return sorted(baris, key=lambda t: (-bobot(t["severity"]), str(t["created_at"])))


def pilih_agent(tenant_id):
    """Agent aktif dengan tiket Open paling sedikit (id terkecil kalau sama)."""
    row = query(
        """
        SELECT u.id, COUNT(t.id) AS jumlah_open
        FROM users u
        LEFT JOIN tickets t ON t.assigned_to = u.id AND t.status = 'Open'
        WHERE u.role = 'agent' AND u.is_active = 1 AND u.tenant_id = %s
        GROUP BY u.id
        ORDER BY jumlah_open ASC, u.id ASC
        LIMIT 1
        """,
        (tenant_id,), one=True)
    return row["id"] if row else None


def beban_agent(tenant_id):
    """Jumlah tiket Open tiap agent, dipakai untuk menampilkan beban tim."""
    return query(
        """
        SELECT u.id, u.name, COUNT(t.id) AS jumlah_open
        FROM users u
        LEFT JOIN tickets t ON t.assigned_to = u.id AND t.status = 'Open'
        WHERE u.role = 'agent' AND u.is_active = 1 AND u.tenant_id = %s
        GROUP BY u.id, u.name
        ORDER BY jumlah_open ASC, u.id ASC
        """,
        (tenant_id,))
