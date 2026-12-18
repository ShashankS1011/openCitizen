"""Exterior attachments for Meridian's existing 44 m sorting warehouse.

Share the host's exact transform. Local +Y faces the loading apron. Each
variant is a visual-only static fitting with two downward-facing lights.
The original warehouse remains the only source of collision and interaction.
"""

from __future__ import annotations

from . import vault, gantry, chill

HOST = "cg1_sorting_warehouse_interior_44m"

# Conservative full dimensions for parcel selection, measured from the
# warehouse datum, and actual local bounds for any tighter clearance checks.
SIZES = {
    "ub49_sorting_vault": (27.08, 47.08, 23.80),
    "ub49_sorting_gantry": (27.08, 47.08, 26.95),
    "ub49_sorting_chill": (27.08, 47.08, 21.90),
}
BOUNDS = {
    "ub49_sorting_vault": ((-13.53019, -23.537, 0.3625), (13.53019, 23.5305, 23.2295)),
    "ub49_sorting_gantry": ((-13.53019, -23.537, 0.3625), (13.53019, 23.5305, 26.7645)),
    "ub49_sorting_chill": ((-13.538, -23.537, 0.3625), (13.538, 23.538, 21.7968)),
}


def fittings():
    yield "sorting_vault", vault.build
    yield "sorting_gantry", gantry.build
    yield "sorting_chill", chill.build
