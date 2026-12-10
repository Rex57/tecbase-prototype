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


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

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
