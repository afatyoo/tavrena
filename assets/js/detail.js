// Halaman detail tiket: thread pesan, balasan, ubah status, assign (issue #17)

const TRANSISI_STATUS = {
  Open: ["Pending", "Complete"],
  Pending: ["Open", "Complete"],
  Complete: ["Open"],
};

const ID_TIKET = new URLSearchParams(location.search).get("id");
const JEDA_SEGAR = 7000;  // percikkan data tiket: 7 detik
let capData = "";         // sidik isi terakhir, supaya tidak render ulang sia-sia
const detail = { tiket: null, pesan: [], lampiran: [], event: [], memuat: false };

function pengguna() {
  try {
    return JSON.parse(localStorage.getItem("tv_user")) || {};
  } catch (e) {
    return {};
  }
}

function orangStaf() {
  return ["agent", "manager", "super_admin"].includes(pengguna().role);
}

function pengelola() {
  return ["manager", "super_admin"].includes(pengguna().role);
}

function bolehUbahStatus() {
  const user = pengguna();
  if (pengelola()) return true;
  return user.role === "agent" && detail.tiket && detail.tiket.assigned_to === user.id;
}

// Triase severity: agent pemilik tiket, manager, dan super admin
function bolehNilaiSeverity() {
  return orangStaf();
}

let jedaAlert = null;

// Pesan melayang di atas halaman, hilang sendiri supaya tidak menutupi isi
function tampilAlertDetail(pesan, jenis = "err") {
  const kotak = document.getElementById("alertDetail");
  if (!kotak) return;
  clearTimeout(jedaAlert);
  kotak.innerHTML = pesan ? `<div class="alert-tv ${jenis}">${esc(pesan)}</div>` : "";
  if (pesan) jedaAlert = setTimeout(() => (kotak.innerHTML = ""), jenis === "ok" ? 4000 : 8000);
}

function labelTransisi(sekarang, tujuan) {
  if (sekarang === "Complete") return "Buka kembali";
  if (tujuan === "Complete") return "Tandai selesai";
  if (tujuan === "Pending") return "Tunggu jawaban user";
  return "Kembali ke Open";
}

function gambarKepala() {
  const t = detail.tiket;
  document.getElementById("jejakTiket").innerHTML =
    `#${t.id} &middot; dibuat ${waktuRelatif(t.created_at)} oleh ${esc(t.creator.name)}`;
  document.getElementById("judulTiket").textContent = t.title;
  document.getElementById("badgeTiket").innerHTML = `${sevBadge(t.severity, t.is_triaged)} ${stBadge(t.status)}`;
  document.getElementById("deskripsiTiket").textContent = t.description;

  document.getElementById("infoAgent").textContent = t.agent ? t.agent.name : "Belum di-assign";
  document.getElementById("infoGangguan").textContent = t.impact ? labelImpact(t.impact) : "Tidak diisi";
  document.getElementById("infoTriase").textContent = t.is_triaged
    ? `${t.severity}, dinilai ${t.triager ? t.triager.name : "agent"}` : "Belum dinilai";

  const tenggat = document.getElementById("infoTenggat");
  if (!t.sla_due) {
    tenggat.textContent = "Menunggu penilaian severity";
  } else {
    const waktu = new Date(t.sla_due).toLocaleString("id-ID", {
      day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit",
    });
    tenggat.innerHTML = `${esc(waktu)} ${badgeTenggat(t) || '<span class="text-muted">(selesai)</span>'}`;
  }

  // Pemilik tiket hanya bisa membalas, jadi tombol status dan assign disembunyikan
  document.getElementById("panelAksi").classList.toggle("d-none", !orangStaf());
  gambarTombolStatus();
  gambarTombolSeverity();
  gambarPilihAgent();
}

