"""The working kettles share a weather head with the rooftop retort."""

from __future__ import annotations

from math import pi, sin

from .ferment import TUN, height
from .forms import (
    BERRY,
    CLAY,
    COOL,
    HONEY,
    JADE,
    TEAL,
    TILE,
    WET,
    bend,
    deck,
    loop,
    panel,
    polar,
    radial,
    revolved,
    tube,
    turn,
)
from .wares import can, flywheel, gauge, lampwork, table


def kettle(q, r, h, slot, centre=False):
    """Steam jacket and porcelain inspection hatch. Main flue above."""
    p = q
    n = 22 if centre else 16
    q.drum(0.0, 0.0, 0.166, r * 0.816, r * 0.816, 0.292, TILE, 12, True)
    profile = [
        (0.205, 0.579 * r),
        (0.537, 0.818 * r),
        (0.756, 0.938 * r),
        (1.124, r),
        (h - 0.871, 0.974 * r),
        (h - 0.634, 0.881 * r),
        (h - 0.318, 0.569 * r),
        (h - 0.18, 0.368 * r),
        (h, 0.324 * r),
    ]
    revolved(q, profile, slot, n)
    revolved(q, [profile[0], profile[2], profile[4], profile[6], profile[8]], -1, 12, True)
    for z, rr, dye, width in (
        (0.554, 0.859, p.slate, 0.121),
        (0.86, 0.988, p.brass, 0.082),
        (h - 0.912, 1.0, p.slate, 0.236),
        (h - 0.792, 1.021, p.brass, 0.052),
        (h - 0.031, 0.436, p.steel, 0.114),
    ):
        q.drum(0.0, 0.0, z, r * rr, r * rr, width, dye, n)
    for j in range(11 if centre else 7):
        a = j * 360.0 / (11 if centre else 7)
        g = radial(q, 0.0, 0.0, a, r)
        g.box(0.0, 0.029, h - 0.918, 0.076, 0.143, 0.217, p.steel, False, 0.015)
        g.box(0.0, 0.018, 0.847, 0.071, 0.112, 0.132, p.bronze, False, 0.014)
    # The end plate, tapered apron, grab lever and a window into the mash.
    angle = -86.0 if centre else -71.0
    door = radial(q, 0.0, 0.0, angle, r - 0.056, 1.574 if centre else 1.281)
    at = door.elevation()
    k = 0.445 if centre else 0.277
    at.drum(0.0, 0.0, 0.0, k, k, 0.177, p.black, 18)
    loop(at, k * 0.885, 0.084, 0.194 * k, 0.108, p.brass, 18)
    at.drum(0.0, 0.0, 0.088, 0.749 * k, 0.749 * k, 0.047, WET if centre else TILE, 18)
    if centre:
        loop(at, 0.681 * k, 0.109, 0.032, 0.037, TEAL, 18)
        for x in (-0.102, 0.102):
            at.box(x, 0.0, 0.141, 0.032, 0.562, 0.041, p.slate)
    else:
        flywheel(at.moved(z=0.196), 0.227)
        at.drum(0.0, 0.0, 0.141, 0.069, 0.069, 0.207, p.steel, 10)
    for s in (-1.0, 1.0):
        g = radial(q, 0.0, 0.0, -89.0 + s * 43.0, r - 0.044)
        g.box(0.0, 0.032, 1.346, 0.211, 0.118, 0.893, p.slate, False, 0.031)
        g.box(0.0, -0.029, 1.346, 0.073, 0.057, 0.716, p.steel)
        g.box(0.0, -0.058, 1.202, 0.038, 0.031, 0.414, HONEY)
        for i in range(4):
            g.box(0.0, -0.064, 1.126 + i * 0.13, 0.138, 0.029, 0.021, p.black)
        if centre:
            g.beam((0.0, 0.045, 1.881), (0.0, -0.132, 2.277), 0.104, p.steel, n=7)
            gauge(g.elevation(y=-0.136, z=2.293), 0.208, HONEY, 27.0 * s)


