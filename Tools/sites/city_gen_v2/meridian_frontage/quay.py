"""The continuous paving, columns, clear shop thresholds and interior frame.

The front walk and rear clerestory share a structural line. The projecting
upper floors, handrails and tympana stay within the outside edges of the
ground plate. All openings below the gallery are real cutouts.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import point
from ..meridian_beacons.atelier import hoop, ledge
from ..meridian_conservatory.casting import edge
from .catalog import PAVING, ROOT
from .flanks import shutter
from .joinery import METALS, fit, head, lamp_colour, portal_curve


def paving(p, g, c):
    if p.collision:
        p.block((0.0, 0.0, (PAVING + ROOT) * 0.5), (g.width, g.depth, PAVING - ROOT), c.floor)
        return
    # The inlaid paths and the broad ceramic fields share a single datum.
    # There is no extra top polygon under the inlay.
    p.block((0.0, 0.0, (ROOT + 0.008) * 0.5), (g.width, g.depth, 0.008 - ROOT), "pave")
    h = np.linspace(0.0, 1.0, 15)
    y = g.depth * (h - 0.5)
    w = 0.5 * g.span
    if g.width == 6:
        offset = w * (0.854 - 0.201 * np.sin(pi * h) ** 2)
    elif g.width == 8:
        offset = w * (0.83 + 0.152 * np.cos(2 * pi * h) - 0.129 * np.sin(pi * h))
    else:
        offset = w * (0.71 + 0.239 * np.cos(2 * pi * h + 0.294))
    for sign in (-1.0, 1.0):
        curves = (
            np.zeros_like(h),
            offset - 0.054,
            offset - 0.023,
            offset + 0.018,
            offset + 0.087,
            offset + 0.115,
            np.full_like(h, g.a - 0.214),
            np.full_like(h, g.a - 0.149),
            np.full_like(h, g.a),
        )
        coats = (c.floor, c.shoe, c.pin, c.lining, c.pin, c.floor, c.shoe, "slate")
        for left, right, coat in zip(curves[:-1], curves[1:], coats, strict=True):
            u = np.array([left, right]).T * sign
            if sign < 0:
                u = u[:, ::-1]
            face = point(u, y[:, None], PAVING)
            p.ribbon(face, face - [0.0, 0.0, 0.052], coat)


def landing(p, g, c):
    """Slab at the first level. The lamp lenses sit 27 mm above the
    corresponding rect emitters and have a rear casting into the slab."""
    ring = edge(g.width - 0.36, g.depth - 0.354, 0.282 if g.width < 12 else 0.566)
    a = p.place((0.0, 0.0, g.landing))
    if p.collision:
        ledge(a, ring, [(-0.384, 0.019), (-0.29, 0.142), (0.0, 0.115)], c.body)
        return
    ledge(
        a,
        ring,
        [
            (-0.399, -0.011),
            (-0.344, 0.044),
            (-0.299, 0.112),
            (-0.231, 0.119),
            (-0.198, 0.154),
            (-0.142, 0.154),
            (-0.117, 0.112),
            (-0.043, 0.076),
            (0.0, 0.018),
        ],
        [c.counter, c.shoe, c.lining, c.pin, c.body, c.pin, c.body, c.shoe],
    )
    # A pair of weather strips and a recessed duct on the underside.
    for sign in (-1.0, 1.0):
        for x, d, r, finish in ((0.0, 0.169, 0.039, c.pin), (0.116, 0.079, 0.023, c.shoe)):
            a.tile((0.0, sign * (g.b - 0.634 + x), -0.412), (g.width - 0.893, d, 0.084), finish, r, 0.011, 1)
        a.block((0.0, sign * (g.b - 0.634), -0.451), (g.width - 0.969, 0.037, 0.042), c.lamp2)
    for x in np.linspace(-g.a + 0.609, g.a - 0.609, {6: 9, 8: 11, 12: 15}[g.width]):
        a.tile((x, 0.0, -0.406), (0.067, g.depth - 0.821, 0.057), c.lining, 0.024, 0.007, 1)
    for spec in g.lights():
        x, y, z = spec["point"]
        w, h = spec["width_m"], spec["height_m"]
        root = p.place((x, y, z))
        for sign in (-1.0, 1.0):
            root.rod((sign * 0.363 * w, 0.0, 0.064), (sign * 0.363 * w, 0.0, 0.311), 0.043, c.pin, 8)
        root.tile((0.0, 0.0, 0.153), (w + 0.224, h + 0.229, 0.116), c.shoe, 0.111, 0.028, 3)
        root.tile((0.0, 0.0, 0.098), (w + 0.131, h + 0.138, 0.083), c.pin, 0.107, 0.019, 2)
        root.tile((0.0, 0.0, 0.049), (w, h, 0.044), lamp_colour(spec["colour"]), 0.054, 0.009, 3)
        for j in range(3):
            root.block((0.109 * (j - 1), -0.169, 0.149), (0.059, 0.048, 0.074), c.heat)


def pillar(p, g, c):
    """Round ceramic feet, offset timber knees or a faceted metal shoe."""
    k = g.landing - 0.317
    if g.width == 6:
        n = 12
        step = [
            (0.0, 0.248),
            (0.271, 0.244),
            (0.459, 0.188),
            (2.229, 0.159),
            (2.435, 0.219),
            (k - 0.256, 0.255),
            (k, 0.242),
        ]
    elif g.width == 8:
        n = 10
        step = [
            (0.0, 0.236),
            (0.368, 0.236),
            (0.627, 0.168),
            (2.249, 0.136),
            (2.452, 0.188),
            (k - 0.226, 0.231),
            (k, 0.247),
        ]
    else:
        n = 8
        step = [
            (0.0, 0.237),
            (0.237, 0.251),
            (0.57, 0.219),
            (2.26, 0.198),
            (2.81, 0.244),
            (k - 0.329, 0.223),
            (k, 0.246),
        ]
    p.pot(
        (0.0, 0.0, 0.0),
        step,
        c.shoe if p.collision else [c.shoe, c.pin, c.body, c.lining, c.shoe, c.pin],
        n,
        smooth=g.width != 12,
    )
    if p.collision:
        return
    # Centred on the two exposed axes. The collar is cast inside the
    # property line, so neighbouring units can close tightly side by side.
    for z, r in ((0.219, step[1][1]), (step[2][0] - 0.019, step[2][1]), (step[4][0], step[4][1])):
        hoop(p, (0.0, 0.0, z), r, r, 0.024 if z > 0.29 else 0.018, c.pin, n, 6)
    for yaw in (0.0, 90.0):
        a = p.place(yaw=yaw)
        j = step[3][1]
        a.tile((0.0, -j + 0.004, 1.36), (0.117, 0.073, 1.778), c.shoe, 0.032, 0.009, 1)
        a.tile((0.0, -j - 0.034, 1.62), (0.049, 0.021, 0.943), c.lamp2, 0.008, 0.0, 1)
        fit(a, (0.0, -j - 0.029, 0.859), 0.043, c.pin, n=8, edge=c.lining)


def jamb(p, g, c):
    """One door post, outside local +X. Pillars stay clear of the
    rectangular walking volume including the two toe plates."""
    end = g.landing - 0.286
    p.tile((0.0, 0.0, end * 0.5), (0.291, 0.253, end), c.body, 0.067, 0.0 if p.collision else 0.017, 2)
    p.tile((0.0, 0.0, 0.231), (0.416, 0.389, 0.446), c.shoe, 0.076, 0.0 if p.collision else 0.019, 2)
    if p.collision:
        return
    p.tile((0.0, 0.0, 0.436), (0.397, 0.362, 0.103), c.pin, 0.059, 0.011, 2)
    p.tile((0.0, 0.0, end - 0.343), (0.375, 0.368, 0.529), c.shoe, 0.052, 0.018, 1)
    high = g.clearance + 0.129
    for side in (-1.0, 1.0):
        p.tile((-0.04, 0.122 * side, high * 0.5), (0.184, 0.094, high), c.shoe, 0.042, 0.021, 2)
        p.tile(
            (-0.059, 0.166 * side, 0.5 * high + 0.134), (0.111, 0.073, high - 0.561), c.pin, 0.023, 0.012, 1
        )
        p.block((-0.058, 0.201 * side, high - 0.441), (0.034, 0.036, 0.791), c.lamp)
        p.block((-0.058, 0.201 * side, 0.755), (0.034, 0.036, 0.519), c.lamp)
    # Grips on the return face. No floating handles in the open doorway.
    for z in (0.981, 1.261):
        p.rod((-0.047, -0.134, z), (-0.047, -0.235, z), 0.036, c.lining, 8)
    p.rod((-0.047, -0.227, 0.969), (-0.047, -0.227, 1.281), 0.029, c.accent, 9)
    for z in (0.651, 1.547, 2.29):
        fit(p, (0.099, -0.109, z), 0.038, c.pin, edge=c.shoe)


def frame(p, g, c):
    """The left and right apertures open onto actual trade counters."""
    v = -g.frontage
    e = g.a - 0.321
    f = g.span * 0.5 + 0.246
    end = g.landing - 0.312
    head(p.place((0.0, -v, 0.0)), g, -f, f, g.clearance + 0.101, g.landing - 0.642, end, surround=True)
    for s in (-1.0, 1.0):
        a = p.place(mirror=s < 0)
        for r in (-1.0, 1.0):
            # Face the unoccupied quadrants at the front and rear.
            b = a.place((e, v * r, 0.0), yaw=0.0 if r < 0 else 90.0)
            pillar(b, g, c)
        jamb(a.place((f, -v, 0.0)), g, c)
        width = e - f + 0.026
        z = {6: 0.644, 8: 0.492, 12: 0.608}[g.width]
        if g.family == "saltstill":
            z = 0.809 if s < 0 else 0.577
        if g.family == "rainfruit":
            z = 0.648 if s < 0 else 0.576
        if g.family == "chartroom":
            z = 0.439
        if g.family == "clockwork":
            z = 0.771 if s > 0 else 0.536
        if g.family == "ropeyard":
            z = 0.526 if s > 0 else 0.751
        if g.family == "seedbank":
            z = 0.522
        if g.family == "soundings":
            z = 0.797 if s < 0 else 0.557
        display(a.place(((e + f) * 0.5, -v, 0.0)), g, c, width, z, g.landing - 0.98, reverse=s < 0)
        # Narrow side bays leave visible returns at both corners.
        flank = a.place((e, 0.0, 0.0), yaw=90.0)
        bar = 0.653 if g.width > 6 else 0.804
        display(flank, g, c, v * 2, bar, g.landing - 1.032, side=True)
        shutter(flank, g, c, v, s, bar, g.landing - 1.032)
    back(p.place((0.0, v, 0.0), yaw=180.0), g, c, e)


def display(p, g, c, width, z, k, *, side=False, reverse=False):
    p.block((0.0, 0.0, 0.5 * z), (width, 0.182, z), c.body)
    p.tile((0.0, -0.012, z), (width + 0.038, 0.296, 0.114), c.shoe, 0.039, 0.0 if p.collision else 0.019, 1)
    head(p, g, -width * 0.5, width * 0.5, k, g.landing - 0.601, g.landing - 0.325, reverse=reverse)
    if side:
        # The structural bar reduces the clear gap below capsule width
        # on one side. Daylight enters above the broad counter rail.
        p.rod((-0.36 * width, 0.0, z - 0.056), (-0.36 * width, 0.0, k + 0.259), 0.063, c.shoe, 8)
    if p.collision:
        return
    p.tile((0.0, -0.021, z + 0.063), (width + 0.019, 0.315, 0.048), c.pin, 0.032, 0.011, 2)
    p.tile((0.0, -0.103, 0.132), (width - 0.043, 0.096, 0.188), c.shoe, 0.032, 0.016, 1)
    p.block((0.0, -0.119, z - 0.119), (width - 0.013, 0.078, 0.061), c.lining)
    # Offset vertical stiles leave a usable view through each counter.
    for s in (-1.0, 1.0):
        x = s * (width * 0.5 - 0.173)
        p.tile((x, 0.024, 0.512 * (k + z)), (0.087, 0.171, k - z + 0.229), c.pin, 0.021, 0.004, 1)
        if side or width > 2.0:
            p.rod((x, 0.0, k - 0.417), (x - 0.273 * s, -0.013, k + 0.376), 0.058, c.shoe, n=7)
    for y in (-0.114, 0.096):
        p.block((0.0, y, 0.228), (width - 0.041, 0.068, 0.045), c.pin)
    x = np.linspace(-0.5 * width + 0.249, 0.5 * width - 0.249, max(3, int(width / 0.283)))
    for j, dx in enumerate(x):
        top = z - 0.119
        if g.width == 8:
            side_sign = 1 if j % 2 else -1
            p.brace(
                (dx - 0.066 * side_sign, -0.081, 0.181),
                (dx + 0.061 * side_sign, -0.093, top),
                0.045,
                0.051,
                c.lining,
                bevel=0.0,
            )
        else:
            p.tile((dx, -0.108, 0.5 * (0.197 + top)), (0.092, 0.065, top - 0.173), c.lining, 0.023, 0.0, 1)
    if not side:
        return
    # A small capacitive work light over the side counter.
    for s in (-1.0, 1.0):
        a = p.place(
            (
                s * width * 0.305,
                -0.138,
                k + 0.092 + 0.81 * (g.landing - 0.601 - k) * portal_curve(g, s * 0.61),
            )
        )
        a.tile((0.0, 0.0, 0.0), (0.342, 0.184, 0.182), c.shoe, 0.052, 0.012, 2)
        a.block((0.0, -0.082, 0.0), (0.248, 0.056, 0.062), c.lamp2)


def back(p, g, c, e):
    """Service backing with daylight slots that pass through the shell."""
    high = g.landing - 0.984
    low = g.landing - 1.58
    p.block((0.0, 0.0, 0.5 * low), (2 * e, 0.183, low), c.lining)
    p.block((0.0, 0.0, high + 0.351), (2 * e, 0.183, 0.736), c.shoe)
    # Three or five distinct transom panes protect the interior stocks.
    nk = 3 if g.width == 6 else 5 if g.width == 8 else 7
    step = 2 * e / nk
    for i in range(nk + 1):
        p.block((-e + i * step, 0.0, 0.5 * (high + low)), (0.098, 0.196, high - low + 0.13), c.counter)
    if p.collision:
        return
    for v in (low, high):
        p.block((0.0, 0.0, v), (2 * e - 0.091, 0.254, 0.097), c.pin)
    for i in range(nk):
        k = p.place((-e + (i + 0.5) * step, 0.0, 0.0))
        k.tile((0.0, -0.083, high + 0.146), (step - 0.051, 0.134, 0.222), c.body, 0.053, 0.023, 1)
        k.block((0.0, -0.147, high + 0.181), (step - 0.163, 0.041, 0.036), c.pin)
        if i % 2 == 0:
            k.block((0.0, 0.0, 0.5 * (low + high)), (step, 0.05, 0.031), c.shoe)
        for s in (-1.0, 1.0):
            k.brace(
                (s * (step * 0.5 - 0.048), -0.046, low + 0.241),
                (s * (step * 0.5 - 0.239), -0.043, low - 0.023),
                0.053,
                0.063,
                c.pin,
                bevel=0.0,
            )


def build(p, g):
    c = METALS[g.family]
    paving(p, g, c)
    landing(p, g, c)
    frame(p, g, c)
