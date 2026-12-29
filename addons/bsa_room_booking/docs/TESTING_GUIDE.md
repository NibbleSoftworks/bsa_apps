# Panduan Pengujian Fitur (`bsa_room_booking`)

Dokumen ini berisi daftar langkah pengujian menyeluruh (QA Checklist) untuk memverifikasi seluruh fitur modul **`bsa_room_booking`** pada Odoo 19 Community dari sisi **Tamu/Publik**, **Pemohon Terdaftar**, dan **Administrator**, termasuk validasi batas (*edge cases*).

---

## Prasyarat Pengujian
- Server Odoo 19 Community berjalan pada `http://localhost:8069`.
- Modul `bsa_room_booking` sudah terinstal (baik pada database kosong dengan data awal `data/initial_data.xml` maupun database operasional).
- Siapkan 2 akun untuk pengujian lengkap:
  - **Akun Administrator** (misal `admin`)
  - **Akun Pemohon Terdaftar** (bisa dibuat langsung lewat `/web/signup`)

---

## A. Portal Publik (Tanpa Login / Tamu)
**URL:** `http://localhost:8069/peminjaman/calendar`

### 1. Kalender Ketersediaan (Tab 1)
- [ ] Buka `/peminjaman/calendar` tanpa login → halaman tampil dengan 2 tab (**Kalender Ketersediaan** & **Katalog Ruangan**).
- [ ] Uji **Filter Ruangan**, **Tipe Operasional** (*Pertemuan* / *Hunian*), serta mode tampilan **Bulan / Minggu / Hari / Agenda**.
- [ ] Klik **tanggal yang sudah berlalu** → muncul keterangan *"Tanggal ini sudah berlalu"* dan tombol pengajuan **tidak muncul**.
- [ ] Klik **tanggal aktif/mendatang** → muncul daftar jadwal terisi pada tanggal tersebut beserta tombol **Ajukan Peminjaman untuk Tanggal Ini →**.

### 2. Katalog Ruangan (Tab 2)
- [ ] Pindah ke tab **Katalog Ruangan** dan uji filter *Semua / Ruang Pertemuan / Kamar Hunian*.
- [ ] Klik foto ruangan atau tombol **Detail & Jadwal** → muncul modal berisi foto ukuran penuh, kode & tipe, gedung/lantai, kapasitas/kuota, badge peruntukan Misa/Konsumsi, daftar fasilitas bawaan lengkap, serta daftar jadwal ruangan.
- [ ] Klik **Tampilkan di Kalender** di dalam modal → otomatis pindah ke Tab 1 dengan filter mengarah ke ruangan tersebut.
- [ ] Cek ruangan berstatus **Dalam Pemeliharaan** → kartu tampil redup (grayscale), muncul badge *Dalam Pemeliharaan*, dan tombol berubah menjadi **Tidak Tersedia** (nonaktif).

### 3. Pengajuan Peminjaman sebagai Tamu (`/peminjaman/book`)
- [ ] Pilih **Ruang Pertemuan** → tampil 4 kartu denah *Layout*, tombol **Lihat Foto & Info**, opsi *Peminjaman Berulang*, dan *Tambahkan Penginapan Kamar Hunian*.
- [ ] Pilih **Ruang Ignatius** → keterangan label pada 4 kartu denah otomatis berubah khusus Ruang Ignatius.
- [ ] Ganti ke **Kamar Hunian** → formulir dinamis berubah menampilkan *Jumlah Kamar*, *Penghuni*, *Check-In*, dan *Check-Out*.
- [ ] Lanjut ke **Tahap 2** (isi data PIC manual + unggah foto diri), lalu **Tahap 3** (periksa ringkasan, centang *DATA SUDAH BENAR*, klik kirim) → muncul konfirmasi SweetAlert2 → tersimpan dan diarahkan ke `/peminjaman/calendar`.

---

## B. Portal Pemohon Terdaftar (Login User Biasa)
**URL:** `http://localhost:8069/web/login` atau `http://localhost:8069/web/signup`

### 4. Registrasi Mandiri & Profil (`/my/profile`)
- [ ] Daftar akun baru melalui `/web/signup` atau masuk dengan akun pemohon → otomatis diarahkan ke `/peminjaman/calendar`.
- [ ] Buka **Profil dan Riwayat Saya** (`/my/profile`) → ubah data profil, nomor WhatsApp, organisasi, dan unggah foto diri → muncul konfirmasi SweetAlert2 → data tersimpan.

### 5. Formulir Dinamis, Multi-Hunian, Draft & Reorder (`/peminjaman/book`)
- [ ] **Simpan sebagai Draft (Manual):** isi Tahap 1 lalu klik **Simpan sebagai Draft** → tersimpan di `/my/profile#riwayat` dengan status **Draft** (tidak tampil di Portal Admin). Klik **Edit Draft** → seluruh isian kembali terisi otomatis.
- [ ] **Draft Otomatis saat Bentrok:** ajukan ruangan pada tanggal & jam yang sudah berstatus **Disetujui** → otomatis tersimpan sebagai **Draft** dan diarahkan ke `/my/profile#riwayat` disertai notifikasi SweetAlert2 agar dapat disunting tanpa mengisi ulang.
- [ ] **Peminjaman Berulang (*Recurring*) + Multi-Hunian:** aktifkan *Peminjaman Berulang*, pilih rentang multi-hari, aktifkan *Tambahkan Penginapan Kamar Hunian*, klik **+ Tambah Kamar Hunian Lain** → periksa di Tahap 3 seluruh kamar hunian, total kamar/penghuni, Misa, Konsumsi, Sarpras, Gladi Resik, dan Transportasi terangkum lengkap → kirim.
- [ ] **Pesan Kembali (*Reorder*):** pada riwayat berstatus *Disetujui* atau *Ditolak*, klik **Pesan Kembali** → data tersalin ke formulir pengajuan baru.

