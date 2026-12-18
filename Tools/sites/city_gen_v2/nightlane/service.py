"""Night lift bay and the courier exchange, with an actual through passage."""

from __future__ import annotations


from . import front, plant
from .metal import DAY, cubic, louvres, gland, radial, strip


def bin_rail(g, w, d, h, skin):
    """Insulated transport casing with cast latches and a telescopic grip."""
    g.box(0.0, 0.0, 0.082 * h, w - 0.033, d - 0.031, h * 0.174, g.graphite, cut=0.043)
    g.box(0.0, 0.0, 0.476 * h, w - 0.02, d - 0.039, h * 0.823, skin, cut=0.071, segments=2)
    g.box(0.0, 0.0, 0.88 * h, w, d, 0.077, g.tire, cut=0.047)
    g.box(0.0, 0.0, 0.946 * h, w - 0.027, d - 0.026, 0.107 * h, skin, cut=0.029)
    for s in (-1.0, 1.0):
        x = s * 0.319 * w
        g.box(x, 0.0, h * 0.483, 0.065, d - 0.009, h * 0.938, g.graphite)
        g.box(x, -0.5 * d, h * 0.733, 0.106, 0.033, 0.109, g.steel, cut=0.011)
        g.box(x, -0.507 * d, h * 0.724, 0.062, 0.037, 0.047, g.tire, cut=0.009)
    g.box(0.0, -d * 0.471, 0.524 * h, w * 0.388, 0.053, 0.176 * h, g.graphite, cut=0.012)
    g.box(0.0, -d * 0.501, 0.498 * h, w * 0.284, 0.032, 0.061 * h, g.steel)


def cell(q, h, r, coat):
    """Enclosed hydrostatic cell in a removable cradle."""
    q.lathe(
        (
            (-0.005, r * 0.761),
            (0.053 * h, r),
            (0.713 * h, r),
            (0.864 * h, 0.848 * r),
            (0.922 * h, 0.671 * r),
            (0.948 * h, 0.49 * r),
        ),
        coat,
        16,
    )
    for fraction in (0.084, 0.653):
        q.ring(0.0, 0.0, fraction * h, r * 1.053, r * 1.053, 0.026, 0.081 * h, q.graphite, 16)
    q.drum(0.0, 0.0, h * 0.967, 0.451 * r, 0.451 * r, h * 0.103, q.steel, 10)
    for i in (-1.0, 1.0):
        q.box(i * 0.773 * r, 0.0, 0.894 * h, 0.037, 0.174 * r, 0.226 * h, q.graphite)
    q.box(0.0, 0.0, h, 0.781 * r * 2.0, 0.039, 0.042, q.graphite)


def _wheelset(q):
    p = q.elevation()
    p.drum(0.0, 0.0, 0.0, 0.146, 0.146, 0.11, q.tire, 16)
    for side in (-1.0, 1.0):
        p.drum(0.0, 0.0, 0.057 * side, 0.091, 0.091, 0.041, q.steel, 12)
        p.drum(0.0, 0.0, 0.079 * side, 0.041, 0.041, 0.031, q.graphite, 8)
    q.drum(0.0, 0.0, 0.151, 0.046, 0.046, 0.157, q.steel, 8)


