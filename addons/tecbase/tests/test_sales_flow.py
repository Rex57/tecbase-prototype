from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestSalesFlow(HttpCase):
    def test_sales_flow(self):
        # Lead to payment through the screens, with every TecBase module installed (D8, KEEP-3).
        admin = self.env.ref("base.user_admin")
        # A test database has no chart of accounts (no sales or bank journal); a Business gets one at setup.
        self.env["account.chart.template"].try_loading("my", self.env.company)
        customer = self.env["res.partner"].create({"name": "Flow Customer", "email": "flow@example.com"})
        self.env["product.product"].create({"name": "Flow Goods", "type": "consu", "list_price": 50})
        lead = self.env["crm.lead"].create({
            "name": "Flow Lead", "type": "opportunity", "partner_id": customer.id, "user_id": admin.id,
        })
        self.start_tour("/odoo/crm", "tecbase_sales_flow", login="admin")
        order = lead.order_ids
        self.assertEqual(order.state, "sale")
        self.assertEqual(order.picking_ids.mapped("state"), ["done"])
        self.assertEqual(order.invoice_ids.mapped("state"), ["posted"])
        self.assertIn(order.invoice_ids.payment_state, ("paid", "in_payment"))
