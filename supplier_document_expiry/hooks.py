# -*- coding: utf-8 -*-


def _null_orphan_refs(cr, table, column, ref_table):
    """Null a m2o column that would fail the re-added foreign key."""
    cr.execute(
        "SELECT 1 FROM information_schema.columns"
        " WHERE table_name = %s AND column_name = %s", (table, column))
    if not cr.fetchone():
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
    """Clean stale rows left behind while the module was absent.

    Restored staging databases may still carry the supplier_document table
    whose references point to records deleted meanwhile; the re-added
    foreign keys would fail on those orphan references.
    """
    cr = getattr(env, 'cr', env)
    _delete_orphan_rows(
        cr, 'supplier_document', 'partner_id', 'res_partner')
    _delete_orphan_rows(
        cr, 'supplier_document', 'document_type_id',
        'supplier_document_type')
    _null_orphan_refs(
        cr, 'supplier_document', 'responsible_user_id', 'res_users')
