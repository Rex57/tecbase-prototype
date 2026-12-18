"""Run 8b T-10 (D9, D-e): the Effect column of documents, one line on what a document does to stock or money, in the prototype's words
(P/erp-core.js:392, :423, :46, :192). A document for which no text is true shows none: a cancelled one, a paid invoice or bill, an order
of services only, an internal transfer. The texts come from fields the user reads already."""

from odoo import fields, models
from odoo.tools import format_amount


class SaleOrder(models.Model):
    _inherit = "sale.order"

    tecbase_effect = fields.Char("Effect", compute="_compute_tecbase_effect")

    def _compute_tecbase_effect(self):
        for order in self:
            if order.state in ("draft", "sent"):
                order.tecbase_effect = self.env._("No stock or money effect")
            elif order.state == "sale" and any(order.order_line.product_id.mapped("is_storable")):
                order.tecbase_effect = self.env._("Reserves stock")
            else:
                order.tecbase_effect = False


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    tecbase_effect = fields.Char("Effect", compute="_compute_tecbase_effect")

    def _compute_tecbase_effect(self):
        for order in self:
            if order.state in ("draft", "sent", "to approve"):
                order.tecbase_effect = self.env._("No stock or money effect")
            elif order.state in ("purchase", "done"):
                order.tecbase_effect = self.env._("Commits %s to the supplier", format_amount(self.env, order.amount_total, order.currency_id))
            else:
                order.tecbase_effect = False


class StockPicking(models.Model):
    _inherit = "stock.picking"

    tecbase_effect = fields.Char("Effect", compute="_compute_tecbase_effect")

    def _compute_tecbase_effect(self):
        for picking in self:
            # a receipt or delivery posts when it is validated (the controller's ruling on T-10)
            if picking.state == "draft" or picking.state in ("waiting", "confirmed", "assigned") and picking.picking_type_code in ("incoming", "outgoing"):
                picking.tecbase_effect = self.env._("No effect until posted")
            elif picking.state == "done" and picking.picking_type_code == "incoming":
                picking.tecbase_effect = self.env._("Stock in")
            elif picking.state == "done" and picking.picking_type_code == "outgoing":
                picking.tecbase_effect = self.env._("Stock out")
            else:
                picking.tecbase_effect = False


class AccountMove(models.Model):
    _inherit = "account.move"

    tecbase_effect = fields.Char("Effect", compute="_compute_tecbase_effect")

    def _compute_tecbase_effect(self):
        owed = {"out_invoice": self.env._("Customer owes money"), "out_refund": self.env._("Reduces what the customer owes"), "in_invoice": self.env._("You owe the supplier")}
        for move in self:
            if move.state == "draft":
                move.tecbase_effect = self.env._("No effect until posted")
            elif move.state == "posted" and move.payment_state not in ("paid", "in_payment", "reversed"):
                move.tecbase_effect = owed.get(move.move_type, False)
            else:
                move.tecbase_effect = False
