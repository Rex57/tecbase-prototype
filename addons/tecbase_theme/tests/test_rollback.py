from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install", "-standard", "tecbase_rollback")
class TestRollback(HttpCase):
    """dev/test.sh runs it after the Host uninstalls tecbase_form_dialog: Odoo's full-page forms return (T-2)."""

    def test_full_page_form(self):
        # dev/test.sh made this quotation before the uninstall.
        order = self.env["sale.order"].search([("client_order_ref", "=", "ROLLBACK-1")])
        self.assertEqual(order.partner_id.name, "Rollback Customer")
        self.assertEqual(order.order_line.mapped("product_uom_qty"), [3])
        self.assertEqual(order.amount_untaxed, 21)
        self.start_tour("/odoo/sales", "tecbase_rollback", login="admin")
