// Halaman kelola user: daftar, tambah, ubah role/status, reset password

const LABEL_ROLE = {
  super_admin: "Super Admin",
  manager: "Manager",
  agent: "Agent",
  user: "User",
};

const daftarUser = { pengguna: [], total: 0 };

function penggunaAktif() {
  try {
    return JSON.parse(localStorage.getItem("tv_user")) || {};
  } catch (e) {
    return {};
  }
}

function superAdmin() {
  return penggunaAktif().role === "super_admin";
}

function tampilAlertUser(pesan, jenis = "err") {
  const kotak = document.getElementById("alertUser");
  if (kotak) kotak.innerHTML = pesan ? `<div class="alert-tv ${jenis}">${esc(pesan)}</div>` : "";
}

function badgeRole(role) {
  return `<span class="rl rl-${esc(role)}">${esc(LABEL_ROLE[role] || role)}</span>`;
}

function badgeStatus(aktif) {
  return aktif
    ? '<span class="st st-Complete">Aktif</span>'
    : '<span class="st st-Pending" style="background:#EDEDE6;color:var(--mute)">Nonaktif</span>';
}

function tombolAksi(u) {
  if (!superAdmin()) return '<span class="small text-muted">hanya lihat</span>';
  return `<div class="d-flex gap-1 justify-content-end">
    <button class="btn btn-light btn-sm" data-ubah="${u.id}" title="Ubah user"><i class="bi bi-pencil"></i></button>
    <button class="btn btn-light btn-sm" data-reset="${u.id}" title="Reset password"><i class="bi bi-key"></i></button>
    ${u.id === penggunaAktif().id ? "" :
      `<button class="btn btn-light btn-sm text-danger" data-hapus="${u.id}" title="Hapus user"><i class="bi bi-trash"></i></button>`}
  </div>`;
}

function gambarTabel(daftar) {
  const tabel = document.getElementById("tabelUser");
  if (!tabel) return;
  if (!daftar.length) {
    tabel.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-4">Tidak ada user yang cocok</td></tr>';
    return;
  }
  tabel.innerHTML = daftar.map(u => `<tr>
    <td>
      <div class="fw-semibold">${esc(u.name)}</div>
      <div class="small text-muted">${esc(u.email)}</div>
    </td>
    <td>${badgeRole(u.role)}</td>
    <td>${badgeStatus(u.is_active)}</td>
    <td class="small d-none d-md-table-cell">${u.tiket_dibuat} dibuat</td>
    <td class="small d-none d-md-table-cell">${u.tiket_ditangani} berjalan</td>
    <td>${tombolAksi(u)}</td>
  </tr>`).join("");
}

function gambarRingkasan(daftar) {
  const isi = (id, nilai) => {
    const el = document.getElementById(id);
    if (el) el.textContent = nilai;
  };
  isi("statTotal", daftar.length);
  isi("statAktif", daftar.filter(u => u.is_active).length);
  isi("statNonaktif", daftar.filter(u => !u.is_active).length);
  isi("statAgent", daftar.filter(u => u.role === "agent").length);
  const info = document.getElementById("infoJumlah");
  if (info) info.textContent = daftar.length ? `Menampilkan ${daftar.length} user` : "";
}

function parameterUser() {
  const p = new URLSearchParams();
  const role = document.getElementById("filterRole")?.value;
  const aktif = document.getElementById("filterStatus")?.value;
  const q = document.getElementById("cari")?.value.trim();
  if (role) p.set("role", role);
  if (aktif !== "") p.set("active", aktif);
  if (q) p.set("q", q);
  const s = p.toString();
  return s ? `?${s}` : "";
}

async function muatUser() {
  try {
    const res = await apiRequest(`/users${parameterUser()}`);
    if (res.status !== "success") {
      tampilAlertUser(res.message || "Gagal memuat daftar user.");
      return;
    }
    daftarUser.pengguna = res.users;
    daftarUser.total = res.total;
    gambarTabel(res.users);
    gambarRingkasan(res.users);
  } catch (e) {
    tampilAlertUser(e.message || "Tidak bisa terhubung ke server.");
  }
}

function cariUser(id) {
  return daftarUser.pengguna.find(u => u.id === Number(id));
}

// ---------- tambah user ----------

async function simpanUserBaru(form) {
  const data = formData(form);
  if (!showErrors(form, validate(RULES.manajemenUser, data))) return;

  const tombol = form.querySelector("[type=submit]");
  tombol.disabled = true;
  try {
    const res = await apiRequest("/users", "POST", {
      name: data.name, email: data.email, password: data.password, role: data.role,
    });
    if (res.status === "success") {
      form.reset();
      bootstrap.Modal.getInstance(document.getElementById("modalUser"))?.hide();
      tampilAlertUser(res.message, "ok");
      muatUser();
    } else {
      tampilAlertUser(res.message || "User gagal dibuat.");
    }
  } catch (e) {
    tampilAlertUser("Tidak bisa terhubung ke server.");
  } finally {
    tombol.disabled = false;
  }
}

// ---------- ubah user ----------

function bukaUbah(id) {
  const u = cariUser(id);
  if (!u) return;
  document.getElementById("ubahId").value = u.id;
  document.getElementById("ubahNama").value = u.name;
  document.getElementById("ubahRole").value = u.role;
  document.getElementById("ubahAktif").value = u.is_active ? "1" : "0";
  document.getElementById("judulModalUbah").textContent = `Ubah ${u.name}`;
  document.getElementById("alertUbah").innerHTML = "";
  bootstrap.Modal.getOrCreateInstance(document.getElementById("modalUbah")).show();
}

