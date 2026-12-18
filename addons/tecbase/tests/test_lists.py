import json
from datetime import date

from lxml import etree

from odoo.tests import HttpCase, TransactionCase, tagged

from .test_screens import PosScreens

# D13 (run 8a): the money columns that get a total, by the action of the screen; and the columns that get none.
TOTALS = {
    "crm.crm_lead_all_leads": ["expected_revenue"],
    "sale.action_quotations": ["amount_total"],
    "sale.action_quotations_with_onboarding": ["amount_total"],
    "sale.action_orders": ["amount_total"],
    "tecbase.action_orders_to_invoice": ["amount_total"],
    "tecbase.action_orders_to_upsell": ["amount_total"],
    "purchase.purchase_rfq": ["amount_total"],
    "purchase.purchase_form_action": ["amount_total"],
    "point_of_sale.action_pos_pos_form": ["amount_total"],
    "point_of_sale.action_pos_session": ["tecbase_sales", "tecbase_cash_difference"],
    "point_of_sale.action_pos_payment_form": ["amount"],
    "l10n_my_edi_pos.action_consolidated_invoices": ["tecbase_total"],
    "loyalty.loyalty_program_gift_ewallet_action": ["tecbase_balance"],
    "stock_landed_costs.action_stock_landed_cost": ["amount_total"],
    "stock_account.product_value_list_action": ["adjustment"],
    "sales_team.crm_team_action_pipeline": ["tecbase_pipeline", "tecbase_invoiced"],  # the prototype's teams page ends with their totals
    "sales_team.crm_team_action_config": ["tecbase_pipeline", "tecbase_invoiced"],
}
# The prices, rates, unit values and quantities that the prototype adds up by itself; Odoo adds none of them.
NO_TOTALS = {
    "delivery.action_delivery_carrier_form",
    "product.product_supplierinfo_type_action",
    "point_of_sale.pos_product_combo_choice_action",
    "point_of_sale.action_pos_bill",
    "stock.stock_scrapped_moves_action",
    "stock.action_stock_reference",
    "sale_stock.action_stock_picking_return_report",
}