def _drive(p, coat, tube):
    """A hoisted circulation impeller, exposed windings and shock mounts.

    p is the local vertical face at the rotor yoke. Its +Z is towards
    the open bay. Inspection annulus is left clear of the fan centre.
    """
    p.lathe(
        (
            (-0.907, 0.394),
            (-0.841, 0.536),
            (-0.314, 0.598),
            (-0.178, 0.733),
            (0.244, 0.771),
            (0.382, 0.816),
            (0.479, 0.769),
        ),
        p.tire,
        32,
    )
    for i in range(16):
        g = p.moved(yaw=22.5 * i)
        g.box(0.633, 0.0, -0.446, 0.126, 0.137, 0.544, p.bronze, cut=0.041)
        for z in (-0.591, -0.344):
            g.box(0.684, 0.0, z, 0.054, 0.184, 0.052, p.steel)
        g.beam((0.451, 0.0, -0.867), (0.722, 0.0, -0.776), 0.052, p.graphite, n=6)
    # Broad helical cowls, separated by inspection slots. The stepped
    # outside lip and axial bands carry through beyond the removable parts.
    for i in range(9):
        g = p.moved(yaw=40.0 * i)
        bands = [
            radial(-14.0 + u, 16.0 + u, r, 6, z)
            for z, r, u in (
                (-0.171, 0.73, 0.0),
                (-0.141, 0.801, 0.0),
                (0.13, 0.838, 5.0),
                (0.311, 0.887, 6.0),
                (0.424, 0.795, 8.0),
            )
        ]
        for a, b in zip(bands, bands[1:]):
            for j in range(6):
                g.face([a[j], a[j + 1], b[j + 1], b[j]], coat if i % 3 else g.steel)
        for j in (0, 6):
            for a, b in zip(bands, bands[1:]):
                x, y, z = a[j]
                u, v, w = b[j]
                g.face(
                    [(x, y, z), (u, v, w), (0.91 * u, 0.91 * v, w), (0.91 * x, 0.91 * y, z)][
                        :: 1 if j == 0 else -1
                    ],
                    g.graphite,
                )
    p.ring(0.0, 0.0, 0.427, 0.843, 0.843, 0.127, 0.103, p.bronze, 36)
    p.ring(0.0, 0.0, 0.477, 0.803, 0.803, 0.043, 0.049, tube, 36)
    p.ring(0.0, 0.0, 0.488, 0.744, 0.744, 0.119, 0.099, p.steel, 36)
    plant.wheel(p.moved(z=0.462), 0.675, p.graphite, blades=11, grille=False, tell=tube)
    for i in range(6):
        a = p.moved(yaw=60.0 * i)
        a.box(0.741, 0.0, 0.487, 0.146, 0.117, 0.141, p.tire, cut=0.024)
        a.drum(0.727, 0.0, 0.561, 0.031, 0.031, 0.041, p.steel, 6)
        # Inspection dashes between the lock blocks, then a cam tongue
        # and a copper fastener just behind the intake lip.
        for j in range(6):
            g = a.moved(yaw=11.0 + j * 7.4)
            g.box(0.706, 0.0, 0.534, 0.049 if j % 3 == 0 else 0.029, 0.017, 0.012, p.graphite)
        b = a.moved(yaw=30.0)
        b.box(0.741, 0.0, 0.536, 0.109, 0.086, 0.033, coat, cut=0.014)
        b.drum(0.739, 0.0, 0.556, 0.023, 0.023, 0.027, p.bronze, 7)
    p.ring(0.0, 0.0, 0.66, 0.123, 0.123, 0.026, 0.021, p.steel, 18)
    # Suspension arms on both sides reach the inspection trestle.
    for i in (-1.0, 1.0):
        p.beam((i * 0.666, 0.0, 0.021), (i * 1.028, 0.0, 0.021), 0.216, p.steel, n=12)
        p.box(i * 0.956, 0.0, 0.025, 0.186, 0.294, 0.394, p.graphite, cut=0.042)
        p.drum(i * 0.962, 0.0, 0.223, 0.084, 0.084, 0.051, coat, 12)