function gambarTombolStatus() {
  const wadah = document.getElementById("tombolStatus");
  if (!wadah) return;
  const t = detail.tiket;
  if (!bolehUbahStatus()) {
    wadah.innerHTML = '<span class="small text-muted">Status diubah oleh agent atau manager.</span>';
    return;
  }
  const tujuan = TRANSISI_STATUS[t.status] || [];
  wadah.innerHTML = tujuan.map(s => `
    <button class="btn ${s === "Complete" ? "btn-tv" : "btn-light"} btn-sm"
            data-status="${s}">${labelTransisi(t.status, s)}</button>`).join("");
}

function gambarTombolSeverity() {
  const wadah = document.getElementById("tombolSeverity");
  const kolom = document.getElementById("kolomSeverity");
  if (!wadah || !kolom) return;

  if (!bolehNilaiSeverity()) {
    kolom.classList.add("d-none");
    return;
  }
  kolom.classList.remove("d-none");

  const t = detail.tiket;
  wadah.innerHTML = ["High", "Medium", "Low"].map(sev => {
    const aktif = t.is_triaged && t.severity === sev;
    return `<button class="btn btn-sm ${aktif ? "btn-tv" : "btn-light"}" data-severity="${sev}">${sev}</button>`;
  }).join("") + (t.is_triaged ? "" :
    '<span class="small text-muted align-self-center ms-1">belum dinilai</span>');
}

async function nilaiSeverity(sev) {
  const tombol = document.querySelectorAll("#tombolSeverity button");
  tombol.forEach(b => (b.disabled = true));
  try {
    const res = await apiRequest(`/tickets/${ID_TIKET}/severity`, "PATCH", { severity: sev });
    if (res.status === "success") {
      detail.tiket = res.ticket;
      tampilAlertDetail(res.message, "ok");
      await muatDetail();
    } else {
      tampilAlertDetail(res.message || "Severity gagal ditetapkan.");
    }
  } catch (err) {
    tampilAlertDetail("Tidak bisa terhubung ke server.");
  } finally {
    tombol.forEach(b => (b.disabled = false));
  }
}

async function gambarPilihAgent() {
  const kolom = document.getElementById("kolomAssign");
  if (!kolom) return;
  if (!pengelola()) {
    kolom.classList.add("d-none");
    return;
  }
  kolom.classList.remove("d-none");
  const pilih = document.getElementById("pilihAgent");
  if (!pilih || pilih.dataset.siap === "1") return;

  try {
    const res = await apiRequest("/tickets/agents");
    if (res.status !== "success") return;
    pilih.innerHTML = ['<option value="">Belum di-assign</option>']
      .concat(res.agents.map(a =>
        `<option value="${a.id}">${esc(a.name)} (${a.jumlah_open} Open)</option>`))
      .join("");
    pilih.value = detail.tiket.assigned_to || "";
    pilih.dataset.siap = "1";
  } catch (e) {
    // daftar agent gagal dimuat, pilihan assign dibiarkan kosong
  }
}

const NAMA_ROLE = { super_admin: "Super Admin", manager: "Manager", agent: "Agent", user: "User" };
const JEDA_KELOMPOK = 5 * 60 * 1000;  // pesan beruntun dalam 5 menit jadi satu kelompok

function jamPesan(waktu) {
  return new Date(waktu).toLocaleTimeString("id-ID", { hour: "2-digit", minute: "2-digit" });
}

// Label pemisah tanggal: Hari ini, Kemarin, atau tanggal lengkap
function labelHari(waktu) {
  const hari = new Date(waktu);
  const kemarin = new Date();
  kemarin.setDate(kemarin.getDate() - 1);
  if (hari.toDateString() === new Date().toDateString()) return "Hari ini";
  if (hari.toDateString() === kemarin.toDateString()) return "Kemarin";
  return hari.toLocaleDateString("id-ID", { day: "numeric", month: "long", year: "numeric" });
}

function sekelompok(a, b) {
  return Boolean(a && b) && a.sender.id === b.sender.id
    && new Date(a.created_at).toDateString() === new Date(b.created_at).toDateString()
    && Math.abs(new Date(b.created_at) - new Date(a.created_at)) < JEDA_KELOMPOK;
}

