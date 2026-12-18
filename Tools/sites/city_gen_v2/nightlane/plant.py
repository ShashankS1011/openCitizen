"""Pumps, heat exchangers, hinged service covers and return pipework.

These are front-facing subassemblies. XY is the mounting plane, with
the metalwork emerging towards +Z. Most fasteners are real supports.
"""

from __future__ import annotations

from math import cos, pi, sin, tau

from .metal import cubic, louvres


def wheel(q, r, slot, *, blades=7, grille=True, tell=None):
    """Twisted impeller with radial cage, mounted flush against its backplate."""
    # Vane roots sit behind the variable-pitch tips. The boss crosses
    # both plies. Backplate is visible through the gaps in the blades.
    q.drum(0.0, 0.0, 0.041 * r, r, r, 0.091 * r, q.tire, 24)
    q.ring(0.0, 0.0, 0.152 * r, r, r, 0.071 * r, 0.233 * r, slot, 28)
    q.ring(0.0, 0.0, 0.247 * r, 0.947 * r, 0.947 * r, 0.046 * r, 0.074 * r, q.steel, 28)
    q.drum(0.0, 0.0, 0.151 * r, 0.251 * r, 0.251 * r, 0.237 * r, q.steel, 16)
    for i in range(blades):
        g = q.moved(yaw=360.0 * i / blades)
        sections = []
        for u, twist, width in (
            (0.203, 0.0, 0.434),
            (0.52, 0.161, 0.34),
            (0.81, 0.515, 0.282),
            (0.865, 0.652, 0.186),
        ):
            a = width * (7.0 / blades)
            sections.append(
                [
                    (
                        r * u * cos(twist + s * a),
                        r * u * sin(twist + s * a),
                        r * (0.174 + s * 0.045 + 0.016 * u),
                    )
                    for s in (-1.0, 1.0)
                ]
            )
        for a, b in zip(sections, sections[1:]):
            g.face([a[0], b[0], b[1], a[1]], slot)
        if grille:
            g.beam((0.142 * r, 0.0, 0.302 * r), (0.947 * r, 0.0, 0.276 * r), 0.029 * r, q.graphite)
    if grille:
        for k in (0.34, 0.52, 0.696, 0.854):
            q.ring(0.0, 0.0, 0.296 * r, r * k, r * k, 0.021 * r, 0.043 * r, q.graphite, 32)
    q.lathe(((0.218 * r, 0.166 * r), (0.319 * r, 0.18 * r), (0.357 * r, 0.147 * r)), slot, 16)
    q.drum(0.0, 0.0, 0.359 * r, 0.088 * r, 0.088 * r, 0.014 * r, q.tire if tell is None else tell, 12)


def cooler(q, w, h, skin, *, pair=False, tell=None):
    """Rectangular ventilator with its own drain and removable fan faces."""
    d = min(0.145, h * 0.19)
    q.plate(w, h, d * 0.57, skin, min(0.056, 0.14 * h), 0.008)
    q.moved(z=d * 0.55).banding(w - 0.041, h - 0.041, 0.014, 0.022, q.steel, 0.044)
    r = min(0.424 * h, (0.211 if pair else 0.284) * w)
    for s in (-1.0, 1.0) if pair else (1.0,):
        x = s * (0.241 * w if pair else -0.148 * w)
        wheel(q.moved(x, 0.0, d * 0.563), r, q.graphite, blades=7 if w > 0.75 else 5, tell=tell)
    if not pair:
        left = max(0.285 * w, -0.148 * w + 1.14 * r)
        width = w * 0.454 - left
        if width > 0.018:
            x = left + width * 0.5
            b = q.moved(x, 0.013 * h, d * 0.557)
            louvres(b, width, 0.606 * h, q.graphite, depth=0.038, count=max(3, int(h / 0.092)))
            b.box(0.0, -0.376 * h, 0.007, width * 0.72, 0.036, 0.022, q.tire, cut=0.007)
            b.box(0.0, -0.376 * h, 0.021, width * 0.442, 0.013, 0.009, tell if tell else q.steel)
    for sign in (-1.0, 1.0):
        x = 0.356 * w * sign
        q.box(x, -0.5 * h, 0.34 * d, 0.066, 0.041, d * 0.86, q.graphite, cut=0.008)
        q.beam((x, -h * 0.525, 0.67 * d), (x, -h * 0.61, -0.006), 0.039, q.graphite)


def lock(q, w, h, skin, *, vents=False, tag=None):
    """Hinged cover, with a rebate, paired barrel hinges and a pull."""
    d = min(0.046, h * 0.139, w * 0.173)
    q.plate(w, h, d * 0.59, q.tire, 0.042, n=1)
    q.moved(z=0.49 * d).plate(w - 0.024, h - 0.024, d * 0.57, skin, 0.027, n=1)
    for y in (-0.317 * h, 0.317 * h):
        q.beam(
            (-0.47 * w, y - 0.071 * h, 0.94 * d),
            (-0.47 * w, y + 0.071 * h, 0.94 * d),
            d * 0.598,
            q.steel,
            n=7,
        )
    if vents:
        for i in range(3):
            q.box(
                -0.024 * w, -(0.187 + i * 0.072) * h, d * 1.146, 0.648 * w, 0.035 * h, d * 0.324, q.graphite
            )
    if tag is not None:
        q.box(-0.137 * w, 0.284 * h, d * 1.091, 0.397 * w, 0.078 * h, 0.009, tag)
    q.box(0.369 * w, 0.046 * h, 1.19 * d, 0.065 * w, 0.231 * h, d * 0.496, q.graphite, cut=0.006)
    q.box(0.372 * w, 0.045 * h, 1.487 * d, 0.038 * w, 0.109 * h, d * 0.176, q.steel)


