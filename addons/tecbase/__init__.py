from . import models
from .models.ir_module import CARRIED_CHART_LOAD

# Odoo online services and the "Import Module" upload (decisions D3, D4)
REMOVED_MODULES = [
    "partner_autocomplete",
    "crm_iap_enrich",
    "crm_iap_mine",
    "iap_crm",
    "web_unsplash",
    "mysubscription",
    "base_import_module",
]


def _post_init_hook(env):
    # The uninstall below makes Odoo build a new registry: carry the chart of accounts Odoo prepared for this company over to it.
    if load := getattr(env.registry, "_auto_install_template", None):
        CARRIED_CHART_LOAD[env.cr.dbname] = load
    # They auto-install with the Base apps; marked here, Odoo removes them at the end of this install.
    env["ir.module.module"].search(
        [("name", "in", REMOVED_MODULES), ("state", "in", ("installed", "to upgrade"))]
    ).button_uninstall()
    # Installed here, not as a dependency, so that its uninstall (the rollback) keeps tecbase (D10).
    env["ir.module.module"].search([("name", "=", "tecbase_form_dialog"), ("state", "=", "uninstalled")]).button_install()
    # POS configs made before install still hold Odoo's placeholder logo (F2).
    env["pos.config"].search([])._compute_custom_info()
