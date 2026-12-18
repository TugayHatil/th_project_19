# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request


class VendorApprovalController(http.Controller):

    @http.route('/vendor_approval/approve/<int:partner_id>',
                type='http', auth='user')
    def vendor_approve(self, partner_id, **kw):
        partner = request.env['res.partner'].browse(partner_id).exists()
        if not partner:
            return request.not_found()
        if not request.env.user.has_group(
                'purchase_vendor_approval.group_vendor_approver'):
            return request.render(
                'purchase_vendor_approval.vendor_approval_denied',
                {'partner': partner})
        if not partner.vendor_approved:
            partner.action_approve_vendor()
        return request.render(
            'purchase_vendor_approval.vendor_approval_done',
            {'partner': partner})
