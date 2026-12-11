// Render data JSON ke DOM (issue #15 dan #16)

const ESC_MAP = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

// Semua teks dari server di-escape dulu supaya judul tiket tidak bisa
// menyisipkan HTML/script ke halaman.
function esc(nilai) {
  return String(nilai ?? "").replace(/[&<>"']/g, c => ESC_MAP[c]);
}

const LABEL_IMPACT = {
  Low: "Sedikit mengganggu",
  Medium: "Menghambat pekerjaan",
  High: "Tidak bisa bekerja sama sekali",
};

// Severity baru final setelah agent/manager melakukan triase
function sevBadge(severity, sudahDinilai = true) {
  if (!sudahDinilai) return '<span class="sev sev-Unset">Belum dinilai</span>';
  return `<span class="sev sev-${esc(severity)}">${esc(severity)}</span>`;
}

function labelImpact(impact) {
  return LABEL_IMPACT[impact] || "";
}

// Sisa waktu menuju tenggat (SLA). null kalau tiket belum dinilai/selesai.
function sisaTenggat(t) {
  if (!t.sla_due || t.status === "Complete") return null;
  const sisa = (new Date(t.sla_due).getTime() - Date.now()) / 1000;
  const jam = Math.round(Math.abs(sisa) / 3600);
  if (sisa < 0) return { teks: `Lewat ${jam} jam`, terlambat: true };
  if (sisa < 3600) return { teks: `${Math.max(1, Math.round(sisa / 60))} menit lagi`, terlambat: false };
  if (jam < 24) return { teks: `${jam} jam lagi`, terlambat: false };
  return { teks: `${Math.round(jam / 24)} hari lagi`, terlambat: false };
}

function badgeTenggat(t) {
  const sisa = sisaTenggat(t);
  if (!sisa) return "";
  return `<span class="sla ${sisa.terlambat ? "sla-lewat" : "sla-aman"}">${sisa.teks}</span>`;
}

function stBadge(status) {
  return `<span class="st st-${esc(status)}">${esc(status)}</span>`;
}

// Waktu dari API sudah ISO 8601 UTC (2026-12-07T13:42:11Z)
function waktuRelatif(waktu) {
  const selisih = (Date.now() - new Date(waktu).getTime()) / 1000;
  if (!Number.isFinite(selisih)) return "";
  if (selisih < 60) return "baru saja";

  const menit = Math.floor(selisih / 60);
  if (menit < 60) return `${menit} menit lalu`;

  const jam = Math.floor(menit / 60);
  if (jam < 24) return `${jam} jam lalu`;

  const hari = Math.floor(jam / 24);
  if (hari < 30) return `${hari} hari lalu`;

  return new Date(waktu).toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric" });
}

function inisial(nama) {
  return String(nama || "?").split(" ").filter(Boolean).slice(0, 2)
    .map(kata => kata[0].toUpperCase()).join("");
}

// Kartu tiket: dipakai user dan agent (gaya ticket stub di style.css)
// kalau bolehPilih = true, kartu diberi checkbox untuk aksi massal
function kartuTiket(t, bolehPilih = false) {
  const agent = t.agent ? esc(t.agent.name) : "belum ada agent";
  const centang = bolehPilih
    ? `<input type="checkbox" class="form-check-input centang-tiket me-2"
              data-centang="${t.id}" aria-label="Pilih tiket ${t.id}">`
    : "";
  return `<div class="tiket" data-id="${t.id}" role="button" tabindex="0">
    <div class="d-flex justify-content-between align-items-start gap-2">
      <span class="small text-muted">${centang}#${t.id}</span>${stBadge(t.status)}
    </div>
    <div class="fw-semibold my-1">${esc(t.title)}</div>
    <div class="d-flex justify-content-between align-items-center small gap-2">
      <span class="d-flex gap-2 align-items-center">${sevBadge(t.severity, t.is_triaged)}${badgeTenggat(t)}</span>
      <span class="text-muted text-truncate">${agent} &middot; ${waktuRelatif(t.created_at)}</span>
    </div>
  </div>`;
}

// Baris tabel: dipakai manager dan super_admin
function barisTiket(t) {
  const agent = t.agent
    ? esc(t.agent.name)
    : '<span class="text-muted">belum di-assign</span>';
  return `<tr data-id="${t.id}">
    <td><input type="checkbox" class="form-check-input centang-tiket" data-centang="${t.id}" aria-label="Pilih tiket ${t.id}"></td>
    <td class="small text-muted">#${t.id}</td>
    <td>
      <div class="fw-semibold">${esc(t.title)}</div>
      <div class="small text-muted">${esc(t.creator.name)} &middot; ${waktuRelatif(t.created_at)}</div>
    </td>
    <td>${sevBadge(t.severity, t.is_triaged)}</td>
    <td>${stBadge(t.status)}</td>
    <td class="small d-none d-lg-table-cell">${badgeTenggat(t) || '<span class="text-muted">-</span>'}</td>
    <td class="small d-none d-md-table-cell">${agent}</td>
    <td class="text-end d-none d-md-table-cell"><i class="bi bi-chevron-right text-muted"></i></td>
  </tr>`;
}

function renderDaftarTiket(wadah, daftar, mode = "kartu", bolehPilih = false) {
  if (!wadah) return;
  if (!daftar.length) {
    wadah.innerHTML = mode === "tabel"
      ? '<tr><td colspan="8" class="text-center text-muted py-4">Tidak ada tiket yang cocok</td></tr>'
      : '<div class="empty">Tidak ada tiket yang cocok</div>';
    return;
  }
  wadah.innerHTML = daftar.map(t =>
    mode === "tabel" ? barisTiket(t) : kartuTiket(t, bolehPilih)).join("");
}
