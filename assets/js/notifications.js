// Lonceng notifikasi: badge jumlah belum dibaca, panel pemberitahuan,
// dan pemeriksaan berkala (polling) setiap 30 detik.

const JEDA_POLLING = 15000;
let jamNotifikasi = null;

const LABEL_JENIS = {
  balasan: "Balasan",
  status: "Status",
  assign: "Assign",
  triase: "Triase",
  sistem: "Sistem",
};

function pasangLonceng() {
  const topbar = document.querySelector(".topbar");
  if (!topbar || document.getElementById("loncengNotif")) return;

  const wadah = document.createElement("div");
  wadah.className = "position-relative";
  wadah.innerHTML = `
    <button id="loncengNotif" class="glass icon-btn" type="button"
            aria-label="Notifikasi" aria-expanded="false" title="Notifikasi">
      <i class="bi bi-bell"></i>
      <span class="dot d-none" id="titikNotif"></span>
      <span class="notif-jumlah d-none" id="jumlahNotif">0</span>
    </button>
    <div id="panelNotif" class="panel-notif glass d-none">
      <div class="d-flex justify-content-between align-items-center px-2 py-2">
        <span class="small fw-bold" style="letter-spacing:-.01em">Notifikasi</span>
        <button id="bacaSemua" class="btn btn-light btn-sm py-0 px-2" style="font-size:.7rem">Tandai semua</button>
      </div>
      <div id="isiNotif" class="notif-isi"></div>
    </div>`;
  topbar.appendChild(wadah);

  document.getElementById("loncengNotif").addEventListener("click", e => {
    e.stopPropagation();
    const panel = document.getElementById("panelNotif");
    const terbuka = !panel.classList.contains("d-none");
    panel.classList.toggle("d-none", terbuka);
    document.getElementById("loncengNotif").setAttribute("aria-expanded", String(!terbuka));
    if (!terbuka) muatNotifikasi();
  });

  document.getElementById("bacaSemua").addEventListener("click", async e => {
    e.stopPropagation();
    await apiRequest("/notifications/read-all", "POST");
    await muatNotifikasi();
    await perbaruiJumlah();
  });

  document.addEventListener("click", e => {
    const panel = document.getElementById("panelNotif");
    if (panel && !panel.classList.contains("d-none") && !panel.contains(e.target)) {
      panel.classList.add("d-none");
      document.getElementById("loncengNotif").setAttribute("aria-expanded", "false");
    }
  });
}

function gambarNotifikasi(daftar) {
  const isi = document.getElementById("isiNotif");
  if (!isi) return;

  if (!daftar.length) {
    isi.innerHTML = '<div class="empty m-2">Belum ada notifikasi</div>';
    return;
  }

  isi.innerHTML = daftar.map(n => `
    <button class="notif-baris ${n.is_read ? "" : "belum"}" data-notif="${n.id}"
            data-tiket="${n.ticket_id || ""}">
      <div class="d-flex justify-content-between align-items-start gap-2">
        <span class="rl rl-user" style="border-color:var(--violet);color:var(--violet)">${esc(LABEL_JENIS[n.kind] || n.kind)}</span>
        <span class="text-muted small" style="font-family:var(--mono);font-size:.66rem">${waktuRelatif(n.created_at)}</span>
      </div>
      <div class="small fw-semibold mt-1">${esc(n.title)}</div>
      <div class="small text-muted text-truncate">${esc(n.body)}</div>
    </button>`).join("");

  isi.querySelectorAll("[data-notif]").forEach(el => {
    el.addEventListener("click", async () => {
      const id = el.dataset.notif;
      const tiket = el.dataset.tiket;
      try {
        await apiRequest(`/notifications/${id}/read`, "POST");
      } catch (e) { /* tetap buka tiketnya walau penandaan gagal */ }
      if (tiket) location.href = `ticket-detail.html?id=${tiket}`;
      else muatNotifikasi();
    });
  });
}

async function muatNotifikasi() {
  const isi = document.getElementById("isiNotif");
  if (isi) isi.innerHTML = '<div class="empty m-2">Memuat...</div>';
  try {
    const res = await apiRequest("/notifications?limit=15");
    if (res.status === "success") {
      gambarNotifikasi(res.notifications);
      terapkanJumlah(res.belum_dibaca);
    }
  } catch (e) {
    if (isi) isi.innerHTML = '<div class="empty m-2">Gagal memuat notifikasi</div>';
  }
}

function terapkanJumlah(jumlah) {
  const titik = document.getElementById("titikNotif");
  const angka = document.getElementById("jumlahNotif");
  if (titik) titik.classList.toggle("d-none", jumlah === 0);
  if (angka) {
    angka.textContent = jumlah > 9 ? "9+" : String(jumlah);
    angka.classList.toggle("d-none", jumlah === 0);
  }
}

async function perbaruiJumlah() {
  try {
    const res = await apiRequest("/notifications/count");
    if (res.status === "success") terapkanJumlah(res.belum_dibaca);
  } catch (e) {
    // jaringan sedang bermasalah, badge dibiarkan apa adanya
  }
}

function siapkanNotifikasi() {
  pasangLonceng();
  perbaruiJumlah();
  jamNotifikasi = setInterval(perbaruiJumlah, JEDA_POLLING);

  // Saat tab kembali aktif, langsung periksa supaya badge tidak tertinggal
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) perbaruiJumlah();
  });
}

document.addEventListener("DOMContentLoaded", siapkanNotifikasi);
