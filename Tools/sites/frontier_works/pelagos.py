"""Tidewatch's rain square. Gravity collectors feed cisterns where planters used to stand."""

from __future__ import annotations

from math import pi
import numpy as np

from .stock import (
    BOTH,
    arc,
    bolt,
    boss,
    box,
    box_between,
    flange,
    frame,
    joint,
    lip,
    path,
    pipe,
    point,
    shell,
    strip,
    turn,
    unit,
)
from .edge import foundation, placements


def spring(p, c):
    """The four collector feet also expose their settling bowls to the square."""
    box(c, (0.0, 0.0, 0.376), (2.057, 0.9, 0.764))
    box(c, (0.0, -0.114, 3.83), (0.903, 0.632, 6.155))
    p.tile((0.0, 0.0, 0.134), (2.043, 0.913, 0.284), "gun", 0.209, 0.062)
    p.tile((0.0, 0.0, 0.341), (1.943, 0.861, 0.221), "ivory", 0.17, 0.034)
    p.tile((0.0, 0.0, 0.552), (1.845, 0.716, 0.31), "lagoon", 0.271, 0.044)
    lip(p, (0.0, 0.0, 0.726), (1.871, 0.779, 0.127), "brass", "gun", 0.049)
    # Tail of the mast is captured in a bronze shoe with free-draining wells.
    p.pot(
        (0.0, -0.074, 0.0),
        [(0.702, 0.627, 0.363), (0.853, 0.664, 0.38), (1.42, 0.423, 0.314), (1.54, 0.401, 0.282)],
        "ridge",
        n=20,
    )
    p.pot(
        (0.0, -0.103, 0.0),
        [
            (1.435, 0.449, 0.331),
            (1.68, 0.438, 0.322),
            (2.147, 0.324, 0.278),
            (5.911, 0.242, 0.213),
            (6.838, 0.372, 0.331),
        ],
        "ivory",
        n=20,
    )
    for side in BOTH:
        x = side * 0.697
        q = p.place((x, 0.0, 0.0))
        q.pot(
            (0.0, 0.0, 0.0),
            [(0.732, 0.206), (0.833, 0.22), (0.93, 0.194), (1.34, 0.195), (1.407, 0.178), (1.439, 0.131)],
            "gun",
            n=16,
        )
        for z in (1.002, 1.194):
            q.disc((0.0, 0.0, z), 0.196, 0.104, "brass", n=16)
        q.disc((0.0, 0.0, 1.126), 0.196, 0.031, "peep", n=16)
        q.rod((0.0, 0.0, 1.353), (0.0, 0.0, 1.67), 0.069, "brass", n=12)
        q.tube(
            path(
                (0.0, 0.0, 1.616), (0.0, 0.0, 1.897), (-0.196 * side, 0.0, 1.762), (-0.294 * side, 0.0, 2.097)
            ),
            0.069,
            "brass",
        )
        boss(q.front(0.0, 0.181, 0.869), (0.0, 0.0, 0.012), 0.091, "lagoon", bolts=4, n=12)
        curve = path(
            (x * 0.562, 0.0, 1.866),
            (x * 0.579, 0.0, 4.72),
            (x * 0.33, -0.046, 5.85),
            (x * 0.784, 0.121, 6.57),
            n=15,
        )
        p.tube(curve, 0.076, "brass", n=11)
        for j in (3, 7, 10, 13):
            k = p.place(curve[j], axes=frame(curve[j + 1] - curve[j - 1]))
            k.disc((0.0, 0.0, 0.0), 0.102, 0.074, "gun", n=12)
    for j, h in enumerate((1.514, 2.119, 3.2, 4.621, 5.68, 6.212)):
        r = (0.471, 0.386, 0.359, 0.316, 0.293, 0.362)[j]
        p.pot((0.0, -0.107, h), [(-0.082, r, r * 0.829), (0.082, r, r * 0.829)], "lagoon", n=20)
    p.tile((0.0, 0.189, 2.671), (0.241, 0.213, 1.129), "gun", 0.086, 0.022)
    p.tile((0.0, 0.289, 2.681), (0.134, 0.065, 0.952), "brass", 0.034, 0.011)
    for j in range(7):
        box(p, (0.0, 0.326, 2.346 + 0.106 * j), (0.087, 0.019, 0.062), "peep" if j < 4 else "gun")
    p.pot(
        (0.0, 0.0, 0.0),
        [(5.93, 0.283), (6.12, 0.446), (6.53, 0.628), (6.64, 0.634), (6.77, 0.431)],
        ["gun", "lagoon", "brass", "ridge"],
        n=20,
    )
    p.disc((0.0, 0.0, 6.298), 0.551, 0.065, "peep", n=24)
    for i in range(12):
        k = p.place(yaw=30.0 * i)
        k.brace((0.469, 0.0, 6.073), (0.655, 0.0, 6.563), 0.046, 0.059, "gun", bevel=0.009)


def _canvas(u, v, high):
    """A taut ribbed fan. Every panel drains toward the bronze collector at v=0."""
    m = 1.0 if high else -0.741
    x = (5.32 + 5.37 * np.sin(1.28 * v)) * u + 2.34 * m * v
    y = -16.8 + v * (13.87 - 4.75 * u * u + 0.92 * m * u) - 0.363 * v**7 * (1 - np.cos(8.0 * pi * u))
    crown = (5.14 if high else 3.77) + (2.71 * u * u) - 1.09 * m * u
    pleat = np.sin(4.0 * pi * u) ** 2
    z = (
        6.684
        + 0.274 * (1 - u**2)
        + v * crown
        - (0.394 + 0.28 * pleat) * np.sin(pi * v)
        - 0.31 * v * v * pleat
    )
    return point(x, y, z)


