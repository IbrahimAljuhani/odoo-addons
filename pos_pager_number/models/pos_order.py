# -*- coding: utf-8 -*-
# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import api, fields, models


class PosOrder(models.Model):
    _inherit = 'pos.order'

    pager_number = fields.Char(
        string="Pager Number",
        copy=False,
        help="Guest pager device number given to the customer, printed on the receipt"
    )

    # Odoo 17 syncs POS orders as JSON (Order.export_as_JSON): the field is mapped
    # by hand in both directions.
    @api.model
    def _order_fields(self, ui_order):
        vals = super()._order_fields(ui_order)
        vals['pager_number'] = ui_order.get('pager_number') or False
        return vals

    def _export_for_ui(self, order):
        result = super()._export_for_ui(order)
        result['pager_number'] = order.pager_number or False
        return result
