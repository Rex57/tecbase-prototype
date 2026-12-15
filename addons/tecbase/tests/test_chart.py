from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestChart(TransactionCase):
    def test_new_database_has_the_chart_of_its_country(self):
        # A new database gets its country's chart of accounts (run 7 L8, D26), as Odoo gives it without tecbase.
        # Only an install from zero (dev/test.sh --all or --image, dev/start.sh) catches a lost chart:
        # the saved core copy of dev/test.sh has its chart before tecbase is installed.
        company = self.env.company
        chart = self.env["account.chart.template"]
        self.assertTrue(company.chart_template, "the company has no chart of accounts")
        self.assertEqual(company.chart_template, chart._guess_chart_template(company.country_id))
        self.assertTrue(self.env["account.journal"].search([("type", "=", "sale"), ("company_id", "=", company.id)]))
        partner = self.env["res.partner"].create({"name": "Chart Customer"})
        invoice = self.env["account.move"].create({
            "move_type": "out_invoice", "partner_id": partner.id,
            "invoice_line_ids": [(0, 0, {"name": "Chart Goods", "quantity": 1, "price_unit": 10})],
        })
        invoice.action_post()
        self.assertEqual(invoice.state, "posted")
