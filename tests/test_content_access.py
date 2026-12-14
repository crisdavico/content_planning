# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).

from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged

from .common import config_vals

MODELS = (
    "content.config",
    "content.pillar",
    "content.angle",
    "content.key_date",
    "content.link",
)


@tagged("post_install", "-at_install")
class TestContentAccess(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(
            cls.env, login="content_user", groups="content_planning.group_content_user"
        )
        cls.manager = new_test_user(
            cls.env,
            login="content_manager",
            groups="content_planning.group_content_manager",
        )
        cls.internal = new_test_user(
            cls.env, login="content_internal", groups="base.group_user"
        )
        cls.config = cls.env["content.config"].create(config_vals())
        cls.records = {
            "content.config": cls.config,
            "content.pillar": cls.env["content.pillar"].create(
                {"config_id": cls.config.id, "code": "education", "name": "Education"}
            ),
            "content.angle": cls.env["content.angle"].create(
                {"config_id": cls.config.id, "code": "myth", "name": "Myth"}
            ),
            "content.key_date": cls.env["content.key_date"].create(
                {"config_id": cls.config.id, "name": "Aguinaldo", "date": "2026-12-18"}
            ),
            "content.link": cls.env["content.link"].create(
                {
                    "config_id": cls.config.id,
                    "url": "https://seedian.ai/mcp",
                    "description": "What Seedian MCP does.",
                    "product": "Seedian MCP",
                }
            ),
        }

    def _new_vals(self, model):
        return {
            "content.config": config_vals(code="new-config"),
            "content.pillar": {
                "config_id": self.config.id,
                "code": "new",
                "name": "New",
            },
            "content.angle": {
                "config_id": self.config.id,
                "code": "new",
                "name": "New",
            },
            "content.key_date": {
                "config_id": self.config.id,
                "name": "New",
                "date": "2026-12-24",
            },
            "content.link": {
                "config_id": self.config.id,
                "url": "https://seedian.ai/new",
                "description": "New",
                "product": "Seedian MCP",
            },
        }[model]

    @staticmethod
    def _label(model):
        """Return the field to edit in a write test: links have no name."""
        return "description" if model == "content.link" else "name"

    def test_manager_implies_user(self):
        user_group = self.env.ref("content_planning.group_content_user")
        self.assertIn(user_group, self.manager.all_group_ids)
        self.assertIn(self.env.ref("base.group_user"), self.user.all_group_ids)

    def test_groups_have_their_own_category(self):
        category = self.env.ref("content_planning.module_category_content")
        for xmlid in ("group_content_user", "group_content_manager"):
            group = self.env.ref(f"content_planning.{xmlid}")
            self.assertEqual(group.privilege_id.category_id, category)

    def test_user_reads_only(self):
        for model, record in self.records.items():
            with self.subTest(model=model):
                as_user = record.with_user(self.user)
                self.assertTrue(as_user.read(["display_name"]))
                self.assertIn(as_user, self.env[model].with_user(self.user).search([]))
                with self.assertRaises(AccessError):
                    self.env[model].with_user(self.user).create(self._new_vals(model))
                with self.assertRaises(AccessError):
                    as_user.write({self._label(model): "Changed"})
                with self.assertRaises(AccessError):
                    as_user.unlink()

    def test_manager_full_access(self):
        for model in MODELS:
            with self.subTest(model=model):
                Model = self.env[model].with_user(self.manager)
                record = Model.create(self._new_vals(model))
                record.write({self._label(model): "Changed"})
                self.assertEqual(record[self._label(model)], "Changed")
                record.unlink()
                self.assertFalse(record.exists())

    def test_manager_edits_quota_and_logs_it(self):
        pillar = self.records["content.pillar"].with_user(self.manager)
        pillar.weekly_quota = 4
        self.assertEqual(pillar.weekly_quota, 4)

    def test_user_reads_prospecting_profiles_only(self):
        product = self.env["product.template"].create({"name": "Seedian MCP"})
        profile = self.env["prospecting.profile"].create(
            {"name": "Seedian MCP", "product_id": product.id}
        )
        Profile = self.env["prospecting.profile"].with_user(self.user)
        rows = Profile.search_read(
            [("id", "=", profile.id)],
            ["name", "product_id", "description", "icp", "buying_signals"],
        )
        self.assertEqual(rows[0]["product_id"], (product.id, "Seedian MCP"))
        with self.assertRaises(AccessError):
            Profile.create({"name": "New", "product_id": product.id})
        with self.assertRaises(AccessError):
            profile.with_user(self.user).write({"name": "Changed"})
        with self.assertRaises(AccessError):
            profile.with_user(self.user).unlink()
        with self.assertRaises(AccessError):
            profile.with_user(self.internal).read(["name"])

    def test_internal_user_has_no_access(self):
        for model, record in self.records.items():
            with self.subTest(model=model), self.assertRaises(AccessError):
                record.with_user(self.internal).read(["display_name"])
