"""The public chamber. An orrery hangs above a twelve-part compass in the floor."""

from math import sin, cos, radians
from .carving import CEDAR, NIGHT, VEIN, STONE, GLAZE, TILE, arc, plate, point, slab
from .steps import flight
from .gardens import settle


def lantern(m):
    v = m.moved(y=15.0)
    # Stem and upper collar, tied up through the existing carved cedar.
    for z, r, h, slot in (
        (18.739, 1.74, 1.127, NIGHT),
        (18.132, 1.44, 0.184, m.brass),
        (17.982, 0.817, 0.316, m.lit),
        (17.459, 0.591, 0.801, m.bronze),
        (16.746, 0.218, 0.947, m.brass),
        (15.954, 0.463, 0.843, NIGHT),
    ):
        v.drum(0.0, 0.0, z, r, r, h, slot, 24)
    for z, r, w, h, slot in (
        (18.917, 6.221, 0.386, 0.637, VEIN),
        (18.573, 6.239, 0.178, 0.113, m.brass),
        (16.347, 5.464, 0.206, 0.454, NIGHT),
        (16.151, 5.512, 0.287, 0.158, m.brass),
        (16.321, 5.477, 0.242, 0.073, m.lit),
        (15.043, 4.251, 0.227, 0.286, m.bronze),
        (14.931, 4.32, 0.214, 0.097, m.lit),
        (15.176, 4.258, 0.107, 0.107, m.brass),
        (14.117, 2.185, 0.158, 0.181, NIGHT),
        (14.028, 2.197, 0.141, 0.077, m.lit),
    ):
        v.ring(0.0, 0.0, z, r, r, w, h, slot, 60)
    for j in range(24):
        u = v.moved(yaw=j * 15.0)
        if not j % 2:
            u.beam((6.0, 0.0, 18.938), (5.391, 0.0, 16.311), 0.084, m.brass, n=6)
            u.beam((5.342, 0.0, 16.169), (4.182, 0.0, 15.136), 0.113, m.steel, 0.093)
            u.beam((4.184, 0.0, 15.067), (2.113, 0.0, 14.127), 0.069, m.brass, n=6)
            u.beam((0.242, 0.0, 16.134), (4.145, 0.0, 15.069), 0.081, m.steel)
        h = 1.045 + 0.811 * (1.0 - cos(radians(45.0 * j)))
        u.drum(5.338, 0.0, 16.168 - 0.5 * h, 0.039, 0.039, h, m.steel, 6)
        u.drum(5.338, 0.0, 16.071 - h, 0.126, 0.126, 0.259, m.lit if j % 6 else m.cyan, 10)
        u.drum(5.338, 0.0, 16.193 - h, 0.158, 0.158, 0.127, m.brass, 10)
    v.drum(0.0, 0.0, 14.661, 0.128, 0.128, 1.903, m.bronze, 14)
    # An oblate amber lamp, its lower hemisphere articulated in brass.
    lat = []
    for angle in (0.0, 30.0, 60.0, 90.0, 120.0, 150.0, 180.0):
        r = 0.635 * sin(radians(angle)) + 0.13
        h = 13.276 - 0.596 * cos(radians(angle))
        lat.append([(*point(j * 15.0, r), h) for j in range(24)])
    v.loft(lat, m.lit)
    v.ring(0.0, 0.0, 13.301, 0.846, 0.846, 0.138, 0.135, m.brass, 24)


def dial(m):
    q = m.moved(y=15.0)
    # All twenty-millimetre inlays return into the original floor.
    for r, w, top, mat in (
        (7.96, 0.125, 6.154, m.brass),
        (7.763, 0.32, 6.16, NIGHT),
        (7.361, 0.113, 6.156, m.brass),
        (6.937, 0.184, 6.309, TILE),
        (6.612, 0.057, 6.312, NIGHT),
        (5.325, 0.289, 6.316, TILE),
        (2.688, 0.368, 6.317, m.cobalt),
        (1.247, 0.134, 6.314, NIGHT),
        (0.914, 0.237, 6.311, m.brass),
    ):
        q.ring(0.0, 0.0, top - 0.014, r, r, w, 0.028, mat, 88)
    q.drum(0.0, 0.0, 6.291, 2.391, 2.391, 0.039, NIGHT, 56)
    q.drum(0.0, 0.0, 6.313, 0.717, 0.717, 0.014, m.blue, 32)
    for j in range(72):
        p = q.moved(yaw=5.0 * j)
        slab(p, 6.211, 0.0, 6.32, 0.636 if j % 6 else 0.971, 0.048 if j % 3 else 0.089, 0.031, NIGHT)
        if not j % 6:
            b = 4.958 if j % 18 == 0 else 4.029
            for s in (-1, 1):
                p.loft(
                    [
                        [(0.731, 0.0, z0), (b, 0.0, z0), (2.717, 0.53, z0)]
                        if s > 0
                        else [(0.731, 0.0, z0), (2.717, -0.53, z0), (b, 0.0, z0)]
                        for z0 in (6.285, 6.326)
                    ],
                    m.brass if s > 0 else m.cobalt,
                )
            arc(p, 0.0, 0.0, 6.303, 5.667, -8.2, 8.2, 0.19, 0.031, m.hull, n=5)
            for k in range(3):
                slab(p, 7.491 + 0.096 * k, 0.0, 6.164, 0.054, 0.542 - 0.117 * k, 0.029, VEIN)


