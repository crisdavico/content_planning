# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).

from odoo import fields, models


class ContentKeyDate(models.Model):
    """A date worth planning posts around, such as a payday or a sales event."""

    _name = "content.key_date"
    _description = "Content Key Date"
    _order = "config_id, date, id"

    config_id = fields.Many2one(
        comodel_name="content.config",
        string="Configuration",
        required=True,
        index=True,
        ondelete="cascade",
    )
    name = fields.Char(required=True)
    date = fields.Date(required=True)