@tagged("post_install", "-at_install")
class TestListTotals(TransactionCase):
    def list_arch(self, xmlid):
        action = self.env.ref(xmlid)
        view = next(view_id for view_id, view_type in action.views if view_type == "list")
        return action.res_model, etree.fromstring(self.env[action.res_model].get_views([(view, "list")])["views"]["list"]["arch"])

    def test_wide_lists_hide_what_the_prototype_lacks(self):
        # Run 8b T-13 (D10): the lists of the five apps that passed the screen's side at 1440 keep the columns that the prototype lacks in
        # their column menu, hidden (each measured by the *Lists tours: 0 px past the side at 1440).
        # Every column the prototype lacks (T-13 fix): its documents table is Document, Party, Date, Amount, Effect, Status
        # (P/erp-modules.js:44); its variants Product variant, Attribute values, Internal ref, Barcode, Sales price, On hand
        # (P/app-views-sales.js:254); Valuation Adjustments has no page there, so Date, Product, Quantity and Adjustment stay.
        transfer = ["priority", "location_id", "location_dest_id", "origin", "batch_id"]  # the activity mark stays (run 8a SP4)
        hidden = {
            "stock.action_picking_tree_incoming": transfer, "stock.action_picking_tree_outgoing": transfer,
            "stock.action_picking_tree_internal": transfer, "sale_stock.action_stock_picking_return_report": transfer,
            "stock.action_product_stock_view": ["free_qty", "incoming_qty", "outgoing_qty"],
            "tecbase.action_product_variants": ["standard_price", "free_qty", "virtual_available", "uom_id"],
            "stock.action_orderpoint_replenish": ["product_uom_name"],
            "stock_account.product_value_list_action": ["description", "old_cost", "new_cost", "old_value", "new_value", "user_id"],
        }
        admin = self.env.ref("base.user_admin")
        admin.group_ids += (self.env.ref("stock.group_stock_picking_batch") + self.env.ref("uom.group_uom")
                            + self.env.ref("stock.group_stock_multi_locations"))  # the batch, the unit and From / To show only to them, as in the tours
        for xmlid, names in hidden.items():
            action = self.env.ref(xmlid)
            view = next(view_id for view_id, view_type in action.views if view_type == "list")
            arch = etree.fromstring(self.env[action.res_model].with_user(admin).get_views([(view, "list")])["views"]["list"]["arch"])
            for name in names:
                with self.subTest(xmlid=xmlid, field=name):
                    field, = arch.xpath(f"//field[@name='{name}']")
                    self.assertEqual(field.get("optional"), "hide")

    def summed(self, arch):
        return [field.get("name") for field in arch.iter("field") if field.get("sum")]

    def test_money_columns_have_a_total(self):
        for xmlid, columns in TOTALS.items():
            with self.subTest(xmlid):
                model, arch = self.list_arch(xmlid)
                for name in columns:
                    field, = arch.xpath(f"//field[@name='{name}'][@sum]")
                    self.assertNotEqual(field.get("optional"), "hide")
                    self.assertEqual(self.env[model]._fields[name].type, "monetary")  # so Odoo converts two currencies
                    currency = self.env[model]._fields[name].get_currency_field(self.env[model])
                    self.assertTrue(arch.xpath(f"//field[@name='{currency}']"), currency)

    def test_no_total_of_prices_and_quantities(self):
        for xmlid in NO_TOTALS:
            with self.subTest(xmlid):
                self.assertEqual(self.summed(self.list_arch(xmlid)[1]), [])
        self.assertEqual(self.summed(self.list_arch("stock_account.product_value_list_action")[1]), ["adjustment"])  # not the values: two adjustments of one product count it twice
        arch = etree.fromstring(self.env["stock.quant"].get_views([(self.env.ref("stock.view_stock_quant_tree_inventory_editable").id, "list")])["views"]["list"]["arch"])
        self.assertEqual(self.summed(arch), [])

    def test_balance_only_on_gift_cards(self):
        # The two promotion menus share one list: the balance shows only where each program holds money.
        field, = self.list_arch("loyalty.loyalty_program_gift_ewallet_action")[1].xpath("//field[@name='tecbase_balance']")
        self.assertEqual(field.get("column_invisible"), "context.get('menu_type') != 'gift_ewallet'")

    def test_name_keeps_its_width(self):
        # Run 8a F1, F5, F28: one column of each list is the record's name: a text has 160 px, a number or another column 110, and some lists their
        # own; the CRM list has the prototype's columns, in its order.
        for xmlid, name, width in (
            ("crm.crm_lead_action_pipeline", "name", "[200px]"), ("crm.crm_lead_all_leads", "name", "[160px]"), ("sale.action_quotations", "name", "[110px]"),
            ("sale.product_template_action", "name", "[160px]"), ("hr_expense.hr_expense_actions_my_all", "name", "[125px]"),
            ("contacts.action_contacts", "complete_name", "[200px]"), ("sale.action_order_report_all", "order_reference", "[110px]"),
        ):
            with self.subTest(xmlid):
                field, = self.list_arch(xmlid)[1].xpath("//*[contains(@class, 'o_tecbase_name')]")
                self.assertEqual((field.get("name"), field.get("width")), (name, width))
        marks, = self.list_arch("contacts.action_contacts")[1].xpath("//field[@name='application_statistics']")
        self.assertEqual(marks.get("width"), "228px")  # run 8a F36: four marks with two digits, so that the name has room in the search window
        field, = self.list_arch("stock.action_picking_tree_all")[1].xpath("//*[contains(@class, 'o_tecbase_name')]")
        self.assertEqual((field.get("name"), field.get("width")), ("name", "110px"))  # Odoo's own width stays
        _model, arch = self.list_arch("crm.crm_lead_action_pipeline")
        hidden = ("1", "True")
        shown = [node for node in arch.iterchildren(tag=etree.Element) if node.get("optional") != "hide" and node.get("column_invisible") not in hidden and node.tag != "header"]
        self.assertEqual([node.get("name") for node in shown if node.get("name") != "lead_properties"],
                         ["name", "partner_id", "expected_revenue", "user_id", "tag_ids", "priority", "stage_id", "activity_ids"])
        self.assertEqual([button.get("string") for button in arch.findall("header/button")], ["Mark Lost", "Email", "SMS"])

    def test_activity_mark_at_the_end_of_the_row(self):
        for xmlid in ("crm.crm_lead_all_leads", "crm.crm_lead_action_pipeline", "sale.action_quotations", "purchase.purchase_rfq",
                      "point_of_sale.action_pos_session", "stock_landed_costs.action_stock_landed_cost"):
            with self.subTest(xmlid):
                _model, arch = self.list_arch(xmlid)
                mark, = arch.xpath("//field[@name='activity_ids']")
                self.assertEqual((mark.get("widget"), mark.get("optional")), ("list_activity", "show"))
                self.assertFalse([field.get("name") for field in mark.itersiblings("field") if field.get("column_invisible") not in ("True", "1")])
        # A list whose records have no activities, and the catalogue, stay as they are.
        for xmlid in ("point_of_sale.action_pos_payment_form", "tecbase.action_product_variants"):
            self.assertEqual(self.list_arch(xmlid)[1].xpath("//field[@name='activity_ids']"), [])

    screen_till = PosScreens.screen_till

    def sell(self, session, amount):
        product = self.env["product.product"].create({"name": "List Kopi", "list_price": amount, "available_in_pos": True, "taxes_id": False})
        order = self.env["pos.order"].create({
            "session_id": session.id, "company_id": session.company_id.id, "amount_total": amount, "amount_paid": 0, "amount_tax": 0, "amount_return": 0,
            "lines": [(0, 0, {"product_id": product.id, "qty": 1, "price_unit": amount, "price_subtotal": amount, "price_subtotal_incl": amount})],
        })
        cash = session.payment_method_ids.filtered(lambda method: method.type == "cash")
        self.env["pos.make.payment"].with_context(active_ids=order.ids, active_id=order.id).create({"payment_method_id": cash.id, "amount": amount}).check()
        return order

    def test_session_sales_and_cash_difference(self):
        session = self.screen_till("List Till")
        session.set_opening_control(100, "")  # the float in the drawer is no difference
        self.sell(session, 30)
        self.sell(session, 12)
        self.assertEqual((session.tecbase_sales, session.tecbase_cash_difference), (42, 0))
        cash = session.payment_method_ids.filtered(lambda method: method.type == "cash")
        session.close_session_from_ui({cash.id: 137})  # 142 in the drawer by the books
        self.assertEqual(session.state, "closed")
        self.assertEqual((session.tecbase_sales, session.tecbase_cash_difference), (42, -5))

    def test_consolidated_invoice_total(self):
        session = self.screen_till("List Till", days_open=1)
        orders = self.sell(session, 30) + self.sell(session, 12)
        document = self.env["myinvois.document"].create({
            "company_id": session.company_id.id, "currency_id": session.currency_id.id, "journal_id": session.config_id.journal_id.id, "move_type": "out_invoice", "pos_order_ids": [(6, 0, orders.ids)],
        })
        self.assertEqual(document.tecbase_total, 42)
        documents = document + document.copy({"pos_order_ids": [(6, 0, orders[0].ids)]}) + document.copy({"pos_order_ids": False})
        self.env.flush_all()
        self.env.invalidate_all()
        documents.mapped("currency_id")
        with self.assertQueryCount(1):  # a long list reads no order by itself
            self.assertEqual(documents.mapped("tecbase_total"), [42, 30, 0])

    def test_gift_card_balance(self):
        programs = self.env["loyalty.program"].create([{"name": "List Cards", "program_type": "gift_card"}, {"name": "List Wallet", "program_type": "ewallet"},
                                                       {"name": "List Points", "program_type": "loyalty"}])
        self.env["loyalty.card"].create([{"program_id": program.id, "points": points} for program, points in
                                         ((programs[0], 50), (programs[0], 20.5), (programs[2], 300))])
        self.assertEqual(programs.mapped("tecbase_balance"), [70.5, 0, 0])  # points of a loyalty programme are no money
        # As Odoo counts each card: points spent, points past their date, and a card in the archive.
        cards = programs[0].coupon_ids
        self.env["loyalty.history"].create([
            {"card_id": cards[0].id, "description": "Spent", "used": 5},
            {"card_id": cards[1].id, "description": "Too late", "issued": 40, "expiration_date": date(2020, 1, 1)},
        ])
        self.env["loyalty.card"].create({"program_id": programs[0].id, "points": 9, "active": False})
        programs.invalidate_recordset()
        self.assertEqual(programs[0].tecbase_balance, 65.5)
        self.assertEqual(sum(cards.mapped("points")), 65.5)

    def test_gift_card_balance_is_one_query(self):
        for cards in (2, 50):
            programs = self.env["loyalty.program"].create([{"name": f"List Cards {cards} {n}", "program_type": "gift_card"} for n in range(2)])
            self.env["loyalty.card"].create([{"program_id": program.id, "points": 2} for program in programs for _card in range(cards)])
            self.env.flush_all()
            self.env.invalidate_all()
            programs.currency_id.mapped("rounding")  # the list reads the currencies by itself
            with self.subTest(cards=cards), self.assertQueryCount(1):
                self.assertEqual(programs.mapped("tecbase_balance"), [2 * cards, 2 * cards])


