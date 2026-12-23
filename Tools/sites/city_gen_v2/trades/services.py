"""Shallow 6 x 1.8 m returns with actual working space behind a sealed base.

Each is a service frontage. The only opening is the display above the
equipment plinth. None is advertised as a shop, entrance or occupied till.
"""

from math import pi, sin, cos
from .details import bolts, crown, disc, loop, ribbon, sweep, toggle, tube, vent
from .interior import shellwork
from ..tenants50.shop import needle


def threshold(r):
    q = r.m
    shellwork(r)
    base = r.p.sill
    q.box(0.0, 0.833, 0.5 * base, 5.552, 1.624, base, r.frame, True, cut=0.061, segments=2)
    q.box(0.0, 0.844, base - 0.067, 5.623, 1.717, 0.118, r.top, cut=0.051)
    q.box(0.0, -0.006, base - 0.051, 5.441, 0.044, 0.042, r.trim)
    for i in range(6):
        f = q.elevation((i - 2.5) * 0.891, 0.026, base * 0.47)
        f.plate(0.857, base - 0.171, 0.031, r.wall, 0.041)
        for j in range(5):
            f.box(
                0.151 * (j - 2),
                0.0,
                0.037,
                0.096,
                0.071,
                0.029,
                r.trim if (i + j) % 4 == 2 else q.graphite,
                cut=0.019,
            )
    # Hood profiles are defined by the installed units and clear the
    # outward canopy joints. All terminate into the same working height.
    if r.name == "aerator":
        edge = [
            (-2.84, 2.827),
            (-2.331, 3.396),
            (-0.751, 3.396),
            (-0.487, 3.049),
            (0.487, 3.049),
            (0.751, 3.396),
            (2.331, 3.396),
            (2.84, 2.827),
        ]
    elif r.name == "locker":
        edge = [
            (-2.84, 3.327),
            (-0.554, 3.327),
            (-0.108, 2.961),
            (0.604, 2.961),
            (1.024, 3.183),
            (2.84, 3.183),
        ]
    else:
        edge = [(-2.84 + i * 5.68 / 36, 2.831 + 0.534 * abs(sin(pi * i / 12))) for i in range(37)]
    q.solid(0.0, 0.196, 3.663, 5.517, 0.417, 0.724)
    front = q.elevation()
    crown(front, edge, 3.831, -0.427, 0.063, r.frame)
    ribbon(front, [(x, y - 0.011) for x, y in edge], 0.174, 0.031, 0.101, q.graphite)
    tube(front, [(x, y + 0.073) for x, y in edge], 0.039, r.tube, 0.108)
    ribbon(front, [(x, y + 0.169) for x, y in edge], 0.082, 0.044, 0.084, r.trim)
    for i in range(12):
        x = (i - 5.5) * 0.426
        front.box(x, 3.728, 0.067, 0.389, 0.079, 0.063, r.top, cut=0.022)
    # Two physically mounted task sources, both behind the yard clearance.
    for sign, key in ((-1.0, "bay"), (1.0, "fill")):
        h = {"locker": 2.769, "bloom": 2.833, "aerator": 3.128}[r.name]
        p = q.moved(sign * 1.385, 0.109, h)
        for x in (-0.849, 0.849):
            p.box(x, 0.063, 0.5 * (3.612 - h), 0.048, 0.123, 3.612 - h, q.graphite)
        p.box(0.0, 0.0, 0.098, 1.986, 0.319, 0.167, r.top, cut=0.041)
        p.box(0.0, -0.021, 0.021, 1.834, 0.192, 0.054, r.lens, cut=0.032)
        p.fixture(key, (0.0, -0.026, -0.035), (0.0, 0.142, -1.0), (1.722, 0.151), 984, 3.387, r.spill)


