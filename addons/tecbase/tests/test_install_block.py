from odoo.exceptions import UserError
from odoo.tests import TransactionCase, new_test_user, tagged

MESSAGE = "Ask TecBase to switch this on"


@tagged("post_install", "-at_install")
class TestInstallBlock(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.admin = cls.env.ref("base.user_admin")
        cls.user = new_test_user(cls.env, login="tecbase_plain_user", groups="base.group_user")
        Module = cls.env["ir.module.module"]
        # sale_margin is auto-installed in Odoo 20 and has no Settings switch: Sales Grid Entry is used instead.
        cls.uninstalled = Module.search([("name", "=", "sale_product_matrix")])
        cls.installed = Module.search([("name", "=", "crm")])

    def _states(self):
        return dict(self.env["ir.module.module"].search([]).mapped(lambda m: (m.name, m.state)))

    def test_business_users_refused(self):
        self.assertEqual((self.uninstalled.state, self.installed.state), ("uninstalled", "installed"))
        before = self._states()
        cases = [
            (self.uninstalled, "button_install"),
            (self.uninstalled, "button_immediate_install"),
            (self.installed, "button_upgrade"),
            (self.installed, "button_immediate_upgrade"),
            (self.installed, "button_uninstall"),
            (self.installed, "button_immediate_uninstall"),
            (self.installed, "button_uninstall_wizard"),
        ]
        for module, button in cases:
            for user in (self.admin, self.user):
                for target in (module.with_user(user), module.with_user(user).sudo()):
                    with self.subTest(button=button, user=user.login, sudo=target.env.su):
                        with self.assertRaisesRegex(UserError, MESSAGE):
                            getattr(target, button)()
        self.assertEqual(self._states(), before)

    def test_settings_switch_refused(self):
        settings = self.env["res.config.settings"].with_user(self.admin).create(
            {"module_sale_product_matrix": True}
        )
        with self.assertRaisesRegex(UserError, MESSAGE):
            settings.execute()
        self.assertEqual(self.uninstalled.state, "uninstalled")

    def test_superuser_allowed(self):
        self.assertTrue(self.env.su and self.env.uid == 1)
        self.uninstalled.button_install()
        self.assertEqual(self.uninstalled.state, "to install")
        quote_builder = self.env["ir.module.module"].search([("name", "=", "sale_pdf_quote_builder")])
        quote_builder.button_uninstall()
        self.assertEqual(quote_builder.state, "to remove")

    def test_apps_menu_hidden(self):
        apps = self.env.ref("base.menu_management")
        for debug in (False, True):
            menus = self.env["ir.ui.menu"].with_user(self.admin).load_menus(debug)
            self.assertNotIn(apps.id, menus)
