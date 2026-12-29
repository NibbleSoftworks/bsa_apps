# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import timedelta

class PeminjamanRuangan(models.Model):
    _name = 'peminjaman.ruangan'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Data Peminjaman Ruangan'
    _order = 'tanggal_mulai desc, id desc'

    name = fields.Char(string='Subjek Peminjaman / Nama Acara', required=True, tracking=True)
    ruangan_id = fields.Many2one('master.ruangan', string='Ruangan', required=True, tracking=True)
    kategori_acara = fields.Selection(related='ruangan_id.kategori', store=True, string='Kategori')

    peminjam_id = fields.Many2one('res.users', string='Akun Pengguna', default=lambda self: self.env.user)
    partner_id = fields.Many2one('res.partner', string='Kontak Peminjam', related='peminjam_id.partner_id', store=True)
    kontak_peminjam = fields.Char(string='Nomor Telepon / WhatsApp', compute='_compute_kontak_peminjam', store=True, readonly=False)
    peminjam_organization = fields.Char(string='Asal Paroki / Komunitas (Pengajuan)')
    peminjam_jabatan = fields.Char(string='Jabatan PIC (Pengajuan)')
    peminjam_alamat = fields.Text(string='Alamat PIC (Pengajuan)')
    tipe_booking = fields.Selection([
        ('online', 'Online Portal'),
        ('walk_in', 'Peminjaman Langsung (Walk-In / Telp)')
    ], string='Tipe Reservasi', default='online', required=True)
    nama_tamu_walkin = fields.Char(string='Nama Tamu / Instansi Walk-In')
    foto_pic = fields.Binary(string='Foto Diri PIC (Tamu)', attachment=True)
    is_tamu = fields.Boolean(string='Pemohon Tamu (Tanpa Akun)', compute='_compute_pemohon_info')
    nama_pemohon = fields.Char(string='Nama Pemohon', compute='_compute_pemohon_info')

    tanggal_mulai = fields.Datetime(string='Waktu Mulai / Check-in', required=True, tracking=True)
    tanggal_selesai = fields.Datetime(string='Waktu Selesai / Check-out', required=True, tracking=True)
    jumlah_unit = fields.Integer(string='Jumlah Unit / Kamar', default=1)
    jumlah_peserta = fields.Integer(string='Jumlah Peserta & Penyelenggara', default=1)
    jenis_kegiatan = fields.Char(string='Jenis Kegiatan')
    lingkup_kegiatan = fields.Char(string='Lingkup / Tingkat Kegiatan')

    butuh_hunian = fields.Boolean(string='Butuh Kamar Hunian Tambahan', default=False)
    hunian_ruangan_id = fields.Many2one('master.ruangan', string='Tipe Kamar Hunian Tambahan')
    hunian_jumlah_kamar = fields.Integer(string='Jumlah Kamar Hunian', default=0)
    hunian_jumlah_penghuni = fields.Integer(string='Jumlah Orang yang Menghuni', default=0)
    hunian_checkin = fields.Datetime(string='Check-in / Kedatangan Hunian')
    hunian_checkout = fields.Datetime(string='Check-out / Kepulangan Hunian')
    transportasi = fields.Char(string='Transportasi yang Digunakan')

    layout_ruangan = fields.Selection([
        ('layout_1', 'Layout 1 (Classroom / Meja & Kursi)'),
        ('layout_2', 'Layout 2 (Theater / Kursi Tanpa Meja)'),
        ('layout_3', 'Layout 3 (Kelompok / Set Meja & Kursi)'),
        ('layout_4', 'Layout 4 (U-Shape / Talkshow)'),
    ], string='Tata Letak Ruangan')

    is_recurring = fields.Boolean(string='Pemesanan Berulang (Recurring)', default=False)
    recurring_end = fields.Date(string='Batas Akhir Pengulangan')
    gladi_mulai = fields.Datetime(string='Gladi Resik / Persiapan Mulai')
    gladi_selesai = fields.Datetime(string='Gladi Resik / Persiapan Selesai')

    sarpras_tambahan = fields.Char(string='Kebutuhan Sarana & Prasarana')
    catatan_sarpras = fields.Text(string='Catatan Tambahan Sarpras')

    ada_misa = fields.Boolean(string='Memerlukan Perayaan Misa', default=False)
    waktu_misa = fields.Datetime(string='Jadwal Waktu Misa')
    nama_pastor = fields.Char(string='Nama Pastor Pemimpin Misa')
    tempat_misa = fields.Char(string='Ruangan / Lokasi Misa')
    ada_katering = fields.Boolean(string='Koordinasi Layanan Katering', default=False)
    sumber_katering = fields.Selection([
        ('catering_bsa', 'Catering BSA'),
        ('catering_luar', 'Catering diluar BSA / Mengurus Sendiri'),
    ], string='Sumber Katering')
    jenis_penyajian_konsumsi = fields.Char(string='Jenis Penyajian Konsumsi')
    kategori_konsumsi = fields.Char(string='Kategori Konsumsi')
    tempat_konsumsi = fields.Char(string='Area Penempatan Konsumsi')
    catatan_konsumsi = fields.Char(string='Catatan Jadwal Konsumsi')

    nama_rekomendasi = fields.Char(string='Nama Pemberi Rekomendasi')
    jabatan_rekomendasi = fields.Char(string='Jabatan Pemberi Rekomendasi')
    is_kegiatan_pastoral = fields.Boolean(string='Afiliasi Pastoral Keuskupan', default=True)
    surat_rekomendasi = fields.Binary(string='Berkas Surat Rekomendasi', attachment=True)
    profil_komunitas = fields.Binary(string='Berkas Profil Komunitas / Kegiatan', attachment=True)

    alasan = fields.Text(string='Deskripsi / Alasan Peminjaman')
    catatan_penolakan = fields.Text(string='Catatan Penolakan')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('to_approve', 'Menunggu Persetujuan'),
        ('approved', 'Disetujui'),
        ('rejected', 'Ditolak'),
    ], string='Status', default='draft', tracking=True)

    fasilitas_line_ids = fields.One2many(
        'peminjaman.fasilitas.line',
        'peminjaman_id',
        string='Rincian Fasilitas Tambahan'
    )

    @api.depends('peminjam_id', 'tipe_booking', 'nama_tamu_walkin')
    def _compute_pemohon_info(self):
        for rec in self:
            no_account = not rec.peminjam_id or rec.peminjam_id._is_public()
            rec.is_tamu = rec.tipe_booking != 'walk_in' and no_account
            if rec.tipe_booking == 'walk_in' or no_account:
                rec.nama_pemohon = rec.nama_tamu_walkin or (rec.peminjam_id.name if not no_account else '-')
            else:
                rec.nama_pemohon = rec.peminjam_id.name or '-'

    @api.constrains('tanggal_mulai', 'tanggal_selesai')
    def _check_validitas_tanggal(self):
        now_buffer = fields.Datetime.now() - timedelta(minutes=5)
        for rec in self:
            if rec.tanggal_mulai and rec.create_date and rec.tanggal_mulai < (rec.create_date - timedelta(minutes=5)):
                raise ValidationError(_("Waktu mulai peminjaman tidak boleh di masa lampau."))
            elif rec.tanggal_mulai and not rec.create_date and rec.tanggal_mulai < now_buffer:
                raise ValidationError(_("Waktu mulai peminjaman tidak boleh di masa lampau."))

            if rec.tanggal_mulai and rec.tanggal_selesai and rec.tanggal_selesai <= rec.tanggal_mulai:
                raise ValidationError(_("Waktu selesai peminjaman harus lebih besar daripada waktu mulai."))

            if (not rec.ruangan_id or rec.ruangan_id.tipe_ruangan != 'hunian'):
                for dt_val in (rec.tanggal_mulai, rec.tanggal_selesai):
                    if dt_val and (dt_val.hour > 21 or (dt_val.hour == 21 and dt_val.minute > 30)):
                        raise ValidationError(_("Waktu kegiatan ruang pertemuan maksimal hingga pukul 21:30 WIB."))

            if rec.butuh_hunian and rec.hunian_ruangan_id and rec.hunian_ruangan_id != rec.ruangan_id:
                if rec.hunian_checkin and rec.hunian_checkout and rec.hunian_checkout <= rec.hunian_checkin:
                    raise ValidationError(_("Waktu check-out kamar hunian tambahan harus lebih besar daripada waktu check-in."))

    @api.constrains('ada_misa', 'waktu_misa', 'tanggal_mulai', 'tanggal_selesai', 'is_recurring')
    def _check_waktu_misa(self):
        for rec in self:
            if rec.ada_misa and rec.waktu_misa and rec.tanggal_mulai and rec.tanggal_selesai and not rec.is_recurring:
                if rec.waktu_misa < rec.tanggal_mulai or rec.waktu_misa > rec.tanggal_selesai:
                    raise ValidationError(_("Jadwal waktu Misa harus berada di dalam rentang waktu peminjaman ruangan."))

    def _get_used_hunian_units(self, hunian_room, start_dt, end_dt, exclude_id=None, exclude_recurring_rec=None):
        if not hunian_room or not start_dt or not end_dt:
            return 0
        direct_domain = [
            ('ruangan_id', '=', hunian_room.id),
            ('state', '=', 'approved'),
            ('tanggal_mulai', '<', end_dt),
            ('tanggal_selesai', '>', start_dt),
        ]
        combined_domain = [
            ('ruangan_id', '!=', hunian_room.id),
            ('butuh_hunian', '=', True),
            ('hunian_ruangan_id', '=', hunian_room.id),
            ('state', '=', 'approved'),
            ('hunian_checkin', '<', end_dt),
            ('hunian_checkout', '>', start_dt),
        ]
        if exclude_id:
            direct_domain.append(('id', '!=', exclude_id))
            combined_domain.append(('id', '!=', exclude_id))
        direct_used = sum(b.jumlah_unit or 1 for b in self.sudo().search(direct_domain))
        combined_recs = self.sudo().search(combined_domain)
        if exclude_recurring_rec and exclude_recurring_rec.is_recurring:
            combined_recs = combined_recs.filtered(lambda b: not (
                b.is_recurring
                and b.peminjam_id == exclude_recurring_rec.peminjam_id
                and b.ruangan_id == exclude_recurring_rec.ruangan_id
                and b.hunian_checkin == exclude_recurring_rec.hunian_checkin
                and b.hunian_checkout == exclude_recurring_rec.hunian_checkout
                and b.recurring_end == exclude_recurring_rec.recurring_end
            ))
        combined_used = sum(b.hunian_jumlah_kamar or 1 for b in combined_recs)
        return direct_used + combined_used

    @api.constrains(
        'ruangan_id', 'tanggal_mulai', 'tanggal_selesai', 'state', 'jumlah_unit',
        'butuh_hunian', 'hunian_ruangan_id', 'hunian_jumlah_kamar', 'hunian_checkin', 'hunian_checkout'
    )
    def _check_jadwal_bentrok(self):
        for rec in self:
            if not rec.ruangan_id or not rec.tanggal_mulai or not rec.tanggal_selesai:
                continue
            if rec.state not in ('to_approve', 'approved'):
                continue

            if rec.ruangan_id.tipe_ruangan == 'hunian':
                max_units = rec.ruangan_id.jumlah_unit or rec.ruangan_id.jumlah_hunian or 1
                used_units = self._get_used_hunian_units(
                    rec.ruangan_id, rec.tanggal_mulai, rec.tanggal_selesai, exclude_id=rec.id
                )
                if used_units + (rec.jumlah_unit or 1) > max_units:
                    raise ValidationError(_(
                        "Kuota kamar hunian '%s' tidak mencukupi pada rentang waktu tersebut "
                        "(tersisa %s kamar).", rec.ruangan_id.name, max(0, max_units - used_units)
                    ))
            else:
                overlap_domain = [
                    ('id', '!=', rec.id),
                    ('ruangan_id', '=', rec.ruangan_id.id),
                    ('state', '=', 'approved'),
                    ('tanggal_mulai', '<', rec.tanggal_selesai),
                    ('tanggal_selesai', '>', rec.tanggal_mulai),
                ]
                if self.sudo().search(overlap_domain, limit=1):
                    raise ValidationError(_(
                        "Jadwal bentrok: Ruangan '%s' sudah dipesan pada rentang waktu tersebut.",
                        rec.ruangan_id.name
                    ))

            if (
                rec.butuh_hunian
                and rec.hunian_ruangan_id
                and rec.hunian_ruangan_id != rec.ruangan_id
                and rec.hunian_checkin
                and rec.hunian_checkout
            ):
                max_hun = rec.hunian_ruangan_id.jumlah_unit or rec.hunian_ruangan_id.jumlah_hunian or 1
                used_hun = self._get_used_hunian_units(
                    rec.hunian_ruangan_id, rec.hunian_checkin, rec.hunian_checkout,
                    exclude_id=rec.id, exclude_recurring_rec=rec
                )
                req_hun = rec.hunian_jumlah_kamar or 1
                if used_hun + req_hun > max_hun:
                    raise ValidationError(_(
                        "Kuota kamar hunian tambahan '%s' tidak mencukupi pada rentang waktu tersebut "
                        "(tersisa %s kamar).", rec.hunian_ruangan_id.name, max(0, max_hun - used_hun)
                    ))

    @api.depends('peminjam_id.phone')
    def _compute_kontak_peminjam(self):
        for rec in self:
            if not rec.kontak_peminjam and rec.peminjam_id and rec.peminjam_id.phone:
                rec.kontak_peminjam = rec.peminjam_id.phone

    def action_submit(self):
        self.state = 'to_approve'

    def action_approve(self):
        for rec in self:
            rec.state = 'approved'
            if not rec.ruangan_id or not rec.tanggal_mulai or not rec.tanggal_selesai:
                continue

            competing = self.sudo().search([
                ('id', '!=', rec.id),
                ('ruangan_id', '=', rec.ruangan_id.id),
                ('state', '=', 'to_approve'),
                ('tanggal_mulai', '<', rec.tanggal_selesai),
                ('tanggal_selesai', '>', rec.tanggal_mulai),
            ], order='create_date asc, id asc')
            if not competing:
                continue

            auto_reject_note = _(
                "Ditolak otomatis karena jadwal ruangan telah disetujui untuk pengajuan lain yang diproses terlebih dahulu."
            )

            if rec.ruangan_id.tipe_ruangan == 'hunian':
                max_units = rec.ruangan_id.jumlah_unit or rec.ruangan_id.jumlah_hunian or 1
                approved_overlapping = self.sudo().search([
                    ('ruangan_id', '=', rec.ruangan_id.id),
                    ('state', '=', 'approved'),
                    ('tanggal_mulai', '<', rec.tanggal_selesai),
                    ('tanggal_selesai', '>', rec.tanggal_mulai),
                ])
                used_units = sum(b.jumlah_unit or 1 for b in approved_overlapping)
                remaining_units = max(0, max_units - used_units)
                to_reject = competing.filtered(lambda b: (b.jumlah_unit or 1) > remaining_units)
                if to_reject:
                    to_reject.action_reject(catatan=auto_reject_note)
            else:
                competing.action_reject(catatan=auto_reject_note)

    def action_reject(self, catatan=None):
        vals = {'state': 'rejected'}
        if catatan:
            vals['catatan_penolakan'] = catatan
        self.write(vals)

