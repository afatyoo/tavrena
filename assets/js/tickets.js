// Halaman daftar tiket: filter, pencarian, dan buat tiket (issue #15, #16)

const HALAMAN = 20;
const TAB_STATUS = [["", "Semua"], ["Open", "Open"], ["Pending", "Pending"], ["Complete", "Complete"]];

const daftarTiket = {
  status: "",
  severity: "",
  q: "",
  sort: "baru",
  offset: 0,
  limit: HALAMAN,
  tickets: [],
  total: 0,
  tabel: false,
  memuat: false,
};

function pengguna() {
  try {
    return JSON.parse(localStorage.getItem("tv_user")) || {};
  } catch (e) {
    return {};
  }
}

function tampilAlertTiket(pesan, jenis = "err") {
  const kotak = document.getElementById("alertTiket");
  if (kotak) kotak.innerHTML = pesan ? `<div class="alert-tv ${jenis}">${esc(pesan)}</div>` : "";
}

function parameterTiket() {
  const p = new URLSearchParams({
    sort: daftarTiket.sort,
    limit: daftarTiket.limit,
    offset: daftarTiket.offset,
  });
  if (daftarTiket.status) p.set("status", daftarTiket.status);
  if (daftarTiket.severity) p.set("severity", daftarTiket.severity);
  if (daftarTiket.q) p.set("q", daftarTiket.q);
  return p.toString();
}

function gambarTabStatus() {
  const wadah = document.getElementById("tabsStatus");
  if (!wadah) return;
  wadah.innerHTML = TAB_STATUS.map(([nilai, label]) => {
    const aktif = nilai === daftarTiket.status ? "btn-tv" : "btn-light";
    return `<button type="button" class="btn ${aktif}" data-status="${nilai}">${label}</button>`;
  }).join("");
}

function gambarHasil() {
  const kartu = document.getElementById("list");
  const tabel = document.getElementById("tabelTiket");
  const info = document.getElementById("infoJumlah");

  renderDaftarTiket(daftarTiket.tabel ? tabel : kartu, daftarTiket.tickets,
    daftarTiket.tabel ? "tabel" : "kartu", bolehMassal());

  if (info) {
    info.textContent = daftarTiket.total
      ? `Menampilkan ${daftarTiket.tickets.length} dari ${daftarTiket.total} tiket`
      : "";
  }
  const muatLagi = document.getElementById("muatLagi");
  if (muatLagi) muatLagi.classList.toggle("d-none", daftarTiket.tickets.length >= daftarTiket.total);
}

async function muatTiket({ tambah = false } = {}) {
  if (daftarTiket.memuat) return;
  daftarTiket.memuat = true;
  try {
    const res = await apiRequest(`/tickets?${parameterTiket()}`);
    if (res.status !== "success") {
      tampilAlertTiket(res.message || "Gagal memuat daftar tiket.");
      return;
    }
    daftarTiket.total = res.total;
    daftarTiket.tickets = tambah ? daftarTiket.tickets.concat(res.tickets) : res.tickets;
    gambarHasil();
  } catch (e) {
    tampilAlertTiket(e.message || "Tidak bisa terhubung ke server.");
  } finally {
    daftarTiket.memuat = false;
  }
}

async function muatRingkasan() {
  try {
    const res = await apiRequest("/tickets/stats");
    if (res.status !== "success") return;
    const isi = (id, nilai) => {
      const el = document.getElementById(id);
      if (el) el.textContent = nilai;
    };
    isi("statTotal", res.total);
    isi("statOpen", res.per_status.Open);
    isi("statPending", res.per_status.Pending);
    isi("statComplete", res.per_status.Complete);
  } catch (e) {
    // ringkasan bersifat pelengkap, daftar tiket tetap ditampilkan
  }
}

function bukaDetail(id) {
  location.href = `ticket-detail.html?id=${id}`;
}

// ---------- aksi massal ----------

const terpilih = new Set();

function bolehMassal() {
  return ["agent", "manager", "super_admin"].includes(pengguna().role);
}

function perbaruiBarMassal() {
  const bar = document.getElementById("barMassal");
  const info = document.getElementById("infoDipilih");
  if (!bar) return;
  bar.classList.toggle("d-none", !(bolehMassal() && terpilih.size > 0));
  if (info) info.textContent = `${terpilih.size} dipilih`;
}

