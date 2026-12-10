# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from odoo.addons.base.models.res_partner import _tz_get

WEEKDAY_FIELDS = (
    "day_mon",
    "day_tue",
    "day_wed",
    "day_thu",
    "day_fri",
    "day_sat",
    "day_sun",
)
LAST_MINUTE = 23 * 60 + 59


def float_time_minutes(value):
    """Return a ``float_time`` value as whole minutes after midnight."""
    return round((value or 0.0) * 60)


class ContentConfig(models.Model):
    """What a content agent publishes on one channel or account.

    The agent picks a configuration by its ``code`` and reads it once per run,
    so an edit applies on the agent's next run. Query fields are plain text
    with one query per line.
    """

    _name = "content.config"
    _description = "Content Configuration"
    _inherit = ["mail.thread"]
    _order = "name, id"

    name = fields.Char(required=True)
    code = fields.Char(
        required=True,
        copy=False,
        index=True,
        help="Unique among active configurations. The agent selects the "
        "configuration with it.",
    )
    channel = fields.Selection(
        selection=[("linkedin_personal", "LinkedIn (personal profile)")],
        required=True,
        default="linkedin_personal",
    )
    format_text = fields.Boolean(string="Text Posts", default=True)
    active = fields.Boolean(default=True)

    timezone = fields.Selection(
        selection=_tz_get,
        required=True,
        default=lambda self: self.env.context.get("tz") or self.env.user.tz,
        tracking=True,
    )
    day_mon = fields.Boolean(string="Monday", tracking=True)
    day_tue = fields.Boolean(string="Tuesday", tracking=True)
    day_wed = fields.Boolean(string="Wednesday", tracking=True)
    day_thu = fields.Boolean(string="Thursday", tracking=True)
    day_fri = fields.Boolean(string="Friday", tracking=True)
    day_sat = fields.Boolean(string="Saturday", tracking=True)
    day_sun = fields.Boolean(string="Sunday", tracking=True)
    earliest = fields.Float(
        required=True,
        tracking=True,
        help="Earliest local time a post may go out.",
    )
    latest = fields.Float(
        required=True,
        tracking=True,
        help="Latest local time a post may go out.",
    )

    pillar_ids = fields.One2many(
        comodel_name="content.pillar",
        inverse_name="config_id",
        string="Pillars",
    )
    angle_ids = fields.One2many(
        comodel_name="content.angle",
        inverse_name="config_id",
        string="Angles",
    )
    key_date_ids = fields.One2many(
        comodel_name="content.key_date",
        inverse_name="config_id",
        string="Key Dates",
    )

    treg_news_country = fields.Char(string="News Country", default="ar", tracking=True)
    treg_news_language = fields.Char(
        string="News Language", default="es", tracking=True
    )
    treg_news_queries = fields.Text(
        string="News Queries",
        tracking=True,
        help="One query per line.",
    )
    treg_linkedin_research_queries = fields.Text(
        string="LinkedIn Research Queries",
        tracking=True,
        help="One query per line. Used for research only, never with the "
        "publishing account.",
    )
    gsc_site = fields.Char(string="Search Console Site", tracking=True)
    gsc_days = fields.Integer(string="Search Console Days", default=7, tracking=True)
    gsc_top_queries = fields.Integer(
        string="Search Console Top Queries", default=20, tracking=True
    )
    postiz_integration_id = fields.Char(
        string="Postiz Channel ID",
        tracking=True,
        help="Id of the Postiz channel the content agent schedules approved posts on. "
        "Without it, the agent cannot approve drafts.",
    )

    link_placement = fields.Selection(
        selection=[
            ("alternate", "Alternate body and comment"),
            ("body", "Last line of the post"),
            ("comment", "First comment"),
        ],
        required=True,
        default="alternate",
        tracking=True,
        help="Where a post's website link goes. Alternate switches between the "
        "last line of the post and the first comment, to compare them; set the "
        "winner when the test ends.",
    )
    link_ids = fields.One2many(
        comodel_name="content.link",
        inverse_name="config_id",
        string="Links",
    )

    @api.constrains("code", "active")
    def _check_code_unique(self):
        for config in self.filtered("active"):
            clash = self.search_count(
                [
                    ("id", "!=", config.id),
                    ("code", "=", config.code),
                    ("active", "=", True),
                ],
                limit=1,
            )
            if clash:
                raise ValidationError(
                    self.env._(
                        "Another active configuration already uses the code %s.",
                        config.code,
                    )
                )

    @api.constrains("format_text")
    def _check_formats(self):
        for config in self:
            if not config.format_text:
                raise ValidationError(
                    self.env._("%s needs at least one post format.", config.name)
                )

    @api.constrains(*WEEKDAY_FIELDS)
    def _check_days(self):
        for config in self:
            if not any(config[name] for name in WEEKDAY_FIELDS):
                raise ValidationError(
                    self.env._("%s needs at least one posting day.", config.name)
                )

    @api.constrains("earliest", "latest")
    def _check_window(self):
        for config in self:
            earliest = float_time_minutes(config.earliest)
            latest = float_time_minutes(config.latest)
            if not (0 <= earliest <= LAST_MINUTE and 0 <= latest <= LAST_MINUTE):
                raise ValidationError(
                    self.env._(
                        "The posting times of %s must be between 00:00 and 23:59.",
                        config.name,
                    )
                )
            if earliest >= latest:
                raise ValidationError(
                    self.env._(
                        "The earliest posting time of %s must be before the latest.",
                        config.name,
                    )
                )

    @api.constrains("gsc_days", "gsc_top_queries")
    def _check_gsc(self):
        for config in self:
            if config.gsc_days < 1 or config.gsc_top_queries < 1:
                raise ValidationError(
                    self.env._(
                        "The Search Console days and top queries of %s must be "
                        "at least 1.",
                        config.name,
                    )
                )
