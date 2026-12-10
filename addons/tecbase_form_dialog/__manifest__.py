{
    "name": "TecBase Form Dialog",
    "summary": "Records open in a pop-up over the list, kanban or calendar; uninstall it for Odoo's full-page forms",
    "version": "20.0.1.0.0",
    "license": "Other proprietary",
    "author": "TecBase",
    # The apps its tests open (D9): Sales quotations and their transfers, the CRM pipeline, the Contacts list
    # (dev/test.sh installs only this module).
    "depends": ["web", "mail", "sale_management", "sale_stock", "crm", "stock", "contacts"],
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