def _trolley(m, skin, hue):
    q = m.moved(0.567, 1.78, yaw=-18.0)
    q.box(0.0, 0.0, 0.387, 2.265, 1.876, 0.293, q.graphite, cut=0.166, segments=2)
    q.box(0.0, 0.0, 0.523, 2.302, 1.906, 0.092, skin, cut=0.147, segments=2)
    q.solid(0.0, 0.0, 0.322, 2.256, 1.848, 0.561, cut=0.144)
    q.solid(0.0, 0.0, 1.417, 2.005, 1.671, 1.802, cut=0.219)
    for s in (-1.0, 1.0):
        for j in (-1.0, 1.0):
            _wheelset(q.moved(s * 0.923, j * 0.742, 0.186, yaw=90.0 * s))
        # Vertical stanchion with triangular cross braces.
        q.box(s * 0.962, 0.0, 1.037, 0.129, 0.144, 1.021, skin)
        for j in (-1.0, 1.0):
            q.beam((s * 0.961, j * 0.663, 0.461), (s * 0.961, 0.0, 1.413), 0.089, q.steel)
    q.elevation(0.0, -0.925, 0.389).box(0.0, 0.0, 0.0, 1.438, 0.184, 0.053, q.tire)
    plant.stripe(q.elevation(0.0, -0.948, 0.389), 1.312, 0.091, 11, skin)
    _drive(q.elevation(0.0, 0.0, 1.571), skin, hue)
    # A belt runs from the overhead wheel down to the two carrier mounts.
    p = q.moved(z=2.819)
    for s in (-1.0, 1.0):
        p.beam((s * 0.957, 0.0, -1.271), (0.0, 0.0, 0.0), 0.061, m.bronze, 0.026)
    p.elevation().drum(0.0, 0.0, 0.0, 0.142, 0.142, 0.147, m.tire, 14)
    p.elevation().drum(0.0, 0.0, 0.021, 0.092, 0.092, 0.141, m.steel, 12)
    p.beam((0.0, 0.0, -0.05), (0.0, 0.0, 0.739), 0.049, m.steel, n=8)
    q.cable(
        cubic((0.45, 0.278, 1.707), (1.792, 0.42, 2.054), (1.31, -0.663, 2.67), (0.0, 0.0, 2.867), 17),
        0.044,
        m.tire,
    )


