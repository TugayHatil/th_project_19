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


def pre_init_hook(env):
    """Clean stale columns left behind while the module was absent.

    purchase_order.cancel_reason_id may still point to
    purchase_order_cancel_reason rows deleted meanwhile; the re-added
    foreign key would fail on those orphan references.
    """
    cr = getattr(env, 'cr', env)
    _null_orphan_refs(
        cr, 'purchase_order', 'cancel_reason_id',
        'purchase_order_cancel_reason')
    _null_orphan_refs(
        cr, 'purchase_order', 'cancel_user_id', 'res_users')
