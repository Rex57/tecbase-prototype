"""The side-by-side page of an app (run 6, D4): each row of dev/screens/<app>.tsv, prototype | Odoo, at 1440x900 and
390x844, in Light and Dark. Run it through dev/screens.sh. Exit 1 when a row's prototype page or Odoo menu does not load.
An Odoo menu path "-" marks a screen TecBase leaves out (run 6 D9): its Odoo side says "not in TecBase" and does not fail."""
import functools
import html
import http.server
import sys
import threading
from pathlib import Path

from playwright.sync_api import TimeoutError, sync_playwright

SIZES = [(1440, 900), (390, 844)]
MODES = ["light", "dark"]
ODOO = "http://127.0.0.1:8069"
DB = "tecbase_demo"
NOT_IN_TECBASE = "-"
NO_PROTOTYPE = "no prototype page"  # dev/till_screens.py: a till screen that only Odoo has

# Opens the menu with this path ("CRM / Sales / My Pipeline") through Odoo's menu service, as the screen tour does;
# false when the menu is not there or its screen did not open. As in the tour, a menu may open only a dialog (target new),
# and a server action opens another action, so for it a new screen is enough.
OPEN_MENU = """async (path) => {
    const env = odoo.__WOWL_DEBUG__.root.env;
    const menus = env.services.menu;
    const pathOf = (menu) => (menu.appID === menu.id ? [] : pathOf(menus.getMenu(menu.parentId ?? findParent(menu)))).concat(menu.name);
    const findParent = (menu) => menus.getAll().find((m) => m.children?.includes(menu.id))?.id;
    const menu = menus.getAll().find((m) => m.actionID && pathOf(m).join(" / ") === path);
    if (!menu) return false;
    const action = env.services.action;
    const before = action.currentController;
    const { target } = await action.loadAction(menu.actionID);
    try { await menus.selectMenu(menu); } catch { return false; }
    await new Promise((resolve) => setTimeout(resolve, 800));
    if (document.querySelector(".o_error_dialog")) return false;
    if (target === "new") return Boolean(document.querySelector(".modal .o_action"));
    const shown = action.currentController;
    return menu.actionModel === "ir.actions.server" ? shown !== before : shown?.action.id === menu.actionID;
}"""


def serve(directory):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    handler = functools.partial(Quiet, directory=directory)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}/"


def odoo_home(page):
    # A large bundle can come cut (ERR_CONTENT_LENGTH_MISMATCH) while the dev server builds it: one more load.
    for attempt in (1, 2, 3):
        page.goto(f"{ODOO}/odoo")
        try:
            page.wait_for_selector(".o_main_navbar", timeout=45000)
            return
        except Exception:
            if attempt == 3:
                raise


def new_page(browser, width, height, mode, db):
    """A page in this mode on both sides, with admin logged in to Odoo's database db."""
    context = browser.new_context(viewport={"width": width, "height": height})
    # The two Appearance choices: the prototype's (theme.js) and TecBase's (tecbase_theme appearance.js).
    context.add_init_script(f"localStorage.setItem('tecchat.appearance', '{mode}'); localStorage.setItem('tecbase.appearance', '{mode}')")
    context.add_cookies([{"name": name, "value": mode, "url": ODOO} for name in ("color_scheme", "pos_color_scheme")])
    page = context.new_page()
    first_page(page, f"{ODOO}/web/login?db={db}", "input[name=login]")
    page.fill("input[name=login]", "admin")
    page.fill("input[name=password]", "admin")
    page.click("button[type=submit]")
    page.wait_for_url("**/app**")
    first_page(page, f"{ODOO}/odoo", ".o_main_navbar")
    return page


def first_page(page, url, selector):
    """Opens url until selector shows. Odoo builds the bundles at the first page, and a big one can stall on its way out of
    the container (Odoo's log has it at 200, the browser waits forever): load the page again after a minute."""
    for _ in range(3):
        try:
            page.goto(url, timeout=60000)
            return page.wait_for_selector(selector, timeout=60000)
        except TimeoutError:
            print(f"{url} did not show in a minute; loading it again", file=sys.stderr)
    raise SystemExit(f"{url} does not show {selector}")


