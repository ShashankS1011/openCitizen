"""Solar mill. A ceramic furnace, pass-through bread window and tasting bench."""

from math import sin, cos, pi
from .shop import needle
from .shop import line, lower, ledge, arc, arch, curve


def grain(q):
    """Stylised ear of grain. Two stems grow out of the bronze mounting."""
    p = q.moved(yaw=-14.0)
    p.box(0.0, 0.0, -0.007, 0.072, 0.831, 0.049, q.bronze, cut=0.019)
    line(p, [(0.0, -0.439), (0.0, 0.277)], 0.032, q.honey, 0.022)
    for s in (-1.0, 1.0):
        for i in range(4):
            a = p.moved(0.092 * s, -0.221 + i * 0.144, 0.0, -41.0 * s)
            a.drum(0.0, 0.0, 0.0, 0.056, 0.133, 0.044, q.brass, 10)
            a.drum(0.0, 0.0, 0.022, 0.035, 0.104, 0.021, q.honey, 10)
    arc(q, -158.0, 27.0, 0.397, 0.039, q.brass, 0.01, 17)
    arc(q, 43.0, 147.0, 0.398, 0.028, q.honey, 0.01, 12)


def loaf(q, a, b, h, colour, variant=0, n=11):
    # Bakery scores are rolled into the shoulders of each rye and butter loaf.
    scale = [(-0.012, 0.663), (0.174, 1.0), (0.407, 1.038), (0.811, 0.84), (0.963, 0.56), (1.0, 0.266)]
    ring = [(a * cos(2 * pi * i / n), b * sin(2 * pi * i / n)) for i in range(n)]
    q.loft([[(x * r, y * r, h * t) for x, y in ring] for t, r in scale], colour)
    if variant == 1:
        for s in (-1.0, 1.0):
            v = q.moved(yaw=s * 53.0)
            v.cable(
                [(-a * 0.44, 0.0, 0.772 * h), (0.0, 0.0, 1.016 * h), (0.447 * a, 0.0, 0.748 * h)],
                0.016,
                q.linen,
                5,
            )
    else:
        for s in (-1.0, 0.0, 1.0):
            u = 0.322 * s * a
            g = 0.029 * s * s
            q.cable(
                [
                    (u - 0.16 * a, -0.53 * b, (0.807 - g) * h),
                    (u, 0.0, (1.013 - g) * h),
                    (u + 0.132 * a, 0.529 * b, (0.813 - g) * h),
                ],
                0.014,
                q.linen,
                5,
            )


def basket(q, w, d, k):
    q.taper(0.0, 0.0, 0.0, w, d, 0.047, [(-0.002, 0.032), (0.059, 0.0), (0.079, 0.0)], q.woodgrain)
    q.rim(0.0, 0.0, 0.046, w + 0.023, d + 0.023, 0.026, 0.053, 0.089, q.wood, 2)
    q.rim(0.0, 0.0, 0.105, w + 0.031, d + 0.031, 0.016, 0.056, 0.017, q.brass, 2)
    for sign in (-1.0, 1.0):
        q.box(sign * 0.337 * w, -0.499 * d, 0.08, 0.046, 0.053, 0.114, q.bronze, cut=0.014)
    for i in range(3):
        for j in range(2):
            p = q.moved((i - 1) * w * 0.304, (j - 0.5) * d * 0.422, 0.075, yaw=12.0 * sin(k + 3.0 * i + j))
            loaf(
                p,
                w * 0.133,
                d * 0.182,
                0.101 + 0.041 * ((i + j) % 2),
                [q.sand, q.hide, q.adobe][(i + 2 * j + k) % 3],
                (j + k) % 2,
            )


