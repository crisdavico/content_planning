# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).

from odoo import models


class ContentAngle(models.Model):
    """A way of framing a post, such as myth versus reality."""

    _name = "content.angle"
    _description = "Content Angle"
    _inherit = ["content.item.mixin"]
