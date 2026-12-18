"""A long-span propagating house in the shadow of the viaduct.

The asymmetric high crown shelters tall specimens. The lower end holds
reed beds and root channels. Swept primary ribs take the loads into the
outer buttresses. Staggered secondary spars never touch a walking strip.
Only the pressure glazing is a separate, non-colliding render pass.
"""

from __future__ import annotations

from math import asin, cos, exp, pi, sin

from .forms import (
    BERRY,
    HONEY,
    ROCK,
    TEAL,
    TILE,
    WET,
    WHITE,
    bend,
    edge_offset,
    loop,
    plate,
    prolong,
    quarter,
    radial,
    revolved,
    ribbon,
    skin,
    tube,
)
from .light import fixtures

RIBS = (-15.33, -12.748, -9.541, -6.226, -3.047, 3.071, 6.182, 9.584, 13.315, 15.326)
PRIMARY = (0, 2, 4, 5, 7, 9)
BOW = 1.24


def centre(x):
    return 0.423 * sin((x + 4.0) * 0.238)


def reach(x):
    return 7.963 - 1.572 * abs(x / 15.4) ** 4


def crown(x):
    return (
        6.049
        + 4.107 * exp(-(((x + 3.478) / 8.75) ** 2))
        + 0.152 * cos(0.412 * x - 0.68)
        + 1.362 * exp(-(((x - 12.73) / 4.4) ** 2))
    )


def arc(x, v, dz=0.0):
    """A section is asymmetric across both the width and the span."""
    y = centre(x) + reach(x) * sin(BOW * v) / sin(BOW)
    eave = (
        3.754 + 0.455 * sin((x + 5) * 0.349) + 0.527 * v * cos(x * 0.232) + 0.236 * (1.0 - (x / 15.36) ** 2)
    )
    bow = (cos(BOW * v) - cos(BOW)) / (1.0 - cos(BOW))
    z = eave + (crown(x) - eave) * bow + 1.066 * v * (1.0 - v * v)
    z += 2.72 * exp(-(((x + 0.124) / 2.446) ** 2)) * abs(v) ** 3
    return x, y, z + dz


def station(x, y):
    return asin((y - centre(x)) * sin(BOW) / reach(x)) / BOW


def transom(i):
    return (-9.541, -6.226) if i in (0, 2) else (6.182, 9.584)


def anchor(i, x, y):
    """Underside of a task-light hanger. Matches the chord exactly."""
    a, b = transom(i)
    u = -x if i in (0, 2) else x
    v = -y if i < 2 else y
    s = (u - a) / (b - a)
    return (1.0 - s) * arc(a, station(a, v))[2] + s * arc(b, station(b, v))[2] - 0.252


def task_beam(p, hall, i):
    r = hall.rooms[i]
    f = next(fixtures(hall, i))
    y = r.sy * (f.y - 0.057)
    a, b = transom(i)
    start = arc(a, station(a, y), -0.23)
    end = arc(b, station(b, y), -0.23)
    p.beam(start, end, 0.147, p.slate, 0.21)
    p.beam((a, y, start[2] - 0.107), (b, y, end[2] - 0.107), 0.191, p.steel, 0.043)