class PeminjamanFasilitasLine(models.Model):
    _name = 'peminjaman.fasilitas.line'
    _description = 'Rincian Fasilitas / Inventaris Tambahan'

    peminjaman_id = fields.Many2one('peminjaman.ruangan', string='Peminjaman Terkait', ondelete='cascade')
    peminjaman_guest_id = fields.Many2one('peminjaman.guest', string='Peminjaman Guest Terkait', ondelete='cascade')
    fasilitas_id = fields.Many2one('master.fasilitas', string='Fasilitas / Inventaris', required=True)
    jumlah = fields.Integer(string='Jumlah Unit', default=1)

    @api.constrains('fasilitas_id', 'jumlah')
    def _check_stok_tersedia(self):
        for rec in self:
            if rec.jumlah <= 0:
                raise ValidationError(_("Jumlah unit fasilitas harus lebih dari 0."))
            if rec.fasilitas_id and rec.fasilitas_id.bisa_dipinjam_terpisah and rec.fasilitas_id.total_stok > 0:
                booking = rec.peminjaman_id
                if booking and booking.state == 'draft':
                    continue
                if booking and booking.tanggal_mulai and booking.tanggal_selesai:
                    avail = rec.fasilitas_id.get_available_stock(
                        booking.tanggal_mulai,
                        booking.tanggal_selesai,
                        exclude_booking_id=booking.id,
                    )
                else:
                    avail = rec.fasilitas_id.stok_tersedia_terpisah
                if rec.jumlah > avail:
                    raise ValidationError(_(
                        "Jumlah permintaan '%s' (%s) melebihi sisa stok tersedia pada rentang waktu tersebut (%s unit).",
                        rec.fasilitas_id.name, rec.jumlah, avail
                    ))