async function simpanPerubahan(form) {
  const id = document.getElementById("ubahId").value;
  const body = {
    name: form.name.value.trim(),
    role: form.role.value,
    is_active: form.is_active.value === "1",
  };
  const tombol = form.querySelector("[type=submit]");
  tombol.disabled = true;
  try {
    const res = await apiRequest(`/users/${id}`, "PATCH", body);
    if (res.status === "success") {
      bootstrap.Modal.getInstance(document.getElementById("modalUbah"))?.hide();
      tampilAlertUser(res.message, "ok");
      muatUser();
    } else {
      document.getElementById("alertUbah").innerHTML =
        `<div class="alert-tv err">${esc(res.message || "Gagal menyimpan.")}</div>`;
    }
  } catch (e) {
    document.getElementById("alertUbah").innerHTML =
      '<div class="alert-tv err">Tidak bisa terhubung ke server.</div>';
  } finally {
    tombol.disabled = false;
  }
}

// ---------- reset password ----------

function bukaReset(id) {
  const u = cariUser(id);
  if (!u) return;
  document.getElementById("formReset").reset();
  document.getElementById("formReset").dataset.id = u.id;
  document.getElementById("judulModalReset").textContent = `Reset password ${u.name}`;
  document.getElementById("alertReset").innerHTML = "";
  bootstrap.Modal.getOrCreateInstance(document.getElementById("modalReset")).show();
}

async function simpanReset(form) {
  const id = form.dataset.id;
  const password = document.getElementById("passwordBaru").value;
  const kotak = document.getElementById("alertReset");

  if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) {
    document.getElementById("passwordBaru").classList.add("is-invalid");
    kotak.innerHTML = '<div class="alert-tv err">Minimal 8 karakter, ada huruf dan angka.</div>';
    return;
  }
  document.getElementById("passwordBaru").classList.remove("is-invalid");

  try {
    const res = await apiRequest(`/users/${id}/reset-password`, "POST", { password });
    if (res.status === "success") {
      bootstrap.Modal.getInstance(document.getElementById("modalReset"))?.hide();
      tampilAlertUser(res.message, "ok");
      muatUser();
    } else {
      kotak.innerHTML = `<div class="alert-tv err">${esc(res.message || "Gagal mengganti password.")}</div>`;
    }
  } catch (e) {
    kotak.innerHTML = '<div class="alert-tv err">Tidak bisa terhubung ke server.</div>';
  }
}

// ---------- hapus ----------

async function hapusUser(id) {
  const u = cariUser(id);
  if (!u) return;
  const setuju = await konfirmasi({
    judul: "Hapus user?",
    pesan: `Hapus ${u.name}? Kalau user ini punya tiket, lebih aman dinonaktifkan saja.`,
    tombolOk: "Hapus",
  });
  if (!setuju) return;
  try {
    const res = await apiRequest(`/users/${id}`, "DELETE");
    if (res.status === "success") {
      tampilAlertUser(res.message, "ok");
      muatUser();
    } else {
      tampilAlertUser(res.message || "User gagal dihapus.");
    }
  } catch (e) {
    tampilAlertUser("Tidak bisa terhubung ke server.");
  }
}

// ---------- pasang event ----------

function siapkanHalamanUser() {
  if (superAdmin()) {
    document.getElementById("tombolTambah")?.classList.remove("d-none");
  } else {
    document.getElementById("judulHalaman").textContent = "Tim Agent";
    document.getElementById("keteranganHalaman").textContent = "Beban tiket Open tiap agent";
    const tambah = document.getElementById("tombolTambah");
    if (tambah) tambah.classList.add("d-none");
  }

  document.getElementById("tabelUser")?.addEventListener("click", e => {
    const ubah = e.target.closest("[data-ubah]");
    const reset = e.target.closest("[data-reset]");
    const hapus = e.target.closest("[data-hapus]");
    if (ubah) bukaUbah(ubah.dataset.ubah);
    else if (reset) bukaReset(reset.dataset.reset);
    else if (hapus) hapusUser(hapus.dataset.hapus);
  });

  let jeda;
  document.getElementById("cari")?.addEventListener("input", () => {
    clearTimeout(jeda);
    jeda = setTimeout(muatUser, 300);
  });

  document.getElementById("filterRole")?.addEventListener("change", muatUser);
  document.getElementById("filterStatus")?.addEventListener("change", muatUser);

  document.getElementById("formUser")?.addEventListener("submit", e => {
    e.preventDefault();
    simpanUserBaru(e.target);
  });

  document.getElementById("formUbah")?.addEventListener("submit", e => {
    e.preventDefault();
    simpanPerubahan(e.target);
  });

  document.getElementById("tombolReset")?.addEventListener("click", () => {
    const id = document.getElementById("ubahId").value;
    bootstrap.Modal.getInstance(document.getElementById("modalUbah"))?.hide();
    bukaReset(id);
  });

  document.getElementById("formReset")?.addEventListener("submit", e => {
    e.preventDefault();
    simpanReset(e.target);
  });

  muatUser();
}

siapkanHalamanUser();
