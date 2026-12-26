"""What people and landlords put on a flat roof, for the older plain buildings.

Metres. Origin in the middle of the footprint, Z = 0 on the roof surface,
front towards -Y. Every cluster is one part with its own deck or feet and a
simple collision. No lights of their own and no lettering.
"""

from __future__ import annotations

from . import dwell, edge, service

PREFIX = "ub49_rooflife_"
# (width, depth, height)
SIZES = {
    "garden": (5.20, 3.60, 2.60),
    "pergola": (4.40, 3.80, 2.75),
    "washing": (4.60, 2.60, 2.30),
    "greenhouse": (4.40, 2.80, 2.70),
    "beds": (4.20, 2.20, 2.00),
    "corner": (3.00, 2.60, 1.80),
    "tank": (3.20, 3.00, 4.60),
    "plant": (4.80, 3.00, 2.30),
    "skylights": (5.00, 2.60, 1.50),
    "hut": (4.00, 2.95, 3.25),
    "mast": (2.60, 2.40, 5.60),
    "stores": (3.80, 2.20, 1.60),
}
BUILDERS = {k: getattr(dwell if hasattr(dwell, k) else service, k) for k in SIZES}


def name(role):
    if role not in BUILDERS:
        raise ValueError("Unknown roof cluster " + str(role))
    return PREFIX + role
