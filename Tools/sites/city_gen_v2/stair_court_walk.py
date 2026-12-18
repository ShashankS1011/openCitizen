"""Actual gratings and stairs with a separate load-bearing ramp.

Upper and lower levels both expose full-width rail openings. The road
surface belongs to the city, not this assembly. Neither a shadow plate
nor a safety proxy crosses that space below the bridge.
"""

from __future__ import annotations

from .stair_court import X, Y, ROAD, COURT, ROOT, CENTRE, LOW, HIGH, PITCH, RISES
from .stair_court_rig import GRATE, IRON, TILE, AGED, flank, cooler
from .courtcity.fabric import panel
from .harbour.metal import plate


def side_floor(p, c):
    """Full top faces, without segmented collision at fine paving courses."""
    y = (Y + ROAD) * 0.5
    depth = Y - ROAD
    p.box(0.0, y, 0.5 * (COURT + ROOT), 2 * X, depth, COURT - ROOT, -1, True)
    p.box(0.0, y, (ROOT + 0.016) * 0.5, 2 * X, depth, 0.016 - ROOT, AGED)
    n, d = (11, 4) if c.bath else (8, 3)
    for k in range(n):
        for i in range(d):
            x = -X + (k + 0.5) * 2 * X / n
            v = ROAD + (i + 0.5) * depth / d
            if i == 0:
                skin = TILE if c.bath else p.steel
            elif c.bath:
                skin = p.stone if i % 2 else TILE
            else:
                skin = p.weathered if (k + 2 * i) % 5 else GRATE
            p.box(x, v, 0.028, 2 * X / n - 0.019, depth / d - 0.015, 0.029, skin, cut=0.044)
    p.box(0.0, ROAD + 0.068, 0.028, 2.0 * X - 0.037, 0.117, 0.036, p.armour)
    p.box(0.0, ROAD + 0.119, 0.042, 2.0 * X - 0.067, 0.028, 0.013, p.brass if c.bath else p.steel)
    # Brass guides at each open mouth. They are flush in the stone.
    for x, wide in ((-8.191, 1.364), (3.177, 2.071)):
        for j in range(5):
            k = x + wide * 0.178 * (j - 2)
            p.box(k, ROAD + 0.271, 0.039, 0.131, 0.107, 0.021, p.timber if c.bath else p.black)
            p.box(k, ROAD + 0.197, 0.047, 0.064, 0.087, 0.011, p.brass if c.bath else p.orange)


def balcony_floor(p, c):
    x = (HIGH + X) * 0.5
    w = X - HIGH
    y = (Y + ROAD) * 0.5
    depth = Y - ROAD
    z = c.bridge
    p.box(x, y, z - 0.126, w, depth, 0.252, -1, True)
    p.box(x, y, z - 0.144, w, depth, 0.227, p.timber if c.bath else p.graphite)
    # A weather flashing follows the balcony edge, stopping at the grid.
    p.box(x, y, z - 0.241, w - 0.019, depth - 0.018, 0.107, p.armour)
    p.box(x + 0.026, ROAD + 0.068, z - 0.124, w - 0.052, 0.126, 0.202, p.brass if c.bath else p.steel)
    n = 8 if c.bath else 5
    h = 7 if c.bath else 4
    for j in range(n):
        u = HIGH + (j + 0.5) * w / n
        for k in range(h):
            v = ROAD + (k + 0.5) * depth / h
            color = p.timber if c.bath else GRATE if (j + 1) % 4 == 1 and k == 1 else p.weathered
            p.box(u, v, z - 0.02, w / n - 0.016, depth / h - 0.011, 0.047, color, cut=0.016)
    for x in (-0.726, 0.671):
        p.box(x, CENTRE, z - 0.008, 0.061, 2.447, 0.031, p.brass if c.bath else p.graphite)
    p.box(0.0, ROAD + 0.137, z - 0.011, 1.992, 0.131, 0.029, p.steel)
    for i in range(3):
        p.box((i - 1) * 0.544, ROAD + 0.133, z + 0.003, 0.379, 0.038, 0.013, p.timber if c.bath else p.orange)


