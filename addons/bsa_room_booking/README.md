# Peminjaman Ruangan BSA (`bsa_room_booking`)

Custom addon untuk **Odoo 19 Community** guna mengelola jadwal ketersediaan, pengajuan peminjaman dinamis (ruang pertemuan per jam & kamar hunian per malam), alur persetujuan, manajemen master ruang/fasilitas/pengguna, serta tautan konfirmasi WhatsApp (*click-to-chat* `wa.me`) di Kompleks Bumi Silih Asih (BSA) Keuskupan Bandung.

## Status Modul
Implementasi penuh (*end-to-end*) untuk portal publik/pemohon dan *custom admin portal*, dilengkapi data awal bawaan (*seed data*) master ruangan dan master fasilitas (`data/initial_data.xml`, `noupdate="1"`).

## Dependencies (Odoo 19 Community Only)
- `base`: ORM, model pengguna (`res.users`), dan kontrol hak akses (`ir.model.access.csv`).
- `contacts`: Relasi kontak pemohon (`res.partner`) tanpa menduplikasi entitas kontak.
- `mail`: Pewarisan `mail.thread` dan `mail.activity.mixin` untuk pelacakan status transaksi.
- `calendar`: Integrasi struktur agenda dan penjadwalan standar Odoo.
- `website`: Penyediaan halaman portal web publik, pemohon, dan administrator.
- `auth_signup`: Registrasi akun mandiri (*self-registration*) dan pengaturan ulang kata sandi.
- `auth_oauth`: Dukungan opsional autentikasi pihak ketiga (OAuth2 / SSO).

> **Catatan:** Modul ini tidak bergantung pada modul Odoo Enterprise maupun *third-party* Odoo addon.

## Struktur Direktori
```text
bsa_room_booking/
├── __init__.py
├── __manifest__.py
├── README.md
├── controllers/
│   ├── __init__.py
│   ├── controllers.py        # Portal publik, kalender, formulir 3 tahap, profil & draft
│   ├── admin_portal.py       # Base admin, dashboard, persetujuan, detail transaksi & wa.me
│   ├── admin_rooms.py        # CRUD ruangan, fasilitas/inventaris, tipe bed
│   ├── admin_users.py        # Manajemen akun dan peran pengguna
│   └── admin_calendar.py     # Kalender administrator & peminjaman walk-in
├── data/
│   └── initial_data.xml      # Seed data master ruangan & fasilitas BSA (noupdate="1")
├── docs/
│   └── architecture/
│       └── ADR-001-addon-architecture.md
├── models/
│   ├── __init__.py
│   ├── ruangan.py            # master.ruangan, master.fasilitas, master.kategori.ruangan
│   └── peminjaman.py         # peminjaman.ruangan, peminjaman.guest, peminjaman.fasilitas.line, res.users
├── security/
│   └── ir.model.access.csv   # Access Control List (public, portal, admin)
├── static/src/
│   ├── css/                  # admin_portal.css, booking_form.css, calendar_style.css
│   ├── img/                  # layout_1.png s.d. layout_4.png
│   └── js/                   # bsa_swal.js, booking_form.js
└── views/
    ├── admin/                # sidebar, dashboard, approvals, booking_detail, calendar, rooms, users
    ├── auth/                 # auth_templates.xml
    ├── backend/              # peminjaman_backend.xml
    ├── public/               # calendar.xml
    └── user/                 # booking_form.xml, profile.xml
```

## Instalasi dari Clone Baru

### Prasyarat
- Odoo 19 Community
- Python 3.10+
- PostgreSQL 14+

### Langkah Instalasi
1. Letakkan folder `bsa_room_booking` ke dalam salah satu direktori `addons_path` yang terdaftar di `odoo.conf`.
2. Jalankan instalasi modul pada database kosong (atau melalui menu **Apps → Update Apps List → Install**):
   ```bash
   python odoo-bin -c odoo.conf -d <nama_database> -i bsa_room_booking
   ```
3. Akses halaman portal publik pada `http://localhost:8069/peminjaman/calendar` atau portal administrator pada `http://localhost:8069/my/admin/dashboard`.

### Upgrade Modul
```bash
python odoo-bin -c odoo.conf -d <nama_database> -u bsa_room_booking
```

## Dokumentasi Terkait
- **Arsitektur & Keputusan Dependensi (ADR-001):** [docs/architecture/ADR-001-addon-architecture.md](docs/architecture/ADR-001-addon-architecture.md)
- **Panduan Pengujian Lengkap (QA Checklist):** [docs/TESTING_GUIDE.md](docs/TESTING_GUIDE.md)