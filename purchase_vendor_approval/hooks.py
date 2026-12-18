# -*- coding: utf-8 -*-


def post_init_hook(env):
    # Kurulumda mevcut tedarikçileri onaylı işaretle;
    # aksi halde kurulu sistemdeki tüm siparişler engellenirdi.
    env['res.partner'].sudo().search(
        [('supplier_rank', '>', 0)]).write({'vendor_approved': True})
