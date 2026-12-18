"""Repeatable planting along the inhabited edges of Meridian.

The origin is the centre of the front at slab datum. X follows the street.
Y runs away from the pedestrian. Each local envelope includes the foliage,
drip lines and all light fittings, so consecutive pieces can meet at either end.
"""

from __future__ import annotations

from importlib import import_module

SIZES = {
    "ub49_verge_seat": (6.0, 1.70, 2.35),
    "ub49_verge_terrace": (6.0, 2.15, 3.30),
    "ub49_verge_service": (6.0, 1.85, 2.70),
    "ub49_verge_tea": (6.0, 2.10, 3.75),
    "ub49_verge_herbs": (3.0, 1.55, 2.25),
    "ub49_verge_stoop": (3.0, 1.70, 2.70),
}
ROLES = {key: key.removeprefix("ub49_verge_") for key in SIZES}


def fittings():
    """Each item is an independent opaque part with an ultralight body."""
    for name, role in ROLES.items():
        yield name.removeprefix("ub49_"), import_module("." + role, __name__).build
