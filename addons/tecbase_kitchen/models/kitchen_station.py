from odoo import fields, models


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
    late_minutes = fields.Integer("Late after", default=15, required=True, help="Minutes: a ticket in To prepare that waits longer turns red")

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
