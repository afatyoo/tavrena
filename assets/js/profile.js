// Halaman profil: data akun, ubah nama, dan ganti password sendiri

const LABEL_ROLE = {
  super_admin: "Super Admin",
  manager: "Manager",
  agent: "Agent",
  user: "User",
};

function penggunaLokal() {
  try {
    return JSON.parse(localStorage.getItem("tv_user")) || {};
  } catch (e) {
    return {};
  }
}

function simpanPenggunaLokal(user) {
  const lama = penggunaLokal();
  localStorage.setItem("tv_user", JSON.stringify({ ...lama, ...user }));
}

function tampilAlert(kotakId, pesan, jenis = "err") {
  const kotak = document.getElementById(kotakId);
  if (kotak) kotak.innerHTML = pesan ? `<div class="alert-tv ${jenis}">${esc(pesan)}</div>` : "";
}

function isiRingkasan(u) {
  const isi = (id, nilai) => {
    const el = document.getElementById(id);
    if (el) el.textContent = nilai;
  };
  isi("statDibuat", u.tiket_dibuat);
  isi("statDitangani", u.tiket_ditangani);
  isi("statPesan", u.jumlah_pesan);
  isi("statSejak", new Date(u.created_at).toLocaleDateString("id-ID", { month: "short", year: "numeric" }));
}

function isiDataAkun(u) {
  document.getElementById("avatarProfil").textContent = inisial(u.name);
  document.getElementById("namaTampil").textContent = u.name;
  document.getElementById("emailTampil").textContent = u.email;
  document.getElementById("badgeProfil").innerHTML = `
    <span class="rl rl-${esc(u.role)}">${esc(LABEL_ROLE[u.role] || u.role)}</span>
    ${u.is_verified ? '<span class="st st-Complete">Terverifikasi</span>' : '<span class="st st-Pending">Belum verifikasi</span>'}`;
  document.getElementById("nama").value = u.name;
  document.getElementById("email").value = u.email;
  isiRingkasan(u);
}

async function muatProfil() {
  try {
    const res = await apiRequest("/profile");
    if (res.status !== "success") {
      tampilAlert("alertProfil", res.message || "Gagal memuat profil.");
      return;
    }
    isiDataAkun(res.user);
  } catch (e) {
    tampilAlert("alertProfil", e.message || "Tidak bisa terhubung ke server.");
  }
}

async function simpanNama(form) {
  const nama = document.getElementById("nama").value.trim();
  const kotak = document.getElementById("alertProfil");
  document.getElementById("nama").classList.remove("is-invalid");

  if (nama.length < 3) {
    document.getElementById("nama").classList.add("is-invalid");
    kotak.innerHTML = '<div class="alert-tv err">Nama minimal 3 karakter.</div>';
    return;
  }

  const tombol = form.querySelector("[type=submit]");
  tombol.disabled = true;
  try {
    const res = await apiRequest("/profile", "PATCH", { name: nama });
    if (res.status === "success") {
      simpanPenggunaLokal({ name: res.user.name });
      isiDataAkun(res.user);
      tampilAlert("alertProfil", res.message, "ok");
      // Nama di sapaan sidebar ikut diperbarui tanpa perlu muat ulang halaman
      if (typeof buildLayout === "function") buildLayout();
    } else {
      kotak.innerHTML = `<div class="alert-tv err">${esc(res.message || "Gagal menyimpan.")}</div>`;
    }
  } catch (e) {
    kotak.innerHTML = '<div class="alert-tv err">Tidak bisa terhubung ke server.</div>';
  } finally {
    tombol.disabled = false;
  }
}

async function simpanPassword(form) {
  const data = formData(form);
  const kotak = document.getElementById("alertPassword");
  form.querySelectorAll(".form-control").forEach(el => el.classList.remove("is-invalid"));

  if (!data.password_lama) {
    document.getElementById("passwordLama").classList.add("is-invalid");
    kotak.innerHTML = '<div class="alert-tv err">Password sekarang wajib diisi.</div>';
    return;
  }
  if (!isValidPassword(data.password_baru)) {
    document.getElementById("passwordBaru").classList.add("is-invalid");
    kotak.innerHTML = '<div class="alert-tv err">Password baru minimal 8 karakter, ada huruf dan angka.</div>';
    return;
  }
  if (data.password_baru !== data.ulangi) {
    document.getElementById("ulangi").classList.add("is-invalid");
    kotak.innerHTML = '<div class="alert-tv err">Ulangi password tidak sama.</div>';
    return;
  }

  const tombol = form.querySelector("[type=submit]");
  tombol.disabled = true;
  try {
    const res = await apiRequest("/profile/password", "POST", data);
    if (res.status === "success") {
      form.reset();
      tampilAlert("alertPassword", res.message, "ok");
    } else {
      kotak.innerHTML = `<div class="alert-tv err">${esc(res.message || "Password gagal diganti.")}</div>`;
    }
  } catch (e) {
    kotak.innerHTML = '<div class="alert-tv err">Tidak bisa terhubung ke server.</div>';
  } finally {
    tombol.disabled = false;
  }
}

document.getElementById("formProfil")?.addEventListener("submit", e => {
  e.preventDefault();
  simpanNama(e.target);
});

document.getElementById("formPassword")?.addEventListener("submit", e => {
  e.preventDefault();
  simpanPassword(e.target);
});

document.querySelectorAll("[data-toggle-password]").forEach(btn => {
  btn.addEventListener("click", () => {
    const input = document.getElementById(btn.dataset.togglePassword);
    const tersembunyi = input.type === "password";
    input.type = tersembunyi ? "text" : "password";
    btn.textContent = tersembunyi ? "TUTUP" : "LIHAT";
  });
});

muatProfil();
