from urllib.parse import urlsplit

from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestAppAddress(HttpCase):
    def redirect(self, path):
        res = self.url_open(path, allow_redirects=False)
        self.assertEqual(res.status_code, 302, path)  # temporary (D6)
        return res.headers["Location"]

    def test_odoo_redirects_to_app(self):
        self.authenticate("admin", "admin")
        self.assertEqual(urlsplit(self.redirect("/odoo/contacts?debug=")).path, "/app/contacts")
        self.assertEqual(urlsplit(self.redirect("/odoo/contacts?debug=")).query, "debug=")
        self.assertEqual(urlsplit(self.redirect("/odoo")).path, "/app")
        self.assertEqual(self.url_open("/app/contacts", allow_redirects=False).status_code, 200)
        self.assertEqual(self.url_open("/app", allow_redirects=False).status_code, 200)

    def test_redirect_stays_on_this_host(self):
        # Failure path (no open redirect): whatever follows /odoo, each redirect keeps this host and ends at /app/.
        self.authenticate("admin", "admin")
        host = urlsplit(self.base_url()).netloc
        for path in ("/odoo/%5C%5Cother.example", "/odoo//other.example", "/odoo//other.example/x?a=1", "/odoo/%2F%2Fother.example",
                     "/odoo/http://other.example"):
            location = path
            for _hop in range(3):  # werkzeug first merges "//" with a 308, then ours answers 302
                res = self.url_open(location, allow_redirects=False)
                if res.status_code not in (301, 302, 303, 307, 308):
                    break
                url = urlsplit(res.headers["Location"].replace("\\", "/"))  # a browser reads "\\" as "/"
                self.assertIn(url.netloc, ("", host), path)
                location = url.path + (f"?{url.query}" if url.query else "")
            self.assertTrue(location.startswith("/app/"), (path, location))

    def test_service_worker_scope(self):
        # F1: the worker may control /app pages: the browser refuses a scope outside Service-Worker-Allowed.
        res = self.url_open("/web/service-worker.js", allow_redirects=False)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.headers["Content-Type"].split(";")[0], "text/javascript")
        self.assertEqual(res.headers["Service-Worker-Allowed"], "/app")

    def test_offline_page_not_redirected(self):
        # Failure path: the worker stores /odoo/offline at install; the /odoo redirect must not take it.
        res = self.url_open("/odoo/offline", allow_redirects=False)
        self.assertEqual(res.status_code, 200)
        self.assertIn("offline", res.text.lower())

    def test_service_worker_tour(self):
        self.start_tour("/app/apps-home", "tecbase_app_address_service_worker", login="admin")

    def test_user_menu_settings(self):
        self.start_tour("/app/apps-home", "tecbase_user_menu_settings", login="admin")

    def test_list_record_and_link(self):
        self.env["res.partner"].create({"name": "Address Person"})
        self.start_tour("/app/action-base.action_partner_form?view_type=list", "tecbase_app_address_list", login="admin")

    def test_direct_record(self):
        partner = self.env["res.partner"].create({"name": "Address Direct"})
        self.start_tour(f"/app/action-base.action_partner_form/{partner.id}", "tecbase_app_address_direct", login="admin")

    def test_menu(self):
        self.start_tour("/app/settings", "tecbase_app_address_menu", login="admin")

    def test_login(self):
        self.start_tour("/web/login", "tecbase_app_address_login")
