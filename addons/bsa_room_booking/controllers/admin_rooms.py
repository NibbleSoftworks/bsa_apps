# -*- coding: utf-8 -*-
from odoo import http, fields, _
from odoo.http import request
from urllib.parse import quote
import base64
import json
import re
from .admin_portal import BSAAdminBase

DEFAULT_BED_TYPES = [
    {'id': 'twin', 'name': 'Twin Bed'},
    {'id': 'double', 'name': 'Double Bed'},
    {'id': 'single', 'name': 'Single Bed'},
]

DEFAULT_FACILITIES = [
    'Handuk Mandi',
    'Sabun & Shampoo',
    'Water Heater (Air Panas/Dingin)',
    'Fasilitas Teh/Kopi/Gula',
]

class BSAAdminRoomsController(BSAAdminBase):

    def _get_bed_types(self, rooms=None):
        param_del = request.env['ir.config_parameter'].sudo().get_param('bsa.deleted_bed_types', '[]')
        try:
            deleted_beds = set(json.loads(param_del))
        except Exception:
            deleted_beds = set()

        param_beds = request.env['ir.config_parameter'].sudo().get_param('bsa.custom_bed_types', '[]')
        try:
            custom_beds = json.loads(param_beds)
        except Exception:
            custom_beds = []

        bed_types = [b for b in DEFAULT_BED_TYPES if b['id'] not in deleted_beds and b['name'] not in deleted_beds]
        existing_ids = {b['id'] for b in bed_types}
        for cb in custom_beds:
            cb_id = cb.get('id') if isinstance(cb, dict) else cb
            cb_name = cb.get('name') if isinstance(cb, dict) else cb
            if cb_id not in deleted_beds and cb_id not in existing_ids:
                bed_types.append({'id': cb_id, 'name': cb_name})
                existing_ids.add(cb_id)

        if rooms:
            for r in rooms:
                if r.tipe_bed and r.tipe_bed not in deleted_beds and r.tipe_bed not in existing_ids:
                    bed_types.append({'id': r.tipe_bed, 'name': r.tipe_bed})
                    existing_ids.add(r.tipe_bed)

        categories = request.env['master.kategori.ruangan'].sudo().search([])
        for cat in categories:
            if cat.tipe_bed and cat.tipe_bed not in deleted_beds and cat.tipe_bed not in existing_ids:
                bed_types.append({'id': cat.tipe_bed, 'name': cat.tipe_bed})
                existing_ids.add(cat.tipe_bed)
        return bed_types

    def _get_facilities(self, rooms=None):
        param_del = request.env['ir.config_parameter'].sudo().get_param('bsa.deleted_facilities', '[]')
        try:
            deleted_facs = set(json.loads(param_del))
        except Exception:
            deleted_facs = set()

        param_facs = request.env['ir.config_parameter'].sudo().get_param('bsa.custom_facilities', '[]')
        try:
            custom_facs = json.loads(param_facs)
        except Exception:
            custom_facs = []

        facilities = [f for f in DEFAULT_FACILITIES if f not in deleted_facs]
        fac_set = set(facilities)
        for cf in custom_facs:
            if cf and cf not in deleted_facs and cf not in fac_set:
                facilities.append(cf)
                fac_set.add(cf)

        if rooms:
            for r in rooms:
                if r.fasilitas_hunian:
                    for item in r.fasilitas_hunian.split(','):
                        item = item.strip()
                        if item and item not in deleted_facs and item not in fac_set:
                            facilities.append(item)
                            fac_set.add(item)
        return facilities

    @http.route('/my/admin/rooms', type='http', auth='user', website=True)
    def admin_rooms(self, tab='rooms', **kw):
        self._check_admin_access()
        if tab not in ('rooms', 'facilities'):
            tab = 'rooms'
        Ruangan = request.env['master.ruangan'].sudo()
        Kategori = request.env['master.kategori.ruangan'].sudo()
        Fasilitas = request.env['master.fasilitas'].sudo()

        rooms = Ruangan.search([], order='lantai asc, kode asc, name asc')
        categories = Kategori.search([], order='tipe_dasar asc, name asc')

        if Fasilitas.search_count([]) == 0:
            default_seeds = [
                {'name': 'Proyektor & Layar', 'kategori_penggunaan': 'pertemuan', 'bisa_dipinjam_terpisah': True, 'total_stok': 5},
                {'name': 'Sound System & Mikrofon', 'kategori_penggunaan': 'pertemuan', 'bisa_dipinjam_terpisah': True, 'total_stok': 4},
                {'name': 'Pendingin Ruangan (AC)', 'kategori_penggunaan': 'semua', 'bisa_dipinjam_terpisah': False, 'total_stok': 0},
                {'name': 'Papan Tulis (Whiteboard)', 'kategori_penggunaan': 'pertemuan', 'bisa_dipinjam_terpisah': False, 'total_stok': 6},
                {'name': 'Koneksi Wi-Fi BSA', 'kategori_penggunaan': 'semua', 'bisa_dipinjam_terpisah': False, 'total_stok': 0},
                {'name': 'Handuk Mandi', 'kategori_penggunaan': 'hunian', 'bisa_dipinjam_terpisah': False, 'total_stok': 50},
                {'name': 'Sabun & Shampoo', 'kategori_penggunaan': 'hunian', 'bisa_dipinjam_terpisah': False, 'total_stok': 100},
                {'name': 'Water Heater (Air Panas/Dingin)', 'kategori_penggunaan': 'hunian', 'bisa_dipinjam_terpisah': False, 'total_stok': 0},
                {'name': 'Fasilitas Teh / Kopi / Gula', 'kategori_penggunaan': 'hunian', 'bisa_dipinjam_terpisah': False, 'total_stok': 30},
                {'name': 'Kamar Mandi Dalam', 'kategori_penggunaan': 'hunian', 'bisa_dipinjam_terpisah': False, 'total_stok': 0},
            ]
            for s in default_seeds:
                Fasilitas.create(s)

        facilities_all = Fasilitas.search([], order='kategori_penggunaan asc, name asc')

        bed_types = self._get_bed_types(rooms)
        facilities_list = self._get_facilities(rooms)

        values = self._get_common_values('admin_rooms')
        values.update({
            'active_tab': tab,
            'rooms': rooms,
            'categories': categories,
            'facilities_all': facilities_all,
            'bed_types': bed_types,
            'facilities_list': facilities_list,
        })
        return request.render('bsa_room_booking.admin_rooms_template', values)

    @http.route('/my/admin/room/save', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def admin_room_save(
        self,
        room_id=None,
        name=None,
        kode=None,
        tipe_ruangan='pertemuan',
        kategori_id=None,
        lantai=1,
        kapasitas=20,
        jumlah_unit=1,
        lokasi=None,
        kategori='rapat',
        fasilitas=None,
        tipe_bed=None,
        jumlah_hunian=1,
        kapasitas_hunian=2,
        fasilitas_hunian=None,
        status='tersedia',
        bisa_untuk_misa=None,
        bisa_untuk_konsumsi=None,
        image_file=None,
        **kw
    ):
        self._check_admin_access()
        Ruangan = request.env['master.ruangan'].sudo()

        vals = {
            'name': name,
            'tipe_ruangan': tipe_ruangan,
            'lantai': int(lantai or 1),
            'lokasi': lokasi,
            'status': status,
            'bisa_untuk_misa': (bisa_untuk_misa == '1'),
            'bisa_untuk_konsumsi': (bisa_untuk_konsumsi == '1'),
        }

        if kategori_id and str(kategori_id).isdigit() and int(kategori_id) > 0:
            vals['kategori_id'] = int(kategori_id)

        if tipe_ruangan == 'hunian':
            kap_hun = int(kapasitas_hunian or 2)
            vals['kapasitas_hunian'] = kap_hun
            vals['kapasitas'] = kap_hun
            vals['tipe_bed'] = tipe_bed or False
            tot_unit = int(jumlah_hunian or jumlah_unit or 1)
            vals['jumlah_hunian'] = tot_unit
            vals['jumlah_unit'] = tot_unit

            fasilitas_hunian_list = request.httprequest.form.getlist('fasilitas_hunian')
            vals['fasilitas_hunian'] = ', '.join([f.strip() for f in fasilitas_hunian_list if f.strip()]) if fasilitas_hunian_list else (fasilitas_hunian or '')

            if tipe_bed and tipe_bed not in ('twin', 'double', 'single'):
                self.admin_add_bed_type(name=tipe_bed)

            vals['kategori'] = False
            vals['fasilitas'] = False
        else:
            vals['kapasitas'] = int(kapasitas or 20)
            vals['jumlah_unit'] = int(jumlah_unit or 1)
            vals['kategori'] = kategori
            fac_ids_raw = request.httprequest.form.getlist('fasilitas_ids')
            if fac_ids_raw:
                fac_ids_int = [int(fid) for fid in fac_ids_raw if str(fid).isdigit()]
                fac_recs = request.env['master.fasilitas'].sudo().browse(fac_ids_int)
                fac_formatted = []
                for fr in fac_recs:
                    if not fr.exists():
                        continue
                    q_raw = kw.get(f'fac_qty_{fr.id}')
                    qty = int(q_raw) if (q_raw and str(q_raw).isdigit() and int(q_raw) > 0) else 1
                    fac_formatted.append(f"{qty} {fr.name}")
                vals['fasilitas'] = ', '.join(fac_formatted)
            else:
                fasilitas_list = request.httprequest.form.getlist('fasilitas')
                vals['fasilitas'] = ', '.join([f.strip() for f in fasilitas_list if f.strip()]) if fasilitas_list else (fasilitas or '')
            vals['tipe_bed'] = False
            vals['jumlah_hunian'] = 0
            vals['fasilitas_hunian'] = False
            vals['kapasitas_hunian'] = 0

        if kode and kode.strip():
            kode_clean = kode.strip()
            dup_domain = [('kode', '=ilike', kode_clean)]
            if room_id and str(room_id).isdigit() and int(room_id) > 0:
                dup_domain.append(('id', '!=', int(room_id)))
            if Ruangan.search(dup_domain, limit=1):
                msg = f"Kode ruangan '{kode_clean}' sudah digunakan oleh ruangan lain. Silakan gunakan kode berbeda."
                return request.redirect('/my/admin/rooms?tab=rooms&save_error=1&save_msg=' + quote(msg))
            vals['kode'] = kode_clean
        else:
            prefix = 'H' if tipe_ruangan == 'hunian' else 'P'
            domain = [('tipe_ruangan', '=', tipe_ruangan), ('lantai', '=', int(lantai or 1))]
            if room_id and str(room_id).isdigit():
                domain.append(('id', '!=', int(room_id)))
            count = Ruangan.search_count(domain) + 1
            vals['kode'] = f"{prefix}-{int(lantai or 1)}{count:02d}"

        if image_file and hasattr(image_file, 'read'):
            file_content = image_file.read()
            if file_content:
                vals['image'] = base64.b64encode(file_content)

        if room_id and str(room_id).isdigit() and int(room_id) > 0:
            room = Ruangan.browse(int(room_id))
            if room.exists():
                room.write(vals)
        else:
            Ruangan.create(vals)

        return request.redirect('/my/admin/rooms?tab=rooms')

    @http.route('/my/admin/room/delete', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def admin_room_delete(self, room_id, **kw):
        self._check_admin_access()
        room = request.env['master.ruangan'].sudo().browse(int(room_id))
        if room.exists():
            room_name = room.name or 'Ruangan'
            try:
                with request.env.cr.savepoint():
                    room.unlink()
            except Exception:
                msg = (
                    f"Ruangan '{room_name}' tidak dapat dihapus karena sudah terhubung dengan data riwayat peminjaman. "
                    "Jika ruangan tidak lagi digunakan, silakan ubah Status Fisik menjadi 'Non-Aktif' melalui tombol Ubah."
                )
                return request.redirect('/my/admin/rooms?tab=rooms&delete_error=1&delete_msg=' + quote(msg))
        return request.redirect('/my/admin/rooms?tab=rooms&delete_ok=1')

    @http.route('/my/admin/category/save', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def admin_category_save(self, category_id=None, name=None, tipe_dasar='pertemuan', tipe_bed=None, default_kapasitas=2, **kw):
        self._check_admin_access()
        if not name or not name.strip():
            return request.redirect('/my/admin/rooms?tab=categories')

        Kategori = request.env['master.kategori.ruangan'].sudo()
        vals = {
            'name': name.strip(),
            'tipe_dasar': tipe_dasar,
            'tipe_bed': tipe_bed if tipe_dasar == 'hunian' else False,
            'default_kapasitas': int(default_kapasitas or 2),
        }
        if tipe_dasar == 'hunian' and tipe_bed and tipe_bed not in ('twin', 'double', 'single'):
            self.admin_add_bed_type(name=tipe_bed)
        if category_id and str(category_id).isdigit() and int(category_id) > 0:
            cat = Kategori.browse(int(category_id))
            if cat.exists():
                cat.write(vals)
        else:
            Kategori.create(vals)
        return request.redirect('/my/admin/rooms?tab=categories')

    @http.route('/my/admin/category/delete', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def admin_category_delete(self, category_id, **kw):
        self._check_admin_access()
        cat = request.env['master.kategori.ruangan'].sudo().browse(int(category_id))
        if cat.exists():
            cat.unlink()
        return request.redirect('/my/admin/rooms?tab=categories')

    @http.route('/my/admin/facility/save', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def admin_facility_save(self, facility_id=None, name=None, kategori_penggunaan='semua', bisa_dipinjam_terpisah=False, total_stok=0, **kw):
        self._check_admin_access()
        if not name or not name.strip():
            return request.redirect('/my/admin/rooms?tab=facilities')

        Fasilitas = request.env['master.fasilitas'].sudo()
        fac_name_clean = name.strip().lower()
        fac_id_int = int(facility_id) if (facility_id and str(facility_id).isdigit() and int(facility_id) > 0) else 0
        dup_fac_domain = [('name', '=ilike', fac_name_clean)]
        if fac_id_int:
            dup_fac_domain.append(('id', '!=', fac_id_int))
        if Fasilitas.search(dup_fac_domain, limit=1):
            msg = f"Fasilitas dengan nama '{fac_name_clean}' sudah ada. Gunakan nama lain atau ubah data yang sudah tersedia."
            return request.redirect('/my/admin/rooms?tab=facilities&save_error=1&save_msg=' + quote(msg))

        stok_int = int(total_stok or 0)
        if fac_id_int:
            fac_existing = Fasilitas.browse(fac_id_int)
            if fac_existing.exists() and stok_int > 0 and stok_int < fac_existing.stok_terpakai_ruangan:
                msg = (
                    f"Total stok '{fac_name_clean}' ({stok_int} unit) tidak boleh lebih kecil daripada jumlah yang sudah terpasang di ruangan "
                    f"({fac_existing.stok_terpakai_ruangan} unit)."
                )
                return request.redirect('/my/admin/rooms?tab=facilities&save_error=1&save_msg=' + quote(msg))

        vals = {
            'name': fac_name_clean,
            'kategori_penggunaan': kategori_penggunaan,
            'bisa_dipinjam_terpisah': bool(bisa_dipinjam_terpisah),
            'total_stok': stok_int,
        }
        if fac_id_int:
            fac = Fasilitas.browse(fac_id_int)
            if fac.exists():
                fac.write(vals)
        else:
            Fasilitas.create(vals)
        return request.redirect('/my/admin/rooms?tab=facilities')

    @http.route('/my/admin/facility/delete', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def admin_facility_delete(self, facility_id, **kw):
        self._check_admin_access()
        fac = request.env['master.fasilitas'].sudo().browse(int(facility_id))
        if fac.exists():
            fac_name = fac.name or 'Fasilitas'
            target_key = fac_name.strip().lower()
            used_rooms = []
            for r in request.env['master.ruangan'].sudo().search([]):
                raw = r.fasilitas_hunian if r.tipe_ruangan == 'hunian' else r.fasilitas
                if not raw:
                    continue
                for part in raw.split(','):
                    s = part.strip()
                    if not s:
                        continue
                    m1 = re.match(r'^(\d+)\s+(.+)$', s)
                    m2 = re.match(r'^(.+?)\s*\((\d+)\)$', s)
                    fname = m1.group(2).strip().lower() if m1 else (m2.group(1).strip().lower() if m2 else s.lower())
                    if fname == target_key:
                        used_rooms.append(r.name or r.kode or f"Ruangan #{r.id}")
                        break
            if used_rooms:
                room_list_str = ', '.join(used_rooms[:5]) + (' dan lainnya' if len(used_rooms) > 5 else '')
                msg = (
                    f"Fasilitas '{fac_name}' tidak dapat dihapus karena masih digunakan sebagai fasilitas bawaan pada ruangan: "
                    f"{room_list_str}. Lepas centang fasilitas ini dari ruangan terkait terlebih dahulu."
                )
                return request.redirect('/my/admin/rooms?tab=facilities&delete_error=1&delete_msg=' + quote(msg))
            try:
                with request.env.cr.savepoint():
                    fac.unlink()
            except Exception:
                msg = (
                    f"Fasilitas '{fac_name}' tidak dapat dihapus karena masih terhubung dengan data riwayat peminjaman."
                )
                return request.redirect('/my/admin/rooms?tab=facilities&delete_error=1&delete_msg=' + quote(msg))
        return request.redirect('/my/admin/rooms?tab=facilities&delete_ok=1')

    @http.route('/my/admin/room/add_bed_type', type='json', auth='user')
    def admin_add_bed_type(self, name=None, **kw):
        self._check_admin_access()
        if not name or not name.strip():
            return {'status': 'error', 'message': 'Nama tipe tempat tidur tidak boleh kosong.'}
        val = name.strip()

        param_del = request.env['ir.config_parameter'].sudo().get_param('bsa.deleted_bed_types', '[]')
        try:
            deleted_beds = json.loads(param_del)
            if val in deleted_beds:
                deleted_beds.remove(val)
                request.env['ir.config_parameter'].sudo().set_param('bsa.deleted_bed_types', json.dumps(deleted_beds))
        except Exception:
            pass

        param = request.env['ir.config_parameter'].sudo().get_param('bsa.custom_bed_types', '[]')
        try:
            custom_beds = json.loads(param)
        except Exception:
            custom_beds = []

        exists = any(
            (b.get('id') == val or b.get('name') == val) if isinstance(b, dict) else b == val
            for b in custom_beds
        ) or any(b['id'] == val or b['name'] == val for b in DEFAULT_BED_TYPES)

        if not exists:
            custom_beds.append({'id': val, 'name': val})
            request.env['ir.config_parameter'].sudo().set_param('bsa.custom_bed_types', json.dumps(custom_beds))
        return {'status': 'ok', 'id': val, 'name': val}

    @http.route('/my/admin/room/delete_bed_type', type='json', auth='user')
    def admin_delete_bed_type(self, bed_type_id=None, **kw):
        self._check_admin_access()
        if not bed_type_id:
            return {'status': 'error', 'message': 'Tipe tempat tidur tidak valid.'}
        val = bed_type_id.strip()

        param = request.env['ir.config_parameter'].sudo().get_param('bsa.custom_bed_types', '[]')
        try:
            custom_beds = json.loads(param)
            custom_beds = [
                b for b in custom_beds 
                if ((b.get('id') if isinstance(b, dict) else b) != val and 
                    (b.get('name') if isinstance(b, dict) else b) != val)
            ]
            request.env['ir.config_parameter'].sudo().set_param('bsa.custom_bed_types', json.dumps(custom_beds))
        except Exception:
            pass

        param_del = request.env['ir.config_parameter'].sudo().get_param('bsa.deleted_bed_types', '[]')
        try:
            deleted_beds = json.loads(param_del)
        except Exception:
            deleted_beds = []
        if val not in deleted_beds:
            deleted_beds.append(val)
            request.env['ir.config_parameter'].sudo().set_param('bsa.deleted_bed_types', json.dumps(deleted_beds))

        rooms = request.env['master.ruangan'].sudo().search([('tipe_bed', '=', val)])
        if rooms:
            rooms.write({'tipe_bed': False})

        return {'status': 'ok', 'id': val}

    @http.route('/my/admin/room/add_facility', type='json', auth='user')
    def admin_add_facility(self, name=None, **kw):
        self._check_admin_access()
        if not name or not name.strip():
            return {'status': 'error', 'message': 'Nama fasilitas tidak boleh kosong.'}
        val = name.strip()

        param_del = request.env['ir.config_parameter'].sudo().get_param('bsa.deleted_facilities', '[]')
        try:
            deleted_facs = json.loads(param_del)
            if val in deleted_facs:
                deleted_facs.remove(val)
                request.env['ir.config_parameter'].sudo().set_param('bsa.deleted_facilities', json.dumps(deleted_facs))
        except Exception:
            pass

        param = request.env['ir.config_parameter'].sudo().get_param('bsa.custom_facilities', '[]')
        try:
            custom_facs = json.loads(param)
        except Exception:
            custom_facs = []

        if val not in custom_facs and val not in DEFAULT_FACILITIES:
            custom_facs.append(val)
            request.env['ir.config_parameter'].sudo().set_param('bsa.custom_facilities', json.dumps(custom_facs))
        return {'status': 'ok', 'name': val}

    @http.route('/my/admin/room/delete_facility', type='json', auth='user')
    def admin_delete_facility(self, name=None, **kw):
        self._check_admin_access()
        if not name or not name.strip():
            return {'status': 'error', 'message': 'Nama fasilitas tidak valid.'}
        val = name.strip()

        param = request.env['ir.config_parameter'].sudo().get_param('bsa.custom_facilities', '[]')
        try:
            custom_facs = json.loads(param)
            custom_facs = [f for f in custom_facs if f != val]
            request.env['ir.config_parameter'].sudo().set_param('bsa.custom_facilities', json.dumps(custom_facs))
        except Exception:
            pass

        param_del = request.env['ir.config_parameter'].sudo().get_param('bsa.deleted_facilities', '[]')
        try:
            deleted_facs = json.loads(param_del)
        except Exception:
            deleted_facs = []
        if val not in deleted_facs:
            deleted_facs.append(val)
            request.env['ir.config_parameter'].sudo().set_param('bsa.deleted_facilities', json.dumps(deleted_facs))

        rooms = request.env['master.ruangan'].sudo().search([('tipe_ruangan', '=', 'hunian')])
        for r in rooms:
            if r.fasilitas_hunian and val in r.fasilitas_hunian:
                items = [item.strip() for item in r.fasilitas_hunian.split(',') if item.strip() and item.strip() != val]
                r.write({'fasilitas_hunian': ','.join(items)})

        return {'status': 'ok', 'name': val}