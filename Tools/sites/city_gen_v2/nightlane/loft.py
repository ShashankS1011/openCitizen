"""Attached upper storeys. The wrap-around envelope is different on each level.

The short 4 m modules seat on the shallowest ventilation sheds. Long units
trade footprint for real walkable galleries, continuous rails and soffits.
"""

from __future__ import annotations

from random import Random

from .catalogue import LOFTS, UPPER, BAYS, PREFIX
from . import shell, plant, rain, wash, nursery, bays, sills
from .metal import BULB, cubic, louvres, radial, strip


def _enclosure(m, w, d, finish, index):
    shell.roof(m, w, d, UPPER, host=False)
    for s in (-1.0, 1.0):
        shell.sidewall(m, s, w, d, 0.0, 3.312, finish, index + int(s))
        for y in (0.146, d - 0.146):
            x = s * (0.5 * w - 0.152)
            m.box(x, y, 1.617, 0.246, 0.261, 3.276, m.graphite, cut=0.038)
            for z in (0.219, 3.09):
                m.box(x, y, z, 0.283, 0.284, 0.154, finish, cut=0.052)
    m.box(0.0, d * 0.5, 0.049, w - 0.045, d - 0.024, 0.129, m.graphite, cut=0.039)
    m.solid(0.0, d * 0.5, 1.645, w - 0.052, d - 0.024, 3.334)
    m.box(0.0, 0.132, 1.639, w - 0.292, 0.257, 3.199, m.tire)
    b = m.moved(y=d - 0.328, yaw=180.0).elevation()
    b.box(0.0, 1.653, -0.049, w - 0.351, 3.226, 0.116, m.tire)
    span = w - 0.639
    n = int(w / 2)
    pitch = span / n
    for i in range(n):
        x = (i + 0.5 - 0.5 * n) * pitch
        q = b.moved(x, 1.689)
        if (i + index) % 3 == 0 or (index == 1 and i == 1):
            sills.return_air(q, pitch, index, finish)
        elif (i + index) % 3 == 1:
            # Rising blind at the rear service hatch. The unoccupied locker
            # gets frosted glass instead of an apparent furnished room.
            q.plate(pitch - 0.079, 2.282, 0.05, m.graphite)
            if index == 3:
                q.box(0.0, 0.276, 0.045, pitch - 0.239, 1.37, 0.033, m.lit, cut=0.041)
            else:
                room, blind = BAYS[PREFIX + list(LOFTS)[index]][int(index == 4 and i > 0)]
                bays.inset(q.moved(y=0.276), pitch - 0.239, 1.37, 0.074, room, blind)
            # Within this branch (index+i)%3 is constant. Pick independent
            # stop positions for the two windows at the back of the walk-up.
            slats = (2, 5, 3, 6, 1 if not i else 4)[index]
            for j in range(slats):
                q.box(0.0, 0.929 - 0.127 * j, 0.104, pitch - 0.176, 0.069, 0.083, finish)
            sills.rear(q, pitch, index)
            for x0 in (-0.286, 0.261) if index in (0, 2) else (-0.33, 0.14):
                q.box(x0 * pitch, 0.313, 0.069, 0.076, 1.562, 0.206, m.steel)
            louvres(q.moved(y=-0.793, z=0.039), pitch - 0.176, 0.531, m.graphite, depth=0.065, count=6)
        else:
            q.plate(pitch - 0.079, 2.314, 0.043, finish)
            plant.lock(q.moved(y=0.299, z=0.041), pitch - 0.341, 1.424, m.graphite, vents=True, tag=m.steel)
            for x1 in (-1.0, 0.0, 1.0):
                plant.downspout(q.moved(0.288 * x1, -1.136, 0.031), 0.844, 0.111, m.bronze, kick=x1 * 0.179)
    for h, diam, slot in (
        (0.21, 0.167, m.graphite),
        (0.409, 0.079, m.bronze),
        (2.947, 0.127, m.steel),
        (3.094, 0.084, m.graphite),
    ):
        b.beam((-0.464 * w, h, 0.112), (0.464 * w, h, 0.112), diam, slot, n=8)
    for i in range(n + 1):
        q = b.moved((i - 0.5 * n) * pitch)
        q.box(0.0, 1.67, 0.099, 0.083, 3.006, 0.204, m.graphite)
        for z in (0.32, 3.024):
            q.box(0.0, z, 0.139, 0.129, 0.361, 0.158, finish, cut=0.031)
    # Drop lines at two corners make the returns visible from below.
    for side in (-1.0, 1.0):
        g = m.moved(side * (w * 0.5 - 0.124), 0.028, 0.0)
        g.box(0.0, 0.0, 1.562, 0.129, 0.136, 3.143, m.graphite, cut=0.036)
        g.box(0.0, -0.057, 1.561, 0.066, 0.091, 2.733, finish, cut=0.016)


