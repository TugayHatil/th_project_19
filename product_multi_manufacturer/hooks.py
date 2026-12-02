# -*- coding: utf-8 -*-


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
    """Clean stale rows left behind while the module was absent.

    Restored staging databases may still carry a product_manufacturer table
    whose product_id/manufacturer_id point to records deleted meanwhile;
    the re-added foreign keys would fail on those orphan references.
    """
    cr = getattr(env, 'cr', env)
    _delete_orphan_rows(
        cr, 'product_manufacturer', 'product_id', 'product_product')
    _delete_orphan_rows(
        cr, 'product_manufacturer', 'manufacturer_id', 'res_partner')
