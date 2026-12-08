from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestTecbase(TransactionCase):
    def test_module_installed(self):
        self.assertEqual(self.env.ref("base.module_tecbase").state, "installed")