def _lattice(q, w, h, finish, settings, *, panes=4):
    """Lit working bay with a central gap, slats and independently inset panes."""
    q.plate(w, h, 0.041, q.graphite, 0.119, n=3)
    room, blind = settings
    bays.inset(q, w - 0.167, h - 0.181, 0.077, room, blind)
    pitch = (w - 0.107) / panes
    for i in range(panes):
        x = (i + 0.5 - 0.5 * panes) * pitch
        q.box(x, -0.131 * h, 0.086, pitch - 0.036, 0.047, 0.061, finish)
        count = (4, 1, 0, 2, 3, 1, 0)[(i + room) % 7]
        for k in range(count):
            q.box(x, h * 0.45 - (k + 0.5) * h / 11.0, 0.099, pitch - 0.028, h * 0.062, 0.084, q.graphite)
        q.box(x - 0.5 * pitch, 0.0, 0.041, 0.061, h - 0.088, 0.167, finish)
    q.banding(w - 0.021, h - 0.021, 0.078, 0.161, finish, 0.112, 3)
    q.moved(z=0.143).banding(w - 0.028, h - 0.026, 0.027, 0.027, q.steel, 0.114, 3)


def galley(m, w, d, e):
    _enclosure(m, w, d, m.cobalt, 0)
    # Bowed canteen bay. Five subtly different panes are seen through
    # a flared reveal, with copper verticals at the mullions.
    centre = m.moved(-0.449, 0.0, 1.682)
    centre.solid(0.0, -0.301, 0.042, 2.657, 0.682, 2.748, cut=0.116)
    for z in (-1.241, 1.271):
        centre.taper(
            0.0,
            -0.212,
            z,
            2.72,
            1.032,
            0.24,
            ((-0.126, 0.086), (-0.088, 0.0), (0.052, 0.0), (0.164, 0.094)),
            m.graphite,
            n=4,
        )
        centre.box(0.0, -0.703, z, 2.163, 0.086, 0.088, m.steel, cut=0.043)
    q = centre.elevation(y=-0.467)
    _lattice(q, 2.444, 2.391, m.cobalt, BAYS["nl41_galley"][1], panes=5)
    for side in (-1.0, 1.0):
        g = centre.moved(side * 1.249, -0.216)
        g.box(0.0, 0.0, 0.0, 0.146, 0.665, 2.406, m.graphite, cut=0.045, segments=2)
        g.box(0.0, 0.0, 0.0, 0.189, 0.36, 2.043, m.lit, cut=0.047)
        for z in (-0.874, 0.262, 0.61):
            g.box(0.0, 0.0, z, 0.226, 0.471, 0.091, m.steel)
        centre.drum(side * 1.042, -0.714, 0.0, 0.046, 0.046, 2.589, m.bronze, 9)
    for i in (-1.0, 1.0):
        x = 0.862 * i
        m.beam((x - 0.454, 0.016, 0.119), (x - 0.454, -0.639, 0.472), 0.092, m.steel)
    m.box(1.334, -0.09, 1.659, 0.781, 0.218, 3.263, m.cobalt, cut=0.054)
    for h in (0.851, 1.788):
        plant.cooler(m.elevation(1.331, -0.198, h), 0.69, 0.854, m.steel, tell=m.jade)
    plant.lock(m.elevation(1.331, -0.197, 2.748), 0.693, 0.718, m.graphite, vents=True, tag=m.steel)
    for x in (1.167, 1.417):
        m.cable(
            cubic(
                (x, -0.284, 0.574), (x, -0.42, 0.133), (x - 0.551, -0.227, 0.289), (x - 0.677, 0.034, 0.102)
            ),
            0.048,
            m.bronze,
        )
    m.box(0.0, 0.012, 3.233, 3.876, 0.249, 0.248, m.graphite, cut=0.027)
    sills.galley(m)
    strip(centre.moved(0.0, -0.43, -1.361).pitched(180.0), "window", 1.976, m.warm, BULB, 735, 3.101)