def collector(p, c, high):
    height = 15.32 if high else 13.32
    # Tension cables go to the raised tip of each inclined collector. The
    # centre of the square stays uncovered, with a clear view of the monument.
    for side in BOTH:
        u = (side * 5.0, -16.8, 6.54)
        v = (side * 5.274, -17.447, height)
        q = np.array(v)
        pipe(p, u, v, 0.193, "gun", bands=(0.08, 0.47, 0.77, 0.95), trim="brass", n=14)
        box_between(c, u, v, 0.341, 0.347)
        p.place(q, axes=frame(q - u)).pot(
            (0.0, 0.0, 0.0), [(-0.44, 0.275), (0.0, 0.223), (0.409, 0.115)], "ivory", n=18
        )
        p.disc(q + [0.0, 0.0, 0.437], 0.108, 0.212, "peep", n=14)
        for i, t in enumerate((0.21, 0.5, 0.756, 1.0)):
            tip = _canvas(t * side, 1.0, high)
            mid = tip * 0.5 + q * 0.5 - [0.0, 0.0, 0.394]
            p.tube(path(q, mid, tip, n=12), 0.029, "gun", n=7)
            joint(p, tip, tip * 0.949 + q * 0.051, 0.072, "brass", "lagoon", n=11)
        p.tube(
            path(q, q + [0.27 * side, -0.5, -0.181], np.array(u) + [0.23 * side, -0.74, 0.51], u),
            0.049,
            "brass",
            n=9,
        )
        # A kick strut transfers the first third of the cantilever to the stem.
        for t in (0.5, 1.0):
            p.brace(
                (side * 5.0, -16.8, 5.142),
                _canvas(t * side, 0.307, high) - [0.0, 0.0, 0.12],
                0.144,
                0.167,
                "lagoon",
                bevel=0.014,
            )
    gutter = np.stack([_canvas(u, 0.0, high) for u in np.linspace(-1.0, 1.0, 19)])
    p.tube(gutter, 0.143, "brass", n=14)
    # Eight radial cloths, separate light slots and a continuous rolled leading edge.
    for j in range(8):
        left, right = -1.0 + 0.25 * j, -0.75 + 0.25 * j
        u = np.linspace(left + 0.004, right - 0.004, 11)[None, :]
        v = np.linspace(0.0, 1.0, 17)[:, None]
        active = j in ((1, 6) if high else (0, 5))
        coat = "lagoon" if active else ("canvas" if j in (2, 3, 4) else "ivory")
        sheet = _canvas(u, v, high)
        strip(p, sheet, coat, 0.028, trim="ivory")
        hem = _canvas(u, np.array([[0.934], [0.951], [0.974], [1.0]]), high)
        strip(p, hem, "lagoon" if coat != "lagoon" else "ivory", 0.053, trim="brass")
        # Stitched rain seams and double drip cords under tension.
        p.tube(sheet[-1], 0.049, "brass", n=8)
        for edge in (sheet[:, 0], sheet[:, -1]):
            p.tube(edge, 0.032, "ivory" if active else "brass", n=6)
        # Conservative, deliberately thin upper collision. No box across the central skylight.
        proxy = sheet[::4, ::5]
        strip(c, proxy, "gun", 0.087)
    for j in range(9):
        t = -1.0 + j * 0.25
        line = _canvas(t, np.linspace(0.0, 1.0, 17), high)
        p.tube(line + [0.0, 0.0, -0.081], np.linspace(0.124, 0.063, len(line)), "gun", n=10)
        if not j % 2:
            lower = line.copy()
            lower[:, 2] -= 0.13 + 0.391 * np.sin(np.linspace(0.0, pi, len(line)))
            p.tube(lower, 0.069, "lagoon", n=9)
            for i in range(1, 15, 2):
                p.brace(line[i], lower[i + 1], 0.063, 0.063, "brass", bevel=0.0)
                p.brace(line[i + 2], lower[i + 1], 0.063, 0.063, "brass", bevel=0.0)
        if j in (2, 6):
            end = line[9] - [0.0, 0.0, 0.973]
            p.rod(end, line[9], 0.019, "gun")
            p.pot(end, [(-0.094, 0.26), (0.015, 0.248), (0.132, 0.159), (0.214, 0.069)], "brass", n=16)
            p.disc(end - [0.0, 0.0, 0.11], 0.229, 0.041, "peep")
    # Short return at the eave directs the collected water into the cisterns.
    p.rod((-5.168, -16.743, 6.286), (5.168, -16.743, 6.286), 0.131, "ridge", n=15)
    for x in np.linspace(-4.69, 4.69, 7):
        p.brace((x, -16.743, 6.286), _canvas(x / 5.32, 0.0, high), 0.097, 0.123, "brass", bevel=0.01)


def infill(p, c, side):
    """Open pressure cage around the live stack, with clear discharge up the bore."""
    # The original tower occupies radius four at ground, narrowing to 1.8 m
    # above the regulator. All collector blades remain outside that envelope.
    shift = 3.75 if side else 0.0
    for h, r, coat in (
        (10.471, 3.39, "gun"),
        (11.168, 3.61, "lagoon"),
        (15.16 + shift, 4.116, "gun"),
        (22.34 + shift, 2.723, "ivory"),
    ):
        flange(p, (0.0, 0.0, h), r, 1.457, 0.448, coat, n=28)
    for i in range(8):
        q = p.place(yaw=45 * i + 22.5)
        q.brace((2.486, 0.0, 9.36), (3.666, 0.0, 15.339 + shift), 0.272, 0.341, "ridge", bevel=0.025)
        q.brace((3.71, 0.0, 15.341 + shift), (2.36, 0.0, 22.283 + shift), 0.221, 0.308, "gun", bevel=0.024)
        q.tube(
            [
                (2.416, 0.18, 8.901),
                (3.0, 0.18, 11.164),
                (3.465, 0.18, 15.184 + shift),
                (3.3, 0.18, 17.157 + shift),
                (2.044, 0.18, 23.836 + shift),
            ],
            0.084,
            "brass",
            n=9,
        )
        # Petals open like louvers around the exhaust. The outermost seam
        # carries a rigid counter-rail and the inner one takes a service hose.
        u = np.linspace(0.0, 1.0, 9)[None, :]
        v = np.linspace(0.0, 1.0, 14)[:, None]

        def surface(u, v):
            a = np.radians(29.0 * u - 17.0 + v * 34.0)
            r = 3.36 - 0.37 * v + 2.168 * np.sin(pi * v * 0.985) + 0.74 * u
            z = 14.354 + shift + 9.013 * v + 0.981 * u + 0.616 * (i % 2)
            return point(r * np.cos(a), r * np.sin(a), z)

        surf = surface(u, v)
        plate = "lagoon" if i in ((1, 2, 6) if side else (3, 4, 5)) else "ivory"
        strip(q, surf, plate, 0.159, trim="gun")
        q.tube(surf[:, 0], 0.123, "brass", n=9)
        q.tube(surf[:, -1], 0.164, "gun", n=9)
        for t in (0.251, 0.521, 0.79):
            q.tube(surface(t, v[:, 0]), 0.071, "ridge", n=7)
        for j in (3, 8, 11):
            start = surf[j, 4]
            q.brace(start * 0.875 + [0.0, 0.0, start[2] * 0.125], start, 0.239, 0.259, "gun", bevel=0.014)
        # Keep a clear glowing discharge band beneath the baffles.
        q.tile((3.524, 0.0, 11.004), (0.147, 1.227, 0.131), "peep", 0.043, 0.011)
        proxy = c.place(yaw=45 * i + 22.5)
        strip(proxy, surf[[0, 3, 6, 9, 13]][:, [0, 4, 8]], "gun", 0.321)
    # Hoops brace the screens against wind loads, leaving an open vent crown.
    for z, r in ((15.37, 4.986), (19.56, 6.124), (22.86, 4.377)):
        flange(p, (0.0, 0.0, z + shift), r, 0.288, 0.198, "gun", n=40)
        flange(p, (0.0, 0.0, z + shift + 0.137), r + 0.023, 0.099, 0.086, "brass", n=40)
    for j in range(8):
        q = p.place(yaw=j * 45.0)
        q.brace((3.343, 0.0, 16.43 + shift), (6.071, 0.0, 19.54 + shift), 0.224, 0.24, "gun", bevel=0.027)
        q.brace((2.284, 0.0, 21.78 + shift), (4.292, 0.0, 22.84 + shift), 0.181, 0.182, "ridge", bevel=0.016)
    # Ladders on the lee side and a covered top gland.
    for y in (-0.42, 0.42):
        p.rod((-3.724, y, 10.89), (-3.724, y, 15.94 + shift), 0.081, "inox")
    for z in np.arange(11.0, 15.821 + shift, 0.412):
        p.rod((-3.724, -0.42, z), (-3.724, 0.42, z), 0.047, "gun")
    flange(p, (0.0, 0.0, 23.451 + shift), 3.371, 1.89, 0.439, "gun", n=28)
    for j in range(4):
        k = p.place(yaw=j * 90.0)
        flange(k, (0.0, 0.0, 23.827 + shift), 2.077, 0.247, 0.688, "brass", n=7, a=-36, b=35)
        k.rod((1.529, 0.0, 22.566 + shift), (1.529, 0.0, 25.931 + shift), 0.187, "lagoon", n=11)