def beamline(p, i):
    x = RIBS[i]
    main = i in PRIMARY
    # The lower chord widens at the bearings. Paired strips form the
    # returned edges of a single built-up web, rather than a solid fin.
    path = [j / 12.0 for j in range(-12, 13)]
    t = 0.254 if main else 0.118
    depths = [(0.357 + 0.239 * abs(v) ** 2) if main else 0.284 for v in path]

    def line(z, shift=0.0):
        return [(x + shift, y, h) for _, y, h in [arc(x, v, z) for v in path]]

    bend(p, line(-0.105), t, depths, p.slate)
    upper = prolong(edge_offset(line(-0.105), [0.5 * d - 0.021 for d in depths]), 0.047)
    lower = prolong(edge_offset(line(-0.105), [-0.5 * d for d in depths]), 0.029)
    bend(p, upper, t + 0.116, 0.117, WHITE)
    bend(p, lower, t + 0.058, 0.087, WHITE if main else p.steel)
    if main:
        for s in (-1.0, 1.0):
            tube(p, line(-0.144, t * 0.465 * s), 0.036, p.brass, 6)
    if i in (0, 9):
        offset = -0.172 if not i else 0.172
        # The eyes of the compression struts are visible on the end arch.
        for j in (-9, -6, -3, 0, 3, 6, 9):
            u, y, z = arc(x, j / 12.0)
            q = p.section(u + offset, y, z - 0.149)
            q.drum(0.0, 0.0, 0.0, 0.196, 0.196, 0.166, TILE, 12)
            q.drum(0.0, 0.0, 0.431 * offset, 0.126, 0.126, 0.118, p.steel, 10)
            q.drum(0.0, 0.0, 0.841 * offset, 0.069, 0.069, 0.081, TEAL if j else HONEY, 9)


def louvre(p, i, a, b):
    # Each end of a bay meets the same station exactly. Divide the
    # longer clerestory opening so it receives three panes per course.
    count = 12 if i == 4 else 4
    across = [a + (b - a) * j / count for j in range(count + 1)]
    high = i in (1, 2, 3, 7)
    for k in range(-12, 12):
        v = k / 12.0
        w = (k + 1) / 12.0
        mid = 0.5 * (v + w)
        rows = [[arc(x, t) for x in across] for t in (v, w)]
        if abs(mid) < 0.092 or abs(mid) > 0.827:
            slot = WHITE if abs(mid) < 0.12 else p.blue if (k in (-12, 11)) else p.timber
            skin(p, rows, 0.088, slot)
        elif (mid < -0.583 and high) or (mid > 0.666 and i % 3 == 0):
            skin(p, rows, 0.068, WHITE if i != 3 else p.steel)
        else:
            ribbon(p, rows, p.glass)
    # Seals around the glass are also the sliding guides for the lights.
    for v in (-10.0, -7.0, -1.0, 1.0, 7.0, 10.0):
        path = [arc(x, v / 12.0, -0.012) for x in across]
        bend(p, path, 0.111, 0.146 if abs(v) > 7 else 0.097, p.slate, along=(0.0, 0.0, 1.0))
    for s in (-1.0, 1.0):
        path = [arc(x, s, -0.062) for x in across]
        bend(p, path, 0.37, 0.173, WHITE, along=(0.0, 0.0, 1.0))
        bend(p, [arc(x, s, -0.311) for x in across], 0.215, 0.209, p.slate, along=(0.0, 1.0, 0.0))
        bend(p, [arc(x, s, -0.213) for x in across], 0.052, 0.196, p.brass, along=(0.0, 0.0, 1.0))
    # Openings for the two ground routes have the same underside as the
    # continuous pressure surface. A single closed sheet handles landings.
    skin(p, [[arc(x, j / 9.0) for x in across[::2]] for j in range(-9, 10)], 0.099, -1, True)


def abutment(p, i, s):
    x, y, z = arc(RIBS[i], s)
    q = p.moved(x, y)
    # Site drainage disappears below the hollow end casting. Taper the
    # back of the support to the vault, leaving the entire floor outside.
    r = 0.368 if i not in (4, 5) else 0.491
    q.drum(0.0, 0.0, 0.182, r, r, 0.317, ROCK, 12, True)
    loop(q, 0.956 * r, 0.26, 0.059, 0.071, p.brass, 12)
    path = [
        (0.0, 0.0, 0.232),
        (0.0, 0.041 * s, z * 0.31),
        (0.0, 0.116 * s, z * 0.686),
        (0.0, 0.0, z - 0.173),
        (0.0, -0.27 * s, z + 0.087),
    ]
    bend(
        q, path, [0.499, 0.314, 0.209, 0.25, 0.297], [0.517, 0.351, 0.237, 0.446, 0.501], p.slate, solid=True
    )
    for side in (-1.0, 1.0):
        bend(q, [(u + side * 0.136, v + 0.082 * s, h) for u, v, h in path], 0.136, 0.263, WHITE)
    q.drum(0.0, 0.0, 0.413, r * 0.827, r * 0.827, 0.142, p.steel, 12)
    # Split rain lance continues past the joint to the next high bay.
    u, v, w = arc(x, 0.745 * s, -0.148)
    tube(
        p,
        [(x, y, 0.673), (x, y - 0.094 * s, 1.457), (x, y - 0.298 * s, z - 0.472), (u, v, w)],
        0.082,
        p.brass,
        8,
    )