function barisPesan(m, i, semua) {
  const sendiri = m.sender.id === pengguna().id;
  const awal = !sekelompok(semua[i - 1], m);
  const akhir = !sekelompok(m, semua[i + 1]);
  const hariBaru = !i
    || new Date(semua[i - 1].created_at).toDateString() !== new Date(m.created_at).toDateString();

  const pemisah = hariBaru ? `<div class="chat-hari"><span>${labelHari(m.created_at)}</span></div>` : "";
  const nama = awal && !sendiri
    ? `<div class="chat-nama">${esc(m.sender.name)} <span>${NAMA_ROLE[m.sender.role] || esc(m.sender.role)}</span></div>`
    : "";
  const avatar = sendiri ? ""
    : `<div class="chat-avatar role-${esc(m.sender.role)}" aria-hidden="true">${akhir ? esc(inisial(m.sender.name)) : ""}</div>`;

  return `${pemisah}<div class="chat-baris ${sendiri ? "me" : "them"}${awal ? " awal" : ""}${akhir ? " akhir" : ""}">
    ${avatar}
    <div class="chat-isi">
      ${nama}
      <div class="bubble ${sendiri ? "me" : "them"}" title="${esc(new Date(m.created_at).toLocaleString("id-ID"))}"><span class="teks">${esc(m.body)}</span><time class="jam" datetime="${esc(m.created_at)}">${jamPesan(m.created_at)}</time></div>
    </div>
  </div>`;
}

function gambarThread() {
  const wadah = document.getElementById("chat");
  if (!wadah) return;

  // Posisi gulir dijaga kalau pembaca sedang melihat pesan lama
  const diBawah = wadah.scrollHeight - wadah.scrollTop - wadah.clientHeight < 60;
  const pertama = !wadah.dataset.siap;
  const posisi = wadah.scrollTop;
  const terakhir = detail.pesan[detail.pesan.length - 1];
  const barusanKirim = !pertama && terakhir && terakhir.sender.id === pengguna().id
    && String(terakhir.id) !== wadah.dataset.terakhir;

  wadah.innerHTML = detail.pesan.length
    ? detail.pesan.map(barisPesan).join("")
    : `<div class="chat-kosong"><i class="bi bi-chat-dots"></i>Belum ada pesan${
        detail.tiket.status === "Complete" ? "" : ". Tulis balasan pertama di bawah"}</div>`;
  wadah.dataset.siap = "1";
  wadah.dataset.terakhir = terakhir ? terakhir.id : "";
  wadah.scrollTop = pertama || diBawah || barusanKirim ? wadah.scrollHeight : posisi;

  // Form balasan ditutup kalau tiket sudah Complete
  const form = document.getElementById("formBalasan");
  const catatan = document.getElementById("catatanSelesai");
  const selesai = detail.tiket.status === "Complete";
  form.classList.toggle("d-none", selesai);
  catatan.classList.toggle("d-none", !selesai);
}

function gambarLampiran() {
  const wadah = document.getElementById("daftarLampiran");
  if (!wadah) return;

  if (!detail.lampiran.length) {
    wadah.innerHTML = '<div class="small text-muted">Belum ada. Gambar atau PDF, maksimal 5 MB.</div>';
    return;
  }

  wadah.innerHTML = detail.lampiran.map(a => {
    const gambar = a.mime.startsWith("image/");
    const isi = gambar
      ? `<a href="${a.url}" target="_blank" rel="noopener" class="lampiran-gambar">
           <img src="${a.url}" alt="${esc(a.nama_asli)}" loading="lazy">
         </a>`
      : `<a href="${a.url}" target="_blank" rel="noopener" class="lampiran-ikon">
           <i class="bi bi-file-earmark-pdf"></i>
         </a>`;
    return `<div class="lampiran-kartu">
      ${isi}
      <div class="lampiran-meta">
        <a href="${a.url}" target="_blank" rel="noopener" class="text-truncate d-block small fw-semibold">${esc(a.nama_asli)}</a>
        <span class="text-muted" style="font-family:var(--mono);font-size:.68rem">
          ${a.ukuran_kb} KB &middot; ${esc(a.pengunggah)} &middot; ${waktuRelatif(a.created_at)}
        </span>
      </div>
      ${bolehHapusLampiran(a)
        ? `<button class="btn btn-light btn-sm" data-hapus-lampiran="${a.id}" title="Hapus lampiran"><i class="bi bi-x-lg"></i></button>`
        : ""}
    </div>`;
  }).join("");

  wadah.querySelectorAll("[data-hapus-lampiran]").forEach(tombol => {
    tombol.addEventListener("click", () => hapusLampiran(tombol.dataset.hapusLampiran));
  });
}

