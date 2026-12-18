"""Four open trades around an old, still-working dew condenser.

The ridges take the weather from four different directions. Raised
shutters in the pressed copper shells put daylight well back into each stall.
No roof crosses a public walking height. All numbers here are local metres.
"""

from __future__ import annotations

from math import cos, pi, sin

from .forms import (
    AWNING,
    BERRY,
    CLAY,
    HONEY,
    ROCK,
    TEAL,
    TILE,
    WHITE,
    bend,
    edge_offset,
    loop,
    panel,
    plate,
    polar,
    prolong,
    quarter,
    radial,
    revolved,
    sector,
    skin,
    tube,
)


def height(i, x, y):
    """A rolled eave on each side of the four stretched vaults."""
    u = (x - 2.01) / 9.66
    v = (y - 1.24) / 5.54
    rise = (0.86, -0.414, 0.193, -0.226)[i]
    pitch = (-0.363, 0.684, 0.187, -0.24)[i]
    ridge = (1.484, 1.28, 1.79, 1.347)[i]
    return (
        (4.628, 4.258, 4.684, 4.667)[i]
        + rise * (u - 0.461)
        + pitch * (v - 0.44)
        + ridge * sin(pi * v)
        + (0.136, 0.265, -0.084, -0.314)[i] * sin(pi * u)
        + 0.45 * (2.0 * v - 1) ** 2 * (u - 0.255)
    )


def roof(i, u, v, dz=0.0):
    # Taper back at both ends, rake the ribs slightly out of square.
    x = 2.015 + 9.621 * u + 0.169 * sin(pi * v) * (1.0 - 1.58 * u) + 0.185 * (v - 0.481)
    y = 1.378 + 5.311 * v + sin(pi * u) * (0.138 - 0.218 * v) + 0.052 * u
    return x, y, height(i, x, y) + dz


def vault(p, i):
    base = (CLAY, p.blue, p.bronze, TILE)[i]
    crown = (p.bronze, WHITE, CLAY, p.blue)[i]
    under = (p.timber, p.brass, p.timber, p.steel)[i]
    n = (6, 5, 5, 6)[i]
    # Stainless gutters under the opposite eaves.
    for v in (0.0, 1.0):

        def rail(z):
            return [roof(i, j / n, v, z) for j in range(n + 1)]

        bend(p, rail(-0.103), 0.237, 0.221, p.black, along=(0.0, 0.0, 1.0))
        bend(p, rail(0.018), 0.069, 0.256, p.brass, along=(0.0, 0.0, 1.0))
        bend(p, rail(-0.219), 0.054, 0.247, crown, along=(0.0, 0.0, 1.0))
        for j in range(n):
            u = 0.5 / n + j / n
            path = [roof(i, u + k * 0.325 / n, v, -0.251) for k in (-1, 0, 1)]
            tube(p, path, 0.024, HONEY if j % 3 else p.brass, 6)
    # A stainless U rib built up around a laminated curved joist.
    for j in range(n + 1):
        u = j / n
        curve = [roof(i, u, k / 14.0, -0.103) for k in range(15)]
        bend(p, curve, 0.138, 0.268, p.slate)
        bend(p, [roof(i, u, k / 14.0, 0.041) for k in range(15)], 0.198, 0.081, p.steel)
        bend(p, [roof(i, u, k / 14.0, -0.242) for k in range(15)], 0.191, 0.083, under)
        if j in (0, n):
            bend(p, [roof(i, u, k / 14.0, -0.159) for k in range(15)], 0.249, 0.152, p.brass)
    for j in range(n):
        left = j / n
        right = (j + 1) / n
        for k, (v, w) in enumerate(((0.0, 0.431), (0.532, 1.0))):
            # The gap follows the raised clerestory down the centre line.
            slot = crown if j == (3, 1, 4, 2)[i] or (k == 0 and j == 0) else base
            rows = [[roof(i, u, v + (w - v) * step / 6.0) for u in (left, right)] for step in range(7)]
            skin(p, rows, 0.145, slot)
            for a in (left + 0.075 / n, right - 0.075 / n):
                bend(
                    p,
                    [roof(i, a, v + (w - v) * step / 6.0, 0.003) for step in range(7)],
                    0.048,
                    0.045,
                    p.bronze,
                )
            for high in (v + 0.022, w - 0.027):
                p.beam(roof(i, left, high, 0.0), roof(i, right, high, 0.0), 0.044, p.brass, 0.061)
    # The walkable collision follows the main vault without copying the
    # internal seams and the rims of every plate in the covering.
    skin(p, [[roof(i, u, j / 10.0) for u in (0.0, 0.5, 1.0)] for j in range(11)], 0.142, -1, True)
    # A floating rain baffle keeps the vents open even under the trains.
    for v in (0.428, 0.536):
        for z in (-0.038, 0.284):
            bend(
                p, [roof(i, j / n, v, z) for j in range(n + 1)], 0.113, 0.127, p.slate, along=(0.0, 0.0, 1.0)
            )
        for j in range(n + 1):
            p.beam(roof(i, j / n, v, 0.023), roof(i, j / n, v, 0.362), 0.067, p.brass, 0.073)
    # Capped top, with a real drop and a turned gilded leading edge.
    skin(p, [[roof(i, j / n, v, 0.392) for j in range(n + 1)] for v in (0.402, 0.49, 0.551)], 0.075, crown)
    skin(p, [[roof(i, u, v, 0.392) for u in (0.0, 0.5, 1.0)] for v in (0.402, 0.551)], 0.075, -1, True)
    for v in (0.402, 0.551):
        bend(
            p, [roof(i, j / n, v, 0.369) for j in range(n + 1)], 0.066, 0.088, p.brass, along=(0.0, 0.0, 1.0)
        )
    for j in range(n):
        if (j + i) % 3 == 1:
            continue
        for v in (0.428, 0.536):
            x = roof(i, (j + 0.071) / n, v, 0.19)
            y = roof(i, (j + 0.929) / n, v, 0.19)
            p.beam(x, y, 0.021, AWNING if i == 0 else p.blue, 0.123)