def overhaul(m, skin, hue):
    _trolley(m, skin, hue)
    # Lifting rail has a heavy straight path parallel to the street.
    track = m.moved(y=1.78, z=3.523)
    for j in (0.0, 0.208):
        track.box(0.0, 0.0, j, 7.622, 0.262, 0.066, m.graphite)
    track.box(0.0, 0.0, 0.107, 7.634, 0.059, 0.197, skin)
    track.box(0.567, 0.0, -0.082, 0.433, 0.399, 0.258, skin, cut=0.073)
    plant.stripe(track.elevation(0.567, -0.192, -0.089), 0.276, 0.091, 4, m.steel)
    for s in (-1.0, 1.0):
        for j in (-1.0, 1.0):
            track.elevation(0.567 + 0.134 * s, -0.188 * j, 0.042).drum(
                0.0, 0.0, 0.0, 0.079, 0.079, 0.123, m.steel, 12
            )
    # Cable curtain, peeling up from the left return, entirely out of
    # the declared public path even at its slackest point.
    for j in range(3):
        a = (-3.731, 0.644 + 0.122 * j, 2.901)
        b = (-1.207, 1.803, 3.491)
        m.cable(
            cubic(a, (-3.314, 0.687, 2.394 - 0.105 * j), (-3.364, 1.36, 3.112), b, 15),
            0.045,
            m.steel if j == 2 else m.graphite,
        )
    # The last handspan of the repair counter lies beyond the route.
    back = m.moved(y=3.873)
    front.counter(back, 7.336, 0.737, 0.976, m.graphite, ribbed=False, top=m.steel)
    for i in range(6):
        b = back.elevation((i - 2.5) * 1.18, 0.033, 0.501)
        plant.lock(b, 1.122, 0.526, m.graphite, vents=i % 2 == 1, tag=skin)
    core = m.moved(y=4.592, z=2.124)
    for side in (-1.0, 1.0):
        g = core.elevation(side * 2.789)
        plant.ribs(g, 1.663, 2.123, m.steel, steps=19, thick=0.03, offset=0.061)
        plant.lock(g.moved(z=0.026), 1.558, 1.648, skin, vents=True, tag=m.tire)
        p = core.elevation(side * 0.946)
        p.plate(1.773, 1.847, 0.061, m.tire, 0.126)
        for j in (-1.0, 1.0):
            gland(p.moved(0.454 * j, 0.449, 0.061), 0.162, m.steel)
            plant.spiral(
                p.moved(0.443 * j, 0.391, 0.043), 0.378, 0.047, 3, m.bronze if j < 0.0 else m.tire, m.graphite
            )
            plant.pressure(p.moved(0.461 * j, -0.509, 0.057), 0.228, m.steel)
    # The station's removable cells sit grouped by diameter, ready
    # to roll into the lifting frame. No part of this enters the aisle.
    for i in range(3):
        for j in range(i + 1):
            x = 3.323 - 0.558 * j
            y = 0.586 + 0.641 * i
            g = m.moved(x, y, 0.041)
            height = 1.43 + 0.139 * j - 0.261 * i
            cell(g, height, 0.217, skin if j == 0 else m.steel)
            # A discrete paper pressure scale and mounting feet are visible
            # at eye height from the entrance. Their tubes end in sockets.
            q = g.elevation(y=-0.204, z=height * 0.413)
            q.plate(0.184, 0.233, 0.039, m.graphite, 0.037)
            q.moved(z=0.038).plate(0.126, 0.151, 0.022, m.steel, 0.018, n=1)
            for t in range(5):
                q.box(-0.011, -0.048 + t * 0.024, 0.063, 0.084 if t % 2 else 0.053, 0.012, 0.019, m.tire)
            g.ring(0.0, 0.0, 0.043, 0.224, 0.224, 0.049, 0.078, m.graphite, 14)
            g.drum(0.0, 0.0, height * 0.966, 0.109, 0.109, 0.036, m.bronze, 10)
            g.solid(0.0, 0.0, height * 0.5, 0.422, 0.422, height, cut=0.094)
    saddle = m.moved(x=3.77, y=2.456, z=1.781, yaw=-90.0).elevation()
    plant.ribs(saddle, 3.472, 3.229, m.graphite, steps=11, thick=0.121, offset=0.043)
    for j in (-1.0, 1.0):
        plant.cooler(saddle.moved(j * 0.866, 0.74, 0.035), 1.521, 1.062, m.steel, pair=True, tell=hue)
    left = m.moved(x=-3.77, y=2.115, z=1.843, yaw=90.0).elevation()
    for j in (-1.0, 0.0, 1.0):
        g = left.moved(j * 1.207)
        louvres(g, 1.113, 3.361, skin, depth=0.072, count=17, cut=0.042, vertical=True)
        for s in (-1.0, 1.0):
            plant.downspout(g.moved(s * 0.354, -1.394, 0.059), 2.877, 0.109, m.steel)
    for j in range(3):
        bin_rail(
            m.moved(x=-3.073 + 0.772 * j, y=4.136, z=0.975),
            0.738,
            0.48,
            0.377 + 0.052 * j,
            skin if j == 1 else m.graphite,
        )
    strip(core.moved(0.0, -0.19, 1.097).pitched(180.0), "bench", 3.526, m.white, DAY, 1424, 2.885)
    for i in (-1.0, 1.0):
        core.box(i * 1.467, -0.124, 1.173, 0.109, 0.347, 0.316, m.steel)


def _postbox(q, w, h, ink, skin, n, open_box):
    # A bank of small drawers. One open bay shows a delivery crate, its
    # retaining tracks and an upper shutter rolled into the header.
    q.box(0.0, 0.0, 0.0, w - 0.028, 0.413, h - 0.024, q.tire, cut=0.021)
    face = q.elevation(0.0, -0.194, 0.0)
    if open_box:
        bin_rail(q.moved(y=-0.402, z=-0.457 * h), w - 0.109, 0.424, h * 0.62, q.bronze)
        q.box(0.0, -0.424, -h * 0.437, w - 0.023, 0.459, 0.051, skin)
        louvres(face.moved(y=h * 0.389), w - 0.124, 0.17 * h, q.steel, depth=0.044, count=3)
    else:
        face.plate(w - 0.052, h - 0.033, 0.097, skin, 0.051)
        face.box(0.0, 0.0, 0.081, 0.785 * w, 0.109, 0.044, q.graphite)
        face.box(-0.131 * w, 0.0, 0.099, 0.334 * w, 0.071, 0.036, q.steel, cut=0.017)
        face.box(0.29 * w, 0.0, 0.103, 0.131 * w, 0.047, 0.022, ink)
        if n % 3 == 0:
            face.moved(y=0.277 * h, z=0.095).inscription(
                str(n), 0.27 * w, 0.093, q.graphite, depth=0.008, style="transit"
            )