function bolehHapusLampiran(a) {
  const user = pengguna();
  if (pengelola()) return detail.tiket.status !== "Complete";
  return a.pengunggah === user.name && detail.tiket.status !== "Complete";
}

async function unggahLampiran(e) {
  e.preventDefault();
  const input = document.getElementById("berkasLampiran");
  if (!input || !input.files.length) {
    tampilAlertDetail("Pilih file dulu.");
    return;
  }

  const berkas = input.files[0];
  const batas = 5 * 1024 * 1024;
  if (berkas.size > batas) {
    tampilAlertDetail("Ukuran file maksimal 5 MB.");
    return;
  }

  const form = new FormData();
  form.append("file", berkas);

  const tombol = document.getElementById("tombolUnggah");
  tombol.disabled = true;
  try {
    const res = await fetch(`/api/tickets/${ID_TIKET}/attachments`, {
      method: "POST", body: form, credentials: "same-origin",
    });
    const data = await res.json();
    if (data.status === "success") {
      input.value = "";
      tampilAlertDetail(data.message, "ok");
      await muatDetail();
    } else {
      tampilAlertDetail(data.message || "Lampiran gagal diunggah.");
    }
  } catch (err) {
    tampilAlertDetail("Tidak bisa terhubung ke server.");
  } finally {
    tombol.disabled = false;
  }
}

async function hapusLampiran(id) {
  const setuju = await konfirmasi({
    judul: "Hapus lampiran?",
    pesan: "Lampiran ini akan dihapus dari tiket dan tidak bisa dikembalikan.",
    tombolOk: "Hapus",
  });
  if (!setuju) return;
  try {
    const res = await apiRequest(`/attachments/${id}`, "DELETE");
    if (res.status === "success") {
      tampilAlertDetail(res.message, "ok");
      await muatDetail();
    } else {
      tampilAlertDetail(res.message || "Lampiran gagal dihapus.");
    }
  } catch (err) {
    tampilAlertDetail("Tidak bisa terhubung ke server.");
  }
}

const IKON_EVENT = {
  tiket: "bi-ticket-perforated",
  status: "bi-arrow-repeat",
  assign: "bi-person-check",
  triase: "bi-speedometer2",
  lampiran: "bi-paperclip",
  pesan: "bi-chat-left-text",
};

const RIWAYAT_PER_HALAMAN = 5;
let riwayatTampil = RIWAYAT_PER_HALAMAN;  // bertambah saat tombol "sebelumnya" ditekan

