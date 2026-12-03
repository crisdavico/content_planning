# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).

import datetime as dt

from psycopg2.errors import NotNullViolation

from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger

from .common import config_vals


@tagged("post_install", "-at_install")
class TestContentChildren(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.config = cls.env["content.config"].create(config_vals())
        cls.other_config = cls.env["content.config"].create(
            config_vals(name="Seedian page", code="seedian-page")
        )
        cls.Pillar = cls.env["content.pillar"]
        cls.Angle = cls.env["content.angle"]
        cls.pillar = cls.Pillar.create(
            {
                "config_id": cls.config.id,
                "code": "education",
                "name": "Education",
                "weekly_quota": 2,
            }
        )
        cls.angle = cls.Angle.create(
            {
                "config_id": cls.config.id,
                "code": "myth_vs_reality",
                "name": "Myth vs reality",
            }
        )

    def test_pillar_defaults(self):
        pillar = self.Pillar.create(
            {"config_id": self.config.id, "code": "news", "name": "News"}
        )
        self.assertEqual(pillar.weekly_quota, 0)
        self.assertTrue(pillar.active)
        self.assertFalse(pillar.description)
        self.assertIn(pillar, self.config.pillar_ids)

    def test_angle_defaults(self):
        self.assertTrue(self.angle.active)
        self.assertFalse(self.angle.description)
        self.assertEqual(self.config.angle_ids, self.angle)

    def test_required_fields(self):
        for Model in (self.Pillar, self.Angle):
            for field in ("config_id", "code", "name"):
                self.assertTrue(Model._fields[field].required, f"{Model._name}.{field}")
        with mute_logger("odoo.sql_db"), self.assertRaises(NotNullViolation):
            self.Pillar.create({"config_id": self.config.id, "name": "No code"})
            self.env.flush_all()

    def test_code_unique_per_config(self):
        for Model, code in (
            (self.Pillar, "education"),
            (self.Angle, "myth_vs_reality"),
        ):
            with self.assertRaises(ValidationError):
                Model.create({"config_id": self.config.id, "code": code, "name": "Dup"})
            other = Model.create(
                {"config_id": self.other_config.id, "code": code, "name": "Same code"}
            )
            self.assertEqual(other.code, code)

    def test_code_unique_with_archived(self):
        self.pillar.action_archive()
        with self.assertRaises(ValidationError):
            self.Pillar.create(
                {"config_id": self.config.id, "code": "education", "name": "Again"}
            )

    def test_code_cannot_change(self):
        for record in (self.pillar, self.angle):
            with self.assertRaises(UserError):
                record.code = "renamed"
        self.pillar.write({"code": "education", "name": "Teaching"})
        self.assertEqual(self.pillar.name, "Teaching")

    def test_messages_name_the_model_in_the_user_language(self):
        with self.assertRaisesRegex(UserError, "The code of a content pillar"):
            self.pillar.code = "renamed"
        with self.assertRaisesRegex(ValidationError, "a content angle with the code"):
            self.Angle.create(
                {"config_id": self.config.id, "code": "myth_vs_reality", "name": "D"}
            )
        if not self.env["res.lang"]._lang_get("es_AR"):
            self.skipTest("es_AR is not installed")
        self.env["ir.module.module"]._load_module_terms(
            ["content_planning"], ["es_AR"], overwrite=True
        )
        pillar = self.pillar.with_context(lang="es_AR")
        with self.assertRaisesRegex(UserError, "El código de un pilar de contenido"):
            pillar.code = "renamed"

    def test_archive_hides_from_config(self):
        self.pillar.action_archive()
        self.angle.action_archive()
        self.assertFalse(self.config.pillar_ids)
        self.assertFalse(self.config.angle_ids)
        self.assertTrue(self.pillar.exists())

    def test_weekly_quota_not_negative(self):
        with self.assertRaises(ValidationError):
            self.pillar.weekly_quota = -1
        with self.assertRaises(ValidationError):
            self.Pillar.create(
                {
                    "config_id": self.config.id,
                    "code": "neg",
                    "name": "Negative",
                    "weekly_quota": -1,
                }
            )

    def test_weekly_quota_change_logged_on_config(self):
        self.config.message_ids.unlink()
        self.pillar.weekly_quota = 3
        self.assertEqual(len(self.config.message_ids), 1)
        self.assertIn("Weekly quota of Education: 2 → 3", self.config.message_ids.body)
        self.pillar.write({"weekly_quota": 3, "name": "Education"})
        self.assertEqual(len(self.config.message_ids), 1, "No change, no message")

    def test_key_date(self):
        key_date = self.env["content.key_date"].create(
            {"config_id": self.config.id, "name": "Aguinaldo", "date": "2026-12-18"}
        )
        self.assertEqual(key_date.date, dt.date(2026, 12, 18))
        self.assertEqual(self.config.key_date_ids, key_date)
        for field in ("config_id", "name", "date"):
            self.assertTrue(self.env["content.key_date"]._fields[field].required)

    def test_deleting_config_deletes_children(self):
        key_date = self.env["content.key_date"].create(
            {"config_id": self.config.id, "name": "Aguinaldo", "date": "2026-12-18"}
        )
        self.pillar.action_archive()
        self.config.unlink()
        self.assertFalse(self.pillar.exists())
        self.assertFalse(self.angle.exists())
        self.assertFalse(key_date.exists())
