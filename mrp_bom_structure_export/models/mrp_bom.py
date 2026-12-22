# -*- coding: utf-8 -*-
import base64
import io
import xlsxwriter

from odoo import _, models
from odoo.exceptions import UserError


class MrpBom(models.Model):
    _inherit = 'mrp.bom'

    def _structure_find_bom(self, product):
        return self.env['mrp.bom']._bom_find(
            product,
            company_id=self.company_id.id or self.env.company.id,
            bom_type=False,
        ).get(product)

    def _structure_rows(self):
        """Flatten the BoM tree to leaf level.

        Returns (level, line, usage_qty, is_semi, parent_product) tuples in
        tree order; usage_qty is the cumulative quantity needed for one unit
        of the root product, expressed in the line's own uom. parent_product
        is the product of the BoM that owns this line.
        """
        self.ensure_one()
        rows = []
        visited = {self.id}

        def _walk(bom, factor, level):
            if not bom.product_qty:
                return
            parent = bom.product_id or bom.product_tmpl_id.product_variant_id
            for line in bom.bom_line_ids:
                qty_per_parent = line.product_qty / bom.product_uom_id._compute_quantity(
                    bom.product_qty, line.product_uom_id)
                usage = qty_per_parent * factor
                sub = self._structure_find_bom(line.product_id)
                rows.append((level, line, usage, bool(sub), parent))
                if sub and sub.id not in visited:
                    visited.add(sub.id)
                    _walk(sub, usage, level + 1)
                    visited.discard(sub.id)

        _walk(self, 1.0, 0)
        return rows

    def action_export_structure_excel(self):
        rows_per_bom = [(bom, bom._structure_rows()) for bom in self]
        if not any(rows for _, rows in rows_per_bom):
            raise UserError(_("The bill of material has no components."))

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        header_fmt = workbook.add_format({
            'bold': True, 'bg_color': '#E7E6E6', 'border': 1,
        })
        qty_fmt = workbook.add_format({'num_format': '#,##0.00'})

        product_fields = self.env['product.template']._fields
        has_mip = 'mip_no' in product_fields
        has_psv = 'production_supervisor_no' in product_fields
        headers = [
            _('Ana Ürün Kodu'), _('Ana Ürün Adı'),
            _('Üst Ürün Kodu'), _('Üst Ürün Adı'),
            _('Bileşen Kodu'), _('Bileşen Adı'), _('Tür'),
            _('Kullanım Miktarı'), _('Ölçü Birimi'),
        ]
        if has_mip:
            headers.append(_('MİP No'))
        if has_psv:
            headers.append(_('Üretim Sorumlusu No'))

        sheet = workbook.add_worksheet(_('Bileşenler')[:31])
        for col, title in enumerate(headers):
            sheet.write(0, col, title, header_fmt)
        sheet.set_column(0, 0, 16)
        sheet.set_column(1, 1, 30)
        sheet.set_column(2, 2, 16)
        sheet.set_column(3, 3, 30)
        sheet.set_column(4, 4, 16)
        sheet.set_column(5, 5, 40)
        sheet.set_column(6, 6, 6)
        sheet.set_column(7, 7, 16)
        sheet.set_column(8, 8, 14)
        if has_mip:
            sheet.set_column(9, 9, 14)
        if has_psv:
            sheet.set_column(10 if has_mip else 9, 10 if has_mip else 9, 14)

        index = 1
        for bom, rows in rows_per_bom:
            if not rows:
                continue
            root = (bom.product_id
                    or bom.product_tmpl_id.product_variant_id)
            for level, line, usage, is_semi, parent in rows:
                product = line.product_id
                sheet.write(index, 0, root.default_code or '')
                sheet.write(index, 1, root.name or '')
                sheet.write(index, 2, parent.default_code or '')
                sheet.write(index, 3, parent.name or '')
                sheet.write(index, 4, product.default_code or '')
                sheet.write(index, 5, '%s%s' % ('    ' * level, product.name or ''))
                sheet.write(index, 6, 'Y' if is_semi else 'H')
                sheet.write_number(index, 7, usage, qty_fmt)
                sheet.write(index, 8, line.product_uom_id.display_name)
                col = 9
                if has_mip:
                    mip = product.product_tmpl_id.mip_no
                    sheet.write(index, col, mip.display_name if mip else '')
                    col += 1
                if has_psv:
                    psv = product.product_tmpl_id.production_supervisor_no
                    sheet.write(index, col, psv.display_name if psv else '')
                index += 1

        workbook.close()
        output.seek(0)

        if len(self) == 1:
            product = self.product_id or self.product_tmpl_id.product_variant_id
            label = product.default_code or product.display_name or self.id
        else:
            label = '%s_boms' % len(self)
        filename = 'bom_structure_%s.xlsx' % label
        attachment = self.env['ir.attachment'].sudo().create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self[:1].id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })
        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/%s?download=true' % attachment.id,
            'target': 'self',
        }
