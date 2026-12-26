"""The two piers of a galleria carry the district's own instrument and conservatory cases."""

from math import cos

from ...harbour.metal import plate
from ...nightlane.metal import radial, cubic
from .metal import adjuster, proscenium, ring, rib, shutter
from ..lower_city.cabinets import plant_cluster


def dial(p, outer, accent, metal, source):
    # Exposed, jacked-off bronze calendar wheels on a stationary centre bearing.
    p.drum(0.0, 0.0, 0.052, outer * 0.885, outer * 0.885, 0.063, p.graphite, n=36)
    p.drum(0.0, 0.0, 0.085, outer * 0.804, outer * 0.804, 0.019, p.darkport, n=36)
    ring(p, outer * 0.973, 0.047, 0.054, 0.077, metal, n=42)
    ring(p, outer, 0.031, 0.108, 0.056, accent, n=48)
    ring(p, outer * 0.727, 0.014, 0.093, 0.023, accent, n=42)
    for i in range(36):
        spoke = p.moved(yaw=i * 10.0 + 3.0)
        mark = i % 3 == 0
        if mark:
            spoke.box(outer * 0.876, 0.0, 0.102, outer * 0.128, 0.023, 0.102, accent)
        else:
            spoke.box(outer * 0.898, 0.0, 0.104, outer * 0.089, 0.014, 0.066, metal)
        if i % 9 == 0:
            spoke.box(outer * 0.823, 0.0, 0.155, 0.022, 0.041, 0.014, source)
    for i in range(3):
        start = i * 120.0 - 62.0
        yoke = p.moved(yaw=start)
        rib(yoke, radial(5.0, 96.0, outer * 0.678, 10, z=0.128), 0.026, 0.037, metal)
        yoke.drum(0.64 * outer, 0.142 * outer, 0.118, 0.048, 0.048, 0.064, accent, n=10)
        yoke.drum(0.64 * outer, 0.142 * outer, 0.151, 0.031, 0.031, 0.012, source, n=10)
    for yaw, ratio in ((-34.0, 0.363), (28.0, 0.264)):
        hoop = p.moved(yaw=yaw)
        ring(
            hoop, outer * 0.593, 0.023, 0.103 + ratio * 0.12, 0.024, accent, n=36, ry=outer * ratio
        )
        for x in (-1.0, 1.0):
            hoop.drum((outer * 0.593 - 0.012) * x, 0.0, 0.125, 0.021, 0.021, 0.103, metal, n=8)
    for angle, a, b in ((34.0, 0.923, 0.044), (154.0, 0.72, 0.059), (-95.0, 0.53, 0.035)):
        hand = p.moved(yaw=angle)
        plate(
            hand,
            [
                (-0.13, -b),
                (0.89 * outer * a, -b * 0.43),
                (outer * a, 0.0),
                (0.89 * outer * a, b * 0.43),
                (-0.13, b),
            ],
            0.198,
            0.217,
            accent,
        )
        hand.box(0.37 * outer * a, 0.0, 0.219, 0.483 * outer * a, 0.013, 0.008, source)
    p.lathe(
        ((0.082, 0.147), (0.148, 0.136), (0.16, 0.113), (0.215, 0.113), (0.232, 0.086)), metal, n=20
    )
    ring(p, 0.091, 0.021, 0.224, 0.016, accent, n=20)
    p.drum(0.0, 0.0, 0.236, 0.046, 0.046, 0.026, source, n=16)