def pier(p, x, y, top, base, material, small=False):
    q = p.moved(x, y)
    r = 0.326 if small else 0.414
    # Planted foot with a metal landing shoe. The inside is hollow to
    # take a downpipe. Players collide with the post and the low plinth.
    foot = [(0.012, 1.035), (0.158, 1.035), (0.204, 1.0), (0.336, 0.969), (0.487, 0.737)]
    revolved(q, [(z, r * f) for z, f in foot], base, 10, True)
    q.drum(0, 0, 0.19, r * 1.044, r * 1.044, 0.038, p.brass, 10)
    revolved(
        q,
        [
            (0.455, 0.701 * r),
            (0.587, 0.734 * r),
            (0.787, 0.561 * r),
            (top - 0.7, 0.504 * r),
            (top - 0.3, 0.786 * r),
            (top - 0.153, 0.716 * r),
        ],
        p.black,
        10,
        True,
    )
    for j in range(5):
        a = radial(q, 0.0, 0.0, 72.0 * j + 18.0)
        plate(
            a.section(),
            [(-0.613 * r, 0.534), (-0.598 * r, top - 0.517), (-0.41 * r, top - 0.617), (-0.415 * r, 0.475)],
            -0.202 * r,
            0.202 * r,
            material,
        )
    for z, f in ((0.511, 0.744), (0.724, 0.636), (top - 0.51, 0.702)):
        q.drum(0, 0, z, r * f, r * f, 0.076, p.brass, 10)
    if not small:
        for j in range(4):
            t = 90.0 * j
            g = radial(q, 0.0, 0.0, t, 0.31)
            panel(g, 0, 0.081, 1.68, 0.111, 1.032, 0.108, p.slate)
            panel(g, 0, 0.023, 1.68, 0.066, 0.899, 0.021, material)
    q.drum(0, 0, top - 0.257, r * 0.836, r * 0.836, 0.244, p.bronze, 10)
    q.box(0, 0, top - 0.113, 0.681, 0.613, 0.285, p.slate, False, 0.096)


