"""Two coupled Foundry components at a single pivot in local site metres.

In plan the core is a circle. The service floor is an annulus with four
4 m chord cuts. Each cut mates to a bridge in the precinct, with its clear
opening centred at ±8.26 m. The annulus must not have a second floor laid
on top. The ground plane under the cantilever is supplied by the site.
"""

from __future__ import annotations

from math import cos, hypot, radians, sin

FOLDER = "/Game/Art/Modular/MeridianFoundry"
MANIFEST = "meridian_foundry.json"
SCHEMA = "meridian_foundry_v1"
CORE = "fe48_corona"
RING = "fe48_circuit"
FOOT = 5.18
ROOT = -0.76
CROWN = 21.36
INNER = 5.30
CHORD = 8.26
HALF = 2.00
OUTER = hypot(CHORD, HALF)
RAIL = 1.87
GUARD = 1.14
DECK = 5.24
SOFFIT = 4.35
LANE = 6.86


def package(key):
    name = "SM_" + key
    return f"{FOLDER}/{name}.{name}"


def pt(radius, degrees, z):
    angle = radians(degrees)
    return [round(radius * cos(angle), 6), round(radius * sin(angle), 6), round(z, 6)]


def lights(key):
    hot = key == CORE
    result = []
    for index, a in enumerate(range(0, 360, 90)):
        result.append(
            dict(
                id=("pot_" if hot else "bay_") + str(index),
                kind="rect",
                priority=4 if hot else 3,
                point=pt(2.76, a, 7.26) if hot else pt(6.86, a, 4.58),
                aim=pt(0.96, a, -0.28) if hot else [0, 0, -1],
                axis=pt(1.0, a + 90, 0.0),
                width_m=1.52 if hot else 1.72,
                height_m=0.30 if hot else 0.19,
                lumens=5280 if hot else 2460,
                reach_m=7.5 if hot else 6.5,
                colour=[1.0, 0.278, 0.043] if hot else [0.68, 0.876, 1.0],
            )
        )
    return result


def entry(key):
    if key not in (CORE, RING):
        raise KeyError(key)
    hot = key == CORE
    r, floor, h = (FOOT, ROOT, CROWN) if hot else (CHORD, SOFFIT, round(DECK + GUARD, 2))
    lo, hi = [-r, -r, floor], [r, r, h]
    exits, routes = [], []
    if not hot:
        routes.append(
            dict(
                role="inspection",
                points=[pt(LANE, a, DECK) for a in range(0, 361, 6)],
                width_m=2.4,
                height_m=3.0,
            )
        )
        for i, a in enumerate(range(0, 360, 90)):
            role = "bridge_" + str(i)
            point = pt(CHORD, a, DECK)
            exits.append(dict(role=role, point=point, facing=pt(1, a, 0), width_m=3.6))
            routes.append(dict(role=role, points=[pt(LANE, a, DECK), point], width_m=3.6, height_m=3.0))
    return dict(
        id=key,
        path=package(key),
        family="furnace" if hot else "gallery",
        width_m=2 * r,
        depth_m=2 * r,
        height_m=h,
        radius_m=FOOT if hot else round(OUTER, 6),
        bounds_min=lo,
        bounds_max=hi,
        collision_bounds_min=lo,
        collision_bounds_max=hi,
        foundation_z_m=floor,
        pavement_z_m=0.0 if hot else DECK,
        floors=0 if hot else 1,
        through=not hot,
        doors=[],
        exits=exits,
        routes=routes,
        lights=lights(key),
    )


def inventory():
    return dict(schema=SCHEMA, folder=FOLDER, parts=[entry(CORE), entry(RING)])


# Four instances of the existing emissive parent. The source meshes carry
# independent sRGB swatches for software previews. Unreal uses linear values.
HEAT = {
    "MI_FE48_Anneal": ((1.0, 0.048, 0.007), 43.0, (0.871, 0.105, 0.010)),
    "MI_FE48_Cast": ((1.0, 0.145, 0.009), 110.0, (1.0, 0.259, 0.018)),
    "MI_FE48_Draw": ((1.0, 0.307, 0.032), 230.0, (1.0, 0.511, 0.071)),
    "MI_FE48_Glass": ((1.0, 0.617, 0.217), 408.0, (1.0, 0.801, 0.326)),
}
