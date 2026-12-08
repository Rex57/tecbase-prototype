from lxml import etree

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

    def test_module_uninstall_refused(self):
        for target in (self.installed.with_user(self.admin), self.installed.with_user(self.admin).sudo()):
            with self.subTest(sudo=target.env.su):
                with self.assertRaisesRegex(UserError, MESSAGE):
                    target.module_uninstall()
        self.assertEqual(self.installed.state, "installed")

    def test_state_write_and_create_refused(self):
        before = self._states()
        for user in (self.admin, self.user):
            for target in (self.uninstalled.with_user(user), self.uninstalled.with_user(user).sudo()):
                with self.subTest(user=user.login, sudo=target.env.su):
                    with self.assertRaisesRegex(UserError, MESSAGE):
                        target.write({"state": "to install"})
                    with self.assertRaisesRegex(UserError, MESSAGE):
                        target.env["ir.module.module"].create({"name": "tecbase_fake", "state": "to install"})
        self.assertEqual(self._states(), before)
        # base.module.upgrade's upgrade_module installs the modules in these states: none.
        self.assertFalse(self.env["base.module.upgrade"].with_user(self.admin).get_module_list())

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
        self.env["ir.module.module"].search([("name", "=", "crm")]).write({"state": "to upgrade"})

    def test_removed_module_switches_hidden(self):
        arch = etree.fromstring(
            self.env["res.config.settings"].with_user(self.admin).get_views([(False, "form")])["views"]["form"]["arch"]
        )
        for name in ("module_web_unsplash", "module_partner_autocomplete", "module_crm_iap_mine", "module_crm_iap_enrich"):
            with self.subTest(field=name):
                nodes = [node for node in arch.iter("field") if node.get("name") == name]
                self.assertTrue(nodes, f"{name} is not in the view")
                for node in nodes:
                    self.assertTrue(
                        any(n.get("invisible") in ("1", "True") for n in node.iterancestors()),
                        f"{name} is shown",
                    )

    def test_apps_menu_hidden(self):
        apps = self.env.ref("base.menu_management")
        for debug in (False, True):
            menus = self.env["ir.ui.menu"].with_user(self.admin).load_menus(debug)
            self.assertNotIn(apps.id, menus)
