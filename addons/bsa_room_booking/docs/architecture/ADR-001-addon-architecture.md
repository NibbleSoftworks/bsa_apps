# ADR-001: Arsitektur Addon dan Pemilihan Dependencies Odoo 19 Community

- **Status:** Diterima (Implemented)
- **Referensi Issue:** `#9` (`[M0][Decision] Tentukan addon architecture dan Community dependencies`), `#11` (`[M0][Setup] Scaffold addon bsa_room_booking yang installable`)
- **Platform Target:** Odoo 19 Community, Python 3.10+, PostgreSQL 14+

---

## 1. Konteks
Kompleks Bumi Silih Asih (BSA) Keuskupan Bandung membutuhkan sistem informasi peminjaman ruangan yang memisahkan dua karakteristik operasional berbeda — **ruang pertemuan (per jam)** dan **kamar hunian (per malam)** — dilengkapi kalender ketersediaan transparan, validasi jadwal anti-bentrok (*non-overlapping*), pencatatan inventaris tambahan, koordinasi Misa dan katering, serta konfirmasi status melalui WhatsApp (`wa.me`).

Keputusan arsitektur ini menetapkan modul standar Odoo 19 Community yang dipakai ulang (*reuse*) serta batas tanggung jawab *custom module* agar tidak bergantung pada lisensi Odoo Enterprise maupun *third-party addon*.

---

## 2. Tabel Evaluasi Capability & Reuse Modul Standar Odoo 19 Community

| Kebutuhan Operasional | Modul / Model Standar Odoo | Bagian yang Di-reuse | Gap terhadap Kebutuhan BSA | Rekomendasi Implementasi |
| :--- | :--- | :--- | :--- | :--- |
| Manajemen akun, autentikasi, & ACL | `base` (`res.users`, `ir.model.access`) | Autentikasi sesi, enkripsi sandi, *Role-Based Access Control* | Belum ada atribut asal paroki/komunitas, lingkup pastoral, jabatan, dan alamat sekretariat | Extend `res.users` (`_inherit = 'res.users'`) + matriks ACL pada `security/ir.model.access.csv` |
| Data profil & kontak PIC | `contacts` (`res.partner`) | Buku alamat terpusat, foto profil (`image_1920`), nomor telepon | Pemohon tamu (*guest*) tidak memiliki akun `res.users` | Relasikan `partner_id` pada `peminjaman.ruangan`; simpan identitas tamu pada `peminjaman.guest` / `foto_pic` |
| Pelacakan riwayat perubahan status | `mail` (`mail.thread`, `mail.activity.mixin`) | *Chatter* dan *tracking* perubahan field `state`, `ruangan_id`, jadwal | Konfirmasi ke pemohon BSA memakai WhatsApp | Warisi `mail.thread` pada `peminjaman.ruangan` + tautan *WhatsApp click-to-chat* (`wa.me`) |
| Kalender & visualisasi jadwal | `calendar` + *FullCalendar.js* | Struktur data waktu (*datetime*) standar Odoo | Tampilan kalender publik perlu filter ruangan, tipe operasional, dan *pop-up* harian | Sajikan kalender portal web berbasis `website` + pustaka *FullCalendar.js* via endpoint JSON |
| Portal web publik & pendaftaran mandiri | `website`, `auth_signup`, `auth_oauth` | *HTTP routing*, *templating QWeb*, halaman `/web/login` & `/web/signup` | Formulir peminjaman harus dinamis 3 tahap (pertemuan vs hunian, *recurring*, *draft*, Misa/katering) | Bangun *template QWeb* kustom (`views/public/`, `views/user/`, `views/admin/`) di atas `website.layout` |
| Katalog ruangan & inventaris bergerak | *(Tidak tersedia khusus di Community)* | — | Perlu pemisahan kapasitas kursi vs kuota kamar/tipe *bed*, peruntukan Misa/konsumsi, & stok inventaris terpisah | Buat model kustom `master.ruangan`, `master.fasilitas`, `peminjaman.ruangan`, dan `peminjaman.fasilitas.line` |

---

## 3. Daftar Dependencies Manifest yang Dipilih
```python
'depends': [
    'base',
    'contacts',
    'mail',
    'website',
    'calendar',
    'auth_signup',
    'auth_oauth',
]
```
Seluruh *dependencies* di atas merupakan modul resmi bawaan **Odoo 19 Community** (lisensi LGPL-3) tanpa *third-party dependency*.

---

## 4. Modul yang Dievaluasi tetapi Tidak Dipilih

| Modul | Status | Alasan Tidak Dipilih |
| :--- | :--- | :--- |
| **Odoo Enterprise Appointment** | Ditolak | Berlisensi komersial (Odoo Enterprise) dan dirancang untuk slot janji temu staf/konsultasi standar, tidak mendukung skema *hybrid* pertemuan (per jam) + hunian (per malam), inventaris tambahan, serta koordinasi Misa/katering. |
| **`resource`** | Ditunda / Tidak Dipakai | Model `resource.resource` dan `resource.calendar` berorientasi pada jadwal jam kerja karyawan/mesin, bukan katalog ruangan *hybrid* dengan kuota kamar hunian, tipe *bed*, foto ruangan, dan peruntukan khusus Misa/konsumsi. |
| **WhatsApp Gateway API Berbayar** | Ditunda | Menimbulkan biaya operasional langganan pihak ketiga; untuk fase ini digantikan tautan *WhatsApp click-to-chat* (`https://wa.me/`) dengan *template* pesan otomatis. |

---

## 5. Arsitektur Model & Modularisasi Kode
- **Lapisan Model (`models/`):**
  - `models/ruangan.py`: `master.ruangan`, `master.fasilitas` (termasuk kalkulasi dinamis stok terpakai di ruangan dan stok tersedia per irisan waktu), `master.kategori.ruangan`.
  - `models/peminjaman.py`: `peminjaman.ruangan`, `peminjaman.guest`, `peminjaman.fasilitas.line`, perluasan `res.users`, validasi anti-bentrok (`_check_jadwal_bentrok`), validasi jam operasional `21:30 WIB` (`_check_validitas_tanggal`), dan validasi rentang waktu Misa (`_check_waktu_misa`).
- **Lapisan Controller (`controllers/`):**
  - `controllers.py`: Portal publik, kalender, formulir 3 tahap, *draft*, profil & riwayat pemohon.
  - `admin_portal.py`, `admin_rooms.py`, `admin_users.py`, `admin_calendar.py`: Portal administrator modular mewarisi `BSAAdminBase`.
- **Aset Frontend (`static/src/`):**
  - CSS terpisah (`admin_portal.css`, `booking_form.css`, `calendar_style.css`), JS terpisah (`bsa_swal.js`, `booking_form.js`), dan aset gambar denah layout (`img/layout_1.png`–`layout_4.png`).

---

## 6. Batas Tanggung Jawab & Guardrails
- Tidak menggunakan modul Odoo Enterprise.
- Tidak mencakup modul akuntansi, kasir (POS), *payment gateway*, maupun perhitungan HPP katering.
- **Open Questions untuk Fase Berikutnya:**
  - Penambahan grup keamanan kustom khusus peran *Receptionist / Calendar Viewer (read-only)* (`security/security.xml`) apabila diperlukan pemisahan hak akses di luar *Admin Utama*.
  - Penyesuaian nama teknis folder addon (`bsa_room_booking` vs `bsa_room_booking`) sesuai konvensi monorepo tim.