def structure(p, i):
    # Two pairs of cradles on either side of a stall. There is no shaft
    # on the 3.6 m public floor, nor in a customer turning bay.
    accents = (BERRY, p.blue, CLAY, WHITE)
    for end, (x, y, u, v) in enumerate(((2.843, 2.975, 2.886, 6.091), (10.928, 2.237, 11.139, 6.02))):

        def run(t, dz=0.0):
            a = x + t * (u - x)
            b = y + t * (v - y)
            return a, b, height(i, a, b) - 0.34 + dz

        pier(p, x, y, run(0.0)[2], TILE, accents[i], bool(end))
        pier(p, u, v, run(1.0)[2], ROCK, accents[(i + 1) % 4], True)
        path = [run(t / 12.0) for t in range(-2, 15)]
        bend(p, path, 0.328, 0.381, p.black)
        bend(p, prolong(edge_offset(path, [-0.197] * len(path)), 0.024), 0.394, 0.047, p.bronze)
        for j in (0, 1):
            brace = run(float(j))
            c = 1 - 2 * j
            section = [
                (brace[0], brace[1], brace[2] - 1.49),
                (brace[0], brace[1] + 0.135 * c, brace[2] - 0.913),
                (brace[0], brace[1] + 0.409 * c, brace[2] - 0.56),
                run(0.5 - 0.093 * c, -0.165),
            ]
            bend(p, section, 0.146, 0.185, p.slate)
            tube(p, prolong(edge_offset(section, [-0.097 * c] * len(section)), 0.021), 0.031, p.brass, 6)
        for t in (0.0, 1.0):
            a, b, z = run(t)
            lo = 1.396 if not t else 6.66
            p.beam((a, b, z - 0.716), (a, lo, height(i, a, lo) - 0.149), 0.189, p.timber, 0.196)
    for y in (1.781, 6.468):
        bend(
            p,
            [(x, y, height(i, x, y) - 0.225) for x in (2.187, 5.019, 7.813, 11.325)],
            0.21,
            0.185,
            p.timber,
            along=(0.0, 0.0, 1.0),
        )
        for x in (2.76, 10.987):
            p.beam(
                (x, 2.34 if y < 3 else 6.11, height(i, x, y) - 0.281),
                (x, y, height(i, x, y) - 0.21),
                0.148,
                p.bronze,
                0.163,
            )


def build(p, hall):
    from . import sail

    for i, r in enumerate(hall.rooms):
        q = quarter(p, r)
        vault(q, i)
        structure(q, i)
        brace(q)
        sail.root(q, i)
    sail.vents(quarter(p, hall.rooms[0]))
    sail.build(quarter(p, hall.rooms[1]))
    condenser(p)
    thresholds(p)
    retort(quarter(p, hall.rooms[2]))
    heatbanks(quarter(p, hall.rooms[3]))


def brace(p):
    # Transfer each quarter of the suspended plant to the inner shoe.
    a = (2.843, 2.975, 3.424)
    ctr = (1.473, 1.528, 4.596)
    bend(
        p,
        [a, (2.633, 2.754, 3.947), (2.422, 2.554, 4.227), ctr],
        0.211,
        0.292,
        p.slate,
        along=(1.0, -0.962, 0.0),
        solid=True,
    )
    for s in (-1.0, 1.0):
        q = p.moved(0.093 * s, -0.091 * s)
        tube(q, [(2.812, 2.94, 3.481), (2.56, 2.664, 4.177), (2.29, 2.482, 4.306), ctr], 0.056, p.brass, 7)
        p.beam((2.881, 2.948, 4.761), (ctr[0] + s * 0.334, ctr[1] - s * 0.341, 4.634), 0.147, p.steel, 0.189)
    root = (1.708, 1.138, 4.748)
    tube(
        p,
        [
            root,
            (2.112, 1.266, 4.848),
            (2.275, 1.506, 4.963),
            (2.358, 1.859, 5.293),
            (2.554, 2.044, 5.392),
            (2.901, 2.162, 5.473),
        ],
        0.121,
        p.bronze,
        8,
    )


