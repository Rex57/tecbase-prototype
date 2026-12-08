import os
import tempfile
import zipfile

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestDailyBackup(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.cron = cls.env.ref("auto_backup.ir_cron_backup_scheduler_0")
        cls.admin = cls.env.ref("base.user_admin")

    def _save_settings(self, vals):
        self.env["res.config.settings"].with_user(self.admin).create(vals).execute()

    def test_backup_record_and_job(self):
        backup = self.env["db.backup"].search([])
        self.assertEqual(len(backup), 1)
        self.assertEqual(
            (backup.method, backup.backup_format, backup.days_to_keep),
            ("local", "zip", 14),
        )
        self.assertTrue(backup.folder.endswith(f"/backups/{self.env.cr.dbname}"))
        self.assertTrue(self.cron.active)
        self.assertEqual((self.cron.interval_number, self.cron.interval_type), (1, "days"))

    def test_settings_switch(self):
        settings = self.env["res.config.settings"].with_user(self.admin).create({})
        self.assertTrue(settings.tecbase_daily_backup)
        self._save_settings({"tecbase_daily_backup": False})
        self.assertFalse(self.cron.active)
        self.assertFalse(self.env["res.config.settings"].with_user(self.admin).create({}).tecbase_daily_backup)
        self._save_settings({"tecbase_daily_backup": True})
        self.assertTrue(self.cron.active)
        self.assertEqual(self.env["db.backup"].search_count([]), 1)

    def test_settings_without_backup_job(self):
        self.cron.unlink()
        values = self.env["res.config.settings"].with_user(self.admin).default_get(["tecbase_daily_backup"])
        self.assertFalse(values["tecbase_daily_backup"])
        self._save_settings({"tecbase_daily_backup": True})

    def test_backup_writes_one_zip(self):
        backup = self.env["db.backup"].search([])
        with tempfile.TemporaryDirectory() as folder:
            backup.folder = folder
            backup.action_backup()
            files = os.listdir(folder)
            self.assertEqual(len(files), 1)
            self.assertTrue(files[0].endswith(".dump.zip"))
            self.assertTrue(zipfile.is_zipfile(os.path.join(folder, files[0])))

    def test_backup_unwritable_folder(self):
        backup = self.env["db.backup"].search([])
        failure = self.env.ref("auto_backup.mail_message_subtype_failure")
        with tempfile.TemporaryDirectory() as folder:
            os.chmod(folder, 0o500)
            backup.folder = folder
            with self.assertLogs("odoo.addons.auto_backup.models.db_backup", "ERROR"):
                backup.action_backup()
            os.chmod(folder, 0o700)
            self.assertEqual(os.listdir(folder), [])
        self.assertTrue(backup.message_ids.filtered(lambda m: m.subtype_id == failure))
