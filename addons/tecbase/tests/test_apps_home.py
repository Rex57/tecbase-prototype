from datetime import date, timedelta
from unittest.mock import patch

from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged
from odoo.tools import file_open
from odoo.tools.convert import convert_file
from odoo.tools.safe_eval import safe_eval

from odoo.addons.tecbase.models import ir_ui_menu

from .test_screens import appearance

# The Apps home as the owner sees it (D2, spec "Solution"): the groups in order, the apps in D1's order.
BASE_HOME = [
    ("Sales", ["CRM", "Sales", "Point of Sale"]),
    ("Customers", ["Contacts"]),
    ("Supply chain", ["Purchase", "Inventory"]),
    ("Finance", ["Invoicing", "Expenses"]),
    ("Other", ["Employees"]),
]

# Run 8a T-4: the picture of each app (tecbase_theme/static/src/img/apps/<name>.svg).
APP_ICONS = {
    "crm.crm_menu_root": "crm",
    "sale.sale_menu_root": "sales",
    "point_of_sale.menu_point_root": "pos",
    "contacts.menu_contacts": "contacts",
    "purchase.menu_purchase_root": "purchase",
    "stock.menu_stock_root": "inventory",
    "account.menu_finance": "invoicing",
    "hr_expense.menu_hr_expense_root": "expenses",
    "hr.menu_hr_root": "employees",
    "calendar.mail_menu_calendar": "calendar",
    "base.menu_administration": "settings",
}


def names(home):
    return [(group["name"], [app["name"] for app in group["apps"]]) for group in home]


@tagged("post_install", "-at_install")
class TestAppsHome(TransactionCase):
    def test_base_groups_as_admin(self):
        home = self.env["ir.ui.menu"].with_user(self.env.ref("base.user_admin")).get_tecbase_home()
        self.assertEqual(names(home), BASE_HOME)

    def test_tile_colours(self):
        # D14: each tile has its app's colour from the prototype (workspace-context.js).
        home = self.env["ir.ui.menu"].with_user(self.env.ref("base.user_admin")).get_tecbase_home()
        colours = {app["name"]: app["color"] for group in home for app in group["apps"]}
        self.assertEqual(colours, {
            "CRM": "#c2410c", "Sales": "#2f6bf0", "Point of Sale": "#ca8a04", "Contacts": "#12a150", "Purchase": "#7c4ddb",
            "Inventory": "#d97706", "Invoicing": "#d6336c", "Expenses": "#ea580c", "Employees": "#0891b2",
        })

    def check_icons(self):
        for xmlid, name in APP_ICONS.items():
            with self.subTest(xmlid):
                path = f"static/src/img/apps/{name}.svg"
                menu = self.env.ref(xmlid)
                self.assertEqual(menu.web_icon, f"tecbase_theme,{path}")
                with file_open(f"tecbase_theme/{path}", "rb") as picture:
                    self.assertEqual(menu.web_icon_data.content, picture.read())

    def test_icons(self):
        self.check_icons()
        home = self.env["ir.ui.menu"].with_user(self.env.ref("base.user_admin")).get_tecbase_home()
        tiles = {app["xmlid"] for group in home for app in group["apps"]}
        self.assertEqual(tiles - set(APP_ICONS), set())  # no tile keeps Odoo's picture

    def test_icons_after_an_update(self):
        # A database from before: its menus have Odoo's pictures until tecbase is updated.
        for xmlid in APP_ICONS:
            self.env.ref(xmlid).web_icon = "base,static/description/modules.png"
        convert_file(self.env, "tecbase", "data/tecbase_data.xml", {}, mode="update")
        self.check_icons()

    def test_another_modules_app_keeps_its_icon(self):
        menu = self.env["ir.ui.menu"].create({
            "name": "Home Other App", "action": f"ir.actions.act_window,{self.env.ref('base.action_res_users').id}", "web_icon": "base,static/description/modules.png",
        })
        convert_file(self.env, "tecbase", "data/tecbase_data.xml", {}, mode="update")
        home = self.env["ir.ui.menu"].with_user(self.env.ref("base.user_admin")).get_tecbase_home()
        tile, = [app for group in home for app in group["apps"] if app["id"] == menu.id]
        self.assertTrue(tile["icon"])
        with file_open("base/static/description/modules.png", "rb") as picture:
            self.assertEqual(menu.web_icon_data.content, picture.read())

    def test_other_apps_left_out(self):
        # Decision "Odoo's other apps": Discuss, Calendar and Dashboards are not on the Apps home.
        apps = [app for _group, group_apps in names(self.env["ir.ui.menu"].get_tecbase_home()) for app in group_apps]
        for name in ("Discuss", "Calendar", "Dashboards"):
            self.assertNotIn(name, apps)

    def test_menu_rights(self):
        # A user without the Point of Sale groups does not see its app (Odoo's menu groups).
        user = new_test_user(self.env, login="home_user", groups="base.group_user")
        apps = [app for _group, group_apps in names(self.env["ir.ui.menu"].with_user(user).get_tecbase_home()) for app in group_apps]
        self.assertNotIn("Point of Sale", apps)
        self.assertIn("Employees", apps)