def pump(r, side):
    q = r.m.moved(x=side * 1.431, y=0.891, z=r.p.sill, side=side)
    # A true pressure vessel, including soft ends, inspection band and
    # curved return before the gas reaches the vertical manifold.
    q.solid(0.0, 0.0, 1.086, 1.346, 1.234, 2.164, cut=0.398)
    q.lathe(
        [
            (-0.007, 0.328),
            (0.053, 0.466),
            (0.193, 0.582),
            (0.32, 0.621),
            (1.61, 0.621),
            (1.796, 0.548),
            (1.922, 0.396),
            (2.019, 0.216),
        ],
        q.slate,
        26,
    )
    for z in (0.496, 1.438):
        q.drum(0.0, 0.0, z, 0.664, 0.664, 0.12, r.trim, 25)
        for i in range(8):
            f = q.moved(yaw=i * 45.0)
            f.box(0.0, -0.653, z, 0.156, 0.096, 0.171, q.graphite, cut=0.028)
            f.elevation(0.0, -0.698, z).drum(0.0, 0.0, 0.009, 0.032, 0.032, 0.039, q.steel, 6)
    f = q.elevation(0.0, -0.503, 0.982)
    f.plate(0.849, 0.637, 0.161, q.graphite, 0.108)
    needle(f.moved(-0.157, 0.0, 0.144), 0.222, 76.0 + 44.0 * side, q.steel, r.trim, q.tire)
    for j in range(3):
        f.box(0.197, 0.103 * (j - 1), 0.144, 0.126, 0.053, 0.084, r.tube if j == 1 else q.steel)
    q.cable(
        [
            (0.0, 0.0, 1.951),
            (0.0, 0.0, 2.129),
            (0.079, 0.0, 2.234),
            (0.203, 0.0, 2.317),
            (0.742, 0.0, 2.317),
            (0.913, 0.0, 2.23),
            (0.973, 0.0, 2.071),
            (0.973, 0.0, 0.0),
        ],
        0.291,
        q.steel,
        16,
    )
    for z in (0.139, 1.466, 1.781):
        q.drum(0.973, 0.0, z, 0.191, 0.191, 0.097, r.frame, 15)
        q.drum(0.973, 0.0, z + 0.066, 0.197, 0.197, 0.074, r.trim, 15)
    q.drum(0.0, 0.0, 2.006, 0.263, 0.263, 0.126, q.tire, 16)
    q.drum(0.0, 0.0, 2.071, 0.218, 0.218, 0.073, q.arc, 16)
    q.beam((0.486, 0.0, 2.317), (0.574, 0.0, 2.317), 0.358, q.graphite, n=14)
    for j in range(5):
        f = q.moved(y=-0.193 + j * 0.127)
        f.beam((-0.93, 0.0, 0.168), (-0.93, 0.0, 2.104), 0.071, q.steel if j % 2 else q.bronze, n=7)
        f.beam((-0.93, 0.0, 2.104), (-0.412, 0.0, 1.658), 0.068, r.trim, n=7)
    for i in range(3):
        a = q.elevation(y=-0.413 - 0.081 * i)
        for j in (-1.0, 1.0):
            g = a.moved(y=1.414 + j * 0.116)
            g.drum(0.389, 0.0, 0.018, 0.053, 0.053, 0.192, q.graphite, 9)
        sweep(
            a,
            ((0.422, 0.166), (0.864, 0.028), (0.818, 1.263 - 0.076 * i), (0.441, 1.361)),
            0.043,
            q.bronze if i % 2 else q.tire,
        )
    q.box(0.577, -0.513, 1.348, 0.357, 0.323, 0.217, r.frame, cut=0.036)
    q.box(0.526, -0.512, 0.182, 0.354, 0.311, 0.182, r.frame, cut=0.024)
    q.box(0.468, -0.419, 0.397, 0.211, 0.244, 0.474, q.graphite, cut=0.056)


