from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestPurchaseExpenseFlow(HttpCase):
    def setUp(self):
        super().setUp()
        self.admin = self.env.ref("base.user_admin")
        # A test database has no chart of accounts (no purchase journal); a Business gets one at setup.
        self.env["account.chart.template"].try_loading("my", self.env.company)

    def test_purchase_flow(self):
        # RFQ to posted bill through the screens, with every TecBase module installed (D8, KEEP-3).
        product = self.env["product.product"].create({"name": "Flow Supply", "type": "consu", "standard_price": 20})
        order = self.env["purchase.order"].create({
            "partner_id": self.env["res.partner"].create({"name": "Flow Vendor"}).id,
            "user_id": self.admin.id,
            "order_line": [(0, 0, {"product_id": product.id, "product_qty": 3})],
        })
        self.start_tour("/odoo/purchase", "tecbase_purchase_flow", login="admin")
        self.assertEqual(order.state, "purchase")
        self.assertEqual(order.picking_ids.mapped("state"), ["done"])
        self.assertEqual(order.invoice_ids.mapped("state"), ["posted"])

    def test_expense_flow(self):
        # A test database has no employee for the admin (Odoo's demo data has one).
        # Its expenses go to another approver, so Submit does not approve them at once (Odoo's auto-validation).
        manager = self.env["res.users"].create({"name": "Flow Manager", "login": "flow_manager"})
        self.env["hr.employee"].create({"name": "Flow Employee", "user_id": self.admin.id, "expense_manager_id": manager.id})
        # An expense needs a category (a product with no cost: the employee types the total).
        self.env["product.product"].create({"name": "Flow Taxi Fare", "type": "service", "can_be_expensed": True, "standard_price": 0})
        self.start_tour("/odoo/expenses", "tecbase_expense_flow", login="admin")
        self.assertEqual(self.env["hr.expense"].search([("name", "=", "Flow Taxi")]).state, "approved")
