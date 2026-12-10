# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).

from psycopg2.errors import NotNullViolation

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger

from .common import config_vals


@tagged("post_install", "-at_install")
class TestContentConfig(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Config = cls.env["content.config"]
        cls.config = cls.Config.create(config_vals())

    def test_create_defaults(self):
        config = self.config
        self.assertEqual(config.name, "Cristian on LinkedIn")
        self.assertEqual(config.code, "test-content-planning")
        self.assertEqual(config.channel, "linkedin_personal")
        self.assertTrue(config.format_text, "Text posts are on by default")
        self.assertTrue(config.active, "A new configuration is active")
        self.assertEqual(config.timezone, "America/Argentina/Buenos_Aires")
        self.assertEqual(config.treg_news_country, "ar")
        self.assertEqual(config.treg_news_language, "es")
        self.assertFalse(config.treg_news_queries)
        self.assertFalse(config.treg_linkedin_research_queries)
        self.assertFalse(config.gsc_site)
        self.assertEqual(config.gsc_days, 7)
        self.assertEqual(config.gsc_top_queries, 20)
        self.assertFalse(config.postiz_integration_id)
        self.assertFalse(config.pillar_ids)
        self.assertFalse(config.angle_ids)
        self.assertFalse(config.key_date_ids)

    def test_queries_are_one_per_line(self):
        self.config.write(
            {
                "treg_news_queries": "aguinaldo pymes\nfacturación electrónica",
                "treg_linkedin_research_queries": "cobranzas b2b",
            }
        )
        self.assertEqual(
            self.config.treg_news_queries.splitlines(),
            ["aguinaldo pymes", "facturación electrónica"],
        )
        self.assertEqual(
            self.config.treg_linkedin_research_queries.splitlines(),
            ["cobranzas b2b"],
        )

    def test_required_fields(self):
        for field in ("name", "code", "channel", "timezone", "earliest", "latest"):
            self.assertTrue(self.Config._fields[field].required, field)
        with mute_logger("odoo.sql_db"), self.assertRaises(NotNullViolation):
            self.Config.create(config_vals(code=False))
            self.env.flush_all()

    def test_code_unique_among_active(self):
        with self.assertRaises(ValidationError):
            self.Config.create(config_vals(name="Copy"))

    def test_code_reusable_after_archiving(self):
        self.config.action_archive()
        other = self.Config.create(config_vals(name="Replacement"))
        self.assertEqual(other.code, self.config.code)
        with self.assertRaises(ValidationError):
            self.config.action_unarchive()

    def test_code_not_copied(self):
        self.assertFalse(self.Config._fields["code"].copy)

    def test_needs_a_format(self):
        with self.assertRaises(ValidationError):
            self.config.format_text = False

    def test_needs_a_day(self):
        with self.assertRaises(ValidationError):
            self.config.write({"day_mon": False, "day_fri": False})
        with self.assertRaises(ValidationError):
            self.Config.create(
                config_vals(code="no-days", day_mon=False, day_fri=False)
            )
        self.config.write({"day_mon": False, "day_sun": True})
        self.assertTrue(self.config.day_sun)

    def test_earliest_before_latest(self):
        with self.assertRaises(ValidationError):
            self.config.write({"earliest": 19.0, "latest": 19.0})
        with self.assertRaises(ValidationError):
            self.config.write({"earliest": 20.0, "latest": 8.0})
        self.config.write({"earliest": 0.0, "latest": 23 + 59 / 60})
        self.assertEqual(self.config.latest, 23 + 59 / 60)

    def test_times_within_the_day(self):
        with self.assertRaises(ValidationError):
            self.config.latest = 24.0
        with self.assertRaises(ValidationError):
            self.config.latest = 23.999  # rounds to 24:00
        with self.assertRaises(ValidationError):
            self.config.write({"earliest": -1.0, "latest": 8.0})

    def test_window_is_required_to_be_set(self):
        with self.assertRaises(ValidationError):
            self.Config.create(
                config_vals(code="unset-window", earliest=0.0, latest=0.0)
            )

    def test_gsc_minimums(self):
        with self.assertRaises(ValidationError):
            self.config.gsc_days = 0
        with self.assertRaises(ValidationError):
            self.config.gsc_top_queries = 0
        self.config.write({"gsc_days": 1, "gsc_top_queries": 1})
        self.assertEqual(self.config.gsc_days, 1)

    def test_window_and_query_changes_are_tracked(self):
        tracked = {
            name
            for name, field in self.Config._fields.items()
            if getattr(field, "tracking", False)
        }
        expected = {
            "timezone",
            "day_mon",
            "day_tue",
            "day_wed",
            "day_thu",
            "day_fri",
            "day_sat",
            "day_sun",
            "earliest",
            "latest",
            "treg_news_country",
            "treg_news_language",
            "treg_news_queries",
            "treg_linkedin_research_queries",
            "gsc_site",
            "gsc_days",
            "gsc_top_queries",
            "postiz_integration_id",
            "link_placement",
        }
        self.assertEqual(tracked, expected)
        # Tracking values are written when the cursor flushes, as in mail's
        # tests. The first flush ends the creation, which is never tracked.
        self.env.flush_all()
        self.env.cr.flush()
        self.config.write({"latest": 18.0, "treg_news_queries": "pymes"})
        self.env.flush_all()
        self.env.cr.flush()
        tracked_fields = (
            self.env["mail.tracking.value"]
            .search(
                [
                    ("mail_message_id.model", "=", "content.config"),
                    ("mail_message_id.res_id", "=", self.config.id),
                ]
            )
            .field_id.mapped("name")
        )
        self.assertCountEqual(tracked_fields, ["latest", "treg_news_queries"])