def span(p, c):
    """Weather gallery between both stills, above the supply drops."""
    box(c, (0.0, 0.0, 11.398), (10.192, 2.771, 0.68))
    lip(p, (0.0, 0.0, 11.267), (10.536, 2.968, 0.521), "gun", "brass", 0.146)
    for s in BOTH:
        y = s * 1.389
        p.brace((-5.31, y, 11.132), (5.31, y, 11.132), 0.232, 0.324, "lagoon", bevel=0.03)
        p.rod((-5.131, y, 12.726), (5.131, y, 12.726), 0.057, "gun", n=9)
        for x in np.linspace(-4.99, 4.99, 9):
            box(p, (x, y, 12.044), (0.091, 0.101, 1.317), "gun")
        for z in (11.94, 12.31):
            p.rod((-5.0, y, z), (5.0, y, z), 0.029, "inox", n=7)
        p.brace((5.42 * s, y, 8.453), (2.1 * s, y, 11.212), 0.268, 0.257, "ridge", bevel=0.018)
        for x in (-4.77, -2.687, 0.247, 2.781, 4.77):
            lip(p, (x, y * 0.52, 10.977), (0.157, 0.732, 0.307), "ridge", "gun", 0.046)
        pipe(
            p,
            (-6.4, y * 0.52, 10.726),
            (6.4, y * 0.52, 10.726),
            0.223,
            "brass",
            bands=(0.19, 0.37, 0.58, 0.81),
        )
    p.rod((-5.0, 0.0, 13.62), (5.0, 0.0, 13.62), 0.15, "gun")
    for i, x in enumerate(np.linspace(-4.88, 4.88, 8)):
        k = p.place((x, 0.0, 0.0))
        v = np.linspace(-1.0, 1.0, 9)
        arch = point(0.0 * v, 1.649 * v, 13.692 - 0.536 * v * v)
        shell(
            k,
            (arch + [-0.657, 0.0, 0.0], arch + [0.657, 0.0, 0.0]),
            0.108,
            "ivory" if i % 4 else "lagoon",
            trim="gun",
        )
        for s in BOTH:
            box(k, (0.0, 1.389 * s, 12.972), (0.143, 0.114, 0.57), "gun")


def drip(p, c):
    """End-capped gutter return around a legacy portal's integral visor."""
    # Nothing crosses the old lip at 1.891 m or the 1.75 m clear approach.
    lip(p, (0.0, 1.982, 2.888), (3.484, 0.219, 0.179), "lagoon", "brass", 0.063)
    lip(p, (0.0, 1.945, 2.761), (2.898, 0.149, 0.114), "gun", "brass", 0.032)
    box(p, (0.0, 1.944, 2.697), (1.815, 0.081, 0.026), "peep")
    for s in BOTH:
        q = p.place((1.677 * s, 0.0, 0.0))
        p0 = q.front(0.0, 0.324, 2.12)
        q.tile((0.0, 0.214, 1.63), (0.236, 0.307, 2.903), "gun", 0.078, 0.032)
        pipe(q, (0.0, 0.401, 0.079), (0.0, 0.401, 2.655), 0.069, "brass", bands=(0.201, 0.344, 0.873))
        q.tube(
            [(0.0, 0.401, 2.621), (0.0, 0.401, 2.835), (0.0, 0.49, 2.928), (0.0, 1.961, 2.928)],
            0.073,
            "brass",
            n=11,
        )
        q.brace((0.0, 0.396, 2.321), (0.0, 1.891, 2.832), 0.122, 0.177, "ivory", bevel=0.031)
        q.brace((0.0, 0.458, 2.341), (0.0, 0.956, 2.923), 0.059, 0.084, "gun", bevel=0.007)
        q.tile((0.0, 0.261, 0.324), (0.356, 0.44, 0.6), "lagoon", 0.089, 0.033)
        q.tile((0.0, 0.513, 2.184), (0.244, 0.113, 0.341), "ivory", 0.047, 0.018)
        boss(p0, (0.0, 0.068, 0.268), 0.081, "lagoon", bolts=4, n=12)
        box(c, (s * 1.683, 0.264, 1.611), (0.246, 0.429, 2.864))