def fan(p):
    """Banked spill vanes, a three-legged bearing and a porcelain lens."""
    for j in range(11):
        a = j * 360.0 / 11
        q = p.moved(yaw=a)
        blade = []
        edge = []
        for i in range(7):
            t = i / 6
            r = 0.471 + 1.371 * t
            phi = 32.0 * t * t + 11.0 * t - 9.0
            z = 4.617 - 0.224 * t + 0.146 * t * t
            row = [polar(r, phi + u * (9.1 + 5.6 * t), z + u * (0.129 - 0.065 * t)) for u in (1.0, 0.0, -1.0)]
            blade.append(row)
            edge.append(row[0])
        skin(q, blade, 0.047, p.blue if j % 4 else p.bronze)
        tube(q, edge, 0.031, p.brass, 5)
    revolved(p, [(3.944, 0.288), (4.131, 0.56), (4.291, 0.648), (4.694, 0.632), (4.816, 0.43)], p.slate, 28)
    for r, z, dr, dz, m in (
        (0.582, 4.135, 0.122, 0.055, p.brass),
        (0.624, 4.302, 0.116, 0.072, p.steel),
        (0.437, 4.023, 0.107, 0.063, p.brass),
        (0.342, 3.973, 0.092, 0.052, HONEY),
    ):
        loop(p, r, z, dr, dz, m, 24)
    revolved(p, [(3.866, 0.067), (3.887, 0.189), (3.919, 0.241), (3.968, 0.278)], TEAL, 18)
    for i in range(3):
        q = p.moved(yaw=i * 120.0 + 19.0)
        path = [(0.0, 0.465, 4.24), (-0.116, 0.871, 4.132), (-0.116, 1.19, 4.126), (0.0, 1.827, 4.229)]
        bend(q, path, 0.173, 0.169, p.black, solid=True)
        bend(q, [(x, y, z - 0.071) for x, y, z in path], 0.092, 0.056, p.brass)


def condenser(p):
    # A great pressure ring, open at both ends. Elliptic clearances are
    # fixed in the street frame, they never depend on the roof rake.
    p.ring(0.0, 0.0, 4.534, 2.186, 2.186, 0.429, 0.719, p.black, 48, True)
    for r, z, t, d, m in (
        (1.747, 4.421, 0.133, 0.471, p.bronze),
        (2.182, 4.277, 0.168, 0.117, p.brass),
        (2.178, 4.694, 0.112, 0.078, HONEY),
        (2.191, 4.813, 0.175, 0.079, p.bronze),
        (1.904, 4.154, 0.102, 0.116, p.steel),
        (1.807, 4.15, 0.042, 0.109, HONEY),
    ):
        loop(p, r, z, t, d, m, 44)
    for i in range(12):
        a = 360.0 / 12 * i
        q = radial(p, 0.0, 0.0, a, 2.078)
        sector(p, 2.145, 2.242, a - 10.0, a + 10.0, 4.329, 4.661, p.bronze, 3)
        q.box(0.0, -0.137, 4.541, 0.123, 0.107, 0.329, p.steel)
        q.box(0.0, -0.024, 4.174, 0.462, 0.158, 0.098, p.brass, False, 0.038)
    fan(p)
    # Alternating glazed throat hoods and canted intake slots around a
    # common collector. The mouth expands to catch the passing fog.
    for i in range(14):
        angle = i * 360.0 / 14.0
        q = p.moved(yaw=angle)
        rows = []
        edges = [[], []]
        for z, r, t, offset in (
            (4.852, 1.972, 12.24, 0.0),
            (5.277, 1.626, 10.81, 1.69),
            (5.695, 1.338, 8.42, 3.73),
            (6.174, 1.257, 9.2, 6.08),
            (6.784, 1.474, 11.35, 9.116),
            (7.137, 1.849, 12.63, 12.13),
        ):
            row = [
                polar(r + d, offset + k * t, z)
                for k, d in (
                    (-1.0, 0.0),
                    (0.0, 0.0),
                    (1.0, 0.0),
                    (1.0, -0.177),
                    (0.0, -0.177),
                    (-1.0, -0.177),
                )
            ]
            rows.append(row)
            edges[0].append(row[0])
            edges[1].append(row[2])
        q.loft(rows, CLAY if i % 3 == 2 else p.bronze)
        tube(q, edges[0], 0.038, p.brass, 6)
        if i % 3:
            tube(q, edges[1][1:-1], 0.041, p.blue, 6)
    revolved(p, [(4.715, 1.966), (5.879, 1.312), (6.307, 1.257), (7.137, 1.849)], -1, 16, True)
    for z, r, t, d, mat in (
        (5.663, 1.331, 0.138, 0.191, p.steel),
        (5.883, 1.271, 0.106, 0.059, TEAL),
        (6.247, 1.273, 0.077, 0.117, p.brass),
        (7.093, 1.791, 0.137, 0.182, p.black),
        (7.208, 1.767, 0.221, 0.152, p.brass),
    ):
        loop(p, r, z, t, d, mat, 42)
    # The fog intake needs a visible filter screen at the contact plane.
    separator(p)
    # Copper cap on a set of raised cheeks. The inner throat stays open.
    for i in range(7):
        q = radial(p, 0.0, 0.0, i * 360 / 7.0, 1.753)
        plate(
            q.section(),
            [(-0.16, 7.158), (-0.058, 6.917), (0.314, 7.314), (0.308, 7.779), (0.148, 7.696)],
            -0.087,
            0.087,
            p.slate,
        )
        q.box(0.0, -0.046, 7.134, 0.219, 0.244, 0.112, p.steel)
    loop(p, 1.498, 7.49, 0.118, 0.053, HONEY, 42)
    loop(p, 1.491, 7.659, 0.19, 0.211, p.bronze, 42, True)
    loop(p, 1.454, 7.796, 0.218, 0.094, p.steel, 42)
    for i in range(14):
        q = radial(p, 0.0, 0.0, i * 360 / 14.0)
        q.beam((-0.136, -1.648, 7.689), (0.194, -1.037, 8.039), 0.166, p.blue, 0.053)


