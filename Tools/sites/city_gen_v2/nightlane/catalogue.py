"""Local metre contracts for the covered lanes of Port Meridian.

Pure data only. X runs along the storefronts, Y from the threshold into a
workshop, Z up. Beam spans and freestanding carts have a centred pivot.
Bounds below are the complete placement envelopes. The published GLB
bounds must always fit those envelopes, including all high fixtures.
"""

from __future__ import annotations

import json

# Back shutter first, followed by the front reveals, in authoring order.
# All four addresses are closed upper units. The ground workshops retain
# their real displays and the optic counter its own translucent companion.
PANE = "MI_PBR_ArchGlass_CurtainWall"
BAYS = {
    "nl41_galley": ((3, 2), (7, 0)),
    "nl41_silk": ((12, 1), (2, 2)),
    "nl41_arcade": ((1, 2), (11, 0), (6, 1), (4, 0)),
    "nl41_balcony": ((9, 2), (11, 1), (15, 1), (5, 0)),
}

SCHEMA = "meridian_night_lane_v1"
FOLDER = "/Game/Art/Modular/NightLane"
KIT = "meridian_night_lane"
MANIFEST = KIT + "_manifest.json"
PREFIX = "nl41_"
CURB = 0.04
SKIRT = -0.48
ROOF = 4.32
UPPER = 3.54

# Existing locked parents, explicit linear emitter tints and mesh radiance.
# Tinted tubes, high-output worklights and paper lanterns have distinct
# responses. Large window panes retain the stock WarmWindow materials.
SOURCES = {
    "rose": ("MI_NL41_Rose", "MI_Emissive_Magenta", (1.0, 0.087, 0.364), 768.0),
    "arc": ("MI_NL41_Arc", "MI_Emissive_Cyan", (0.089, 0.777, 1.0), 437.0),
    "honey": ("MI_NL41_Honey", "MI_Emissive_Amber", (1.0, 0.418, 0.089), 533.0),
    "jade": ("MI_NL41_Jade", "MI_Emissive_BioTeal", (0.087, 0.938, 0.588), 384.0),
    "white": ("MI_NL41_Frost", "MI_Emissive_ClinicWhite4800K", (0.835, 0.949, 1.0), 352.0),
    "warm": ("MI_NL41_Ember", "MI_Emissive_WarmLantern", (1.0, 0.653, 0.297), 286.0),
}
PRIORITY = {
    "task": 4,
    "counter": 4,
    "bench": 4,
    "serving": 4,
    "rack": 4,
    "lamp": 3,
    "sort": 3,
    "bay": 3,
    "plenum": 3,
    "lintel": 3,
    "cross": 3,
    "fill": 3,
    "trays": 3,
    "gate": 3,
    "shade": 2,
    "window": 1,
    "mark": 1,
}

