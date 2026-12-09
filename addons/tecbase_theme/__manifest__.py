{
    "name": "TecBase Theme",
    "summary": "The TecBase look of the web client: colours, DM Sans, light and dark mode",
    "version": "20.0.1.0.0",
    "license": "Other proprietary",
    "author": "TecBase",
    "depends": ["web"],
    "assets": {
        "web._assets_primary_variables": [
            ("prepend", "tecbase_theme/static/src/scss/primary_variables.scss"),
        ],
        "web.assets_backend": [
            "tecbase_theme/static/src/scss/fonts.scss",
        ],
        "web.assets_unit_tests": [
            "tecbase_theme/static/tests/**/*",
        ],
    },
    "installable": True,
    "application": False,
}