def aerator(r):
    m = r.m
    for side in (-1.0, 1.0):
        pump(r, side)
    m.box(0.0, 0.719, 1.603, 1.082, 0.61, 2.514, r.wall, True, cut=0.159)
    p = m.elevation(0.0, 0.414, 1.517)
    p.plate(0.831, 2.066, 0.117, m.graphite, 0.143)
    vent(p.moved(y=0.467, z=0.111), 0.619, 0.783, 9, r.frame, m.steel)
    for i in range(4):
        f = p.moved(y=-0.176 - i * 0.184, z=0.111)
        f.box(-0.137, 0.0, 0.014, 0.227, 0.05, 0.049, r.trim, cut=0.018)
        toggle(f.moved(x=0.169), 0.079, r.frame, r.tube if i == 2 else m.steel)
    for i in range(2):
        m.beam((-2.765, 0.149, 0.59 + i * 0.379), (2.765, 0.149, 0.59 + i * 0.379), 0.051, m.steel, n=8)
    for i in range(5):
        m.drum((i - 2) * 1.26, 0.149, 0.689, 0.041, 0.041, 0.656, r.trim, 10)

    # Supply hoses sag under the lower safety rail and plug into real
    # couplers on the painted pressure vessels.
    for side in (-1.0, 1.0):
        q = m.moved(side=side)
        for j in range(2):
            g = q.moved(z=j * 0.127)
            g.cable(
                [
                    (0.376, 0.43, 1.821),
                    (0.494, 0.27, 1.752),
                    (0.529, 0.172, 1.591),
                    (0.558, 0.098, 1.061),
                    (0.618, 0.071, 0.821),
                    (0.727, 0.047, 0.751),
                    (0.836, 0.067, 0.796),
                    (1.031, 0.21, 1.322),
                    (1.031, 0.474, 1.32),
                ],
                0.056,
                m.tire if not j else r.trim,
                8,
            )
            g.elevation(1.031, 0.322, 1.32).drum(0.0, 0.0, -0.042, 0.052, 0.052, 0.184, m.steel, 9)
        for x in (0.404, 1.729, 2.239):
            q.box(x, 0.149, 0.765, 0.109, 0.129, 0.519, m.graphite, cut=0.024)
            q.box(x, 0.077, 0.754, 0.085, 0.041, 0.266, r.trim)
    # Coiled filling head at one end. The upper return supports the reel.
    f = m.elevation(-2.428, 0.337, 1.931)
    f.box(0.0, -0.607, -0.126, 0.071, 1.732, 0.241, r.trim)
    f.box(0.0, 0.721, -0.126, 0.071, 1.007, 0.241, r.trim)
    f.box(0.0, 1.157, -0.097, 0.117, 0.097, 0.344, r.wall)
    f.drum(0.0, 0.0, 0.058, 0.286, 0.286, 0.224, m.graphite, 21)
    f.solid(0.0, 0.0, 0.041, 0.556, 0.556, 0.286, cut=0.117)
    for i in range(4):
        loop(f.moved(z=0.161), 0.143 + i * 0.044, 0.032, 0.047, m.tire, 24)
    disc(f.moved(z=0.172), 0.11, 0.054, r.trim, 16)
    bolts(f.moved(z=0.221), 0.078, 6)
    f.cable(
        [
            (-0.248, 0.093, 0.201),
            (-0.28, -0.13, 0.205),
            (-0.219, -0.443, 0.189),
            (-0.142, -0.461, 0.188),
            (-0.062, -0.394, 0.162),
            (-0.014, -0.269, 0.031),
        ],
        0.046,
        m.tire,
        8,
    )
    f.moved(-0.044, -0.347, 0.11, yaw=-26.0).box(0.0, 0.0, 0.0, 0.116, 0.231, 0.158, r.trim, cut=0.042)


def parcel(p, w, d, h, skin, trim):
    p.box(0.0, 0.0, h * 0.5, w, d, h, skin, True, cut=0.032)
    for side in (-1.0, 1.0):
        x = w * 0.296 * side
        p.box(x, 0.0, h * 0.5, 0.039, d + 0.024, h + 0.016, p.graphite, cut=0.011)
        p.box(x, -0.5 * d - 0.009, h * 0.671, 0.081, 0.032, 0.072, trim, cut=0.008)
        p.box(x, -0.5 * d - 0.023, h * 0.681, 0.053, 0.012, 0.023, p.tire)
    p.box(0.0, -0.5 * d + 0.001, 0.036, w - 0.028, 0.037, 0.063, trim)
    p.box(0.0, -0.5 * d + 0.001, h - 0.039, w - 0.028, 0.034, 0.054, trim)
    p.box(0.0, -0.5 * d, 0.67 * h, 0.072, 0.038, 0.179, trim, cut=0.019)
    p.drum(0.0, 0.0, h, 0.052, 0.052, 0.043, p.steel, 9)