def gull(p, c):
    """Tensioned split hood. Its two valleys fall toward the outer rail."""
    box(c, (0.0, 1.445, 3.263), (3.441, 2.26, 0.182))
    p.tile((0.0, 0.329, 3.491), (3.568, 0.348, 0.219), "gun", 0.071, 0.028)
    p.rod((-1.82, 0.476, 3.482), (1.82, 0.476, 3.482), 0.099, "brass", n=12)

    def panel(u, v):
        t = np.sin(pi * u) ** 2
        return point(
            u * (1.67 + 0.084 * v),
            0.491 + 2.114 * v - 0.23 * t * v**2,
            3.5 + 0.1 * u * u - 0.704 * v + 0.53 * u * u * v + 0.255 * np.sin(pi * v) - 0.18 * t * v,
        )

    for j in range(4):
        u = np.linspace(-1.0 + 0.5 * j, -0.5 + 0.5 * j, 7)
        span = panel(u[None, :], np.linspace(0.0, 1.0, 11)[:, None])
        strip(p, span, "lagoon" if j in (1, 3) else "ivory", 0.037, trim="brass")
        q = span[-1]
        shell(p, (q, q - [0.0, 0.0, 0.158]), 0.064, "ivory" if j in (1, 3) else "lagoon", trim="gun")
        p.tube(span[-1] - [0.0, 0.0, 0.143], 0.029, "brass", n=8)
        p.tube(span[:, 0], 0.053, "gun", n=9)
        if j == 3:
            p.tube(span[:, -1], 0.053, "gun", n=9)
    for s in BOTH:
        arm = (s * 1.544, 0.367, 2.486)
        tip = panel(s, 1.0)
        p.tile((arm[0], 0.236, 2.783), (0.237, 0.412, 0.92), "lagoon", 0.071, 0.028)
        pipe(p, arm, tip, 0.069, "brass", bands=(0.13, 0.73), trim="gun")
        p.brace((s * 1.544, 0.331, 2.714), panel(0.5 * s, 0.708), 0.103, 0.107, "ridge", bevel=0.018)
        boss(p.place(arm, pitch=s * 90.0), (0.015, 0.0, 0.161), 0.116, "ivory", bolts=4, n=16)
    for u in (-0.88, 0.0, 0.88):
        p.tube(panel(u, np.linspace(0.04, 0.91, 10)) - [0.0, 0.0, 0.06], 0.045, "ivory", n=8)
    p.tile((0.0, 0.708, 3.328), (2.619, 0.233, 0.164), "gun", 0.046, 0.021)
    box(p, (0.0, 0.715, 3.239), (2.112, 0.141, 0.031), "peep")


def arcade(p, c):
    """Continuous 12 m shed on the three open canteen bays."""
    box(c, (0.0, 1.404, 3.327), (11.881, 2.366, 0.144))
    lip(p, (0.0, 0.517, 3.413), (11.772, 0.457, 0.266), "gun", "brass", 0.052)
    for x in (-5.667, -2.0, 2.0, 5.667):
        k = p.place((x, 0.0, 0.0))
        k.tile((0.0, 0.415, 3.067), (0.279, 0.622, 0.92), "lagoon", 0.041, 0.026)
        k.brace((0.0, 0.592, 2.576), (0.0, 2.513, 3.14), 0.174, 0.156, "gun", bevel=0.027)
        k.brace((0.0, 0.533, 3.388), (0.0, 2.558, 3.133), 0.171, 0.126, "ivory", bevel=0.016)
        k.brace((0.0, 0.889, 2.687), (0.0, 1.355, 3.28), 0.093, 0.098, "brass", bevel=0.011)
        boss(k.front(0.0, 0.731, 2.832), (0.0, 0.0, 0.018), 0.097, "brass", bolts=4, n=12)
    for i, x in enumerate(np.linspace(-5.691, 5.691, 20)):
        k = p.place((x, 0.0, 0.0))
        v = np.linspace(0.0, 1.0, 11)[:, None]
        u = np.linspace(-1.0, 1.0, 5)[None, :]
        q = point(
            0.296 * u,
            0.433 + 2.173 * v + 0.063 * v**7 * (1.0 - u * u),
            3.538 + 0.08 * (1.0 - u * u) - 0.409 * v + 0.08 * np.sin(v * pi),
        )
        strip(k, q, "ivory" if i % 5 != 0 else "lagoon", 0.069, trim="brass")
        strip(k, np.stack([q[-1], q[-1] - [0.0, 0.0, 0.192]]), "lagoon", 0.062, trim="gun")
        k.tube(q[:, 0], 0.028, "brass", n=7)
    p.rod((-5.92, 2.548, 2.962), (5.92, 2.548, 2.962), 0.078, "brass", n=12)
    for x in np.linspace(-4.97, 4.97, 6):
        k = p.place((x, 2.418, 2.971))
        k.rod((0.0, 0.0, 0.198), (0.0, 0.0, -0.206), 0.023, "gun")
        k.pot((0.0, 0.0, -0.201), [(-0.09, 0.146), (-0.028, 0.114), (0.039, 0.057)], "gun", n=14)
        k.disc((0.0, 0.0, -0.309), 0.112, 0.062, "peep", n=12)


def shutters(p, c):
    """Sunbreak fins held open either side of a window or clinic light."""
    for s in BOTH:
        k = p.place((s * 1.488, 0.0, 0.0))
        k.tile((0.0, 0.306, 1.946), (0.243, 0.272, 2.794), "gun", 0.063, 0.027)
        box(c, (1.346 * s, 0.392, 1.946), (0.504, 0.592, 2.678))
        pipe(k, (0.0, 0.424, 0.41), (0.0, 0.424, 3.332), 0.06, "brass", bands=(0.11, 0.81), n=10)
        for j in range(9):
            v = 0.753 + j * 0.264
            k.place((-0.128 * s, 0.535, v), roll=-26.0, yaw=-12.0 * s).tile(
                (0.0, 0.0, 0.0), (0.516, 0.288, 0.104), "lagoon" if not j % 3 else "ivory", 0.033, 0.016, 1
            )
        for h in (0.588, 3.114):
            k.tile((-0.097 * s, 0.368, h), (0.627, 0.549, 0.112), "ridge", 0.051, 0.023, 1)
    p.tile((0.0, 0.277, 3.261), (3.531, 0.435, 0.208), "ivory", 0.054, 0.018)
    p.tile((0.0, 0.429, 3.168), (2.22, 0.23, 0.157), "lagoon", 0.041, 0.016)
    box(p, (0.0, 0.446, 3.078), (1.284, 0.109, 0.029), "peep")


def _rosette(p, rng, h, s, count, large=False):
    """Raised leaves have a midrib, twist and droop. The tip stays finite for clean normals."""
    for j in range(count):
        a = 137.507 * j + rng.uniform(-16.0, 16.0)
        t = (j + 0.33) / count
        reach = (0.23 + 0.81 * t**0.8) * h * rng.uniform(0.8, 1.05)
        length = h * rng.uniform(0.79, 1.166)
        # Spread along the well, never out into the foot lane.
        q = p.place(axes=np.diag(s) @ turn(a))
        u = np.linspace(-1.0, 1.0, 5)[None, :]
        v = np.linspace(0.0, 1.0, 10 if large else 8)[:, None]
        k0 = rng.uniform(0.12, 0.38)
        mid = rng.uniform(-0.067, 0.137)
        radius = h * rng.uniform(0.083, 0.147)
        width = radius * (np.sin(v * pi) ** 0.79 + 0.042)
        x = reach * (0.29 * v + 0.71 * v**1.61)
        y = h * mid * np.sin(pi * v)
        z = length * (v - 1.189 * t**1.7 * v**3)
        section = point(
            x - 0.014 * width * u * u,
            y + u * width,
            z + width * (u * u * k0 + u * (0.23 - 0.81 * v) + 0.077 * np.sin(7.63 * v * pi)),
        )
        strip(q, section, "leaf", max(0.0021, h * 0.0041))
        q.tube(section[:6, 2] + [0.0, 0.0, h * 0.004], np.linspace(0.010, 0.0036, 6) * h, "olive", n=5)
    if large:
        for t in (-0.8, 0.48):
            x = h * 0.15 * t
            q = p.place((x, 0.0, 0.0), pitch=13.0 * t)
            q.rod((0.0, 0.0, 0.027), (0.0, 0.0, h * 0.794), h * 0.012, "olive", n=6)
            for j in range(4):
                k = q.place((0.0, 0.0, h * (0.65 + 0.043 * j)), yaw=j * 134.0)
                k.brace(
                    (0.0, 0.0, 0.0), (h * 0.068, 0.0, h * 0.086), h * 0.042, h * 0.024, "orange", bevel=0.004
                )


