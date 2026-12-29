# -*- coding: utf-8 -*-
from datetime import datetime, timedelta, time
import base64
from urllib.parse import quote
from odoo import http, fields, _
from odoo.exceptions import ValidationError
from odoo.http import request

class WebsitePeminjamanController(http.Controller):

    @http.route(['/peminjaman/calendar', '/calendar/ketersediaan'], type='http', auth='public', website=True)
    def portal_calendar_page(self, room_id=None, **kw):
        Ruangan = request.env['master.ruangan'].sudo()
        rooms = Ruangan.search([('status', '!=', 'tidak_aktif')], order='lantai asc, kode asc, name asc')
        categories = request.env['master.kategori.ruangan'].sudo().search([], order='tipe_dasar asc, name asc')
        facilities = request.env['master.fasilitas'].sudo().search([], order='kategori_penggunaan asc, name asc')

        user = request.env.user
        is_guest = user._is_public()
        if not is_guest and kw.get('public') != '1':
            if user.has_group('base.group_system') or user.has_group('base.group_erp_manager'):
                return request.redirect('/my/admin/dashboard')

        selected_room = None
        if room_id and str(room_id).isdigit():
            selected_room = Ruangan.browse(int(room_id))
            if not selected_room.exists():
                selected_room = None

        return request.render('bsa_room_booking.public_room_calendar_page', {
            'rooms': rooms,
            'categories': categories,
            'facilities': facilities,
            'selected_room': selected_room,
            'selected_room_id': int(room_id) if room_id and str(room_id).isdigit() else None,
            'is_guest': is_guest,
            'user': user,
            'booked': kw.get('booked'),
        })

    public_calendar = portal_calendar_page

    @http.route(['/peminjaman/calendar/events', '/peminjaman/calendar_events'], type='json', auth='public', methods=['POST'])
    def get_calendar_events_json(self, room_id=None, **kw):
        domain = [('state', 'in', ['approved', 'to_approve'])]
        if room_id and str(room_id).isdigit():
            domain.append(('ruangan_id', '=', int(room_id)))

        bookings = request.env['peminjaman.ruangan'].sudo().search(domain, order='tanggal_mulai asc')
        events = []
        for b in bookings:
            if not b.tanggal_mulai or not b.tanggal_selesai:
                continue

            r_name = b.ruangan_id.name if b.ruangan_id else 'Ruangan BSA'
            r_kode = b.ruangan_id.kode if b.ruangan_id and b.ruangan_id.kode else ''
            is_approved = (b.state == 'approved')
            state_label = 'Disetujui' if is_approved else 'Menunggu Persetujuan'

            bg_color = '#4A342A' if is_approved else '#B2967D'
            border_color = '#38251C' if is_approved else '#8C6D53'

            events.append({
                'id': str(b.id),
                'title': f"[{r_kode or r_name}] {b.name}",
                'start': b.tanggal_mulai.isoformat(),
                'end': b.tanggal_selesai.isoformat(),
                'backgroundColor': bg_color,
                'borderColor': border_color,
                'textColor': '#FFFFFF',
                'extendedProps': {
                    'booking_id': b.id,
                    'event_name': b.name,
                    'room_id': b.ruangan_id.id if b.ruangan_id else False,
                    'room_name': r_name,
                    'room_code': r_kode,
                    'tipe_ruangan': b.ruangan_id.tipe_ruangan if b.ruangan_id else 'pertemuan',
                    'state': b.state,
                    'state_label': state_label,
                    'ada_misa': b.ada_misa,
                    'ada_katering': b.ada_katering,
                }
            })
        return events

    @http.route('/my/profile', type='http', auth='user', website=True)
    def my_profile_page(self, **kw):
        user = request.env.user
        Peminjaman = request.env['peminjaman.ruangan'].sudo()
        my_bookings = Peminjaman.search(
            [('peminjam_id', '=', user.id)], 
            order='create_date desc, id desc', 
            limit=20
        )
        total_count = Peminjaman.search_count([('peminjam_id', '=', user.id)])
        approved_count = Peminjaman.search_count([('peminjam_id', '=', user.id), ('state', '=', 'approved')])
        pending_count = Peminjaman.search_count([('peminjam_id', '=', user.id), ('state', '=', 'to_approve')])

        return request.render('bsa_room_booking.user_profile_page', {
            'user': user,
            'my_bookings': my_bookings,
            'total_count': total_count,
            'approved_count': approved_count,
            'pending_count': pending_count,
            'saved': kw.get('saved'),
            'booked': kw.get('booked'),
        })

    user_profile = my_profile_page

    @http.route('/my/profile/update', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def update_user_profile(
        self, 
        name=None, 
        phone=None, 
        organization=None, 
        scope='pastoral', 
        jabatan=None, 
        alamat=None, 
        password=None, 
        image_file=None, 
        **kw
    ):
        user = request.env.user
        vals = {}
        if name and name.strip():
            vals['name'] = name.strip()
        if phone is not None:
            vals['phone'] = phone.strip()
        if organization is not None:
            vals['organization'] = organization.strip()
        if scope in ('pastoral', 'umum'):
            vals['scope'] = scope
        if jabatan is not None:
            vals['jabatan'] = jabatan.strip()
        if alamat is not None:
            vals['alamat'] = alamat.strip()
        if password and password.strip():
            vals['password'] = password.strip()

        if image_file and hasattr(image_file, 'read'):
            file_data = image_file.read()
            if file_data:
                vals['image_1920'] = base64.b64encode(file_data)

        if vals:
            user.sudo().write(vals)

        return request.redirect('/my/profile?saved=1')

    update_profile = update_user_profile

    @http.route('/my/bookings', type='http', auth='user', website=True)
    def my_bookings_history(self, **kw):
        return request.redirect('/my/profile#riwayat')

    @http.route(['/peminjaman/book', '/form_booking'], type='http', auth='public', website=True)
    def form_booking_page(self, room_id=None, date=None, reorder_id=None, draft_id=None, **kw):
        user = request.env.user
        is_guest = user._is_public()
        rooms = request.env['master.ruangan'].sudo().search([('status', '=', 'tersedia')], order='lantai asc, kode asc, name asc')
        categories = request.env['master.kategori.ruangan'].sudo().search([], order='tipe_dasar asc, name asc')
        facilities_all = request.env['master.fasilitas'].sudo().search([('bisa_dipinjam_terpisah', '=', True)], order='name asc')

        draft_booking = None
        if draft_id and str(draft_id).isdigit() and not is_guest:
            db = request.env['peminjaman.ruangan'].sudo().browse(int(draft_id))
            if db.exists() and (db.peminjam_id.id == user.id or user.has_group('base.group_system')) and db.state == 'draft':
                draft_booking = db

        reorder_booking = draft_booking
        if not reorder_booking and reorder_id and str(reorder_id).isdigit():
            rb = request.env['peminjaman.ruangan'].sudo().browse(int(reorder_id))
            if rb.exists() and (not is_guest and (rb.peminjam_id.id == user.id or user.has_group('base.group_system'))):
                reorder_booking = rb

        selected_room_id = int(room_id) if room_id and str(room_id).isdigit() else (reorder_booking.ruangan_id.id if reorder_booking and reorder_booking.ruangan_id else None)
        misa_rooms = rooms.filtered(lambda r: r.bisa_untuk_misa) or rooms.filtered(lambda r: r.tipe_ruangan == 'pertemuan')
        konsumsi_rooms = rooms.filtered(lambda r: r.bisa_untuk_konsumsi) or rooms.filtered(lambda r: r.tipe_ruangan == 'pertemuan')

        return request.render('bsa_room_booking.booking_form_page', {
            'user': user,
            'is_guest': is_guest,
            'rooms': rooms,
            'misa_rooms': misa_rooms,
            'konsumsi_rooms': konsumsi_rooms,
            'categories': categories,
            'facilities_all': facilities_all,
            'selected_room_id': selected_room_id,
            'reorder_booking': reorder_booking,
            'draft_booking': draft_booking,
            'prefilled_date': date,
            'error': kw.get('error'),
            'error_msg': kw.get('error_msg'),
        })

    booking_form = form_booking_page

    @http.route('/peminjaman/book/submit', type='http', auth='public', methods=['POST'], website=True, csrf=True)
    def submit_booking(
        self,
        name=None,
        ruangan_id=None,
        tanggal_mulai=None,
        tanggal_selesai=None,
        phone=None,
        organization=None,
        jabatan=None,
        alamat=None,
        alasan=None,
        jumlah_unit=1,
        jumlah_peserta=1,
        jenis_kegiatan_lain=None,
        lingkup_kegiatan=None,
        lingkup_kegiatan_lain=None,
        butuh_hunian='0',
        hunian_ruangan_id=None,
        hunian_jumlah_kamar=0,
        hunian_jumlah_penghuni=0,
        hunian_checkin=None,
        hunian_checkout=None,
        layout_ruangan=None,
        is_recurring='0',
        tanggal_rentang_mulai=None,
        tanggal_rentang_selesai=None,
        jam_mulai=None,
        jam_selesai=None,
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
        ada_gladi='0',
        gladi_mulai=None,
        gladi_selesai=None,
        is_kegiatan_pastoral='1',
        nama_rekomendasi=None,
        jabatan_rekomendasi=None,
        surat_rekomendasi=None,
        profil_komunitas=None,
        guest_name=None,
        guest_organization=None,
        guest_scope='pastoral',
        guest_jabatan=None,
        guest_alamat=None,
        guest_email=None,
        image_file=None,
        save_to_profile=None,
        draft_id=None,
        save_as_draft='0',
        **kw
    ):
        user = request.env.user
        is_guest = user._is_public()

        if not name or not ruangan_id:
            return request.redirect('/peminjaman/book?error=1&error_msg=' + quote('Detail nama kegiatan dan pilihan ruangan wajib diisi.'))

        def _norm_dt(val):
            if not val:
                return False
            s = val.strip().replace('T', ' ')
            if len(s) == 16:
                s += ':00'
            return s

        existing_draft = None
        if draft_id and str(draft_id).isdigit() and not is_guest:
            cand = request.env['peminjaman.ruangan'].sudo().browse(int(draft_id))
            if cand.exists() and (cand.peminjam_id.id == user.id or user.has_group('base.group_system')) and cand.state == 'draft':
                existing_draft = cand

        def _save_fasilitas_lines(booking_rec):
            FasLine = request.env['peminjaman.fasilitas.line'].sudo()
            if booking_rec.fasilitas_line_ids:
                booking_rec.fasilitas_line_ids.unlink()
            for key, val in kw.items():
                if key.startswith('fasilitas_qty_') and str(val).isdigit() and int(val) > 0:
                    fac_id = int(key.replace('fasilitas_qty_', ''))
                    FasLine.create({
                        'peminjaman_id': booking_rec.id,
                        'fasilitas_id': fac_id,
                        'jumlah': int(val),
                    })

        def _find_conflict_message(room_rec, start_dt_str, end_dt_str, req_units=1, exclude_id=None, label_prefix=''):
            if not room_rec or not start_dt_str or not end_dt_str:
                return None
            if room_rec.tipe_ruangan == 'hunian':
                max_units = room_rec.jumlah_unit or room_rec.jumlah_hunian or 1
                used_units = Peminjaman._get_used_hunian_units(room_rec, start_dt_str, end_dt_str, exclude_id=exclude_id)
                if used_units + (req_units or 1) > max_units:
                    prefix = label_prefix or "Kuota kamar hunian"
                    return _(
                        "%s '%s' tidak mencukupi pada rentang waktu tersebut (tersisa %s kamar).",
                        prefix, room_rec.name, max(0, max_units - used_units)
                    )
                return None
            domain = [
                ('ruangan_id', '=', room_rec.id),
                ('state', '=', 'approved'),
                ('tanggal_mulai', '<', end_dt_str),
                ('tanggal_selesai', '>', start_dt_str),
            ]
            if exclude_id:
                domain.append(('id', '!=', exclude_id))
            if Peminjaman.search(domain, limit=1):
                return _("Jadwal bentrok: Ruangan '%s' sudah dipesan pada rentang waktu tersebut.", room_rec.name)
            return None

        try:
            now = fields.Datetime.now()
            Peminjaman = request.env['peminjaman.ruangan'].sudo()
            room_id_int = int(ruangan_id)
            room = request.env['master.ruangan'].sudo().browse(room_id_int)
            if not room.exists() or room.status != 'tersedia':
                return request.redirect('/peminjaman/book?error=1&error_msg=' + quote('Ruangan yang dipilih sedang tidak tersedia atau dalam pemeliharaan.'))

            contact_phone = phone or (kw.get('guest_phone')) or (user.phone if not is_guest else '') or ''
            if not is_guest and save_to_profile == '1':
                user_updates = {}
                if phone and phone.strip():
                    user_updates['phone'] = phone.strip()
                if organization and organization.strip():
                    user_updates['organization'] = organization.strip()
                if jabatan and jabatan.strip():
                    user_updates['jabatan'] = jabatan.strip()
                if alamat and alamat.strip():
                    user_updates['alamat'] = alamat.strip()
                if image_file and hasattr(image_file, 'read'):
                    img_data = image_file.read()
                    if img_data:
                        user_updates['image_1920'] = base64.b64encode(img_data)
                if user_updates:
                    user.sudo().write(user_updates)

            jk_list = request.httprequest.form.getlist('jenis_kegiatan')
            if 'Yang lain' in jk_list:
                jk_list = [x for x in jk_list if x != 'Yang lain']
                if jenis_kegiatan_lain and jenis_kegiatan_lain.strip():
                    jk_list.append(jenis_kegiatan_lain.strip())
            jenis_kegiatan_str = ', '.join(jk_list)

            lingkup_str = (lingkup_kegiatan or '').strip()
            if lingkup_str == 'Yang lain':
                lingkup_str = (lingkup_kegiatan_lain or '').strip() or 'Yang lain'

            trans_list = request.httprequest.form.getlist('transportasi')
            transportasi_str = ', '.join(trans_list)

            sarpras_list = request.httprequest.form.getlist('sarpras_tambahan')
            if 'Yang lain' in sarpras_list:
                sarpras_list = [x for x in sarpras_list if x != 'Yang lain']
                if sarpras_lain and sarpras_lain.strip():
                    sarpras_list.append(sarpras_lain.strip())
            sarpras_str = ', '.join(sarpras_list)

            penyajian_list = request.httprequest.form.getlist('jenis_penyajian_konsumsi')
            kategori_kon_list = request.httprequest.form.getlist('kategori_konsumsi')

            is_room_hunian = (room.tipe_ruangan == 'hunian')
            has_hunian_need = is_room_hunian or (butuh_hunian == '1')
            hun_kamar = int(hunian_jumlah_kamar or (jumlah_unit if is_room_hunian else 0) or 0)
            hun_penghuni = int(hunian_jumlah_penghuni or 0)
            hun_room_id = int(hunian_ruangan_id) if (not is_room_hunian and butuh_hunian == '1' and hunian_ruangan_id and str(hunian_ruangan_id).isdigit()) else (room_id_int if is_room_hunian else False)
            hun_ci = _norm_dt(hunian_checkin) if not is_room_hunian else _norm_dt(tanggal_mulai)
            hun_co = _norm_dt(hunian_checkout) if not is_room_hunian else _norm_dt(tanggal_selesai)

            vals_common = {
                'ruangan_id': room_id_int,
                'kontak_peminjam': contact_phone.strip(),
                'peminjam_organization': (organization.strip() if organization else (guest_organization.strip() if guest_organization else (user.organization if not is_guest else False))),
                'peminjam_jabatan': (jabatan.strip() if jabatan else (guest_jabatan.strip() if guest_jabatan else (user.jabatan if not is_guest else False))),
                'peminjam_alamat': (alamat.strip() if alamat else (guest_alamat.strip() if guest_alamat else (user.alamat if not is_guest else False))),
                'jumlah_unit': int(jumlah_unit or 1),
                'jumlah_peserta': int(jumlah_peserta or 1),
                'jenis_kegiatan': jenis_kegiatan_str or False,
                'lingkup_kegiatan': lingkup_str or False,
                'butuh_hunian': bool(has_hunian_need),
                'hunian_ruangan_id': hun_room_id,
                'hunian_jumlah_kamar': hun_kamar if has_hunian_need else 0,
                'hunian_jumlah_penghuni': hun_penghuni if has_hunian_need else 0,
                'hunian_checkin': hun_ci if has_hunian_need else False,
                'hunian_checkout': hun_co if has_hunian_need else False,
                'transportasi': transportasi_str or False,
                'gladi_mulai': _norm_dt(gladi_mulai) if (ada_gladi == '1' and gladi_mulai) else False,
                'gladi_selesai': _norm_dt(gladi_selesai) if (ada_gladi == '1' and gladi_selesai) else False,
                'sarpras_tambahan': sarpras_str or False,
                'catatan_sarpras': (catatan_sarpras or '').strip() or False,
                'layout_ruangan': layout_ruangan if layout_ruangan in ('layout_1', 'layout_2', 'layout_3', 'layout_4') else False,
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
                'alasan': (alasan or '').strip(),
                'state': 'to_approve',
            }

            if surat_rekomendasi and hasattr(surat_rekomendasi, 'read'):
                sr_data = surat_rekomendasi.read()
                if sr_data:
                    vals_common['surat_rekomendasi'] = base64.b64encode(sr_data)
            if profil_komunitas and hasattr(profil_komunitas, 'read'):
                pk_data = profil_komunitas.read()
                if pk_data:
                    vals_common['profil_komunitas'] = base64.b64encode(pk_data)

            if is_guest:
                if not (guest_name or '').strip():
                    return request.redirect('/peminjaman/book?error=1&error_msg=' + quote('Nama lengkap PIC wajib diisi.'))
                guest_photo = False
                if image_file and hasattr(image_file, 'read'):
                    guest_img = image_file.read()
                    if guest_img:
                        guest_photo = base64.b64encode(guest_img)
                if not guest_photo:
                    return request.redirect('/peminjaman/book?error=1&error_msg=' + quote('Foto diri PIC wajib diunggah.'))
                vals_common['peminjam_id'] = False
                vals_common['tipe_booking'] = 'online'
                vals_common['nama_tamu_walkin'] = guest_name.strip()
                vals_common['foto_pic'] = guest_photo

                PeminjamanGuest = request.env.get('peminjaman.guest')
                if PeminjamanGuest is not None:
                    guest_vals = dict(vals_common)
                    guest_vals.update({
                        'name': name.strip(),
                        'guest_name': (guest_name or 'Tamu Publik').strip(),
                        'guest_organization': (guest_organization or '').strip(),
                        'guest_scope': guest_scope or 'pastoral',
                        'guest_jabatan': (guest_jabatan or '').strip(),
                        'guest_alamat': (guest_alamat or '').strip(),
                        'guest_email': (guest_email or '').strip(),
                        'guest_phone': contact_phone.strip(),
                    })
                    guest_vals.pop('kontak_peminjam', None)
                    guest_vals.pop('tipe_booking', None)
                    guest_vals.pop('nama_tamu_walkin', None)
                    guest_vals.pop('peminjam_id', None)
                    guest_vals.pop('foto_pic', None)
                    try:
                        PeminjamanGuest.sudo().create(guest_vals)
                    except Exception:
                        pass
            else:
                vals_common['peminjam_id'] = user.id
                vals_common['tipe_booking'] = 'online'

            if save_as_draft == '1' and not is_guest:
                draft_vals = dict(vals_common)
                draft_vals['name'] = name.strip()
                draft_vals['state'] = 'draft'
                if is_recurring == '1' and tanggal_rentang_mulai and tanggal_rentang_selesai and jam_mulai and jam_selesai:
                    start_d = datetime.strptime(tanggal_rentang_mulai, "%Y-%m-%d").date()
                    end_d = datetime.strptime(tanggal_rentang_selesai, "%Y-%m-%d").date()
                    h_m, m_m = map(int, jam_mulai.split(':'))
                    h_s, m_s = map(int, jam_selesai.split(':'))
                    draft_vals['tanggal_mulai'] = fields.Datetime.to_string(datetime.combine(start_d, time(h_m, m_m)))
                    draft_vals['tanggal_selesai'] = fields.Datetime.to_string(datetime.combine(end_d, time(h_s, m_s)))
                    draft_vals['is_recurring'] = True
                    draft_vals['recurring_end'] = end_d
                elif tanggal_mulai and tanggal_selesai:
                    draft_vals['tanggal_mulai'] = _norm_dt(tanggal_mulai)
                    draft_vals['tanggal_selesai'] = _norm_dt(tanggal_selesai)
                else:
                    return request.redirect('/peminjaman/book?error=1&error_msg=' + quote('Waktu mulai dan waktu selesai wajib diisi untuk menyimpan Draft.'))

                if existing_draft:
                    existing_draft.write(draft_vals)
                    _save_fasilitas_lines(existing_draft)
                else:
                    rec_draft = Peminjaman.create(draft_vals)
                    _save_fasilitas_lines(rec_draft)
                return request.redirect('/my/profile?draft_saved=1#riwayat')

            def _create_extra_hunian_bookings():
                if not (not is_room_hunian and butuh_hunian == '1'):
                    return
                eh_rooms = request.httprequest.form.getlist('extra_hunian_ruangan_id')
                eh_kamars = request.httprequest.form.getlist('extra_hunian_jumlah_kamar')
                eh_penghunis = request.httprequest.form.getlist('extra_hunian_jumlah_penghuni')
                eh_cis = request.httprequest.form.getlist('extra_hunian_checkin')
                eh_cos = request.httprequest.form.getlist('extra_hunian_checkout')
                for idx, eh_rid in enumerate(eh_rooms):
                    if not (eh_rid and str(eh_rid).isdigit()):
                        continue
                    eh_ci = _norm_dt(eh_cis[idx]) if idx < len(eh_cis) and eh_cis[idx] else hun_ci
                    eh_co = _norm_dt(eh_cos[idx]) if idx < len(eh_cos) and eh_cos[idx] else hun_co
                    if not (eh_ci and eh_co):
                        continue
                    eh_kamar = int(eh_kamars[idx] or 1) if idx < len(eh_kamars) else 1
                    eh_penghuni = int(eh_penghunis[idx] or 1) if idx < len(eh_penghunis) else 1
                    eh_vals = dict(vals_common)
                    eh_vals.update({
                        'name': name.strip(),
                        'ruangan_id': int(eh_rid),
                        'tanggal_mulai': eh_ci,
                        'tanggal_selesai': eh_co,
                        'jumlah_unit': eh_kamar,
                        'jumlah_peserta': eh_penghuni,
                        'butuh_hunian': True,
                        'hunian_ruangan_id': int(eh_rid),
                        'hunian_jumlah_kamar': eh_kamar,
                        'hunian_jumlah_penghuni': eh_penghuni,
                        'hunian_checkin': eh_ci,
                        'hunian_checkout': eh_co,
                        'layout_ruangan': False,
                        'is_recurring': False,
                        'recurring_end': False,
                    })
                    Peminjaman.create(eh_vals)

            if is_recurring == '1' and tanggal_rentang_mulai and tanggal_rentang_selesai and jam_mulai and jam_selesai:
                start_d = datetime.strptime(tanggal_rentang_mulai, "%Y-%m-%d").date()
                end_d = datetime.strptime(tanggal_rentang_selesai, "%Y-%m-%d").date()
                if end_d < start_d:
                    return request.redirect('/peminjaman/book?error=1&error_msg=' + quote('Tanggal selesai pengulangan tidak boleh lebih awal dari tanggal mulai.'))

                h_m, m_m = map(int, jam_mulai.split(':'))
                h_s, m_s = map(int, jam_selesai.split(':'))
                if (h_s * 60 + m_s) <= (h_m * 60 + m_m):
                    return request.redirect('/peminjaman/book?error=1&error_msg=' + quote('Jam selesai harian harus lebih besar daripada jam mulai harian.'))

                selected_days = request.httprequest.form.getlist('hari_aktif')
                if not selected_days:
                    selected_days = ['1', '2', '3', '4', '5']
                selected_days = [int(d) for d in selected_days]

                try:
                    with request.env.cr.savepoint():
                        curr = start_d
                        created_any = False
                        first_draft_used = False
                        while curr <= end_d:
                            if (curr.weekday() + 1) in selected_days:
                                t_mulai = datetime.combine(curr, time(h_m, m_m))
                                t_selesai = datetime.combine(curr, time(h_s, m_s))
                                if t_mulai >= (now - timedelta(minutes=5)):
                                    record_vals = dict(vals_common)
                                    record_vals['name'] = f"{name.strip()} ({curr.strftime('%d/%m')})"
                                    record_vals['tanggal_mulai'] = fields.Datetime.to_string(t_mulai)
                                    record_vals['tanggal_selesai'] = fields.Datetime.to_string(t_selesai)
                                    record_vals['is_recurring'] = True
                                    record_vals['recurring_end'] = end_d
                                    if created_any and not is_room_hunian:
                                        record_vals['butuh_hunian'] = False
                                        record_vals['hunian_ruangan_id'] = False
                                        record_vals['hunian_jumlah_kamar'] = 0
                                        record_vals['hunian_jumlah_penghuni'] = 0
                                        record_vals['hunian_checkin'] = False
                                        record_vals['hunian_checkout'] = False
                                    if existing_draft and not first_draft_used:
                                        existing_draft.write(record_vals)
                                        _save_fasilitas_lines(existing_draft)
                                        first_draft_used = True
                                    else:
                                        rec_created = Peminjaman.create(record_vals)
                                        _save_fasilitas_lines(rec_created)
                                    created_any = True
                            curr += timedelta(days=1)
                        if created_any:
                            _create_extra_hunian_bookings()
                except ValidationError as ve_rec:
                    msg = str(ve_rec.args[0]) if ve_rec.args else 'Jadwal bentrok atau data peminjaman tidak valid.'
                    if not is_guest and ('bentrok' in msg.lower() or 'kuota' in msg.lower()):
                        try:
                            draft_vals = dict(vals_common)
                            draft_vals['name'] = name.strip()
                            draft_vals['tanggal_mulai'] = fields.Datetime.to_string(datetime.combine(start_d, time(h_m, m_m)))
                            draft_vals['tanggal_selesai'] = fields.Datetime.to_string(datetime.combine(end_d, time(h_s, m_s)))
                            draft_vals['is_recurring'] = True
                            draft_vals['recurring_end'] = end_d
                            draft_vals['state'] = 'draft'
                            if existing_draft:
                                existing_draft.write(draft_vals)
                                _save_fasilitas_lines(existing_draft)
                            else:
                                rec_draft = Peminjaman.create(draft_vals)
                                _save_fasilitas_lines(rec_draft)
                            return request.redirect('/my/profile?draft_conflict=1&conflict_msg=' + quote(msg) + '#riwayat')
                        except ValidationError:
                            pass
                    return request.redirect('/peminjaman/book?error=1&error_msg=' + quote(msg))

                if created_any:
                    return request.redirect('/my/profile?booked=1' if not is_guest else '/peminjaman/calendar?booked=1')
                else:
                    return request.redirect('/peminjaman/book?error=1&error_msg=' + quote('Tidak ada jadwal yang dapat dibuat pada rentang tanggal dan hari yang dipilih (pastikan waktu belum lewat).'))

            elif tanggal_mulai and tanggal_selesai:
                record_vals = dict(vals_common)
                record_vals['name'] = name.strip()
                record_vals['tanggal_mulai'] = _norm_dt(tanggal_mulai)
                record_vals['tanggal_selesai'] = _norm_dt(tanggal_selesai)

                pre_conflict = _find_conflict_message(
                    room,
                    record_vals['tanggal_mulai'],
                    record_vals['tanggal_selesai'],
                    req_units=int(jumlah_unit or 1),
                    exclude_id=existing_draft.id if existing_draft else None,
                )
                if not pre_conflict and not is_room_hunian and butuh_hunian == '1' and hun_room_id:
                    hun_room_rec = request.env['master.ruangan'].sudo().browse(hun_room_id)
                    if not hun_room_rec.exists() or hun_room_rec.status != 'tersedia':
                        return request.redirect('/peminjaman/book?error=1&error_msg=' + quote('Kamar hunian tambahan yang dipilih sedang tidak tersedia atau dalam pemeliharaan.'))
                    if hun_ci and hun_co:
                        pre_conflict = _find_conflict_message(
                            hun_room_rec,
                            hun_ci,
                            hun_co,
                            req_units=(hun_kamar or 1),
                            exclude_id=existing_draft.id if existing_draft else None,
                            label_prefix='Kuota kamar hunian tambahan',
                        )
                if pre_conflict:
                    if not is_guest:
                        draft_vals = dict(record_vals)
                        draft_vals['state'] = 'draft'
                        if existing_draft:
                            existing_draft.write(draft_vals)
                            _save_fasilitas_lines(existing_draft)
                        else:
                            rec_draft = Peminjaman.create(draft_vals)
                            _save_fasilitas_lines(rec_draft)
                        return request.redirect('/my/profile?draft_conflict=1&conflict_msg=' + quote(str(pre_conflict)) + '#riwayat')
                    return request.redirect('/peminjaman/book?error=1&error_msg=' + quote(str(pre_conflict)))

                try:
                    with request.env.cr.savepoint():
                        if existing_draft:
                            existing_draft.write(record_vals)
                            created_main = existing_draft
                        else:
                            created_main = Peminjaman.create(record_vals)

                        _save_fasilitas_lines(created_main)
                        _create_extra_hunian_bookings()

                        extra_rooms = request.httprequest.form.getlist('extra_ruangan_id')
                        extra_names = request.httprequest.form.getlist('extra_name')
                        extra_pesertas = request.httprequest.form.getlist('extra_jumlah_peserta')
                        extra_starts = request.httprequest.form.getlist('extra_tanggal_mulai')
                        extra_ends = request.httprequest.form.getlist('extra_tanggal_selesai')
                        extra_layouts = request.httprequest.form.getlist('extra_layout_ruangan')
                        extra_units = request.httprequest.form.getlist('extra_jumlah_unit')
                        extra_alasans = request.httprequest.form.getlist('extra_alasan')

                        for idx, ex_room in enumerate(extra_rooms):
                            if ex_room and str(ex_room).isdigit():
                                ex_start = _norm_dt(extra_starts[idx]) if idx < len(extra_starts) else False
                                ex_end = _norm_dt(extra_ends[idx]) if idx < len(extra_ends) else False
                                if ex_start and ex_end:
                                    ex_vals = dict(vals_common)
                                    ex_vals['ruangan_id'] = int(ex_room)
                                    ex_vals['name'] = (extra_names[idx].strip() if idx < len(extra_names) and extra_names[idx].strip() else name.strip())
                                    ex_vals['jumlah_peserta'] = int(extra_pesertas[idx] or 1) if idx < len(extra_pesertas) else int(jumlah_peserta or 1)
                                    ex_vals['tanggal_mulai'] = ex_start
                                    ex_vals['tanggal_selesai'] = ex_end
                                    if idx < len(extra_layouts) and extra_layouts[idx] in ('layout_1', 'layout_2', 'layout_3', 'layout_4'):
                                        ex_vals['layout_ruangan'] = extra_layouts[idx]
                                    else:
                                        ex_vals['layout_ruangan'] = False
                                    if idx < len(extra_units) and extra_units[idx]:
                                        ex_vals['jumlah_unit'] = int(extra_units[idx] or 1)
                                    if idx < len(extra_alasans) and extra_alasans[idx].strip():
                                        ex_vals['alasan'] = extra_alasans[idx].strip()
                                    Peminjaman.create(ex_vals)
                except ValidationError as ve_single:
                    msg = str(ve_single.args[0]) if ve_single.args else 'Jadwal bentrok atau data peminjaman tidak valid.'
                    if not is_guest and ('bentrok' in msg.lower() or 'kuota' in msg.lower()):
                        try:
                            draft_vals = dict(record_vals)
                            draft_vals['state'] = 'draft'
                            if existing_draft:
                                existing_draft.write(draft_vals)
                                _save_fasilitas_lines(existing_draft)
                            else:
                                rec_draft = Peminjaman.create(draft_vals)
                                _save_fasilitas_lines(rec_draft)
                            return request.redirect('/my/profile?draft_conflict=1&conflict_msg=' + quote(msg) + '#riwayat')
                        except ValidationError:
                            pass
                    return request.redirect('/peminjaman/book?error=1&error_msg=' + quote(msg))

                return request.redirect('/my/profile?booked=1' if not is_guest else '/peminjaman/calendar?booked=1')

        except ValidationError as ve:
            msg = str(ve.args[0]) if ve.args else 'Jadwal bentrok atau data peminjaman tidak valid.'
            return request.redirect('/peminjaman/book?error=1&error_msg=' + quote(msg))
        except Exception as e:
            msg = str(e) if str(e) else 'Terjadi kesalahan saat memproses pengajuan peminjaman.'
            return request.redirect('/peminjaman/book?error=1&error_msg=' + quote(msg))

        return request.redirect('/peminjaman/book')

    booking_submit = submit_booking

PeminjamanCalendarController = WebsitePeminjamanController

try:
    from odoo.addons.auth_signup.controllers.main import AuthSignupHome as HomeClass
except ImportError:
    from odoo.addons.web.controllers.home import Home as HomeClass

class BSALoginRedirectHome(HomeClass):

    def _is_inactive_login(self, login_val):
        login_clean = (login_val or '').strip()
        if not login_clean:
            return False
        return bool(
            request.env['res.users'].sudo().with_context(active_test=False).search(
                [('login', '=ilike', login_clean), ('active', '=', False)],
                limit=1
            )
        )

    @http.route('/web/login', type='http', auth="none")
    def web_login(self, *args, **kw):
        response = super().web_login(*args, **kw)
        if request.params.get('login_success') and request.session.uid:
            user = request.env['res.users'].sudo().browse(request.session.uid)
            is_admin = user.has_group('base.group_system') or user.has_group('base.group_erp_manager')
            redirect = request.params.get('redirect')
            if is_admin:
                if not redirect or redirect in ('/web', '/web#', '/web/login_successful', '/my', '/my/home', '/peminjaman/calendar') or (isinstance(redirect, str) and redirect.startswith('/peminjaman/calendar')):
                    return request.redirect('/my/admin/dashboard')
            else:
                if not redirect or redirect in ('/web', '/web#', '/web/login_successful', '/my', '/my/home'):
                    return request.redirect('/peminjaman/calendar')
        elif request.httprequest.method == 'POST' and hasattr(response, 'qcontext') and response.qcontext.get('error'):
            login_val = request.params.get('login') or kw.get('login')
            if self._is_inactive_login(login_val):
                response.qcontext['error'] = _(
                    "Akun Anda sedang ditangguhkan (nonaktif). Silakan hubungi Administrator Kompleks BSA untuk mengaktifkan kembali akses akun Anda."
                )
        return response

    @http.route('/web/reset_password', type='http', auth='public', website=True, sitemap=False)
    def web_auth_reset_password(self, *args, **kw):
        response = super().web_auth_reset_password(*args, **kw)
        if request.httprequest.method == 'POST' and hasattr(response, 'qcontext') and response.qcontext.get('error'):
            login_val = request.params.get('login') or kw.get('login')
            if self._is_inactive_login(login_val):
                response.qcontext['error'] = _(
                    "Akun Anda sedang ditangguhkan (nonaktif) sehingga tidak dapat melakukan reset kata sandi. Silakan hubungi Administrator Kompleks BSA untuk mengaktifkan kembali akses akun Anda."
                )
        return response

    def _login_redirect(self, uid, redirect=None):
        user = request.env['res.users'].sudo().browse(uid)
        is_admin = user.has_group('base.group_system') or user.has_group('base.group_erp_manager')
        if is_admin:
            if not redirect or redirect in ('/web', '/web#', '/web/login_successful', '/my', '/my/home', '/peminjaman/calendar') or (isinstance(redirect, str) and redirect.startswith('/peminjaman/calendar')):
                redirect = '/my/admin/dashboard'
        else:
            if not redirect or redirect in ('/web', '/web#', '/web/login_successful', '/my', '/my/home'):
                redirect = '/peminjaman/calendar'
        return super()._login_redirect(uid, redirect=redirect)