async function bukaPanelAgent() {
  const panel = document.getElementById("panelAgent");
  const menu = document.getElementById("menuAksi");
  if (!panel) return;
  menu.classList.add("d-none");

  panel.innerHTML = '<div class="menu-judul">Assign ke agent</div>' +
    '<button class="menu-item" data-aksi="assign:none"><i class="bi bi-x-circle"></i> Tanpa agent</button>' +
    '<div class="menu-item text-muted small">Memuat daftar agent...</div>';
  panel.classList.remove("d-none");

  try {
    const res = await apiRequest("/tickets/agents");
    if (res.status !== "success") return;
    panel.innerHTML = '<div class="menu-judul">Assign ke agent</div>' +
      '<button class="menu-item" data-aksi="assign:none"><i class="bi bi-x-circle"></i> Tanpa agent</button>' +
      res.agents.map(a => `<button class="menu-item" data-aksi="assign:${a.id}">
        <i class="bi bi-person"></i> ${esc(a.name)}
        <span class="text-muted ms-auto" style="font-family:var(--mono);font-size:.68rem">${a.jumlah_open} Open</span>
      </button>`).join("");
  } catch (e) {
    panel.innerHTML = '<div class="menu-item text-muted small">Gagal memuat daftar agent</div>';
  }
}

async function jalankanMassal(aksi) {
  if (!aksi) { tampilAlertTiket("Pilih aksi dulu dari menu."); return; }
  if (!terpilih.size) { tampilAlertTiket("Belum ada tiket yang dipilih."); return; }

  document.getElementById("menuAksi").classList.add("d-none");
  document.getElementById("panelAgent").classList.add("d-none");

  const body = { ids: [...terpilih] };
  if (aksi === "delete") {
    const setuju = await konfirmasi({
      judul: "Hapus tiket terpilih?",
      pesan: `${terpilih.size} tiket beserta seluruh pesan dan lampirannya akan dihapus.`,
      tombolOk: "Hapus semua",
    });
    if (!setuju) return;
    body.action = "delete";
  } else if (aksi.startsWith("status:")) {
    body.action = "status";
    body.status = aksi.split(":")[1];
  } else if (aksi.startsWith("assign:")) {
    body.action = "assign";
    const nilai = aksi.split(":")[1];
    body.agent_id = nilai === "none" ? null : Number(nilai);
  }

  const tombol = document.getElementById("batalMassal");
  if (tombol) tombol.disabled = true;
  try {
    const res = await apiRequest("/tickets/bulk", "POST", body);
    if (res.status === "success") {
      tampilAlertTiket(res.message, "ok");
      terpilih.clear();
      perbaruiBarMassal();
      await Promise.all([muatTiket(), muatRingkasan()]);
    } else {
      tampilAlertTiket(res.message || "Aksi massal gagal.");
    }
  } catch (e) {
    tampilAlertTiket("Tidak bisa terhubung ke server.");
  } finally {
    tombol.disabled = false;
  }
}

// ---------- form buat tiket ----------

function tutupModalTiket() {
  const modal = bootstrap.Modal.getInstance(document.getElementById("modalTiket"));
  if (modal) modal.hide();
}

async function kirimTiket(form) {
  const data = formData(form);
  const kotakModal = document.getElementById("alertModal");
  if (kotakModal) kotakModal.innerHTML = "";
  if (!showErrors(form, validate(RULES.ticket, data))) return;

  const tombol = form.querySelector("[type=submit]");
  tombol.disabled = true;
  try {
    const res = await apiRequest("/tickets", "POST", data);
    if (res.status === "success") {
      form.reset();
      tutupModalTiket();
      daftarTiket.offset = 0;
      tampilAlertTiket(res.message, "ok");
      await Promise.all([muatTiket(), muatRingkasan()]);
    } else if (kotakModal) {
      kotakModal.innerHTML = `<div class="alert-tv err">${esc(res.message || "Tiket gagal dibuat.")}</div>`;
    }
  } catch (e) {
    if (kotakModal) kotakModal.innerHTML = `<div class="alert-tv err">Tidak bisa terhubung ke server.</div>`;
  } finally {
    if (tombol) tombol.disabled = false;
  }
}

// ---------- pasang event ----------

