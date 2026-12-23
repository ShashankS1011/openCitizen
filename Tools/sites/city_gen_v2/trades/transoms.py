"""Carry the occupants' working materials into the relief under the eaves."""

from math import sin, pi
from ..nightlane.metal import cubic
from .details import disc, loop, arc, tube, vent


def resonator(r, q):
    for side in (-1.0, 1.0):
        a = q.moved(x=-0.749, y=3.614, side=side)
        for j in range(6):
            g = a.moved(0.092 + j * 0.098, -0.009, yaw=-16.0 - j * 4.0)
            h = 0.121 + 0.066 * j
            g.box(0.0, -0.008, 0.034, 0.039, h, 0.086, r.top, cut=0.013)
            g.box(0.0, 0.0, 0.08, 0.018, h - 0.021, 0.018, r.trim)
    p = q.moved(-0.749, 3.614)
    disc(p, 0.092, 0.056, r.trim)
    disc(p.moved(z=0.053), 0.058, 0.023, r.wall)


def vines(r, q):
    # Opaque folded leaves on a short irrigated braid. Local +Z faces out.
    q.box(0.0, 0.0, 0.016, 1.27, 0.114, 0.083, r.frame, cut=0.031)
    q.box(0.0, 0.023, 0.056, 1.212, 0.024, 0.051, r.trim)
    for j in range(7):
        d = 0.158 + 0.199 * (0.5 + 0.5 * sin(j * 3.713))
        p = q.moved((j - 3) * 0.181, -0.034, 0.043)
        cord = cubic(
            (0.013, 0.0, 0.018),
            (-0.054, -d * 0.318, 0.018),
            (0.047, -d * 0.588, 0.018),
            (0.013, -d, 0.018),
            8,
        )
        p.cable(cord, 0.018, p.sage, 6)
        for i in range(4):
            side = 1.0 if (i + j) % 2 else -1.0
            g = p.moved(*cord[i * 2 + 1], side=side)
            skin = p.sage if j % 3 == (i % 3) else p.leaf
            g.loft(
                [
                    [(0.0, 0.0, -0.008), (0.0, -0.011, 0.0), (0.0, 0.0, 0.008), (0.0, 0.011, 0.0)],
                    [
                        (0.054, -0.031, -0.013),
                        (0.079, -0.063, 0.008),
                        (0.054, -0.034, 0.024),
                        (0.026, 0.0, 0.004),
                    ],
                    [
                        (0.105, -0.082, -0.009),
                        (0.11, -0.09, 0.004),
                        (0.105, -0.084, 0.011),
                        (0.099, -0.076, 0.0),
                    ],
                ],
                skin,
            )


def frieze(r, q):
    for i in range(7):
        p = q.moved(-1.363 + i * 0.207, 3.47, yaw=45.0)
        p.box(0.0, 0.0, 0.03, 0.141, 0.141, 0.082, r.top, cut=0.019)
        p.box(0.0, 0.0, 0.069, 0.111, 0.111, 0.032, r.wall if i % 2 else r.frame, cut=0.034)
        p.drum(0.0, 0.0, 0.083, 0.027, 0.027, 0.023, r.trim, 9)
    q.box(-0.747, 3.719, 0.006, 1.38, 0.047, 0.044, r.trim)


def folds(r, q):
    for i in range(3):
        a = -1.574 + 0.568 * i
        b = (0.536, 0.372, 0.239)[i]
        path = [(a + 0.567 * j / 13.0, 3.62 - b * sin(pi * j / 13.0)) for j in range(14)]
        for k in range(2):
            tube(
                q,
                [(x, y + 0.053 * k) for x, y in path],
                0.078 if not k else 0.024,
                r.wall if not k else r.trim,
                0.024 if not k else 0.062,
            )
        fast = q.moved(a, 3.641)
        disc(fast, 0.061, 0.098, r.trim, 10)
    q.box(-0.715, 3.694, 0.023, 1.936, 0.072, 0.094, r.top, cut=0.023)


def coffee(r, q):
    for i in range(2):
        q.box(-0.736, 3.331 + i * 0.284, 0.026, 1.577, 0.073, 0.061, r.top, cut=0.016)
    for j in range(11):
        f = q.moved(-1.411 + j * 0.131, 3.491)
        f.box(0.0, 0.0, 0.036, 0.096, 0.431, 0.078, f.wine, cut=0.019)
        f.box(0.0, 0.036, 0.076, 0.022, 0.31, 0.053, r.trim)
    for x in (-1.557, 0.067):
        q.box(x, 3.458, 0.046, 0.092, 0.564, 0.099, r.trim, cut=0.024)