class PeminjamanGuest(models.Model):
    _name = 'peminjaman.guest'
    _description = 'Data Peminjaman Pengguna Tamu (Guest)'
    _order = 'tanggal_mulai desc, id desc'

    name = fields.Char(string='Subjek Peminjaman / Nama Acara', required=True)
    ruangan_id = fields.Many2one('master.ruangan', string='Ruangan', required=True)

    guest_name = fields.Char(string='Nama Tamu / PIC', required=True)
    guest_organization = fields.Char(string='Asal Paroki / Komunitas')
    guest_scope = fields.Selection([
        ('pastoral', 'Pastoral Keuskupan'),
        ('umum', 'Umum'),
    ], string='Lingkup Kegiatan', default='pastoral')
    guest_jabatan = fields.Char(string='Jabatan Tamu')
    guest_alamat = fields.Text(string='Alamat Komunitas / Domisili')
    guest_email = fields.Char(string='Alamat Email Tamu')
    guest_phone = fields.Char(string='Nomor Telepon / WhatsApp Tamu', required=True)

    tanggal_mulai = fields.Datetime(string='Waktu Mulai / Check-in', required=True)
    tanggal_selesai = fields.Datetime(string='Waktu Selesai / Check-out', required=True)
    jumlah_unit = fields.Integer(string='Jumlah Unit / Kamar', default=1)
    jumlah_peserta = fields.Integer(string='Jumlah Peserta & Penyelenggara', default=1)
    jenis_kegiatan = fields.Char(string='Jenis Kegiatan')
    lingkup_kegiatan = fields.Char(string='Lingkup / Tingkat Kegiatan')

    butuh_hunian = fields.Boolean(string='Butuh Kamar Hunian Tambahan', default=False)
    hunian_ruangan_id = fields.Many2one('master.ruangan', string='Tipe Kamar Hunian Tambahan')
    hunian_jumlah_kamar = fields.Integer(string='Jumlah Kamar Hunian', default=0)
    hunian_jumlah_penghuni = fields.Integer(string='Jumlah Orang yang Menghuni', default=0)
    hunian_checkin = fields.Datetime(string='Check-in / Kedatangan Hunian')
    hunian_checkout = fields.Datetime(string='Check-out / Kepulangan Hunian')
    transportasi = fields.Char(string='Transportasi yang Digunakan')

    layout_ruangan = fields.Selection([
        ('layout_1', 'Layout 1 (Classroom / Meja & Kursi)'),
        ('layout_2', 'Layout 2 (Theater / Kursi Tanpa Meja)'),
        ('layout_3', 'Layout 3 (Kelompok / Set Meja & Kursi)'),
        ('layout_4', 'Layout 4 (U-Shape / Talkshow)'),
    ], string='Tata Letak Ruangan')

    is_recurring = fields.Boolean(string='Pemesanan Berulang (Recurring)', default=False)
    recurring_end = fields.Date(string='Batas Akhir Pengulangan')
    gladi_mulai = fields.Datetime(string='Gladi Resik / Persiapan Mulai')
    gladi_selesai = fields.Datetime(string='Gladi Resik / Persiapan Selesai')

    sarpras_tambahan = fields.Char(string='Kebutuhan Sarana & Prasarana')
    catatan_sarpras = fields.Text(string='Catatan Tambahan Sarpras')

    ada_misa = fields.Boolean(string='Memerlukan Perayaan Misa', default=False)
    waktu_misa = fields.Datetime(string='Jadwal Waktu Misa')
    nama_pastor = fields.Char(string='Nama Pastor Pemimpin Misa')
    tempat_misa = fields.Char(string='Ruangan / Lokasi Misa')
    ada_katering = fields.Boolean(string='Koordinasi Layanan Katering', default=False)
    sumber_katering = fields.Selection([
        ('catering_bsa', 'Catering BSA'),
        ('catering_luar', 'Catering diluar BSA / Mengurus Sendiri'),
    ], string='Sumber Katering')
    jenis_penyajian_konsumsi = fields.Char(string='Jenis Penyajian Konsumsi')
    kategori_konsumsi = fields.Char(string='Kategori Konsumsi')
    tempat_konsumsi = fields.Char(string='Area Penempatan Konsumsi')
    catatan_konsumsi = fields.Char(string='Catatan Jadwal Konsumsi')

    nama_rekomendasi = fields.Char(string='Nama Pemberi Rekomendasi')
    jabatan_rekomendasi = fields.Char(string='Jabatan Pemberi Rekomendasi')
    is_kegiatan_pastoral = fields.Boolean(string='Afiliasi Pastoral Keuskupan', default=True)
    surat_rekomendasi = fields.Binary(string='Berkas Surat Rekomendasi', attachment=True)
    profil_komunitas = fields.Binary(string='Berkas Profil Komunitas / Kegiatan', attachment=True)

    alasan = fields.Text(string='Deskripsi / Alasan Peminjaman')
    state = fields.Selection([
        ('to_approve', 'Menunggu Persetujuan'),
        ('approved', 'Disetujui'),
        ('rejected', 'Ditolak'),
    ], string='Status', default='to_approve')

    fasilitas_line_ids = fields.One2many(
        'peminjaman.fasilitas.line',
        'peminjaman_guest_id',
        string='Rincian Fasilitas Tambahan'
    )

    def action_approve(self):
        for rec in self:
            rec.state = 'approved'
            if not rec.ruangan_id or not rec.tanggal_mulai or not rec.tanggal_selesai:
                continue

            competing = self.sudo().search([
                ('id', '!=', rec.id),
                ('ruangan_id', '=', rec.ruangan_id.id),
                ('state', '=', 'to_approve'),
                ('tanggal_mulai', '<', rec.tanggal_selesai),
                ('tanggal_selesai', '>', rec.tanggal_mulai),
            ], order='create_date asc, id asc')
            if not competing:
                continue

            auto_reject_note = _(
                "Ditolak otomatis karena jadwal ruangan telah disetujui untuk pengajuan lain yang diproses terlebih dahulu."
            )

            if rec.ruangan_id.tipe_ruangan == 'hunian':
                max_units = rec.ruangan_id.jumlah_unit or rec.ruangan_id.jumlah_hunian or 1
                approved_overlapping = self.sudo().search([
                    ('ruangan_id', '=', rec.ruangan_id.id),
                    ('state', '=', 'approved'),
                    ('tanggal_mulai', '<', rec.tanggal_selesai),
                    ('tanggal_selesai', '>', rec.tanggal_mulai),
                ])
                used_units = sum(b.jumlah_unit or 1 for b in approved_overlapping)
                remaining_units = max(0, max_units - used_units)
                to_reject = competing.filtered(lambda b: (b.jumlah_unit or 1) > remaining_units)
                if to_reject:
                    to_reject.action_reject(catatan=auto_reject_note)
            else:
                competing.action_reject(catatan=auto_reject_note)

    def action_reject(self, catatan=None):
        self.state = 'rejected'

class ResUsers(models.Model):
    _inherit = 'res.users'

    organization = fields.Char(string='Asal Paroki / Komunitas')
    scope = fields.Selection([
        ('pastoral', 'Pastoral Keuskupan'),
        ('umum', 'Umum'),
    ], string='Lingkup Kegiatan', default='pastoral')
    jabatan = fields.Char(string='Jabatan Peminjam')
    alamat = fields.Text(string='Alamat Domisili')

    def register_portal_user(self):
        return True

    def update_user_profile(self, vals):
        self.ensure_one()
        return self.write(vals)

    def toggle_active_status(self):
        for rec in self:
            rec.active = not rec.active