function gambarRiwayat() {
  const wadah = document.getElementById("riwayatAktivitas");
  if (!wadah) return;

  if (!detail.event.length) {
    wadah.innerHTML = '<div class="small text-muted">Belum ada aktivitas tercatat</div>';
    return;
  }

  // API mengirim dari yang paling lama, di sini yang terbaru ditaruh di atas
  const terbaru = [...detail.event].reverse();
  const sisa = Math.max(terbaru.length - riwayatTampil, 0);
  const tombol = [
    sisa ? `<button type="button" class="btn btn-light btn-sm" data-riwayat="lagi">
        <i class="bi bi-chevron-down"></i> Lihat ${Math.min(sisa, RIWAYAT_PER_HALAMAN)} sebelumnya</button>` : "",
    riwayatTampil > RIWAYAT_PER_HALAMAN && terbaru.length > RIWAYAT_PER_HALAMAN
      ? `<button type="button" class="btn btn-light btn-sm" data-riwayat="ringkas">
        <i class="bi bi-chevron-up"></i> Tampilkan ${RIWAYAT_PER_HALAMAN} saja</button>` : "",
  ].join("");
  const kaki = terbaru.length > RIWAYAT_PER_HALAMAN
    ? `<div class="riwayat-kaki"><span class="small text-muted">Menampilkan ${terbaru.length - sisa} dari ${terbaru.length}</span>
        <div class="d-flex gap-2 flex-wrap">${tombol}</div></div>`
    : "";

  wadah.innerHTML = terbaru.slice(0, riwayatTampil).map(e => `
    <div class="riwayat-baris">
      <span class="riwayat-ikon"><i class="bi ${IKON_EVENT[e.kind] || "bi-dot"}"></i></span>
      <div class="flex-grow-1 min-w-0">
        <div class="small">${esc(e.detail)}</div>
        <div class="text-muted" style="font-family:var(--mono);font-size:.68rem">
          ${e.label} &middot; ${esc(e.pelaku)} &middot; ${waktuRelatif(e.created_at)}
        </div>
      </div>
    </div>`).join("") + kaki;
}

function gambarRating() {
  const kartu = document.getElementById("kartuRating");
  if (!kartu) return;

  const t = detail.tiket;
  const aku = pengguna();
  const pembuat = t.created_by === aku.id;
  const sudah = t.satisfaction != null;

  // Yang boleh melihat hasil: pembuat tiket dan staf
  if (!pembuat && !orangStaf()) {
    kartu.classList.add("d-none");
    return;
  }
  if (!sudah && !(pembuat && t.status === "Complete")) {
    kartu.classList.add("d-none");
    return;
  }

  kartu.classList.remove("d-none");
  const bintang = [1, 2, 3, 4, 5].map(n => {
    const aktif = sudah && n <= t.satisfaction;
    return pembuat && !sudah
      ? `<button class="bintang" data-nilai="${n}" title="${n} dari 5">★</button>`
      : `<span class="bintang ${aktif ? "aktif" : ""}">★</span>`;
  }).join("");

  const catatan = t.satisfaction_note
    ? `<div class="small text-muted mt-2">&ldquo;${esc(t.satisfaction_note)}&rdquo;</div>` : "";
  const judul = sudah
    ? `Penilaian pelapor: ${t.satisfaction}/5`
    : "Seberapa puas dengan penanganan tiket ini?";

  kartu.innerHTML = `
    <h2 class="h6 fw-bold mb-1">${judul}</h2>
    <div class="d-flex gap-1 mb-1">${bintang}</div>
    ${catatan}
    ${pembuat && !sudah ? `
      <textarea id="catatanRating" class="form-control form-control-sm mt-2" rows="2"
                maxlength="255" placeholder="Catatan (opsional)"></textarea>
      <button id="kirimRating" class="btn btn-tv btn-sm px-3 mt-2">Kirim penilaian</button>` : ""}`;

  if (pembuat && !sudah) {
    let dipilih = 0;
    kartu.querySelectorAll("[data-nilai]").forEach(b => {
      b.addEventListener("click", () => {
        dipilih = Number(b.dataset.nilai);
        kartu.querySelectorAll("[data-nilai]").forEach(x =>
          x.classList.toggle("aktif", Number(x.dataset.nilai) <= dipilih));
      });
    });
    kartu.querySelector("#kirimRating").addEventListener("click", () => kirimRating(dipilih));
  }
}

async function kirimRating(nilai) {
  if (!nilai) {
    tampilAlertDetail("Pilih jumlah bintang dulu.");
    return;
  }
  const catatan = document.getElementById("catatanRating")?.value.trim() || "";
  try {
    const res = await apiRequest(`/tickets/${ID_TIKET}/rating`, "POST",
                                 { satisfaction: nilai, note: catatan });
    if (res.status === "success") {
      detail.tiket = res.ticket;
      tampilAlertDetail(res.message, "ok");
      await muatDetail();
    } else {
      tampilAlertDetail(res.message || "Penilaian gagal disimpan.");
    }
  } catch (e) {
    tampilAlertDetail("Tidak bisa terhubung ke server.");
  }
}

