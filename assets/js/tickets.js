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
    daftarTiket.tabel ? "tabel" : "kartu");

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
    tombol.disabled = false;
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
    gambarTabStatus();
    muatTiket();
  });

  for (const wadah of [wadahKartu, wadahTabel]) {
    wadah?.addEventListener("click", e => {
      const baris = e.target.closest("[data-id]");
      if (baris) bukaDetail(baris.dataset.id);
    });
    wadah?.addEventListener("keydown", e => {
      if (e.key !== "Enter") return;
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

  const form = document.getElementById("tiketForm");
  form?.addEventListener("submit", e => {
    e.preventDefault();
    kirimTiket(form);
  });

  muatRingkasan();
  muatTiket();

  // Menu "Buat Tiket" di layout.js mengarah ke tickets.html#baru
  if (location.hash === "#baru") {
    bootstrap.Modal.getOrCreateInstance(document.getElementById("modalTiket")).show();
  }
}

siapkanHalamanTiket();
