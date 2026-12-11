from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestAppsHome(TransactionCase):
    def make_app(self, name, group=False):
        # A root menu is an app when its action's model is readable (Odoo's menu visibility).
        return self.env["ir.ui.menu"].create({
            "name": name, "action": f"ir.actions.act_window,{self.env.ref('base.action_res_users').id}", "tecbase_group": group,
        })

    def test_group_and_other(self):
        # REQ-8: a menu with tecbase_group shows in that group; a menu with no group shows in Other.
        self.make_app("Ledger Test App", "finance")
        self.make_app("Loose Test App")
        home = {group["name"]: [app["name"] for app in group["apps"]] for group in self.env["ir.ui.menu"].get_tecbase_home()}
        self.assertIn("Ledger Test App", home["Finance"])
        self.assertIn("Loose Test App", home["Other"])
        self.assertNotIn("Marketing", home)  # a group with no app does not show
        self.assertNotIn("Discuss", home["Other"])  # decision "Odoo's other apps"
