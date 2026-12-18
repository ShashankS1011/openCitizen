"""Placement data for six trades, usable in the editor without numerical modules."""

from __future__ import annotations

import json


FOLDER = "/Game/Art/Modular/MeridianTenants"
KIT = "meridian_tenants"
MANIFEST = KIT + ".json"
SCHEMA = KIT + "_v1"
PREFIX = "tn50_"
FLOOR = 0.04
ROOF = 4.32
BOTTOM = -0.48
# Width, rear plane, opening X (negative faces left), clear width and
# public depth. The chandler has a right-hand entrance and a sealed rear.
UNITS = {
    "apothecary": (4, 3, -0.69, 1.34, 1.79),
    "chart": (4, 3, 0.73, 1.34, 1.91),
    "oven": (6, 4, -1.728, 1.48, 2.86),
    "cast": (6, 4, 1.686, 1.52, 2.85),
    "dive": (8, 5, -2.33, 1.74, 3.61),
    "chandler": (8, 5, 2.33, 1.74, 3.61),
}
SHADES = {
    4: ("04", "04_splice", "04_tap", "04_lung"),
    6: ("06", "06_ice", "06_garden", "06_optic"),
    8: ("08", "08_dispatch"),
}
FIRST = {"apothecary": 3, "chart": 1, "oven": 0, "cast": 3, "dive": 0, "chandler": 1}


def pieces():
    for name, (w, d, x, width, reach) in UNITS.items():
        key = PREFIX + name
        lo, hi = [-w / 2, -0.18, BOTTOM], [w / 2, d, ROOF]
        shades = ["nl41_cape" + n for n in SHADES[w]]
        shades.insert(0, shades.pop(FIRST[name]))
        start = [x, 0.0, FLOOR]
        door = dict(role=name, point=start, facing=[0, -1, 0], width_m=width)
        route = dict(role=name, points=[start, [x, reach, FLOOR]], width_m=width, height_m=2.41)
        yield dict(
            id=key,
            path=f"{FOLDER}/SM_{key}.SM_{key}",
            family="workshop",
            pivot="front",
            width_m=w,
            depth_m=d,
            height_m=ROOF,
            foundation_z_m=BOTTOM,
            pavement_z_m=FLOOR,
            bounds_min=lo,
            bounds_max=hi,
            collision_bounds_min=lo,
            collision_bounds_max=hi,
            through=False,
            doors=[door],
            exits=[door],
            routes=[route],
            companions=[],
            roof_m=ROOF,
            canopy=shades[0],
            canopy_choices=shades,
        )


def inventory(records=()):
    lamps = {r["id"]: r["lights"] for r in records}
    rows = list(pieces())
    if lamps:
        for p in rows:
            p["lights"] = lamps[p["id"]]
    return dict(schema=SCHEMA, folder=FOLDER, parts=rows, legends={})


if __name__ == "__main__":
    print(json.dumps(inventory(), indent=2, allow_nan=False))
