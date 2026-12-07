// Dialog konfirmasi bertema Tavrena, pengganti confirm() bawaan browser
// supaya tampilannya satu gaya dengan halaman lain.
//
// Pemakaian:
//   if (!(await konfirmasi({ judul: "Hapus user?", pesan: "...", tombolOk: "Hapus" }))) return;

let modalKonfirmasi = null;

function siapkanDialogKonfirmasi() {
  if (document.getElementById("dialogKonfirmasi")) return;

  const wadah = document.createElement("div");
  wadah.className = "modal fade";
  wadah.id = "dialogKonfirmasi";
  wadah.tabIndex = -1;
  wadah.setAttribute("aria-hidden", "true");
  wadah.setAttribute("aria-labelledby", "judulKonfirmasi");
  wadah.innerHTML = `
    <div class="modal-dialog modal-dialog-centered">
      <div class="modal-content p-2">
        <div class="modal-header border-0">
          <h5 class="fw-bold mb-0" id="judulKonfirmasi">Konfirmasi</h5>
          <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Tutup"></button>
        </div>
        <div class="modal-body">
          <p class="mb-0" id="pesanKonfirmasi"></p>
        </div>
        <div class="modal-footer border-0 gap-2">
          <button type="button" class="btn btn-light py-2 px-3" data-konfirmasi="batal">Batal</button>
          <button type="button" class="btn btn-tv py-2 px-3 flex-grow-1" data-konfirmasi="ok">Ya</button>
        </div>
      </div>
    </div>`;
  document.body.appendChild(wadah);
}

function konfirmasi({ judul = "Konfirmasi", pesan = "", tombolOk = "Ya", tombolBatal = "Batal" } = {}) {
  siapkanDialogKonfirmasi();

  const el = document.getElementById("dialogKonfirmasi");
  document.getElementById("judulKonfirmasi").textContent = judul;
  document.getElementById("pesanKonfirmasi").textContent = pesan;

  const ok = el.querySelector('[data-konfirmasi="ok"]');
  const batal = el.querySelector('[data-konfirmasi="batal"]');
  ok.textContent = tombolOk;
  batal.textContent = tombolBatal;

  modalKonfirmasi = bootstrap.Modal.getOrCreateInstance(el);

  return new Promise(resolve => {
    let jawab = false;

    const klikOk = () => { jawab = true; modalKonfirmasi.hide(); };
    const klikBatal = () => { jawab = false; modalKonfirmasi.hide(); };

    ok.addEventListener("click", klikOk, { once: true });
    batal.addEventListener("click", klikBatal, { once: true });

    // Ditutup lewat tombol X, Escape, atau klik latar dihitung sebagai batal
    el.addEventListener("hidden.bs.modal", () => resolve(jawab), { once: true });

    modalKonfirmasi.show();
  });
}