def branch(p, i):
    # Loads from the high side of each inner rib return to the illuminated
    # gatepost. Both shoulders are outboard of the 3.6 m street easement.
    sign = -1 if i in (0, 2) else 1
    front = -1 if i in (0, 1) else 1
    x = RIBS[4 if sign < 0 else 5]
    a, b, h = arc(x, station(x, front * 5.644), -0.172)
    path = [
        (3.051, 3.138, 0.303),
        (3.051, 3.184, 2.539),
        (3.051, 3.106, 4.292),
        (3.051, 3.22, 4.56 + (h - 4.56) * 0.159),
        (3.051, 3.562, 4.56 + (h - 4.56) * 0.439),
        (3.051, 4.277, 4.56 + (h - 4.56) * 0.736),
        (a * sign, abs(b), h),
    ]
    q = p.moved(3.051, 3.138)
    revolved(
        q, [(0.024, 0.522), (0.169, 0.559), (0.333, 0.515), (0.636, 0.414), (0.761, 0.286)], TILE, 12, True
    )
    loop(q, 0.505, 0.283, 0.078, 0.064, TEAL, 14)
    bend(
        p,
        path,
        [0.767, 0.452, 0.37, 0.359, 0.33, 0.29, 0.324],
        [0.758, 0.562, 0.517, 0.473, 0.406, 0.286, 0.348],
        p.slate,
        solid=True,
    )
    for side in (-1.0, 1.0):
        bend(p, [(x + side * 0.202, y - 0.035, z) for x, y, z in path], 0.164, 0.332, WHITE)
    q.drum(0.0, 0.0, 0.691, 0.373, 0.373, 0.178, p.brass, 14)
    # Narrow pulse diffuser faces across the main lane.
    q.box(0.0, -0.243, 2.377, 0.21, 0.19, 2.399, TILE, False, 0.04)
    q.box(0.0, -0.341, 2.376, 0.056, 0.067, 1.795, TEAL)
    q.box(0.0, -0.067, 4.286, 0.619, 0.557, 0.147, p.brass, False, 0.085)
    cistern(p, i)


def build(p, hall):
    for i in range(len(RIBS)):
        beamline(p, i)
        if i in PRIMARY:
            for s in (-1.0, 1.0):
                abutment(p, i, s)
    for i, (a, b) in enumerate(zip(RIBS, RIBS[1:])):
        louvre(p, i, a, b)
    for i, r in enumerate(hall.rooms):
        task_beam(p, hall, i)
        branch(quarter(p, r), i)
    dorsal(p)
    gateway(p)
    sails(p)
    from .flumes import channels

    channels(p)
    from .orchid import orchid

    orchid(p)


