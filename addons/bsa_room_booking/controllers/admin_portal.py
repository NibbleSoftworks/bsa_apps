# -*- coding: utf-8 -*-
from odoo import http, fields, _
from odoo.http import request
from odoo.exceptions import AccessError, ValidationError
from datetime import datetime, timedelta, time, date
from urllib.parse import quote
import base64

class BSAAdminBase(http.Controller):

    def _check_admin_access(self):
        user = request.env.user
        if not user.has_group('base.group_system') and not user.has_group('base.group_erp_manager'):
            raise AccessError(_("Akses ditolak: Halaman ini khusus Administrator."))

    def _get_common_values(self, page_name):
        Peminjaman = request.env['peminjaman.ruangan'].sudo()
        pending_count = Peminjaman.search_count([('state', '=', 'to_approve')])
        return {
            'page_name': page_name,
            'pending_count': pending_count,
        }

    def _build_wa_url(self, booking, action_type='approved'):
        raw_phone = booking.kontak_peminjam or (booking.peminjam_id.phone if booking.peminjam_id else '') or ''
        clean_phone = ''.join(ch for ch in raw_phone if ch.isdigit())
        if clean_phone.startswith('0'):
            clean_phone = '62' + clean_phone[1:]
        if not clean_phone:
            return ''
        peminjam_name = (booking.nama_pemohon or 'Bapak/Ibu')
        room_name = booking.ruangan_id.name if booking.ruangan_id else '-'
        if action_type == 'approved':
            msg = (
                f"Halo {peminjam_name}, pengajuan peminjaman ruangan '{booking.name}' "
                f"di {room_name} telah DISETUJUI. Terima kasih."
            )
        else:
            msg = (
                f"Halo {peminjam_name}, mohon maaf pengajuan peminjaman ruangan '{booking.name}' "
                f"di {room_name} belum dapat disetujui."
            )
            if booking.catatan_penolakan:
                msg += f" Alasan: {booking.catatan_penolakan}"
        return f"https://wa.me/{clean_phone}?text={quote(msg)}"

    def _build_action_feedback(self, kw):
        action_done = kw.get('action_done')
        booking_id = kw.get('action_booking_id')
        if action_done not in ('approved', 'rejected', 'conflict'):
            return None
        if action_done == 'conflict' and str(booking_id or '0') == '0':
            return {
                'type': 'conflict',
                'booking_id': 0,
                'booking_name': 'Peminjaman Langsung',
                'room_name': '-',
                'peminjam_name': '-',
                'wa_url': '',
                'msg': kw.get('action_msg') or '',
                'csrf_token': request.csrf_token(),
            }
        if not booking_id or not str(booking_id).isdigit():
            return None
        booking = request.env['peminjaman.ruangan'].sudo().browse(int(booking_id))
        if not booking.exists():
            return None
        peminjam_name = (booking.nama_pemohon or '-')
        return {
            'type': action_done,
            'booking_id': booking.id,
            'booking_name': booking.name or '-',
            'room_name': booking.ruangan_id.name if booking.ruangan_id else '-',
            'peminjam_name': peminjam_name,
            'wa_url': self._build_wa_url(booking, action_done if action_done != 'conflict' else 'rejected'),
            'msg': kw.get('action_msg') or '',
            'csrf_token': request.csrf_token(),
        }

