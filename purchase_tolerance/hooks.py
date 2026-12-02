# -*- coding: utf-8 -*-


def _column_exists(cr, table, column):
    cr.execute(
        "SELECT 1 FROM information_schema.columns"
        " WHERE table_name = %s AND column_name = %s", (table, column))
    return cr.fetchone() is not None


def _null_orphan_refs(cr, table, column, ref_table):
    """Null a m2o column that would fail the re-added foreign key."""
    if not _column_exists(cr, table, column):
        return
    cr.execute("SELECT to_regclass(%s)", (ref_table,))
    if cr.fetchone()[0] is None:
        cr.execute(
            'UPDATE "%s" SET "%s" = NULL WHERE "%s" IS NOT NULL'
            % (table, column, column))
    else:
        cr.execute(
            'UPDATE "%s" t SET "%s" = NULL WHERE "%s" IS NOT NULL'
            ' AND NOT EXISTS (SELECT 1 FROM "%s" r WHERE r.id = t."%s")'
            % (table, column, column, ref_table, column))


def _delete_orphan_rows(cr, table, column, ref_table):
    """Delete rows in a module-owned table that reference missing records."""
    cr.execute("SELECT to_regclass(%s)", (table,))
    if cr.fetchone()[0] is None:
        return
    cr.execute("SELECT to_regclass(%s)", (ref_table,))
    if cr.fetchone()[0] is None:
        return
    cr.execute(
        'DELETE FROM "%s" t WHERE "%s" IS NOT NULL'
        ' AND NOT EXISTS (SELECT 1 FROM "%s" r WHERE r.id = t."%s")'
        % (table, column, ref_table, column))


def pre_init_hook(env):
    """Clean stale rows/columns left behind while the module was absent.

    Restored staging databases still carry the module's tables/columns from
    an older install, but some referenced records were deleted meanwhile.
    The re-added foreign keys would fail on those orphan references.
    """
    cr = getattr(env, 'cr', env)
    _null_orphan_refs(
        cr, 'stock_picking', 'tolerance_origin_picking_id', 'stock_picking')
    _delete_orphan_rows(
        cr, 'purchase_tolerance_request', 'order_id', 'purchase_order')
    _delete_orphan_rows(
        cr, 'purchase_tolerance_request', 'order_line_id',
        'purchase_order_line')
    _delete_orphan_rows(
        cr, 'purchase_tolerance_request', 'product_id', 'product_product')
    _null_orphan_refs(
        cr, 'purchase_tolerance_request', 'picking_id', 'stock_picking')
    _null_orphan_refs(
        cr, 'purchase_tolerance_request', 'return_picking_id', 'stock_picking')


def post_init_hook(env):
    """Mevcut ürünlere varsayılan satınalma toleransını uygula.

    Modül kurulmadan önce oluşturulmuş ürünlerde tolerans alanı boş (0)
    kalacağından tüm fazla teslimatlar engellenirdi. Kurulum sırasında
    genel ayardaki varsayılan değer mevcut ürünlere yazılır; sonradan
    ürün bazında değiştirilebilir.
    """
    param = env['ir.config_parameter'].sudo().get_param(
        'purchase_tolerance.default_purchase_tolerance')
    env.cr.execute(
        "UPDATE product_template SET purchase_tolerance = %s "
        "WHERE purchase_tolerance IS NULL OR purchase_tolerance = 0",
        (float(param or 0.0),))