def cask(q):
    """Horizontal pressure drum on a raised cradle."""
    p = q
    for x in (-0.563, 0.563):
        p.box(x, 0.0, 0.274, 0.244, 1.317, 0.484, p.slate, False, 0.045)
        p.box(x, 0.0, 0.184, 0.343, 1.387, 0.138, p.timber, True, 0.039)
        for s in (-1.0, 1.0):
            p.beam((x, s * 0.543, 0.227), (x, s * 0.603, 0.834), 0.129, p.steel)
    g = p.section(0.0, 0.0, 1.099)
    profile = [
        (-0.894, 0.486),
        (-0.843, 0.578),
        (-0.562, 0.663),
        (0.0, 0.702),
        (0.593, 0.655),
        (0.847, 0.586),
        (0.896, 0.498),
    ]
    revolved(g, profile, p.timber, 16)
    revolved(g, [profile[0], profile[2], profile[4], profile[6]], -1, 10, True)
    for x in (-1.0, 1.0):
        loop(g, 0.568, x * 0.823, 0.107, 0.072, p.brass, 16)
        loop(g, 0.654, x * 0.544, 0.074, 0.13, p.black, 16)
        loop(g, 0.682, x * 0.242, 0.044, 0.054, p.steel, 16)
    for j in range(10):
        a = radial(g, 0.0, 0.0, 36.0 * j)
        tube(a, [(0.0, -r, z) for z, r in profile], 0.018, p.bronze, 5)
    g.drum(0.0, 0.0, -0.91, 0.403, 0.403, 0.051, TILE, 14)
    g.drum(0.0, 0.0, -0.976, 0.138, 0.138, 0.157, p.steel, 12)
    flywheel(g.moved(z=-1.064).elevation().elevation(), 0.269, True)
    p.drum(0.0, 0.0, 1.86, 0.224, 0.224, 0.202, p.brass, 12)
    tube(
        p,
        [
            (0.0, 0.0, 1.819),
            (0.0, 0.0, 2.286),
            (0.086, 0.0, 2.445),
            (0.242, 0.0, 2.56),
            (0.691, 0.0, 2.564),
            (1.035, 0.237, 2.61),
            (1.257, 0.743, 2.716),
            (1.341, 1.182, 2.83),
        ],
        0.093,
        p.steel,
        9,
    )


def trough(p):
    """Curved stainless rinsing basin with a slotted work end."""
    table(p, 2.879, 0.69, 0.954, p.slate, p.steel, 0.267)
    for j in range(12):
        x = (j - 5.5) * 0.194
        panel(p, x, -0.277, 0.514, 0.077, 0.495, 0.063, TILE, 0.019)
    p.box(0.0, -0.293, 0.745, 2.487, 0.098, 0.046, p.brass)
    q = p.moved(-0.387, 0.0, 0.954)
    q.rim(0.0, 0.0, -0.031, 1.886, 0.618, 0.066, 0.177, 0.108, p.brass, 3)
    q.box(0.0, 0.0, 0.017, 1.793, 0.531, 0.038, WET, False, 0.163, 3)
    for s in (-0.686, 0.524):
        tube(
            q,
            [
                (s, -0.283, 0.043),
                (s, -0.283, 0.348),
                (s, -0.232, 0.415),
                (s, -0.124, 0.449),
                (s, 0.068, 0.446),
                (s, 0.126, 0.389),
                (s, 0.126, 0.321),
            ],
            0.032,
            p.steel,
        )
        q.drum(s, -0.283, 0.134, 0.068, 0.068, 0.108, p.black, 10)
        q.drum(s, -0.283, 0.194, 0.071, 0.071, 0.041, TEAL, 10)
    for j in range(7):
        p.box(0.68 + j * 0.097, 0.0, 0.959, 0.051, 0.551, 0.046, p.black)
    for j in range(2):
        can(p.moved(0.812 + 0.31 * j, (-1) ** j * 0.087, 0.981), 0.119, 0.196, TILE, p.brass)