def _carrier(q, light):
    # A squat package carrier. The split shell folds over the cargo,
    # leaving the isolation mounts and drive rotors exposed.
    q.taper(
        0.0,
        0.0,
        0.0,
        0.74,
        0.933,
        0.117,
        ((-0.207, 0.072), (-0.143, 0.0), (0.074, 0.0), (0.173, 0.103)),
        q.hull,
        n=3,
    )
    q.rim(0.0, 0.0, -0.069, 0.756, 0.942, 0.102, 0.129, 0.064, q.graphite, 3)
    q.elevation(0.0, -0.467).plate(0.462, 0.216, 0.051, q.tire, 0.088)
    q.elevation(0.0, -0.515).plate(0.349, 0.076, 0.026, light, 0.038)
    q.elevation(0.0, -0.528).drum(0.0, 0.0, 0.018, 0.093, 0.093, 0.043, q.graphite, 14)
    q.elevation(0.0, -0.557).drum(0.0, 0.0, 0.011, 0.046, 0.046, 0.017, q.arc, 14)
    for s in (-1.0, 1.0):
        p = q.moved(0.537 * s, 0.0, 0.037)
        p.box(-0.207 * s, 0.0, 0.0, 0.497, 0.134, 0.151, q.graphite)
        for j in (-1.0, 1.0):
            p.box(0.0, j * 0.184, 0.0, 0.111, 0.431, 0.072, q.graphite)
            r = p.moved(y=j * 0.263)
            r.ring(0.0, 0.0, 0.0, 0.224, 0.224, 0.041, 0.124, q.steel, 20)
            r.ring(0.0, 0.0, 0.034, 0.229, 0.229, 0.011, 0.021, light, 20)
            r.drum(0.0, 0.0, 0.0, 0.051, 0.051, 0.146, q.tire, 10)
            for k in range(3):
                r.moved(yaw=k * 120.0).box(0.081, 0.0, 0.056, 0.15, 0.039, 0.027, q.graphite, cut=0.011)
        q.box(0.218 * s, 0.0, -0.229, 0.037, 0.726, 0.137, q.steel)
    bin_rail(q.moved(z=-0.598), 0.594, 0.601, 0.337, q.graphite)
    q.beam((0.0, 0.0, 0.129), (0.0, 0.0, 0.586), 0.061, q.steel, n=6)
    q.box(0.0, 0.0, 0.518, 0.414, 0.221, 0.098, q.graphite, cut=0.029)


