from odoo import models


class MailThread(models.AbstractModel):
    _inherit = "mail.thread"

    def _notify_by_web_push_prepare_payload(self, message, force_record_name=False):
        payload = super()._notify_by_web_push_prepare_payload(message, force_record_name=force_record_name)
        if not message.author_id:  # Odoo's own icon (run 8 D21)
            payload["options"]["icon"] = "/tecbase_theme/static/src/img/icon-192.png"
        return payload