def louvres(p):
    q = p.moved(6.978, 6.826)
    q.box(0.0, 0.0, 0.454, 7.643, 0.173, 0.872, TILE, True, 0.05)
    q.box(0.0, 0.0, 0.827, 7.738, 0.262, 0.105, p.brass)
    q.box(0.0, 0.0, 3.58, 7.743, 0.189, 0.249, p.slate)
    for j in range(5):
        x = (j - 2) * 1.826
        q.box(x, 0.0, 1.837, 0.141, 0.184, 3.562, p.bronze, True, 0.024)
        for z in (0.716, 1.042, 3.324):
            q.box(x, 0.0, z, 0.246, 0.278, 0.084, p.steel, False, 0.044)
    for j in range(4):
        x = (j - 1.5) * 1.826
        hinge = q.moved(x, 0.0, 3.434)
        for k in range((3, 2, 6, 4)[j]):
            a = turn(hinge, 0, 0.0, -0.171 * k, 21.0)
            a.box(0.0, 0.0, 0.0, 1.76, 0.167, 0.136, p.timber)
            a.box(0.0, 0.079, 0.056, 1.721, 0.059, 0.021, p.brass)
        q.box(x, 0.0, 0.18, 1.714, 0.246, 0.112, p.black)
        for s in (-1, 1):
            u = x + s * 0.461
            q.box(u, 0.0, 0.48, 0.787, 0.213, 0.362, p.slate, False, 0.068)
            g = q.moved(u, 0.0, yaw=180.0)
            if j in (1, 3):
                panel(g, 0.0, -0.099, 0.468, 0.627, 0.187, 0.039, p.black, 0.064)
                for m in range(6):
                    g.box(0.092 * (m - 2.5), -0.121, 0.471, 0.031, 0.023, 0.211, p.bronze)
            else:
                panel(g, 0.0, -0.104, 0.479, 0.487, 0.142, 0.061, p.steel, 0.054)
                panel(g, 0.0, -0.134, 0.474, 0.199, 0.077, 0.033, p.slate, 0.022)
    # An open maintenance hatch on the rear, below the radiators.
    q.box(0.0, 0.0, 1.281, 7.507, 0.209, 0.071, p.steel)
    q.box(0.0, 0.0, 2.212, 7.467, 0.151, 0.034, p.brass)


def jacket(p, r, h, centre):
    # A finned shoulder protects the mating threads at each seam.
    for j in range(12):
        t = j * 30.0 + 4.0
        g = radial(p, 0.0, 0.0, t, r)
        a = (0.0, 0.051 * r, h - 0.891)
        b = (0.0, 0.482 * r, h - 0.239)
        bend(g, [a, (0.0, 0.123 * r, h - 0.599), b], 0.054, 0.054, p.brass)
        if j % 2:
            g.box(0.0, 0.099 * r, h - 0.626, 0.118, 0.107, 0.094, p.slate, False, 0.021)
            g.elevation(y=-0.026, z=h - 0.944).drum(0.0, 0.0, 0.0, 0.044, 0.044, 0.154, p.steel, 6)
    # Dual feeds to the receptacle at knee height. The drip shelf sits
    # clear of the protected middle lane even at the widest belly.
    if centre:
        door = p.moved(y=-r)
        deck(door, 0.0, 0.031, 0.53, 0.639, 0.418, 0.052, p.steel, 0.124)
        for x in (-0.142, 0.142):
            tube(
                door,
                [(x, 0.307, 0.73), (x, 0.032, 0.73), (x, -0.046, 0.717), (x, -0.064, 0.674)],
                0.033,
                p.brass,
            )
            door.drum(x, 0.0, 0.796, 0.036, 0.036, 0.132, p.bronze, 10)
            door.drum(x, 0.0, 0.861, 0.066, 0.066, 0.032, BERRY, 9)
            door.drum(x, -0.071, 0.584, 0.074, 0.074, 0.023, p.black, 10)
        for j in (-1.0, 1.0):
            q = p.moved(yaw=125 * j)
            g = q.elevation(y=-r + 0.048, z=1.675)
            g.drum(0.0, 0.0, 0.0, 0.214, 0.214, 0.197, p.steel, 12)
            g.drum(0.0, 0.0, 0.116, 0.147, 0.147, 0.124, p.black, 12)
            tube(
                q,
                [
                    (0.0, -r - 0.069, 1.675),
                    (0.0, -r - 0.171, 1.67),
                    (0.0, -r - 0.228, 1.784),
                    (0.0, -r - 0.224, 2.37),
                    (0.0, -r - 0.139, 2.526),
                    (0.0, -r + 0.094, 2.588),
                ],
                0.071,
                p.bronze,
            )
    # The heat exchanger runs well clear of the chamber doors.
    start = 13.0
    path = []
    for j in range(29):
        t = j / 28.0
        x = polar(r * (1.019 + 0.019 * sin(pi * t)), start + t * 153.0, 1.121 + 0.271 * t)
        path.append(x)
    for z in (0.0, 0.152):
        q = p.moved(z=z)
        tube(q, [polar(r * 0.857, start, 1.12), *path, polar(r * 0.878, 166.0, 1.38)], 0.047, p.brass, 7)
    if centre:
        # Calibrated arc around the higher inspector glass.
        q = radial(p, 0.0, 0.0, -86.0, r - 0.005, 1.574).elevation()
        for j in range(5):
            g = radial(q, 0.0, 0.0, 48.0 + 21.0 * j, 0.356, 0.119)
            g.box(0.0, 0.0, -0.028, 0.038, 0.083, 0.042, p.slate)


