# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class ContentItemMixin(models.AbstractModel):
    """A named choice of a content configuration, such as a pillar or angle.

    The agent stores the ``code`` in its own database, so the code never
    changes after creation and stays unique in its configuration, archived
    items included. The name is a label and is safe to rename.
    """

    _name = "content.item.mixin"
    _description = "Content Configuration Item"
    _order = "config_id, name, id"

    config_id = fields.Many2one(
        comodel_name="content.config",
        string="Configuration",
        required=True,
        index=True,
        ondelete="cascade",
    )
    code = fields.Char(
        required=True,
        copy=False,
        help="Stable key the agent stores. It cannot change after creation.",
    )
    name = fields.Char(required=True)
    description = fields.Text(help="Reaches the agent's prompts.")
    active = fields.Boolean(default=True)

    def _kind_label(self):
        """Return the model's name in the user's language, for messages."""
        return self.env["ir.model"].sudo()._get(self._name).name.lower()

    @api.constrains("code", "config_id")
    def _check_code_unique(self):
        for item in self:
            clash = self.with_context(active_test=False).search_count(
                [
                    ("id", "!=", item.id),
                    ("config_id", "=", item.config_id.id),
                    ("code", "=", item.code),
                ],
                limit=1,
            )
            if clash:
                raise ValidationError(
                    self.env._(
                        "%(config)s already has a %(kind)s with the code %(code)s.",
                        config=item.config_id.name,
                        kind=self._kind_label(),
                        code=item.code,
                    )
                )

    def write(self, vals):
        if "code" in vals and any(item.code != vals["code"] for item in self):
            raise UserError(
                self.env._(
                    "The code of a %s cannot change: the agent stores it.",
                    self._kind_label(),
                )
            )
        return super().write(vals)
