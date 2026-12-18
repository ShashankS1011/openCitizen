"""Foundry overhead services, fixed bearings and catenary drops.

Nothing crosses an opening under the safety height. The catenary
geometry is static. No active wire, moving child or cable actor is used.
"""

from __future__ import annotations

import math

from .courtcity.fabric import pair, bend
from .stair_court_rig import STONE, tasklight, lamp, duct


def upright(p, c, side):
    h = c.bridge + 3.282
    skin = p.timber if c.bath else p.graphite
    trim = p.brass if c.bath else p.steel
    # These sit outside the guard. Its inside grip and walking clearance
    # remain continuous from the first stair to the turn onto the bridge.
    for j, x in enumerate((-7.278, -4.925, -1.095)):
        q = p.moved(x=x, y=2.004)
        width = 0.14 if j == 0 else 0.159
        q.box(0.0, 0.0, h * 0.5, width, 0.143, h, skin, True, cut=0.034)
        q.box(0.0, -0.061, 0.5 * h, 0.071, 0.041, h - 0.213, trim)
        q.box(0.0, 0.0, 0.227, width + 0.091, 0.181, 0.428, p.armour, True, cut=0.029)
        q.box(0.0, -0.004, 0.347, width + 0.101, 0.183, 0.116, trim, cut=0.031)
        q.box(0.0, 0.0, h - 0.307, 0.259, 0.387, 0.639, skin, True, cut=0.051)
        q.box(0.0, -0.069, h - 0.359, 0.27, 0.296, 0.091, trim, cut=0.029)
        q.beam((0.0, 0.0, h - 0.683), (0.0, 0.663, h - 0.061), 0.117, trim, 0.119)
        q.box(0.0, 0.279, h - 0.041, 0.383, 0.994, 0.107, p.armour)
        if j == 0:
            q.beam((0.0, 0.0, h - 0.969), (-1.141, 0.0, h - 0.113), 0.101, skin, 0.101)
            q.box(0.0, 0.0, h - 1.083, 0.213, 0.254, 0.301, trim)
        if j == 1:
            q.box(0.0, -0.036, h - 1.477, 0.217, 0.189, 1.078, p.blue if c.bath else p.oxide)
            q.box(0.0, -0.122, h - 1.566, 0.069, 0.039, 0.511, p.lit if c.bath else p.cyan)
            for a in pair(q):
                a.beam((0.0, 0.0, h - 0.786), (0.866, 0.0, h - 0.063), 0.122, skin)
    # A small lintel over the entrance instead of an invisible bearing.
    hint = p.moved(-8.093, 2.043, 3.533 if c.bath else 3.642)
    hint.box(0.0, 0.0, 0.0, 1.673, 0.328, 0.232, skin, True, cut=0.031)
    hint.box(0.0, -0.111, 0.049, 1.753, 0.183, 0.079, trim)
    if c.bath:
        a = hint.moved(z=-0.017)
        for q in pair(a, x=0.651):
            q.box(0.0, -0.016, -0.184, 0.109, 0.164, 0.457, p.timber)
            q.beam((0.0, 0.0, -0.342), (-0.439, 0.0, 0.0), 0.066, p.brass)
    else:
        tasklight(hint.moved(y=0.078, z=-0.131), 1.19, p.white if side > 0 else p.lit, p.graphite)


def terminal(p, x, y, z, metal):
    """Cleat set into the lip of the canopy, facing into the alley."""
    a = p.moved(x=x, y=y, z=z, yaw=180.0 if y < 0 else 0.0)
    a.box(0.0, 0.106, 0.0, 0.206, 0.387, 0.287, metal, cut=0.033)
    a.box(0.0, -0.093, 0.0, 0.159, 0.198, 0.197, p.graphite, cut=0.033)
    a.elevation(y=-0.093).drum(0.0, 0.0, 0.091, 0.067, 0.067, 0.083, p.steel, 8)


def sag(p, a, b, fall, r, slot, joints=12):
    """A two-point flexible run. Return real mesh stations for the clamps."""
    span = math.dist(a, b)
    k = 4.0 * fall / span
    pts = []
    for i in range(joints + 1):
        t = i / joints
        h = fall * (math.cosh(k) - math.cosh((2 * t - 1) * k)) / (math.cosh(k) - 1.0)
        pts.append((a[0] * (1 - t) + b[0] * t, a[1] * (1 - t) + b[1] * t, a[2] * (1 - t) + b[2] * t - h))
    bend(p, pts, r * 2.0, r * 2.0, slot, along=(1.0, 0.0, 0.0), sides=6)
    return pts


