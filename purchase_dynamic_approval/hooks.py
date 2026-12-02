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

    Restored staging databases still carry purchase.order approval columns
    (e.g. approval_tier_id=6) pointing to purchase_approval_tier rows that
    were deleted meanwhile; the re-added foreign keys fail on those orphan
    references.
    """
    cr = getattr(env, 'cr', env)
    _null_orphan_refs(
        cr, 'purchase_order', 'approval_tier_id', 'purchase_approval_tier')
    _null_orphan_refs(
        cr, 'purchase_order', 'approval_final_tier_id',
        'purchase_approval_tier')
    _null_orphan_refs(
        cr, 'purchase_order', 'approval_group_id', 'res_groups')
    _null_orphan_refs(
        cr, 'purchase_order', 'approval_delegate_id', 'res_users')
    _delete_orphan_rows(
        cr, 'purchase_order_approval_history', 'order_id', 'purchase_order')
    _delete_orphan_rows(
        cr, 'purchase_order_approval_history', 'tier_id',
        'purchase_approval_tier')
    _null_orphan_refs(
        cr, 'purchase_order_approval_history', 'approval_group_id',
        'res_groups')
    _null_orphan_refs(
        cr, 'purchase_order_approval_history', 'user_id', 'res_users')