def oven(q):
    q.drum(0.0, 0.0, 0.472, 1.177, 0.794, 0.924, q.adobe, 26)
    q.box(0.0, -0.154, 0.442, 2.328, 1.206, 0.793, q.wood, cut=0.135)
    q.solid(0.0, -0.03, 1.472, 2.341, 1.396, 2.878, cut=0.116)
    for j in range(6):
        a = q.elevation((j - 2.5) * 0.353, -0.748, 0.443)
        a.plate(0.326, 0.646, 0.059, q.adobe, 0.057)
        a.banding(0.278, 0.598, 0.029, 0.083, q.wood, 0.043)
        a.box(0.0, 0.144, 0.069, 0.142, 0.064, 0.044, q.brass, cut=0.018)
    q.drum(0.0, 0.0, 0.911, 1.262, 0.858, 0.129, q.bronze, 26)
    q.box(0.0, -0.136, 0.982, 2.436, 1.549, 0.133, q.stone, cut=0.121, segments=3)
    # Double-wall ceramic kiln. The recess is open in front of the grate.
    q.box(0.0, 0.019, 1.556, 2.253, 1.183, 1.161, q.plaster, cut=0.201, segments=3)
    q.elevation(0.0, -0.568, 1.452).plate(1.596, 0.759, 0.033, q.tire, 0.237, n=4)
    for j in range(7):
        p = q.elevation((j - 3) * 0.18, -0.603, 1.244)
        p.drum(0.0, 0.0, 0.0, 0.126, 0.201, 0.039, q.honey, 10)
    for i in range(6):
        q.beam((-0.788, -0.658, 1.091 + i * 0.069), (0.788, -0.658, 1.091 + i * 0.069), 0.047, q.tire, n=7)
    for i in range(9):
        q.beam(((i - 4) * 0.15, -0.692, 1.032), ((i - 4) * 0.15, -0.692, 1.493), 0.024, q.steel, n=6)
    for s in (-1.0, 1.0):
        q.box(s * 0.942, -0.642, 1.716, 0.408, 0.373, 1.407, q.adobe, cut=0.051)
        for j in range(3):
            q.box(
                s * 0.953,
                -0.821,
                1.159 + j * 0.19,
                0.424,
                0.092,
                0.164,
                q.sand if j % 2 else q.plaster,
                cut=0.034,
            )
    p = q.elevation(0.0, -0.705, 1.522)
    arch(p, 1.522, 0.967, 0.455, 0.318, q.adobe, q.bronze, 16, 0.074)
    for j in range(15):
        a, b = pi * (j + 0.039) / 15.0, pi * (j + 0.961) / 15.0
        poly = [(r * cos(t), 0.667 * r * sin(t)) for t, r in ((a, 0.777), (a, 1.169), (b, 1.169), (b, 0.777))]
        p.loft([[(x, y, z) for x, y in poly] for z in (0.079, 0.216)], q.sand if j % 3 else q.plaster)
    arc(p, 0.0, 180.0, 0.757, 0.036, q.honey, 0.092, 21, 0.449)
    p.drum(0.0, 0.713, 0.21, 0.119, 0.119, 0.062, q.brass, 10)
    q.fixture(
        "serving", (0.0, -0.861, 1.418), (0.0, -0.91, 0.415), (1.108, 0.319), 1306, 3.27, (1.0, 0.294, 0.064)
    )
    # Kiln-side feed valves, guarded ducts and a ceramic temperature dial.
    side = q.moved(-1.119, 0.009, 1.576, yaw=-90.0).elevation()
    side.plate(0.864, 0.931, 0.068, q.bronze, 0.071)
    side.banding(0.834, 0.887, 0.027, 0.106, q.brass, 0.061)
    needle(side.moved(0.0, 0.173, 0.072), 0.212, 37.0, q.graphite, q.red, q.bronze, 25)
    for i in range(6):
        p = side.moved(-0.293 + i * 0.118, -0.201, 0.057)
        p.plate(0.091, 0.303, 0.037, q.tire, 0.023)
        p.box(0.0, 0.0, 0.042, 0.032, 0.241, 0.031, q.honey, cut=0.011)
    for j in range(2):
        p = q.elevation(0.0, -0.609, 1.487 + j * 0.102)
        p.box(0.0, 0.0, 0.011, 1.449 - j * 0.147, 0.087, 0.084, q.red, cut=0.011)
        for i in range(9 - j):
            p.box((i - 4.0 + j * 0.5) * 0.144, 0.0, 0.051, 0.115, 0.038, 0.028, q.honey, cut=0.01)
    # Copper flue bulges over the round kiln. Ribbed ferrules support the hood.
    profiles = (
        (2.044, 1.184, 0.764),
        (2.319, 1.118, 0.783),
        (2.524, 0.948, 0.718),
        (2.83, 0.547, 0.464),
        (2.985, 0.362, 0.313),
        (3.183, 0.276, 0.276),
    )
    q.loft(
        [[(a * cos(i * pi / 14), b * sin(i * pi / 14), h) for i in range(28)] for h, a, b in profiles],
        q.bronze,
    )
    for h, a, b in profiles[1:]:
        q.ring(0.0, 0.0, h, a + 0.034, b + 0.034, 0.076, 0.061, q.brass, 28)
    q.drum(0.0, 0.0, 3.53, 0.261, 0.261, 0.933, q.graphite, 17)
    for i in range(3):
        q.drum(0.0, 0.0, 3.205 + i * 0.309, 0.289, 0.289, 0.062, q.steel, 17)
    ledge(q.moved(0.0, -0.883, 1.081), 1.768, 0.284, 0.095, q.wood, q.brass)
    for i in (-1.0, 0.0, 1.0):
        loaf(q.moved(0.436 * i, -0.923, 1.081, 9 * i), 0.177, 0.095, 0.122, q.hide)


