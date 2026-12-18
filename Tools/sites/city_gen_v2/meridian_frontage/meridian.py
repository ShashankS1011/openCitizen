"""Public hydrography office with an inclined tide globe in the open air.

The taller bearing carries the bowed limb of an angular measuring instrument.
The two radial feet meet real castings on the roof of the walk-in gallery.
A slotted weather dome covers the chart library on its other side.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import frame, path, point
from ..meridian_beacons.atelier import hoop, ringwall
from .joinery import METALS, casing, fit, hose
from .lofts import room, shoulders

PIVOT = (1.494, 0.0, 12.414)


def sphere(p, r, c, *, height=1.0, small=False):
    """Turned globe in local XY. Two slanted, fully seated meridians."""
    n = 12 if p.collision else 20 if small else 30
    t = np.linspace(-1.523, 1.523, 9 if p.collision else 15)
    shell = list(zip(np.sin(t) * r * height, np.cos(t) * r))
    if p.collision:
        p.pot((0.0, 0.0, 0.0), shell, c.lining, n)
        return
    p.pot((0.0, 0.0, 0.0), shell, [c.accent if 3 <= i <= 10 else c.shoe for i in range(len(t) - 1)], n)
    for j in (3, 5, 7, 9, 11):
        radius = np.cos(t[j]) * r
        hoop(
            p,
            (0.0, 0.0, np.sin(t[j]) * r * height),
            radius,
            radius,
            0.021 * r,
            c.pin if j != 7 else c.lamp2,
            n,
            6,
        )
    for i in range(6):
        q = p.place(yaw=i * 30, roll=90.0)
        hoop(q, (0.0, 0.0, 0.0), r, r * height, 0.014 * r, c.lining if i % 2 else c.pin, n, 6)
    # A slanting tide line, with brass fixes at the spring tide stations.
    v = np.linspace(0.0, 2 * pi, 42, endpoint=False)
    phi = 0.277 * np.sin(v * 2 + 0.37) + 0.36 * np.cos(3 * v + 0.624)
    line = point(np.cos(v) * np.cos(phi), np.sin(v) * np.cos(phi), height * np.sin(phi)) * r
    p.tube(line, 0.026 * r, c.lamp, n=7, loop=True)
    for k in (1, 9, 24, 31, 37):
        q = p.place(line[k], axes=frame(line[k]))
        q.disc((0.0, 0.0, 0.0), 0.082 * r, 0.093 * r, c.pin, n=9, b=0.011 * r)


def bearing(a, c):
    """Open yoke and bearing with a broad, capped spindle across Y."""
    b = a.place(roll=90.0)
    b.disc((0.0, 0.0, 0.0), 0.687, 2.933, c.shoe, 16 if a.collision else 28, b=0.073)
    for s in (-1.0, 1.0):
        q = b.place((0.0, 0.0, s * 1.282), pitch=180 if s < 0 else 0.0)
        q.pot(
            (0.0, 0.0, 0.0),
            [
                (-0.241, 0.768),
                (-0.103, 0.886),
                (0.163, 0.887),
                (0.239, 0.714),
                (0.341, 0.504),
                (0.521, 0.398),
            ],
            c.shoe if a.collision else [c.pin, c.shoe, c.body, c.lining, c.pin],
            18,
        )
        if a.collision:
            continue
        hoop(q, (0.0, 0.0, 0.18), 0.827, 0.827, 0.046, c.lamp, n=24)
        q.disc((0.0, 0.0, 0.533), 0.319, 0.09, c.shoe, n=16)
        q.disc((0.0, 0.0, 0.573), 0.109, 0.118, c.lamp2, n=16)
        for i in range(12):
            fit(q.place(yaw=30 * i), (0.601, 0.0, 0.291), 0.077, c.pin, n=8, side=(0.0, 0.0, 1.0))
    a.tile((0.0, 0.0, 0.749), (0.891, 1.619, 0.371), c.shoe, 0.138, 0.0 if a.collision else 0.031, 2)
    a.pot(
        (0.0, 0.0, 0.835),
        [(0.0, 0.46, 0.778), (0.176, 0.437, 0.647), (0.301, 0.272, 0.418)],
        c.body if a.collision else [c.lamp, c.pin],
        12,
    )


def instrument(p, g, c):
    a = p.place(PIVOT)
    bearing(a, c)
    t = np.linspace(-0.219, 0.547, 17 if p.collision else 39)
    arc = point(7.54 * np.sin(t), 0.0, -7.54 * np.cos(t))
    casing(a, arc, 0.517, 3.298, c.shoe, 0.089, smooth=True)
    for x in (0.567, 4.526):
        # Cast load shoes carry the curved table and the trussed sides.
        h = 1.09 if x < 2 else 1.699
        q = p.place((x, 0.0, g.landing))
        q.tile((0.0, 0.0, 0.078), (1.3, 3.528, 0.323), c.shoe, 0.157, 0.0 if p.collision else 0.051, 2)
        for sign in (-1.0, 1.0):
            q.brace((-0.267, 0.871 * sign, 0.022), (0.16, 1.239 * sign, h), 0.449, 0.541, c.body, bevel=0.0)
            if not p.collision:
                q.brace(
                    (0.357, 1.237 * sign, 0.013),
                    (0.01, 1.18 * sign, 0.668 * h),
                    0.211,
                    0.218,
                    c.pin,
                    bevel=0.027,
                )
    for s in (-1.0, 1.0):
        b = a.place((0.0, s * 1.299, 0.0))
        for j in (1, -2):
            base = arc[j]
            # A curved pressure rib and a straight tie share the pin.
            bow = path(
                base,
                base * 0.68 + [0.186 * np.sign(base[0]), 0.137 * s, 0.0],
                base * 0.31 + [0.691 * np.sign(base[0]), -0.162 * s, 0.0],
                (0.0, 0.0, -0.056),
                n=9 if p.collision else 17,
            )
            b.oval_bar(bow, 0.263, 0.472, c.body, n=8)
            if p.collision:
                continue
            b.tube(bow + [0.0, 0.124 * s, 0.0], 0.077, c.pin, 7)
            b.tube(bow + [0.0, 0.172 * s, 0.0], 0.028, c.lamp2, 6)
            hose(b, base + [0.0, -0.273 * s, 0.091], (0.0, -0.273 * s, 0.0), 0.089, c.shoe, c.pin, 8)
            for k in (1, 5, 9, 14):
                q = b.place(bow[k], axes=frame(bow[min(k + 1, len(bow) - 1)] - bow[k - 1]))
                q.pot((0.0, 0.0, 0.0), [(-0.087, 0.291), (0.073, 0.283)], c.shoe, n=12)
    arm = a.place(pitch=-15.5)
    arm.rod((0.0, 0.0, -0.341), (0.0, 0.0, -7.604), 0.178, c.pin, n=9)
    globe = arm.place((0.0, 0.0, -4.104), roll=9.0, yaw=12.0)
    sphere(globe, 1.464, c, height=0.889)
    for z in (-2.637, -5.514):
        arm.disc((0.0, 0.0, z), 0.375, 0.397, c.shoe, n=14)
        if not p.collision:
            arm.disc((0.0, 0.0, z + 0.079), 0.392, 0.087, c.pin, 14)
            arm.disc((0.0, 0.0, z - 0.072), 0.386, 0.034, c.lamp2, 14)
    if p.collision:
        return
    for s in (-1.0, 1.0):
        b = a.place((0.0, 1.643 * s, 0.0))
        casing(b, arc, 0.273, 0.138, c.pin, 0.019, smooth=True)
        q = arc * 0.972
        b.tube(q, 0.054, c.body, n=7)
        b.tube(arc * 1.027, 0.045, c.lamp, n=7)
        for i, f in enumerate(t):
            d = b.place(arc[i] + [0.0, s * 0.062, 0.0], pitch=np.degrees(-f))
            d.block((0.0, 0.0, 0.0), (0.037, 0.056, 0.251 if i % 5 == 0 else 0.117), c.shoe)
    # Open outer frame accents the plane of the globe without filling
    # the sky triangle above it. Two cross-pins connect to the same shaft.
    q = arm.place((0.0, 0.0, -4.104), roll=90.0)
    ringwall(
        q,
        (0.0, 0.0, 0.0),
        [(1.552, -0.109), (1.711, -0.107), (1.744, 0.039), (1.656, 0.169), (1.553, 0.118)],
        [c.lining, c.pin, c.body, c.shoe, c.pin],
        n=38,
    )
    # A second brass wire tracks a slightly different orbit.
    a1 = globe.place(roll=28.0)
    hoop(a1, (0.0, 0.0, 0.0), 1.494, 1.481, 0.052, c.pin, n=32, lathe=6)


def cap(p, g, c):
    """Slotted weather shell. Full arch ribs bridge the centre slot."""
    a = p.place((-2.708, 0.176, g.roof))
    a.pot(
        (0.0, 0.0, 0.0),
        [(-0.071, 2.131, 1.406), (0.174, 2.423, 1.561), (0.341, 2.276, 1.493), (0.418, 2.129, 1.359)],
        c.shoe if p.collision else [c.pin, c.body, c.shoe],
        20,
    )
    for s in (-1.0, 1.0):
        v = np.linspace(0.0, pi, 13 if p.collision else 27)
        t = np.linspace(0.087, 1.0, 6 if p.collision else 11)[:, None]
        r = np.sqrt(1.0 - 0.674 * t * t)
        y = 1.266 * s * t
        outer = point(2.071 * r * np.cos(v), y, 0.29 + 1.881 * r * np.sin(v))
        inner = point(1.876 * r * np.cos(v), y, 0.262 + 1.726 * r * np.sin(v))
        a.ribbon(outer, inner, c.body if s > 0 else c.lining, c.shoe, c.pin, flip=s > 0)
        if p.collision:
            continue
        for j in (0, 3, 6, 10):
            a.tube(outer[j], 0.06, c.pin, n=7)
        for i in (1, 3, 5, 7, 9):
            a.tube(outer[:, i + 7], 0.038, c.shoe, n=6)
        # End lenses and a recessed tracing slit.
        d = a.place((0.0, 1.195 * s, 0.404), roll=90.0 if s < 0 else -90.0)
        d.pot(
            (0.0, 0.0, 0.0),
            [(-0.233, 1.271, 0.987), (0.074, 1.116, 0.93), (0.191, 0.818, 0.702), (0.244, 0.677, 0.593)],
            [c.shoe, c.pin, c.accent],
            16,
        )
        hoop(d, (0.0, 0.0, 0.221), 0.772, 0.634, 0.061, c.shoe, n=18)
        for k in (1, 2, 3):
            x = 2.0 - 0.427 * k
            height = 0.241 + 1.881 * np.sqrt(1.0 - 0.674 * (0.213 / 1.266) ** 2 - (x / 2.071) ** 2)
            a.rod((x, 0.784 * s, 0.329), (x, 0.213 * s, height), 0.076, c.shoe, n=8)
    a.brace((-1.543, 0.0, 0.267), (0.0, 0.0, 1.847), 0.561, 0.316, c.shoe, bevel=0.0)
    if not p.collision:
        a.rod((0.0, -1.312, 0.313), (0.0, 1.233, 0.313), 0.207, c.shoe, n=9)


def build(p, g):
    c = METALS[g.family]
    first, second, roof = g.levels
    a = p.place((-2.861, 0.034, 0.0), yaw=-1.618)
    room(a, g, shoulders(5.254, 3.117, (0.727, 0.813)), first, second, visor=True)
    b = p.place((-2.654, 0.103, 0.0), yaw=6.227)
    room(b, g, shoulders(4.946, 2.903, (0.671, 0.833)), second, roof, 1, visor=True)
    # A flared external spine rises from the ground pier to the frame
    # of the weather shell. The rear branch catches the offset deck.
    for s in (-1.0, 1.0):
        line = path(
            (-5.6, 1.883 * s, first - 0.641),
            (-5.886, 1.472 * s, first + 1.632),
            (-5.389, 1.776 * s, second + 0.181),
            (-4.975, 1.771 * s, roof - 0.267),
            (-3.815, 1.011 * s, roof + 0.724),
            n=12 if p.collision else 21,
        )
        p.tube(line, 0.183, c.shoe, n=8)
        if not p.collision:
            p.tube(line + [0.0, 0.133 * s, 0.0], 0.071, c.pin, n=7)
            p.tube(line + [0.039, 0.166 * s, 0.034], 0.027, c.lamp, n=7)
            for k in (3, 11, 14):
                p.brace(line[k], line[k] + [0.579, -0.497 * s, 0.011], 0.161, 0.168, c.lining, bevel=0.011)
    cap(p, g, c)
    instrument(p, g, c)
