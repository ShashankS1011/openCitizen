"""One set of dimensions for the service openings, flights and walks."""

from __future__ import annotations
from math import cos, radians, sin

from ..nightlane.catalogue import door

KEY = "ub49_soundhall"
FOOTPRINT = (-12.0, 0.0, 12.0, 22.0)
FLOOR = 0.04
PITCH = 5.24
ROOF = 10.48
MID = (PITCH + FLOOR) * 0.5
CY = 10.20
LOW = 6.04
HIGH = 8.20
GAP = 6.75
TURN = 140.625
TOP = 202.5
HALF = 157.5
COUNT = 16
RISE = (PITCH - FLOOR) / (COUNT * 2)
PROMENADE = 8.18
DAIS = 0.82
APRON = 15.08
STEP = 0.315
UP = 5
LEDGE = 9.171
LIFT = 0.417
RUN = 0.89

DOORS = (
    door("foyer", (0.0, 0.0, 0.0), (0.0, -1.0), 3.80),
    door("backstage", (-8.0, 22.0, 0.0), (0.0, 1.0), 2.80),
    door("gallery", (12.0, 10.0, PITCH), (1.0, 0.0), 3.20),
)


def polar(radius, angle, height=0.0, cy=CY):
    t = radians(angle)
    return (radius * cos(t), cy + radius * sin(t), height)


def arc(radius, a, b, n, z=0.0):
    return [polar(radius, a + (b - a) * i / n, z) for i in range(n + 1)]


def tread(upper, t, r=None):
    a, b, radius, z = (HALF, TOP, HIGH, MID) if upper else (TOP, HALF, LOW, FLOOR)
    return polar(radius if r is None else r, a + (b - a) * t / COUNT, z + t * RISE)


def footprint():
    """Front and rear leaves are recessed behind their own shadow reveal."""
    return [*FOOTPRINT, ROOF]


def stair():
    for i in range(COUNT + 1):
        yield tread(False, i)
    yield from arc(LOW, HALF, 149.0625, 3, MID)[1:]
    yield polar((LOW + HIGH) * 0.5, 149.0625, MID)
    yield from arc(HIGH, 149.0625, HALF, 3, MID)
    for i in range(1, COUNT + 1):
        yield tread(True, i)


def at(z, *points):
    return [(x, y, z) for x, y in points]


def route(role, points, width, high=2.22):
    return dict(role=role, points=[[round(v, 6) for v in p] for p in points], width_m=width, height_m=high)