# Width, rear wall, doorway centre X and usable width, clear depth
# behind the threshold. Only dispatch has a second public door.
UNITS = {
    "dye": (4, 3, -0.69, 1.34, 1.79),
    "splice": (4, 3, 0.73, 1.34, 1.91),
    "broth": (6, 4, -1.728, 1.48, 2.86),
    "optic": (6, 4, 1.686, 1.52, 2.85),
    "garden": (6, 4, -0.49, 1.57, 2.91),
    "overhaul": (8, 5, -2.33, 1.74, 3.61),
    "dispatch": (8, 5, 0.0, 2.2, 5.0),
    "lung": (4, 1.2, None, 0.0, 0.0),
    "tap": (4, 1.6, None, 0.0, 0.0),
    "ice": (6, 1.8, None, 0.0, 0.0),
    "iris": (4, 1.2, None, 0.0, 0.0),
    "valve": (4, 1.2, None, 0.0, 0.0),
    "hatch": (4, 1.6, None, 0.0, 0.0),
    "drop": (4, 1.6, None, 0.0, 0.0),
}
# Stack either upper over a unit at least as wide and deep, z=4.32.
# Further upper stories offset another 3.54 m each. Choose one roof cap.
LOFTS = {
    "galley": (4, 1.2, 0.83),
    "silk": (4, 1.2, 0.46),
    "arcade": (6, 1.8, 1.37),
    "locker": (6, 1.8, 0.94),
    "balcony": (8, 2.8, 1.45),
}
TOPS = {
    "flue": (4, 1.2, 5.84),
    "cooler": (4, 1.2, 2.68),
    "array": (6, 1.8, 3.63),
}
SPANS = (6, 8, 10, 12)
CANOPIES = (4, 6, 8)
# Three original width ids remain legal at the original pivot. The next
# seven alternatives fit exactly the same ledges, above the same doors.
SHADE_HOSTS = {
    "cape04": "dye",
    "cape06": "broth",
    "cape08": "overhaul",
    "cape04_splice": "splice",
    "cape04_tap": "tap",
    "cape04_lung": "lung",
    "cape06_ice": "ice",
    "cape06_garden": "garden",
    "cape06_optic": "optic",
    "cape08_dispatch": "dispatch",
}
SHADE_BY_HOST = {host: key for key, host in SHADE_HOSTS.items()}
SHADE_BY_HOST.update(iris="cape04_lung", valve="cape04_splice", hatch="cape04_lung", drop="cape04_tap")


def shades(host):
    """Recommended shade first, then all interchangeable units of its width."""
    yield PREFIX + SHADE_BY_HOST[host]
    for key, other in SHADE_HOSTS.items():
        if key != SHADE_BY_HOST[host] and UNITS[other][0] == UNITS[host][0]:
            yield PREFIX + key


# Carts use a centred pavement pivot. The presented side faces -Y.
CARTS = {
    "carboy": (1.06, 0.68, 1.64),
    "reels": (1.39, 0.86, 1.19),
    "porter": (1.04, 0.96, 1.77),
    "trike": (2.48, 1.08, 1.49),
    "planter": (1.55, 0.82, 1.96),
}
CLEAR = 3.52
PIER = 0.40
SPAN_RUN = 2.8


def path(key):
    return f"{FOLDER}/SM_{key}.SM_{key}"


def door(role, point, facing, width):
    return dict(role=role, point=list(point), facing=list(facing), width_m=width)


def route(role, start, stop, width, height):
    return dict(role=role, points=[list(start), list(stop)], width_m=width, height_m=height)


def item(key, family, pivot, width, depth, low, high, *, collision=False, **values):
    pid = PREFIX + key
    out = dict(
        id=pid,
        path=path(pid),
        family=family,
        pivot=pivot,
        width_m=width,
        depth_m=depth,
        height_m=high[2],
        foundation_z_m=low[2],
        pavement_z_m=0.0,
        bounds_min=list(low),
        bounds_max=list(high),
        collision_bounds_min=list(low) if collision else None,
        collision_bounds_max=list(high) if collision else None,
        through=False,
        doors=[],
        exits=[],
        routes=[],
        companions=[],
    )
    out.update(values)
    return out


def units():
    for key, (w, d, x, open_m, deep) in UNITS.items():
        family = "workshop" if x is not None else "service"
        part = item(
            key,
            family,
            "front",
            w,
            d,
            (-w / 2, -0.18, SKIRT),
            (w / 2, d, ROOF),
            collision=True,
            roof_m=ROOF,
            pavement_z_m=CURB,
            canopy=PREFIX + SHADE_BY_HOST[key],
            canopy_choices=list(shades(key)),
        )
        if x is not None:
            start = [x, 0.0, CURB]
            stop = [x, deep, CURB]
            front = door(key, start, (0, -1, 0), open_m)
            part.update(doors=[front], exits=[front], routes=[route(key, start, stop, open_m, 2.41)])
            if key == "dispatch":
                part["through"] = True
                back = door(key, stop, (0, 1, 0), open_m)
                part["exits"].append(back)
                part["doors"].append(back)
            if key == "optic":
                part["companions"] = [PREFIX + key + "_glass"]
        yield part