def benches(m):
    # Two arcs leave both the procession and perimeter aisle clear. Bronze
    # knees carry a ledge and individual folded speakers' folios.
    q = m.moved(y=15.0)
    for j, (r, lo, hi) in enumerate(((9.782, -49.0, 36.0), (12.204, -40.5, 38.0))):
        arc(q, 0.0, 0.0, 6.302, r, lo, hi, 0.448, 0.386, NIGHT, True, 32)
        arc(q, 0.0, 0.0, 6.543, r, lo - 0.13, hi + 0.13, 0.684, 0.149, CEDAR, True, 32)
        arc(q, 0.0, 0.0, 6.826, r + 0.265, lo + 0.77, hi - 0.77, 0.127, 0.621, m.wood, True, 32)
        arc(q, 0.0, 0.0, 7.109, r + 0.23, lo + 0.44, hi - 0.44, 0.221, 0.107, m.brass, False, 32)
        for i in range(13 + 2 * j):
            angle = lo + (hi - lo) * (i + 0.5) / (13 + 2 * j)
            v = q.moved(yaw=angle)
            v.box(r - 0.058, 0.0, 6.639, 0.541, 0.885, 0.103, m.fabric, False, 0.087, 2)
            v.box(r + 0.192, 0.0, 6.883, 0.105, 0.912, 0.362, m.fabric, False, 0.117, 2)
            if i % 3 == 1:
                v.box(r + 0.383, 0.0, 6.681, 0.227, 0.218, 1.071, m.bronze, False, 0.041)
                v.box(r + 0.436, 0.0, 7.113, 0.314, 0.262, 0.203, m.lit, False, 0.078)
        r -= 1.101
        arc(q, 0.0, 0.0, 6.507, r, lo + 0.54, hi - 0.54, 0.207, 0.821, m.bronze, True, 32)
        arc(q, 0.0, 0.0, 6.994, r, lo + 0.26, hi - 0.26, 0.637, 0.163, CEDAR, True, 32)
        arc(q, 0.0, 0.0, 6.884, r - 0.157, lo + 0.71, hi - 0.71, 0.134, 0.054, m.lit, False, 32)
        for i in range(8 + j):
            a = lo + (hi - lo) * (i + 0.5) / (8 + j)
            s = q.moved(yaw=a)
            s.box(r, 0.0, 7.101, 0.378, 0.625, 0.065, NIGHT, False, 0.049)
            s.box(r - 0.031, 0.0, 7.137, 0.263, 0.546, 0.036, m.blue if (j + i) % 4 == 1 else m.steel, False, 0.051)
            s.box(r + 0.156, 0.202, 7.147, 0.022, 0.046, 0.041, m.lit)


def pilaster(m, x, base=6.09):
    q = m.moved(x)
    plate(q, 0.0, -0.23, base, 0.866, 0.699, 1.384, VEIN, True, 0.147, 0.139)
    plate(q, 0.0, -0.16, 7.332, 0.72, 0.761, 10.32, STONE, True, 0.081, 0.129)
    for h, w, d, height, slot in (
        (7.439, 0.897, 0.857, 0.271, m.brass),
        (7.663, 0.866, 0.834, 0.067, m.lit),
        (17.548, 0.929, 0.915, 0.327, m.bronze),
        (17.861, 1.169, 1.136, 0.394, VEIN),
        (18.288, 1.319, 1.413, 0.54, NIGHT),
    ):
        q.box(0.0, -0.223, h, w, d, height, slot, False, 0.097, 2)
    for s in (-1, 1):
        q.box(0.212 * s, -0.54, 12.47, 0.113, 0.134, 9.468, m.brass)
    q.box(0.0, -0.549, 11.268, 0.188, 0.087, 6.214, m.lit)
    q.beam((0.0, -0.369, 16.902), (0.0, -1.838, 18.984), 0.312, NIGHT, 0.287)
    q.beam((0.0, -0.407, 16.627), (0.0, -1.746, 18.536), 0.17, m.brass, 0.179)