def click(page, selector):
    """Opens a record of the screen (the first match of selector); false when there is none."""
    try:
        page.click(selector, timeout=10000)
        page.wait_for_timeout(1500)
        return True
    except Exception:
        return False


def shot(page, out, name):
    page.screenshot(path=out / name)
    return name


def main(app, rows_file, prototype, out):
    # name, prototype page, Odoo menu path, and for a record row the record to click on each side
    rows = [(line.split("\t") + ["", ""])[:5] for line in rows_file.read_text().splitlines() if line and not line.startswith("#")]
    out.mkdir(parents=True, exist_ok=True)
    proto = serve(prototype)
    cells = {}  # (row, size, mode) -> (prototype picture or None, Odoo picture or None)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for width, height in SIZES:
            for mode in MODES:
                page = new_page(browser, width, height, mode, DB)
                for i, (name, url, menu, proto_click, odoo_click) in enumerate(rows):
                    tag = f"{i:02d}-{width}-{mode}"
                    response = page.goto(proto + url)
                    page.wait_for_load_state("networkidle")
                    loaded = response and response.ok and (not url.startswith("app.html") or page.inner_text("#app-view").strip())
                    if loaded and proto_click:
                        loaded = click(page, proto_click)
                    left = shot(page, out, f"{tag}-prototype.png") if loaded else None
                    if menu == NOT_IN_TECBASE:
                        cells[name, width, mode] = (left, NOT_IN_TECBASE)
                        print(f"{name} at {width}x{height} in {mode}: prototype {'ok' if left else 'missing'}, Odoo not in TecBase")
                        continue
                    try:
                        odoo_home(page)
                        opened = page.evaluate(OPEN_MENU, menu) and (not odoo_click or click(page, odoo_click))
                    except Exception as error:  # the row shows "missing"; the next row tries again
                        print(f"{name}: Odoo did not load: {str(error).splitlines()[0]}", file=sys.stderr)
                        opened = False
                    right = shot(page, out, f"{tag}-odoo.png") if opened else None
                    cells[name, width, mode] = (left, right)
                    print(f"{name} at {width}x{height} in {mode}: prototype {'ok' if left else 'missing'}, Odoo {'ok' if right else 'missing'}")
                page.context.close()
        browser.close()
    return finish(app, rows, cells, out)


def finish(app, rows, cells, out):
    """Writes the page; the exit code is 1 when a picture is missing."""
    write_page(app, rows, cells, out)
    missing = sorted({key[0] for key, pair in cells.items() if None in pair})
    print(f"wrote {out / 'index.html'}")
    if missing:
        print("missing: " + ", ".join(missing), file=sys.stderr)
        return 1
    return 0


def write_page(app, rows, cells, out):
    def cell(picture, what):
        if picture in (NOT_IN_TECBASE, NO_PROTOTYPE):
            return f'<td class="out">{"not in TecBase" if picture == NOT_IN_TECBASE else picture}</td>'
        return f'<td><img src="{picture}" alt="{what}"></td>' if picture else '<td class="missing">missing</td>'

    body = []
    for name, _url, menu, *_click in rows:
        for width, height in SIZES:
            for mode in MODES:
                left, right = cells[name, width, mode]
                body.append(f"<tr><th colspan=2>{html.escape(name)} ({html.escape(menu)}): {width}x{height}, {mode.title()}</th></tr>"
                            f"<tr>{cell(left, 'prototype')}{cell(right, 'Odoo')}</tr>")
    (out / "index.html").write_text(f"""<!doctype html><meta charset="utf-8"><title>{app}: prototype | Odoo</title>
<style>body{{font:14px system-ui;margin:16px}}table{{border-collapse:collapse;width:100%}}th{{text-align:left;padding:16px 4px 6px}}
td{{width:50%;vertical-align:top;padding:4px;border:1px solid #ddd}}img{{max-width:100%}}.missing{{color:#b42318;font-weight:600;padding:24px}}.out{{color:#626974;padding:24px}}</style>
<h1>{app}: prototype (left) | Odoo (right)</h1><table>{"".join(body)}</table>""")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])))
