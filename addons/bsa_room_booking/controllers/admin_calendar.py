# -*- coding: utf-8 -*-
from odoo import http, fields
from odoo.http import request
from odoo.exceptions import ValidationError
from datetime import datetime, timedelta, time
from urllib.parse import quote
import base64
from .admin_portal import BSAAdminBase

class BSAAdminCalendarController(BSAAdminBase):

    @http.route('/my/admin/calendar', type='http', auth='user', website=True)
    def admin_calendar(self, **kw):
        self._check_admin_access()
        rooms = request.env['master.ruangan'].sudo().search([('status', '=', 'tersedia')], order='lantai asc, name asc')
        misa_rooms = rooms.filtered(lambda r: r.bisa_untuk_misa) or rooms.filtered(lambda r: r.tipe_ruangan == 'pertemuan')
        konsumsi_rooms = rooms.filtered(lambda r: r.bisa_untuk_konsumsi) or rooms.filtered(lambda r: r.tipe_ruangan == 'pertemuan')
        facilities_all = request.env['master.fasilitas'].sudo().search([('bisa_dipinjam_terpisah', '=', True)], order='name asc')
        values = self._get_common_values('admin_calendar')
        values.update({
            'rooms': rooms,
            'misa_rooms': misa_rooms,
            'konsumsi_rooms': konsumsi_rooms,
            'facilities_all': facilities_all,
            'action_feedback': self._build_action_feedback(kw),
        })
        return request.render('bsa_room_booking.admin_calendar_template', values)

    @http.route('/my/admin/calendar/events', type='json', auth='user')
    def admin_calendar_events(self, **kw):
        self._check_admin_access()
        bookings = request.env['peminjaman.ruangan'].sudo().search([('state', '!=', 'draft')])
        events = []

        status_colors = {
            'draft': '#B2967D',
            'to_approve': '#8C6D58',
            'approved': '#4A342A',
            'rejected': '#7A3E3E',
        }

        for b in bookings:
            if not b.tanggal_mulai or not b.tanggal_selesai:
                continue

            room_name = b.ruangan_id.name if b.ruangan_id else 'Ruangan'
            room_kode = b.ruangan_id.kode if b.ruangan_id and b.ruangan_id.kode else 'ROOM'
            room_id = b.ruangan_id.id if b.ruangan_id else 0
            room_tipe = b.ruangan_id.tipe_ruangan if b.ruangan_id else 'pertemuan'
            peminjam_label = b.nama_pemohon or '-'
            org_label = b.peminjam_id.organization if (b.peminjam_id and b.tipe_booking != 'walk_in' and b.peminjam_id.organization) else ''
            jabatan_label = b.peminjam_id.jabatan if (b.peminjam_id and b.tipe_booking != 'walk_in' and b.peminjam_id.jabatan) else ''
            layout_label = dict(b._fields['layout_ruangan'].selection).get(b.layout_ruangan, '') if b.layout_ruangan else ''
            fas_tambahan = ', '.join(f"{fl.fasilitas_id.name} ({fl.jumlah})" for fl in b.fasilitas_line_ids if fl.fasilitas_id)

            start_iso = b.tanggal_mulai.strftime('%Y-%m-%dT%H:%M:%S')
            end_iso = b.tanggal_selesai.strftime('%Y-%m-%dT%H:%M:%S')

            state_label = 'Draft'
            try:
                state_label = dict(b._fields['state'].selection).get(b.state, b.state or 'draft')
            except Exception:
                state_label = b.state or 'draft'

            events.append({
                'id': b.id,
                'title': f"[{room_name}] {b.name or 'Peminjaman'}",
                'start': start_iso,
                'end': end_iso,
                'backgroundColor': status_colors.get(b.state, '#4A342A'),
                'borderColor': status_colors.get(b.state, '#4A342A'),
                'textColor': '#FFFFFF',
                'extendedProps': {
                    'booking_id': b.id,
                    'name': b.name or '',
                    'peminjam': peminjam_label,
                    'organization': org_label,
                    'jabatan': jabatan_label,
                    'kontak': b.kontak_peminjam or '-',
                    'tipe_booking': 'Walk-In / Telepon' if b.tipe_booking == 'walk_in' else 'Online Portal',
                'is_walkin': b.tipe_booking == 'walk_in',
                    'ruangan_id': room_id,
                    'ruangan': room_name,
                    'ruangan_kode': room_kode,
                    'ruangan_tipe': room_tipe,
                    'ruangan_kapasitas': b.ruangan_id.kapasitas if b.ruangan_id else 0,
                    'jumlah_unit': b.jumlah_unit or 1,
                    'layout_label': layout_label,
                    'fasilitas_tambahan': fas_tambahan,
                    'detail_url': f"/my/admin/booking/{b.id}",
                    'status': state_label,
                    'state_raw': b.state or 'draft',
                    'alasan': b.alasan or '-',
                    'catatan_penolakan': b.catatan_penolakan or '',
                    'start_formatted': b.tanggal_mulai.strftime('%d %b %Y, %H:%M'),
                    'end_formatted': b.tanggal_selesai.strftime('%d %b %Y, %H:%M'),
                    'hours_formatted': f"{b.tanggal_mulai.strftime('%H:%M')} - {b.tanggal_selesai.strftime('%H:%M')}",
                    'nama_rekomendasi': b.nama_rekomendasi or '-',
                    'jabatan_rekomendasi': b.jabatan_rekomendasi or '-',
                    'ada_misa': bool(b.ada_misa),
                    'misa_text': ('Ya (' + (b.nama_pastor or 'Pastor') + ')') if b.ada_misa else 'Tidak',
                    'ada_katering': bool(b.ada_katering),
                    'tempat_konsumsi': b.tempat_konsumsi or '',
                    'katering_text': ('Ya (' + (b.tempat_konsumsi or '-') + ')') if b.ada_katering else 'Tidak',
                }
            })
        return events

    @http.route('/my/admin/calendar/date_bookings', type='json', auth='user')
    def admin_date_bookings(self, date_str=None, **kw):
        self._check_admin_access()
        if not date_str:
            return []
        Peminjaman = request.env['peminjaman.ruangan'].sudo()
        try:
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except Exception:
            return []

        day_start = datetime.combine(target_date, time.min)
        day_end = datetime.combine(target_date, time.max)

        domain = [
            ('state', '!=', 'draft'),
            ('tanggal_mulai', '<=', fields.Datetime.to_string(day_end)),
            ('tanggal_selesai', '>=', fields.Datetime.to_string(day_start)),
        ]
        bookings = Peminjaman.search(domain, order='tanggal_mulai asc')
        results = []
        for b in bookings:
            if not b.tanggal_mulai or not b.tanggal_selesai:
                continue

            room_name = b.ruangan_id.name if b.ruangan_id else 'Ruangan'
            room_kode = b.ruangan_id.kode if b.ruangan_id and b.ruangan_id.kode else 'ROOM'
            room_id = b.ruangan_id.id if b.ruangan_id else 0
            room_tipe = b.ruangan_id.tipe_ruangan if b.ruangan_id else 'pertemuan'
            peminjam_nama = b.nama_pemohon or '-'
            org_label = b.peminjam_id.organization if (b.peminjam_id and b.tipe_booking != 'walk_in' and b.peminjam_id.organization) else ''
            jabatan_label = b.peminjam_id.jabatan if (b.peminjam_id and b.tipe_booking != 'walk_in' and b.peminjam_id.jabatan) else ''
            layout_label = dict(b._fields['layout_ruangan'].selection).get(b.layout_ruangan, '') if b.layout_ruangan else ''
            fas_tambahan = ', '.join(f"{fl.fasilitas_id.name} ({fl.jumlah})" for fl in b.fasilitas_line_ids if fl.fasilitas_id)

            state_label = 'Draft'
            try:
                state_label = dict(b._fields['state'].selection).get(b.state, b.state or 'draft')
            except Exception:
                state_label = b.state or 'draft'

            results.append({
                'id': b.id,
                'name': b.name or '',
                'ruangan_id': room_id,
                'ruangan_name': room_name,
                'ruangan_kode': room_kode,
                'ruangan_tipe': room_tipe,
                'ruangan_kapasitas': b.ruangan_id.kapasitas if b.ruangan_id else 0,
                'ruangan_lantai': b.ruangan_id.lantai if b.ruangan_id else 1,
                'jumlah_unit': b.jumlah_unit or 1,
                'layout_label': layout_label,
                'fasilitas_tambahan': fas_tambahan,
                'detail_url': f"/my/admin/booking/{b.id}",
                'peminjam': peminjam_nama,
                'organization': org_label,
                'jabatan': jabatan_label,
                'kontak': b.kontak_peminjam or '-',
                'tipe_booking': 'Walk-In / Telepon' if b.tipe_booking == 'walk_in' else 'Online Portal',
                'is_walkin': b.tipe_booking == 'walk_in',
                'tanggal_mulai': fields.Datetime.to_string(b.tanggal_mulai),
                'tanggal_selesai': fields.Datetime.to_string(b.tanggal_selesai),
                'start_formatted': b.tanggal_mulai.strftime('%d %b %Y, %H:%M'),
                'end_formatted': b.tanggal_selesai.strftime('%d %b %Y, %H:%M'),
                'hours_formatted': f"{b.tanggal_mulai.strftime('%H:%M')} - {b.tanggal_selesai.strftime('%H:%M')}",
                'state': b.state or 'draft',
                'state_label': state_label,
                'alasan': b.alasan or '-',
                'catatan_penolakan': b.catatan_penolakan or '',
                'nama_rekomendasi': b.nama_rekomendasi or '-',
                'jabatan_rekomendasi': b.jabatan_rekomendasi or '-',
                'ada_misa': bool(b.ada_misa),
                'misa_text': ('Ya (' + (b.nama_pastor or 'Pastor') + ')') if b.ada_misa else 'Tidak',
                'ada_katering': bool(b.ada_katering),
                'tempat_konsumsi': b.tempat_konsumsi or '',
                'katering_text': ('Ya (' + (b.tempat_konsumsi or '-') + ')') if b.ada_katering else 'Tidak',
            })
        return results

    @http.route('/my/admin/booking/direct_create', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def admin_direct_booking(
        self,
        name=None,
        ruangan_id=None,
        tanggal_mulai=None,
        tanggal_selesai=None,
        peminjam_nama=None,
        peminjam_telepon=None,
        peminjam_organization=None,
        peminjam_jabatan=None,
        peminjam_alamat=None,
        jumlah_peserta=1,
        lingkup_kegiatan=None,
        lingkup_kegiatan_lain=None,
        jenis_kegiatan_lain=None,
        alasan=None,
        is_recurring='0',
        tanggal_rentang_mulai=None,
        tanggal_rentang_selesai=None,
        jam_mulai=None,
        jam_selesai=None,
        jumlah_unit=1,
        layout_ruangan='layout_1',
        butuh_hunian='0',
        hunian_ruangan_id=None,
        hunian_jumlah_kamar=0,
        hunian_jumlah_penghuni=0,
        hunian_checkin=None,
        hunian_checkout=None,
        ada_gladi='0',
        gladi_mulai=None,
        gladi_selesai=None,
        ada_misa='0',
        waktu_misa=None,
        nama_pastor=None,
        tempat_misa=None,
        ada_katering='0',
        sumber_katering=None,
        tempat_konsumsi=None,
        catatan_konsumsi=None,
        sarpras_lain=None,
        catatan_sarpras=None,
        is_kegiatan_pastoral='1',
        nama_rekomendasi=None,
        jabatan_rekomendasi=None,
        surat_rekomendasi=None,
        profil_komunitas=None,
        redirect_url='/my/admin/calendar',
        **kw
    ):
        self._check_admin_access()
        if not name or not ruangan_id:
            return request.redirect(redirect_url)

        def _norm_dt(val):
            if not val:
                return False
            s = val.strip().replace('T', ' ')
            if len(s) == 16:
                s += ':00'
            return s

        Peminjaman = request.env['peminjaman.ruangan'].sudo()
        room_id_int = int(ruangan_id)
        room = request.env['master.ruangan'].sudo().browse(room_id_int)
        now = fields.Datetime.now()
        deskripsi = (alasan or '').strip()

        jk_list = request.httprequest.form.getlist('jenis_kegiatan')
        if 'Yang lain' in jk_list:
            jk_list = [x for x in jk_list if x != 'Yang lain']
            if jenis_kegiatan_lain and jenis_kegiatan_lain.strip():
                jk_list.append(jenis_kegiatan_lain.strip())

        lingkup_str = (lingkup_kegiatan or '').strip()
        if lingkup_str == 'Yang lain':
            lingkup_str = (lingkup_kegiatan_lain or '').strip() or 'Yang lain'

        trans_list = request.httprequest.form.getlist('transportasi')
        sarpras_list = request.httprequest.form.getlist('sarpras_tambahan')
        if 'Yang lain' in sarpras_list:
            sarpras_list = [x for x in sarpras_list if x != 'Yang lain']
            if sarpras_lain and sarpras_lain.strip():
                sarpras_list.append(sarpras_lain.strip())

        penyajian_list = request.httprequest.form.getlist('jenis_penyajian_konsumsi')
        kategori_kon_list = request.httprequest.form.getlist('kategori_konsumsi')

        is_room_hunian = (room.tipe_ruangan == 'hunian')
        has_hunian_need = is_room_hunian or (butuh_hunian == '1')
        hun_kamar = int(hunian_jumlah_kamar or (jumlah_unit if is_room_hunian else 0) or 0)
        hun_penghuni = int(hunian_jumlah_penghuni or 0)
        hun_room_id = int(hunian_ruangan_id) if (not is_room_hunian and butuh_hunian == '1' and hunian_ruangan_id and str(hunian_ruangan_id).isdigit()) else (room_id_int if is_room_hunian else False)
        hun_ci = _norm_dt(hunian_checkin) if not is_room_hunian else _norm_dt(tanggal_mulai)
        hun_co = _norm_dt(hunian_checkout) if not is_room_hunian else _norm_dt(tanggal_selesai)

        base_vals = {
            'ruangan_id': room_id_int,
            'peminjam_id': request.env.user.id,
            'tipe_booking': 'walk_in',
            'nama_tamu_walkin': peminjam_nama.strip() if peminjam_nama else 'Tamu Walk-In',
            'kontak_peminjam': peminjam_telepon.strip() if peminjam_telepon else '',
            'peminjam_organization': (peminjam_organization or '').strip() or False,
            'peminjam_jabatan': (peminjam_jabatan or '').strip() or False,
            'peminjam_alamat': (peminjam_alamat or '').strip() or False,
            'jumlah_unit': int(jumlah_unit or 1),
            'jumlah_peserta': int(jumlah_peserta or 1),
            'jenis_kegiatan': ', '.join(jk_list) or False,
            'lingkup_kegiatan': lingkup_str or False,
            'layout_ruangan': layout_ruangan if (not is_room_hunian and layout_ruangan in ('layout_1', 'layout_2', 'layout_3', 'layout_4')) else False,
            'butuh_hunian': bool(has_hunian_need),
            'hunian_ruangan_id': hun_room_id,
            'hunian_jumlah_kamar': hun_kamar if has_hunian_need else 0,
            'hunian_jumlah_penghuni': hun_penghuni if has_hunian_need else 0,
            'hunian_checkin': hun_ci if has_hunian_need else False,
            'hunian_checkout': hun_co if has_hunian_need else False,
            'transportasi': ', '.join(trans_list) or False,
            'gladi_mulai': _norm_dt(gladi_mulai) if (ada_gladi == '1' and gladi_mulai) else False,
            'gladi_selesai': _norm_dt(gladi_selesai) if (ada_gladi == '1' and gladi_selesai) else False,
            'sarpras_tambahan': ', '.join(sarpras_list) or False,
            'catatan_sarpras': (catatan_sarpras or '').strip() or False,
            'ada_misa': (ada_misa == '1'),
            'waktu_misa': _norm_dt(waktu_misa) if (ada_misa == '1' and waktu_misa) else False,
            'nama_pastor': nama_pastor.strip() if (ada_misa == '1' and nama_pastor) else False,
            'tempat_misa': (tempat_misa or '').strip() if (ada_misa == '1' and tempat_misa) else False,
            'ada_katering': (ada_katering == '1'),
            'sumber_katering': sumber_katering if (ada_katering == '1' and sumber_katering in ('catering_bsa', 'catering_luar')) else False,
            'jenis_penyajian_konsumsi': (', '.join(penyajian_list) or False) if (ada_katering == '1') else False,
            'kategori_konsumsi': (', '.join(kategori_kon_list) or False) if (ada_katering == '1') else False,
            'tempat_konsumsi': (tempat_konsumsi or '').strip() if (ada_katering == '1' and tempat_konsumsi) else False,
            'catatan_konsumsi': (catatan_konsumsi or '').strip() if (ada_katering == '1' and catatan_konsumsi) else False,
            'is_kegiatan_pastoral': (is_kegiatan_pastoral == '1'),
            'nama_rekomendasi': (nama_rekomendasi or '').strip() or False,
            'jabatan_rekomendasi': (jabatan_rekomendasi or '').strip() or False,
            'alasan': deskripsi,
            'state': 'approved',
        }

        if surat_rekomendasi and hasattr(surat_rekomendasi, 'read'):
            sr_data = surat_rekomendasi.read()
            if sr_data:
                base_vals['surat_rekomendasi'] = base64.b64encode(sr_data)
        if profil_komunitas and hasattr(profil_komunitas, 'read'):
            pk_data = profil_komunitas.read()
            if pk_data:
                base_vals['profil_komunitas'] = base64.b64encode(pk_data)

        created_rec = None
        try:
            with request.env.cr.savepoint():
                if is_recurring == '1' and tanggal_rentang_mulai and tanggal_rentang_selesai and jam_mulai and jam_selesai:
                    start_d = datetime.strptime(tanggal_rentang_mulai, "%Y-%m-%d").date()
                    end_d = datetime.strptime(tanggal_rentang_selesai, "%Y-%m-%d").date()
                    if end_d < start_d:
                        raise ValidationError(_("Tanggal selesai pengulangan tidak boleh lebih awal dari tanggal mulai."))

                    h_m, m_m = map(int, jam_mulai.split(':'))
                    h_s, m_s = map(int, jam_selesai.split(':'))
                    if (h_s * 60 + m_s) <= (h_m * 60 + m_m):
                        raise ValidationError(_("Jam selesai harian harus lebih besar daripada jam mulai harian."))

                    selected_days = request.httprequest.form.getlist('hari_aktif')
                    if not selected_days:
                        selected_days = ['1', '2', '3', '4', '5']
                    selected_days = [int(d) for d in selected_days]

                    curr = start_d
                    while curr <= end_d:
                        if (curr.weekday() + 1) in selected_days:
                            t_mulai = datetime.combine(curr, time(h_m, m_m))
                            t_selesai = datetime.combine(curr, time(h_s, m_s))
                            if t_mulai >= (now - timedelta(minutes=5)):
                                record_vals = dict(base_vals)
                                record_vals.update({
                                    'name': f"{name.strip()} ({curr.strftime('%d/%m')})",
                                    'is_recurring': True,
                                    'recurring_end': end_d,
                                    'tanggal_mulai': fields.Datetime.to_string(t_mulai),
                                    'tanggal_selesai': fields.Datetime.to_string(t_selesai),
                                })
                                created_rec = Peminjaman.create(record_vals)
                        curr += timedelta(days=1)

                elif tanggal_mulai and tanggal_selesai:
                    record_vals = dict(base_vals)
                    record_vals.update({
                        'name': name.strip(),
                        'is_recurring': False,
                        'tanggal_mulai': _norm_dt(tanggal_mulai),
                        'tanggal_selesai': _norm_dt(tanggal_selesai),
                    })
                    created_rec = Peminjaman.create(record_vals)

                    FasLine = request.env['peminjaman.fasilitas.line'].sudo()
                    for key, val in kw.items():
                        if key.startswith('fasilitas_qty_') and str(val).isdigit() and int(val) > 0:
                            fac_id = int(key.replace('fasilitas_qty_', ''))
                            FasLine.create({
                                'peminjaman_id': created_rec.id,
                                'fasilitas_id': fac_id,
                                'jumlah': int(val),
                            })

            if created_rec:
                sep = '&' if '?' in redirect_url else '?'
                return request.redirect(f"{redirect_url}{sep}action_done=approved&action_booking_id={created_rec.id}")
        except ValidationError as ve:
            msg = str(ve.args[0]) if ve.args else 'Jadwal bentrok atau data peminjaman tidak valid.'
            sep = '&' if '?' in redirect_url else '?'
            return request.redirect(f"{redirect_url}{sep}action_done=conflict&action_booking_id=0&action_msg={quote(msg)}")
        except Exception:
            pass

        return request.redirect(redirect_url)