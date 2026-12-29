# -*- coding: utf-8 -*-
import re
from odoo import models, fields, api, _

class MasterKategoriRuangan(models.Model):
    _name = 'master.kategori.ruangan'
    _description = 'Master Kategori Ruangan'
    _order = 'tipe_dasar asc, name asc'

    name = fields.Char(string='Nama Kategori', required=True)
    tipe_dasar = fields.Selection([
        ('pertemuan', 'Pertemuan (Hitungan per Jam)'),
        ('hunian', 'Hunian (Hitungan per Malam)'),
    ], string='Skema Penyewaan', default='pertemuan', required=True)
    tipe_bed = fields.Char(string='Jenis Tempat Tidur')
    default_kapasitas = fields.Integer(string='Kapasitas Bawaan Standar', default=2)
    bisa_extra_bed = fields.Boolean(string='Bisa Tambah Extra Bed', default=False)
    active = fields.Boolean(string='Aktif', default=True)

class MasterFasilitas(models.Model):
    _name = 'master.fasilitas'
    _description = 'Master Data Fasilitas dan Inventaris'
    _order = 'kategori_penggunaan asc, name asc'

    name = fields.Char(string='Nama Fasilitas / Barang', required=True)
    kategori_penggunaan = fields.Selection([
        ('pertemuan', 'Pertemuan'),
        ('hunian', 'Hunian'),
        ('semua', 'Semua Kategori'),
    ], string='Peruntukan Fasilitas', default='semua', required=True)
    bisa_dipinjam_terpisah = fields.Boolean(string='Inventaris Bergerak / Tambahan', default=False)
    total_stok = fields.Integer(string='Total Stok Tersedia', default=0)
    stok_terpakai_ruangan = fields.Integer(string='Stok Terpakai di Ruangan', compute='_compute_stok_terpisah')
    stok_tersedia_terpisah = fields.Integer(string='Stok Tersedia Dipinjam Terpisah', compute='_compute_stok_terpisah')
    active = fields.Boolean(string='Aktif', default=True)

    def _compute_stok_terpisah(self):
        rooms = self.env['master.ruangan'].sudo().search([('status', '!=', 'tidak_aktif')])
        used_by_name = {}
        for r in rooms:
            raw = r.fasilitas_hunian if r.tipe_ruangan == 'hunian' else r.fasilitas
            if not raw:
                continue
            multiplier = (r.jumlah_unit or r.jumlah_hunian or 1) if r.tipe_ruangan == 'hunian' else 1
            for part in raw.split(','):
                s = part.strip()
                if not s:
                    continue
                m1 = re.match(r'^(\d+)\s+(.+)$', s)
                m2 = re.match(r'^(.+?)\s*\((\d+)\)$', s)
                if m1:
                    qty = int(m1.group(1))
                    fname = m1.group(2).strip().lower()
                elif m2:
                    fname = m2.group(1).strip().lower()
                    qty = int(m2.group(2))
                else:
                    fname = s.lower()
                    qty = 1
                used_by_name[fname] = used_by_name.get(fname, 0) + (qty * multiplier)

        for rec in self:
            key = (rec.name or '').strip().lower()
            used = used_by_name.get(key, 0)
            rec.stok_terpakai_ruangan = used
            rec.stok_tersedia_terpisah = max(0, (rec.total_stok or 0) - used)

    def get_available_stock(self, start_dt=None, end_dt=None, exclude_booking_id=None):
        self.ensure_one()
        base_avail = self.stok_tersedia_terpisah
        if not start_dt or not end_dt:
            return base_avail
        domain = [
            ('fasilitas_id', '=', self.id),
            ('peminjaman_id', '!=', False),
            ('peminjaman_id.state', '=', 'approved'),
            ('peminjaman_id.tanggal_mulai', '<', end_dt),
            ('peminjaman_id.tanggal_selesai', '>', start_dt),
        ]
        if exclude_booking_id:
            domain.append(('peminjaman_id', '!=', exclude_booking_id))
        lines = self.env['peminjaman.fasilitas.line'].sudo().search(domain)
        booked_in_slot = sum(l.jumlah or 0 for l in lines)
        return max(0, base_avail - booked_in_slot)

    def update_stok_fasilitas(self):
        return True