def bay(m, x, y, z, yaw, n, pitch, outside=False):
    """Deep, dark blue clerestory with wood panelling at the level of the eye."""
    q = m.moved(x, y, z, yaw)
    width = n * pitch + 0.18
    for h, d, w, mat in (
        (6.34, 0.404, 0.462, TILE),
        (8.426, 0.136, 0.578, m.brass),
        (8.589, 0.103, 0.482, m.lit),
        (8.974, 0.494, 0.52, VEIN),
        (15.884, 0.208, 0.454, m.brass),
        (16.365, 0.434, 0.673, VEIN),
        (18.467, 0.843, 0.966, NIGHT),
    ):
        q.box(0.0, -0.113, h, width, w, d, mat, False, 0.143)
    for j in range(n + 1):
        if not outside and ((yaw == 0 and j == n) or (yaw == 180 and j == 0)):
            continue
        pilaster(q, -n * pitch * 0.5 + j * pitch)
    for j in range(n):
        t = q.moved(x=(j + 0.5 - 0.5 * n) * pitch)
        w = pitch - 0.736
        t.box(0.0, 0.0, 12.422, w, 0.487, 6.934, GLAZE, False, 0.138)
        for k in (-1.0, 1.0):
            t.box(k * w * 0.247, -0.242, 12.512, 0.093, 0.22, 6.655, m.steel)
            t.box(k * w * 0.321, 0.0, 7.352, 0.291, 0.511, 1.978, m.bronze)
        for h in (10.361, 14.196):
            t.box(0.0, -0.278, h, w + 0.127, 0.161, 0.173, m.brass)
        t.box(0.0, -0.247, 13.837, w - 0.189, 0.074, 0.471, m.lit if j % 2 else TILE)
        t.box(0.0, -0.053, 7.355, w, 0.492, 2.116, CEDAR)
        for k in range(7):
            t.box((k - 3) * w * 0.127, -0.338, 7.413, 0.067, 0.126, 1.794, NIGHT if k % 4 else m.brass)
        for k in range(5):
            h = 16.391 + 0.305 * k
            t.box(0.0, -0.132, h, w + 0.044, 0.417, 0.19, m.timber)
        for k in (-1, 1):
            t.beam((0.0, -0.27, 15.692), (k * w * 0.476, -0.277, 14.386), 0.112, m.bronze, 0.18)
            if outside:
                t.beam((0.0, -0.311, 8.902), (k * w * 0.476, -0.332, 10.321), 0.119, m.brass, 0.24)
        if outside:
            for h, w0, d, mat in (
                (19.411, 1.869, 0.45, GLAZE),
                (20.413, 0.191, 0.609, m.brass),
                (20.693, 0.217, 0.667, m.lit),
                (21.471, 1.349, 0.773, VEIN),
            ):
                t.box(0.0, -0.118, h, w + 0.273 + d * 0.08, d, w0, mat)


def frieze(m):
    """A bronze lattice with a low sun seen through the tidal horizon.
    The aperture above the rostrum stays open around the relief."""
    p = m.elevation(0.0, 30.853, 12.821)
    plate(p, 0.0, 0.0, -0.22, 18.869, 12.566, 0.722, NIGHT, True, 0.15, 0.833, 3)
    plate(p, 0.0, 0.0, 0.172, 17.969, 11.377, 0.409, m.cobalt, False, 0.103, 0.715, 3)
    p.rim(0.0, 0.0, 0.484, 17.717, 11.398, 0.169, 0.642, 0.182, m.brass, 3)
    for i in range(31):
        p.box((i - 15) * 0.544, 0.0, 0.59, 0.051, 10.667, 0.122, m.bronze)
    p.drum(0.0, 0.0, 0.703, 5.232, 5.232, 0.379, NIGHT, 64)
    for z, r, w, h, mat in (
        (0.763, 5.285, 0.281, 0.481, m.brass),
        (0.977, 4.993, 0.071, 0.198, m.lit),
        (1.083, 4.528, 0.143, 0.147, VEIN),
        (1.104, 4.211, 0.059, 0.176, m.brass),
    ):
        p.ring(0.0, 0.0, z, r, r, w, h, mat, 68)
    p.drum(0.0, 0.0, 0.987, 4.889, 4.889, 0.215, m.cobalt, 64)
    p.drum(0.0, 0.242, 1.148, 2.453, 2.453, 0.301, m.brass, 48)
    p.ring(0.0, 0.242, 1.296, 2.213, 2.213, 0.054, 0.142, m.lit, 48)
    p.drum(0.0, 0.242, 1.303, 1.822, 1.822, 0.113, m.brass, 48)
    for j in range(27):
        v = p.moved(y=0.242, yaw=-15.0 + j * 8.0)
        v.box(3.137, 0.0, 1.122, 0.947 if j % 3 else 1.277, 0.041, 0.117, m.brass)
    for s in (-1, 1):
        t = p.moved(side=s)
        for k in range(3):
            x = 0.285 + k * 0.627
            t.beam((x, 2.968 - 0.071 * k, 0.946), (x + 2.42, 4.146 - 0.641 * k, 0.937), 0.097, m.lit, 0.221)
        for j in range(5):
            r = 4.243 - j * 0.322
            y = -0.319 - j * 0.548
            t.beam((0.0, y, 1.29), (0.537 * r, y + 0.273, 1.293), 0.301, m.blue if j % 2 else m.brass, 0.469)
            t.beam((0.499 * r, y + 0.267, 1.336), (0.988 * r, y - 0.13, 1.339), 0.232, VEIN, 0.266)
    # Continuous fluted wings carry the frieze out to the wall.
    for s in (-1.0, 1.0):
        t = m.moved(side=s)
        bay(t, 13.519, 31.016, 0.021, 0.0, 2, 3.946)
        for i in range(4):
            t.box(9.373 + i * 0.201, 30.419, 12.664, 0.124, 1.322, 12.749, m.brass if i % 2 else VEIN)
        for x in (10.527, 11.196):
            t.box(x, 30.711, 12.336, 0.457, 0.693, 11.325, GLAZE)
            t.box(x, 30.358, 12.227, 0.137, 0.162, 9.813, m.lit)


