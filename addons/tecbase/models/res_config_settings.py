from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    tecbase_daily_backup = fields.Boolean("Daily backup")

    def _backup_cron(self):
        # A missing Backup Scheduler job reads as off and is not written.
        cron = self.env.ref("auto_backup.ir_cron_backup_scheduler_0", raise_if_not_found=False)
        return cron.sudo() if cron else self.env["ir.cron"]

    @api.model
    def get_values(self):
        res = super().get_values()
        res["tecbase_daily_backup"] = bool(self._backup_cron().active)
        return res

    def set_values(self):
        super().set_values()
        cron = self._backup_cron()
        # Writing a cron locks its table: write only on a change, as crm does.
        if cron and cron.active != self.tecbase_daily_backup:
            cron.active = self.tecbase_daily_backup