def flights(p, c):
    """The centre of each tread lies exactly on the collision grade.

    The first and last risers are half a going inside the grade change.
    This bounds the tread/grade difference to half a rise, while keeping
    all 25 risers the same height. The slab above and the ramp share a
    complete contact edge so the capsule never sees a vertical step.
    """
    z = c.bridge
    a = p.elevation()
    plate(a, [(LOW, -0.071), (HIGH, -0.071), (HIGH, z), (LOW, COURT)], -4.394, -1.981, -1, True)
    # A continuous side diaphragm. The visible return hides the underside
    # of the actual folded tread plate from below.
    plate(
        a,
        [(LOW + 0.017, 0.022), (HIGH + 0.163, 0.022), (HIGH + 0.163, z - 0.197), (LOW + 0.137, 0.113)],
        -4.399,
        -2.286,
        p.armour if c.bath else IRON,
    )
    for j in range(1, RISES):
        x = LOW + PITCH * j
        top = COURT + j * c.rise
        stair = p.moved(x, CENTRE, top)
        width = 2.087
        stair.box(0.0, 0.0, -0.048, PITCH - 0.007, width, 0.093, p.timber if c.bath else GRATE)
        stair.box(-PITCH * 0.5 + 0.018, 0.0, -c.rise * 0.562, 0.052, width - 0.013, c.rise * 0.978, p.armour)
        stair.box(-0.096, 0.0, -0.024, 0.076, width + 0.017, 0.055, p.brass if c.bath else p.steel)
        for u in (-0.057, 0.076):
            stair.box(u, 0.0, -0.001, 0.024, width - 0.126, 0.016, p.graphite)
        if j % 3 == 1:
            for s in (-1.0, 1.0):
                y = 0.847 * s
                stair.box(-0.119, y, -0.094, 0.033, 0.24, 0.089, p.graphite)
                stair.box(-0.137, y, -0.081, 0.024, 0.18, 0.038, p.lit if c.bath else p.cyan)
    p.box(HIGH - 0.052, CENTRE, z - 0.11, 0.157, 2.11, 0.219, p.brass if c.bath else p.steel)
    for y in (2.144, 4.257):
        p.beam((LOW, y, -0.058), (HIGH + 0.044, y, z - 0.072), 0.177, p.steel, 0.331)
        p.beam(
            (LOW + 0.131, y, -0.131),
            (HIGH + 0.131, y, z - 0.137),
            0.244,
            p.brass if c.bath else p.oxide,
            0.083,
        )


def stair_rail(p, c, y):
    """A continuous hand rest and an independent, filled collision guard."""
    trim = p.brass if c.bath else p.steel
    h = 1.087
    plate(
        p.elevation(),
        [(LOW, -0.021), (HIGH, c.bridge - 0.061), (HIGH, c.bridge + h), (LOW, COURT + h)],
        -y - 0.078,
        -y + 0.078,
        -1,
        True,
    )
    for height, r, t in (
        (0.067, 0.146, p.armour),
        (0.406, 0.041, trim),
        (0.772, 0.04, p.steel),
        (1.003, 0.114, p.graphite),
    ):
        p.beam(
            (LOW, y, COURT + height), (HIGH, y, c.bridge + height), r, t, 0.129 if height == 0.067 else None
        )
    p.beam((LOW, y, COURT + 1.082), (HIGH, y, c.bridge + 1.082), 0.099, trim, n=8)
    n = 6 if c.bath else 5
    for j in range(n + 1):
        x = LOW + 0.019 + (HIGH - LOW - 0.038) * j / n
        q = p.moved(x, y, c.ramp(x))
        q.box(0.0, 0.0, 0.512, 0.079, 0.079, 1.186, p.brass if c.bath else p.steel)
        q.box(0.0, 0.0, 0.144, 0.154, 0.164, 0.298, p.armour, cut=0.04)
        q.box(0.0, 0.0, 1.018, 0.139, 0.157, 0.156, trim, cut=0.047)
        q.elevation(y=-0.057, z=0.142).drum(0.0, 0.0, 0.0, 0.047, 0.047, 0.083, p.steel, 8)
        if j in (0, n):
            q.box(0.0, 0.0, 0.607, 0.151, 0.149, 0.749, p.blue if c.bath else p.orange, cut=0.035)
            q.box(0.0, 0.071, 0.614, 0.043, 0.039, 0.497, p.lit)
        if j == n:
            continue
        dx = (HIGH - LOW - 0.038) / n
        dz = c.rise * dx / PITCH
        if c.bath:
            for k in (1, 2, 3):
                u = k * 0.25
                q.box(u * dx, 0.0, u * dz + 0.513, 0.027, 0.044, 0.893, p.timber)
            q.beam((0.0, 0.0, 0.898), (dx, 0.0, 0.898 + dz), 0.027, p.brass)
        else:
            q.beam((0.0, -0.017, 0.457), (0.491 * dx, -0.017, 0.759 + 0.491 * dz), 0.054, p.armour)
            q.beam((0.491 * dx, -0.017, 0.759 + 0.491 * dz), (dx, -0.017, 0.435 + dz), 0.054, p.armour)
            q.beam((0.0, 0.0, 0.124), (dx, 0.0, 0.124 + dz), 0.078, p.steel, 0.044)
        if (j + (0 if c.bath else 1)) % 2 == 0:
            q.beam(
                (0.13, 0.0, 1.012 + 0.13 * dz / dx),
                (dx - 0.123, 0.0, 1.012 + (dx - 0.123) * dz / dx),
                0.128,
                p.lit if c.bath else p.cyan,
                0.025,
            )