def return_bay(q, h, r):
    """The goods chute has a partially raised tambour, roller bed and parcel."""
    k = q.moved(y=-0.373, z=h * 0.5)
    for side in (-1.0, 1.0):
        k.box(0.282 * side, -0.073, 0.0, 0.058, 0.228, h - 0.048, q.steel)
        k.box(0.277 * side, -0.194, 0.023, 0.029, 0.026, h - 0.117, q.tire)
    for j in range(5):
        k.box(
            0.0, -0.056, h * 0.5 - 0.043 - 0.063 * j, 0.517, 0.121, 0.056, r.frame if j else r.wall, cut=0.015
        )
    k.box(0.0, -0.123, h * 0.5 - 0.319, 0.491, 0.031, 0.018, r.tube)
    p = k.moved(0.0, -0.227, 0.058 - h * 0.5)
    p.box(0.0, 0.0, -0.011, 0.616, 0.512, 0.063, r.top, True, cut=0.021)
    for sign in (-1.0, 1.0):
        p.box(0.28 * sign, 0.0, 0.026, 0.051, 0.493, 0.094, r.trim)
    for j in range(8):
        y = -0.192 + 0.055 * j
        p.beam((-0.281, y, 0.042), (0.281, y, 0.042), 0.048, p.steel, n=8)
    parcel(p.moved(y=-0.008, z=0.063, yaw=4.0), 0.378, 0.277, 0.243, p.hide, r.trim)


def locker(r):
    m = r.m
    for i in range(8):
        x = 0.679 * (i - 3.5)
        big = (i * 3) % 4 == 1
        count = 3 if big else 5 if i % 3 else 4
        w, h = 0.648, 2.445 / count
        # A tilted return rack is bolted across the full rear cassette.
        q = m.moved(x, 0.986, r.p.sill)
        q.box(0.0, 0.141, 1.382, w + 0.025, 1.037, 2.786, m.graphite, True, cut=0.031)
        for j in range(count):
            if i == 3 and j == 1:
                return_bay(q.moved(z=j * h), h, r)
                continue
            f = q.elevation(0.0, -0.373, (j + 0.5) * h)
            slide = 0.253 if i == 2 and j == 2 else 0.083 + 0.053 * ((i + 3 * j) % 3 == 1)
            skin = r.frame if (i + 5 * j) % 5 else r.wall
            f.plate(w, h - 0.023, slide, r.top, 0.034)
            f.moved(z=slide - 0.006).plate(w - 0.048, h - 0.062, 0.053, skin, 0.047)
            g = f.moved(z=slide + 0.037)
            g.box(-0.038, 0.013, 0.018, 0.24, 0.083, 0.031, m.tire, cut=0.027)
            g.box(-0.041, 0.027, 0.039, 0.206, 0.023, 0.041, r.trim)
            g.box(0.203, 0.002, 0.011, 0.029, 0.107, 0.031, r.tube if (i + j) % 4 else m.graphite)
        q.box(0.0, 0.0, 2.539, w, 0.836, 0.173, r.trim, cut=0.043)
        for j in range(3):
            q.box((j - 1) * 0.116, -0.412, 2.533, 0.078, 0.026, 0.074, m.graphite)
        q.box(-0.291, -0.431, 1.278, 0.046, 0.109, 2.45, m.steel)
        q.box(-0.289, -0.471, 1.142, 0.024, 0.022, 1.967, r.wall)
        if i in (0, 3, 6):
            q.box(0.0, -0.451, 0.041, 0.484, 0.576, 0.123, r.top, cut=0.049)
            q.box(0.0, -0.537, 0.114, 0.451, 0.463, 0.082, r.frame, cut=0.041)
    # The descending claw holds an actual parcel between the guide rails.
    m.box(0.0, 0.254, 2.933, 5.611, 0.227, 0.141, m.graphite, True, cut=0.041)
    m.box(0.0, 0.146, 2.951, 5.371, 0.041, 0.039, r.tube)
    p = m.moved(0.484, 0.155, 1.111)
    p.box(0.0, 0.0, 1.741, 0.502, 0.341, 0.322, r.wall, True, cut=0.053)
    for s in (-1.0, 1.0):
        f = p.moved(x=0.17 * s)
        f.drum(0.0, 0.0, 1.212, 0.058, 0.058, 0.981, m.steel, 10)
        f.drum(0.0, 0.0, 1.557, 0.085, 0.085, 0.197, m.graphite, 10)
        f.drum(0.0, 0.0, 0.738, 0.071, 0.071, 0.131, r.wall, 9)
    p.box(0.0, 0.0, 0.623, 0.743, 0.251, 0.171, r.top, True, cut=0.045)
    parcel(p.moved(0.0, 0.023, -0.084), 0.573, 0.337, 0.603, m.orange, m.steel)
    p.box(0.0, 0.0, 1.056, 0.198, 0.099, 0.867, m.steel)
    for i in range(6):
        p.box(0.0, -0.041, 0.857 + i * 0.078, 0.181, 0.035, 0.037, m.graphite)
    for s in (-1.0, 1.0):
        p.elevation(0.327 * s, -0.094, 0.421).drum(0.0, 0.0, 0.013, 0.047, 0.047, 0.051, m.steel, 10)
        p.box(0.327 * s, 0.0, 0.381, 0.092, 0.208, 0.427, r.wall, True, cut=0.037)
        p.box(0.304 * s, 0.0, 0.173, 0.11, 0.183, 0.121, r.trim)
    p.elevation(0.0, -0.123, 0.642).plate(0.214, 0.11, 0.024, r.tube, 0.022)


