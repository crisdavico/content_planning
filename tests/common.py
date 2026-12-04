# Copyright 2026 Seedian
# License AGPL-3.0-or-later (https://www.gnu.org/licenses/agpl-3.0.html).


def config_vals(**overrides):
    """Return the values of a valid configuration, with ``overrides`` applied."""
    vals = {
        "name": "Cristian on LinkedIn",
        "code": "test-content-planning",
        "timezone": "America/Argentina/Buenos_Aires",
        "day_mon": True,
        "day_fri": True,
        "earliest": 8.0,
        "latest": 19.0,
    }
    vals.update(overrides)
    return vals