def silk(m, w, d, e):
    _enclosure(m, w, d, m.red, 1)
    # Drying loft. The cloth and weighted lower hems sit on a pair of
    # tracks in front of the return, with tiny warm gaps between them.
    q = m.elevation(0.483, 0.012, 1.91)
    _lattice(q, 2.433, 2.081, m.graphite, BAYS["nl41_silk"][1], panes=3)
    q = m.moved(0.479, -0.33, 2.809)
    q.beam((-1.207, 0.0, 0.0), (1.211, 0.0, 0.0), 0.048, m.steel, n=8)
    for s in (-1.0, 1.0):
        x = s * 1.118
        q.box(x, 0.149, 0.0, 0.052, 0.444, 0.082, m.graphite)
        q.drum(x, 0.0, 0.0, 0.063, 0.063, 0.111, m.steel, 8)
    rng = Random(290)
    for i, slot in enumerate((m.wine, m.linen, m.indigo, m.wine)):
        wash._cloth(
            q.moved(-0.776 + i * 0.509, 0.0, rng.uniform(-0.003, 0.003), yaw=rng.uniform(-5.0, 5.0)),
            0.0,
            rng.uniform(0.578, 1.5),
            slot,
            i,
        )
    # Two independent sash tracks with a half-lowered folded drop.
    p = m.elevation(-1.296, 0.021, 1.681)
    plant.ribs(p, 0.843, 2.973, m.graphite, steps=16, thick=0.117, offset=0.108)
    for i in (-1.0, 1.0):
        plant.downspout(p.moved(0.284 * i, -1.424, 0.097), 2.876, 0.079, m.bronze)
    for i in range(7):
        p.box(0.0, -1.127 + 0.374 * i, 0.189, 0.786, 0.051, 0.079, m.steel, cut=0.016)
    for h in (0.233, 0.523, 3.128):
        m.beam((-1.91, -0.116, h), (1.91, -0.116, h), 0.116, m.graphite, n=8)
    for i in range(3):
        q = m.elevation(-0.351 + i * 0.836, 0.008, 0.464)
        louvres(q, 0.796, 0.623, m.red, count=6, depth=0.134)
    m.solid(1.454, -0.154, 1.246, 0.568, 0.327, 2.494)
    m.solid(0.0, -0.076, 1.629, 3.587, 0.169, 2.948)
    sills.silk(m)
    strip(m.elevation(0.481, -0.078, 3.12), "shade", 1.841, m.rose)


def _gallery(m, w, d, e, skin, tone, variant):
    """Open, load-bearing edge. The channel at the front is a real landing."""
    _enclosure(m, w, d, skin, variant)
    width = w - 0.106
    m.box(0.0, -0.408, 0.079, width, 2.0 * (e - 0.449), 0.19, m.graphite, cut=0.079)
    projection = e - 0.059
    m.box(0.0, -projection * 0.5, 0.176, width - 0.071, projection, 0.077, m.deck, cut=0.041)
    m.solid(0.0, -projection * 0.5, 0.096, width - 0.056, projection, 0.237, cut=0.041)
    lip = -projection + 0.064
    m.box(0.0, lip, 0.08, width - 0.091, 0.166, 0.174, skin, cut=0.028)
    m.box(0.0, lip - 0.074, 0.039, width - 0.144, 0.037, 0.049, m.steel, cut=0.008)
    # A fine unbroken guard and turned returns at both ends. The deck
    # edge is clear along its whole run behind the guard.
    n = round(w / 0.99)
    plant.rails(m, -w * 0.5 + 0.18, w * 0.5 - 0.18, lip, 0.181, 1.103, m.steel, rod=0.041, count=n)
    m.solid(0.0, lip, 0.737, w - 0.253, 0.087, 1.153)
    for i in range(n):
        x = (i + 0.5 - n * 0.5) * (w - 0.36) / n
        if (i + variant) % 3 == 1:
            m.box(x, lip, 0.617, 0.611, 0.051, 0.616, skin, cut=0.021)
            m.box(x, lip - 0.021, 0.462, 0.517, 0.024, 0.041, tone)
        else:
            m.beam((x - 0.369, lip, 0.339), (x + 0.371, lip, 1.289), 0.028, m.graphite)
    for s in (-1.0, 1.0):
        end = m.moved(x=s * (w * 0.5 - 0.179), yaw=90.0)
        plant.rails(end, lip + 0.086, 0.04, 0.0, 0.181, 1.103, m.steel, rod=0.041, count=1)
        end.solid(lip * 0.486, 0.0, 0.738, -lip + 0.042, 0.089, 1.153)
        x = s * (w * 0.5 - 0.172)
        m.box(x, lip, 1.712, 0.138, 0.152, 3.216, skin, True, cut=0.023)
        m.beam((x, lip, 3.149), (x, 0.041, 3.149), 0.139, m.graphite)
    # Roof over the gallery, with a separate collision plate and end gutters.
    m.box(0.0, -projection * 0.492, 3.339, width, projection + 0.014, 0.164, m.graphite, cut=0.062)
    m.box(0.0, lip, 3.399, width - 0.019, 0.151, 0.143, skin, cut=0.026)
    m.solid(0.0, -projection * 0.488, 3.337, width - 0.012, projection + 0.008, 0.184)
    m.beam((-0.5 * w + 0.15, lip - 0.083, 3.373), (0.5 * w - 0.15, lip - 0.083, 3.373), 0.051, tone, n=6)
    for j in range(n):
        x = (j + 0.5 - n * 0.5) * (w - 0.36) / n
        m.box(x, -projection * 0.491, 3.178, 0.081, projection - 0.048, 0.203, m.graphite)
    strip(m.moved(0.0, -0.479, 3.246).pitched(180.0), "loft", 1.28, m.warm)
    return lip