def escapement(p, w, h, large):
    r = 0.99 if large else 0.802
    centre = h - (1.29 if large else 1.082)
    # Split fluted stem above the winding and maintenance access.
    for sign in (-1.0, 1.0):
        for j in range(3):
            p.box(
                sign * (0.24 + 0.104 * j),
                0.5 * centre,
                0.063,
                0.069,
                centre - 0.54,
                0.074,
                p.bronze if j == 0 else p.graphite,
                cut=0.024,
            )
        arm = p.moved(side=sign)
        arm0 = w * 0.514 - 0.297
        rib(
            arm,
            cubic(
                (0.335, 0.864, 0.081),
                (arm0, 0.957, 0.096),
                (arm0, centre - 0.729, 0.085),
                (arm0, centre, 0.054),
                n=12,
            ),
            0.119,
            0.107,
            p.bronze,
        )
        arm.box(
            w * 0.5 - 0.276, 0.534 * centre, 0.065, 0.039, centre - 0.688, 0.04, p.warm, cut=0.016
        )
    p.box(0.0, 0.5 * centre, 0.061, 0.27, centre - 0.397, 0.081, p.graphite, cut=0.058)
    p.box(0.0, 0.5 * centre, 0.107, 0.104, centre - 0.536, 0.041, p.bronze, cut=0.019)
    p.box(0.0, 0.51 * centre, 0.132, 0.031, centre - 0.715, 0.017, p.warm, cut=0.012)
    dial(p.moved(0.0, centre), r, p.brass, p.bronze, p.warm)
    shutter(p, 0.0, 0.498, w - 0.57, 0.39, p.bronze, 4)
    for sign in (-1.0, 1.0):
        x = sign * (0.683 if large else 0.498)
        p.drum(x, 0.527, 0.144, 0.159, 0.159, 0.079, p.graphite, n=16)
        ring(p.moved(x, 0.527), 0.148, 0.026, 0.155, 0.042, p.brass, n=16)
        adjuster(p, x, 0.527, 0.189, 0.066, p.bronze, p.darkport)


def arbor(p, w, h, large):
    # Water rises through the stem to a pair of staggered growing troughs.
    post = -0.212 * w
    p.box(post, 0.529 * h, 0.048, 0.355, 0.807 * h, 0.068, p.wood, cut=0.15, segments=3)
    for j in range(3):
        x = post + (j - 1) * 0.087
        p.box(
            x,
            0.495 * h,
            0.098,
            0.048,
            0.784 * h,
            0.054,
            p.bronze if j != 1 else p.graphite,
            cut=0.014,
        )
    rad = 0.5 * w - 0.267
    for i in range(5):
        x0 = post + 0.061 * i
        x1 = 0.303 + 0.14 * i
        y1 = 0.887 * h - 0.147 * i
        rib(
            p,
            cubic(
                (x0, 0.297, 0.061), (x0, h * 0.55, 0.073), (x1, 0.51 * h, 0.065), (x1, y1, 0.063)
            ),
            0.076,
            0.064,
            p.wood,
        )
        rib(
            p,
            cubic(
                (x0, 0.297, 0.095), (x0, h * 0.55, 0.107), (x1, 0.51 * h, 0.097), (x1, y1, 0.096)
            ),
            0.014,
            0.014,
            p.brass,
        )
        p.drum(x1, y1, 0.089, 0.043, 0.043, 0.077, p.bronze, n=10)
        p.drum(x1, y1, 0.132, 0.024, 0.024, 0.027, p.warm, n=8)
    for j, (x, z, span, seed) in enumerate(
        ((0.228, 0.316 * h, rad * 1.381, 16), (-0.253, 0.579 * h, rad * 1.39, 53))
    ):
        tray = p.moved(x, z)
        tray.box(0.0, 0.0, 0.115, span, 0.193, 0.174, p.graphite, cut=0.067, segments=3)
        tray.box(0.0, 0.048, 0.195, span + 0.046, 0.065, 0.081, p.bronze, cut=0.031, segments=2)
        tray.box(0.0, -0.051, 0.193, span - 0.078, 0.022, 0.046, p.wood, cut=0.009)
        tray.box(0.0, -0.114, 0.148, span - 0.124, 0.041, 0.077, p.wood, cut=0.016)
        tray.box(0.0, -0.13, 0.169, span - 0.257, 0.02, 0.024, p.warm, cut=0.008)
        count = 6 if large else 5
        for n in range(count):
            x0 = (n - (count - 1) * 0.5) * (span - 0.217) / (count - 1)
            pot = tray.moved(x0, 0.086, 0.137).pitched(-90.0)
            plant_cluster(
                pot,
                seed + n,
                radius=0.19,
                depth=0.081,
                height=h * (0.167 + 0.059 * cos(1.856 * n + 0.736 * j)),
                leaves=7,
                flower=p.linen if n == 2 else None,
            )
    shutter(p, 0.0, 0.465, w - 0.57, 0.344, p.bronze, 3)