def quadrant(r, q):
    # Shallow sighting arms mirror the large working instrument in the window.
    p = q.moved(-1.224, 3.414)
    arc(p, 0.361, r.trim, 0.036, 17.0, 277.0, 29, 0.677, 0.008)
    arc(p, 0.271, r.trim, 0.019, -46.0, 293.0, 24, 0.775, 0.022)
    disc(p, 0.069, 0.043, r.trim, 10)
    for k in range(8):
        g = p.moved(yaw=22.0 + 38.0 * k)
        g.drum(
            0.327,
            0.0,
            0.004,
            0.016 + 0.006 * (k % 3),
            0.016 + 0.006 * (k % 3),
            0.042,
            r.tube if k == 2 else g.steel,
            10,
        )
    p.box(0.423, 0.061, 0.026, 0.937, 0.026, 0.054, r.trim)
    p.box(0.47, 0.137, 0.026, 0.836, 0.022, 0.054, r.trim)


def pneumatic(r, q):
    for j in range(2):
        part = r.trim if j == 0 else r.top
        q.box(-0.728, 3.69 - j * 0.144, 0.014, 1.309, 0.091, 0.056, r.wall)
        for i in range(6):
            q.box(
                -1.226 + i * 0.198,
                3.691 - j * 0.144,
                0.05,
                0.153,
                0.058,
                0.071,
                part if (i + j) % 3 == 0 else q.graphite,
                cut=0.012,
            )
    for side in (-1.0, 1.0):
        p = q.moved(-0.714 + 0.701 * side, 3.616)
        p.plate(0.086, 0.351, 0.077, r.top, 0.016)
        for y in (-0.113, 0.113):
            p.drum(0.0, y, 0.081, 0.019, 0.019, 0.04, q.steel, 7)


def pistons(r, q):
    # Offset one hose to clear each wire clamp on the lock side.
    for i in range(2):
        y = 3.579 + i * 0.116
        tube(
            q,
            [(-1.648, y - 0.307), (-1.399, y), (-0.291, y), (-0.097, y - 0.195)],
            0.077,
            r.trim if i else q.steel,
            0.026 + i * 0.011,
            8,
        )
    for x in (-1.231, -0.457):
        q.box(x, 3.636, 0.026, 0.093, 0.288, 0.112, r.wall, cut=0.019)


def pump(r, q):
    p = q.moved(-0.736, 3.589)
    for i in range(3):
        f = p.moved((i - 1) * 0.376)
        disc(f, 0.154, 0.071, r.wall, 12)
        loop(f.moved(z=0.065), 0.131, 0.021, 0.034, r.trim, 12)
        for j in range(6):
            g = f.moved(z=0.067, yaw=j * 60.0)
            g.box(0.072, 0.0, 0.022, 0.082, 0.019, 0.038, r.trim, cut=0.007)
        disc(f.moved(z=0.067), 0.051, 0.042, r.frame, 10)


def audio(r, q):
    for j in range(14):
        x = -1.506 + 0.082 * j
        h = 0.138 + 0.138 * sin(j * 2.43) ** 2
        p = q.moved(x, 3.553)
        p.box(0.0, 0.0, 0.046, 0.067, h + 0.072, 0.096, r.wall, cut=0.023)
        p.box(0.0, 0.037, 0.09, 0.024, h, 0.019, r.tube if j % 4 == 1 else r.top, cut=0.007)


def film(r, q):
    q.box(-0.073, 3.441, 0.018, 2.713, 0.198, 0.068, q.indigo, cut=0.033)
    for i in range(17):
        g = q.moved(-1.307 + i * 0.154, 3.441, 0.036)
        disc(g, 0.051, 0.043, r.top, 11)
        disc(g.moved(z=0.037), 0.034, 0.021, r.lens if i % 4 else r.trim, 10)


def aerial(r, q):
    for j in range(3):
        h = 0.216 + 0.096 * j
        p = q.moved(-1.31 + 0.487 * j, 3.439 + 0.071 * j)
        vent(p, 0.421, h, 3 + j, q.graphite, r.trim, r.tube if not j else None)
    for j in (-1.0, 1.0):
        q.box(-0.786, 3.491 + j * 0.287, 0.009, 1.556, 0.036, 0.071, r.trim)


def build(r):
    q = r.m.elevation(y=-0.021)
    if r.name == "kelp":
        vines(r, q.moved(-0.713, 3.643))
    else:
        method = {
            "luthier": resonator,
            "courier": pneumatic,
            "pulse": audio,
            "armature": pistons,
            "relic": frieze,
            "orrery": quadrant,
            "pressure": pump,
            "brocade": folds,
            "steam": coffee,
            "relay": aerial,
            "camera": film,
        }[r.name]
        method(r, q)