def pressure(q, r, mat, *, detail=True):
    """Readable enamel pressure dial under a turned retaining ring."""
    q.drum(0.0, 0.0, 0.141 * r, r, r, 0.346 * r, mat, 20)
    q.drum(0.0, 0.0, 0.314 * r, 0.864 * r, 0.864 * r, 0.056 * r, q.hull, 24)
    q.ring(0.0, 0.0, 0.326 * r, r, r, 0.106 * r, 0.16 * r, q.steel, 24)
    if detail:
        for i in range(13):
            g = q.moved(yaw=-125.0 + (232.0 / 12.0) * i)
            g.box(
                0.0,
                0.671 * r,
                0.346 * r,
                0.061 * r,
                (0.214 if i % 3 == 0 else 0.139) * r,
                0.016 * r,
                q.red if i < 3 else q.graphite,
            )
    g = q.moved(yaw=-31.0)
    g.box(0.0, 0.236 * r, 0.371 * r, 0.067 * r, 0.824 * r, 0.071 * r, q.graphite)
    q.drum(0.0, 0.0, 0.367 * r, 0.123 * r, 0.123 * r, 0.111 * r, mat, 8)


def downspout(q, height, d, slot, *, kick=0.0):
    """Return conduit with saddles sitting against the wall plane."""
    st = 0.674 * d
    end = 0.19 * height
    if abs(kick) > 0.001:
        bend = cubic(
            (kick, end * 0.36, st), (kick, end * 0.78, st), (0.0, end * 0.7, st), (0.0, end * 1.16, st), 7
        )
        path = [(kick, 0.0, st)] + bend + [(0.0, height, st)]
    else:
        path = [(0.0, 0.0, st), (0.0, height, st)]
    q.cable(path, d, slot, n=9)
    for fraction in (0.058, 0.34, 0.836, 0.946):
        x = kick if fraction < 0.11 else 0.0
        y = fraction * height
        q.beam((x, y - d * 0.436, st), (x, y + d * 0.436, st), d * 1.165, q.steel, n=9)
        q.box(x, y, d * 0.191, d * 1.756, d * 0.523, d * 0.41, q.graphite, cut=0.009)


def spiral(q, r, stock, count, slot, hub):
    """Coiled cord on a real saddle. Last end drops free of the winding."""
    z = 0.571 * stock
    radius = r - 0.53 * stock
    q.box(0.0, 0.757 * radius, z, 0.129 * r, 0.34 * r, stock * 1.318, q.steel, cut=0.008)
    path = [
        (radius * cos(t), radius * sin(t), z + stock * 0.937 * (i / 19.0))
        for i in range(count * 19 + 1)
        for t in (i * tau / 19.0 + pi * 0.5,)
    ]
    q.cable(path, stock, slot, 6)
    q.beam((0.0, r * 0.816, -0.004), (0.0, r * 0.816, z + stock * count), 0.061, hub, n=8)
    q.beam((0.0, r * 0.761, z + stock * count), (0.0, r * 1.135, z + stock * count), 0.039, hub, n=8)


def stripe(q, w, h, n, slot):
    """Painted chevrons on a recessed surface, one continuous mounting strip."""
    q.box(0.0, 0.0, 0.002, w, h, 0.008, q.tire)
    pitch = w / (n + 0.53)
    for j in range(n):
        x = -0.5 * w + (j + 0.057) * pitch
        q.loft(
            [
                [
                    (x, -h * 0.43, z),
                    (x + 0.471 * pitch, -h * 0.43, z),
                    (x + 1.02 * pitch, 0.43 * h, z),
                    (x + 0.55 * pitch, h * 0.43, z),
                ]
                for z in (0.005, 0.008)
            ],
            slot,
        )


def ribs(q, w, h, slot, *, steps=5, thick=0.025, offset=0.041, base=True):
    if base:
        q.plate(w, h, offset * 0.48, q.graphite, 0.046, n=1)
    for i in range(steps):
        y = h * ((i + 0.5) / steps - 0.5)
        q.box(0.0, y, 0.654 * offset, w - 0.045, thick, 0.781 * offset, slot)


def rails(q, x0, x1, y, z, d, material, rod=0.027, count=4):
    """Guards on a walkway in XY. Return posts to the deck on every pier."""
    for i in range(count + 1):
        x = x0 + (x1 - x0) * i / count
        q.box(x, y, z + d * 0.499, rod * 1.36, rod * 1.29, d * 1.027, material)
    for frac in (0.194, 0.522, 1.0):
        t = rod * (1.53 if frac == 1.0 else 0.767)
        q.beam((x0 - rod * 0.54, y, z + d * frac), (x1 + rod * 0.54, y, z + d * frac), t, material, n=6)
