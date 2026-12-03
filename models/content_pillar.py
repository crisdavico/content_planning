# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ContentPillar(models.Model):
    """A theme the agent writes about, with how many posts a week it gets.

    A change of weekly quota is logged in the configuration's chatter.
    """

    _name = "content.pillar"
    _description = "Content Pillar"
    _inherit = ["content.item.mixin"]

    weekly_quota = fields.Integer(help="Posts per week for this pillar.")

    @api.constrains("weekly_quota")
    def _check_weekly_quota(self):
        for pillar in self:
            if pillar.weekly_quota < 0:
                raise ValidationError(
                    self.env._(
                        "The weekly quota of %s cannot be negative.", pillar.name
                    )
                )

    def write(self, vals):
        if "weekly_quota" not in vals:
            return super().write(vals)
        before = {pillar: pillar.weekly_quota for pillar in self}
        result = super().write(vals)
        for pillar, old in before.items():
            if pillar.weekly_quota != old:
                pillar.config_id.message_post(
                    body=self.env._(
                        "Weekly quota of %(pillar)s: %(old)s → %(new)s",
                        pillar=pillar.name,
                        old=old,
                        new=pillar.weekly_quota,
                    )
                )
        return result
