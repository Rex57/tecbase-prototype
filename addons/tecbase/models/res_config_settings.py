import re

from odoo import api, fields, models

# The TecBase apps switches (D5): settings field -> the app's root menu. Off archives the menu, on restores it;
# no data is deleted and access rights stay Odoo's.
TECBASE_APPS = {
    "tecbase_app_crm": "crm.crm_menu_root",
    "tecbase_app_sale": "sale.sale_menu_root",
    "tecbase_app_point_of_sale": "point_of_sale.menu_point_root",
    "tecbase_app_contacts": "contacts.menu_contacts",
    "tecbase_app_purchase": "purchase.menu_purchase_root",
    "tecbase_app_stock": "stock.menu_stock_root",
    "tecbase_app_account": "account.menu_finance",
    "tecbase_app_hr_expense": "hr_expense.menu_hr_expense_root",
    "tecbase_app_hr": "hr.menu_hr_root",
}
# An app in Odoo's settings form -> its icon (tecbase_theme/static/src/img/apps); every other one has the icon of Settings.
APP_ICONS = {
    "crm": "crm", "sale_management": "sales", "point_of_sale": "pos", "contacts": "contacts", "purchase": "purchase", "stock": "inventory",
    "account": "invoicing", "hr_expense": "expenses", "hr": "employees", "calendar": "calendar",
}


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    tecbase_version = fields.Char("Version", compute="_compute_tecbase_version")
    tecbase_daily_backup = fields.Boolean("Daily backup")
    tecbase_app_crm = fields.Boolean("CRM")
    tecbase_app_sale = fields.Boolean("Sales")
    tecbase_app_point_of_sale = fields.Boolean("Point of Sale app")  # "Point of Sale" is pos_config_id's label
    tecbase_app_contacts = fields.Boolean("Contacts")
    tecbase_app_purchase = fields.Boolean("Purchase")
    tecbase_app_stock = fields.Boolean("Inventory")
    tecbase_app_account = fields.Boolean("Invoicing")
    tecbase_app_hr_expense = fields.Boolean("Expenses")
    tecbase_app_hr = fields.Boolean("Employees")

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        """Hide what never turns on: the boxes that open Odoo's upgrade window (REQ-3) and those of a module that TecBase lacks."""
        arch, view = super()._get_view(view_id, view_type, **options)
        modules = set(self.env["ir.module.module"].sudo().search([]).mapped("name"))

        def idle(field):
            box = re.match(r"(?:pos_)?module_(\w+)", field.get("name"))
            return field.get("widget", "").startswith("upgrade_") or bool(box and box[1] not in modules)

        for field in filter(idle, arch.xpath("//field")):
            setting = next(field.iterancestors("setting"), None)
            if setting is None or not all(map(idle, setting.iter("field"))):  # a working option beside it stays
                field.set("invisible", "1")
                for label in (setting if setting is not None else arch).xpath(f".//label[@for='{field.get('name')}']"):
                    label.set("invisible", "1")
            else:
                setting.set("invisible", "1")
        for block in arch.xpath("//block[setting]"):  # its title alone must not show
            shown = block.xpath("setting[not(@invisible='1')]")
            if not shown:
                block.set("invisible", "1")
            elif not block.get("groups") and all(setting.get("groups") for setting in shown) and len(block) == len(block.xpath("setting")):
                block.set("groups", ",".join(dict.fromkeys(setting.get("groups") for setting in shown)))
        for app in arch.xpath("//app"):
            app.set("logo", f"/tecbase_theme/static/src/img/apps/{APP_ICONS.get(app.get('name'), 'settings')}.svg")
        return arch, view

    def _compute_tecbase_version(self):
        self.tecbase_version = self.env["ir.http"]._tecbase_version()

    def _backup_cron(self):
        # A missing Backup Scheduler job reads as off and is not written.
        cron = self.env.ref("auto_backup.ir_cron_backup_scheduler_0", raise_if_not_found=False)
        return cron.sudo() if cron else self.env["ir.cron"]

    @api.model
    def get_values(self):
        res = super().get_values()
        res["tecbase_daily_backup"] = bool(self._backup_cron().active)
        for field, xmlid in TECBASE_APPS.items():
            res[field] = self.env.ref(xmlid).active
        return res

    def set_values(self):
        super().set_values()
        for field, xmlid in TECBASE_APPS.items():
            menu = self.env.ref(xmlid)
            if menu.active != self[field]:
                # tecbase_hidden keeps the app off through module updates (ir.ui.menu._register_hook).
                menu.write({"active": self[field], "tecbase_hidden": not self[field]})
        cron = self._backup_cron()
        # Writing a cron locks its table: write only on a change, as crm does.
        if cron and cron.active != self.tecbase_daily_backup:
            cron.active = self.tecbase_daily_backup
