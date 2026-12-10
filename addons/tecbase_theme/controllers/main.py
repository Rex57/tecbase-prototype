from odoo import http
from odoo.http import request

from odoo.addons.web.controllers.home import Home


class TecbaseHome(Home):
    # The web address /app (D6): Odoo's web client routes and /app; /odoo and /odoo/... go to /app/... (302, query kept).
    @http.route(["/web", "/odoo", "/odoo/<path:subpath>", "/scoped_app/<path:subpath>", "/app", "/app/<path:subpath>"],
                type="http", auth="none", readonly=Home._web_client_readonly)
    def web_client(self, s_action=None, **kw):
        path = request.httprequest.path
        if path == "/odoo" or path.startswith("/odoo/"):
            query = request.httprequest.query_string.decode()
            # request.redirect is local: the address keeps this host whatever the path holds
            return request.redirect("/app" + path[5:] + (f"?{query}" if query else ""), 302)
        return super().web_client(s_action=s_action, **kw)