class BSAAdminPortalController(BSAAdminBase):

    @http.route('/my/admin/dashboard', type='http', auth='user', website=True)
    def admin_dashboard(self, **kw):
        self._check_admin_access()

        Peminjaman = request.env['peminjaman.ruangan'].sudo()
        Ruangan = request.env['master.ruangan'].sudo()
        Users = request.env['res.users'].sudo().with_context(active_test=False)

        total_rooms = Ruangan.search_count([('status', '!=', 'tidak_aktif')])
        pending_count = Peminjaman.search_count([('state', '=', 'to_approve')])
        approved_count = Peminjaman.search_count([('state', '=', 'approved')])
        total_users = Users.search_count([('active', '=', True)])

        today_start = datetime.combine(date.today(), time.min)
        today_end = datetime.combine(date.today(), time.max)
        booked_rooms_today = Peminjaman.search([
            ('state', '=', 'approved'),
            ('tanggal_mulai', '<=', fields.Datetime.to_string(today_end)),
            ('tanggal_selesai', '>=', fields.Datetime.to_string(today_start)),
        ]).mapped('ruangan_id')

        occupancy_rate = 0
        if total_rooms > 0:
            occupancy_rate = round((len(set(booked_rooms_today.ids)) / total_rooms) * 100)

        pending_bookings = Peminjaman.search([('state', '=', 'to_approve')], order='tanggal_mulai asc', limit=6)
        recent_bookings = Peminjaman.search([('state', '!=', 'draft')], order='create_date desc', limit=8)

        values = self._get_common_values('admin_dashboard')
        values.update({
            'total_rooms': total_rooms,
            'approved_count': approved_count,
            'total_users': total_users,
            'occupancy_rate': occupancy_rate,
            'pending_bookings': pending_bookings,
            'recent_bookings': recent_bookings,
            'action_feedback': self._build_action_feedback(kw),
        })
        return request.render('bsa_room_booking.admin_dashboard_template', values)

    @http.route('/my/admin/approvals', type='http', auth='user', website=True)
    def admin_approvals(self, status='to_approve', room_id=None, search=None, **kw):
        self._check_admin_access()
        Peminjaman = request.env['peminjaman.ruangan'].sudo()
        Ruangan = request.env['master.ruangan'].sudo()

        domain = []
        if status and status != 'all':
            domain.append(('state', '=', status))
        else:
            domain.append(('state', '!=', 'draft'))
        if room_id and str(room_id).isdigit():
            domain.append(('ruangan_id', '=', int(room_id)))
        if search and search.strip():
            s = search.strip()
            domain.append('|')
            domain.append(('name', 'ilike', s))
            domain.append(('nama_tamu_walkin', 'ilike', s))

        bookings = Peminjaman.search(domain, order='create_date asc, id asc')
        rooms = Ruangan.search([('status', '!=', 'tidak_aktif')], order='lantai asc, name asc')
        submission_logs = {
            b.id: ((b.create_date + timedelta(hours=7)).strftime('%d %b %Y, %H:%M:%S') + ' WIB') if b.create_date else '-'
            for b in bookings
        }

        counts = {
            'to_approve': Peminjaman.search_count([('state', '=', 'to_approve')]),
            'approved': Peminjaman.search_count([('state', '=', 'approved')]),
            'rejected': Peminjaman.search_count([('state', '=', 'rejected')]),
            'all': Peminjaman.search_count([('state', '!=', 'draft')]),
        }

        values = self._get_common_values('admin_approvals')
        values.update({
            'bookings': bookings,
            'submission_logs': submission_logs,
            'rooms': rooms,
            'current_status': status or 'to_approve',
            'selected_room_id': int(room_id) if room_id and str(room_id).isdigit() else None,
            'search_query': search or '',
            'counts': counts,
            'action_feedback': self._build_action_feedback(kw),
        })
        return request.render('bsa_room_booking.admin_approvals_template', values)

    @http.route('/my/admin/booking/action', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def admin_booking_action(self, booking_id, action_type, catatan=None, redirect_url='/my/admin/approvals', **kw):
        self._check_admin_access()
        booking = request.env['peminjaman.ruangan'].sudo().browse(int(booking_id))
        action_done = None
        action_msg = ''
        if booking.exists():
            if action_type == 'approve':
                try:
                    with request.env.cr.savepoint():
                        booking.action_approve()
                    action_done = 'approved'
                except ValidationError as ve:
                    action_done = 'conflict'
                    action_msg = str(ve.args[0]) if ve.args else 'Jadwal bentrok dengan peminjaman lain yang sudah disetujui.'
            elif action_type == 'reject':
                booking.action_reject(catatan=catatan or kw.get('catatan_penolakan'))
                action_done = 'rejected'
        if action_done:
            sep = '&' if '?' in redirect_url else '?'
            redirect_url = f"{redirect_url}{sep}action_done={action_done}&action_booking_id={booking.id}"
            if action_msg:
                redirect_url += f"&action_msg={quote(action_msg)}"
        return request.redirect(redirect_url)

    @http.route('/my/admin/booking/<int:booking_id>', type='http', auth='user', website=True)
    def admin_booking_detail(self, booking_id, **kw):
        self._check_admin_access()
        Peminjaman = request.env['peminjaman.ruangan'].sudo()
        booking = Peminjaman.browse(booking_id)
        if not booking.exists():
            return request.redirect('/my/admin/calendar')

        values = self._get_common_values('admin_calendar')

        durasi_str = '-'
        if booking.tanggal_mulai and booking.tanggal_selesai:
            diff = booking.tanggal_selesai - booking.tanggal_mulai
            total_mins = int(diff.total_seconds() // 60)
            days, rem_mins = divmod(total_mins, 1440)
            hours, mins = divmod(rem_mins, 60)
            parts = []
            if days:
                parts.append(f"{days} hari")
            if hours:
                parts.append(f"{hours} jam")
            if mins:
                parts.append(f"{mins} menit")
            durasi_str = ' '.join(parts) if parts else '0 menit'

        state_label = dict(booking._fields['state'].selection).get(booking.state, booking.state or 'draft')
        layout_label = '-'
        if booking.layout_ruangan:
            layout_label = dict(booking._fields['layout_ruangan'].selection).get(booking.layout_ruangan, booking.layout_ruangan)

        room = booking.ruangan_id
        room_kategori_label = '-'
        if room:
            if room.kategori_id:
                room_kategori_label = room.kategori_id.name
            elif room.kategori:
                room_kategori_label = dict(room._fields['kategori'].selection).get(room.kategori, room.kategori)

        raw_phone = booking.kontak_peminjam or (booking.peminjam_id.phone if booking.peminjam_id else '') or ''
        clean_phone = ''.join(ch for ch in raw_phone if ch.isdigit())
        if clean_phone.startswith('0'):
            clean_phone = '62' + clean_phone[1:]

        peminjam = booking.peminjam_id if not booking.is_tamu else request.env['res.users'].sudo().browse()
        scope_label = '-'
        if peminjam and peminjam.scope:
            scope_label = dict(peminjam._fields['scope'].selection).get(peminjam.scope, peminjam.scope)

        user_stats = {'total': 0, 'approved': 0, 'pending': 0, 'rejected': 0}
        other_bookings = Peminjaman.browse([])
        if peminjam and booking.tipe_booking != 'walk_in':
            user_stats['total'] = Peminjaman.search_count([('peminjam_id', '=', peminjam.id)])
            user_stats['approved'] = Peminjaman.search_count([('peminjam_id', '=', peminjam.id), ('state', '=', 'approved')])
            user_stats['pending'] = Peminjaman.search_count([('peminjam_id', '=', peminjam.id), ('state', '=', 'to_approve')])
            user_stats['rejected'] = Peminjaman.search_count([('peminjam_id', '=', peminjam.id), ('state', '=', 'rejected')])
            other_bookings = Peminjaman.search(
                [('peminjam_id', '=', peminjam.id), ('id', '!=', booking.id)],
                order='tanggal_mulai desc',
                limit=5
            )

        values.update({
            'booking': booking,
            'room': room,
            'peminjam': peminjam,
            'durasi_str': durasi_str,
            'state_label': state_label,
            'layout_label': layout_label,
            'action_feedback': self._build_action_feedback(kw),
            'room_kategori_label': room_kategori_label,
            'scope_label': scope_label,
            'wa_phone': clean_phone,
            'raw_phone': raw_phone or '-',
            'user_stats': user_stats,
            'other_bookings': other_bookings,
        })
        return request.render('bsa_room_booking.admin_booking_detail_template', values)

    @http.route('/my/admin/booking/<int:booking_id>/download/<string:doc_field>', type='http', auth='user', website=True)
    def admin_booking_download_doc(self, booking_id, doc_field, **kw):
        self._check_admin_access()
        if doc_field not in ('surat_rekomendasi', 'profil_komunitas'):
            return request.not_found()
        booking = request.env['peminjaman.ruangan'].sudo().browse(booking_id)
        if not booking.exists():
            return request.not_found()
        b64_data = getattr(booking, doc_field, False)
        if not b64_data:
            return request.not_found()

        raw_bytes = base64.b64decode(b64_data)
        if raw_bytes.startswith(b'%PDF'):
            mime, ext = 'application/pdf', 'pdf'
        elif raw_bytes.startswith(b'\x89PNG'):
            mime, ext = 'image/png', 'png'
        else:
            mime, ext = 'image/jpeg', 'jpg'

        filename = f"{doc_field}_BSA_{booking.id}.{ext}"
        headers = [
            ('Content-Type', mime),
            ('Content-Disposition', f'inline; filename="{filename}"'),
        ]
        return request.make_response(raw_bytes, headers=headers)