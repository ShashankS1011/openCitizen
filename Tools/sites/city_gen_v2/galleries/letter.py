"""Two cast friezes, a ventilated return and roof collectors for Civic Mail.

A coastal tern on the southern wall faces the dispatch lane. Its wing
folds over the route, modelled as a series of hammered facets. The road
door, glazing, side of the working tube and all baggage stay clear.
"""

from __future__ import annotations

from math import cos, sin, pi, tau

from ..harbour import metal
from ..streets.plan import CIVIC as CIVIC
from .shapes import CELL, arc, roundel, slats


def medal(q, x, y, r, slot):
    p = q.moved(x=x, y=y)
    p.drum(0.0, 0.0, 0.002, r, r, 0.012, p.bronze, n=24)
    p.drum(0.0, 0.0, 0.009, 0.879 * r, 0.879 * r, 0.011, slot, n=24)
    p.ring(0.0, 0.0, 0.014, 0.771 * r, 0.771 * r, 0.089 * r, 0.011, p.brass, 24)


def feather(q, points, z, slot, *, weight=0.015):
    """A flat fold with the outer arris raised to catch raking light."""
    a, b, c = points
    if (b[0] - a[0]) * (c[1] - a[1]) < (c[0] - a[0]) * (b[1] - a[1]):
        a, b = b, a
    q.loft([[(*a, 0.001), (*b, 0.001), (*c, 0.001)], [(*a, z), (*b, z + 0.002), (*c, z + weight)]], slot)


def fly(q):
    # The strips across this screen are staggered around one nadir, with
    # long shallow arcs following the outer wing and shorter lines below.
    for k in range(6):

        def at(x):
            return 0.19 + 0.163 * k + 0.23 * sin(1.243 * x + 0.67)

        x0 = -5.594
        points = [(x, at(x) - 1.0, 0.009) for x in (x0 + 11.186 * n / 62.0 for n in range(63))]
        metal.bend(q, points, 0.015, 0.038 if k in (0, 5) else 0.018, q.bronze, along=(0.0, 0.0, 1.0))
    s = q.moved(x=-0.779, y=0.105)
    for r, depth, mat in ((1.682, 0.092, q.brass), (1.781, 0.026, q.bronze), (1.47, 0.058, q.bronze)):
        s.ring(0.0, 0.0, 0.016, r, r, depth, 0.029, mat, 72)
    for j in range(60):
        p = s.moved(yaw=j * 6.0)
        p.box(
            1.55, 0.0, 0.022, 0.163 if j % 5 == 0 else 0.078, 0.027, 0.024, q.lit if j % 15 == 0 else q.brass
        )

    # Split tail and back wing. All coordinates are in elevation metres.
    a = (1.266, -0.236)
    b = (1.54, -0.626)
    c = (2.386, -0.368)
    d = (4.643, 0.763)
    e = (3.913, -1.276)
    feather(q, (a, b, d), 0.022, q.bronze)
    feather(q, (a, c, d), 0.031, q.brass)
    feather(q, (a, b, e), 0.026, q.steel)
    feather(q, (b, c, e), 0.035, q.brass)
    shoulder = (-1.227, 0.271)
    edge = (-0.177, 1.741)
    top = (2.95, 1.472)
    fold = (0.27, 0.695)
    feather(q, (shoulder, top, edge), 0.024, q.hull)
    feather(q, (shoulder, fold, top), 0.031, q.steel)
    feather(q, (shoulder, edge, fold), 0.035, q.brass)
    feather(q, (edge, fold, top), 0.042, q.hull)
    feather(q, (shoulder, (0.189, 0.159), (0.871, 0.886)), 0.031, q.bronze)
    # Sloping keel, marked cap and long scarlet bill.
    n = (-2.761, 0.193)
    head = (-2.248, 0.629)
    soul = (-1.627, 0.277)
    low = (-1.546, -0.296)
    mid = (-0.401, -0.539)
    tip = (1.827, -0.514)
    arm = (0.29, 0.061)
    feather(q, (n, head, low), 0.037, q.hull)
    feather(q, (head, soul, low), 0.038, q.hull)
    feather(q, (soul, low, shoulder), 0.038, q.hull)
    feather(q, (shoulder, mid, low), 0.047, q.linen)
    feather(q, (shoulder, arm, mid), 0.046, q.hull)
    feather(q, (arm, mid, tip), 0.052, q.hull)
    feather(q, (arm, tip, (2.166, 0.013)), 0.038, q.brass)
    feather(q, (mid, tip, (0.829, -0.688)), 0.033, q.steel)
    feather(q, (n, (-3.936, -0.007), (-2.302, 0.25)), 0.038, q.wine, weight=0.019)
    feather(q, ((-3.936, -0.007), (-2.574, 0.117), (-2.302, 0.25)), 0.042, q.brass, weight=0.009)
    feather(q, (n, head, (-1.42, 0.352)), 0.06, q.tire, weight=0.008)
    feather(q, (n, (-1.42, 0.352), (-2.081, 0.314)), 0.06, q.tire, weight=0.008)
    eye = q.moved(-2.328, 0.344, 0.052)
    eye.drum(0.0, 0.0, 0.009, 0.067, 0.067, 0.023, q.brass, 14)
    eye.drum(0.0, 0.0, 0.026, 0.034, 0.034, 0.014, q.tire, 10)
    # Large primary feathers are bright above, partly shadowed underneath.
    heel = (-0.759, -1.143)
    far = (1.904, -1.826)
    bend = (-0.237, -0.849)
    centre = (0.233, -0.67)
    feather(q, (shoulder, heel, far), 0.057, q.bronze)
    feather(q, (shoulder, heel, bend), 0.065, q.brass)
    feather(q, (heel, bend, far), 0.07, q.hull, weight=0.007)
    feather(q, (shoulder, centre, bend), 0.066, q.hull)
    feather(q, (centre, bend, far), 0.069, q.brass, weight=0.009)
    # The sunlit origin and the last small destination.
    medal(q, -4.58, 1.087, 0.466, q.hull)
    medal(q, 4.754, -0.918, 0.312, q.cobalt)
    for i in range(11):
        a = tau * i / 11.0
        q.drum(-4.58 + 0.595 * cos(a), 1.087 + 0.595 * sin(a), 0.007, 0.024, 0.024, 0.016, q.brass, n=8)
    for i in range(7):
        q.box(3.318 + 0.297 * i, 1.421, 0.006, 0.161, 0.045, 0.014, q.brass)