def separator(p):
    """A coalescing vane pack inside the open throat of the collector.

    Condensate falls through the pitched slats around a single rain spindle.
    The negative spaces between the vanes align to the three guard hoops.
    """
    revolved(p, [(6.733, 0.218), (7.021, 0.347), (7.218, 0.394), (7.412, 0.271)], p.steel, 21, True)
    loop(p, 0.339, 7.267, 0.126, 0.074, p.brass, 24)
    loop(p, 0.278, 7.37, 0.077, 0.048, HONEY, 24)
    revolved(p, [(7.408, 0.254), (7.476, 0.159), (7.526, 0.065)], p.blue, 21)
    for i in range(21):
        q = p.moved(yaw=360.0 * (i + 0.25) / 21.0)
        vanes = []
        for j in range(6):
            u = j / 5.0
            r = 0.303 + 1.487 * u
            centre = 21.0 * u * u - 6.0 * u
            offset = 6.607 - 0.217 * cos(pi * u)
            z = 7.106 + 0.039 * (1.0 - u)
            vanes.append([polar(r, centre + t * offset, z + 0.058 * t) for t in (1.0, -1.0)])
        skin(q, vanes, 0.042, p.bronze if i % 3 else p.blue)
    for i, r in enumerate((0.532, 0.924, 1.358)):
        loop(p, r, 7.142, 0.064, 0.117, p.brass if i != 1 else p.slate, 42)


