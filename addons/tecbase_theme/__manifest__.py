{
    "name": "TecBase Theme",
    "summary": "The TecBase look of the web client: colours, DM Sans, light and dark mode",
    "version": "20.0.1.0.0",
    "license": "Other proprietary",
    "author": "TecBase",
    "depends": ["web", "mail", "mail_bot", "auth_signup", "portal", "auth_totp_portal"],
    "data": [
        "data/res_partner_data.xml",
        "data/mail_template_data.xml",
        "data/apps_home_data.xml",
        "data/account_page_data.xml",
        "views/res_partner_views.xml",
        "views/webclient_templates.xml",
        "views/mail_templates.xml",
        "views/portal_templates.xml",
        "views/report_templates.xml",
    ],
    "post_init_hook": "_post_init_hook",
    "assets": {
        "web._assets_primary_variables": [
            ("prepend", "tecbase_theme/static/src/scss/primary_variables.scss"),
        ],
        # The login, reset and portal pages (D10, D11: light only)
        "web.assets_frontend": [
            "tecbase_theme/static/src/scss/fonts.scss",
            "tecbase_theme/static/src/scss/login.scss",
            "tecbase_theme/static/src/install_app.xml",
        ],
        "web.assets_backend": [
            ("before", "tecbase_theme/static/src/scss/primary_variables.scss", "tecbase_theme/static/src/scss/backend_variables.scss"),
            "tecbase_theme/static/src/scss/fonts.scss",
            "tecbase_theme/static/src/appearance.js",
            "tecbase_theme/static/src/appearance.xml",
            "tecbase_theme/static/src/scss/top_bar.scss",
            "tecbase_theme/static/src/scss/records.scss",
            "tecbase_theme/static/src/scss/contacts.scss",
            "tecbase_theme/static/src/scss/menu_sheet.scss",
            "tecbase_theme/static/src/account_page/*",
            "tecbase_theme/static/src/menu_sheet.js",
            "tecbase_theme/static/src/menu_sheet.xml",
            "tecbase_theme/static/src/top_bar.js",
            "tecbase_theme/static/src/top_bar.xml",
            "tecbase_theme/static/src/records.xml",
            "tecbase_theme/static/src/company_logo.js",
            "tecbase_theme/static/src/activity_mark.js",
            "tecbase_theme/static/src/user_menu.js",
            "tecbase_theme/static/src/user_menu.xml",
            "tecbase_theme/static/src/debrand.js",
            "tecbase_theme/static/src/debrand.xml",
            "tecbase_theme/static/src/scss/debrand.scss",
            "tecbase_theme/static/src/apps_home/*",
            "tecbase_theme/static/src/title_bar/*",
            "tecbase_theme/static/src/settings_page/*",
            "tecbase_theme/static/src/app_address.js",
        ],
        # The pivot and graph views' lazy bundle: the same light values.
        "web.assets_backend_lazy": [
            ("before", "tecbase_theme/static/src/scss/primary_variables.scss", "tecbase_theme/static/src/scss/backend_variables.scss"),
        ],
        # Odoo loads this bundle when the color_scheme cookie is "dark" (models/ir_http.py).
        "web.assets_web_dark": [
            ("before", "tecbase_theme/static/src/scss/primary_variables.scss", "tecbase_theme/static/src/scss/primary_variables.dark.scss"),
            "tecbase_theme/static/src/scss/list.dark.scss",
            "tecbase_theme/static/src/scss/dialog.dark.scss",
            "tecbase_theme/static/src/scss/contrast.dark.scss",
        ],
        # The pivot and graph views' lazy bundle in Dark (view.js): the same dark variables (review F1).
        "web.assets_backend_lazy_dark": [
            ("before", "tecbase_theme/static/src/scss/primary_variables.scss", "tecbase_theme/static/src/scss/primary_variables.dark.scss"),
        ],
        # The POS and its customer display (D8, D12); used only where point_of_sale is installed.
        "point_of_sale._assets_pos": [
            "tecbase_theme/static/src/scss/fonts.scss",
            "tecbase_theme/static/src/scss/pos.scss",
            "tecbase_theme/static/src/scss/till.scss",
            "tecbase_theme/static/src/scss/till_order.scss",
            "tecbase_theme/static/src/scss/till_payment.scss",
            "tecbase_theme/static/src/scss/till_screens.scss",
            "tecbase_theme/static/src/pos/login_screen.xml",
            "tecbase_theme/static/src/pos/loader.xml",
            # The Appearance switch, which tecbase puts in the till's menu
            "tecbase_theme/static/src/appearance.js",
            "tecbase_theme/static/src/appearance.xml",
        ],
        "point_of_sale.customer_display_assets": [
            "tecbase_theme/static/src/scss/fonts.scss",
            "tecbase_theme/static/src/scss/pos.scss",
            "tecbase_theme/static/src/pos/customer_display.xml",
        ],
        # Their dark bundles (run 7): the web client's dark variables, then the dark rules.
        "point_of_sale.assets_prod_dark": [
            ("before", "tecbase_theme/static/src/scss/primary_variables.scss", "tecbase_theme/static/src/scss/primary_variables.dark.scss"),
            "tecbase_theme/static/src/scss/dialog.dark.scss",
            "tecbase_theme/static/src/scss/contrast.dark.scss",
            "tecbase_theme/static/src/scss/pos.dark.scss",
        ],
        "point_of_sale.customer_display_assets_dark": [
            ("before", "tecbase_theme/static/src/scss/primary_variables.scss", "tecbase_theme/static/src/scss/primary_variables.dark.scss"),
            "tecbase_theme/static/src/scss/contrast.dark.scss",
            "tecbase_theme/static/src/scss/pos.dark.scss",
        ],
        "web.assets_tests": [
            "tecbase_theme/static/src/tours/rollback_tour.js",
            "tecbase_theme/static/src/tours/app_address_tour.js",
        ],
        "web.assets_unit_tests": [
            "tecbase_theme/static/tests/**/*",
        ],
    },
    "installable": True,
    "application": False,
}
