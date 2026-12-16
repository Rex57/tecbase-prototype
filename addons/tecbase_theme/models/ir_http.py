import os

from odoo import models
from odoo.http import request


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    def color_scheme(self):
        # Odoo Community always answers "light"; the Appearance switch writes this cookie (D3).
        return "dark" if request.httprequest.cookies.get("color_scheme") == "dark" else "light"

    def _tecbase_version(self):
        # "TecBase v1.2.3": the image tag, set at build (Dockerfile); "TecBase dev" on a dev build (D13).
        version = os.environ.get("TECBASE_VERSION") or "dev"
        return "TecBase dev" if version == "dev" else f"TecBase v{version}"

    def session_info(self):
        info = super().session_info()
        if request.session.uid:
            info["tecbase_role"] = self.env.user._tecbase_role()
        return info
