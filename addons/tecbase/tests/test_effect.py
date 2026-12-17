from odoo import Command
from odoo.tests import TransactionCase, tagged

# Run 8b T-10 (D9, D-e): the prototype's Effect texts, word for word (P/erp-core.js:392, :423, :46, :192).
DRAFT, QUOTE = "No effect until posted", "No stock or money effect"


@tagged("post_install", "-at_install")
class TestEffect(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        cls.customer, cls.vendor = env["res.partner"].create([{"name": "Effect Customer"}, {"name": "Effect Vendor"}])
        cls.goods = env["product.product"].create({"name": "Effect Desk", "is_storable": True, "taxes_id": False, "supplier_taxes_id": False})
        cls.service = env["product.product"].create({"name": "Effect Hours", "type": "service", "taxes_id": False})
        cls.warehouse = env["stock.warehouse"].search([("company_id", "=", env.company.id)], limit=1)

    def order(self, product, **values):
        return self.env["sale.order"].create({"partner_id": self.customer.id, "order_line": [Command.create({"product_id": product.id, "price_unit": 100})], **values})

    def picking(self, kind, source, dest):
        picking = self.env["stock.picking"].create({"picking_type_id": self.warehouse[kind].id, "location_id": source.id, "location_dest_id": dest.id, "partner_id": self.customer.id,
                                                    "move_ids": [Command.create({"product_id": self.goods.id, "product_uom_qty": 1, "location_id": source.id, "location_dest_id": dest.id})]})
        return picking

    def done(self, picking):
        picking.action_confirm()
        picking.move_ids.quantity = 1
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        return picking

    def move(self, move_type, partner, post=True):
        move = self.env["account.move"].create({"move_type": move_type, "partner_id": partner.id, "invoice_date": "2026-12-01",
                                                "invoice_line_ids": [Command.create({"name": "Effect line", "quantity": 1, "price_unit": 500, "tax_ids": False})]})
        if post:
            move.action_post()
        return move

    def pay(self, move):
        self.env["account.payment.register"].with_context(active_model="account.move", active_ids=move.ids).create({}).action_create_payments()
        self.assertIn(move.payment_state, ("paid", "in_payment"))
        return move

    def test_sale_orders(self):
        # A quotation, sent or not: no stock or money effect; an order with goods reserves stock; an order of services only and a cancelled
        # order: no text.
        sent = self.order(self.goods)
        sent.state = "sent"
        goods, services, cancelled = self.order(self.goods), self.order(self.service), self.order(self.goods)
        (goods + services).action_confirm()
        cancelled.action_cancel()
        self.assertEqual([order.tecbase_effect for order in (self.order(self.goods), sent, goods, services, cancelled)], [QUOTE, QUOTE, "Reserves stock", False, False])

    def test_purchase_orders(self):
        # A request for quotation: no stock or money effect; a confirmed order commits its total, in its currency's format; a cancelled one: none.
        usd = self.env.ref("base.USD")
        usd.active = True
        Purchase = self.env["purchase.order"]

        def purchase():
            return Purchase.create({"partner_id": self.vendor.id, "currency_id": usd.id,
                                    "order_line": [Command.create({"product_id": self.goods.id, "product_qty": 11, "price_unit": 100, "tax_ids": False})]})

        rfq, confirmed, cancelled = purchase(), purchase(), purchase()
        confirmed.button_confirm()
        cancelled.button_cancel()
        self.assertEqual([order.tecbase_effect for order in (rfq, confirmed, cancelled)], [QUOTE, "Commits $\N{NO-BREAK SPACE}1,100.00 to the supplier", False])

    def test_transfers(self):
        # A draft transfer: no effect until posted; a done receipt: stock in; a done delivery: stock out; an internal transfer and a cancelled one: none.
        stock = self.warehouse.lot_stock_id
        vendors, customers = self.env.ref("stock.stock_location_suppliers"), self.env.ref("stock.stock_location_customers")
        self.env["stock.quant"]._update_available_quantity(self.goods, stock, 10)
        shelf = self.env["stock.location"].create({"name": "Effect Shelf", "location_id": stock.id})
        draft = self.picking("in_type_id", vendors, stock)
        receipt = self.done(self.picking("in_type_id", vendors, stock))
        delivery = self.done(self.picking("out_type_id", stock, customers))
        internal = self.done(self.picking("int_type_id", stock, shelf))
        cancelled = self.picking("out_type_id", stock, customers)
        cancelled.action_cancel()
        self.assertEqual([picking.tecbase_effect for picking in (draft, receipt, delivery, internal, cancelled)], [DRAFT, "Stock in", "Stock out", False, False])

    def test_transfers_not_validated(self):
        # The controller's ruling on T-10: a waiting or ready receipt or delivery is not yet posted (it posts when it is validated), as each
        # document of the prototype that is not yet posted (P/erp-core.js:46); a waiting internal transfer: none.
        stock = self.warehouse.lot_stock_id
        vendors, customers = self.env.ref("stock.stock_location_suppliers"), self.env.ref("stock.stock_location_customers")
        shelf = self.env["stock.location"].create({"name": "Effect Shelf", "location_id": stock.id})
        receipt, waiting, internal = self.picking("in_type_id", vendors, stock), self.picking("out_type_id", stock, customers), self.picking("int_type_id", stock, shelf)
        (receipt + waiting + internal).action_confirm()
        self.env["stock.quant"]._update_available_quantity(self.goods, stock, 10)
        ready = self.picking("out_type_id", stock, customers)
        ready.action_confirm()
        self.assertEqual([picking.state for picking in (receipt, waiting, ready, internal)], ["assigned", "confirmed", "assigned", "confirmed"])
        self.assertEqual([picking.tecbase_effect for picking in (receipt, waiting, ready, internal)], [DRAFT, DRAFT, DRAFT, False])

    def test_invoices_and_bills(self):
        # A draft: no effect until posted; a posted invoice, credit note and bill: what is owed; a paid invoice and bill, and a cancelled one: none.
        draft = self.move("out_invoice", self.customer, post=False)
        invoice, credit, bill = self.move("out_invoice", self.customer), self.move("out_refund", self.customer), self.move("in_invoice", self.vendor)
        paid_invoice, paid_bill = self.pay(self.move("out_invoice", self.customer)), self.pay(self.move("in_invoice", self.vendor))
        cancelled = self.move("out_invoice", self.customer, post=False)
        cancelled.button_cancel()
        self.assertEqual([move.tecbase_effect for move in (draft, invoice, credit, bill, paid_invoice, paid_bill, cancelled)],
                         [DRAFT, "Customer owes money", "Reduces what the customer owes", "You owe the supplier", False, False, False])
