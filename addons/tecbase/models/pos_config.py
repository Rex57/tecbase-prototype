from odoo import fields, models
from odoo.tools import format_date

from .figures import NO_VALUE, cashiers, day_and_time, drawer_cash


class PosConfig(models.Model):
    _inherit = "pos.config"

    tecbase_card = fields.Json("Card on the dashboard", compute="_compute_tecbase_card")

    def _compute_tecbase_card(self):
        """The till's kind, lines and button on the Point of Sale dashboard (run 8a D6): {"kind", "lines": [{"key", "label", "value"}], "button"}, as text."""
        _ = self.env._
        sessions = self.env["pos.session"].search([("config_id", "in", self.ids), ("state", "!=", "closed")], order="id")
        current = {session.config_id: session for session in sessions}  # the newest, as Odoo's current session
        cash = drawer_cash(sessions)
        drafts = {
            session: (orders, tables)
            for session, orders, tables in self.env["pos.order"]._read_group(
                [("session_id", "in", sessions.ids), ("state", "=", "draft")], ["session_id"], ["__count", "table_id:count_distinct"],
            )
        }
        for till in self:
            session = current.get(till, sessions.browse())
            orders, tables = drafts.get(session, (0, 0))
            opened = session.state == "opened"
            lines = [
                ("status", _("Status"), {
                    "opening_control": _("Opening control"),
                    "opened": _("Open since %s", day_and_time(self.env, session.start_at)) if opened else "",
                    "closing_control": _("Closing control"),
                }.get(session.state, _("Closed"))),
                ("cashier", _("Cashier"), cashiers(session) if session else NO_VALUE),
                ("orders", _("Orders in progress"), str(orders)),
                ("session", _("Session"), session.name if session.name not in (False, "/") else NO_VALUE),  # it gets its name when it opens
            ]
            kiosk = "self_ordering_mode" in till._fields and till.self_ordering_mode == "kiosk"  # the module pos_self_order
            if till.module_pos_restaurant and not kiosk:
                lines.append(("tables", _("Tables in use"), _("%(used)s of %(all)s", used=tables, all=len(till.floor_ids.table_ids))))
            lines.append(("balance", _("Balance"), till.currency_id.format(cash[session] if session else till.current_cash_register_balance)))
            if not session and till.last_session_closing_date:
                lines.append(("closing", _("Last closing"), format_date(self.env, till.last_session_closing_date, date_format="MMM d, y")))

            kind = _("Kiosk") if kiosk else _("Restaurant") if till.module_pos_restaurant else _("Shop")
            if session.state == "closing_control":
                button = _("Close")
            elif opened:
                button = _("Open floor plan") if till.module_pos_restaurant else _("Continue selling")
            else:
                button = _("Open register")
            till.tecbase_card = {"kind": kind, "lines": [{"key": key, "label": label, "value": value} for key, label, value in lines], "button": button}

    def _compute_custom_info(self):
        super()._compute_custom_info()
        # Odoo's placeholder "Your logo" never shows in the POS (D2): no logo, so the screens and receipts show the name.
        for config in self:
            if config.company_id.uses_default_logo and not (config.use_custom_receipt_info and config.custom_logo):
                config.logo = False

    def _get_customer_display_data(self):
        return {
            **super()._get_customer_display_data(),
            "company_name": self.company_id.name,
            "has_logo": bool(self.logo),
        }
