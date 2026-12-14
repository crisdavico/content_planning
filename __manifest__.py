# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).

{
    "name": "Content Planning",
    "version": "19.0.1.3.0",
    "category": "Marketing",
    "summary": "Pillars, quotas, posting window and idea sources for an AI "
    "content agent",
    "author": "Seedian",
    "website": "https://seedian.ai",
    "depends": ["base", "mail", "crm_prospecting"],
    "data": [
        "security/content_planning_security.xml",
        "security/ir.model.access.csv",
        "views/content_config_views.xml",
        "views/content_planning_menus.xml",
    ],
    "installable": True,
    "application": True,
    "license": "AGPL-3",
}
