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

    Restored staging databases may still carry the module's tables whose
    references point to records deleted meanwhile; the re-added foreign
    keys would fail on those orphan references.
    """
    cr = getattr(env, 'cr', env)
    _delete_orphan_rows(
        cr, 'product_supplierinfo_shipping_delay', 'supplierinfo_id',
        'product_supplierinfo')


def post_init_hook(env):
    """Mevcut tedarikçi fiyat satırlarına eksik sevk süresi satırlarını ekle.

    Modül kurulmadan önce oluşturulmuş tedarikçi fiyat listelerinde sevk
    süresi tablosu boş olacağından, kurulum sırasında dört sevk türünün
    satırları (süresi 0 gün) eklenir; kullanıcı günleri sonradan doldurur.
    """
    env['product.supplierinfo'].search([])._ensure_shipping_delay_lines()