def exchange(p, c):
    """Hot feed and compressed air on flanged box-section brackets."""
    q = p.moved(x=-4.829, z=c.bridge + 2.783)
    for s in (-1, 1):
        a = q.moved(y=1.873 * s, yaw=180.0 if s < 0 else 0.0)
        a.box(0.0, 0.006, 0.133, 0.814, 0.313, 1.134, p.graphite, True, cut=0.062)
        a.box(0.0, -0.159, 0.228, 0.711, 0.144, 0.711, p.oxide, cut=0.066)
        a.box(0.0, -0.198, -0.216, 0.844, 0.171, 0.139, p.steel)
        a.beam((0.0, 0.0, -0.272), (0.0, -0.868, 0.151), 0.197, p.steel, 0.173)
        a.elevation(y=-0.213, z=0.157).drum(0.0, 0.0, 0.0, 0.197, 0.197, 0.121, p.armour, 13)
    q.box(0.0, 0.0, 0.04, 0.681, 3.671, 0.149, p.graphite, True)
    for a in pair(q, x=0.277):
        a.box(0.0, 0.0, 0.057, 0.111, 3.739, 0.234, p.armour)
        a.box(0.0, 0.0, -0.083, 0.181, 3.648, 0.086, p.steel)
        a.box(0.0, 0.0, 0.193, 0.186, 3.733, 0.081, p.weathered)
    for x, r, z, skin in ((-0.112, 0.137, 0.341, p.oxide), (0.157, 0.076, 0.307, p.steel)):
        pts = [
            (x, 2.101, z + 0.237),
            (x, 1.609, z + 0.237),
            (x, 1.269, z),
            (x, -1.269, z),
            (x, -1.609, z + 0.237),
            (x, -2.101, z + 0.237),
        ]
        duct(q, pts, r, skin, (1.0, 0.0, 0.0), 12, True)
        for u in (-1.026, 0.0, 1.026):
            a = q.moved(x, u, z)
            a.elevation().drum(0.0, 0.0, 0.0, r + 0.039, r + 0.039, 0.107, p.graphite, 12)
            a.box(0.0, 0.0, -0.5 * (z - 0.213), 0.122, 0.112, z - 0.164, p.armour)
    q.box(0.0, 0.0, -0.073, 0.466, 2.021, 0.227, p.graphite, cut=0.076)
    q.box(0.0, 0.0, -0.161, 0.321, 1.883, 0.146, p.steel, cut=0.058)
    q.box(0.0, 0.0, -0.237, 0.213, 1.622, 0.054, p.lit, cut=0.049)
    # A lower cable tray provides the diagonal glimpse from the stair.
    low = q.moved(x=-0.52, z=0.087)
    for j in (0, 1):
        a = sag(
            low,
            (0.0, -1.799, 0.131),
            (0.0, 1.799, 0.131),
            0.419 + 0.145 * j,
            0.032,
            p.armour if j else p.graphite,
        )
        for k in (2, 8):
            low.elevation(*a[k]).drum(0.0, 0.0, 0.0, 0.051, 0.051, 0.147, p.steel, 8)
    for s in (-1.0, 1.0):
        low.box(0.114, s * 1.819, 0.131, 0.446, 0.168, 0.197, p.oxide)


def line(p, c):
    """A fan of suspended cables from staggered conduit heads."""
    z = c.bridge + 3.092
    a0 = 3.129 if not c.bath else -3.193
    a1 = 6.379 if not c.bath else -6.401
    for i in range(3 if not c.bath else 2):
        x0 = a0 - 0.331 * i
        x1 = a1 - 0.347 * i
        z0 = z - 0.099 * i
        z1 = z - 0.04 + 0.064 * i
        terminal(p, x0, -1.868, z0, p.timber if c.bath else p.oxide)
        terminal(p, x1, 1.868, z1, p.timber if c.bath else p.steel)
        fall = (1.071, 0.83, 1.59)[i] if not c.bath else (0.721, 1.339)[i]
        pts = sag(p, (x0, -1.755, z0), (x1, 1.755, z1), fall, 0.026 if i else 0.036, p.graphite)
        if c.bath and i == 1:
            for j, u in enumerate((3, 6, 9)):
                lamp(p.moved(*pts[u]), (0.331, 0.192, 0.464)[j], (0.117, 0.164, 0.111)[j], p.lit)
        elif i == 0:
            for u in (3, 6, 9):
                a = p.moved(*pts[u])
                a.box(0.0, 0.0, 0.0, 0.144, 0.103, 0.102, p.brass if c.bath else p.armour)
                if not c.bath:
                    a.box(0.0, 0.0, -0.087, 0.092, 0.063, 0.117, p.graphite)
                    a.box(0.0, 0.0, -0.144, 0.093, 0.062, 0.056, p.white)


def bath_pipe(p, c):
    """Polished water feed on a rising bronze arch over the thermal street."""
    x = 3.837
    q = p.moved(x=x, z=c.bridge + 2.511)
    for sign in (-1, 1):
        a = q.moved(y=1.856 * sign, yaw=180.0 if sign < 0 else 0.0)
        a.box(0.0, 0.0, 0.211, 0.539, 0.306, 0.962, p.timber, True, cut=0.091)
        a.box(0.0, -0.134, 0.311, 0.62, 0.213, 0.281, STONE)
        a.box(0.0, -0.221, 0.353, 0.703, 0.147, 0.121, p.brass)
        a.beam((0.0, 0.0, -0.418), (0.0, -0.517, 0.216), 0.097, p.timber)
    main = [(0.0, -1.886 + 3.772 * j / 14, 0.403 * math.sin(math.pi * j / 14)) for j in range(15)]
    bend(q, main, 0.376, 0.139, p.timber, solid=True, along=(1.0, 0.0, 0.0))
    for a in pair(q, x=0.154):
        bend(a.moved(z=-0.053), main, 0.064, 0.066, p.brass, along=(1.0, 0.0, 0.0))
    # The cap stays level between two elbow housings.
    q.box(0.0, 0.0, 0.611, 0.397, 3.643, 0.189, p.blue, True, cut=0.047)
    for j in range(1, 14):
        a = q.moved(*main[j])
        rise = 0.548 - main[j][2]
        a.box(0.0, 0.0, rise * 0.5, 0.204, 0.081, rise + 0.067, p.brass)
    for a in pair(q, x=0.098):
        a.beam((0.0, -1.948, 0.728), (0.0, 1.948, 0.728), 0.151, p.brass, n=10)
        for j in (-1.333, -0.586, 0.631, 1.317):
            a.elevation(y=j, z=0.731).drum(0.0, 0.0, 0.0, 0.101, 0.101, 0.127, p.timber, 10)
    lamp(q.moved(z=0.379), 0.387, 0.251, p.lit)


def build(p, c):
    if c.bath:
        bath_pipe(p, c)
    else:
        exchange(p, c)
    line(p, c)