def returns(p):
    # Cooler on the receiving bench, with lit status eyepieces and
    # pressure seals at both ends. Customers can see the bottling line.
    g = p.moved(0.0, 0.098, 1.681)
    deck(g, 0.0, 0.0, 0.0, 2.271, 0.642, 0.114, p.slate, 0.114)
    g.box(0.0, 0.232, 0.247, 2.319, 0.138, 0.31, p.blue, False, 0.06)
    for j in range(5):
        a = g.moved((j - 2.0) * 0.391, -0.072)
        a.drum(0.0, 0.0, 0.162, 0.17, 0.17, 0.166, p.steel, 12)
        a.drum(0.0, 0.0, 0.257, 0.152, 0.152, 0.08, p.black, 12)
        a.drum(0.0, 0.0, 0.278, 0.128, 0.128, 0.079, TEAL if j % 3 else HONEY, 12)
        if j != 3:
            can(a.moved(z=0.314), 0.109, 0.367, p.timber if j % 2 else TILE, CLAY)
        a.drum(0.0, 0.0, 0.913, 0.041, 0.041, 0.519, p.brass, 9)
        a.drum(0.0, 0.0, 0.761, 0.084, 0.084, 0.1, p.steel, 9)
    g.box(0.0, -0.072, 1.16, 2.28, 0.296, 0.158, p.timber, False, 0.066)
    # Drip guards under the tubing.
    for s in (-1, 1):
        a = g.moved(0.74 * s, 0.0)
        a.box(0.0, 0.346, 0.196, 0.751, 0.114, 0.274, TILE, False, 0.048)
        a.box(0.0, 0.401, 0.196, 0.48, 0.051, 0.04, p.brass)
    for j in range(3):
        panel(p, (j - 1) * 0.716, -0.509, 0.406, 0.629, 0.393, 0.067, p.timber, 0.073)
        for k in range(3):
            panel(p, (j - 1) * 0.716, -0.547, 0.326 + 0.08 * k, 0.446, 0.038, 0.06, p.black, 0.015)


def still_lines(p):
    # Feed mains run through separate, clasped yokes in the canopy.
    for j in range(2):
        z = 3.71 + j * 0.211
        path = [
            (2.863, 2.974, z),
            (3.142, 2.757, z),
            (3.54, 2.629, z),
            (4.13, 2.571, z),
            (9.926, 2.571, z),
            (10.421, 2.46, z),
            (10.785, 2.743, z),
            (10.873, 3.172, z),
            (10.873, 3.677, z - 0.058),
            (10.876 + 0.183 * j, 4.041, z - 0.217),
            (10.904 + 0.234 * j, 4.3, 3.161),
            (10.917 + 0.234 * j, 4.3, 2.938),
        ]
        tube(p, path, 0.072 if j else 0.097, p.black if j else p.steel, 8)
    for j, x in enumerate((4.27, 5.232, 8.191, 9.476)):
        p.box(x, 2.571, 3.831, 0.147, 0.261, 0.467, p.brass, False, 0.051)
        p.drum(x, 2.571, 3.612, 0.126, 0.126, 0.129, p.bronze, 8)
        if j in (0, 2):
            p.beam((x, 2.571, 3.951), (x, 2.571, height(2, x, 2.571) - 0.091), 0.082, p.slate, n=6)
        if j in (1, 3):
            tube(
                p,
                [
                    (x, 2.571, 3.717),
                    (x, 2.881, 3.765),
                    (x, 4.75, 3.823),
                    (x - 0.081, 5.107, 3.76),
                    (x - 0.274, 5.381, 3.579),
                    (x - (0.706 if j == 1 else 0.379), 5.508, 2.831),
                ],
                0.078,
                p.brass,
                8,
            )