def dorsal(p):
    """A weather vane the length of a shop. Taper the metal to a blade."""
    # The sill follows the crown over the wide-span centre. Return the
    # tip to the ribs at each end with wedges instead of a horizontal cap.
    fins = [
        (-11.56, 8.04, 0.14),
        (-9.17, 9.289, 0.394),
        (-6.323, 10.222, 0.645),
        (-3.96, 10.798, 0.883),
        (-1.559, 10.939, 0.734),
        (1.96, 10.431, 0.566),
        (4.33, 9.118, 0.386),
        (6.123, 7.372, 0.197),
    ]

    def contour(x, z, r):
        y = centre(x)
        return [
            (x, y - r, z - 0.168),
            (x, y + r, z - 0.168),
            (x, y + r, z + 0.017),
            (x, y + 0.56 * r, z + 0.089),
            (x, y - 0.56 * r, z + 0.089),
            (x, y - r, z + 0.017),
        ]

    p.loft([contour(*r) for r in fins], p.slate, True)
    for s in (-1.0, 1.0):
        tube(p, [(x, centre(x) + r * s, z + 0.015) for x, z, r in fins], 0.061, WHITE, 8)
        tube(p, [(x, centre(x) + r * s, z - 0.137) for x, z, r in fins], 0.041, TEAL, 6)
        for j, (x, z, r) in enumerate(fins[1:-1]):
            q = (x, centre(x) + s * r * 0.843, z - 0.081)
            v = 0.21 if j in (2, 3) else 0.076
            w = arc(x, v * s, -0.133)
            p.beam(q, w, 0.161, p.steel, 0.187)
    # Raised vanes rotate along the split crest, stepping down to the
    # wing like the open scales of a cone.
    for i, (x, z, base, width) in enumerate(
        (
            (-6.47, 10.723, 9.733, 1.197),
            (-5.388, 11.132, 10.155, 1.312),
            (-4.195, 11.392, 10.448, 1.326),
            (-2.981, 11.5, 10.578, 1.391),
            (-1.686, 11.476, 10.738, 1.197),
            (-0.553, 11.386, 10.724, 0.986),
            (0.446, 11.206, 10.569, 0.834),
        )
    ):
        q = p.moved(x, centre(x))
        # Front of the blade is thick and rounded, lifted towards the tail.
        u = 0.429 * width
        profile = [(-0.42, base), (-0.125, base - 0.069), (0.716, z - 0.111), (0.689, z), (0.031, z - 0.083)]
        plate(q.elevation(), profile, -0.086, 0.086, WHITE if i % 3 else p.steel, True)
        for s in (-1, 1):
            q.beam((-0.151, 0.0, base), (0.47, s * u, z - 0.224), 0.099, p.slate, 0.082)
            q.beam((0.47, s * u, z - 0.224), (0.621, 0.0, z - 0.162), 0.095, p.brass, 0.053)


def gateway(p):
    # Smooth the front lip at both ends of the high central portal and
    # let the ribs flare out in plan. Keep the crown open to the sky.
    a, b = RIBS[4:6]
    for side in (-1.0, 1.0):

        def points(dz):
            curve = []
            for j in range(15):
                x = a + (b - a) * j / 14.0
                x, y, z = arc(x, side)
                curve.append((x, y + side * 0.246, z + dz))
            return curve

        bend(p, points(-0.128), 0.133, 0.316, p.slate, along=(0.0, 1.0, 0.0), solid=True)
        bend(p, points(0.0), 0.218, 0.173, WHITE, along=(0.0, 1.0, 0.0))
        tube(p, points(-0.239), 0.064, p.brass, 8)
        for u, v in zip(points(-0.101)[1:-1:2], points(-0.101)[2:-1:2]):
            p.beam(u, v, 0.084, TEAL)
        for j in (0, 3, 7, 10, 14):
            x, y, z = points(-0.151)[j]
            p.beam((x, y, z), (x, y - 0.531 * side, z + 0.115), 0.089, p.steel, n=6)
        # Tension fans bring the next span to the same upper chord.
        for i, x in ((3, -1.88), (6, 1.88)):
            end = RIBS[i]
            source = RIBS[4 if x < 0.0 else 5]
            y = arc(source, side)[1]
            pier = (source, y, 0.66 * arc(source, side)[2])
            for j in range(5):
                t = 0.711 + 0.058 * j
                target = arc(end, side * t, -0.117)
                p.beam(pier, target, 0.078 if j else 0.121, p.brass if j else p.slate, n=6)