function siapkanHalamanTiket() {
  daftarTiket.tabel = ["manager", "super_admin"].includes(pengguna().role);

  // Urutan default: agent memakai antrean prioritas, role lain tiket terbaru
  daftarTiket.sort = pengguna().role === "agent" ? "prioritas" : "baru";

  // Filter bisa dibawa dari halaman lain, mis. tickets.html?q=printer&status=Open
  const awal = new URLSearchParams(location.search);
  if (awal.get("q")) {
    daftarTiket.q = awal.get("q").trim();
    const cariAwal = document.getElementById("cari");
    const cariAtasAwal = document.getElementById("cariAtas");
    if (cariAwal) cariAwal.value = daftarTiket.q;
    if (cariAtasAwal) cariAtasAwal.value = daftarTiket.q;
  }
  if (TAB_STATUS.some(([nilai]) => nilai === awal.get("status"))) {
    daftarTiket.status = awal.get("status");
  }
  if (["High", "Medium", "Low"].includes(awal.get("severity"))) {
    daftarTiket.severity = awal.get("severity");
    const sev = document.getElementById("filterSeverity");
    if (sev) sev.value = daftarTiket.severity;
  }
  if (["prioritas", "baru", "terlama"].includes(awal.get("sort"))) {
    daftarTiket.sort = awal.get("sort");
  }
  const pilihUrutan = document.getElementById("filterUrutan");
  if (pilihUrutan) pilihUrutan.value = daftarTiket.sort;

  // Agent hanya boleh mengubah status lewat aksi massal, bukan assign/hapus
  if (pengguna().role === "agent") {
    document.querySelectorAll('#menuAksi [data-aksi="assign"], #menuAksi [data-aksi="delete"]')
      .forEach(el => el.remove());
    document.querySelector("#menuAksi .menu-pisah")?.remove();
  }

  gambarTabStatus();

  const wadahKartu = document.getElementById("list");
  const wadahTabel = document.getElementById("tabelTiket");
  if (daftarTiket.tabel) {
    if (wadahKartu) wadahKartu.classList.add("d-none");
    document.getElementById("tabelWadah")?.classList.remove("d-none");
  }

  document.getElementById("tabsStatus")?.addEventListener("click", e => {
    const tombol = e.target.closest("[data-status]");
    if (!tombol) return;
    daftarTiket.status = tombol.dataset.status;
    daftarTiket.offset = 0;
    // Agent hanya boleh mengubah status lewat aksi massal, bukan assign/hapus
  if (pengguna().role === "agent") {
    document.querySelectorAll('#menuAksi [data-aksi="assign"], #menuAksi [data-aksi="delete"]')
      .forEach(el => el.remove());
    document.querySelector("#menuAksi .menu-pisah")?.remove();
  }

  gambarTabStatus();
    muatTiket();
  });

  for (const wadah of [wadahKartu, wadahTabel]) {
    wadah?.addEventListener("click", e => {
      // Klik pada checkbox atau kontrol di dalam baris jangan membuka detail
      if (e.target.closest("input, button, select, a")) return;
      const baris = e.target.closest("[data-id]");
      if (baris) bukaDetail(baris.dataset.id);
    });
    wadah?.addEventListener("keydown", e => {
      if (e.key !== "Enter" || e.target.closest("input, button, select, a")) return;
      const baris = e.target.closest("[data-id]");
      if (baris) bukaDetail(baris.dataset.id);
    });
  }

  // Pencarian diberi jeda 300 ms supaya tidak memanggil API tiap ketukan
  const cari = document.getElementById("cari");
  let jeda;
  cari?.addEventListener("input", () => {
    clearTimeout(jeda);
    jeda = setTimeout(() => {
      daftarTiket.q = cari.value.trim();
      daftarTiket.offset = 0;
      muatTiket();
    }, 300);
  });

  // Kotak cari di topbar dan di toolbar memakai filter yang sama
  const cariAtas = document.getElementById("cariAtas");
  cariAtas?.addEventListener("input", () => {
    if (cari) cari.value = cariAtas.value;
    clearTimeout(jeda);
    jeda = setTimeout(() => {
      daftarTiket.q = cariAtas.value.trim();
      daftarTiket.offset = 0;
      muatTiket();
    }, 300);
  });

  document.getElementById("filterSeverity")?.addEventListener("change", e => {
    daftarTiket.severity = e.target.value;
    daftarTiket.offset = 0;
    muatTiket();
  });

  document.getElementById("filterUrutan")?.addEventListener("change", e => {
    daftarTiket.sort = e.target.value;
    daftarTiket.offset = 0;
    muatTiket();
  });

  document.getElementById("muatLagi")?.addEventListener("click", () => {
    daftarTiket.offset += HALAMAN;
    muatTiket({ tambah: true });
  });

  // Tombol ekspor CSV hanya untuk staf; parameter filter ikut terbawa
  const ekspor = document.getElementById("tombolEkspor");
  if (ekspor && pengguna().role !== "user") {
    ekspor.classList.remove("d-none");
    ekspor.addEventListener("click", () => {
      const p = new URLSearchParams();
      if (daftarTiket.status) p.set("status", daftarTiket.status);
      if (daftarTiket.severity) p.set("severity", daftarTiket.severity);
      if (daftarTiket.q) p.set("q", daftarTiket.q);
      const s = p.toString();
      location.href = `/api/tickets/export.csv${s ? `?${s}` : ""}`;
    });
  }

  // Aksi massal (agent, manager, super_admin)
  const tabel = document.getElementById("tabelTiket");
  const kartu = document.getElementById("list");
  const hitungCentang = e => {
    const kotak = e.target.closest("[data-centang]");
    if (!kotak) return;
    const id = Number(kotak.dataset.centang);
    if (kotak.checked) terpilih.add(id);
    else terpilih.delete(id);
    perbaruiBarMassal();
  };
  tabel?.addEventListener("change", hitungCentang);
  kartu?.addEventListener("change", hitungCentang);

  document.getElementById("centangSemua")?.addEventListener("change", e => {
    const semua = e.target.checked;
    tabel.querySelectorAll("[data-centang]").forEach(k => {
      k.checked = semua;
      const id = Number(k.dataset.centang);
      if (semua) terpilih.add(id); else terpilih.delete(id);
    });
    perbaruiBarMassal();
  });

  document.getElementById("batalMassal")?.addEventListener("click", () => {
    terpilih.clear();
    document.querySelectorAll("[data-centang]").forEach(k => (k.checked = false));
    const semua = document.getElementById("centangSemua");
    if (semua) semua.checked = false;
    perbaruiBarMassal();
  });

  // Menu aksi bertema (pengganti <select> bawaan browser)
  const menuAksi = document.getElementById("menuAksi");
  const panelAgent = document.getElementById("panelAgent");
  const tombolAksi = document.getElementById("tombolAksi");

  tombolAksi?.addEventListener("click", e => {
    e.stopPropagation();
    const terbuka = !menuAksi.classList.contains("d-none");
    menuAksi.classList.toggle("d-none", terbuka);
    panelAgent.classList.add("d-none");
    tombolAksi.setAttribute("aria-expanded", String(!terbuka));
  });

  document.addEventListener("click", e => {
    if (e.target.closest("#tombolAksi, #menuAksi, #panelAgent")) return;
    menuAksi?.classList.add("d-none");
    panelAgent?.classList.add("d-none");
    tombolAksi?.setAttribute("aria-expanded", "false");
  });

  menuAksi?.addEventListener("click", e => {
    const item = e.target.closest("[data-aksi]");
    if (!item) return;
    const aksi = item.dataset.aksi;
    if (aksi === "assign") bukaPanelAgent();
    else jalankanMassal(aksi);
  });

  panelAgent?.addEventListener("click", e => {
    const item = e.target.closest("[data-aksi]");
    if (item) jalankanMassal(item.dataset.aksi);
  });

  const form = document.getElementById("tiketForm");
  form?.addEventListener("submit", e => {
    e.preventDefault();
    kirimTiket(form);
  });

  muatRingkasan();
  muatTiket();

  // Daftar ikut diperiksa berkala supaya status baru dari agent kelihatan
  setInterval(() => {
    if (document.hidden) return;
    if (terpilih.size) return;   // jangan ganggu saat user sedang memilih tiket
    muatTiket();
    muatRingkasan();
  }, 15000);

  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) { muatTiket(); muatRingkasan(); }
  });

  // Menu "Buat Tiket" di layout.js mengarah ke tickets.html#baru
  if (location.hash === "#baru") {
    bootstrap.Modal.getOrCreateInstance(document.getElementById("modalTiket")).show();
  }
}

siapkanHalamanTiket();