function gambarDetail() {
  gambarKepala();
  gambarThread();
  gambarLampiran();
  gambarRiwayat();
  gambarRating();

  const hapus = document.getElementById("tombolHapus");
  if (hapus) hapus.classList.toggle("d-none", !pengelola());
}

async function muatDetail(ulang = false) {
  if (!ID_TIKET) {
    tampilGagal("Alamat halaman tidak memuat id tiket.");
    return;
  }
  try {
    const res = await apiRequest(`/tickets/${ID_TIKET}/messages`);
    if (res.status !== "success") {
      tampilGagal(res.message || "Tiket tidak ditemukan.");
      return;
    }

    // Periksa apakah isinya berubah sebelum render ulang, supaya halaman
    // tidak berkedip saat pemeriksaan otomatis berjalan
    const sidik = JSON.stringify([
      res.ticket.status, res.ticket.severity, res.ticket.is_triaged,
      res.ticket.satisfaction, res.ticket.assigned_to,
      res.messages.length, res.messages.length ? res.messages[res.messages.length - 1].id : 0,
    ]);
    if (ulang && sidik === capData) return;
    capData = sidik;

    detail.tiket = res.ticket;
    detail.pesan = res.messages;

    try {
      const lampiran = await apiRequest(`/tickets/${ID_TIKET}/attachments`);
      detail.lampiran = lampiran.status === "success" ? lampiran.attachments : [];
    } catch (e) {
      detail.lampiran = [];
    }

    try {
      const riwayat = await apiRequest(`/tickets/${ID_TIKET}/events`);
      detail.event = riwayat.status === "success" ? riwayat.events : [];
    } catch (e) {
      detail.event = [];
    }

    document.getElementById("isiTiket").classList.remove("d-none");
    gambarDetail();
  } catch (e) {
    tampilGagal(e.message || "Tidak bisa terhubung ke server.");
  }
}

function tampilGagal(pesan) {
  const kotak = document.getElementById("gagalTiket");
  if (kotak) {
    kotak.classList.remove("d-none");
    kotak.innerHTML = `<div class="empty">${esc(pesan)} <a href="tickets.html">Kembali ke daftar tiket</a></div>`;
  }
}

// ---------- aksi ----------