def compass(q):
    # Seen from the upper court, this panel shows the same coast at night.
    # An old astrolabe on the forecourt provides the orbit and lunar phases.
    moon = q.moved(-2.179, 0.116)
    moon.drum(0.0, 0.0, 0.008, 1.282, 1.282, 0.026, q.slate, n=68)
    moon.ring(0.0, 0.0, 0.03, 1.338, 1.338, 0.094, 0.029, q.brass, 68)
    moon.ring(0.0, 0.0, 0.006, 1.458, 1.458, 0.032, 0.021, q.bronze, 72)
    # A crescent raised above the cooler face of the disc.
    sections = []
    for j in range(39):
        a = 1.431 * (2.0 * j / 38.0 - 1.0)
        x, y = 1.232 * cos(a), 1.232 * sin(a)
        sections.append([(x * 0.38, y, 0.014), (x * 0.38, y, 0.042), (x, y, 0.052), (x, y, 0.014)])
    moon.loft(sections, q.hull)
    for j in range(14):
        x = -0.222 - 0.078 * j
        y = 0.345 * sin(j * 0.742 + 0.218)
        moon.drum(x, y, 0.02, 0.054 if j % 4 == 0 else 0.028, 0.026, 0.015, q.bronze, 8)
    # The inner ellipse is recessed behind the foreground orbit.
    orbit = moon.moved(yaw=18.0)
    arc(orbit, 0.0, tau, 3.024, 0.599, 0.009, 0.089, 0.021, q.bronze, 87)
    arc(orbit, pi - 0.289, tau + 0.289, 3.024, 0.599, 0.053, 0.077, 0.026, q.brass, 64)
    for j in range(33):
        a = pi - 0.188 + (pi + 0.376) * j / 32
        orbit.drum(
            3.024 * cos(a), 0.599 * sin(a), 0.03, 0.026, 0.026, 0.061, q.lit if j % 8 == 0 else q.brass, 10
        )
    for j in range(5):
        p = q.moved(0.818 + 0.968 * j, 0.739 + 0.351 * cos(j * 0.63))
        p.drum(0.0, 0.0, 0.008, 0.261, 0.261, 0.026, q.bronze, 28)
        p.drum(0.0, 0.0, 0.02, 0.194, 0.194, 0.026, q.hull if j == 1 else q.slate, 28)
        if j != 1:
            p.ring(0.0, 0.0, 0.028, 0.143, 0.143, 0.024, 0.019, q.brass, 22)
    # Angular quartz skyline under a long low bank of cloud.
    skyline = [
        (0.23, -1.146),
        (0.852, -0.529),
        (1.0, -0.597),
        (1.78, 0.016),
        (2.136, -0.197),
        (2.631, 0.157),
        (3.473, -0.437),
        (4.059, -0.121),
        (5.239, -0.99),
    ]
    for i, (a, b) in enumerate(zip(skyline, skyline[1:])):
        p = (a[0], -1.384)
        r = (b[0], -1.384)
        feather(q, (p, r, a), 0.019, q.slate, weight=0.006)
        feather(q, (r, a, b), 0.028, q.brass if i % 2 else q.steel, weight=0.009)
    for j in range(3):
        q.box(1.62 + 0.236 * j, -1.453 - 0.115 * j, 0.007, 7.227 - 0.787 * j, 0.048, 0.023, q.brass)
    for x, y, h in (
        (-4.781, 1.466, 0.103),
        (0.078, 1.448, 0.089),
        (-4.148, -1.127, 0.095),
        (-4.874, -0.563, 0.071),
        (-3.995, 0.977, 0.067),
        (-0.411, -0.783, 0.076),
        (4.202, 1.283, 0.087),
    ):
        for a in (0.0, 90.0):
            q.moved(x, y, yaw=a).box(0.0, 0.0, 0.006, 0.036, h * 2.0, 0.021, q.brass, cut=0.017)