def cheek(p, c):
    """Low servicing at the outside of the stair, with an angled fascia."""
    r = p.elevation()
    plate(
        r,
        [(LOW + 0.121, 0.01), (HIGH + 0.164, 0.01), (HIGH + 0.164, c.bridge - 0.167), (LOW + 0.121, 0.108)],
        -2.326,
        -2.172,
        p.timber if c.bath else p.graphite,
    )
    a = (LOW + 0.189, 2.099, 0.089)
    end = (HIGH + 0.137, 2.099, c.bridge - 0.128)
    p.beam(a, end, 0.247, p.brass if c.bath else p.armour, 0.322)
    p.beam(
        (LOW + 0.231, 1.98, 0.092),
        (HIGH + 0.179, 1.98, c.bridge - 0.121),
        0.079,
        p.timber if c.bath else p.steel,
        0.092,
    )
    p.box(-3.758, 2.132, 0.154, 5.47, 0.361, 0.239, p.armour, cut=0.067)
    for j in range(6):
        x = -5.877 + j * 0.817
        available = c.ramp(x - 0.327) - 0.447
        height = available - 0.281
        if height < 0.129:
            continue
        p.box(x, 2.124, 0.271 + height * 0.5, 0.801, 0.178, height, p.armour if c.bath else p.oxide)
        if c.bath:
            panel(p, x, 2.056, 0.278 + height * 0.5, 0.681, height - 0.083, 0.127, TILE, 0.103)
            p.box(x, 1.986, 0.35 + 0.237 * height, 0.461, 0.092, 0.046, p.brass)
        else:
            if j < 4:
                p.box(x, 2.023, 0.275 + height * 0.47, 0.629, 0.149, height * 0.708, IRON, cut=0.061)
                for k in range(2 + j):
                    p.box(
                        x,
                        1.945,
                        0.29 + height * (0.267 + 0.387 * (k + 0.5) / (j + 2)),
                        0.516,
                        0.054,
                        0.058,
                        p.steel,
                    )
            p.box(x - 0.362, 2.047, 0.265 + height * 0.51, 0.064, 0.157, height + 0.16, p.steel)
    if c.bath:
        # These three lights warm the underside of the descending stair.
        for j in range(3):
            x = -3.82 + j * 0.83
            q = p.elevation(x, 1.994, 0.587 + j * 0.342)
            q.drum(0.0, 0.0, 0.0, 0.211, 0.211, 0.088, p.timber, 14)
            q.drum(0.0, 0.0, 0.049, 0.144, 0.144, 0.078, p.lit, 14)
            q.ring(0.0, 0.0, 0.049, 0.207, 0.207, 0.052, 0.084, p.brass, 14)
    else:
        cooler(p.moved(-2.191, 2.138, 1.011), 0.801, p.steel)
        for k in range(2):
            y = 2.024
            z = 1.94 + 0.191 * k
            p.beam((-2.864, y, z - 0.32), (-2.244, y, z), 0.072, p.armour, n=7)
            p.beam((-2.244, y, z), (-0.996, y, z), 0.072, p.armour, n=7)
            p.box(-1.138, y + 0.051, z, 0.139, 0.211, 0.146, p.orange)
    # Nobody can cut through the sloping cladding from the street.
    plate(
        r,
        [(-6.663, 0.027), (HIGH + 0.187, 0.027), (HIGH + 0.187, c.bridge - 0.101), (-6.663, 0.342)],
        -2.293,
        -1.964,
        -1,
        True,
    )