def aisle(p, front):
    # The canal gates are wider than the two compression mouths.
    a = 2.886 if front else 2.237
    y = 6.091 if front else 10.928
    rise = 1.828 if front else 1.394

    def curve(t, shift=0.0):
        return a * t, y, 3.713 + rise * (1.0 - t * t) + shift

    def member(x, z):
        return [(u, v + x, w) for u, v, w in [curve(j / 8.0, z) for j in range(-8, 9)]]

    bend(p, member(0.0, 0.0), 0.468, 0.292, p.slate, along=(0.0, 1.0, 0.0), solid=True)
    for s in (-1.0, 1.0):
        bend(p, member(s * 0.195, 0.14), 0.134, 0.117, p.brass, along=(0.0, 1.0, 0.0))
        bend(p, member(s * 0.107, -0.136), 0.053, 0.059, HONEY, along=(0.0, 1.0, 0.0))
    for j in range(-3, 4):
        v = curve(j / 4.0)
        q = p.elevation(*v)
        q.drum(0.0, 0.0, 0.0, 0.202, 0.202, 0.534, p.black, 10)
        q.drum(0.0, 0.0, 0.0, 0.144, 0.144, 0.586, p.steel, 10)
        q.drum(0.0, 0.0, 0.0, 0.089, 0.089, 0.608, p.brass, 6)
    if front:
        for i in range(-5, 6):
            x = curve(i / 8.0, 0.133)
            height = 0.395 + 0.465 * (1 - (i / 6.0) ** 2)
            # Ribbed comb across the collector, bright metal on the fins.
            q = p.moved(*x)
            plate(
                q.section(),
                [(-0.224, 0.0), (-0.189, height * 0.329), (0.0, height), (0.124, height), (0.283, 0.031)],
                -0.086,
                0.086,
                p.bronze,
            )
            q.beam((0.0, 0.299, 0.0), (0.0, 0.1, height), 0.138, p.brass, 0.052)


def thresholds(p):
    for k in range(4):
        q = p.moved(yaw=k * 90.0)
        aisle(q, k % 2 == 0)
        if k % 2 == 0:
            for s in (-1.0, 1.0):
                path = [
                    (0.676 * s, 6.072, 5.486),
                    (1.172 * s, 5.141, 5.684),
                    (1.293 * s, 4.117, 5.693),
                    (0.956 * s, 2.919, 5.252),
                    (0.816 * s, 2.024, 4.745),
                ]
                tube(q, path, 0.131, p.bronze, 10, True)
                tube(q, [(x - s * 0.241, y, z + 0.054) for x, y, z in path], 0.061, p.steel, 7, True)
                for j in (1, 3):
                    x, y, z = path[j]
                    q.box(x - s * 0.073, y, z, 0.54, 0.162, 0.308, p.slate, False, 0.039)
        else:
            # Open thermosiphon mains, leading the eye to the workshops.
            left, right = (0.31, 0.619) if k == 1 else (-0.839, -0.536)
            for u in (left, right):
                t = [
                    (u, 10.928, 4.88),
                    (u, 9.3, 4.62),
                    (u, 7.9, 4.52),
                    (u, 6.319, 4.53),
                    (u, 4.675, 4.658),
                    (u, 3.42, 4.823),
                    (u, 2.004, 4.64),
                ]
                tube(q, t, 0.109 if u == left else 0.073, p.brass if u == left else p.steel, 9, True)
            for y, z in ((9.3, 4.62), (6.319, 4.53), (4.675, 4.658)):
                q.box(0.5 * (left + right), y, z, 0.596, 0.154, 0.28, p.black, False, 0.032)


# The street still sells the brine of the old desalination plant. This
# copper still continues down into the ground floor's brewing room.
TUN = (6.733, 5.598)