class MasterRuangan(models.Model):
    _name = 'master.ruangan'
    _description = 'Master Data Ruangan'
    _order = 'kode asc, name asc'

    name = fields.Char(string='Nama Ruangan', required=True)
    kode = fields.Char(string='Kode Ruangan', index=True)
    tipe_ruangan = fields.Selection([
        ('pertemuan', 'Pertemuan'),
        ('hunian', 'Hunian'),
    ], string='Tipe Ruangan', default='pertemuan', required=True)

    kategori_id = fields.Many2one('master.kategori.ruangan', string='Kategori Ruangan')
    lantai = fields.Integer(string='Lantai', default=1)
    lokasi = fields.Char(string='Gedung / Lokasi Detail')
    image = fields.Binary(string='Foto Ruangan', attachment=True)

    kapasitas = fields.Integer(string='Kapasitas (Kursi / Tamu per Kamar)', default=20)
    jumlah_unit = fields.Integer(string='Jumlah Kuota Unit Fisik', default=1)

    kategori = fields.Selection([
        ('rapat', 'Ruang Rapat / Meeting'),
        ('aula', 'Aula / Hall Serbaguna'),
        ('kelas', 'Ruang Pelatihan / Kelas'),
        ('laboratorium', 'Laboratorium / Studio')
    ], string='Kategori Ruangan', default='rapat')
    fasilitas = fields.Text(string='Fasilitas Ruang Pertemuan')

    tipe_bed = fields.Char(string='Tipe Tempat Tidur / Kasur')
    kapasitas_hunian = fields.Integer(string='Maksimal Tamu per Kamar', default=2)
    jumlah_hunian = fields.Integer(string='Jumlah Kamar Tersedia', default=1)
    fasilitas_hunian = fields.Char(string='Fasilitas Kamar Hunian')

    bisa_untuk_misa = fields.Boolean(string='Dapat Digunakan untuk Misa', default=False)
    bisa_untuk_konsumsi = fields.Boolean(string='Dapat Digunakan untuk Penyajian Konsumsi', default=False)

    status = fields.Selection([
        ('tersedia', 'Tersedia'),
        ('perbaikan', 'Dalam Pemeliharaan'),
        ('tidak_aktif', 'Non-Aktif')
    ], string='Status Fisik', default='tersedia')

    color = fields.Integer(string='Indeks Warna Kalender', default=1)

    @api.onchange('tipe_ruangan')
    def _onchange_tipe_ruangan(self):
        if self.tipe_ruangan == 'hunian' and not self.kapasitas_hunian:
            self.kapasitas_hunian = 2
            self.kapasitas = 2

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('kode'):
                tipe = vals.get('tipe_ruangan', 'pertemuan')
                prefix = 'H' if tipe == 'hunian' else 'P'
                lantai = int(vals.get('lantai', 1) or 1)
                domain = [('tipe_ruangan', '=', tipe), ('lantai', '=', lantai)]
                count = self.search_count(domain) + 1
                vals['kode'] = f"{prefix}-{lantai}{count:02d}"

            if vals.get('tipe_ruangan') == 'hunian':
                kap = int(vals.get('kapasitas_hunian') or vals.get('kapasitas') or 2)
                vals['kapasitas_hunian'] = kap
                vals['kapasitas'] = kap
                if 'jumlah_hunian' in vals and vals['jumlah_hunian']:
                    vals['jumlah_unit'] = int(vals['jumlah_hunian'])
                elif 'jumlah_unit' in vals and vals['jumlah_unit']:
                    vals['jumlah_hunian'] = int(vals['jumlah_unit'])
            else:
                if 'jumlah_unit' not in vals or not vals['jumlah_unit']:
                    vals['jumlah_unit'] = 1
        return super().create(vals_list)

    def write(self, vals):
        if 'kapasitas_hunian' in vals and vals['kapasitas_hunian']:
            vals['kapasitas'] = int(vals['kapasitas_hunian'])
        if 'jumlah_hunian' in vals and vals['jumlah_hunian']:
            vals['jumlah_unit'] = int(vals['jumlah_hunian'])
        elif 'jumlah_unit' in vals and vals['jumlah_unit']:
            vals['jumlah_hunian'] = int(vals['jumlah_unit'])
        return super().write(vals)

    def check_room_availability(self, start_dt, end_dt, qty=1):
        self.ensure_one()
        Peminjaman = self.env['peminjaman.ruangan'].sudo()
        domain = [
            ('ruangan_id', '=', self.id),
            ('state', 'in', ['approved', 'to_approve']),
            ('tanggal_mulai', '<', end_dt),
            ('tanggal_selesai', '>', start_dt),
        ]
        return Peminjaman.search_count(domain) == 0

    def get_calendar_events(self):
        self.ensure_one()
        Peminjaman = self.env['peminjaman.ruangan'].sudo()
        bookings = Peminjaman.search([
            ('ruangan_id', '=', self.id),
            ('state', 'in', ['approved', 'to_approve'])
        ])
        events = []
        for b in bookings:
            events.append({
                'id': b.id,
                'title': b.name,
                'start': b.tanggal_mulai.isoformat() if b.tanggal_mulai else None,
                'end': b.tanggal_selesai.isoformat() if b.tanggal_selesai else None,
                'state': b.state,
            })
        return events