---

## C. Portal Administrator (Login Admin)
**URL:** `http://localhost:8069/web/login` *(otomatis mengarah ke `/my/admin/dashboard`)*

### 6. Dashboard (`/my/admin/dashboard`)
- [ ] Verifikasi 4 kartu metrik (Total Ruangan, Menunggu Persetujuan, Disetujui, Okupansi Hari Ini) dan tabel permohonan menunggu.

### 7. Persetujuan, Ekspor & WhatsApp (`/my/admin/approvals`)
- [ ] Pastikan pengajuan berstatus **Draft** milik pemohon **tidak muncul** pada tabel administrator.
- [ ] Periksa urutan berdasarkan **Urutan Log** (*first-come, first-served*), filter status (*Menunggu / Disetujui / Ditolak / Semua*), dan pencarian DataTables.
- [ ] Klik nama acara untuk membuka halaman **Detail Pengajuan** (`/my/admin/booking/<id>`) → cek rincian lengkap dan tombol unduh lampiran.
- [ ] Klik **Setujui** (atau **Tolak** dengan alasan) → muncul SweetAlert2 hasil verifikasi dengan tombol **Kirim WhatsApp ke Pemohon** (`wa.me` berisi template pesan otomatis). Jika ada pengajuan lain pada jadwal bentrok, pengajuan tersebut otomatis ditolak.
- [ ] Uji tombol **Ekspor Excel** dan **Ekspor PDF** → berkas terunduh rapi tanpa menyertakan kolom *Aksi Verifikasi*.

### 8. Kalender Admin & Walk-In Booking (`/my/admin/calendar`)
- [ ] Klik **tanggal yang sudah berlalu** → tombol *Catat Peminjaman Walk-In* disembunyikan dan muncul keterangan tanggal sudah berlalu.
- [ ] Klik **tanggal mendatang** → klik **+ Catat Peminjaman Walk-In** → isi formulir (verifikasi pill Sarpras sejajar + jumlah) → tersimpan langsung berstatus **Disetujui**.

### 9. Kelola Ruang & Fasilitas (`/my/admin/rooms`)
- [ ] **Tab Katalog Ruangan (Pertemuan):** klik *Tambah Ruangan* → opsi peruntukan Misa/Konsumsi tampil, fasilitas dapat dicentang beserta jumlah unit per fasilitas.
- [ ] **Tab Katalog Ruangan (Hunian):** pilih *Kamar Hunian* → opsi Misa/Konsumsi disembunyikan/dinonaktifkan, dropdown **Gedung 2 / Gedung 3** tampil, tombol **+ Tambah** Tipe Bed menggunakan pop-up SweetAlert2.
- [ ] Ubah status ruangan menjadi **Dalam Pemeliharaan** atau **Non-Aktif** → kartu tampil redup (grayscale) dengan badge status.
- [ ] Coba hapus ruangan yang sudah memiliki histori peminjaman → ditolak dengan peringatan SweetAlert2.
- [ ] **Tab Master Fasilitas & Inventaris:** cek `stok_tersedia_terpisah` otomatis berkurang mengikuti jumlah fasilitas yang dipakai di ruangan. Coba hapus fasilitas yang sedang digunakan ruangan → ditolak dengan peringatan SweetAlert2.

### 10. Kelola User (`/my/admin/users`)
- [ ] Tambah/ubah akun pengguna, lalu nonaktifkan 1 akun pemohon.
- [ ] Coba **Login** (`/web/login`) dan **Reset Password** (`/web/reset_password`) memakai akun nonaktif tersebut → muncul pesan bahwa akun sedang ditangguhkan dan diarahkan menghubungi Administrator BSA.
- [ ] Coba cabut hak akses administrator diri sendiri → diblokir dengan peringatan SweetAlert2.

---

## D. Pengujian Validasi Batas (*Edge Cases*)
- [ ] **Tanggal Lampau & Urutan Waktu:** tanggal lampau ditolak; `Waktu Selesai / Check-Out` wajib lebih besar dari `Waktu Mulai / Check-In` (baik tunggal, hunian tambahan, maupun *recurring booking* minimal `Tanggal Mulai + 1 hari`).
- [ ] **Jam Operasional:** ruang pertemuan maksimal pukul **21:30 WIB**.
- [ ] **Jadwal Misa:** waktu Misa hanya dapat dipilih di dalam rentang waktu peminjaman ruangan.
- [ ] **Kapasitas Hunian:** `Jumlah Kamar` dibatasi sesuai kuota paket kamar, dan `Penghuni` dibatasi maksimal `Jumlah Kamar × Kapasitas per Kamar`.
- [ ] **Anti Double-Counting Recurring Hunian:** menyetujui hari ke-2 dan ke-3 pada *recurring booking* yang menyertakan kamar hunian berjalan lancar tanpa dianggap bentrok dengan hari ke-1.