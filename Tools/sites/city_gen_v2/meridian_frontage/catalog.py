"""Frontage lot envelopes and fixture positions, in right-handed site metres.

The parcel origin is under the central aisle. A negative Y points to the
walkable street. Each shop claims its own front threshold. There is no
reservation for an exit through the back or the neighbouring property.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

FOLDER = "/Game/Art/Modular/MeridianFrontage"
SCHEMA = "meridian_frontage_v1"
MANIFEST = "meridian_frontage.json"
PAVING = 0.04
ROOT = -0.76

HARBOR = "maritime_harbor"
CIVIC = "capitol_civic"
FOUNDRY = "east_foundry"
HILL = "hillside_oldtown"
RES = "midtown_residential"
PORT = "grand_starport"
NEON = "neon_underworld"
WARM = (1.0, 0.586, 0.262)
PEARL = (0.821, 0.949, 1.0)
IGLOO = (0.442, 0.799, 1.0)
AMBER = (1.0, 0.444, 0.176)


# Counter stops. All worktops are served from the -Y side. A full
# standing guest can turn on the inside of each post before approaching.
SERVE_X = {
    "tideglaze": 1.857,
    "saltstill": -1.846,
    "leaftea": -2.379,
    "rainfruit": 2.375,
    "chartroom": -3.291,
    "loftworks": -3.367,
    "clockwork": 1.746,
    "ropeyard": -1.91,
    "seedbank": 2.441,
    "soundings": 2.277,
}


@dataclass(frozen=True)
class Lot:
    family: str
    trade: str
    width: int
    height: float
    levels: tuple[float, ...]
    districts: tuple[str, ...]
    colours: tuple[tuple[float, float, float], ...]
    light_flux: tuple[int, ...]

    @property
    def key(self):
        return "fr46_" + self.family

    @property
    def depth(self):
        return 4.4 if self.width == 12 else 3.2

    @property
    def a(self):
        return self.width * 0.5

    @property
    def b(self):
        return self.depth * 0.5

    @property
    def roof(self):
        return self.levels[-1]

    @property
    def landing(self):
        return self.levels[0]

    @property
    def span(self):
        return {6: 1.76, 8: 1.88, 12: 2.16}[self.width]

    @property
    def clearance(self):
        return 2.44 if self.width < 12 else 2.69

    @property
    def frontage(self):
        return round(-self.b + 0.272, 3)

    def lights(self):
        fixtures = {
            6: (("task", 0.0, -0.161, 1.391),),
            8: (("task", -1.542, -0.251, 1.229), ("rack", 1.591, 0.019, 1.109)),
            12: (
                ("task", -3.341, -0.078, 1.532),
                ("rack", 3.181, 0.128, 1.446),
                ("cross", 0.0, -0.956, 1.342),
            ),
        }
        out = []
        for (name, x, y, w), colour, flux in zip(
            fixtures[self.width], self.colours, self.light_flux, strict=True
        ):
            z = round(self.landing - 0.652, 3)
            out.append(
                dict(
                    id=name,
                    kind="rect",
                    priority=3 if name == "cross" else 4,
                    point=[x, y, z],
                    aim=[0.0, 0.0, -1.0],
                    axis=[1.0, 0.0, 0.0],
                    width_m=w,
                    height_m=0.136,
                    lumens=flux,
                    reach_m=round(z + 1.697, 3),
                    colour=list(colour),
                )
            )
        return out

    def entry(self):
        minimum = [-self.a, -self.b, ROOT]
        maximum = [self.a, self.b, self.height]
        mesh = "SM_" + self.key

        def threshold(y, role):
            return dict(role=role, point=[0.0, y, PAVING], facing=[0.0, -1.0, 0.0], width_m=self.span)

        x = SERVE_X[self.family]
        turn, stop = (-1.229, -1.079) if self.width == 12 else (-0.687, -0.544)
        start = round(-self.b + 0.041, 3)
        route = [[0.0, start, PAVING], [0.0, turn, PAVING], [x, turn, PAVING], [x, stop, PAVING]]
        return dict(
            id=self.key,
            path=f"{FOLDER}/{mesh}.{mesh}",
            family=self.family,
            districts=list(self.districts),
            width_m=self.width,
            depth_m=self.depth,
            height_m=self.height,
            floors=len(self.levels),
            roof_m=self.roof,
            pavement_z_m=PAVING,
            foundation_z_m=ROOT,
            bounds_min=minimum,
            bounds_max=maximum,
            collision_bounds_min=minimum,
            collision_bounds_max=maximum,
            through=False,
            doors=[threshold(self.frontage, self.trade)],
            exits=[threshold(-self.b, "shop")],
            routes=[dict(role=self.trade, points=route, width_m=0.8, height_m=1.82)],
            lights=self.lights(),
        )


def lots():
    yield Lot("tideglaze", "ceramics", 6, 8.6, (3.552, 6.385), (CIVIC, HILL, HARBOR), (WARM,), (1820,))
    yield Lot("saltstill", "water", 6, 9.35, (3.611, 6.464), (HARBOR, FOUNDRY, PORT), (IGLOO,), (1890,))
    yield Lot(
        "leaftea", "tea", 8, 10.8, (3.672, 6.489, 9.183), (RES, HILL, CIVIC), (WARM, PEARL), (1490, 1250)
    )
    yield Lot(
        "rainfruit",
        "fermentation",
        8,
        11.6,
        (3.723, 6.617, 9.372),
        (HARBOR, NEON, PORT),
        (AMBER, WARM),
        (1280, 1620),
    )
    yield Lot(
        "chartroom",
        "library",
        12,
        13.55,
        (4.014, 6.988, 9.965),
        (CIVIC, PORT, HARBOR),
        (PEARL, WARM, IGLOO),
        (1740, 1770, 1430),
    )
    yield Lot(
        "loftworks",
        "sailmaking",
        12,
        14.7,
        (4.146, 7.447, 10.589),
        (HARBOR, FOUNDRY, HILL),
        (WARM, PEARL, WARM),
        (1910, 1980, 1560),
    )

    yield Lot("clockwork", "horology", 6, 8.97, (3.513, 6.344), (CIVIC, HILL, NEON), (PEARL,), (1740,))
    yield Lot("ropeyard", "cordage", 6, 9.22, (3.607, 6.551), (HARBOR, FOUNDRY, RES), (WARM,), (1680,))
    yield Lot(
        "seedbank",
        "propagation",
        8,
        10.93,
        (3.757, 6.654, 9.341),
        (RES, PORT, FOUNDRY),
        (PEARL, IGLOO),
        (1580, 1530),
    )
    yield Lot(
        "soundings",
        "instruments",
        8,
        11.28,
        (3.839, 6.775, 9.428),
        (HARBOR, NEON, CIVIC),
        (IGLOO, PEARL),
        (1490, 1590),
    )


def inventory():
    return dict(schema=SCHEMA, folder=FOLDER, parts=[g.entry() for g in lots()])


def draft(filename):
    Path(filename).write_text(json.dumps(inventory(), indent=2) + "\n")
