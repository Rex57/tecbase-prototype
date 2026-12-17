from odoo import http
from odoo.http import request

from odoo.addons.web.controllers.home import Home
from odoo.addons.web.controllers.webmanifest import WebManifest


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


class TecbaseWebManifest(WebManifest):
    COLOURS = {"background_color": "#101b2c", "theme_color": "#101b2c"}  # the top bar (primary_variables.scss)

    def _get_webmanifest(self):
        manifest = super()._get_webmanifest()
        if manifest["name"] == "Odoo":  # no name in Settings
            manifest["name"] = "TecBase"
        icons = [{"src": f"/tecbase_theme/static/src/img/icon-{size}.png", "sizes": f"{size}x{size}", "type": "image/png"} for size in (192, 512)]
        return {**manifest, **self.COLOURS, "icons": icons}

    def _icon_path(self):
        return "tecbase_theme/static/src/img/icon-192.png"  # the offline page and the pages that install one app

    @http.route()
    def scoped_app_manifest(self, *args, **kwargs):
        response = super().scoped_app_manifest(*args, **kwargs)
        return request.make_json_response({**response.json, **self.COLOURS}, {"Content-Type": response.headers["Content-Type"]})

    @http.route()
    def service_worker(self):
        # The worker (and its offline page) may control /app pages: app_address.js registers it with the scope /app.
        response = super().service_worker()
        response.headers["Service-Worker-Allowed"] = "/app"
        return response
