from collections import Counter
from datetime import UTC, timedelta

from odoo import fields, models
from odoo.tools import format_date

from .figures import day_start


class StockPickingType(models.Model):
    _inherit = "stock.picking.type"

    tecbase_week = fields.Json("Done this week", compute="_compute_tecbase_week")
    tecbase_till = fields.Boolean("Operation of a till", compute="_compute_tecbase_till")

    def _compute_tecbase_week(self):
        """The transfers done on each day of this week, Monday to Sunday of the user (run 8a D6):
        {"days": [{"day": "Mon", "count", "height" (% of the highest day), "title"}], "done": "4 done this week"}."""
        _ = self.env._
        today = fields.Date.context_today(self)
        days = [today - timedelta(days=today.weekday() - n) for n in range(7)]
        done = dict(self.env["stock.picking"]._read_group([
            ("picking_type_id", "in", self.ids), ("state", "=", "done"),
            ("date_done", ">=", day_start(self.env, days[0])), ("date_done", "<", day_start(self.env, days[-1] + timedelta(days=1))),
        ], ["picking_type_id"], ["date_done:array_agg"]))
        for operation in self:
            counts = Counter(moment.replace(tzinfo=UTC).astimezone(self.env.tz).date() for moment in done.get(operation, ()))
            highest = max(counts.values(), default=1)
            operation.tecbase_week = {
                "days": [{
                    "day": format_date(self.env, day, date_format="EEE"), "count": counts[day], "title": _("%s done", counts[day]),
                    "height": counts[day] and max(4, round(counts[day] / highest * 100)),  # one transfer is still seen
                } for day in days],
                "done": _("%s done this week", sum(counts.values())),
            }

    def _compute_tecbase_till(self):
        # The warehouse's own one, or one that a till uses. A stock user may not read the tills: only if there is one.
        tills = self.env["pos.config"].sudo().search([("picking_type_id", "in", self.ids)])
        for operation in self:
            operation.tecbase_till = operation in (tills.picking_type_id + operation.warehouse_id.pos_type_id)

    def tecbase_new_transfer(self):
        """Odoo's action of the operation's transfers, at a new one."""
        return {**self.get_stock_picking_action_picking_type(), "view_mode": "form", "views": [(False, "form")]}
