// Inisialisasi halaman: menghubungkan form dengan validasi dan AJAX (issue #11)

function showAlert(message, type = "err") {
  const box = document.getElementById("formAlert");
  if (box) box.innerHTML = message ? `<div class="alert-tv ${type}">${message}</div>` : "";
}

// Pesan hasil klik link konfirmasi email: ?verified=1 (berhasil) atau 0 (gagal)
const verifiedStatus = new URLSearchParams(location.search).get("verified");
if (verifiedStatus === "1") {
  showAlert("Email berhasil dikonfirmasi. Silakan masuk.", "ok");
} else if (verifiedStatus === "0") {
  showAlert("Link konfirmasi tidak valid atau sudah dipakai. Daftar ulang atau hubungi admin.");
} else if (new URLSearchParams(location.search).get("expired") === "1") {
  showAlert("Sesi kamu sudah berakhir. Silakan masuk lagi.");
}

// Tombol LIHAT untuk menampilkan password
document.querySelectorAll("[data-toggle-password]").forEach(btn => {
  btn.addEventListener("click", () => {
    const input = document.getElementById(btn.dataset.togglePassword);
    const hidden = input.type === "password";
    input.type = hidden ? "text" : "password";
    btn.textContent = hidden ? "TUTUP" : "LIHAT";
  });
});

// Hapus tanda merah saat user mulai mengetik ulang
document.querySelectorAll("form [name]").forEach(input => {
  input.addEventListener("input", () => input.classList.remove("is-invalid"));
});

async function submitForm(form, rulesName, path, onSuccess) {
  const data = formData(form);
  showAlert("");
  if (!showErrors(form, validate(RULES[rulesName], data))) return;

  const button = form.querySelector("[type=submit]");
  button.disabled = true;
  try {
    const res = await apiRequest(path, "POST", data);
    if (res.status === "success") onSuccess(res);
    else showAlert(res.message || "Permintaan gagal, coba lagi");
  } catch (e) {
    showAlert("Tidak bisa terhubung ke server. Coba lagi nanti.");
  } finally {
    button.disabled = false;
  }
}

const loginForm = document.getElementById("loginForm");
if (loginForm) {
  loginForm.addEventListener("submit", e => {
    e.preventDefault();
    submitForm(loginForm, "login", "/auth/login", res => {
      localStorage.setItem("tv_user", JSON.stringify(res.user));
      location.href = "dashboard.html";
    });
  });
}

const registerForm = document.getElementById("registerForm");
if (registerForm) {
  registerForm.addEventListener("submit", e => {
    e.preventDefault();
    submitForm(registerForm, "register", "/auth/register", () => {
      registerForm.reset();
      showAlert("Akun dibuat. Cek email kamu dan klik link konfirmasi untuk mengaktifkan akun.", "ok");
    });
  });
}
