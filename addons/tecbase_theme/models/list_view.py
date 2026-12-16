from odoo import api, models

TEXT = ("char", "text", "many2one", "reference")


class Base(models.AbstractModel):
    _inherit = "base"

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        """The record's name in a list is bold, as in the prototype, and keeps 200 px: Odoo shrinks a text column to 80 (run 8a F1, F5).

        The name is the model's own name field (an expense's description, not its employee), or else the first text column.
        """
        arch, view = super()._get_view(view_id, view_type, **options)
        if view_type == "list":
            columns = [column for column in arch.iterchildren("field", "column") if self._tecbase_is_text(column)]
            name = next((column for column in columns if column.get("name") == self._rec_name), columns[0] if columns else None)
            if name is not None:
                if not name.get("width"):  # Odoo's own, such as a transfer's 110 px
                    name.set("width", "[200px]")
                for field in [name] if name.tag == "field" else name.iterchildren("field"):
                    field.set("class", f"{field.get('class', '')} o_tecbase_name".strip())
        return arch, view

    def _tecbase_is_text(self, column):
        """Whether a list's column holds text and shows for every user."""
        field = column if column.tag == "field" else next(column.iterchildren("field"), column)
        return (
            field.get("name") in self._fields and self._fields[field.get("name")].type in TEXT
            and column.get("column_invisible", "0") in ("0", "False") and field.get("invisible") not in ("1", "True")
            and field.get("optional") != "hide" and not column.get("groups")
        )
