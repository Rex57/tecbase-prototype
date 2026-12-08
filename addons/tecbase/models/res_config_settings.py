from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    tecbase_daily_backup = fields.Boolean("Daily backup")

    def _backup_cron(self):
        return self.env.ref("auto_backup.ir_cron_backup_scheduler_0").sudo()

    @api.model
    def get_values(self):
        res = super().get_values()
        res["tecbase_daily_backup"] = self._backup_cron().active
        return res

    def set_values(self):
        super().set_values()
        cron = self._backup_cron()
        # Writing a cron locks its table: write only on a change, as crm does.
        if cron.active != self.tecbase_daily_backup:
            cron.active = self.tecbase_daily_backup