def garden(p, c, large):
    box(c, (0.0, 0.0, 0.327), (2.065, 0.896, 0.661))
    p.tile((0.0, 0.0, 0.119), (1.954, 0.739, 0.252), "gun", 0.314, 0.051)
    p.tile((0.0, 0.0, 0.389), (2.063, 0.882, 0.355), "ivory", 0.391, 0.062)
    p.tile((0.0, 0.0, 0.538), (2.077, 0.901, 0.104), "lagoon", 0.354, 0.029)
    p.tile((0.0, 0.0, 0.611), (2.043, 0.886, 0.079), "brass", 0.401, 0.024)
    p.tile((0.0, 0.0, 0.642), (1.89, 0.757, 0.055), "rubber", 0.329, 0.016)
    for s in BOTH:
        q = p.front(0.0, s * 0.418, 0.369)
        if s < 0:
            q = q.place(roll=180.0)
        lip(q, (0.0, 0.0, 0.035), (1.091, 0.157, 0.043), "gun", "brass", 0.032)
        for j in range(3):
            box(q, (-0.265 + 0.264 * j, 0.0, 0.066), (0.201, 0.064, 0.018), "lagoon")
    rng = np.random.default_rng(351 if large else 663)
    for i, x in enumerate((-0.551, 0.01, 0.58)):
        height = (0.497, 1.127, 0.681)[i] if large else (0.916, 0.576, 0.613)[i]
        _rosette(
            p.place((x, 0.07 * (1 - i), 0.644)),
            rng,
            height,
            (0.686, 0.453, 1.0),
            9 if i != 1 else 13,
            height > 0.85,
        )


def basin(p, c):
    """A cast intake surrounding the old raised monument. No solid lip crosses the paving."""
    for r, w, coat in (
        (3.367, 0.417, "gun"),
        (3.431, 0.044, "brass"),
        (3.59, 0.107, "lagoon"),
        (3.769, 0.072, "ridge"),
    ):
        flange(p, (0.0, 0.0, 0.008), r, w, 0.017, coat, n=40)
    for j in range(32):
        q = p.place(yaw=11.25 * j)
        q.place((3.16, 0.0, 0.023), yaw=14.0).tile(
            (0.0, 0.0, 0.0), (0.282, 0.477, 0.018), "ridge" if j % 8 else "brass", 0.044, 0.006, 1
        )
        for u in (-0.126, 0.0, 0.126):
            box(q, (3.15, u, 0.033), (0.159, 0.067, 0.012), "gun")
    for a in (0.0, 90.0, 180.0, 270.0):
        k = p.place(yaw=a)
        flange(k, (0.0, 0.0, 0.006), 6.369, 0.046, 0.015, "brass", n=15, a=-29.0, b=29.0)
        for r in (6.044, 6.241):
            flange(k, (0.0, 0.0, 0.004), r, 0.074, 0.012, "lagoon", n=10, a=-24.0, b=24.0)


def conduit(p, points, width=0.35, coat="lagoon"):
    """Rounded sidewalls and transverse drain bars following a planar centreline."""
    q = np.array(points)
    q[:, 2] = 0.006
    d = unit(np.gradient(q, axis=0))
    n = np.cross([0.0, 0.0, 1.0], d)
    shell(p, (q - width * 0.5 * n, q + width * 0.5 * n), 0.013, "gun")
    for s in BOTH:
        track = q + width * 0.5 * s * n
        shell(p, (track + 0.021 * n, track - 0.021 * n), 0.016, "brass")
        trim = q + (width * 0.5 + 0.069) * s * n
        shell(p, (trim + 0.027 * n, trim - 0.027 * n), 0.011, coat)
    for loc, tangent in zip(q[1::2], n[1::2]):
        a = tangent * (width * 0.5 - 0.034)
        p.brace(loc - a + [0.0, 0.0, 0.009], loc + a + [0.0, 0.0, 0.009], 0.077, 0.012, "ridge", bevel=0.0)


def tributary(p, c):
    # Drain into a charcoal silt trap under a collector, through two curved cuts.
    q = path((1.53, -3.687, 0.0), (4.36, -6.69, 0.0), (3.741, -12.552, 0.0), (5.0, -16.221, 0.0), n=45)
    conduit(p, q, 0.318)
    q2 = path((-1.53, -3.687, 0.0), (-4.36, -6.69, 0.0), (-3.741, -12.552, 0.0), (-5.0, -16.221, 0.0), n=45)
    conduit(p, q2, 0.318)
    for s in BOTH:
        k = p.place((s * 5.0, -15.89, 0.0))
        lip(k, (0.0, 0.0, 0.018), (0.821, 0.623, 0.021), "gun", "brass", 0.079)
        for j in range(6):
            box(k, (-0.276 + j * 0.109, 0.0, 0.03), (0.046, 0.479, 0.017), "ridge")


def promenade(p, c):
    # A shallow stream of ceramic inlay, not a painted traffic lane.
    path0 = path((-15.439, 0.0, 0.0), (-11.0, 0.04, 0.0), (-6.413, -1.011, 0.0), (-0.416, -0.941, 0.0), n=39)
    conduit(p, path0, 0.363)
    tail = path((0.416, -0.941, 0.0), (4.613, -0.941, 0.0), (11.754, -0.012, 0.0), (15.439, 0.0, 0.0), n=39)
    conduit(p, tail, 0.363)
    k = p.place((0.0, -0.932, 0.0))
    k.disc((0.0, 0.0, 0.004), 0.543, 0.013, "gun", n=24, b=0.001)
    flange(k, (0.0, 0.0, 0.013), 0.486, 0.061, 0.017, "brass", n=20)
    flange(k, (0.0, 0.0, 0.018), 0.36, 0.161, 0.018, "lagoon", n=20)
    for j in range(10):
        box(k.place(yaw=j * 36.0), (0.273, 0.0, 0.027), (0.239, 0.089, 0.016), "ridge")
    for end in (-15.62, 15.62):
        q = p.place((end, 0.0, 0.0))
        lip(q, (0.0, 0.0, 0.009), (0.407, 0.724, 0.017), "gun", "ridge", 0.054)
        for s in (-0.138, 0.0, 0.138):
            box(q, (s, 0.0, 0.021), (0.055, 0.573, 0.012), "brass")


