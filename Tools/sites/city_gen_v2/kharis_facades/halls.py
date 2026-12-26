"""Source-specific elevations measured against the seven full-resolution GLBs.

Face 0 is the main entrance. Face 1 runs along the eastern (+X) flank,
face 2 faces the back lane, face 3 the western flank. Each elevation reads
from left to right as a visitor would see it. This matters at the garage
and storehouse rear. The old position markers and the actual geometry
put the service hatch on opposite sides. Keep both free.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

import numpy as np

from ..kharis_windworks.clay import turn
from ..walkin_survey import read_triangles

SOURCES = {
    "cdi2_interior_bounty_armory_guild_16m": (
        "guild",
        8.0,
        8.0,
        8.0,
        "4b599dfb49dc9cee0a58b18157c2a57b77acb4dc06f14573d47d6428fdc15119",
    ),
    "cdi2_interior_ship_parts_garage_20m": (
        "garage",
        10.0,
        8.0,
        8.0,
        "8e03149b2d054cfcc83e8ac8860cb81c24f936c0a8aac5a5de21783db8d8d977",
    ),
    "cdi3_interior_blackmarket_smuggler_den_18m": (
        "den",
        9.0,
        8.0,
        8.0,
        "8c8ca415bfbc1e1d3b91d9e9d7d9987ec028a28ae9b88f572c3add78e0fc1a1a",
    ),
    "cdi_interior_city_cantina_bar_16m": (
        "bar",
        8.0,
        8.0,
        8.4,
        "f4a4f230e16c8ed0757934a826ff92e834e8edb1d7a5c100ee19a4bbe4e6033b",
    ),
    "cdi_interior_industrial_dive_diner_16m": (
        "diner",
        8.0,
        7.0,
        5.2,
        "67b45d45248ba88a2863605298fcecf8a62a56adf4558c75599f25aabcf56acc",
    ),
    "cdi_interior_medbay_clinic_16m": (
        "clinic",
        8.0,
        8.0,
        5.2,
        "fcd634bc6fddb167fd67138dc841ed6ef2c54c021c5fce0593a26601c65751e3",
    ),
    "cdi_interior_tech_market_shop_16m": (
        "shop",
        8.0,
        7.0,
        5.2,
        "6658139740549d778c367f8501ff220d61bbc846cc884af641a7d1275b299340",
    ),
}

# (centre, width, sill, head) in the right-facing station coordinates.
WINDOWS = {
    ("guild", 0): [(-5.0, 3.4, 0.95, 3.2), (5.0, 3.4, 0.95, 3.2)],
    ("garage", 0): [(-6.8, 3.4, 1.1, 3.8), (5.8, 5.0, 1.1, 4.0)],
    ("garage", 1): [(-3.4, 4.8, 4.6, 6.8), (3.4, 4.8, 4.6, 6.8)],
    ("garage", 2): [(-3.2, 6.4, 4.6, 6.8)],
    ("garage", 3): [(-3.4, 4.8, 4.6, 6.8), (3.4, 4.8, 4.6, 6.8)],
    ("den", 0): [(-5.8, 3.0, 1.3, 3.2), (5.4, 3.2, 1.3, 3.2)],
    ("bar", 0): [(-5.4, 3.2, 0.65, 3.4), (4.0, 5.4, 0.65, 3.4), (-5.0, 4.6, 4.7, 6.9), (3.4, 6.2, 4.7, 6.9)],
    ("diner", 0): [(-5.0, 3.8, 0.85, 3.0), (4.4, 4.4, 0.85, 3.0)],
    ("diner", 2): [(-4.6, 3.2, 1.05, 2.85), (5.0, 2.8, 1.15, 2.85)],
    ("clinic", 0): [(-5.0, 4.2, 0.65, 3.2), (5.0, 4.2, 0.65, 3.2)],
    ("shop", 0): [(-4.8, 4.8, 0.4, 3.5), (4.8, 4.8, 0.4, 3.5)],
}
DOORS = {
    ("guild", 0): [(0.0, 3.4, 3.2)],
    ("garage", 0): [(-1.2, 6.0, 4.4)],
    ("garage", 2): [(5.6, 2.6, 3.0), (-5.6, 2.6, 3.0)],
    ("den", 0): [(-0.6, 3.6, 3.2)],
    ("den", 2): [(4.8, 2.6, 3.0), (-4.8, 2.6, 3.0)],
    ("bar", 0): [(-1.6, 3.4, 3.2)],
    ("diner", 0): [(-0.8, 3.0, 3.0)],
    ("diner", 2): [(0.8, 2.6, 2.9)],
    ("clinic", 0): [(0.0, 3.4, 3.0)],
    ("shop", 0): [(0.0, 3.6, 3.2)],
}
# Plane extents of original lettering, including the narrow blade faces
# beside the diner, bar, warehouse and guild. Preserve their view forward.
PLATES = {
    "guild": [(-2.0, 2.0, 3.84, 4.52), (-7.961, -7.739, 4.746, 5.985)],
    "garage": [(-3.8, 1.4, 5.72, 6.58)],
    "den": [(-3.4, 2.2, 4.41, 5.49), (-5.918, -5.682, 4.45, 6.23)],
    "bar": [(-3.8, 0.6, 3.94, 4.76), (-8.325, -7.071, 4.094, 5.215)],
    "diner": [(-3.1, 1.5, 3.94, 4.76), (-8.28, -7.066, 3.278, 4.364)],
    "clinic": [(-6.8, -2.8, 4.07, 4.85), (2.8, 6.8, 4.07, 4.85)],
    "shop": [(-2.6, 2.6, 4.03, 4.89), (-7.0, -3.4, 4.08, 4.84), (3.4, 7.0, 4.08, 4.84)],
}


# Original visor underside and lip projection. The diner fascia is
# tilted by 10 degrees. The thin suspended light under the lip is level.
# Restrain that beam from above the illuminated face at the portal.
VISOR_BEAM = {"diner": 3.405}
VISORS = {"bar": (3.65, 2.0), "diner": (3.346, 1.77), "clinic": (3.65, 1.9), "shop": (3.75, 1.9)}


@dataclass(frozen=True)
class Seat:
    face: int
    name: str
    x: float
    lift: float = 0.0
    stand: float = 0.0

    def pose(self, venue):
        angle = (venue.angle + 90.0 * self.face) % 360.0
        span = dimensions(venue.part, self.face)[2]
        offset = turn(angle) @ np.array((self.x, -span - self.stand, self.lift)) * venue.scale
        return tuple(round(float(q), 6) for q in (*venue.centre + offset, angle))


# The same shells with their stairs mended (kit meridian_stairs), surveyed again with every facade piece on 25 December;
# on 26 December without its doubled faces, as the game shows it: the layer comes out the same.
MENDED = {
    "cdi3_interior_blackmarket_smuggler_den_18m": (
        "8d8dcfa270d77a06f2de6d4ccea34d24ff6b91b5ffac636b92676cf75d9d0aca",
        "6afea13684733a1403568c9d7be4169e8b94ec0234edf97ee2a51cb1dd29d8cd",
    ),
}


def dimensions(part, face):
    kind, w, d, h, _ = SOURCES[part]
    return (kind, d, w, h) if face % 2 else (kind, w, d, h)


def openings(kind, face):
    if face == 0:
        for x0, x1, z0, z1 in PLATES[kind]:
            yield "plate", [x0 - 0.026, -0.176, z0 - 0.029], [x1 + 0.026, 2.401, z1 + 0.029]
    for x, w, h in DOORS.get((kind, face), ()):
        yield "door", [x - 0.5 * w - 0.04, -0.27, -0.07], [x + 0.5 * w + 0.04, 2.35, h + 0.025]
    for x, w, z, h in WINDOWS.get((kind, face), ()):
        yield "light", [x - 0.5 * w - 0.018, -0.275, z - 0.016], [x + 0.5 * w + 0.018, 0.52, h + 0.022]


def cuts(tris, face):
    """Rightward coordinate, outward depth, vertical height."""
    a = tris[:, :, 0]
    b = tris[:, :, 1]
    return np.stack(((a, b, -a, -b)[face], (-b, a, b, -a)[face], tris[:, :, 2]), axis=-1)


def loading(file):
    """Read outside strips from the actual catalogue. Keep every triangle
    which might touch any of the proposed work, including blade signs.
    """
    raw = file.read_bytes()
    if sha256(raw).hexdigest() not in (SOURCES[file.stem][-1], *MENDED.get(file.stem, ())):
        raise ValueError("Resurvey changed shell " + file.stem)
    tri = read_triangles(raw)
    for face in range(4):
        _, half, span, h = dimensions(file.stem, face)
        axis = (1, 0, 1, 0)[face]
        coord = tri[:, :, axis] * (1.0 if face in (1, 2) else -1.0)
        close = tri[coord.max(1) > span - 0.19]
        visible = cuts(close, face)
        visible[:, :, 1] -= span
        yield visible