def wheel(p, r, colour):
    p.drum(0.0, 0.0, 0.043, r, r, 0.074, p.graphite, n=32)
    p.drum(0.0, 0.0, 0.093, r - 0.06, r - 0.06, 0.037, p.darkport, n=32)
    ring(p, r, 0.069, 0.078, 0.114, colour, n=32)
    ring(p, r - 0.067, 0.062, 0.097, 0.093, p.slate, n=32)
    for n in range(16):
        vane = p.moved(yaw=n * 360.0 / 16.0)
        # Narrow, variable-pitch vane roots held by a common hub.
        span = r * 0.948
        sections = []
        for f in (0.14, 0.48, 0.84, 0.998):
            a, b = span * f, span * f * f * 0.151
            width = span * (0.047 + f * 0.176)
            sections.append(
                [
                    (a, b - width * 0.5, 0.126),
                    (a, b + width * 0.5, 0.171),
                    (a, b + width * 0.5, 0.187),
                    (a, b - width * 0.5, 0.142),
                ]
            )
        vane.loft(sections, p.steel)
    for n in range(3):
        meridian = p.moved(yaw=120.0 * n)
        meridian.box(0.5 * r, 0.0, 0.194, r - 0.065, 0.057, 0.046, p.graphite, cut=0.013)
        adjuster(meridian, 0.914 * r, 0.0, 0.219, 0.027, p.steel, p.darkport)
    ring(p, r * 0.635, 0.016, 0.194, 0.022, p.graphite, n=32)
    ring(p, r * 0.457, 0.016, 0.194, 0.022, p.graphite, n=32)
    p.lathe(((0.078, r * 0.247), (0.196, r * 0.247), (0.213, r * 0.176)), colour, n=16)
    p.drum(0.0, 0.0, 0.205, r * 0.109, r * 0.109, 0.038, p.graphite, n=12)
    p.drum(0.0, 0.0, 0.224, 0.038, 0.038, 0.014, p.arc, n=12)


def compressor(p, w, h, large):
    x = -0.096 * w
    centre = h - (1.234 if large else 1.014)
    r = 0.278 * w
    for n in range(2):
        f = p.moved((0.279 + 0.055 * n) * w, 0.0)
        f.box(0.0, h * 0.48, 0.068, 0.128, h * 0.623, 0.115, p.graphite, cut=0.062, segments=3)
        f.box(0.0, h * 0.48, 0.12, 0.073, h * 0.61, 0.061, p.cobalt, cut=0.027, segments=2)
        for y in (0.22 * h, 0.476 * h, 0.68 * h):
            f.box(0.0, y, 0.145, 0.11, 0.083, 0.047, p.steel, cut=0.016)
            f.box(0.0, y, 0.174, 0.082, 0.021, 0.012, p.arc, cut=0.008)
    wheel(p.moved(x, centre), r, p.cobalt)
    shutter(p, -0.103 * w, 0.501, 0.58 * w, 0.392, p.steel, 4)
    for i in range(3):
        x2 = 0.084 * w + i * 0.084
        p.cable(
            cubic(
                (0.292 * w, 0.647, 0.095 + i * 0.019),
                (x2, 0.94, 0.137),
                (x2, centre - 0.69, 0.05),
                (x2, centre - 0.243, 0.043),
                6,
            ),
            0.038,
            p.cobalt if i != 1 else p.slate,
            n=7,
        )
    if large:
        for i in range(2):
            shutter(p, x + (0.82 * i - 0.498), 1.035, 0.787, 0.381, p.cobalt, 5)
    x1 = 0.30 * w
    p.box(x1, 0.517, 0.115, 0.438, 0.396, 0.198, p.slate, cut=0.058, segments=2)
    p.moved(x1, 0.517, 0.213).studs(0.319, 0.267, 0.043, p.graphite, slit=True)
    p.box(x1, 0.566, 0.22, 0.198, 0.089, 0.031, p.darkport, cut=0.018)
    p.box(x1 + 0.048, 0.565, 0.238, 0.069, 0.032, 0.01, p.arc, cut=0.009)


CASES = {"orrery": escapement, "arbor": arbor, "compressor": compressor}


def lower(p, style, width, height):
    large = width > 2.8
    w, h = width - 0.06, height - 0.058
    p = p.moved(0.0, 0.029)
    metal, accent, source = {
        "orrery": (p.bronze, p.brass, p.warm),
        "arbor": (p.wood, p.bronze, p.warm),
        "compressor": (p.slate, p.cobalt, p.arc),
    }[style]
    rise = 0.39 * w if style != "compressor" else 0.179 * w
    proscenium(p, w, h, rise, metal, accent, source)
    CASES[style](p, w, h, large)