// Kotak balasan ikut meninggi sesuai isi, batasnya diatur max-height di CSS
function aturTinggiBalasan() {
  const input = document.getElementById("balasan");
  if (!input) return;
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight}px`;
}

async function kirimBalasan(e) {
  e.preventDefault();
  const input = document.getElementById("balasan");
  const teks = input.value.trim();
  if (!teks) return;

  const tombol = e.target.querySelector("[type=submit]");
  if (tombol.disabled) return;  // cegah kirim ganda saat Enter ditekan berulang
  tombol.disabled = true;
  try {
    const res = await apiRequest(`/tickets/${ID_TIKET}/messages`, "POST", { body: teks });
    if (res.status === "success") {
      input.value = "";
      aturTinggiBalasan();
      tampilAlertDetail("");
      await muatDetail();
    } else {
      tampilAlertDetail(res.message || "Pesan gagal dikirim.");
    }
  } catch (err) {
    tampilAlertDetail("Tidak bisa terhubung ke server.");
  } finally {
    tombol.disabled = false;
  }
}

async function ubahStatus(tujuan) {
  const tombol = document.querySelectorAll("#tombolStatus button");
  tombol.forEach(b => (b.disabled = true));
  try {
    const res = await apiRequest(`/tickets/${ID_TIKET}/status`, "PATCH", { status: tujuan });
    if (res.status === "success") {
      detail.tiket = res.ticket;
      tampilAlertDetail(res.message, "ok");
      await muatDetail();
    } else {
      tampilAlertDetail(res.message || "Status gagal diubah.");
    }
  } catch (err) {
    tampilAlertDetail("Tidak bisa terhubung ke server.");
  } finally {
    tombol.forEach(b => (b.disabled = false));
  }
}

async function assignAgent(agentId) {
  const pilih = document.getElementById("pilihAgent");
  pilih.disabled = true;
  try {
    const res = await apiRequest(`/tickets/${ID_TIKET}/assign`, "PATCH", {
      agent_id: agentId ? Number(agentId) : null,
    });
    if (res.status === "success") {
      detail.tiket = res.ticket;
      tampilAlertDetail(res.message, "ok");
      pilih.dataset.siap = "";
      await muatDetail();
    } else {
      tampilAlertDetail(res.message || "Agent gagal di-assign.");
    }
  } catch (err) {
    tampilAlertDetail("Tidak bisa terhubung ke server.");
  } finally {
    pilih.disabled = false;
  }
}

async function hapusTiket() {
  const setuju = await konfirmasi({
    judul: "Hapus tiket?",
    pesan: "Tiket ini beserta seluruh riwayat pesannya akan dihapus dan tidak bisa dikembalikan.",
    tombolOk: "Hapus tiket",
  });
  if (!setuju) return;
  try {
    const res = await apiRequest(`/tickets/${ID_TIKET}`, "DELETE");
    if (res.status === "success") location.href = "tickets.html";
    else tampilAlertDetail(res.message || "Tiket gagal dihapus.");
  } catch (err) {
    tampilAlertDetail("Tidak bisa terhubung ke server.");
  }
}

// ---------- pasang event ----------

document.getElementById("tombolStatus")?.addEventListener("click", e => {
  const tombol = e.target.closest("[data-status]");
  if (tombol) ubahStatus(tombol.dataset.status);
});

document.getElementById("tombolSeverity")?.addEventListener("click", e => {
  const tombol = e.target.closest("[data-severity]");
  if (tombol) nilaiSeverity(tombol.dataset.severity);
});

document.getElementById("formBalasan")?.addEventListener("submit", kirimBalasan);

document.getElementById("balasan")?.addEventListener("input", aturTinggiBalasan);

// Enter mengirim, Shift+Enter baris baru. Di layar sentuh Enter tetap baris baru.
document.getElementById("balasan")?.addEventListener("keydown", e => {
  if (e.key !== "Enter" || e.shiftKey || e.isComposing) return;
  if (matchMedia("(pointer: coarse)").matches) return;
  e.preventDefault();
  e.target.form.requestSubmit();
});

document.getElementById("riwayatAktivitas")?.addEventListener("click", e => {
  const tombol = e.target.closest("[data-riwayat]");
  if (!tombol) return;
  riwayatTampil = tombol.dataset.riwayat === "lagi"
    ? riwayatTampil + RIWAYAT_PER_HALAMAN : RIWAYAT_PER_HALAMAN;
  gambarRiwayat();
});

document.getElementById("formLampiran")?.addEventListener("submit", unggahLampiran);

// Tombol Tambah membuka pemilih file, lalu file langsung diunggah setelah dipilih
document.getElementById("tombolUnggah")?.addEventListener("click", () =>
  document.getElementById("berkasLampiran").click());

document.getElementById("berkasLampiran")?.addEventListener("change", e => {
  if (e.target.files.length) e.target.form.requestSubmit();
});

document.getElementById("pilihAgent")?.addEventListener("change", e => assignAgent(e.target.value));

document.getElementById("tombolHapus")?.addEventListener("click", hapusTiket);

// ---------- pemeriksaan berkala supaya pesan & status terasa langsung ----------
function mulaiSegar() {
  muatDetail();
  setInterval(() => {
    if (document.hidden) return;          // hemat kuota saat tab tidak dilihat
    muatDetail(true);
  }, JEDA_SEGAR);

  // saat tab kembali aktif, langsung periksa sekali
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) muatDetail(true);
  });
}

mulaiSegar();
