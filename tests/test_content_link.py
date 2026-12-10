# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).

from psycopg2.errors import NotNullViolation

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger

from .common import config_vals


@tagged("post_install", "-at_install")
class TestContentLink(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.config = cls.env["content.config"].create(config_vals())
        cls.other_config = cls.env["content.config"].create(
            config_vals(name="Seedian page", code="seedian-page")
        )
        cls.Pillar = cls.env["content.pillar"]
        cls.Link = cls.env["content.link"]
        cls.education = cls.Pillar.create(
            {"config_id": cls.config.id, "code": "education", "name": "Education"}
        )
        cls.other_pillar = cls.Pillar.create(
            {"config_id": cls.other_config.id, "code": "education", "name": "Education"}
        )

    def _link(self, **overrides):
        vals = {
            "config_id": self.config.id,
            "url": "https://seedian.ai/mcp",
            "description": "What Seedian MCP does.",
            "product": "Seedian MCP",
        }
        vals.update(overrides)
        return self.Link.create(vals)

    def test_create_defaults(self):
        link = self._link(pillar_ids=[(6, 0, self.education.ids)])
        self.assertTrue(link.active)
        self.assertEqual(link.product, "Seedian MCP")
        self.assertEqual(link.pillar_ids, self.education)
        self.assertEqual(self.config.link_ids, link)

    def test_config_link_placement(self):
        self.assertEqual(self.config.link_placement, "alternate")
        self.assertFalse(self.config.link_ids)
        self.assertTrue(self.config._fields["link_placement"].required)
        self.config.link_placement = "comment"
        self.assertEqual(self.config.link_placement, "comment")

    def test_link_placement_change_is_tracked(self):
        # Tracking values are written when the cursor flushes; the first flush
        # ends the creation, which is never tracked.
        self.env.flush_all()
        self.env.cr.flush()
        self.config.link_placement = "body"
        self.env.flush_all()
        self.env.cr.flush()
        tracked = self.env["mail.tracking.value"].search(
            [
                ("mail_message_id.model", "=", "content.config"),
                ("mail_message_id.res_id", "=", self.config.id),
            ]
        )
        self.assertEqual(tracked.field_id.mapped("name"), ["link_placement"])

    def test_required_fields(self):
        for field in ("config_id", "url", "description"):
            self.assertTrue(self.Link._fields[field].required, field)
        with mute_logger("odoo.sql_db"), self.assertRaises(NotNullViolation):
            self.Link.create({"config_id": self.config.id, "description": "x"})

    def test_url_must_be_http_or_https(self):
        for url in (
            "seedian.ai/mcp",
            "ftp://seedian.ai",
            "https://",
            "javascript:x",
            "https://[::1/mcp",  # urlsplit raises ValueError on it
        ):
            with self.subTest(url=url), self.assertRaises(ValidationError):
                self._link(url=url)
        self.assertTrue(self._link(url="http://seedian.ai/a?ref=li"))
        self.assertTrue(self._link(url="HTTPS://seedian.ai/b"))

    def test_url_is_cleaned_on_save(self):
        link = self._link(url="  HTTPS://Seedian.AI/Agentes?Ref=LI  ")
        self.assertEqual(link.url, "https://seedian.ai/Agentes?Ref=LI")
        link.url = "HTTP://Seedian.ai/otra "
        self.assertEqual(link.url, "http://seedian.ai/otra")

    def test_url_has_no_utm_parameters(self):
        for url in (
            "https://seedian.ai/mcp?utm_source=linkedin",
            "https://seedian.ai/mcp?ref=x&UTM_campaign=y",
        ):
            with self.subTest(url=url), self.assertRaises(ValidationError):
                self._link(url=url)
        # A fragment is not sent to the site, so the agent's tags don't clash.
        self.assertTrue(self._link(url="https://seedian.ai/mcp#utm_source=x"))

    def test_pillars_belong_to_the_config(self):
        with self.assertRaises(ValidationError):
            self._link(pillar_ids=[(6, 0, self.other_pillar.ids)])

    def test_needs_a_product_or_a_pillar(self):
        with self.assertRaises(ValidationError):
            self._link(product=False)
        link = self._link(product=False, pillar_ids=[(6, 0, self.education.ids)])
        with self.assertRaises(ValidationError):
            link.pillar_ids = [(5, 0, 0)]

    def test_url_unique_per_config_among_active(self):
        link = self._link()
        with self.assertRaises(ValidationError):
            self._link()
        link.active = False
        self.assertTrue(self._link())
        self.assertTrue(self._link(config_id=self.other_config.id))
        with self.assertRaises(ValidationError):
            link.active = True

    def test_url_unique_ignores_case_and_trailing_slash(self):
        self._link(url="https://seedian.ai/mcp")
        for url in ("HTTPS://SEEDIAN.AI/mcp", "https://seedian.ai/mcp/"):
            with self.subTest(url=url), self.assertRaises(ValidationError):
                self._link(url=url)
        self.assertTrue(self._link(url="https://seedian.ai/MCP"))

    def test_archive_hides_from_config(self):
        link = self._link()
        link.active = False
        self.assertFalse(self.config.link_ids)

    def test_deleting_config_deletes_links(self):
        link = self._link()
        self.config.unlink()
        self.assertFalse(link.exists())