def broad(p, starboard=True):
    # The five existing timbers stand 235 mm proud of the structural wall.
    # A lit fascia catches the cornice. Below eye height the new relief stays
    # within the original projection plus one palm.
    p.box(0.0, 2.596, -0.009, 11.622, 4.281, 0.034, p.cobalt, cut=0.203)
    p.rim(0.0, 2.573, -0.003, 11.713, 4.343, 0.117, 0.283, 0.033, p.bronze, 4)
    p.rim(0.0, 2.573, 0.001, 11.46, 4.093, 0.029, 0.167, 0.026, p.brass, 4)
    p.box(0.0, 4.786, 0.091, 11.741, 0.118, 0.273, p.graphite, cut=0.055)
    p.box(0.0, 4.727, 0.146, 11.434, 0.048, 0.082, p.lit)
    for i in range(6):
        x = (i - 2.5) * 1.87
        p.box(x, 4.802, 0.225, 1.851, 0.151, 0.071, p.brass)
        p.box(x, 0.343, 0.005, 1.802, 0.177, 0.038, p.bronze)
        for s in (-1.0, 1.0):
            roundel(p, x + 0.796 * s, 0.344, 0.027, 0.039)
    if starboard:
        fly(p.moved(y=2.586, z=0.005))
    else:
        compass(p.moved(y=2.588, z=0.005))