def arcade(m, w, d, e):
    lip = _gallery(m, w, d, e, m.bronze, m.jade, 2)
    # Rolled arches around a public arcade. Openwork in the crown leaves
    # a mesh of warm and cool reflections between the metal strips.
    for i in range(3):
        x = (i - 1) * 1.876
        q = m.elevation(x, lip, 2.089)
        arch = radial(0.0, 180.0, 0.943, 17, 0.0, ry=0.901)
        q.cable(arch, 0.121, m.bronze, 8)
        crest = radial(1.0, 179.0, 0.893, 19, 0.05, ry=0.863)
        q.cable(crest, 0.036, m.jade if i == 1 else m.warm, 7)
        for j in range(-2, 3):
            u = 0.293 * j
            h = 0.901 * max(0.0, 1.0 - (u / 0.943) ** 2) ** 0.5
            q.box(u, 0.5 * (h + 1.15), 0.0, 0.037, 1.213 - h, 0.047, m.graphite)
        p = m.elevation(x, 0.011, 1.728)
        _lattice(p, 1.74, 2.417, m.bronze, BAYS["nl41_arcade"][1 + i], panes=2)
    for i in range(4):
        x = (i - 1.5) * 1.876
        m.drum(x, lip, 1.192, 0.077, 0.077, 1.849, m.graphite, 12)
        for z in (1.943, 2.085):
            m.drum(x, lip, z, 0.101, 0.101, 0.067, m.steel, 12)
    for s in (-1.0, 1.0):
        x = s * 1.946
        rain.caged(m.moved(x, -0.687, 2.756), m.warm, 1)
        m.box(x, -0.692, 3.204, 0.066, 0.074, 0.276, m.bronze)
    m.solid(0.0, -0.065, 1.629, w - 0.172, 0.16, 3.169)
    sills.arcade(m, lip)


