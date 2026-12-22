from collections import defaultdict

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import SQL

# Each state that a screen can ask for, with the states that it follows. From another state the action changes nothing: that screen is behind.
FOLLOWS = {"prepare": ("ready", "served"), "ready": ("prepare",), "served": ("ready",)}
HOURS_SHOWN = 12  # an older ticket is on no board; its record stays
SERVED_SHOWN = 6  # of each station; the board shows as many of all stations


class KitchenTicket(models.Model):
    """The dishes of one course that one press of Order sends to one station. The dishes stay Odoo's preparation lines: a ticket only points at them."""

    _name = "tecbase.kitchen.ticket"
    _description = "Kitchen Ticket"
    _order = "sent_at, id"

    order_id = fields.Many2one("pos.order", required=True, index=True, ondelete="cascade")
    company_id = fields.Many2one(related="order_id.company_id", store=True, index=True)
    station_id = fields.Many2one("tecbase.kitchen.station", required=True, index=True, ondelete="restrict")
    state = fields.Selection([("prepare", "To prepare"), ("ready", "Ready to serve"), ("served", "Served")], required=True, default="prepare", index=True)
    sent_at = fields.Datetime(required=True, default=fields.Datetime.now)
    ready_at = fields.Datetime()
    served_at = fields.Datetime()
    dish_ids = fields.One2many("tecbase.kitchen.dish", "ticket_id")
    course_id = fields.Many2one("restaurant.order.course", ondelete="set null", index="btree_not_null")
    waits = fields.Boolean(help="The waiter did not fire the course yet: the ticket takes no action, and its time starts when it does")
    cancelled = fields.Boolean(compute="_compute_cancelled", store=True, help="No dish of the ticket is left to make")
    seen_note = fields.Text(help="The notes of the order that the chef knows: other notes show as changed")

    # The columns of the list of tickets: a chef reads them, and has no right to the order and the station.
    order_name = fields.Char("Order", related="order_id.pos_reference")
    table_name = fields.Char("Table", related="order_id.table_id.display_name")
    station_name = fields.Char("Station", related="station_id.name")
    dish_count = fields.Integer("Dishes", compute="_compute_dish_count", compute_sudo=True)
    minutes_to_ready = fields.Integer("Minutes to ready", compute="_compute_minutes_to_ready")

    @api.model
    def fields_get(self, allfields=None, attributes=None):
        """Custom Group offers one Order (the receipt number: an open order has no name yet) and one Station."""
        result = super().fields_get(allfields, attributes)
        for name in {"order_id", "station_name"} & result.keys():
            if "groupable" in result[name]:
                result[name]["groupable"] = False
        return result

    @api.depends("order_id.state", "dish_ids.prep_line_id.quantity", "dish_ids.prep_line_id.cancelled")
    def _compute_cancelled(self):
        for ticket in self:
            ticket.cancelled = not ticket._dishes_left()

    @api.depends("dish_ids.prep_line_id.quantity", "dish_ids.prep_line_id.cancelled", "order_id.state")
    def _compute_dish_count(self):
        for ticket in self:
            ticket.dish_count = sum(dish.prep_line_id._tecbase_left() for dish in ticket.dish_ids)

    @api.depends("sent_at", "ready_at")
    def _compute_minutes_to_ready(self):
        for ticket in self:
            ticket.minutes_to_ready = ticket.ready_at and (ticket.ready_at - ticket.sent_at).total_seconds() // 60

    def _dishes_left(self):
        return self.dish_ids.filtered(lambda dish: dish.prep_line_id._tecbase_left())

    @api.model
    def _send(self, order, prep_lines):
        """Make the tickets of new preparation lines of the order: one for each press of Order, each station and each course."""
        self, order, prep_lines = self.sudo(), order.sudo(), prep_lines.sudo()
        Dish = self.env["tecbase.kitchen.dish"]
        merged = Dish.search([("prep_line_id", "in", prep_lines.ids)])  # another order came into this one, with its presses
        merged.ticket_id.order_id = order
        # The line of a combo itself makes no dish: its dishes have their own lines.
        new = (prep_lines - merged.prep_line_id).filtered(lambda line: line.product_id.type != "combo" and line._tecbase_left())
        sources = {dish.prep_line_id.uuid: dish for dish in Dish.search([("prep_line_id.uuid", "in", new.filtered("tecbase_split_from").mapped("tecbase_split_from"))])}
        stations = self.env["tecbase.kitchen.station"]._of_till(order.config_id)
        dishes = defaultdict(list)
        for line in new:
            source = sources.get(line.tecbase_split_from, Dish)  # a part of a dish that the kitchen has keeps its station, state and times
            if station := source.ticket_id.station_id or stations._for_categories(line.product_id.pos_categ_ids):
                dishes[line.prep_order_id, station, line._tecbase_course(), source.ticket_id].append((line, source))
        self.create([{
            "order_id": order.id,
            "station_id": station.id,
            "course_id": course.id,
            # The till fires no course of the new order of a split bill: a dish that the kitchen makes already does not wait again.
            **({name: ticket[name] for name in ("sent_at", "served_at", "seen_note", "waits")} if ticket else {"seen_note": "\n".join(order._tecbase_notes()), "waits": bool(course)}),
            # The first ticket can be Ready because a dish that is not done moved here.
            **({"state": ticket.state, "ready_at": ticket.ready_at} if ticket and all(source.done for _line, source in lines) else {}),
            "dish_ids": [(0, 0, {
                "prep_line_id": line.id, "done": source.done, "seen_note": source.seen_note if source else "\n".join(line._tecbase_notes()),
            }) for line, source in lines],
        } for (_press, station, course, ticket), lines in dishes.items()])
        self.search([("order_id", "=", order.id), ("waits", "=", True)])._start_courses()
        self.search([("order_id", "=", order.id), ("state", "=", "prepare")])._ready_when_done()
        self.search([("order_id", "=", order.id)])._tell_boards()

    def _tell_boards(self):
        """Tell each open board that tickets changed. The message holds nothing of them: each board reads what its user may see."""
        if self:
            self.env.ref("tecbase_kitchen.group_kitchen")._bus_send("tecbase_kitchen/changed", {})

    def _start_courses(self):
        """Start the tickets that wait, when their course is fired or the order is paid. A dish that the waiter moved to another course goes with it."""
        for ticket in self:
            for course, dishes in ticket.dish_ids.grouped(lambda dish: dish.prep_line_id._tecbase_course() or ticket.course_id).items():
                part = ticket
                if course != ticket.course_id and dishes != ticket.dish_ids:
                    part = ticket.copy({"dish_ids": False})
                    dishes.ticket_id = part
                part.course_id = course
                if not course or course.fired or ticket.order_id.state != "draft":
                    part.write({"waits": False, "sent_at": fields.Datetime.now()})

    def _ready_when_done(self):
        for ticket in self:
            if (left := ticket._dishes_left()) and all(left.mapped("done")):
                ticket.write({"state": "ready", "ready_at": fields.Datetime.now()})

    @api.model
    def _shown(self):
        return [("sent_at", ">=", fields.Datetime.subtract(fields.Datetime.now(), hours=HOURS_SHOWN))]

    @api.model
    def get_tables(self):
        """The kitchen state of each table with an open order, for the floor plan of the till: ready when one of its tickets is, else late
        with the minutes of its oldest late ticket, else cooking."""
        tables, now = {}, fields.Datetime.now()
        # With the user's own right, the oldest first; then sudo, as in get_board.
        tickets = self.search([*self._shown(), ("state", "in", ("prepare", "ready")), ("waits", "=", False), ("cancelled", "=", False)]).sudo()
        for ticket in tickets.filtered(lambda ticket: ticket.order_id.state == "draft" and ticket.order_id.table_id):
            table = tables.setdefault(ticket.order_id.table_id.id, {"state": "cooking"})
            minutes = int((now - ticket.sent_at).total_seconds() // 60)
            if ticket.state == "ready":
                tables[ticket.order_id.table_id.id] = {"state": "ready"}
            elif table["state"] == "cooking" and minutes >= ticket.station_id.late_minutes:
                table.update(state="late", minutes=minutes)
        return tables

    @api.model
    def get_board(self):
        """The stations and the tickets that the user may read, for the Kitchen Display. It holds no price and no contact details."""
        shown = self._shown()
        # Ready and Served tickets go when the register closes. Sudo: a chef may read no order.
        at_work = [("order_id", "in", self.env["pos.order"].sudo()._search([("session_id.state", "!=", "closed")]))]
        # With the user's own right, in the user's companies.
        tickets = self.search([*shown, "|", ("state", "=", "prepare"), "&", ("state", "=", "ready"), *at_work])
        served = self.browse()
        for station in self.env["tecbase.kitchen.station"].sudo().with_context(active_test=False).search([]):
            served |= self.search([*shown, *at_work, ("state", "=", "served"), ("station_id", "=", station.id), ("cancelled", "=", False)], order="served_at desc, id desc", limit=SERVED_SHOWN)
        tickets += served.sorted(lambda ticket: (ticket.served_at, ticket.id), reverse=True)
        stations = self.env["tecbase.kitchen.station"].sudo().search([])
        return {
            # A station has no company of its own: it is of the companies of its tills, or of all.
            "stations": stations.filtered(lambda station: not (tills := station._chosen_tills()) or tills.company_id & self.env.companies).read(["name", "late_minutes"]),
            "tickets": [values for ticket in tickets.sudo() if (values := ticket._board_values())["dishes"]],  # none: all moved to another order
        }

    def set_state(self, state):
        """The buttons All done, Served and Recall name the state they want, so two screens that press one give one result. The new board."""
        if state not in FOLLOWS:
            raise UserError(self.env._("A kitchen ticket has no such state."))
        tickets = self._take()
        for ticket in tickets:
            if ticket.state in FOLLOWS[state] and not ticket._is_waiting():
                reached = "served" if state == "ready" and ticket.cancelled else state  # nothing to serve: it leaves the board
                now = fields.Datetime.now()
                ticket.write({"state": reached, "served_at": reached == "served" and now, "ready_at": now if reached == "ready" else reached == "served" and ticket.ready_at})
                ticket.dish_ids.done = state != "prepare"
                if state == "ready":
                    ticket._see(ticket.dish_ids)
        tickets._tell_boards()
        return self.get_board()

    def set_dish(self, dish_id, done):
        """A tap on a dish of a ticket in To prepare; with the last dish done, the ticket is Ready to serve. The new board."""
        tickets = self._take()
        for ticket in tickets:
            if ticket.state == "prepare" and not ticket._is_waiting():
                dish = ticket._dishes_left().filtered(lambda dish: dish.id == dish_id)
                dish.done = bool(done)
                if dish:
                    ticket._see(dish)
                ticket._ready_when_done()
        tickets._tell_boards()
        return self.get_board()

    def _is_waiting(self):
        """A cancelled ticket does not wait: All done takes it off the board."""
        return self.waits and not self.cancelled

    def _see(self, dishes):
        """The chef saw the notes of these dishes, and those of the order."""
        self.seen_note = "\n".join(self.order_id._tecbase_notes())
        for dish in dishes:
            dish.seen_note = "\n".join(dish._notes())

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
            "station": self.station_id.read(["name", "late_minutes"])[0],
            "name": name,
            # Two floors can have the same table number.
            "floor": table.floor_id.name if len(order.config_id.floor_ids) > 1 and table else "",
            "guests": order.customer_count,
            "course": self.course_id.name or "",
            "waits": self._is_waiting(),
            "age": int((fields.Datetime.now() - (self.served_at or self.sent_at)).total_seconds()),
            "notes": (notes := order._tecbase_notes()),
            "changed": not self.cancelled and "\n".join(notes) != (self.seen_note or ""),
            "dishes": [dish._board_values() for dish in self.dish_ids if dish.prep_line_id.quantity],
        }


