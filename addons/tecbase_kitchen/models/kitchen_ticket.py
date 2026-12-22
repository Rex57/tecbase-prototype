from collections import defaultdict

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import SQL, float_round

from odoo.addons.point_of_sale.receipt.pos_order_receipt import _get_str_notes

# Each state that a screen can ask for, with the states that it follows. From another state the action changes nothing: that screen is behind.
FOLLOWS = {"prepare": ("ready", "served"), "ready": ("prepare",), "served": ("ready",)}
SERVED_SHOWN = 6  # of each station; the board shows as many of all stations


class KitchenTicket(models.Model):
    """The dishes that one press of Order sends to one station. The dishes stay Odoo's preparation lines: a ticket only points at them."""

    _name = "tecbase.kitchen.ticket"
    _description = "Kitchen Ticket"
    _order = "sent_at, id"

    order_id = fields.Many2one("pos.order", required=True, index=True, ondelete="cascade")
    company_id = fields.Many2one(related="order_id.company_id", store=True, index=True)
    station_id = fields.Many2one("tecbase.kitchen.station", required=True, index=True, ondelete="restrict")
    state = fields.Selection([("prepare", "To prepare"), ("ready", "Ready to serve"), ("served", "Served")], required=True, default="prepare", index=True)
    sent_at = fields.Datetime(required=True, default=fields.Datetime.now)
    served_at = fields.Datetime()
    dish_ids = fields.One2many("tecbase.kitchen.dish", "ticket_id")

    @api.model
    def _send(self, prep_lines):
        """Make the tickets of new preparation lines: one for each press of Order and each station."""
        dishes = defaultdict(list)
        stations = self.env["tecbase.kitchen.station"]._of_till(prep_lines.prep_order_id.pos_order_id.config_id)  # the lines are of one order
        for line in prep_lines:
            if line.product_id.type != "combo":  # the line of a combo itself: its dishes have their own lines
                station = stations._for_categories(line.product_id.pos_categ_ids)
                if station:
                    dishes[line.prep_order_id, station].append(line)
        self.sudo().create([{
            "order_id": prep_order.pos_order_id.id,
            "station_id": station.id,
            "dish_ids": [(0, 0, {"prep_line_id": line.id}) for line in lines],
        } for (prep_order, station), lines in dishes.items()])

    @api.model
    def get_board(self):
        """The stations and the tickets that the user may read, for the Kitchen Display. It holds no price and no contact details."""
        tickets = self.search([("state", "!=", "served")])  # with the user's own right, in the user's companies
        served = self.browse()
        for station in self.env["tecbase.kitchen.station"].sudo().with_context(active_test=False).search([]):
            served |= self.search([("state", "=", "served"), ("station_id", "=", station.id)], order="served_at desc, id desc", limit=SERVED_SHOWN)
        tickets += served.sorted(lambda ticket: (ticket.served_at, ticket.id), reverse=True)
        stations = self.env["tecbase.kitchen.station"].sudo().search([])
        return {
            # A station has no company of its own: it is of the companies of its tills, or of all.
            "stations": stations.filtered(lambda station: not (tills := station._chosen_tills()) or tills.company_id & self.env.companies).read(["name"]),
            "tickets": [ticket._board_values() for ticket in tickets.sudo()],
        }

    def set_state(self, state):
        """The buttons All done, Served and Recall name the state they want, so two screens that press one give one result. The new board."""
        if state not in FOLLOWS:
            raise UserError(self.env._("A kitchen ticket has no such state."))
        for ticket in self._take():
            if ticket.state in FOLLOWS[state]:
                ticket.write({"state": state, "served_at": state == "served" and fields.Datetime.now()})
                ticket.dish_ids.done = state != "prepare"
        return self.get_board()

    def set_dish(self, dish_id, done):
        """A tap on a dish of a ticket in To prepare; with the last dish done, the ticket is Ready to serve. The new board."""
        for ticket in self._take():
            if ticket.state == "prepare":
                ticket.dish_ids.filtered(lambda dish: dish.id == dish_id).done = bool(done)
                if all(ticket.dish_ids.mapped("done")):
                    ticket.state = "ready"
        return self.get_board()

    def _take(self):
        """The tickets for an action of a user who may read them; without those of a deleted order, which a screen can still show."""
        tickets = self.exists()
        tickets.check_access("read")
        if tickets:
            # Two taps on two dishes write two rows: this write lets the database report them as a conflict, and Odoo runs the later one again.
            self.env.cr.execute(SQL("UPDATE tecbase_kitchen_ticket SET state = state WHERE id IN %s", tuple(tickets.ids)))
        return tickets.sudo()

    def _board_values(self):
        self.ensure_one()
        order, table = self.order_id, self.order_id.table_id
        if table:
            name = self.env._("Table %s", table.table_number)
        else:
            name = order.floating_order_name or self.env._("Order %s", order.tracking_number)
        return {
            "id": self.id,
            "state": self.state,
            "station": self.station_id.read(["name"])[0],
            "name": name,
            # Two floors can have the same table number.
            "floor": table.floor_id.name if len(order.config_id.floor_ids) > 1 and table else "",
            "guests": order.customer_count,
            "age": int((fields.Datetime.now() - (self.served_at or self.sent_at)).total_seconds()),
            "notes": [note for note in map(_get_str_notes, (order.internal_note, order.general_customer_note)) if note],
            "dishes": [dish._board_values() for dish in self.dish_ids],
        }


class KitchenDish(models.Model):
    """One of Odoo's preparation lines on a kitchen ticket."""

    _name = "tecbase.kitchen.dish"
    _description = "Dish on a Kitchen Ticket"

    ticket_id = fields.Many2one("tecbase.kitchen.ticket", required=True, index=True, ondelete="cascade")
    prep_line_id = fields.Many2one("pos.prep.line", required=True, index=True, ondelete="cascade")
    done = fields.Boolean()

    def _board_values(self):
        self.ensure_one()
        prep, line = self.prep_line_id, self.prep_line_id.pos_order_line_id
        typed = {value.custom_product_template_attribute_value_id: value.custom_value for value in line.custom_attribute_value_ids}
        options = prep.product_id.product_template_variant_value_ids | prep.attribute_value_ids
        return {
            "id": self.id,
            "done": self.done,
            "name": prep.product_id.name,
            "combo": line.combo_parent_id.product_id.name or "",
            "quantity": float_round(prep.quantity - prep.cancelled, precision_digits=3),
            "options": [f"{option.name}: {typed[option]}" if typed.get(option) else option.name for option in options],
            "notes": [note for note in map(_get_str_notes, (line.note, line.customer_note)) if note],
        }
