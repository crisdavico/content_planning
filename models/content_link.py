# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).

from urllib.parse import parse_qsl, urlsplit, urlunsplit

from odoo import api, fields, models
from odoo.exceptions import ValidationError


def _split(url):
    """Return ``url`` split into its parts, or None when it cannot be parsed."""
    try:
        return urlsplit(url or "")
    except ValueError:  # e.g. an unclosed IPv6 bracket in the host
        return None


def clean_url(url):
    """Return ``url`` without surrounding spaces, with a lowercase scheme and host.

    The path, query and fragment keep their case: a site may tell them apart.
    """
    url = (url or "").strip()
    parts = _split(url)
    if not parts or not parts.netloc:
        return url
    return urlunsplit(
        parts._replace(scheme=parts.scheme.lower(), netloc=parts.netloc.lower())
    )


def same_page_key(url):
    """Return the key two links share when they point to the same page.

    It ignores the case of the scheme and host and a trailing slash.
    """
    return clean_url(url).rstrip("/")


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

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if "url" in vals:
                vals["url"] = clean_url(vals["url"])
        return super().create(vals_list)

    def write(self, vals):
        if "url" in vals:
            vals = dict(vals, url=clean_url(vals["url"]))
        return super().write(vals)

    @api.constrains("url")
    def _check_url(self):
        for link in self:
            parts = _split(link.url)
            if not parts or parts.scheme not in ("http", "https") or not parts.netloc:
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
            others = self.search(
                [
                    ("id", "!=", link.id),
                    ("config_id", "=", link.config_id.id),
                    ("active", "=", True),
                ]
            )
            key = same_page_key(link.url)
            if any(same_page_key(other.url) == key for other in others):
                raise ValidationError(
                    self.env._(
                        "%(config)s already has an active link to %(url)s.",
                        config=link.config_id.name,
                        url=link.url,
                    )
                )