class KitchenDish(models.Model):
    """One of Odoo's preparation lines on a kitchen ticket."""

    _name = "tecbase.kitchen.dish"
    _description = "Dish on a Kitchen Ticket"

    ticket_id = fields.Many2one("tecbase.kitchen.ticket", required=True, index=True, ondelete="cascade")
    prep_line_id = fields.Many2one("pos.prep.line", required=True, index=True, ondelete="cascade")
    done = fields.Boolean()
    seen_note = fields.Text(help="The notes of the dish that the chef knows: other notes show as changed")

    def _notes(self):
        """The notes of the dish now; a dish that the order does not have any more keeps the ones that the chef knows."""
        return self.prep_line_id._tecbase_notes() if self.prep_line_id.pos_order_line_id else (self.seen_note or "").splitlines()

    def _board_values(self):
        self.ensure_one()
        prep, line = self.prep_line_id, self.prep_line_id.pos_order_line_id
        typed = {value.custom_product_template_attribute_value_id: value.custom_value for value in line.custom_attribute_value_ids}
        left, notes = prep._tecbase_left(), self._notes()
        options = prep.product_id.product_template_variant_value_ids | prep.attribute_value_ids
        return {
            "id": self.id,
            "done": self.done,
            "cancelled": not left,
            "changed": bool(left) and "\n".join(notes) != (self.seen_note or ""),
            "name": prep.product_id.name,
            "combo": line.combo_parent_id.product_id.name or "",
            "quantity": left or prep.quantity,
            "options": [f"{option.name}: {typed[option]}" if typed.get(option) else option.name for option in options],
            "notes": notes,
        }
