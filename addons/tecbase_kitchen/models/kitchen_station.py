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

    def _of_till(self, till):
        """The stations of a till, in their order; a shop till has none."""
        if not till.module_pos_restaurant:
            return self.browse()
        # An archived till is still a chosen one: without it, its station would be the station of every till.
        return self.sudo().search([]).filtered(lambda station: till in (chosen := station.with_context(active_test=False).config_ids) or not chosen)

    def _for_categories(self, categories):
        """The one station in self that makes a product of these categories: the first that has one of them or its parent, else the
        first that takes all other categories. A product with no category goes to no station."""
        path = categories
        while parents := path.parent_id - path:
            path |= parents
        own = self.filtered(lambda station: station.category_ids & path)
        return (own or self.filtered(lambda station: path and station.takes_other))[:1]
