{
    "name": "TecBase Form Dialog",
    "summary": "Records open in a pop-up over the list, kanban or calendar; uninstall it for Odoo's full-page forms",
    "version": "20.0.1.0.0",
    "license": "Other proprietary",
    "author": "TecBase",
    # sale_management, sale_stock: the pop-up tour opens Sales quotations and their transfers
    # (dev/test.sh installs only this module).
    "depends": ["web", "mail", "sale_management", "sale_stock"],
    "assets": {
        "web.assets_backend": [
            "tecbase_form_dialog/static/src/**/*",
        ],
        "web.assets_tests": [
            "tecbase_form_dialog/static/tests/tours/**/*",
        ],
    },
    "installable": True,
    "application": False,
}
