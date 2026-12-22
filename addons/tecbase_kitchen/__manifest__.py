{
    "name": "TecBase Kitchen Display",
    "summary": "The orders of a restaurant till on a screen in the kitchen and at the bar",
    "version": "20.0.1.0.0",
    "license": "Other proprietary",
    "author": "TecBase",
    "depends": ["pos_restaurant", "tecbase_theme"],
    "data": [
        "security/kitchen_security.xml",
        "views/kitchen_menus.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "tecbase_kitchen/static/src/board/*",
        ],
        "web.assets_tests": [
            "tecbase_kitchen/static/tests/tours/**/*",
        ],
    },
    "installable": True,
    "application": False,
}
