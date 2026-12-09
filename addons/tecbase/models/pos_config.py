from odoo import models


class PosConfig(models.Model):
    _inherit = "pos.config"

    def _compute_custom_info(self):
        super()._compute_custom_info()
        # Odoo's placeholder "Your logo" never shows in the POS (D2): no logo, so the screens and receipts show the name.
        for config in self:
            if config.company_id.uses_default_logo and not (config.use_custom_receipt_info and config.custom_logo):
                config.logo = False

    def _get_customer_display_data(self):
        return {
            **super()._get_customer_display_data(),
            "company_name": self.company_id.name,
            "has_logo": bool(self.logo),
        }