def shelves(q, width, count):
    q.box(0.0, 0.0, 0.0, width, 0.095, 1.742, q.wood)
    for sign in (-1.0, 1.0):
        q.box(sign * (width * 0.5 - 0.023), -0.072, 0.0, 0.073, 0.287, 1.81, q.bronze)
    for j in range(4):
        h = -0.759 + j * 0.423
        ledge(q.moved(y=-0.135, z=h), width, 0.317, 0.051, q.timber, q.brass)
        for i in range(count):
            x = (i + 0.5 - count * 0.5) * (width - 0.161) / count
            a = q.moved(x, -0.163, h, yaw=5.0 * sin(j * 0.8 + i))
            if j % 2:
                a.drum(0.0, 0.0, 0.132, 0.084, 0.084, 0.269, q.wine if i % 2 else q.linen, 10)
                a.drum(0.0, 0.0, 0.266, 0.087, 0.087, 0.029, q.bronze, 10)
                a.box(0.0, -0.081, 0.128, 0.103, 0.027, 0.071, q.adobe)
            else:
                loaf(a, 0.099, 0.081, 0.129, q.hide if i % 2 else q.sand, 1)
                loaf(a.moved(z=0.121, yaw=27.0), 0.102, 0.076, 0.145, q.adobe, 1)
        for side in (-1.0, 1.0):
            q.box(side * 0.461 * width, -0.266, h + 0.042, 0.037, 0.063, 0.136, q.bronze, cut=0.008)
        q.beam((-0.472 * width, -0.281, h + 0.093), (0.472 * width, -0.281, h + 0.093), 0.021, q.brass, n=7)
    q.box(0.0, -0.132, 0.794, width, 0.346, 0.127, q.bronze, cut=0.046)
    q.box(0.0, -0.249, 0.731, width - 0.15, 0.085, 0.024, q.warm, cut=0.018)


