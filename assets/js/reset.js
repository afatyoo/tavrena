// Halaman lupa password dan atur ulang password

function tampilAlert(pesan, jenis = "err") {
  const kotak = document.getElementById("formAlert");
  if (kotak) kotak.innerHTML = pesan ? `<div class="alert-tv ${jenis}">${pesan}</div>` : "";
}

// ---------- lupa-password.html: minta tautan ----------

const lupaForm = document.getElementById("lupaForm");
if (lupaForm) {
  lupaForm.addEventListener("submit", async e => {
    e.preventDefault();
    const data = formData(lupaForm);
    tampilAlert("");
    if (!showErrors(lupaForm, validate({ email: RULES.login.email }, data))) return;

    const tombol = lupaForm.querySelector("[type=submit]");
    tombol.disabled = true;
    try {
      const res = await apiRequest("/auth/forgot-password", "POST", data);
      if (res.status === "success") {
        lupaForm.classList.add("d-none");
        tampilAlert(
          "<strong>Cek email kamu.</strong><br>" + esc(res.message) +
          " Tautannya berlaku 60 menit dan hanya bisa dipakai sekali.", "ok");
      } else {
        tampilAlert(res.message || "Permintaan gagal, coba lagi.");
      }
    } catch (err) {
      tampilAlert("Tidak bisa terhubung ke server. Coba lagi nanti.");
    } finally {
      tombol.disabled = false;
    }
  });
}

// ---------- reset-password.html: atur password baru ----------

const resetForm = document.getElementById("resetForm");
if (resetForm) {
  const token = new URLSearchParams(location.search).get("token") || "";
  const kotak = document.getElementById("formAlert");

  if (!token) {
    kotak.innerHTML = '<div class="alert-tv err">Tautan tidak memuat token. ' +
      '<a href="lupa-password.html">Minta tautan baru</a>.</div>';
  } else {
    apiRequest(`/auth/reset-password/check?token=${encodeURIComponent(token)}`)
      .then(res => {
        if (res.status === "success") {
          resetForm.classList.remove("d-none");
        } else {
          kotak.innerHTML = `<div class="alert-tv err">${esc(res.message)}</div>`;
        }
      })
      .catch(() => {
        kotak.innerHTML = '<div class="alert-tv err">Tidak bisa memeriksa tautan. Coba muat ulang halaman.</div>';
      });
  }

  resetForm.addEventListener("submit", async e => {
    e.preventDefault();
    const data = formData(resetForm);
    kotak.innerHTML = "";
    resetForm.querySelectorAll(".form-control").forEach(el => el.classList.remove("is-invalid"));

    if (!isValidPassword(data.password)) {
      document.getElementById("password").classList.add("is-invalid");
      kotak.innerHTML = '<div class="alert-tv err">Minimal 8 karakter, ada huruf dan angka.</div>';
      return;
    }
    if (data.password !== data.ulangi) {
      document.getElementById("ulangi").classList.add("is-invalid");
      kotak.innerHTML = '<div class="alert-tv err">Ulangi password tidak sama.</div>';
      return;
    }

    const tombol = resetForm.querySelector("[type=submit]");
    tombol.disabled = true;
    try {
      const res = await apiRequest("/auth/reset-password", "POST", { ...data, token });
      if (res.status === "success") {
        resetForm.classList.add("d-none");
        kotak.innerHTML = `<div class="alert-tv ok">${esc(res.message)}</div>`;
        setTimeout(() => (location.href = "index.html"), 2500);
      } else {
        kotak.innerHTML = `<div class="alert-tv err">${esc(res.message)}</div>`;
      }
    } catch (err) {
      kotak.innerHTML = '<div class="alert-tv err">Tidak bisa terhubung ke server.</div>';
    } finally {
      tombol.disabled = false;
    }
  });
}
