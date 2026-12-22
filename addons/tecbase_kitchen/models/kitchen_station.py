from odoo import api, fields, models
from odoo.exceptions import UserError


class KitchenStation(models.Model):
    _name = "tecbase.kitchen.station"
    _description = "Kitchen Station"
    _order = "sequence, id"

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    config_ids = fields.Many2many("pos.config", string="Tills", domain="[('module_pos_restaurant', '=', True)]", help="None chosen: every restaurant till")
    category_ids = fields.Many2many("pos.category", string="Categories")
    takes_other = fields.Boolean("Takes all other categories")
    late_minutes = fields.Integer("Late after (minutes)", default=15, required=True, help="A ticket in To prepare that waits longer turns red")

    _late_minutes_positive = models.Constraint("CHECK(late_minutes > 0)", "The late time must be 1 minute or more.")

    @api.ondelete(at_uninstall=False)
    def _unlink_except_with_tickets(self):
        for station in self:
            if self.env["tecbase.kitchen.ticket"].sudo().search_count([("station_id", "=", station.id)], limit=1):
                raise UserError(self.env._("%s has tickets, so it cannot be deleted. Archive it: it then takes no new ticket.", station.name))

    def _of_till(self, till):
        """The stations of a till, in their order; a shop till has none."""
        if not till.module_pos_restaurant:
            return self.browse()
        return self.sudo().search([]).filtered(lambda station: till in (chosen := station._chosen_tills()) or not chosen)

    def _chosen_tills(self):
        """The chosen tills with the archived ones: without them, the station of an archived till would be the station of every till."""
        return self.with_context(active_test=False).config_ids

    def _for_categories(self, categories):
        """The one station in self that makes a product of these categories: the first that has one of them or its parent, else the
        first that takes all other categories. A product with no category goes to no station."""
        path = categories
        while parents := path.parent_id - path:
            path |= parents
        own = self.filtered(lambda station: station.category_ids & path)
        return (own or self.filtered(lambda station: path and station.takes_other))[:1]