def flash(p, c):
    """Clip-on vessel insulation beneath the bare condenser caps."""
    for h in (3.996, 6.307):
        flange(p, (0.0, 0.0, h), 2.758, 0.516, 0.221, "gun", n=24)
    for i in range(6):
        k = p.place(yaw=i * 60.0)
        plate = np.stack(
            [
                arc(r, h, -24, 24, 7)
                for r, h in ((2.527, 4.01), (2.763, 4.457), (2.763, 5.719), (2.527, 6.398))
            ]
        )
        strip(k, plate, "lagoon" if i in (2, 5) else "ivory", 0.106, trim="gun")
        pipe(k, (2.104, 1.213, 4.059), (2.104, 1.213, 6.652), 0.073, "brass", bands=(0.24, 0.74), n=8)
        for j in (0.0, -0.151, 0.151):
            box(k, (2.814, 0.0, 5.318 + j), (0.042, 1.371, 0.063), "ridge")
    p.pot((0.0, 0.0, 0.0), [(9.084, 0.707), (9.34, 0.974), (9.711, 0.704), (9.86, 0.429)], "ivory")
    p.disc((0.0, 0.0, 9.406), 0.931, 0.18, "brass", n=20)
    pipe(p, (0.0, 0.0, 9.611), (0.0, 0.0, 11.824), 0.359, "lagoon", bands=(0.19, 0.73))


def reservoir(p, c):
    """Carry the condenser loop over the works patrol to a real cross-header."""
    # Bridge to containment vessel. The saddles sit on the existing conduit crossing.
    a, b = np.array([0.0, 0.0, 13.918]), np.array([-8.0, 28.0, 12.072])
    off = np.array([0.65, 0.186, 0.0])
    pipe(p, a, b, 0.518, "ivory", bands=(0.043, 0.329, 0.76, 0.94), trim="lagoon", n=16)
    box_between(c, a, b, 1.81, 1.044)
    for s in BOTH:
        pipe(p, a + off * s, b + off * s, 0.161, "brass", bands=(0.173, 0.499, 0.671, 0.87))
        q = a + off * s - [0.0, 0.0, 0.66]
        v = b + off * s - [0.0, 0.0, 0.66]
        p.brace(q, v, 0.173, 0.25, "gun", bevel=0.019)
        for j in range(16):
            u = q + (v - q) * j / 16
            p.brace(u, u + (v - q) / 16 + [0.0, 0.0, 0.692], 0.123, 0.136, "ridge", bevel=0.0)
    for t in (0.12, 0.29, 0.5, 0.713, 0.898):
        mid = (1 - t) * a + t * b
        k = p.place(mid, yaw=15.945)
        lip(k, (0.0, 0.0, -0.17), (1.881, 0.347, 1.393), "gun", "brass", 0.076)
    mid = (a + b) * 0.5
    p.pot(
        (-4.0, 14.0, 0.0),
        [(5.693, 1.135), (6.479, 1.197), (6.924, 0.67), (10.978, 0.443), (12.32, 0.713)],
        ["gun", "lagoon", "ivory", "gun"],
        n=14,
    )
    box(c, (-4.0, 14.0, 9.16), (1.0, 1.0, 6.29))
    for s in BOTH:
        p.brace(
            (-4.0, 14.0, 9.993),
            mid + s * (b - a) * 0.152 - [0.0, 0.0, 0.632],
            0.271,
            0.265,
            "gun",
            bevel=0.028,
        )
    # The second leg bends over the tank farm. Silver return runs below the insulated feed.
    p.pot(
        (-8.0, 28.0, 0.0),
        [(8.91, 0.616), (9.369, 1.043), (10.31, 0.684), (11.41, 0.573), (12.153, 0.727)],
        ["gun", "lagoon", "ivory", "gun"],
        n=16,
    )
    for z, r, col in ((11.818, 0.38, "ivory"), (11.24, 0.136, "brass")):
        pipe(p, (-8.0, 28.0, z), (-5.0, 44.0, z), r, col, bands=(0.14, 0.49, 0.86))
        pipe(p, (-14.0, 44.0, z), (13.0, 44.0, z), r, col, bands=(0.143, 0.244, 0.443, 0.54, 0.781, 0.911))
        pipe(p, (-14.0, 44.0, z), (-14.0, 53.0, z), r, col, bands=(0.24, 0.73))
    for x in (-14.0, -5.0, 4.0, 13.0):
        p.disc((x, 44.0, 11.773), 0.664, 0.589, "gun", n=16, b=0.089)
        p.disc((x, 44.0, 12.131), 0.53, 0.163, "brass", n=16)
    p.disc((-14.0, 53.0, 11.773), 0.591, 0.552, "gun", n=16, b=0.081)
    for x in (-9.5, -0.5, 8.5):
        lip(p, (x, 44.0, 11.451), (0.273, 0.97, 1.289), "gun", "lagoon", 0.063)


def prism(p, c):
    """Plant-service kiosk roof. The existing till, bench and opening stay clear."""
    p.tile((0.0, -0.014, 2.727), (3.282, 1.897, 0.163), "gun", 0.186, 0.044)
    box(c, (0.0, -0.047, 3.008), (3.203, 1.946, 0.63))
    for s in BOTH:
        q = p.place((s * 1.331, 0.0, 0.0))
        q.tile((0.0, -0.763, 2.993), (0.182, 0.322, 0.717), "lagoon", 0.062, 0.02)
        q.brace((0.0, -0.803, 3.26), (0.0, 1.531, 2.865), 0.123, 0.176, "gun", bevel=0.014)
        q.rod((0.0, -0.771, 3.343), (0.0, 1.638, 2.987), 0.048, "brass")
    for i, u in enumerate(np.linspace(-1.443, 1.443, 9)):
        k = p.place((u, 0.0, 0.0))
        v = np.linspace(0.0, 1.0, 11)[:, None]
        d = np.linspace(-1.0, 1.0, 5)[None, :]
        panel = point(
            0.179 * d, -0.841 + v * 2.563, 3.301 - 0.359 * v + 0.056 * (1 - d * d) + 0.121 * np.sin(pi * v)
        )
        strip(k, panel, "lagoon" if i % 3 else "ivory", 0.061, trim="brass")
        k.tube(panel[:, 0], 0.028, "gun", n=7)
    lip(p, (0.0, 1.694, 2.872), (3.389, 0.183, 0.228), "gun", "brass", 0.074)
    lip(p, (0.0, 1.719, 2.773), (2.711, 0.129, 0.138), "lagoon", "gun", 0.029)
    box(p, (0.0, 1.71, 2.698), (1.401, 0.072, 0.021), "peep")
    # Folded shutter on the closed rear, above the counter.
    for j in range(6):
        p.place((0.0, -1.029, 1.114 + 0.209 * j), roll=36.0).tile(
            (0.0, 0.0, 0.0), (2.641, 0.103, 0.186), "ivory" if j < 4 else "lagoon", 0.021, 0.011, 1
        )
    for s in BOTH:
        lip(p, (s * 1.286, -0.939, 1.69), (0.124, 0.269, 2.034), "gun", "brass", 0.037)
    box(c, (0.0, -1.013, 1.638), (2.692, 0.182, 1.242))


