// Dashboard: ringkasan status, sebaran severity, dan tiket terbaru (issue #19)

const WARNA_SEVERITY = { High: "var(--tv-high)", Medium: "var(--tv-medium)", Low: "var(--tv-low)" };

function pengguna() {
  try {
    return JSON.parse(localStorage.getItem("tv_user")) || {};
  } catch (e) {
    return {};
  }
}

function tampilAlertDashboard(pesan) {
  const kotak = document.getElementById("alertDashboard");
  if (kotak) kotak.innerHTML = pesan ? `<div class="alert-tv err">${esc(pesan)}</div>` : "";
}

function isiAngka(id, nilai) {
  const el = document.getElementById(id);
  if (el) el.textContent = nilai ?? 0;
}

function gambarRingkasan(stats) {
  isiAngka("statTotal", stats.total);
  isiAngka("statOpen", stats.per_status.Open);
  isiAngka("statPending", stats.per_status.Pending);
  isiAngka("statComplete", stats.per_status.Complete);

  const total = stats.total || 0;
  const tinggi = stats.per_severity.High || 0;
  const sedang = stats.per_severity.Medium || 0;
  const rendah = stats.per_severity.Low || 0;
  const belum = stats.belum_dinilai || 0;

  const donut = document.getElementById("donut");
  if (donut) {
    if (!total) {
      donut.style.background = "var(--line)";
    } else {
      const batasHigh = (tinggi / total) * 100;
      const batasMedium = batasHigh + (sedang / total) * 100;
      const batasLow = batasMedium + (rendah / total) * 100;
      donut.style.background =
        `conic-gradient(var(--tv-high) 0 ${batasHigh}%, ` +
        `var(--tv-medium) ${batasHigh}% ${batasMedium}%, ` +
        `var(--tv-low) ${batasMedium}% ${batasLow}%, ` +
        `var(--line) ${batasLow}% 100%)`;
    }
  }
  isiAngka("donutTotal", total);

  const legenda = document.getElementById("legendaSeverity");
  if (legenda) {
    const baris = ["High", "Medium", "Low"].map(sev => {
      const jumlah = stats.per_severity[sev] || 0;
      const persen = total ? Math.round((jumlah / total) * 100) : 0;
      return `<div class="d-flex align-items-center gap-2">
        ${sevBadge(sev)}
        <span class="text-muted">${jumlah} tiket (${persen}%)</span>
      </div>`;
    });
    if (belum) {
      const persen = total ? Math.round((belum / total) * 100) : 0;
      baris.push(`<div class="d-flex align-items-center gap-2">
        ${sevBadge("Medium", false)}
        <span class="text-muted">${belum} tiket (${persen}%) menunggu triase</span>
      </div>`);
    }
    legenda.innerHTML = baris.join("");
  }
}

function gambarKeterlambatan(stats) {
  const el = document.getElementById("statTerlambat");
  if (!el) return;
  el.textContent = stats.terlambat ?? 0;
  const kartu = el.closest(".stat");
  if (kartu) kartu.classList.toggle("stat-bahaya", (stats.terlambat || 0) > 0);
}

function gambarTiketTerbaru(daftar) {
  const wadah = document.getElementById("ticketList");
  if (!wadah) return;
  if (!daftar.length) {
    wadah.innerHTML = '<div class="empty">Belum ada tiket. Buat tiket lewat menu Daftar Tiket.</div>';
    return;
  }
  // Dashboard memakai kartu walau user-nya manager, supaya tetap ringkas
  renderDaftarTiket(wadah, daftar, "kartu");
  wadah.querySelectorAll("[data-id]").forEach(el => {
    el.addEventListener("click", () => (location.href = `ticket-detail.html?id=${el.dataset.id}`));
    el.addEventListener("keydown", e => {
      if (e.key === "Enter") location.href = `ticket-detail.html?id=${el.dataset.id}`;
    });
  });
}

async function muatDashboard() {
  const role = pengguna().role;
  // Agent melihat antreannya berdasarkan prioritas, role lain tiket terbaru
  const urutan = role === "agent" ? "prioritas" : "baru";
  const judul = document.getElementById("judulTerbaru");
  if (judul) judul.textContent = role === "agent" ? "Antrean Prioritas" : "Tiket Terbaru";

  try {
    const [stats, daftar] = await Promise.all([
      apiRequest("/tickets/stats"),
      apiRequest(`/tickets?limit=5&sort=${urutan}`),
    ]);
    if (stats.status === "success") {
      gambarRingkasan(stats);
      gambarKeterlambatan(stats);
    }
    if (daftar.status === "success") gambarTiketTerbaru(daftar.tickets);
    else tampilAlertDashboard(daftar.message || "Gagal memuat tiket.");
  } catch (e) {
    tampilAlertDashboard(e.message || "Tidak bisa terhubung ke server.");
  }
}

document.getElementById("formCari")?.addEventListener("submit", e => {
  e.preventDefault();
  const kata = document.getElementById("search").value.trim();
  location.href = kata ? `tickets.html?q=${encodeURIComponent(kata)}` : "tickets.html";
});

muatDashboard();
