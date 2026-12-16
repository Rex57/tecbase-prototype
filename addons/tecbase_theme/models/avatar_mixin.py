from odoo import models
from odoo.tools import BinaryBytes, html_escape


class AvatarMixin(models.AbstractModel):
    _inherit = "avatar.mixin"

    def _avatar_generate_svg(self):
        """The prototype's initials (app-view.css .av-avatar, run 8a D11) in place of Odoo's letter on a random colour.

        One picture for both modes: an SVG in a page follows the page's color-scheme.
        """
        initials = "".join(word[0] for word in self[self._avatar_name_field].split()[:2]).upper()
        return BinaryBytes((
            '<?xml version="1.0" encoding="UTF-8" ?>'
            '<svg height="180" width="180" xmlns="http://www.w3.org/2000/svg">'
            '<style>rect{fill:#edf2f9}text{fill:#205ad2}@media(prefers-color-scheme:dark){rect{fill:#1c2d47}text{fill:#91b6ff}}</style>'
            '<rect height="180" width="180"/>'
            f'<text font-size="78" font-weight="700" text-anchor="middle" x="90" y="118" font-family="sans-serif">{html_escape(initials)}</text>'
            '</svg>'
        ).encode(), filename="avatar.svg")