def lines(home, app_name):
    """The count lines of one app's tile, as (text, warning)."""
    apps = {app["name"]: app for group in home for app in group["apps"]}
    return [(line["text"], line["warning"]) for line in apps[app_name]["lines"]]


def count(home, app_name, line=0):
    return int(lines(home, app_name)[line][0].split()[0])


@tagged("post_install", "-at_install")
class TestAppsHomeCounts(TransactionCase):
    def home(self, user=None):
        return self.env["ir.ui.menu"].with_user(user or self.env.ref("base.user_admin")).get_tecbase_home()

    def test_base_counts(self):
        # D1's table, with known records (a test database has no demo data).
        admin = self.env.ref("base.user_admin")
        before = self.home()
        self.assertEqual(lines(before, "Invoicing"), [("0 invoices", False), ("All posted", False)])
        self.assertEqual(lines(before, "Point of Sale"), [("0 sessions open", False)])
        self.assertEqual(lines(before, "Inventory"), [("0 transfers ready", False), ("0 late", False)])  # no warning at 0

        customer = self.env["res.partner"].create({"name": "Home Customer"})
        Lead = self.env["crm.lead"]
        Lead.create({"name": "Home Lead", "type": "opportunity", "user_id": admin.id})
        Lead.create({"name": "Home Late Lead", "type": "opportunity", "user_id": admin.id}).activity_schedule(
            "mail.mail_activity_data_todo", date_deadline=date.today() - timedelta(days=3), user_id=admin.id)
        orders = self.env["sale.order"].create([{"partner_id": customer.id, "user_id": admin.id}] * 3)
        orders[0].state = "sale"
        vendors = self.env["res.partner"].create([{"name": "Home Vendor 1", "supplier_rank": 1}, {"name": "Home Vendor 2", "supplier_rank": 1}])
        purchases = self.env["purchase.order"].create([{"partner_id": vendors[0].id}] * 2)
        purchases[0].state = "purchase"
        Picking = self.env["stock.picking"]
        out = self.env.ref("stock.picking_type_out")
        ready = Picking.create({"picking_type_id": out.id, "scheduled_date": date.today() + timedelta(days=5)})
        late = Picking.create({"picking_type_id": out.id, "scheduled_date": date.today() - timedelta(days=5)})
        (ready | late).state = "assigned"
        self.env["account.move"].create([{"move_type": "out_invoice", "partner_id": customer.id}] * 2)
        employee = self.env["hr.employee"].create({"name": "Home Employee"})
        taxi = self.env["product.product"].create({"name": "Home Taxi", "can_be_expensed": True})
        expense = self.env["hr.expense"].create({
            "name": "Home Taxi", "employee_id": employee.id, "product_id": taxi.id, "total_amount_currency": 10,
        })
        expense.state = "submitted"
        self.env["res.partner"].create([{"name": "Home Contact 1"}, {"name": "Home Contact 2"}])
        home = self.home()

        self.assertEqual(lines(home, "CRM"), [("2 open opportunities", False), ("1 with an overdue activity", True)])
        self.assertEqual(lines(home, "Sales"), [("2 quotations", False), ("1 sales order", False)])
        self.assertEqual(lines(home, "Purchase"), [("1 purchase order", False), ("2 vendors", False)])
        self.assertEqual(lines(home, "Inventory"), [("2 transfers ready", False), ("1 late", True)])
        self.assertEqual(lines(home, "Invoicing"), [("2 invoices", False), ("2 drafts to confirm", True)])
        self.assertEqual(lines(home, "Expenses"), [("1 expense to approve", False)])
        # Contacts: the customer, two vendors, two contacts and the employee's work contact are new.
        self.assertEqual(count(home, "Contacts") - count(before, "Contacts"), 6)
        self.assertEqual(count(home, "Employees") - count(before, "Employees"), 1)

    def test_late_transfers_are_the_overviews(self):
        # Run 8a F23: a transfer planned after its deadline is late in Odoo's count, so it is on the tile too.
        picking = self.env["stock.picking"].create({"picking_type_id": self.env.ref("stock.picking_type_out").id, "scheduled_date": date.today() + timedelta(days=9)})
        picking.write({"state": "assigned", "date_deadline": date.today() + timedelta(days=5)})
        self.assertTrue(picking.has_deadline_issue)
        self.assertEqual(lines(self.home(), "Inventory"), [("1 transfer ready", False), ("1 late", True)])
        figures = {card["key"]: card["value"] for card in self.env["stock.picking.type"].tecbase_figures([])}
        self.assertEqual((figures["ready"], figures["late"]), ("1", "1"))

    def test_contacts_count_is_the_tile(self):
        # D10: the Contacts number counts what the Contacts tile opens (contacts.action_contacts).
        user = new_test_user(self.env, login="home_contacts_count", groups="base.group_user,base.group_partner_manager")
        self.env["res.partner"].create([{"name": "Home Company", "is_company": True}, {"name": "Home Person"}])
        new_test_user(self.env, login="home_internal", groups="base.group_user")
        domain = safe_eval(self.env.ref("contacts.action_contacts").domain or "[]")
        self.assertEqual(count(self.home(user), "Contacts"), self.env["res.partner"].with_user(user).search_count(domain))

    def test_contacts_count_leaves_out_archived(self):
        # D10 failure path: an archived partner is not in the number; an active one is.
        before = count(self.home(), "Contacts")
        self.env["res.partner"].create({"name": "Home Archived", "active": False})
        self.assertEqual(count(self.home(), "Contacts"), before)
        self.env["res.partner"].create({"name": "Home Active"})
        self.assertEqual(count(self.home(), "Contacts"), before + 1)

    def test_pos_session_open(self):
        # D1: "N sessions open" counts a POS session that is not closed.
        self.env["pos.config"].create({"name": "Home Counter"}).open_ui()
        self.assertEqual(lines(self.home(), "Point of Sale"), [("1 session open", False)])

    def test_own_documents_only(self):
        # A salesperson with "own documents only" counts only what the record rules let them read.
        seller = new_test_user(self.env, login="home_seller", groups="base.group_user,sales_team.group_sale_salesman")
        admin = self.env.ref("base.user_admin")
        customer = self.env["res.partner"].create({"name": "Home Customer"})
        self.env["sale.order"].create([{"partner_id": customer.id, "user_id": user.id} for user in (seller, admin, admin)])
        self.env["crm.lead"].create([{"name": "Home Lead", "type": "opportunity", "user_id": user.id} for user in (seller, admin, admin)])
        home = self.home(seller)
        self.assertEqual(lines(home, "Sales")[0], ("1 quotation", False))
        self.assertEqual(lines(home, "CRM")[0], ("1 open opportunity", False))
        self.assertEqual(lines(self.home(), "Sales")[0], ("3 quotations", False))

    def test_only_visible_apps_counted(self):
        # An app the user may not see is not counted: no count of a model they may not read, no warning.
        user = new_test_user(self.env, login="home_counts_user", groups="base.group_user")
        with self.assertNoLogs("odoo.addons.tecbase.models.ir_ui_menu", "WARNING"):
            self.home(user)

    def test_failed_count(self):
        # Failure path: the Sales count raises; its tile has no line, a warning names it, the others still count.
        def boom(env):
            raise ValueError("count failed")

        with patch.dict(ir_ui_menu.BASE_COUNTS, {"sale.sale_menu_root": boom}), \
                self.assertLogs("odoo.addons.tecbase.models.ir_ui_menu", "WARNING") as logged:
            home = self.home()
        self.assertEqual(lines(home, "Sales"), [])
        self.assertIn("Sales", logged.output[0])
        self.assertTrue(lines(home, "CRM"))
        self.assertTrue(lines(home, "Employees"))

    def test_later_module_adds_a_line(self):
        # REQ-8: a later module inherits _tecbase_home_counts() and adds its own line to an app.
        Menu = type(self.env["ir.ui.menu"])
        base_counts = Menu._tecbase_home_counts
        employees = self.env.ref("hr.menu_hr_root")

        def ai_counts(menus):
            counts = base_counts(menus)
            counts[employees.id] = [*counts.get(employees.id, []), {"text": "1 AI task", "warning": False}]
            return counts

        with patch.object(Menu, "_tecbase_home_counts", ai_counts):
            employee_lines = lines(self.home(), "Employees")
        self.assertEqual(employee_lines[-1], ("1 AI task", False))
        self.assertEqual(len(employee_lines), 2)  # the Base line stays