def dispatch(m, skin, hue):
    # Roll-off rails and courier pods on the right. Their load floor is
    # a solid island, physically outside the central route.
    for side in (-1.0, 1.0):
        q = m.moved(side * 2.493, 2.383)
        q.box(0.0, 0.0, 0.16, 2.263, 4.093, 0.247, m.graphite, cut=0.137)
        q.solid(0.0, 0.0, 0.158, 2.275, 4.09, 0.249, cut=0.082)
        for i in (-1.0, 1.0):
            q.box(i * 1.095, 0.0, 0.181, 0.04, 3.86, 0.054, hue)
    right = m.moved(2.49)
    for h in (1.708, 3.117):
        for j in (0, 1):
            y = 1.006 + j * 1.897
            _carrier(right.moved(0.0, y, h - 0.55, yaw=-14.0 * j), hue)
        right.box(0.0, 2.36, h, 0.254, 4.179, 0.109, m.graphite)
        right.box(0.0, 2.36, h + 0.076, 0.303, 4.147, 0.049, m.steel)
        for y in (0.467, 2.037, 4.194):
            right.box(0.0, y, h + 0.027, 2.586, 0.108, 0.103, m.graphite)
    for s in (-1.0, 1.0):
        for y in (0.423, 2.112, 4.194):
            right.box(1.089 * s, y, 2.081, 0.089, 0.092, 3.641, m.steel)
            right.solid(1.089 * s, y, 2.07, 0.093, 0.106, 3.65)
    right.solid(0.0, 2.039, 1.682, 1.75, 3.431, 3.009, cut=0.124)
    for i in range(3):
        q = m.moved(3.769, 1.033 + i * 1.408, 2.14, yaw=-90.0).elevation()
        louvres(q, 1.372, 3.223, m.steel, depth=0.076, vertical=True, count=11)
    # Postal lockers at the street end and the long return.
    left = m.moved(-2.475)
    g = left.moved(y=0.713)
    for i in range(3):
        for j in range(3):
            x = (i - 1) * 0.719
            n = 60 + i * 3 + j
            _postbox(
                g.moved(x, 0.0, 0.651 + 0.721 * j),
                0.722,
                0.72,
                hue,
                skin if (i + 2 * j) % 5 == 0 else m.graphite,
                n,
                (i, j) == (2, 0),
            )
    g.box(0.0, 0.0, 2.59, 2.238, 0.403, 0.354, m.graphite, cut=0.042)
    g.solid(0.0, -0.038, 1.383, 2.123, 0.514, 2.208)
    plant.stripe(g.elevation(0.0, -0.201, 2.602), 1.902, 0.117, 12, skin)
    for y in range(4):
        for j in range(3):
            box = left.moved(0.681, 1.388 + y * 0.661, 0.651 + 0.721 * j, yaw=90.0)
            _postbox(
                box,
                0.644,
                0.72,
                hue,
                skin if (y + j) % 4 == 0 else m.graphite,
                70 + 3 * y + j,
                (y, j) == (2, 1),
            )
    left.solid(0.0, 2.39, 1.35, 2.225, 3.764, 2.314)
    left.box(-0.216, 2.396, 1.381, 1.624, 3.392, 2.238, m.tire)
    left.box(0.0, 2.411, 2.553, 2.201, 3.867, 0.418, m.graphite)
    left.box(0.0, 2.404, 0.301, 2.171, 3.968, 0.151, m.graphite)
    left.solid(1.163, 2.716, 1.279, 0.326, 0.621, 0.442)
    left.solid(0.716, 0.344, 0.551, 0.565, 0.474, 0.517)
    # The blind catch at the end of the belt returns into the rear wall.
    left.box(0.0, 4.261, 1.358, 2.147, 0.649, 2.192, m.graphite, cut=0.096)
    rear = left.moved(1.073, 4.232, 1.477, yaw=90.0).elevation()
    plant.lock(rear, 0.549, 1.953, m.steel, vents=True, tag=hue)
    left.box(0.0, 0.588, 2.982, 1.884, 0.151, 0.118, m.graphite)
    plant.lock(left.elevation(0.0, 0.514, 2.997), 1.163, 0.264, m.graphite, tag=m.steel)
    for x in (-0.864, 0.864):
        post = left.moved(x, 0.532, 2.63)
        post.box(0.0, 0.0, 0.529, 0.081, 0.103, 1.302, m.steel)
        post.box(0.0, 0.0, 0.417, 0.316, 0.101, 0.139, m.graphite)
    for y in (0.645, 1.851, 3.273):
        right.box(0.0, y, 0.266, 1.969, 0.068, 0.061, m.steel)
    # Light gates mark the way through without narrowing it below 2.2 m.
    for side in (-1.0, 1.0):
        for y in (1.411, 3.311):
            q = m.moved(1.286 * side, y)
            q.box(0.0, 0.0, 1.787, 0.098, 0.138, 3.569, m.steel, True, cut=0.024)
            q.box(-0.035 * side, 0.0, 1.738, 0.106, 0.063, 2.662, hue, cut=0.016)
    for y in (1.411, 3.311):
        q = m.moved(y=y, z=3.513)
        q.box(0.0, 0.0, 0.0, 2.726, 0.176, 0.219, m.graphite)
        strip(q.moved(z=-0.107).pitched(180.0), "gate", 1.935, m.white, DAY if y < 2.0 else None, 1330, 3.627)
