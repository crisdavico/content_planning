# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).

from urllib.parse import parse_qsl, urlsplit

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ContentLink(models.Model):
    """A page of the website the content agent may link to from a post.

    The agent's code picks the link: first by the idea's product, then by the
    post's pillar. The description only helps the model write the sentence
    around it. The agent adds the UTM parameters, so the URL is stored without
    them.
    """

    _name = "content.link"
    _description = "Content Link"
    _order = "config_id, id"
    _rec_name = "url"

    config_id = fields.Many2one(
        comodel_name="content.config",
        string="Configuration",
        required=True,
        index=True,
        ondelete="cascade",
    )
    url = fields.Char(
        string="URL",
        required=True,
        help="Starts with https:// or http://, without utm_ parameters: the agent "
        "adds them to each post.",
    )
    description = fields.Text(
        required=True,
        help="What the page is and when it fits. The agent uses it only to write "
        "the sentence around the link, never to choose it.",
    )
    product = fields.Char(
        help="Name of the prospecting profile this page is about, for example "
        "Seedian MCP. Ideas about that product get this link first.",
    )
    pillar_ids = fields.Many2many(
        comodel_name="content.pillar",
        string="Pillars",
        domain="[('config_id', '=', config_id)]",
        help="Posts of these pillars may get this link when no link matches "
        "their idea's product.",
    )
    active = fields.Boolean(default=True)

    @api.constrains("url")
    def _check_url(self):
        for link in self:
            parts = urlsplit(link.url or "")
            if parts.scheme not in ("http", "https") or not parts.netloc:
                raise ValidationError(
                    self.env._(
                        "The link %s must start with https:// or http:// and name "
                        "a site.",
                        link.url,
                    )
                )
            query = parse_qsl(parts.query, keep_blank_values=True)
            if any(key.lower().startswith("utm_") for key, _value in query):
                raise ValidationError(
                    self.env._(
                        "Remove the utm_ parameters from %s: the agent adds them to "
                        "each post.",
                        link.url,
                    )
                )

    @api.constrains("pillar_ids", "config_id")
    def _check_pillars(self):
        for link in self:
            if link.pillar_ids.config_id - link.config_id:
                raise ValidationError(
                    self.env._(
                        "The link %(url)s can only use pillars of %(config)s.",
                        url=link.url,
                        config=link.config_id.name,
                    )
                )

    @api.constrains("product", "pillar_ids")
    def _check_matches_something(self):
        for link in self:
            if not (link.product or "").strip() and not link.pillar_ids:
                raise ValidationError(
                    self.env._(
                        "The link %s needs a product or at least one pillar; "
                        "otherwise no post can get it.",
                        link.url,
                    )
                )

    @api.constrains("url", "config_id", "active")
    def _check_url_unique(self):
        for link in self.filtered("active"):
            clash = self.search_count(
                [
                    ("id", "!=", link.id),
                    ("config_id", "=", link.config_id.id),
                    ("url", "=", link.url),
                    ("active", "=", True),
                ],
                limit=1,
            )
            if clash:
                raise ValidationError(
                    self.env._(
                        "%(config)s already has an active link to %(url)s.",
                        config=link.config_id.name,
                        url=link.url,
                    )
                )