def back(p):
    """Fresh-air intakes and the service side of the white ceramic rear wall."""
    p.box(0.0, 0.462, 0.005, 17.224, 0.687, 0.038, p.graphite, cut=0.078)
    p.box(0.0, 0.847, 0.029, 17.303, 0.094, 0.072, p.brass)
    for i in range(7):
        x = (i - 3.0) * 2.371
        a = p.moved(x)
        a.box(0.0, 0.427, 0.031, 2.254, 0.476, 0.023, metal.STONE, cut=0.075)
        a.rim(0.0, 2.342, -0.006, 2.31, 2.723, 0.088, 0.174, 0.074, p.bronze, 4)
        a.box(0.0, 2.342, 0.011, 2.165, 2.578, 0.048, p.slate, cut=0.087)
        a.box(0.0, 2.366, 0.031, 1.799, 2.219, 0.032, p.graphite, cut=0.051)
        if i in (0, 6):
            slats(a.moved(y=2.366, z=0.046), 1.675, 2.133, 17, p.bronze, throw=0.074, slope=0.033)
            a.box(0.0, 2.372, 0.073, 0.067, 2.249, 0.103, p.graphite)
        elif i != 3:
            # Vent cassettes and their pair of carrying straps.
            plate = a.moved(y=2.361, z=0.038)
            plate.box(0.0, 0.0, 0.0, 1.68, 2.103, 0.028, p.cobalt, cut=0.126)
            for s in (-1.0, 1.0):
                plate.box(s * 0.724, 0.0, 0.011, 0.054, 1.93, 0.057, p.bronze)
                plate.box(0.0, s * 0.898, 0.026, 1.526, 0.066, 0.029, p.brass)
                for j in range(6):
                    v = (j - 2.5) * 0.281
                    plate.box(s * 0.333, v, 0.017, 0.571, 0.22, 0.026, p.slate, cut=0.047)
                    for h in (-1, 0, 1):
                        plate.box(s * 0.333, v + h * 0.069, 0.032, 0.414, 0.027, 0.035, p.graphite)
                        if h == 0 and j == (i + 1) % 5:
                            plate.box(s * 0.333, v, 0.051, 0.294, 0.016, 0.012, p.brass)
            plate.box(0.0, 0.0, 0.028, 0.107, 1.787, 0.035, p.graphite)
        else:
            # Each vent cap is shaped like the stamped flap under the sorting
            # lever. Narrow copper reveals still read in shadow.
            a.box(0.0, 2.351, 0.051, 1.71, 2.12, 0.017, p.timber, cut=0.031)
            for s in (-1.0, 1.0):
                a.beam((s * 0.824, 2.667, 0.063), (0.0, 2.07, 0.063), 0.056, p.brass, 0.027)
                a.beam((s * 0.807, 1.593, 0.061), (s * 0.264, 2.243, 0.061), 0.039, p.bronze, 0.026)
            medal(a.moved(z=0.055), 0.0, 2.051, 0.173, p.cobalt)
        for s in (-1.0, 1.0):
            for z in (1.134, 3.55):
                roundel(a, s * 0.986, z, 0.036, 0.046)
        # The clerestories sit in the shade of the projecting cornice.
        a.box(0.0, 4.315, 0.018, 2.301, 1.05, 0.063, p.graphite, cut=0.141)
        a.box(0.0, 4.318, 0.066, 2.097, 0.889, 0.051, CELL, cut=0.096)
        for s in (-1.0, 1.0):
            a.box(s * 0.597, 4.32, 0.093, 0.066, 0.908, 0.037, p.brass)
        if i in (1, 2, 4):
            a.box(0.0, 4.494, 0.103, 1.051, 0.042, 0.028, p.lit)
        a.box(0.0, 4.816, 0.136, 2.319, 0.137, 0.342, p.bronze)
        a.box(0.0, 4.759, 0.283, 2.286, 0.095, 0.067, p.brass)


def collectors(m):
    """Small-section clamps and framing on the five existing clerestories."""
    for j in range(5):
        x = (j - 2) * 3.386
        p = m.moved(x, 5.674, 6.413)
        for k in range(6):
            y = (k - 2.5) * 1.863
            p.box(0.0, y, 0.015, 1.969, 1.811, 0.044, CELL, cut=0.084)
            p.box(0.0, y, 0.035, 0.039, 1.829, 0.053, p.bronze)
            for s in (-1.0, 1.0):
                p.box(0.974 * s, y, 0.044, 0.069, 1.851, 0.061, p.brass, cut=0.022)
                for n in (-1.0, 1.0):
                    p.box(s * 0.942, y + n * 0.695, 0.056, 0.146, 0.109, 0.047, p.bronze)
        for s in (-1.0, 1.0):
            p.box(0.0, s * 5.648, 0.041, 2.031, 0.118, 0.076, p.bronze)


def build(m):
    broad(m.moved(9.0545, 6.001, yaw=90.0).elevation())
    broad(m.moved(-9.0545, 6.001, yaw=-90.0).elevation(), False)
    back(m.moved(y=12.31, yaw=180.0).elevation())
    collectors(m)
