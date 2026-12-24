{
    "name": "TecBase",
    "summary": "The TecBase product: the Base apps and their settings",
    "version": "20.0.1.0.1",
    "license": "Other proprietary",
    "author": "TecBase",
    # The Base apps (design "The product module"); stock_picking_batch is part of stock in Odoo 20.
    "depends": [
        "crm",
        "sale_management",
        "point_of_sale",
        "pos_restaurant",
        "purchase",
        "stock",
        "account",
        "hr_expense",
        "l10n_my",
        "l10n_my_edi",
        "l10n_my_edi_pos",
        "l10n_my_ubl_pint",
        "sale_loyalty",
        "delivery",
        "stock_landed_costs",
        "purchase_requisition",
        "product_expiry",
        "purchase_stock",  # auto-installs with purchase and stock; named for the Vendor performance menu
        "pos_self_order",  # auto-installs with pos_restaurant; named for the icon of the self-order page
        "pos_stock",  # auto-installs with point_of_sale and stock; named for a till's operation type
        "crm_sms",  # auto-installs with crm and sms; named for the SMS button of the pipeline's list
        "sale_expense",  # auto-installs with sale_management and hr_expense; named for the order behind an expense's bill
        "stock_delivery",  # auto-installs with delivery and sale_stock; named for the Zip Prefix menu
        "base_import",  # auto-installs with web; named for the Import button of the Contacts page
        "web_hierarchy",  # comes with contacts and hr; named for the New button of the Contacts hierarchy
        "auto_backup",
        "tecbase_kitchen",
        "tecbase_theme",
    ],
    "data": [
        "data/tecbase_data.xml",
        "data/menus.xml",
        "views/res_config_settings_views.xml",
        "views/pos_templates.xml",
        "views/pos_views.xml",
        "views/stock_views.xml",
        "views/account_views.xml",
        "views/expense_views.xml",
        "views/list_views.xml",
        "views/dashboard_views.xml",
        "views/contact_views.xml",
        "views/odoo_texts.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "tecbase/static/src/account_links.js",
            "tecbase/static/src/add_line.js",
            "tecbase/static/src/add_line.xml",
            "tecbase/static/src/crm_buttons.xml",
            "tecbase/static/src/new_button.js",
            "tecbase/static/src/figure_cards.js",
            "tecbase/static/src/figure_cards.xml",
            "tecbase/static/src/dashboard_view.js",
            "tecbase/static/src/dashboard_view.xml",
            "tecbase/static/src/drop_text.js",
            "tecbase/static/src/expense_buttons.xml",
            "tecbase/static/src/journal_graph.js",
            "tecbase/static/src/overview_filters.js",
            "tecbase/static/src/overview_filters.xml",
            "tecbase/static/src/contacts_page.js",
            "tecbase/static/src/contacts_page.xml",
            "tecbase/static/src/till_button.js",
            "tecbase/static/src/replenishment.js",
        ],
        "web.assets_backend_lazy": [
            "tecbase/static/src/hierarchy_button.js",
        ],
        # The till's own parts (run 7); their styles are tecbase_theme's.
        "point_of_sale._assets_pos": [
            "tecbase/static/src/pos/*",
        ],
        "web.assets_tests": [
            "tecbase/static/tests/contrast.js",
            "tecbase/static/tests/prototype_values.js",
            "tecbase/static/tests/wait_content.js",
            "tecbase/static/tests/till_sizes.js",
            "tecbase/static/tests/tours/**/*",
        ],
        "web.assets_unit_tests_setup": [
            ("remove", "tecbase/static/src/till_button.js"),  # Odoo leaves its button out of this bundle
        ],
        "web.assets_unit_tests": [
            "tecbase/static/tests/*.js",
        ],
    },
    "post_init_hook": "_post_init_hook",
    "installable": True,
    "application": False,
}
