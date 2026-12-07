// Halaman detail tiket: thread pesan, balasan, ubah status, assign (issue #17)

const TRANSISI_STATUS = {
  Open: ["Pending", "Complete"],
  Pending: ["Open", "Complete"],
  Complete: ["Open"],
};

const ID_TIKET = new URLSearchParams(location.search).get("id");
const detail = { tiket: null, pesan: [], memuat: false };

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

function tampilAlertDetail(pesan, jenis = "err") {
  const kotak = document.getElementById("alertDetail");
  if (kotak) kotak.innerHTML = pesan ? `<div class="alert-tv ${jenis}">${esc(pesan)}</div>` : "";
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

  const agent = t.agent ? esc(t.agent.name) : "belum di-assign";
  document.getElementById("infoAgent").innerHTML =
    `<i class="bi bi-person-badge"></i> Ditangani: ${agent}`;

  const bagianTriase = [];
  if (t.impact) bagianTriase.push(`Gangguan dilaporkan: ${esc(labelImpact(t.impact))}`);
  if (t.is_triaged) {
    bagianTriase.push(`Dinilai ${esc(t.triager ? t.triager.name : "agent")}`);
  } else {
    bagianTriase.push("Severity belum dinilai");
  }
  document.getElementById("infoTriase").textContent = bagianTriase.join(" · ");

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

function gambarThread() {
  const wadah = document.getElementById("chat");
  if (!wadah) return;
  const aku = pengguna().id;

  if (!detail.pesan.length) {
    wadah.innerHTML = '<div class="empty">Belum ada pesan. Tulis balasan pertama di bawah.</div>';
  } else {
    wadah.innerHTML = detail.pesan.map(m => {
      const sendiri = m.sender.id === aku;
      return `<div class="bubble ${sendiri ? "me" : "them"}">
        ${esc(m.body)}
        <div class="meta">${esc(m.sender.name)} &middot; ${m.sender.role} &middot; ${waktuRelatif(m.created_at)}</div>
      </div>`;
    }).join("");
  }
  wadah.scrollTop = wadah.scrollHeight;

  // Form balasan ditutup kalau tiket sudah Complete
  const form = document.getElementById("formBalasan");
  const catatan = document.getElementById("catatanSelesai");
  const selesai = detail.tiket.status === "Complete";
  form.classList.toggle("d-none", selesai);
  catatan.classList.toggle("d-none", !selesai);
}

function gambarDetail() {
  gambarKepala();
  gambarThread();

  const hapus = document.getElementById("tombolHapus");
  if (hapus) hapus.classList.toggle("d-none", !pengelola());
}

async function muatDetail() {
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
    detail.tiket = res.ticket;
    detail.pesan = res.messages;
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

async function kirimBalasan(e) {
  e.preventDefault();
  const input = document.getElementById("balasan");
  const teks = input.value.trim();
  if (!teks) return;

  const tombol = e.target.querySelector("[type=submit]");
  tombol.disabled = true;
  try {
    const res = await apiRequest(`/tickets/${ID_TIKET}/messages`, "POST", { body: teks });
    if (res.status === "success") {
      input.value = "";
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

document.getElementById("pilihAgent")?.addEventListener("change", e => assignAgent(e.target.value));

document.getElementById("tombolHapus")?.addEventListener("click", hapusTiket);

muatDetail();