def locker(m, w, d, e):
    _enclosure(m, w, d, m.sage, 3)
    sills.locker(m)
    # Roof-height fluted rainwater drum and its rings. Stand the casing
    # on an independent saddle which carries the outer inspection cage.
    p = m.moved(-0.387, -0.386, 0.061)
    p.lathe(
        ((0.01, 0.246), (0.241, 0.423), (0.431, 0.472), (2.548, 0.469), (2.831, 0.342), (3.173, 0.204)),
        m.steel,
        20,
    )
    for z in (0.368, 0.592, 1.936, 2.527):
        p.ring(0.0, 0.0, z, 0.503, 0.503, 0.066, 0.115, m.graphite, 20)
    p.ring(0.0, 0.0, 1.979, 0.517, 0.517, 0.032, 0.041, m.honey, 24)
    for i in range(8):
        g = p.moved(yaw=i * 45.0)
        g.box(0.449, 0.0, 1.356, 0.081, 0.031, 1.392, m.sage)
    for x in (-2.141, 1.844):
        u = m.elevation(x, 0.021, 1.638)
        u.plate(1.38, 2.878, 0.378, m.graphite, 0.138, 0.031, n=2)
        plant.cooler(u.moved(y=0.681, z=0.361), 1.286, 1.251, m.sage, tell=m.honey)
        louvres(u.moved(y=-0.728, z=0.366), 1.223, 1.049, m.sage, depth=0.158, count=11, vertical=x > 0.0)
        m.solid(x, -0.277, 1.621, 1.332, 0.629, 2.92)
    m.solid(-0.387, -0.394, 1.578, 0.934, 0.984, 3.091, cut=0.172)
    q = m.elevation(0.55, 0.011, 1.627)
    for s in (-1.0, 1.0):
        plant.downspout(q.moved(0.233 * s, -1.51), 3.132, 0.173, m.bronze, kick=-0.106 * s)
    for z in (0.16, 1.439, 3.08):
        m.beam((-2.858, -0.088, z), (2.861, -0.088, z), 0.142, m.graphite)
    for s in (-1.0, 1.0):
        q = m.moved(x=-1.194 if s < 0.0 else 1.153)
        q.box(0.0, -0.347, 1.626, 0.068, 0.697, 3.189, m.graphite)
        q.beam((0.0, -0.643, 0.173), (0.0, -0.643, 3.093), 0.088, m.steel, n=7)
        q.beam((0.0, -0.688, 0.49), (0.0, -0.688, 2.887), 0.047, m.honey, n=7)


def balcony(m, w, d, e):
    y = _gallery(m, w, d, e, m.cobalt, m.arc, 4)
    sills.balcony(m)
    # Laundry hangs just outside the guard. The clear length behind it
    # remains open, including the foot of the two service shutters.
    for x, w0, h, finish in (
        (-2.61, 1.757, 2.664, m.cobalt),
        (-0.415, 2.383, 1.376, m.graphite),
        (2.361, 2.311, 2.351, m.cobalt),
    ):
        if x < 0.0:
            _lattice(
                m.elevation(x, 0.023, 1.976 if x > -0.5 else 1.69),
                w0,
                h,
                finish,
                BAYS["nl41_balcony"][2 if x < -0.5 else 3],
                panes=3,
            )
        else:
            u = m.elevation(x, 0.021, 1.677)
            louvres(u, w0, h, finish, count=24, depth=0.119)
            plant.stripe(u.moved(y=0.082, z=0.065), w0 - 0.156, 0.126, 12, m.steel)
    for s in (-1.0, 1.0):
        q = m.elevation(0.791 * s - 0.48, 0.013, 0.789)
        plant.lock(q, 0.719, 0.582, m.graphite, tag=m.steel)
    q = m.moved(0.0, y, 2.782)
    q.beam((-3.831, 0.0, 0.0), (3.831, 0.0, 0.0), 0.038, m.bronze, n=8)
    for j, slot in enumerate((m.wine, m.linen, m.indigo, m.fabric, m.wine)):
        wash._cloth(q.moved(-2.768 + j * 0.534, 0.0), 0.0, 0.257 * j + 0.238, slot, 1.031 * j)
    m.solid(0.0, -0.062, 1.63, w - 0.172, 0.164, 3.161)
    # The narrow boxes straddle the steel guard. Reserve 720 mm clear
    # behind them so even the leaves miss a visitor on the catwalk.
    for x in (1.627, 2.751):
        b = m.moved(x, y + 0.046, 1.035)
        b.box(0.0, 0.0, 0.0, 0.931, 0.273, 0.251, m.graphite, cut=0.063)
        b.box(0.0, 0.0, 0.117, 0.874, 0.238, 0.072, m.tire, cut=0.032)
        for i in range(3):
            nursery.spray(
                b.moved((i - 1) * 0.253, 0.006, 0.143),
                0.136,
                0.312,
                431 + i + round(x),
                blooms=False,
                count=7,
            )
    for s in (-1.0, 1.0):
        p = m.elevation(3.693 * s, y, 2.482)
        p.ring(0.0, 0.0, 0.0, 0.146, 0.146, 0.027, 0.047, m.bronze, 16)
        for j in range(4):
            p.moved(yaw=90.0 * j).box(0.056, 0.0, 0.0, 0.114, 0.026, 0.028, m.steel)
        p.drum(0.0, 0.0, 0.003, 0.033, 0.033, 0.067, m.honey, 12)


def build(m, key):
    w, d, e = LOFTS[key]
    {"arcade": arcade, "balcony": balcony, "silk": silk, "galley": galley, "locker": locker}[key](m, w, d, e)