FOYER = (0.0, 4.86, FLOOR)
FLOOR_CENTRE = (0.0, CY, FLOOR)
GALLERY = (8.18, 10.0, PITCH)
REAR = (-8.0, 20.0, FLOOR)
CIRCLE = [
    polar(PROMENADE - 0.417 * max(0.0, 1.0 - abs(deg - 270.0) / 23.0), deg, PITCH)
    for i in range(29)
    for deg in (210.0 + 150.0 * i / 28.0,)
]
DECK = (
    route("floor", [(0.0, 0.0, 0.0), (0.0, 0.76, FLOOR), FOYER, FLOOR_CENTRE], 1.94, 2.56),
    route(
        "backstage",
        [
            FLOOR_CENTRE,
            *at(
                FLOOR,
                (-3.3, 12.21),
                (-4.82, 14.08),
                (-6.27, 15.7),
                (-8.0, 17.11),
                (-8.0, 20.0),
                (-8.0, 21.24),
            ),
            (-8.0, 22.0, 0.0),
        ],
        1.42,
    ),
    route(
        "balcony",
        [
            FOYER,
            (-3.7, 5.49, FLOOR),
            (-5.185, 6.93, FLOOR),
            *stair(),
            *CIRCLE,
            GALLERY,
            (10.21, 10.0, PITCH),
            (12.0, 10.0, PITCH),
        ],
        1.27,
    ),
    route(
        "stage", [FLOOR_CENTRE, (0.0, APRON - UP * STEP, FLOOR), (0.0, APRON, DAIS), (0.0, 16.023, DAIS)], 1.56
    ),
    route(
        "supper",
        [
            GALLERY,
            *at(
                PITCH,
                (7.36, 13.89),
                (6.326, 15.627),
                (6.229, 16.926),
                (6.34, 18.68),
                (5.58, 20.37),
                (3.4, 20.482),
                (-3.75, 20.482),
                (-5.71, 20.24),
                (-6.57, 18.11),
                (-8.53, 16.45),
                (-9.77, 14.99),
                (-10.42, 11.69),
                (-10.37, 8.56),
                (-9.88, 6.40),
                (-9.46, 5.382),
                (-8.542, 5.734),
            ),
            CIRCLE[0],
        ],
        1.23,
    ),
    route(
        "performers",
        [
            REAR,
            (-7.148, 20.436, FLOOR),
            (-6.095, 20.436, FLOOR),
            (-4.52, 20.436, DAIS),
            *at(DAIS, (-1.0, 20.436), (2.714, 20.436), (3.716, 19.998), (3.719, 17.96), (3.67, 16.87)),
        ],
        1.12,
    ),
    route(
        "kitchen",
        [
            FLOOR_CENTRE,
            *at(
                FLOOR,
                (3.756, 14.196),
                (5.478, 15.94),
                (6.721, 16.104),
                (7.475, 15.352),
                (8.877, 15.432),
                (9.28, 13.758),
                (9.379, 10.19),
            ),
        ],
        1.12,
    ),
    route(
        "dining",
        [
            *at(FLOOR, (8.877, 15.432), (8.696, 15.948), (8.696, 16.243)),
            (8.696, 17.15, 0.452),
            (8.696, 18.433, 0.452),
        ],
        1.13,
    ),
    route(
        "cloakroom",
        [
            FOYER,
            (-3.203, 5.308, FLOOR),
            (-5.651, 5.709, FLOOR),
            (-7.633, 5.477, FLOOR),
            (-7.63, 4.624, FLOOR),
        ],
        1.14,
    ),
    route("cellar", [FLOOR_CENTRE, *at(FLOOR, (3.2, 10.2), (5.94, 10.2))], 1.24),
)


def tier(name, origin, angle):
    return route(
        name,
        [
            origin,
            polar(8.586, angle, PITCH),
            polar(LEDGE, angle, PITCH),
            polar(LEDGE + RUN, angle, PITCH + LIFT),
            polar(10.175, angle, PITCH + LIFT),
        ],
        1.097,
    )


ROUTES = (
    *DECK,
    tier("west_box", CIRCLE[2], 221.9165),
    tier("east_box", CIRCLE[20], 319.625),
    tier("orchard", (7.36, 13.89, PITCH), 28.5455),
    route(
        "foyer_dining",
        at(FLOOR, (0.0, 4.86), (2.51, 3.16), (3.962, 2.687), (5.813, 2.752), (7.38, 3.67), (8.231, 3.844)),
        1.14,
    ),
    route("booth", at(PITCH, (6.34, 18.68), (7.27, 18.166), (8.111, 18.547), (8.684, 18.589)), 1.04),
    route("salon", at(PITCH, (-8.53, 16.45), (-9.304, 16.52)), 1.08),
    route("service", at(FLOOR, (5.94, 10.2), (4.466, 11.213), (4.581, 13.27), (5.478, 15.94)), 1.068),
    route(
        "snug",
        at(FLOOR, (-7.633, 5.477), (-8.169, 6.807), (-8.298, 8.638), (-8.318, 10.514), (-8.426, 12.91)),
        1.113,
    ),
)


def walk(role):
    """A copy is safe for placement, resampling and camera interpolation."""
    return [tuple(p) for row in ROUTES if row["role"] == role for p in row["points"]]