@tagged("post_install", "-at_install")
class TestTwoCurrencies(HttpCase):
    browser_size = "1440x900"

    def test_total_is_converted(self):
        # 100 in the company's currency and 100 in one of which 4 make 1: 125 together, never 200.
        admin = self.env.ref("base.user_admin")
        other = self.env["res.currency"].create({"name": "TBX", "symbol": "TBX", "rate_ids": [(0, 0, {"name": date(2020, 1, 1), "rate": 4})]})
        pricelists = self.env["product.pricelist"].create([{"name": name, "currency_id": currency.id}
                                                           for name, currency in (("Own", admin.company_id.currency_id), ("Other", other))])
        customer = self.env["res.partner"].create({"name": "Two Currencies"})
        product = self.env["product.product"].create({"name": "Two Desk", "taxes_id": False})
        for pricelist in pricelists:
            self.env["sale.order"].create({"partner_id": customer.id, "user_id": admin.id, "pricelist_id": pricelist.id,
                                           "order_line": [(0, 0, {"product_id": product.id, "price_unit": 100})]})
        self.start_tour("/odoo", "tecbase_two_currencies", login="admin",
                        code=f"window.tecbaseList = {json.dumps({'menu': self.env.ref('sale.menu_sale_quotations').id})}; odoo.startTour('tecbase_two_currencies')")


@tagged("post_install", "-at_install")
class TestAdjustmentsTotal(HttpCase):
    browser_size = "1440x900"

    def test_total_is_the_sum_of_the_changes(self):
        # 5 pieces from 10 to 12, then from 12 to 15: +10 and +15. The values after them, 60 and 75, are no sum.
        product = self.env["product.product"].create({"name": "Adjusted Desk", "is_storable": True, "company_id": self.env.ref("base.main_company").id})
        self.env["product.value"].create([
            {"product_id": product.id, "quantity": 5, "old_cost": old, "new_cost": new, "old_value": 5 * old, "new_value": 5 * new, "value": new}
            for old, new in ((10, 12), (12, 15))
        ])
        self.start_tour("/odoo/action-stock_account.product_value_list_action", "tecbase_adjustments_total", login="admin")