def retort(p):
    q = p.moved(*TUN)
    revolved(
        q,
        [
            (3.488, 0.379),
            (5.278, 0.414),
            (5.763, 0.936),
            (6.052, 0.944),
            (6.416, 0.682),
            (7.459, 0.649),
            (7.876, 0.482),
        ],
        p.bronze,
        22,
    )
    revolved(
        q,
        [
            (3.513, 0.364),
            (5.389, 0.409),
            (5.806, 0.911),
            (6.18, 0.872),
            (7.456, 0.661),
            (7.822, 0.502),
            (8.6, 0.633),
        ],
        -1,
        12,
        True,
    )
    for z, r, t, s in (
        (5.894, 0.968, 0.172, p.slate),
        (6.16, 0.92, 0.107, p.brass),
        (6.431, 0.706, 0.079, HONEY),
        (6.68, 0.7, 0.177, p.black),
        (7.471, 0.712, 0.219, p.slate),
        (7.651, 0.644, 0.041, p.steel),
    ):
        q.drum(0.0, 0.0, z, r, r, t, s, 22)
    for j in range(12):
        g = radial(q, 0.0, 0.0, 30.0 * j, 0.647)
        g.box(0.0, 0.0, 7.044, 0.174, 0.104, 0.916, CLAY, False, 0.029)
        if j % 2:
            g.box(0.0, -0.062, 7.055, 0.094, 0.067, 0.689, p.brass)
    q.drum(0, 0, 7.981, 0.441, 0.441, 0.667, p.black, 24)
    loop(q, 0.414, 7.987, 0.047, 0.161, HONEY, 24)
    for j in range(4):
        q.drum(0.0, 0.0, 7.803 + 0.146 * j, 0.547, 0.547, 0.069, p.steel, 22)
    revolved(q, [(8.228, 0.455), (8.419, 0.697), (8.521, 0.734)], p.bronze, 24)
    loop(q, 0.689, 8.541, 0.114, 0.118, p.brass, 24)
    q.drum(0.0, 0.0, 8.537, 0.621, 0.621, 0.081, p.black, 24)
    # Secondary pressure loop; terminate on the second vessel of the pair.
    tube(
        q,
        [
            (0.52, 0.0, 6.834),
            (0.997, 0.0, 6.834),
            (1.318, 0.0, 6.719),
            (1.462, 0.0, 6.439),
            (1.462, 0.0, 6.203),
            (1.728, 0.0, 5.984),
            (2.178, 0.0, 5.884),
            (2.377, 0.0, 5.638),
            (2.377, 0.0, 3.342),
        ],
        0.202,
        p.steel,
        10,
    )
    for z in (5.381, 4.043):
        q.drum(2.377, 0.0, z, 0.271, 0.271, 0.16, p.brass, 10)
    for j in range(3):
        x = 4.535 - 0.677 * j
        top = 7.808 - j * 0.317
        vent = p.moved(x, 5.898)
        revolved(vent, [(5.09, 0.338), (5.762, 0.287), (top - 0.359, 0.171), (top, 0.205)], p.slate, 14)
        for i in range(2):
            vent.drum(0, 0, top - 0.071 - 0.179 * i, 0.227, 0.227, 0.089, p.brass, 14)
        # Exhaust is cut obliquely and shielded from the rain on one side.
        sector(vent, 0.162, 0.225, 46.0, 281.0, top - 0.056, top + 0.198, p.bronze, 9)
        vent.drum(0.0, 0.0, top - 0.011, 0.161, 0.161, 0.054, p.black, 14)
    p.box(3.85, 5.889, 6.586, 1.951, 0.391, 0.143, p.black, True, 0.064)


def heatbanks(p):
    """Outboard fins recover the heat from the salt market's cold room."""
    for j in range(7):
        x = 5.853 + 0.615 * j
        y = 4.379
        h = height(3, x, y)
        # The mounts clear the raised eave vent. Louvres face away from it.
        roofline = [
            (x, y + 0.347, height(3, x, y + 0.347) - 0.021),
            (x, y + 0.42, h + 0.165),
            (x, y + 0.614, h + 0.446),
            (x, y + 1.967, h + 0.138),
            (x, y + 2.126, height(3, x, y + 2.126) - 0.018),
        ]
        bend(p, roofline, 0.153, 0.162, p.slate)
        g = p.section(x, y, h)
        k = 0.45 + 0.26 * cos((j - 1.3) * 0.784)
        plate(
            g,
            [(0.51, 0.393), (0.799, 0.577 + k), (1.632, 0.603 + k), (2.164, 0.551), (1.995, 0.088)],
            -0.076,
            0.076,
            p.blue,
        )
        plate(
            g,
            [(0.729, 0.465), (0.895, 0.52 + k), (1.58, 0.556 + k), (1.94, 0.508), (1.885, 0.308)],
            -0.11,
            0.11,
            TILE,
        )
        p.beam((x, y + 0.782, h + 0.549 + k), (x, y + 1.667, h + 0.6 + k), 0.243, p.steel, 0.061)
    p.beam((5.776, 5.107, 6.036), (9.633, 5.107, 6.046), 0.268, p.bronze, 0.287)
