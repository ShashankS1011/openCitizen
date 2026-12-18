"""Boarding house bearings and circulation. All positions are local metres."""

from ..nightlane.catalogue import door

KEY = "ub49_boarding"
NIGHT = "ub49_boarding_night"
KEYS = (KEY, NIGHT)
FOOTPRINT = (-6.0, 0.0, 6.0, 10.0)
FLOOR = 0.04
PITCH = 5.24
ROOF = 10.48
BEARING = 0.302
MID = (PITCH + FLOOR) * 0.5
RISE = (PITCH - FLOOR) / 32.0
TREAD = 0.295
START = 3.32
END = START + 16.0 * TREAD
AXIS = 1.028
EDGE = 2.037
FRONT = 2.42
REAR = 8.848
SIDE = 3.198
DOORS = (
    door("court", (-2.8, 0.0, 0.0), (0.0, -1.0), 2.0),
    door("gallery", (2.8, 0.0, PITCH), (0.0, -1.0), 2.0),
)


def route(name, points, width=1.15, height=2.225):
    return dict(
        role=name, points=[[round(float(v), 6) for v in p] for p in points], width_m=width, height_m=height
    )


def level(z, *points):
    return [(x, y, z) for x, y in points]


def around(z):
    """Independent circuits over and under the half-landing."""
    return level(
        z,
        (-2.80, FRONT),
        (-SIDE, 3.674),
        (-SIDE, 4.67),
        (-SIDE, 6.948),
        (-SIDE, 7.846),
        (-2.89, 8.711),
        (-1.989, REAR),
        (0.0, REAR),
        (1.989, REAR),
        (2.89, 8.711),
        (SIDE, 7.846),
        (SIDE, 6.948),
        (SIDE, 4.67),
        (SIDE, 3.674),
        (2.80, FRONT),
        (AXIS, FRONT),
        (0.0, FRONT),
        (-AXIS, FRONT),
        (-2.8, FRONT),
    )


def switchback():
    yield (-AXIS, FRONT, FLOOR)
    for i in range(17):
        yield (-AXIS, START + i * TREAD, FLOOR + i * RISE)
    yield from level(MID, (-AXIS, 8.629), (-0.778, 8.867), (0.0, 8.899), (0.778, 8.867), (AXIS, 8.629))
    for i in range(17):
        yield (AXIS, END - i * TREAD, MID + i * RISE)
    yield (AXIS, FRONT, PITCH)


ROUTES = (
    route(
        "entry", [(-2.8, 0.0, 0.0), (-2.8, 0.76, FLOOR), (-2.8, FRONT, FLOOR), (-AXIS, FRONT, FLOOR)], 1.19
    ),
    route("stairs", switchback(), 1.171),
    route("gallery", level(PITCH, (AXIS, FRONT), (2.8, FRONT), (2.8, 0.0)), 1.19),
    route("court", around(FLOOR), 1.133),
    route("loft", around(PITCH), 1.133),
    route("breakfast", level(FLOOR, (2.8, FRONT), (3.394, FRONT)), 1.086),
    route("game", level(PITCH, (-2.8, FRONT), (-3.394, FRONT)), 1.086),
    route("coat", level(FLOOR, (-2.8, FRONT), (-4.384, 2.324)), 1.077),
    route("locker", level(PITCH, (2.8, FRONT), (4.384, 2.324)), 1.077),
    *(
        route(f"{prefix}_{side}_{purpose}", level(z, (sign * SIDE, y), (sign * 3.767, y)), 1.09)
        for z, prefix in ((FLOOR, "lower"), (PITCH, "upper"))
        for side, sign in (("left", -1.0), ("right", 1.0))
        for y, purpose in ((4.67, "front"), (6.948, "rear"))
    ),
)


def walk(role):
    return [tuple(point) for r in ROUTES if r["role"] == role for point in r["points"]]


def through():
    return walk("entry") + walk("stairs")[1:] + walk("gallery")[1:]
