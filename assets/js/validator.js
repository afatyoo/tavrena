// Validasi input form (issue #11)
// Aturan dipakai di browser sebelum data dikirim lewat AJAX. Backend tetap memeriksa ulang.

const SEVERITIES = ["High", "Medium", "Low"];

function isRequired(value) {
  return typeof value === "string" && value.trim().length > 0;
}

function isValidEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim());
}

function isValidPassword(pw) {
  // minimal 8 karakter, ada huruf dan angka
  return typeof pw === "string" && pw.length >= 8 && /[A-Za-z]/.test(pw) && /\d/.test(pw);
}

function isValidSeverity(value) {
  return SEVERITIES.includes(value);
}

// Aturan per form: nama field -> daftar [fungsi cek, pesan error]
const RULES = {
  login: {
    email:    [[isRequired, "Email wajib diisi"], [isValidEmail, "Format email tidak valid"]],
    password: [[isRequired, "Password wajib diisi"]]
  },
  register: {
    name:     [[isRequired, "Nama wajib diisi"], [v => v.trim().length >= 3, "Nama minimal 3 karakter"]],
    email:    [[isRequired, "Email wajib diisi"], [isValidEmail, "Format email tidak valid"]],
    password: [[isRequired, "Password wajib diisi"], [isValidPassword, "Minimal 8 karakter, ada huruf dan angka"]],
    confirm:  [[isRequired, "Ulangi password"], [(v, data) => v === data.password, "Password tidak sama"]]
  },
  // form tambah user di halaman kelola user (tanpa kolom ulangi password)
  manajemenUser: {
    name:     [[isRequired, "Nama wajib diisi"], [v => v.trim().length >= 3, "Nama minimal 3 karakter"]],
    email:    [[isRequired, "Email wajib diisi"], [isValidEmail, "Format email tidak valid"]],
    password: [[isRequired, "Password wajib diisi"], [isValidPassword, "Minimal 8 karakter, ada huruf dan angka"]],
    role:     [[v => ["super_admin", "manager", "agent", "user"].includes(v), "Pilih role yang benar"]]
  },
  // Severity tidak lagi dipilih user: user hanya memberi tingkat gangguan
  // sebagai konteks, agent atau manager yang menetapkan severity final.
  ticket: {
    title:       [[isRequired, "Judul wajib diisi"], [v => v.trim().length <= 200, "Judul maksimal 200 karakter"]],
    description: [[isRequired, "Deskripsi wajib diisi"], [v => v.trim().length >= 10, "Deskripsi minimal 10 karakter"]],
    impact:      [[v => !v || isValidSeverity(v), "Tingkat gangguan tidak dikenal"]]
  }
};

// Cek semua field. Hasil: objek { namaField: pesanError } untuk field yang salah.
function validate(rules, data) {
  const errors = {};
  for (const field in rules) {
    const value = data[field] ?? "";
    for (const [check, message] of rules[field]) {
      if (!check(value, data)) {
        errors[field] = message;
        break; // cukup tampilkan error pertama per field
      }
    }
  }
  return errors;
}

// Tampilkan atau hapus tanda merah dan pesan di bawah input
function showErrors(form, errors) {
  form.querySelectorAll("[name]").forEach(input => {
    const message = errors[input.name];
    const feedback = input.closest(".mb-3, .mb-4")?.querySelector(".invalid-feedback");
    input.classList.toggle("is-invalid", Boolean(message));
    if (feedback) feedback.textContent = message || "";
  });
  const first = form.querySelector(".is-invalid");
  if (first) first.focus();
  return Object.keys(errors).length === 0;
}

function formData(form) {
  return Object.fromEntries(new FormData(form).entries());
}
