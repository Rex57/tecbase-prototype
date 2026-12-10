import os

from odoo.tests import HttpCase, TransactionCase, tagged

# The Base modules of the design ("The product module"); stock_picking_batch is part of stock in Odoo 20.
BASE_MODULES = [
    "crm", "sale_management", "point_of_sale", "pos_restaurant", "purchase", "stock", "account",
    "hr_expense", "l10n_my", "l10n_my_edi", "l10n_my_edi_pos", "l10n_my_ubl_pint", "sale_loyalty",
    "delivery", "stock_landed_costs", "purchase_requisition", "product_expiry", "auto_backup",
]
# Odoo online services and the "Import Module" upload (decisions D3, D4)
REMOVED_MODULES = [
    "partner_autocomplete", "crm_iap_enrich", "crm_iap_mine", "iap_crm", "web_unsplash",
    "mysubscription", "base_import_module",
]
KEPT_MODULES = ["account_edi_proxy_client", "sms", "base_geolocalize"]


@tagged("post_install", "-at_install")
class TestTecbase(TransactionCase):
    def test_module_installed(self):
        self.assertEqual(self.env.ref("base.module_tecbase").state, "installed")
        self.assertEqual(self.env.ref("base.module_tecbase_theme").state, "installed")

    def test_popup_module_installed_by_hook(self):
        # D10: the install step installs the pop-up module; tecbase does not depend on it.
        self.assertEqual(self.env.ref("base.module_tecbase_form_dialog").state, "installed")
        dependency = self.env["ir.module.module.dependency"].search(
            [("module_id.name", "=", "tecbase"), ("name", "=", "tecbase_form_dialog")]
        )
        self.assertFalse(dependency, "tecbase has a dependency record on tecbase_form_dialog")

    def test_base_modules_installed(self):
        modules = self.env["ir.module.module"].search([("name", "in", BASE_MODULES)])
        self.assertEqual(
            {m.name: m.state for m in modules},
            dict.fromkeys(BASE_MODULES, "installed"),
        )
        self.assertIn("stock.picking.batch", self.env)

    def test_online_services_removed(self):
        modules = self.env["ir.module.module"].search([("name", "in", REMOVED_MODULES + KEPT_MODULES)])
        self.assertEqual(
            {m.name: m.state for m in modules},
            dict.fromkeys(REMOVED_MODULES, "uninstalled") | dict.fromkeys(KEPT_MODULES, "installed"),
        )

    def test_update_ping_off(self):
        self.assertFalse(self.env.ref("mail.ir_cron_module_update_notification").active)

    def test_internal_users_have_variants(self):
        self.assertIn(
            self.env.ref("product.group_product_variant"),
            self.env.ref("base.group_user").all_implied_ids,
        )

    def test_system_user_kept(self):  # KEEP-7
        root = self.env.ref("base.user_root")
        self.assertEqual(root.login, "__system__")
        self.assertEqual(root.partner_id, self.env.ref("base.partner_root"))
        others = self.env["ir.cron"].with_context(active_test=False).search([("user_id", "!=", root.id)])
        self.assertFalse(others.mapped("cron_name"), "scheduled actions that run as another user")


@tagged("post_install", "-at_install")
class TestVersion(HttpCase):
    def test_login_footer_version(self):
        # The image tag (D13): "dev" when the image is built with no version (dev/test.sh --image).
        version = os.environ.get("TECBASE_VERSION") or "dev"
        expected = "TecBase dev" if version == "dev" else f"TecBase v{version}"
        self.assertIn(expected, self.url_open("/web/login").text)
