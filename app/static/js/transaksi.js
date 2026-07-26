// ==========================================
// Nama File: transaksi.js
// Deskripsi: JS khusus halaman transaksi
// Penulis:   Fawwaz Yaqzhan
// Tanggal:   06-05-2026
// Catatan:
//   - Mengatur interaksi user di halaman transaksi
// ==========================================

document.addEventListener("DOMContentLoaded", function () {
  /* =========================================
       Logika Modal Pop-up (Reusable)
    ========================================= */
  function setupModal(buttonId, modalId) {
    const btn = document.getElementById(buttonId);
    const modal = document.getElementById(modalId);

    if (btn && modal) {
      const closeBtn = modal.querySelector(".close-btn");

      btn.addEventListener("click", function () {
        modal.classList.add("show");
      });

      if (closeBtn) {
        closeBtn.addEventListener("click", function () {
          modal.classList.remove("show");
        });
      }

      window.addEventListener("click", function (event) {
        if (event.target === modal) {
          modal.classList.remove("show");
        }
      });
    }
  }

  setupModal("btn-tambah-transaksi", "modal-transaksi");

  /* =========================================
     Logika Duplikat Transaksi (Copy)
   ========================================= */
  window.duplikatTransaksi = function duplikatTransaksi(
    accountId,
    categoryId,
    subcategoryId,
    amount,
    note,
  ) {
    document.getElementById("account_id").value = accountId;
    document.getElementById("kategori").value = categoryId;

    const event = new Event("change");
    document.getElementById("kategori").dispatchEvent(event);

    // Beri jeda 300 milidetik agar opsi sub-kategori sempat ter-render
    setTimeout(() => {
      document.getElementById("subcategory_id").value = subcategoryId;
    }, 300);

    document.getElementById("amount").value = amount;
    document.getElementById("note").value = note;

    const hariIni = new Date().toISOString().split("T")[0];
    document.getElementById("date").value = hariIni;

    document.getElementById("modal-transaksi").classList.add("show");
  };

  /* =========================================
     Logika Dropdown Menu (Chaining Kategori)
   ========================================= */
  function setupKategoriChaining(kategoriSelectId, subkategoriSelectId) {
    const kategoriSelect = document.getElementById(kategoriSelectId);
    const subkategoriSelect = document.getElementById(subkategoriSelectId);
    if (!kategoriSelect || !subkategoriSelect) return;
    const subOptions = subkategoriSelect.querySelectorAll(".sub-option");

    kategoriSelect.addEventListener("change", function () {
      const selectedCategoryId = this.value;
      subkategoriSelect.value = "";
      subOptions.forEach(function (opt) {
        if (opt.getAttribute("data-category") === selectedCategoryId) {
          opt.style.display = "block";
        } else {
          opt.style.display = "none";
        }
      });
    });
  }

  setupKategoriChaining("kategori", "subcategory_id");
  setupKategoriChaining("edit_kategori", "edit_subcategory_id");

  /* =========================================
      Logika Buka Modal Edit secara Dinamis
    ========================================= */
  window.bukaModalEdit = function bukaModalEdit(
    id,
    accountId,
    categoryId,
    subcategoryId,
    amount,
    date,
    note
  ) {
    const form = document.getElementById("form-edit-transaksi");
    form.action = `/transaksi/edit/${id}`;

    document.getElementById("edit_account_id").value = accountId;
    document.getElementById("edit_kategori").value = categoryId;

    // Trigger event change untuk memfilter subkategori
    const event = new Event("change");
    document.getElementById("edit_kategori").dispatchEvent(event);

    // Beri jeda 300ms agar sub-opsi ter-render sebelum dipilih
    setTimeout(() => {
      document.getElementById("edit_subcategory_id").value = subcategoryId;
    }, 300);

    document.getElementById("edit_amount").value = amount;
    document.getElementById("edit_date").value = date;
    document.getElementById("edit_note").value = note;

    document.getElementById("modal-edit").classList.add("show");
  };


});