def eaves(p, c):
    """An opening shade carried from the rim of two bays."""
    for x in (-3.484, -0.091, 3.484):
        k = p.place((x, 0.0, 0.0))
        k.tile((0.0, 0.141, 3.739), (0.283, 0.574, 0.757), "gun", 0.088, 0.027)
        k.brace((0.0, 0.326, 3.413), (0.0, 2.187, 4.246), 0.207, 0.233, "lagoon", bevel=0.037)
        k.tube(
            path((0.0, -0.21, 3.797), (0.0, 0.413, 4.163), (0.0, 1.711, 4.513), (0.0, 2.34, 4.336)),
            0.064,
            "brass",
            n=10,
        )
        boss(k.place((0.125, 0.411, 3.65), pitch=90.0), (0.0, 0.0, 0.0), 0.149, "ivory", bolts=5)
    box_between(c, (0.0, 0.064, 3.85), (0.0, 2.144, 4.394), 7.362, 0.386)
    for j in range(15):
        x = -3.427 + 0.4895 * j
        k = p.place((x, 0.0, 0.0))
        v = np.linspace(0.0, 1.0, 9)[:, None]
        t = np.linspace(-1.0, 1.0, 4)[None, :]
        sheet = point(
            0.226 * t,
            0.25 + v * (2.067 - 0.251 * (x / 3.5) ** 2),
            3.968 + 0.483 * v + 0.164 * np.sin(pi * v) + 0.063 * t,
        )
        strip(k, sheet, "ivory" if j not in (1, 5, 6, 11, 12) else "lagoon", 0.073, trim="gun")
        k.tube(sheet[:, 0], 0.033, "brass", n=6)
    q = np.linspace(-3.617, 3.617, 22)
    line = point(q, 2.317 - 0.251 * (q / 3.5) ** 2, 4.438)
    p.tube(line, 0.092, "lagoon", n=10)
    for z in (3.525, 3.286):
        pipe(p, (-3.543, 0.471, z), (3.541, 0.471, z), 0.073, "brass", bands=(0.161, 0.447, 0.807), n=10)


def bulrush(p, c):
    rng = np.random.default_rng(16219)
    for i, x in enumerate((-2.086, -1.12, 0.691, 2.327)):
        h = (0.71, 0.437, 0.631, 0.981)[i]
        _rosette(p.place((x, 1.661 if i == 1 else 1.947, -0.024)), rng, h, (0.837, 0.91, 1.0), 8)


def vane(p, c):
    """Rain vane around an existing lamp. The mast, lens and electrical connection stay."""
    cap = p.place((0.0, 0.208, 2.477), roll=-4.71)
    pipe(
        cap, (0.0, 0.0, 0.021), (0.0, 0.0, 3.208), 0.099, "brass", bands=(0.07, 0.282, 0.77), trim="gun", n=10
    )
    cap.pot(
        (0.0, 0.0, 0.0),
        [(0.0, 0.109), (0.134, 0.149), (0.272, 0.162), (0.359, 0.127), (0.393, 0.119)],
        ["brass", "lagoon", "ivory", "gun"],
        n=10,
    )
    # Clamp the sleeve to the rear rib of the existing, bent stanchion.
    for z in (0.22, 2.61):
        cap.tile((0.0, -0.102, z), (0.204, 0.403, 0.128), "gun", 0.057, 0.017)
        bolt(cap, (0.0, -0.207, z + 0.076), 0.049, "brass")
    # The blade wraps to the rear so rain falls outside the lamp's aperture.
    q = p.place((0.0, 0.486, 5.791))
    u = np.linspace(-1.0, 1.0, 9)[None, :]
    v = np.linspace(0.0, 1.0, 15)[:, None]
    blade = point(
        (0.151 + 0.314 * np.sin(pi * v) ** 0.737) * u,
        -0.492 + 1.737 * v - 0.082 * u * u,
        -0.333 + 0.714 * v + 0.344 * np.sin(pi * v) - 0.131 * u * u,
    )
    strip(q, blade, "lagoon", 0.059, trim="brass")
    for j in (0, 4, -1):
        q.tube(blade[:, j] + [0.0, 0.0, 0.037], 0.041 if j == 4 else 0.031, "ivory", n=7)
    q.place((0.0, -0.228, -0.117), roll=34.0).tile(
        (0.0, 0.0, 0.0), (0.467, 0.321, 0.379), "gun", 0.103, 0.047
    )
    for side in BOTH:
        k = q.place((side * 0.158, 0.0, 0.001))
        k.tube(
            path(
                (0.0, 0.415, 0.554),
                (side * 0.071, 0.967, 0.446),
                (0.0, 1.06, 0.278),
                (0.0, 0.929, 0.079),
                n=10,
            ),
            0.038,
            "brass",
            n=8,
        )
        q.brace((0.0, -0.087, -1.33), (0.307 * side, 0.087, 0.176), 0.071, 0.079, "ivory", bevel=0.011)
        bolt(k, (0.081 * side, 0.107, 0.217), 0.061, "brass")
        q.brace((0.0, 0.0, -0.03), (side * 0.249, 0.171, 0.297), 0.062, 0.073, "gun", bevel=0.009)
    q.tube(
        path((0.0, -0.118, -1.656), (0.0, -0.498, -1.37), (0.0, -0.572, -0.698), (0.0, -0.472, -0.282)),
        0.057,
        "lagoon",
        n=9,
    )
    # End the return in a real ferrule.
    q.disc((0.0, -0.488, -0.309), 0.116, 0.187, "brass", n=10, b=0.015)


