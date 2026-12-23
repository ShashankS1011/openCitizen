"""Small fittings for Meridian's service lanes, shops and civic streets.

All dimensions in metres, including projecting handles and flexible parts.
Origin at the middle of the front edge on paving datum. +X follows the
frontage, +Y points into the plot. Each fitting includes its own proxy.
"""

from . import carts, civic, utility, work

SIZES = {
    "haul": (2.20, 1.08, 1.62),
    "trolley": (1.46, 0.84, 1.45),
    "return": (1.21, 0.76, 1.46),
    "pails": (0.89, 0.67, 0.85),
    "bundles": (1.49, 0.92, 1.34),
    "bollard": (0.38, 0.38, 1.12),
    "recycler": (0.72, 0.65, 1.55),
    "service": (1.18, 0.72, 1.29),
}

BUILDERS = {
    "haul": carts.haul,
    "trolley": carts.trolley,
    "return": utility.sorter,
    "pails": work.pails,
    "bundles": work.bundles,
    "bollard": civic.bollard,
    "recycler": civic.recycler,
    "service": utility.service,
}
