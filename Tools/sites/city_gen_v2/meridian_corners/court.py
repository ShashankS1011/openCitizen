"""Cut the public walk, façade walls and ceiling into the same corner slab."""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import point
from ..meridian_beacons.atelier import ledge
from ..meridian_frontage.joinery import fit, lamp_colour
from .corner import cut, plan, public


def turn(g, theta):
    """Radius measured from the exposed corner to the brass inlay centre."""
    phase = {"optician": 0.0, "sailhouse": 0.173, "tea": 0.127, "observatory": -0.089}[g.family]
    return g.a + phase * np.sin(4.0 * theta)


def paving(p, g, c):
    """A turn of the inlay leads from one real street to the next.

    Each course shares an edge with its neighbours. There is no decal,
    netted plane or duplicate coplanar material under the brass line.
    """
    a = g.a
    if p.collision:
        p.block((0.0, 0.0, -0.36), (g.width, g.width, 0.8), c.floor)
        return
    p.block((0.0, 0.0, -0.381), (g.width, g.width, 0.758), "pave")
    theta = np.linspace(0.0, 0.5 * pi, 41 if g.small else 57)
    u, v = -np.sin(theta), np.cos(theta)
    outer = g.width / np.maximum(-u, v)

    def arc(r):
        return point(a + u * r, -a + v * r, 0.04)

    middle = turn(g, theta)
    width = 0.644 if g.small else 0.861
    rim = 0.662 * a
    left = middle - width
    right = middle + width
    start = 0.408
    courses = [
        (start, c.shoe),
        (0.508, c.pin),
        (rim - 0.026, c.body),
        (rim + 0.023, c.shoe),
        (left - 0.153, c.floor),
        (left - 0.087, c.shoe),
        (left - 0.041, c.pin),
        (left, c.lining),
        (left + 0.11, c.body),
        (right - 0.106, c.floor),
        (right, c.body),
        (right + 0.045, c.lining),
        (right + 0.074, c.pin),
        (right + 0.176, c.shoe),
        (outer - 0.339, c.floor),
        (outer - 0.201, c.shoe),
        (outer - 0.176, c.pin),
        (outer, "slate"),
    ]
    section = np.vstack([[a, -a], arc(start)[:, :2]])
    p.polygon(section, -0.018, 0.04, c.shoe)
    last = start
    for r, mat in courses[1:]:
        if not np.all(np.asarray(r) - last > 0.004):
            raise ValueError(f"Overlapping floor courses on {g.family}")
        face = np.stack([arc(last), arc(r)], axis=1)
        p.ribbon(face, face - [0.0, 0.0, 0.064], mat)
        last = r


def backing(p, g, c):
    wall = g.landing - 0.253
    inner = g.a - 0.247
    for i, r in enumerate(public(p, g)):
        # Keep the back unpierced. The exposed steel flutes also give a
        # readable elevation when the neighbouring roof is lower.
        r.block((0.0, 0.0, wall * 0.5), (g.width - 0.041, 0.196, wall), c.shoe)
        if p.collision:
            continue
        r.block((0.0, -0.089, wall * 0.5), (g.width - 0.303, 0.086, wall - 0.142), c.lining)
        r.block((0.0, -0.121, 0.188), (g.width - 0.357, 0.123, 0.348), c.body)
        r.block((0.0, -0.182, 0.222), (g.width - 0.408, 0.027, 0.048), c.pin)
        for y in (0.0, 0.118, 0.274):
            r.block((0.0, -0.147, wall - 0.289 - y), (g.width - 0.42, 0.104, 0.069), c.pin if y else c.heat)
        n = 7 if g.small else 11
        for j, x in enumerate(np.linspace(-inner + 0.121, inner - 0.121, n)):
            a = r.place((x, -0.111, wall * 0.5))
            a.tile((0.0, 0.0, 0.0), (0.094, 0.139, wall - 0.198), c.counter, 0.038, 0.009, 1)
            a.block((0.0, -0.069, 0.112), (0.037, 0.056, wall - 0.679), c.pin)
            if (j + i) % 3 == 0:
                a.tile((0.0, -0.033, 0.81), (0.188, 0.143, 0.496), c.body, 0.047, 0.019)
                a.block((0.0, -0.103, 0.82), (0.043, 0.031, 0.392), c.lamp)


