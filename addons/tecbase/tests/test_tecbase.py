from odoo.tests import TransactionCase, tagged

# The Base modules of the design ("The product module"); stock_picking_batch is part of stock in Odoo 20.
BASE_MODULES = [
    "crm", "sale_management", "point_of_sale", "pos_restaurant", "purchase", "stock", "account",
    "hr_expense", "l10n_my", "l10n_my_edi", "l10n_my_edi_pos", "l10n_my_ubl_pint", "sale_loyalty",
    "delivery", "stock_landed_costs", "purchase_requisition", "product_expiry", "auto_backup",
]


@tagged("post_install", "-at_install")
class TestTecbase(TransactionCase):
    def test_module_installed(self):
        self.assertEqual(self.env.ref("base.module_tecbase").state, "installed")

    def test_base_modules_installed(self):
        modules = self.env["ir.module.module"].search([("name", "in", BASE_MODULES)])
        self.assertEqual(
            {m.name: m.state for m in modules},
            dict.fromkeys(BASE_MODULES, "installed"),
        )
        self.assertIn("stock.picking.batch", self.env)

    def test_internal_users_have_variants(self):
        self.assertIn(
            self.env.ref("product.group_product_variant"),
            self.env.ref("base.group_user").all_implied_ids,
        )