def rim(p, c):
    """Box girder along the deck side. +X is outwards."""
    trim = p.brass if c.bath else p.steel
    p.box(1.033, 0.0, -0.183, 0.234, 4.117, 0.317, p.graphite, cut=0.044)
    p.box(1.049, 0.0, -0.331, 0.301, 4.158, 0.077, trim)
    p.box(1.067, 0.0, -0.094, 0.244, 4.161, 0.136, p.armour)
    p.box(1.146, 0.0, -0.197, 0.094, 3.875, 0.089, p.timber if c.bath else p.oxide)
    p.box(0.944, 0.0, -0.026, 0.149, 3.915, 0.054, trim)
    for y in (-1.523, -0.71, 0.0, 0.707, 1.526):
        p.box(1.142, y, -0.168, 0.166, 0.157, 0.244, p.armour)
        p.section(1.215, y, -0.177).drum(0.0, 0.0, 0.0, 0.049, 0.049, 0.071, trim, 9)
    # The handrail and kick plate are independent of the road deck.
    p.box(1.04, 0.0, 0.557, 0.147, 4.091, 1.161, -1, True)
    p.box(1.031, 0.0, 0.09, 0.124, 4.087, 0.231, p.armour)
    p.box(1.056, 0.0, 0.208, 0.113, 4.137, 0.081, trim)
    p.box(1.044, 0.0, 0.526, 0.059, 4.084, 0.046, trim)
    p.box(1.036, 0.0, 0.81, 0.044, 4.084, 0.049, p.steel)
    p.box(1.027, 0.0, 1.053, 0.121, 4.129, 0.126, p.armour, cut=0.033)
    p.beam((1.028, -2.077, 1.117), (1.028, 2.077, 1.117), 0.111, trim, n=8)
    for s in (-1.0, 1.0):
        p.box(1.027 + 0.057 * s, 0.0, 1.047, 0.025, 3.992, 0.034, p.lit if c.bath else p.cyan)
    for j in range(5):
        y = (j - 2) * 0.969
        q = p.moved(y=y)
        q.box(1.036, 0.0, 0.536, 0.091, 0.079, 1.238, p.brass if c.bath else p.steel)
        q.box(1.039, 0.0, 0.164, 0.186, 0.137, 0.443, p.graphite, cut=0.032)
        q.box(1.036, 0.0, 1.061, 0.159, 0.133, 0.157, trim, cut=0.026)
        if j not in (0, 4):
            continue
        q.box(1.046, 0.0, 0.61, 0.196, 0.21, 1.179, p.blue if c.bath else p.orange, cut=0.065)
        q.box(0.949, 0.0, 0.598, 0.049, 0.073, 0.684, p.lit)
    for i in range(4):
        q = p.moved(x=1.037, y=(i - 1.5) * 0.969)
        if c.bath:
            for dx in (-0.281, 0.281):
                q.box(0.0, dx, 0.64, 0.053, 0.049, 0.811, p.timber)
            q.section(z=0.636).ring(0.0, 0.0, 0.0, 0.231, 0.294, 0.029, 0.047, p.brass, 12)
        else:
            q.beam((0.024, -0.436, 0.191), (0.024, 0.419, 0.812), 0.053, p.armour)
            if i == 1:
                q.box(0.044, 0.0, 0.582, 0.073, 0.548, 0.323, p.orange, cut=0.029)
                q.box(0.083, -0.067, 0.576, 0.019, 0.377, 0.169, p.graphite)
                for j in range(3):
                    q.box(0.091, -0.181 + j * 0.109, 0.583, 0.019, 0.051, 0.109, p.hull)


def bridge(p, c):
    q = p.moved(z=c.bridge)
    # Bear 60 mm onto both landings. At the former butt joint an exact
    # trace on the shared edge could fall between two Chaos triangles.
    # Stop 21 mm clear of the x-ramp's inboard edge.
    q.box(0.0, 0.0, -0.093, 2.305, 2.0 * (ROAD + 0.06), 0.186, -1, True)
    # Serrated longitudinal flats over transverse ties. No masked texture.
    n = 30
    pitch = 1.838 / n
    for i in range(n):
        x = (i + 0.5 - 0.5 * n) * pitch
        q.box(x, 0.0, -0.033, 0.023, 3.838, 0.068, p.steel if i % 4 == 0 else IRON)
    for i in range(46):
        y = (i - 22.5) * 0.0824
        q.box(0.0, y, -0.046, 1.898, 0.021, 0.046, p.brass if c.bath else p.weathered)
    for j in range(5):
        k = q.moved(y=(j - 2) * 0.721)
        k.box(0.0, 0.0, -0.145, 2.123, 0.053, 0.223, p.armour)
        k.box(0.0, 0.0, -0.241, 2.194, 0.166, 0.079, IRON)
    for s in (1.0, -1.0):
        a = q.moved(side=s)
        rim(a, c)
        # Knee plates bear against the shadow beam under the two landings.
        for y in (-1.0, 1.0):
            a.beam((1.034, 0.991 * y, -0.271), (1.034, 1.986 * y, -0.675), 0.138, p.steel, 0.191)
            a.box(1.084, y * 1.911, -0.467, 0.248, 0.256, 0.557, p.armour, cut=0.067)
            a.box(1.183, y * 1.887, -0.39, 0.071, 0.163, 0.451, p.brass if c.bath else p.oxide)
        a.box(0.922, 0.0, -0.377, 0.133, 2.121, 0.116, p.black)
        a.box(0.914, 0.0, -0.411, 0.101, 1.931, 0.108, p.lit if c.bath else p.white)


def build(p, c):
    for side in (1, -1):
        q = flank(p, c, side)
        side_floor(q, c)
        balcony_floor(q, c)
        flights(q, c)
        cheek(q, c)
        for y in (2.113, 4.293):
            stair_rail(q, c, y)
    bridge(p, c)
