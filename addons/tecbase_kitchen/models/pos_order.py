from odoo import models
from odoo.fields import Command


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

    def _process_order(self, order, existing_order):
        """The till's sync brings Odoo's preparation lines of each press of Order: the new ones make kitchen tickets."""
        before = self.env["pos.prep.line"]
        if existing_order:
            before = existing_order.prep_order_ids.prep_line_ids
            if order.get("prep_order_ids"):
                # A till that got no answer sends the same press again; Odoo knows the lines and payments of such a sync, not these.
                order["prep_order_ids"] = _known(order["prep_order_ids"], existing_order.prep_order_ids)
        order_id = super()._process_order(order, existing_order)
        self.env["tecbase.kitchen.ticket"]._send(self.browse(order_id).prep_order_ids.prep_line_ids - before)
        return order_id
