# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).

from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestContentMenus(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.root = cls.env.ref("content_planning.content_menu_root")
        cls.config_menu = cls.env.ref("content_planning.content_config_menu")
        cls.menus = cls.root | cls.config_menu

    def _loaded_menu_ids(self, user):
        return set(self.env["ir.ui.menu"].with_user(user).load_menus(debug=False))

    def test_menu_tree(self):
        self.assertFalse(self.root.parent_id, "Content is a top-level app menu")
        self.assertEqual(self.root.child_id, self.config_menu)
        self.assertEqual(
            self.config_menu.action,
            self.env.ref("content_planning.content_config_action"),
        )

    def test_content_user_sees_menus(self):
        user = new_test_user(
            self.env,
            login="content_menu_user",
            groups="content_planning.group_content_user",
        )
        self.assertLessEqual(set(self.menus.ids), self._loaded_menu_ids(user))

    def test_internal_user_does_not_see_menus(self):
        user = new_test_user(
            self.env, login="content_menu_internal", groups="base.group_user"
        )
        self.assertFalse(set(self.menus.ids) & self._loaded_menu_ids(user))