def mash(p, r):
    louvres(p)
    cask(p.moved(3.052, 4.158))
    trough(p.moved(7.348, 2.223))
    kettle(p.moved(*TUN), 1.046, 3.711, p.bronze, True)
    kettle(p.moved(4.472, 5.571), 0.767, 2.966, p.blue)
    kettle(p.moved(9.11, 5.598), 0.897, 3.472, CLAY)
    for x, y, size, z in ((*TUN, 1.046, 3.711), (4.472, 5.571, 0.767, 2.966), (9.11, 5.598, 0.897, 3.472)):
        jacket(p.moved(x, y), size, z, z > 3.6)
    still_lines(p)
    # Feed the flues protruding through the shed, one high, one low.
    tube(
        p,
        [
            (4.472, 5.571, 2.881),
            (4.472, 5.571, 3.363),
            (4.354, 5.571, 3.576),
            (3.978, 5.571, 3.715),
            (3.978, 5.571, 4.556),
            (3.86, 5.898, 4.698),
            (3.86, 5.898, 5.188),
        ],
        0.194,
        p.bronze,
        12,
    )
    tube(
        p,
        [(3.244, 5.898, 5.309), (3.244, 5.898, 3.938), (3.412, 5.772, 3.752), (3.969, 5.571, 3.717)],
        0.121,
        p.steel,
        9,
    )
    tube(
        p,
        [(4.535, 5.898, 5.33), (4.535, 5.898, 4.093), (4.351, 5.729, 3.783), (3.988, 5.571, 3.726)],
        0.121,
        p.steel,
        9,
    )
    for x in (5.452, 8.022):
        p.drum(x, 5.452, 2.405, 0.264, 0.264, 0.337, p.black, 12)
        b = p.elevation(x, 5.291, 2.398)
        flywheel(b, 0.218)
        p.beam((x - 0.611, 5.421, 2.453), (x + 0.673, 5.447, 2.453), 0.167, p.steel, n=10)
    # Folding storage apron behind the east door, seen from the end street.
    q = p.moved(11.126, 4.234, yaw=-90.0)
    table(q, 2.576, 1.177, 0.756, TILE, p.timber, 0.217)
    for j in range(3):
        deck(q, (j - 1) * 0.744, -0.293, 0.744, 0.699, 0.457, 0.417, p.slate, 0.074)
        q.box((j - 1) * 0.744, -0.293, 0.876, 0.289, 0.515, 0.073, p.black)
        for k in range(j % 2 + 1):
            can(
                q.moved((j - 1) * 0.744 - 0.175 + 0.361 * k, -0.286, 1.159),
                0.144,
                0.38,
                CLAY if not j else JADE,
                p.timber,
            )
    for x in (-1.141, 1.131):
        q.box(x, 0.129, 1.768, 0.099, 0.212, 2.81, p.steel)
        q.drum(x, 0.129, 2.86, 0.121, 0.121, 0.112, p.brass, 10)
    q.box(0.0, 0.129, 2.946, 2.521, 0.321, 0.165, p.slate, True, 0.085)
    q.box(0.0, 0.129, 2.866, 2.176, 0.177, 0.058, COOL)
    returns(q)
    for k in range(3):
        x = 4.912 + 2.729 * k
        high = height(2, x, 4.411)
        lampwork(p.moved(x, 4.411, high - 0.073), high - 3.043, 0.177, HONEY)