def stories():
    for key, (w, d, eaves) in LOFTS.items():
        yield item(
            key,
            "upper",
            "front",
            w,
            d,
            (-w / 2, -eaves, -0.024),
            (w / 2, d, UPPER),
            collision=True,
            roof_m=UPPER,
            host_depth_m=d,
            bays=len(BAYS.get(PREFIX + key, ())),
        )
    for key, (w, d, h) in TOPS.items():
        yield item(
            key, "roof", "front", w, d, (-w / 2, 0.0, -0.024), (w / 2, d, h), collision=True, host_depth_m=d
        )
    for w in CANOPIES:
        yield awning(f"cape{w:02}")


def awning(key):
    host = SHADE_HOSTS[key]
    w = UNITS[host][0]
    return item(
        key, "awning", "front", w, 1.53, (-w / 2, -1.53, 2.45), (w / 2, 0.12, 3.82), recommended=PREFIX + host
    )


def spans():
    for typ, h in (("bridge", 6.46), ("duct", 5.83)):
        for width in SPANS:
            run = SPAN_RUN / 2.0
            clear = round(width - 2 * PIER, 4)
            a = (-run, 0.0, 0.0)
            b = (run, 0.0, 0.0)
            exits = [door("passage", a, (-1, 0, 0), clear), door("passage", b, (1, 0, 0), clear)]
            yield item(
                f"{typ}{width:02}",
                typ,
                "centre",
                SPAN_RUN,
                width,
                (-run, -width / 2.0, SKIRT),
                (run, width / 2.0, h),
                collision=True,
                through=True,
                span_m=width,
                pier_m=PIER,
                exits=exits,
                doors=exits,
                routes=[route("passage", a, b, clear, CLEAR)],
            )


def pieces():
    yield from units()
    yield from stories()
    yield from spans()
    for key, (w, d, h) in CARTS.items():
        yield item(key, "cart", "centre", w, d, (-w / 2, -d / 2, -0.052), (w / 2, d / 2, h), collision=True)

    for key in SHADE_HOSTS:
        if "_" in key:
            yield awning(key)


# Geometry only, at exactly the host's transform. Omitting the letters
# leaves the shaped tube emblem and all its attachments in place.
LEGENDS = {
    "splice": ("SPLICE", "COIL", "PHASE"),
    "dye": ("WASH", "SPIN", "RINSE"),
    "broth": ("BROTH", "SOBA", "MISO"),
    "optic": ("OPTICS", "PRISM", "LENS"),
    "dispatch": ("RELAY", "POST", "PARCEL"),
    "overhaul": ("NIGHT LIFT", "ROTORS", "HOIST"),
    "garden": ("GRAFT", "FLORA", "ROOT"),
    "tap": ("FILL", "DEW", "TAP"),
    "ice": ("ICE", "FINS", "HAUL"),
}


def words():
    for key, choices in LEGENDS.items():
        w = UNITS[key][0]
        for index, title in enumerate(choices):
            yield item(
                f"word_{key}_{index}",
                "word",
                "front",
                w,
                0.246,
                (-w / 2, -0.18, 2.49),
                (w / 2, 0.11, 3.81),
                host=PREFIX + key,
                text=title,
            )


def inventory(records=()):
    """Published inventories include fixtures. The planning view needs no meshes."""
    refs = {row["id"]: row["lights"] for row in records}
    names = list(words())
    legends = {PREFIX + key: [q for q in names if q["host"] == PREFIX + key] for key in LEGENDS}
    parts = list(pieces())
    if refs:
        for p in parts:
            p["lights"] = refs[p["id"]]
    return dict(schema=SCHEMA, folder=FOLDER, parts=parts, legends=legends)


if __name__ == "__main__":
    print(json.dumps(inventory(), indent=2, allow_nan=False))