def ceiling(p, g, c):
    floor = g.landing
    ring = plan(g.a - 0.251, cut(g) - 0.109, g.a - 0.241)
    a = p.place((0.0, 0.0, floor))
    if p.collision:
        ledge(a, ring, [(-0.502, -0.041), (-0.329, 0.181), (0.0, 0.132)], c.body)
        return
    ledge(
        a,
        ring,
        [
            (-0.516, -0.064),
            (-0.441, 0.074),
            (-0.389, 0.156),
            (-0.272, 0.184),
            (-0.221, 0.163),
            (-0.177, 0.118),
            (-0.126, 0.16),
            (-0.054, 0.184),
            (0.0, 0.139),
        ],
        [c.lining, c.shoe, c.body, c.pin, c.shoe, c.lamp, c.shoe, c.pin],
    )
    # Extend the exposed joists to the upper walls. Keep them above the
    # trim for every family. Their orientation follows trade and daylight.
    q = a.place(yaw=90 if g.family in ("sailhouse", "tea") else 0)
    count = 12 if g.small else 17
    for x in np.linspace(-g.a + 1.036, g.a - 1.036, count):
        e = g.width - 0.874
        q.tile((x, 0.0, -0.532), (0.071, e, 0.059), c.shoe, 0.019, 0.007, 1)
        if g.family == "tea":
            q.block((x, 0.0, -0.561), (0.029, e - 0.165, 0.023), c.pin)
    for light in g.lights():
        w, h = light["width_m"], light["height_m"]
        q = p.place(light["point"], yaw=90.0 if light["axis"][1] else 0.0)
        q.tile((0.0, 0.0, 0.143), (w + 0.341, h + 0.221, 0.128), c.shoe, 0.147, 0.016, 3)
        q.tile((0.0, 0.0, 0.112), (w + 0.228, h + 0.117, 0.116), c.pin, 0.138, 0.021, 3)
        q.tile((0.0, 0.0, 0.058), (w, h, 0.062), lamp_colour(light["colour"]), 0.08, 0.017, 3)
        for s in (-1.0, 1.0):
            q.block((s * (w * 0.5 + 0.079), 0.0, 0.063), (0.067, 0.129, 0.072), c.heat)
            for t in (-1.0, 1.0):
                q.disc((s * (w * 0.5 + 0.042), 0.089 * t, 0.051), 0.027, 0.044, c.lining, n=6, b=0.0)


def benchseat(p, g, c):
    # Independent bench against the returning inside wall. A pair of
    # short feet gives this low seat grounded contact on the inlay.
    xs, ys = seating(g)
    span = xs[-1] - xs[0] + 0.884
    a = p.place((0.5 * (xs[0] + xs[-1]), ys, 0.0))
    if p.collision:
        a.block((0.0, 0.0, 0.257), (span, 0.658, 0.462), c.shoe)
        a.block((0.0, 0.331, 0.734), (span, 0.138, 0.608), c.body)
        return
    for i, x in enumerate(xs):
        q = p.place((x, ys, 0.0))
        q.tile((0.0, 0.0, 0.216), (0.574, 0.464, 0.376), c.shoe, 0.106, 0.037)
        q.tile((0.0, 0.0, 0.109), (0.673, 0.553, 0.158), c.pin, 0.139, 0.032)
        q.tile((0.0, 0.0, 0.345), (0.661, 0.571, 0.097), c.lining, 0.111, 0.017)
        q.tile((0.0, 0.0, 0.409), (0.759, 0.683, 0.158), c.counter, 0.121, 0.041, 3)
        q.block((0.0, -0.334, 0.374), (0.637, 0.036, 0.042), c.pin)
        b = q.place((0.0, 0.309, 0.712), roll=-9.0)
        b.front().tile((0.0, 0.0, 0.0), (0.779, 0.731, 0.198), c.shoe, 0.156, 0.036, 3)
        b.front().tile((0.0, 0.032, -0.075), (0.709, 0.599, 0.124), c.body, 0.123, 0.039, 3)
        b.block((0.0, -0.129, 0.069), (0.548, 0.029, 0.089), c.lining)
        for j in (-1.0, 1.0):
            fit(b, (0.248 * j, -0.136, 0.069), 0.029, c.pin)
    a.tile((0.0, 0.348, 0.428), (span, 0.168, 0.107), c.pin, 0.058, 0.023)
    a.rod((-0.488 * span, 0.384, 0.94), (0.488 * span, 0.384, 0.94), 0.049, c.pin)
    a.tile((0.0, -0.03, 0.294), (span, 0.489, 0.084), c.shoe, 0.081, 0.019, 2)
    for u in (-1.0, 1.0):
        x = u * (span * 0.5 - 0.014)
        a.tile((x, 0.0, 0.433), (0.117, 0.629, 0.38), c.shoe, 0.055, 0.018)
        a.tile((x, -0.032, 0.668), (0.132, 0.682, 0.143), c.body, 0.06, 0.029)
        a.block((x, -0.341, 0.708), (0.039, 0.073, 0.043), c.lamp)


def seating(g):
    return ((1.021, 1.826), 1.933) if g.small else ((0.927, 1.733, 2.539, 3.345), 3.661)


def seats(g):
    xs, y = seating(g)
    for x in xs:
        yield dict(
            point=[x, round(y - 0.092, 3), 0.488],
            facing=[0.0, -1.0, 0.0],
            approach=[x, round(y - 0.88, 3), 0.04],
        )


def build(p, g, c):
    paving(p, g, c)
    backing(p, g, c)
    ceiling(p, g, c)
    benchseat(p, g, c)
