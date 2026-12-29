# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request
from urllib.parse import quote
from .admin_portal import BSAAdminBase

class BSAAdminUsersController(BSAAdminBase):

    @http.route('/my/admin/users', type='http', auth='user', website=True)
    def admin_users(self, **kw):
        self._check_admin_access()
        excluded_ids = []
        for xmlid in ('base.user_root', 'base.public_user', 'base.default_user', 'base.template_portal_user_id'):
            rec = request.env.ref(xmlid, raise_if_not_found=False)
            if rec:
                excluded_ids.append(rec.id)
        domain = [('active', 'in', [True, False])]
        if excluded_ids:
            domain.append(('id', 'not in', excluded_ids))
        users = request.env['res.users'].sudo().with_context(active_test=False).search(domain, order='active desc, id desc')
        values = self._get_common_values('admin_users')
        values['users'] = users
        return request.render('bsa_room_booking.admin_users_template', values)

    @http.route('/my/admin/user/save', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def admin_user_save(
        self,
        user_id=None,
        name=None,
        login=None,
        phone=None,
        organization=None,
        scope='pastoral',
        jabatan=None,
        alamat=None,
        password=None,
        is_admin=False,
        **kw
    ):
        self._check_admin_access()
        Users = request.env['res.users'].sudo().with_context(active_test=False)
        group_admin = request.env.ref('base.group_system').id

        login_clean = login.strip() if login else ''
        if not login_clean:
            return request.redirect('/my/admin/users?user_error=1&user_msg=' + quote('Email / Username wajib diisi.'))

        uid_int = int(user_id) if (user_id and str(user_id).isdigit() and int(user_id) > 0) else 0
        dup_user_domain = [('login', '=ilike', login_clean)]
        if uid_int:
            dup_user_domain.append(('id', '!=', uid_int))
        if Users.search(dup_user_domain, limit=1):
            msg = f"Email '{login_clean}' sudah terdaftar pada akun lain. Gunakan alamat email berbeda."
            return request.redirect('/my/admin/users?user_error=1&user_msg=' + quote(msg))

        if uid_int and uid_int == request.env.user.id and not is_admin:
            msg = "Anda tidak dapat mencabut hak akses Administrator dari akun Anda sendiri."
            return request.redirect('/my/admin/users?user_error=1&user_msg=' + quote(msg))

        vals = {
            'name': name.strip() if name else '',
            'login': login_clean,
            'phone': phone.strip() if phone else False,
            'organization': organization.strip() if organization else False,
            'scope': scope,
            'jabatan': jabatan.strip() if jabatan else False,
            'alamat': alamat.strip() if alamat else False,
        }

        try:
            with request.env.cr.savepoint():
                if uid_int:
                    user = Users.browse(uid_int)
                    user.write(vals)
                    if is_admin:
                        user.write({'group_ids': [(4, group_admin)]})
                    else:
                        user.write({'group_ids': [(3, group_admin)]})
                else:
                    vals.update({
                        'email': login_clean,
                        'password': password or '123456',
                    })
                    if is_admin:
                        vals['group_ids'] = [(4, group_admin)]
                    Users.create(vals)
        except Exception as e:
            msg = f"Gagal menyimpan akun pengguna: {str(e)}"
            return request.redirect('/my/admin/users?user_error=1&user_msg=' + quote(msg))

        return request.redirect('/my/admin/users?user_ok=1')

    @http.route('/my/admin/user/toggle_active', type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def admin_user_toggle_active(self, user_id, **kw):
        self._check_admin_access()
        user = request.env['res.users'].sudo().with_context(active_test=False).browse(int(user_id))
        if user.exists() and user.id != request.env.user.id:
            user.write({'active': not user.active})
        return request.redirect('/my/admin/users')