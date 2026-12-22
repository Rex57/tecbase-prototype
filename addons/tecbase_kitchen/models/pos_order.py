from odoo import api, fields, models
from odoo.fields import Command
from odoo.tools import float_round

from odoo.addons.point_of_sale.receipt.pos_order_receipt import _get_str_notes


def _known(commands, records):
    """The commands with each CREATE of a record that is there already (the same uuid) as an UPDATE of it."""
    ids = {record.uuid: record for record in records}
    result = []
    for command in commands:
        if command[0] == Command.CREATE and (record := ids.get(command[2].get("uuid"))):
            values = dict(command[2])
            if "prep_line_ids" in values:
                values["prep_line_ids"] = _known(values["prep_line_ids"], record.prep_line_ids)
            command = [Command.UPDATE, record.id, values]
        result.append(command)
    return result


class PosOrder(models.Model):
    _inherit = "pos.order"

    def write(self, vals):
        result = super().write(vals)
        if "state" in vals:  # paid, cancelled, or the register closes
            self.env["tecbase.kitchen.ticket"].sudo().search([("order_id", "in", self.ids)])._tell_boards()
        return result

    def _process_order(self, order, existing_order):
        """The till's sync brings Odoo's preparation lines of each press of Order: the new ones make kitchen tickets."""
        before = existing_order._tecbase_prepared() if existing_order else {}
        if existing_order and order.get("prep_order_ids"):
            # A till that got no answer sends the same press again; Odoo knows the lines and payments of such a sync, not these.
            order["prep_order_ids"] = _known(order["prep_order_ids"], existing_order.prep_order_ids)
        # Another order was merged into this one before the server had it: Odoo updates the presses, and leaves them on the other order.
        merged = [command[1] for command in order.get("prep_order_ids") or [] if command[0] == Command.UPDATE]
        # The till also moved the preparation lines to other order lines. The commands of the order lines name them, but Odoo links those of a new line
        # only for one of the presses.
        named = {}
        for command in order.get("lines") or []:
            if command[0] in (Command.CREATE, Command.UPDATE):
                key = command[2].get("uuid") if command[0] == Command.CREATE else command[1]
                named.update((prep[1], key) for prep in command[2].get("prep_line_ids") or [] if prep[0] == Command.UPDATE)
        order_id = super()._process_order(order, existing_order)
        self.env["pos.prep.order"].browse(merged).exists().pos_order_id = order_id
        lines = {key: line for line in self.browse(order_id).lines for key in (line.uuid, line.id)}
        for prep in self.browse(order_id).prep_order_ids.prep_line_ids:  # only its own: a till can name any id
            if (line := lines.get(named.get(prep.id))) and prep.pos_order_line_id != line:
                prep.pos_order_line_id = line
        self.browse(order_id)._tecbase_send(before)
        return order_id

    @api.model
    def sync_from_ui(self, orders):
        uuids = [order["uuid"] for order in orders]  # Odoo takes it out of an order that it knows
        result = super().sync_from_ui(orders)
        # The till pays an order before it sends the dishes that wait for Order, and Odoo takes no preparation lines for a paid order. So
        # the server makes them, as Odoo does for a self-order. After the answer: with these lines in it, the till's printer prints nothing.
        for order in self.search([("uuid", "in", uuids), ("state", "=", "paid")]):
            if self.env["tecbase.kitchen.station"]._of_till(order.config_id):
                order._send_order()
        return result

    def _tecbase_prepared(self):
        """The preparation lines of the order with their quantities, to compare with after a change (_tecbase_send)."""
        return {line: line.quantity for line in self.prep_order_ids.prep_line_ids}

    def _tecbase_send(self, before):
        """Send the preparation lines that are not in `before` to the kitchen."""
        lines = self.sudo().prep_order_ids.prep_line_ids
        old = lines.filtered(lambda line: line in before)
        for line in lines - old:
            if line.prep_order_id in old.prep_order_id and not line.tecbase_split_from:
                # A new line in an old press: the cashier made a combo of dishes, and Odoo moves their quantity to the lines of the combo.
                source = old.filtered(lambda other: (other.prep_order_id, other.product_id, other.attribute_value_ids) == (line.prep_order_id, line.product_id, line.attribute_value_ids) and other.quantity < before[other])[:1]
                if source:
                    before[source] -= line.quantity
                    line.tecbase_split_from = source.uuid
        self.env["tecbase.kitchen.ticket"]._send(self, lines - old)

    def _tecbase_notes(self):
        return [note for note in map(_get_str_notes, (self.internal_note, self.general_customer_note)) if note]


class PosPrepOrder(models.Model):
    _inherit = "pos.prep.order"

    @api.model
    def update_last_order_change(self, order):
        """Odoo's preparation lines of an order that no till sent: a self-order, and a paid order (sync_from_ui)."""
        before = order._tecbase_prepared()
        super().update_last_order_change(order)
        order._tecbase_send(before)


class PosPrepLine(models.Model):
    _inherit = "pos.prep.line"

    tecbase_split_from = fields.Char(copy=False, help="The uuid of the preparation line that this one is a part of, after a split bill (static/src/pos/split_bill.js) or a new combo")

    def _tecbase_left(self):
        """The quantity that the kitchen still has to make: 0 for a cancelled dish, and for one that moved to another line."""
        return 0 if self.prep_order_id.pos_order_id.state == "cancel" else max(float_round(self.quantity - self.cancelled, precision_digits=3), 0)

    def _tecbase_course(self):
        line = self.pos_order_line_id
        return (line.combo_parent_id or line).course_id

    def _tecbase_notes(self):
        line = self.pos_order_line_id
        return [note for note in map(_get_str_notes, (line.note, line.customer_note)) if note]
