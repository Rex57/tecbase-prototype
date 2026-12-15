from odoo import SUPERUSER_ID, api, models
from odoo.exceptions import UserError

# The chart of accounts that Odoo prepared when l10n_my was installed (account/models/ir_module.py write()), by database.
# tecbase's post_init_hook uninstalls modules, which makes Odoo build a new registry that loses it.
CARRIED_CHART_LOAD = {}


class IrModuleModule(models.Model):
    _inherit = "ir.module.module"

    def _tecbase_check_host(self):
        # Only the Host changes modules: Odoo's command line and install hooks run as the superuser.
        # sudo() keeps the calling user's uid, so Odoo code that calls these buttons with sudo is refused too.
        if self.env.uid != SUPERUSER_ID:
            raise UserError(self.env._("Ask TecBase to switch this on"))

    def _register_hook(self):
        # Give the prepared load to the new registry: Odoo's own _register_hook then runs it, and only when the company had no chart.
        if load := CARRIED_CHART_LOAD.pop(self.env.cr.dbname, None):
            self.env.registry._auto_install_template = load
        super()._register_hook()

    def button_install(self):
        self._tecbase_check_host()
        return super().button_install()

    def button_immediate_install(self):
        self._tecbase_check_host()
        return super().button_immediate_install()

    def button_upgrade(self):
        self._tecbase_check_host()
        return super().button_upgrade()

    def button_immediate_upgrade(self):
        self._tecbase_check_host()
        return super().button_immediate_upgrade()

    def button_uninstall(self):
        self._tecbase_check_host()
        return super().button_uninstall()

    def button_immediate_uninstall(self):
        self._tecbase_check_host()
        return super().button_immediate_uninstall()

    def button_uninstall_wizard(self):
        self._tecbase_check_host()
        return super().button_uninstall_wizard()

    def module_uninstall(self):
        self._tecbase_check_host()
        return super().module_uninstall()

    # A module's state drives what the loader installs (base.module.upgrade's upgrade_module, the next update).
    @api.model_create_multi
    def create(self, vals_list):
        self._tecbase_check_host()
        return super().create(vals_list)

    def write(self, vals):
        if "state" in vals:
            self._tecbase_check_host()
        return super().write(vals)