def bloom(r):
    from .botany import pot, spray

    m = r.m
    from .transoms import vines

    m.box(0.0, 0.821, 2.961, 5.374, 0.139, 0.151, r.top)
    for sign in (-1.0, 1.0):
        m.box(2.527 * sign, 1.267, 2.974, 0.109, 0.976, 0.127, r.trim)
    for i in range(3):
        x = (i - 1) * 1.756
        vines(r, m.elevation(x, 0.755, 2.943))
        f = m.moved(x, 0.873, r.p.sill)
        for side in (-1.0, 1.0):
            f.beam((side * 0.689, -0.364, 0.061), (side * 0.689, 0.521, 1.044), 0.117, r.trim)
            f.box(side * 0.693, 0.558, 0.501, 0.107, 0.182, 1.043, r.top)
        f.box(0.0, 0.69, 0.734, 1.461, 0.088, 1.476, r.top, True)
        for j in range(3):
            u = f.moved(y=-0.526 + j * 0.463, z=0.41 * j)
            u.box(0.0, 0.0, 0.153 - 0.205 * j, 1.705, 0.454, 0.317 + 0.41 * j, r.frame, True, cut=0.039)
            u.box(0.0, -0.222, 0.194, 1.609, 0.035, 0.044, r.trim)
            for z in range(4):
                phase = 1.845 * (i + 2 * j + 5 * z)
                a = u.moved((z - 1.5) * 0.417, 0.027 * sin(phase), 0.302, yaw=phase * 15.0)
                root = pot(
                    a,
                    0.147 + 0.027 * cos(phase),
                    0.231 + 0.051 * sin(phase),
                    (m.enamel, m.steel, m.blue, m.adobe, m.sage)[(i * 2 + j + z) % 5],
                    r.trim,
                    11,
                )
                lift = 0.296 + 0.123 * ((i + i * j + z) % 4)
                spray(root, lift, 0.236, 6)
                if (i + j * 3 + z) % 6 == 4:
                    continue
                root.beam((0.0, 0.0, -0.015), (0.073, 0.0, lift), 0.022, m.sage, n=6)
                head = root.moved(0.073, 0.0, lift).pitched(-31.0 + 27.0 * sin(phase))
                for k in range(5):
                    b = head.moved(yaw=72.0 * k)
                    b.pitched(24.0).drum(
                        0.045,
                        0.0,
                        0.0,
                        0.066,
                        0.062,
                        0.032,
                        (m.wine, m.honey, m.linen, m.red)[(i + j + z) % 4],
                        7,
                    )
                head.drum(0.0, 0.0, 0.021, 0.041, 0.041, 0.053, m.orange, 7)
        for s in (-1.0, 1.0):
            g = f.moved(x=s * 0.688, y=-0.207)
            g.beam((0.0, 0.0, 2.819), (0.0, 0.0, 2.086), 0.023, r.trim, n=6)
            # Hang from the hood on the inner side, above the upper buds.
            g.beam((0.0, 0.0, 2.816), (0.0, -0.354, 2.816), 0.044, r.trim)
            p = pot(g.moved(z=2.064), 0.122, 0.203, m.graphite, r.trim)
            spray(p, 0.302, 0.174, 6)
        f.solid(0.0, -0.277, 0.77, 1.61, 0.749, 1.464, cut=0.116)


def fit(r):
    threshold(r)
    {"aerator": aerator, "locker": locker, "bloom": bloom}[r.name](r)