@tagged("post_install", "-at_install")
class TestAppsHomeTour(HttpCase):
    def test_apps_home_tour(self):
        admin = self.env.ref("base.user_admin")
        admin.name = "Aisha Rahman"
        self.env["crm.lead"].create({"name": "Tour Late Lead", "type": "opportunity", "user_id": admin.id}).activity_schedule(
            "mail.mail_activity_data_todo", date_deadline=date.today() - timedelta(days=3), user_id=admin.id)
        self.start_tour("/odoo/apps-home", "tecbase_apps_home", login="admin")

    def test_edit_apps_tile(self):
        # D3: admin opens the TecBase apps switches from the Apps home; a user without Settings rights has no tile.
        self.start_tour("/odoo/apps-home", "tecbase_apps_home_edit_apps", login="admin")
        new_test_user(self.env, login="home_no_settings", groups="base.group_user,base.group_erp_manager")
        self.start_tour("/odoo/apps-home", "tecbase_apps_home_no_edit_apps", login="home_no_settings")

    def test_start_page(self):
        # D4: the Apps home after login.
        self.start_tour("/web/login", "tecbase_login_apps_home")

    def test_own_home_action(self):
        # D4: a user's own Home Action still wins.
        new_test_user(self.env, login="home_contacts", groups="base.group_user,base.group_partner_manager",
                      action_id=self.env.ref("contacts.action_contacts").id)
        self.start_tour("/web/login", "tecbase_login_home_action")

    def test_app_switcher(self):
        customer = self.env["res.partner"].create({"name": "Switcher Customer"})
        self.env["sale.order"].create({"partner_id": customer.id, "user_id": self.env.ref("base.user_admin").id})
        self.start_tour("/odoo/sales", "tecbase_app_switcher", login="admin")


class AppIcons:
    """Run 8a T-4: each app's picture loads on the Apps home, in the top bar and in the phone's Menu sheet."""

    allow_inherited_tests_method = True  # Odoo's loader runs only a class's own test methods without it

    def icons_tour(self, mode):
        with appearance(mode):
            self.start_tour("/odoo/apps-home", "tecbase_app_icons", login="admin", cookies={"color_scheme": mode})

    def test_light(self):
        self.icons_tour("light")

    def test_dark(self):
        self.icons_tour("dark")


@tagged("post_install", "-at_install")
class TestAppIcons1440(AppIcons, HttpCase):
    browser_size = "1440x900"


@tagged("post_install", "-at_install")
class TestAppIcons390(AppIcons, HttpCase):
    browser_size = "390x844"
