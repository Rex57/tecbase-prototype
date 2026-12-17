"""The Dashboard view (run 8b D4): a view type of Odoo's web client, as Odoo's hierarchy view adds its type (web_hierarchy).

The view asks the report model tecbase_panels(domain, page) and draws the panels it gets (models/figures.py, static/src/dashboard_view.js).
"""

from odoo import fields, models


class IrUiView(models.Model):
    _inherit = "ir.ui.view"

    type = fields.Selection(selection_add=[("dashboard", "Dashboard")])

    def _get_view_info(self):
        return {"dashboard": {"icon": "dashboard"}} | super()._get_view_info()


class IrActionsAct_WindowView(models.Model):
    _inherit = "ir.actions.act_window.view"

    view_mode = fields.Selection(selection_add=[("dashboard", "Dashboard")], ondelete={"dashboard": "cascade"})
