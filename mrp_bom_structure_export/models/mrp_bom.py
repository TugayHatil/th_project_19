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
            bom_type='normal',
        ).get(product)

    def _structure_rows(self):
        """Flatten the BoM tree to leaf level.

        Returns (level, line, usage_qty, is_semi) tuples in tree order; usage_qty
        is the cumulative quantity needed for one unit of the root product,
        expressed in the line's own uom.
        """
        self.ensure_one()
        rows = []
        visited = {self.id}

        def _walk(bom, factor, level):
            if not bom.product_qty:
                return
            for line in bom.bom_line_ids:
                qty_per_parent = line.product_qty / bom.product_uom_id._compute_quantity(
                    bom.product_qty, line.product_uom_id)
                usage = qty_per_parent * factor
                sub = self._structure_find_bom(line.product_id)
                rows.append((level, line, usage, bool(sub)))
                if sub and sub.id not in visited:
                    visited.add(sub.id)
                    _walk(sub, usage, level + 1)
                    visited.discard(sub.id)

        _walk(self, 1.0, 0)
        return rows

    def action_export_structure_excel(self):
        self.ensure_one()
        rows = self._structure_rows()
        if not rows:
            raise UserError(_("The bill of material has no components."))

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet(_('Components')[:31])
        header_fmt = workbook.add_format({
            'bold': True, 'bg_color': '#E7E6E6', 'border': 1,
        })
        qty_fmt = workbook.add_format({'num_format': '#,##0.00'})

        for col, title in enumerate([
            _('Component Code'), _('Component Name'), _('Type'),
            _('Usage Quantity'), _('Unit of Measure'),
        ]):
            sheet.write(0, col, title, header_fmt)
        sheet.set_column(0, 0, 16)
        sheet.set_column(1, 1, 50)
        sheet.set_column(2, 2, 6)
        sheet.set_column(3, 3, 16)
        sheet.set_column(4, 4, 14)

        for index, (level, line, usage, is_semi) in enumerate(rows, start=1):
            product = line.product_id
            sheet.write(index, 0, product.default_code or '')
            sheet.write(index, 1, '%s%s' % ('    ' * level, product.name or ''))
            sheet.write(index, 2, 'Y' if is_semi else 'H')
            sheet.write_number(index, 3, usage, qty_fmt)
            sheet.write(index, 4, line.product_uom_id.display_name)

        workbook.close()
        output.seek(0)

        product = self.product_id or self.product_tmpl_id.product_variant_id
        filename = 'bom_structure_%s.xlsx' % (
            product.default_code or product.display_name or self.id)
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })
        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/%s?download=true' % attachment.id,
            'target': 'self',
        }