def sump(p, c):
    """Tangential intake elbows swept into a flush, removable leaf strainer."""
    # A pair of turbulence channels from the promenade terminate at an
    # unpainted brass ring. Four stepped, perforated sectors fill the bowl.
    for angle in (0.0, 180.0):
        k = p.place(yaw=angle)
        centre = path(
            (0.331, -2.495, 0.0), (-0.209, -1.981, 0.0), (-1.194, -1.899, 0.0), (-1.359, -1.126, 0.0), n=24
        )
        conduit(k, centre, 0.213)
        for j in range(3):
            t = np.linspace(-0.979, 0.986, 12)[None, :]
            r = 1.917 + j * 0.161
            # Laminated blades turn into the intakes, following the traced spiral.
            a = (0.154 + j * 0.111) + (0.559 - j * 0.081) * t
            q = point(r * np.cos(a), r * np.sin(a), 0.009 + 0 * a)[0]
            u = point((r + 0.113) * np.cos(a), (r + 0.113) * np.sin(a), 0.009 + 0 * a)[0]
            shell(k, (q, u), 0.012, "lagoon" if j == 0 else "brass" if j == 1 else "ivory")
    p.disc((0.0, 0.0, 0.006), 1.777, 0.016, "gun", n=48, b=0.002)
    flange(p, (0.0, 0.0, 0.016), 1.763, 0.079, 0.012, "brass", n=48)
    flange(p, (0.0, 0.0, 0.018), 1.519, 0.172, 0.014, "lagoon", n=48)
    flange(p, (0.0, 0.0, 0.018), 1.308, 0.061, 0.012, "brass", n=48)
    flange(p, (0.0, 0.0, 0.018), 0.631, 0.077, 0.012, "ridge", n=32)
    p.disc((0.0, 0.0, 0.019), 0.478, 0.011, "ridge", n=24, b=0.002)
    p.disc((0.0, 0.0, 0.027), 0.288, 0.012, "brass", n=12, b=0.002)
    for i in range(24):
        k = p.place(yaw=15.0 * i)
        k.brace((0.602, -0.091, 0.024), (1.247, 0.111, 0.024), 0.126, 0.014, "ridge", bevel=0.0)
        box(k, (1.608, 0.0, 0.021), (0.137, 0.103, 0.011), "ridge")
        if not i % 3:
            box(k, (1.427, 0.012, 0.028), (0.128, 0.051, 0.009), "ivory")
            bolt(k, (0.398, 0.0, 0.029), 0.026, "gun")


def gutter(p, c):
    """Join one promenade end to a curved row of small covers around the central square."""
    # This module lives just beyond the formal planter beds. Resolve each
    # branch into the outer ring, without painting over the seated area.
    for s in BOTH:
        q = path(
            (-13.23, s * 2.713, 0.0),
            (-10.709, s * 2.713, 0.0),
            (-10.193, s * 4.258, 0.0),
            (-5.283, s * 4.258, 0.0),
            n=37,
        )
        conduit(p, q, 0.27)
        end = p.place((-5.252, s * 4.257, 0.0))
        lip(end, (0.0, 0.0, 0.018), (0.508, 0.737, 0.022), "gun", "brass", 0.076)
        for x in (-0.14, 0.0, 0.14):
            box(end, (x, 0.0, 0.029), (0.057, 0.593, 0.015), "lagoon")
        # Resolve the small elliptical turn into the paver rather than a dark straight line.
        flange(
            p,
            (0.0, 0.0, 0.006),
            6.984,
            0.111,
            0.016,
            "lagoon",
            n=13,
            a=103.0 if s > 0 else 210.0,
            b=150.0 if s > 0 else 257.0,
        )


def place(site):
    for x, y, z, a in site.rows("light_pylon"):
        site.put("vane", (x, y, z), a, vane)
    site.put("sump", (1.824, 0.0, 0.06), 0.0, sump)
    site.put("sump", (81.42, 0.0, 0.06), 180.0, sump)
    site.put("gutter", (44.0, 0.0, 0.06), 0.0, gutter)
    for i, (x, y, z, a) in enumerate(site.rows("refinery_core")):
        site.put("vortex" if i == 0 else "still", (x, y, z), i * 180.0, infill, i == 0)
    site.put("catwalk", (114.0, -14.0, 0.06), 0.0, span)
    for i, (x, y, z, a) in enumerate(site.exchange("planter")):
        if abs(y) > 12.0:
            site.put("spring", (x, y, z), a, spring)
        else:
            site.put("garden" if i % 2 else "lily", (x, y, z), a, garden, bool(i % 2))
    for a in (0.0, 180.0):
        site.put("trade" if a else "lee", (44.0, 0.0, 0.06), a, collector, a == 0)
        site.put("tributary", (44.0, 0.0, 0.06), a, tributary)
    site.put("basin", (44.0, 0.0, 0.06), 0.0, basin)
    for f, r, a in ((15.0, -2.713, 0.0), (15.0, 2.713, 180.0), (68.0, -2.713, 0.0), (68.0, 2.713, 180.0)):
        site.put("promenade", (f, r, 0.06), a, promenade)
    for x, y, z, a in site.exchange("hab_canopy") + site.exchange("plaza_canopy"):
        if y == -20.0:
            if x == 42.0:
                site.put("arcade", (x, y, z), a, arcade)
        elif x != 66.0:
            site.put("gull", (x, y, z), a, gull)
    for x, y, z, a in site.rows("plaza_wall_door"):
        if x < 85.0:
            site.put("drip", (x, y, z), a, drip)
    for x, y, z, a in site.rows("plaza_wall_glazed") + site.rows("plaza_wall_slits"):
        if (x, y, z) in (
            (6.0, -8.0, 0.06),
            (38.0, 20.0, 0.06),
            (42.0, 20.0, 0.06),
            (50.0, 20.0, 0.06),
            (46.0, 20.0, 3.66),
            (50.0, 20.0, 3.66),
            (10.0, 12.0, 3.66),
        ):
            site.put("shutters", (x, y, z), a, shutters)
    site.put("reservoir", (114.0, -14.0, 0.06), 0.0, reservoir)
    for x, y, z, a in site.rows("cryo_tank"):
        site.put("flash", (x, y, z), a, flash)
    for x, y, z, a in site.rows("kiosk"):
        site.put("prism", (x, y, z), a, prism)
    for x, y, z, a in ((12.0, 8.0, 0.06, 180.0), (60.0, -8.0, 0.06, 0.0), (76.0, 8.0, 0.06, 180.0)):
        site.put("eaves", (x, y, z), a, eaves)
    for j, (x, y, z, a) in enumerate(placements(site)):
        if j % 5 != 3:
            site.put("tidefoot", (x, y, z), a, foundation, "estuary")
            if x < 80.0 and j % 3:
                site.put("bulrush", (x, y, z), a, bulrush)