def sails(p):
    """Counterbalanced flaps, staggered to put shade on the pots below."""
    for i, (a, b) in enumerate(zip(RIBS, RIBS[1:])):
        # Lamellae only on the hot side of selected bays. Do not tile
        # the complete roof with the same ventilation machinery.
        s = (1.0, -1.0, 1.0, -1.0, 0.0, 1.0, 1.0, -1.0, 1.0)[i]
        if s == 0.0:
            continue
        bays = 5 if i in (0, 7) else 4
        for k in range(bays):
            step = (b - a) / bays
            left = a + (k + 0.176) * step
            right = left + 0.826 * step
            dip = 0.197 + 0.094 * cos(i * 0.83 + k * 0.731)
            rise = (0.437 if i != 3 else 0.213) + 0.295 * sin(k * 0.73)
            start = 0.847 - 0.092 * sin(k * 0.487)
            sections = []
            for j in range(7):
                t = j / 6.0
                v = s * (start * (1.0 - t) + dip * t)
                z = 0.067 + rise * sin(0.84 * pi * t)
                inset = step * (0.069 + 0.323 * t * t)
                sections.append([arc(x, v, z) for x in (left + inset, right - inset)])
            # Increasing v with increasing row index gives +Z.
            skin(p, sections[::-1] if s > 0 else sections, 0.064, WHITE if (i + k) % 5 else p.steel)
            tube(p, [row[0] for row in sections], 0.036, p.brass, 6)
            x = 0.5 * (left + right)
            p.beam(arc(x, s * start, -0.069), arc(x, s * start, 0.076), 0.105, p.slate)
            p.beam(arc(x, s * dip, -0.119), arc(x, s * dip, 0.093 + rise * sin(0.84 * pi)), 0.096, p.steel)
    # Narrow web of cross bracing between the primary bows.
    for i in (0, 2, 4, 6, 8):
        a, b = RIBS[i : i + 2]
        for s in (-1.0, 1.0):
            for left, right in ((a, b), (b, a)):
                path = [
                    arc(left + (right - left) * t * 0.1, s * (0.12 + 0.045 * t), -0.093) for t in range(11)
                ]
                tube(p, path, 0.027, p.steel, 5)


def cistern(p, i):
    """Hinged ceramic collar over each pressure gauge on the inner supports."""
    q = p.moved(3.051, 3.162, yaw=-90.0).elevation(y=-0.063, z=1.487)
    dye = (p.blue, BERRY, p.brass, WET)[i]
    # The side fascias taper into the casting. A capillary in their
    # rebate curls down to a small inspection well above the labourer.
    plate(
        q,
        [
            (-0.188, -0.134),
            (-0.103, -0.341),
            (0.075, -0.356),
            (0.157, -0.133),
            (0.151, 0.239),
            (0.082, 0.497),
            (-0.081, 0.434),
            (-0.17, 0.329),
        ],
        0.205,
        0.316,
        WHITE,
    )
    q.drum(0.0, 0.0, 0.302, 0.184, 0.184, 0.083, p.slate, 16)
    loop(q, 0.138, 0.361, 0.045, 0.051, p.brass, 16)
    q.drum(0.0, 0.0, 0.345, 0.122, 0.122, 0.063, dye, 16)
    t = 51.0 * i + 27.0
    arm = radial(q, 0.0, 0.0, t)
    arm.box(0.0, -0.043, 0.38, 0.021, 0.119, 0.022, TEAL if i % 2 else HONEY)
    arm.drum(0.0, 0.0, 0.386, 0.031, 0.031, 0.023, p.steel, 9)
    for a in range(0, 255, 36):
        radial(q, 0.0, 0.0, a - 35.0).box(0.0, -0.095, 0.373, 0.014, 0.029, 0.012, WHITE)
    from .leaves import cubic

    tube(
        q,
        cubic((0.0, 0.14, 0.297), (0.0, 0.287, 0.451), (0.112, 0.442, 0.369), (0.0, 0.581, 0.117), 9),
        0.031,
        p.brass,
        7,
    )
    tube(
        q,
        cubic((0.0, -0.151, 0.304), (0.0, -0.476, 0.317), (0.0, -0.593, 0.368), (0.0, -0.822, 0.27), 8),
        0.036,
        p.slate,
        8,
    )
    q.box(0.0, -0.458, 0.267, 0.152, 0.103, 0.199, p.brass, False, 0.03)
    q.drum(0.0, -0.458, 0.372, 0.042, 0.042, 0.033, TILE, 9)