def dais(m):
    flight(m, 19.096, 22.42, 6.299, 7.643, 8, 7.43, rails=(-3.291, 3.291))
    for s in (-1.0, 1.0):
        t = m.moved(side=s)
        t.box(5.273, 22.19, 6.862, 3.102, 0.329, 1.523, NIGHT, True, 0.091)
        t.box(5.347, 22.01, 6.995, 2.998, 0.125, 0.452, m.brass, False, 0.037)
        t.box(5.418, 21.951, 6.987, 2.396, 0.099, 0.237, m.blue, False, 0.043)
        for k in range(9):
            t.box(3.96 + k * 0.317, 21.881, 7.129, 0.063, 0.153, 0.671, m.brass)
        t.box(5.183, 21.916, 7.473, 3.077, 0.213, 0.251, NIGHT, False, 0.036)
        t.box(5.242, 21.797, 7.49, 3.014, 0.082, 0.129, m.brass)
        t.box(5.197, 22.296, 7.587, 3.114, 0.794, 0.139, VEIN, True, 0.118)
        settle(t, 4.918, 26.576, 7.6, 3.195)

    p = m.moved(0.0, 25.667, 7.58)
    plate(p, 0.0, 0.0, -0.041, 2.627, 1.126, 0.218, VEIN, True, 0.067, 0.351, 3)
    plate(p, 0.0, 0.0, 0.129, 1.964, 0.865, 0.785, CEDAR, True, 0.074, 0.184, 2)
    for k in range(-5, 6):
        p.box(k * 0.136, -0.441, 0.536, 0.067, 0.139, 0.761, m.brass if abs(k) > 3 else m.bronze)
    plate(p, 0.0, 0.0, 0.879, 2.416, 1.089, 0.157, NIGHT, True, 0.047, 0.169, 2)
    p.rim(0.0, 0.0, 1.013, 2.393, 1.063, 0.047, 0.172, 0.075, m.brass, 3)
    p.box(-0.269, 0.091, 1.052, 1.086, 0.542, 0.048, m.cobalt, False, 0.067)
    for k in range(7):
        p.box(0.58, 0.05 + k * 0.052, 1.059, 0.363, 0.026, 0.054, m.lit if k < 2 else m.bronze)
    p.box(-0.268, 0.106, 1.073, 1.026, 0.069, 0.026, m.lit)
    for x in (-0.977, 0.977):
        p.beam((x, 0.0, 1.002), (x, -0.076, 1.54), 0.031, m.steel, n=6)
        p.beam((x, -0.076, 1.529), (x, 0.182, 1.602), 0.037, m.bronze, n=6)
        p.drum(x, 0.172, 1.601, 0.039, 0.039, 0.092, NIGHT, 8)


def build(m):
    lantern(m)
    dial(m)
    frieze(m)
    dais(m)
    for s in (-1.0, 1.0):
        q = m.moved(side=s)
        benches(q)
        bay(q, 17.996, 17.125, 0.0, -90.0, 5, 5.146)
        bay(q, 12.579, 3.582, 0.027, 180.0, 2, 4.636)
    # Brass coffers soften the shafts of light from the old overhead ribs.
    for j in range(7):
        q = m.moved(y=4.617 + j * 4.11)
        q.box(0.0, 0.0, 18.938, 35.871, 0.237, 0.687, m.bronze)
        q.box(0.0, 0.0, 18.587, 34.919, 0.101, 0.115, m.brass)
        for i in range(4):
            q.box((i - 1.5) * 8.023, 0.0, 18.593, 0.75, 0.695, 0.418, VEIN)
