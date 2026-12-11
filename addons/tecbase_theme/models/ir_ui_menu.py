from odoo import api, fields, models

# Odoo's apps that are not on the Apps home (decision "Odoo's other apps"); Settings has its own entry (D3).
LEFT_OUT = (
    "mail.menu_root_discuss",
    "calendar.mail_menu_calendar",
    "spreadsheet_dashboard.spreadsheet_dashboard_menu_root",
    "base.menu_administration",
)


class IrUiMenu(models.Model):
    _inherit = "ir.ui.menu"

    # The Apps home group of a root menu; none means Other (design: The look module).
    tecbase_group = fields.Selection([
        ("sales", "Sales"),
        ("customers", "Customers"),
        ("marketing", "Marketing"),
        ("supply_chain", "Supply chain"),
        ("finance", "Finance"),
        ("other", "Other"),
    ])
    # The app's colour on its Apps home tile (the prototype's workspace-context.js); none means TecBase blue.
    tecbase_color = fields.Char()

    @api.model
    def get_tecbase_home(self):
        """The Apps home of the current user: the groups in order, each with its visible apps and their count lines."""
        left_out = [self.env.ref(xmlid, raise_if_not_found=False) for xmlid in LEFT_OUT]
        apps = self.get_user_roots().filtered(lambda menu: menu not in left_out)
        lines = apps._tecbase_home_counts()
        xmlids = apps._get_menuitems_xmlids()
        home = []
        for key, name in self._fields["tecbase_group"]._description_selection(self.env):
            members = apps.filtered(lambda menu: (menu.tecbase_group or "other") == key)
            if members:
                home.append({"id": key, "name": name, "apps": [{
                    "id": menu.id,
                    "name": menu.name,
                    "color": menu.tecbase_color or False,
                    "xmlid": xmlids.get(menu.id, ""),
                    "icon": f"/web/image/ir.ui.menu/{menu.id}/web_icon_data" if menu.web_icon_data else False,
                    "lines": lines.get(menu.id, []),
                } for menu in members]})
        return home

    def _tecbase_home_counts(self):
        """The count lines of the apps in self, {menu id: [lines]}; a module adds its own by inheritance (REQ-8)."""
        return {}
