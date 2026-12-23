"""Door and staff datums in metres, loaded in Unreal without scientific libraries.

+Y goes indoors from the street. +X points right when looking into the shop.
Customer routes end at the counter front. The staff aisle bends around the
inside end of the worktop, through the same public door. The last two staff
points give the activity approach and working stance. Display fronts have no
door, public route, hand probe or staff slot.
"""

FOLDER = "/Game/Art/Modular/MeridianTrades"
KIT = "meridian_trades"
MANIFEST = KIT + ".json"
SCHEMA = KIT + "_v1"
PREFIX = "tn50_"
FLOOR = 0.04
ROOF = 4.32
BOTTOM = -0.48
LEFT = (4, 3, -0.69, 1.34, 1.79)
RIGHT = (4, 3, 0.73, 1.34, 1.91)
DISPLAY = (6, 1.8, None, 0.0, 0.0)
UNITS = {
    "luthier": LEFT,
    "courier": LEFT,
    "kelp": LEFT,
    "pulse": LEFT,
    "armature": LEFT,
    "relic": LEFT,
    "orrery": RIGHT,
    "pressure": RIGHT,
    "brocade": RIGHT,
    "steam": RIGHT,
    "relay": RIGHT,
    "camera": RIGHT,
    "aerator": DISPLAY,
    "locker": DISPLAY,
    "bloom": DISPLAY,
}
SHADES = {4: ("04", "04_splice", "04_tap", "04_lung"), 6: ("06", "06_ice", "06_garden", "06_optic")}
OPEN = frozenset(PREFIX + k for k, v in UNITS.items() if v[2] is not None)


def staff(name):
    """Walk around the counter. Positions include the 4 cm finished floor."""
    _, _, x, _, reach = UNITS[name]
    if x is None:
        return ()
    side = 1.0 if x < 0.0 else -1.0
    y = round(reach + 0.62, 3)
    return (
        (x, 0.0, FLOOR),
        (x, 1.26, FLOOR),
        (side * 0.39, 1.26, FLOOR),
        (side * 0.39, y, FLOOR),
        (round(x + side * 0.59, 3), y, FLOOR),
        (x, y, FLOOR),
    )


def pieces():
    for i, (name, (w, d, x, width, reach)) in enumerate(UNITS.items()):
        key = PREFIX + name
        lo, hi = [-w / 2, -0.18, BOTTOM], [w / 2, d, ROOF]
        shades = ["nl41_cape" + n for n in SHADES[w]]
        shades.insert(0, shades.pop(i % len(shades)))
        entries, routes = [], []
        if x is not None:
            start = [x, 0.0, FLOOR]
            entries.append(dict(role=name, point=start, facing=[0, -1, 0], width_m=width))
            routes.append(dict(role=name, points=[start, [x, reach, FLOOR]], width_m=width, height_m=2.41))
        yield dict(
            id=key,
            path=f"{FOLDER}/SM_{key}.SM_{key}",
            family="workshop" if entries else "service",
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
            doors=entries,
            exits=entries,
            routes=routes,
            staff_aisle=[list(p) for p in staff(name)],
            companions=[],
            roof_m=ROOF,
            canopy=shades[0],
            canopy_choices=shades,
        )


def inventory(records):
    lamps = {r["id"]: r["lights"] for r in records}
    return dict(
        schema=SCHEMA, folder=FOLDER, parts=[dict(p, lights=lamps[p["id"]]) for p in pieces()], legends={}
    )
