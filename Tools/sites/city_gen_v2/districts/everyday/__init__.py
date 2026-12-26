"""Things people leave out, share, mend and sell along a lived-in street.

All dimensions in metres. Origin at the middle of the front edge on the
paving datum. +X follows the frontage and +Y points into the plot. Each
fitting carries its own simple collision. SLOTS lists where a person can
use it: (use, point, seat height, approach, yaw of the gaze, kind).
Yaw 0 looks along +Y, positive angles turn towards -X.
"""

from __future__ import annotations

from . import household, social, trade
from .editions import EDITIONS

PREFIX = "ub49_streetgoods_day_"
SIZES = {
    "gameboard": (1.90, 0.98, 1.06),
    "brazier": (1.98, 1.02, 1.30),
    "notices": (1.72, 0.52, 2.16),
    "garments": (1.86, 0.74, 1.90),
    "crates": (1.62, 0.94, 1.12),
    "sacks": (1.56, 0.84, 1.02),
    "drying": (2.06, 0.80, 1.98),
    "flatcart": (2.02, 1.02, 1.32),
    "cabinet": (1.22, 0.60, 2.08),
    "wheels": (1.86, 0.86, 1.02),
    "doorstep": (1.46, 0.72, 1.12),
    "airer": (1.62, 0.84, 1.24),
    "pots": (1.66, 0.95, 1.30),
    "cistern": (1.08, 0.86, 1.72),
}
BUILDERS = {
    "gameboard": social.gameboard,
    "brazier": social.brazier,
    "notices": social.notices,
    "garments": trade.garments,
    "crates": trade.crates,
    "sacks": trade.sacks,
    "drying": trade.drying,
    "flatcart": trade.flatcart,
    "cabinet": trade.cabinet,
    "wheels": household.wheels,
    "doorstep": household.doorstep,
    "airer": household.airer,
    "pots": household.pots,
    "cistern": household.cistern,
}
SLOTS = {
    "gameboard": social.BOARD_SLOTS,
    "brazier": social.FIRE_SLOTS,
    "notices": (("stand", (0.0, -0.46), 0.0, (0.0, -0.98), 0.0, "browsing"),),
    "garments": (("stand", (0.0, -0.40), 0.0, (0.0, -0.98), 0.0, "browsing"),),
    "crates": (("stand", (0.0, -0.40), 0.0, (0.0, -0.98), 0.0, "browsing"),),
    # The clear end of the bed is 575 mm ahead of the person loading it.
    "flatcart": (("stand", (trade.LOAD[0], trade.LOAD[1] - 0.575), 0.0,
                  (trade.LOAD[0], -0.98), 0.0, "haul"),),
    # The plate inside the open cabinet is 500 mm ahead of the fitter.
    "cabinet": (("stand", (0.0, trade.PLATE - 0.50), 0.0, (0.0, -0.98), 0.0, "repair"),),
}


def name(role, edition=None):
    if edition is not None:
        EDITIONS[role][edition]
        return PREFIX + role + "_" + edition
    if role not in BUILDERS:
        raise ValueError("Unknown everyday fitting " + str(role))
    return PREFIX + role


def split(key):
    """Role and edition of a mesh name. The first edition has no name."""
    role, _, edition = key.removeprefix(PREFIX).partition("_")
    return role, edition or None


def builder(key):
    role, edition = split(key)
    return EDITIONS[role][edition] if edition else BUILDERS[role]


def choices(role, first):
    """All meshes of a role, beginning with its first edition."""
    return (first, *(name(role, e) for e in EDITIONS.get(role, ())))