def fit(r):
    m = r.m
    grain(r.crest)
    # A three-lobed counter of warm loaves flanked by tapered mullions.
    p = m.elevation(r.center, 0.121, 1.963)
    edge = arch(p, r.span + 0.038, 1.151, 0.874, 0.225, m.plaster, m.bronze, 28, 0.189)
    line(p, [(x, y + 0.068) for x, y in edge], 0.046, m.honey, 0.179, n=7)
    for j, (x, y) in enumerate(edge[::2]):
        p.box(x, (1.164 + y) * 0.5, 0.116, 0.058, 1.163 - y, 0.081, m.red, cut=0.011)
        p.drum(x, 1.143, 0.157, 0.049, 0.049, 0.029, m.brass, 9)
    for sign in (-1.0, 1.0):
        q = m.moved(r.center + sign * (r.span * 0.5 - 0.041), 0.128)
        q.drum(0.0, 0.0, 1.269, 0.103, 0.103, 1.612, m.bronze, 12)
        for z in (0.867, 1.857, 1.968):
            q.drum(0.0, 0.0, z, 0.133, 0.133, 0.116, m.brass, 12)
    sky = m.elevation(r.center, 0.006, 3.417)
    for sign in (-1.0, 1.0):
        g = sky.moved(side=sign)
        curve(g, (0.004, -0.087), (0.384, 0.214), (0.851, -0.184), (1.69, 0.19), 0.032, m.honey, 0.009)
        curve(g, (0.031, -0.165), (0.469, 0.088), (0.784, -0.353), (1.679, 0.052), 0.026, m.brass, 0.009)
        for j in range(7):
            a = g.moved(x=0.28 + j * 0.19, y=0.022 + 0.052 * cos(j * 1.066), z=0.018, yaw=-51.0)
            a.drum(0.0, 0.0, 0.0, 0.051, 0.132, 0.047, m.brass, 9)
            a.drum(0.0, 0.0, 0.023, 0.029, 0.087, 0.016, m.honey, 10)
    table = lower(m, r.center, 0.443, r.span + 0.149, 0.866, 0.799, m.plaster, m.wood, m.brass, 23)
    for i in (-1.0, 0.0, 1.0):
        basket(table.moved(i * 1.123, -0.076, 0.0, 2.7 * i), 1.016, 0.598, int(i + 1))
    oven(m.moved(1.412, 3.027))
    for i in range(2):
        q = r.bar.moved(0.136 * (i - 0.48))
        loaf(q, 0.073, 0.072, 0.123, m.sand if i else m.hide, 1)
    # Cold holding racks. A dedicated staff well is left beneath the uppers.
    shelves(m.moved(-1.824, 3.845, 2.958), 1.765, 6)
    q = m.elevation(-1.78, 3.872, 1.644)
    q.plate(1.49, 0.593, 0.029, m.wood, 0.066)
    q.banding(1.41, 0.541, 0.021, 0.048, m.brass, 0.046)
    for i in range(7):
        p = q.moved((i - 3) * 0.182, 0.004, 0.021, yaw=9.0 * sin(i))
        p.plate(0.164, 0.352, 0.016, m.linen, 0.013)
        for j in range(4):
            p.box(-0.009, 0.084 - 0.046 * j, 0.019, 0.096 + 0.018 * sin(i + j), 0.012, 0.009, m.wood)
        p.box(0.0, 0.162, 0.026, 0.073, 0.056, 0.028, m.brass, cut=0.012)
        p.drum(0.029, -0.124, 0.021, 0.029, 0.029, 0.018, m.red, 8)
    shelves(m.moved(-0.296, 3.85, 1.917), 0.985, 3)
    shelves(m.moved(-2.821, 1.934, 1.668, yaw=90.0), 1.929, 7)
    # Full drawer bases keep side racks out of the walk.
    left = m.moved(-2.654, 1.953, yaw=90.0)
    lower(left, 0.0, 0.0, 1.917, 0.311, 0.967, m.red, m.wood, m.brass)
    lower(m, -0.288, 3.599, 0.915, 0.539, 1.136, m.red, m.wood, m.brass)
    # Ceramic proofing cupboard and peel rack beside the hot mouth.
    q = m.moved(2.826, 1.712, 1.513, yaw=-90.0)
    q.elevation().plate(1.258, 2.59, 0.156, m.wood, 0.072)
    for i in (-1.0, 0.0, 1.0):
        p = q.elevation(i * 0.359, -0.144, 0.204 + 0.147 * sin(i))
        p.plate(0.298, 0.48, 0.099, m.timber, 0.119, n=3)
        p.box(0.0, -0.507, 0.053, 0.069, 0.638, 0.074, m.woodgrain, cut=0.017)
        p.drum(0.0, -0.122, 0.103, 0.055, 0.055, 0.017, m.brass, 9)
        p.drum(0.0, 0.187, 0.109, 0.03, 0.03, 0.026, m.brass, 8)
    # Draped hook rails and spun metal dining lamps.
    for i in range(4):
        a = m.moved(-0.084 + i * 0.736, 0.937, 2.377 + 0.091 * sin(i * 1.247))
        a.beam((0.0, 0.0, 0.0), (0.0, 0.0, 1.634), 0.031, m.bronze, n=7)
        a.lathe([(-0.008, 0.159), (0.02, 0.191), (0.14, 0.181), (0.231, 0.123), (0.281, 0.061)], m.brass, 15)
        a.drum(0.0, 0.0, -0.078, 0.153, 0.153, 0.148, m.warm, 17)
        a.drum(0.0, 0.0, -0.149, 0.168, 0.168, 0.028, m.bronze, 16)
        for s in (-1.0, 1.0):
            a.box(0.123 * s, 0.0, -0.054, 0.021, 0.16, 0.249, m.wood, cut=0.01)
    for i in range(3):
        a = m.moved(-0.23 + i * 1.18, 1.495, 3.637)
        a.box(0.0, 0.0, 0.03, 0.111, 2.439, 0.241, m.wood)
        a.box(0.0, 0.0, 0.209, 0.055, 2.189, 0.263, m.bronze)
        a.box(0.0, 0.0, -0.094, 0.039, 2.388, 0.017, m.honey)
    r.task(-1.628, 2.068, 3.346, 1.677, shade=m.bronze, lumens=3268)
