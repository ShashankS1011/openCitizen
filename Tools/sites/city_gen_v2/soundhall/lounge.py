"""Ground-floor dining, cloakroom and the small tables under the return."""

from math import sin, cos, pi
from ..mounted.sewn import fold
from .metal import course, spoke, spot, pad, stair, AMBER, OPAL, IRIS
from .service import till, bottle, supper, julep


def banquette(p, r, a, b, count, tint):
    """Bent laminated back, separate cushions, end bolsters and a brass foot."""
    n = 3 * count
    for ri, ro, z, h, slot, cut in (
        (-0.26, 0.332, -0.009, 0.337, p.tire, 0.023),
        (-0.304, 0.364, 0.291, 0.102, p.wood, 0.027),
        (-0.227, 0.307, 0.075, 0.063, p.bronze, 0.0),
        (0.188, 0.388, 0.331, 0.741, p.cobalt, 0.037),
        (0.219, 0.362, 1.052, 0.068, p.bronze, 0.021),
        (-0.326, -0.218, 0.337, 0.027, p.honey, 0.0),
    ):
        course(p, r + ri, r + ro, z, h, a, b, n, slot, cut)
    for i in range(count):
        x = a + (b - a) * i / count
        y = a + (b - a) * (i + 1) / count
        course(p, r - 0.36, r + 0.249, 0.388, 0.163, x + 0.071, y - 0.071, 3, tint, 0.051)
        course(p, r + 0.084, r + 0.283, 0.468, 0.657, x + 0.132, y - 0.132, 3, tint, 0.068)
        f = spoke(p, 0.5 * (x + y), r + 0.076, 0.818)
        f.beam((0.0, -0.051, 0.0), (0.0, 0.023, 0.0), 0.063, p.bronze, n=7)
    for alpha in (a, b):
        f = spoke(p, alpha, r, 0.313)
        f.box(0.0, 0.0, 0.112, 0.157, 0.724, 0.286, p.bronze, cut=0.064)
        f.box(0.0, 0.0, 0.283, 0.198, 0.749, 0.137, p.hide, cut=0.094, segments=2)
    course(p, r - 0.302, r + 0.343, -0.014, 0.544, a, b, max(6, count), -1, body=True)
    course(p, r + 0.166, r + 0.336, 0.517, 0.577, a, b, max(6, count), -1, body=True)


def table(p, r, j, meal=True):
    p.lathe(
        [
            (-0.012, 0.245),
            (0.046, 0.261),
            (0.093, 0.143),
            (0.171, 0.077),
            (0.566, 0.061),
            (0.703, 0.244),
            (0.719, 0.251),
        ],
        p.graphite,
        12,
    )
    p.ring(0.0, 0.0, 0.093, 0.158, 0.158, 0.041, 0.067, p.brass, 12)
    p.lathe([(0.671, r - 0.051), (0.706, r), (0.764, r), (0.791, r - 0.043)], p.wood, 18)
    p.ring(0.0, 0.0, 0.747, r + 0.004, r + 0.004, 0.027, 0.024, p.bronze, 18)
    q = p.moved(z=0.79, yaw=21.0 * j)
    if meal:
        supper(q, j)
    else:
        bottle(q.moved(0.041, 0.113), j)
        julep(q.moved(-0.161, -0.029), p.wine)
        julep(q.moved(0.171, -0.094), p.orange)
        q.box(-0.141, 0.179, 0.012, 0.187, 0.059, 0.027, p.linen)
    p.solid(0.0, 0.0, 0.386, 1.738 * r, 1.738 * r, 0.797, cut=0.14)


def pendant(p, h, tint, fixture=None):
    # Thin suspension with a separate textile body and metal end flanges.
    p.drum(0.0, 0.0, -h * 0.5, 0.026, 0.026, h + 0.059, p.graphite, 8)
    p.drum(0.0, 0.0, -0.073, 0.167, 0.167, 0.227, p.bronze, 10)
    f = p.moved(z=-h)
    f.drum(0.0, 0.0, 0.013, 0.099, 0.099, 0.174, p.steel, 10)
    f.lathe([(-0.393, 0.166), (-0.363, 0.271), (-0.129, 0.306), (-0.049, 0.214), (0.0, 0.074)], tint, 13)
    f.ring(0.0, 0.0, -0.354, 0.281, 0.281, 0.041, 0.081, p.bronze, 13)
    f.ring(0.0, 0.0, -0.103, 0.314, 0.314, 0.039, 0.047, p.tire, 13)
    f.drum(0.0, 0.0, -0.394, 0.192, 0.192, 0.051, p.warm, 12)
    if fixture is not None:
        spot(f, "lamp", (0.0, 0.0, -0.478), (0.261, 0.266), 786, 3.84, fixture)


def velvet(p, w, h, tint, count, phase):
    """Double-skinned pleated textile over a suspended curtain rail."""
    p.beam((-w * 0.5, 0.0, h), (w * 0.5, 0.0, h), 0.112, p.bronze, n=8)
    rings = []
    # Sewn vertical ribs. Adjacent folds share their edge and have rolled
    # thickness rather than double-sided translucent cloth.
    for z in (0.0, 0.031, 0.127, h * 0.273, h * 0.591, h * 0.894, h - 0.081, h):
        end = []
        t = z / h
        for i in range(count * 4 + 1):
            x = w * (i / (count * 4) - 0.5)
            wave = i * pi * 0.5 + phase + 0.16 * sin(x + t * 6.3)
            y = -0.087 * (1.0 + sin(wave)) * (1.274 - 0.77 * t) + 0.031 * cos(x * 4.77 + t * 11.0)
            end.append((x, y, z + 0.041 * (1.0 - t) * cos(3.5 * x + 0.77)))
        rings.append(end)
    # Keep the outside toward negative Y and join the back at the two hems.
    for k, (u, v) in enumerate(zip(rings, rings[1:])):
        for i in range(len(u) - 1):
            part = (u[i], u[i + 1], v[i + 1], v[i])
            mat = p.hide if k == 1 else tint
            p.face(part, mat)
            p.face([(x, y + 0.023, z) for x, y, z in part[::-1]], mat)
        for i in (0, -1):
            x, y, z = u[i]
            r, t, h1 = v[i]
            end = (u[i], v[i], (r, t + 0.023, h1), (x, y + 0.023, z))
            p.face(end[::-1] if i else end, tint)
    for j in (0, -1):
        r = rings[j]
        for a, b in zip(r, r[1:]):
            side = (a, b, (b[0], b[1] + 0.023, b[2]), (a[0], a[1] + 0.023, a[2]))
            p.face(side if j else side[::-1], tint)


def coatcheck(p):
    # This counter looks out at a person approaching from the stair.
    p.box(0.0, 0.0, 0.541, 4.718, 0.721, 1.071, p.cobalt, cut=0.241, segments=3)
    p.box(0.0, 0.0, 0.161, 4.789, 0.779, 0.184, p.graphite, cut=0.116)
    pad(p.moved(z=1.023), 4.986, 0.915, 0.133, p.wood, 0.351, 0.034, n=4)
    p.rim(0.0, 0.0, 1.052, 4.993, 0.931, 0.035, 0.361, 0.057, p.brass, 4)
    p.solid(0.0, 0.0, 0.561, 4.79, 0.756, 1.121, cut=0.163)
    for j in range(14):
        q = p.moved((j - 6.5) * 0.29, -0.363, 0.63)
        q.box(0.0, 0.0, 0.0, 0.187, 0.11, 0.619, p.graphite, cut=0.044)
        q.box(0.0, -0.047, 0.0, 0.058, 0.049, 0.494, p.bronze)
    p.box(0.0, -0.387, 0.956, 4.237, 0.09, 0.051, p.arc)
    till(p.moved(-1.493, 0.0, 1.155, yaw=-9.0))
    for i in range(3):
        a = p.moved(1.391, 0.007, 1.154 + 0.086 * i, yaw=i * 4.0 - 8.0)
        fold(a, 0.733, 0.459, (p.wine, p.indigo, p.linen)[i], p.hide)
    p.drum(0.0, 0.0, 1.187, 0.237, 0.237, 0.073, p.bronze, 12)
    for i in range(4):
        p.ring(0.0, 0.0, 1.243 + 0.044 * i, 0.172, 0.172, 0.039, 0.046, p.wine if i % 2 else p.brass, 12)
    # A rack of coloured wraps. One bare hanger and a low order lamp
    # interrupt the run. An open end leads into the clerk's work position.
    f = p.moved(y=1.748)
    f.beam((-2.781, 0.0, 2.727), (2.727, 0.0, 2.727), 0.077, p.brass, n=8)
    for x in (-2.693, 2.638):
        f.drum(x, 0.0, 2.446, 0.073, 0.073, 4.843, p.graphite, 9)
        f.drum(x, 0.0, 2.747, 0.112, 0.112, 0.169, p.bronze, 10)
        f.drum(x, 0.0, 0.149, 0.173, 0.173, 0.271, p.steel, 10)
        f.solid(x, 0.0, 1.471, 0.259, 0.229, 2.928)
    for i in range(7):
        g = f.moved(-2.076 + i * 0.675, -0.064, 2.69, yaw=-31.0 + 18.0 * sin(i))
        g.cable(
            [
                (0.0, 0.083, 0.051),
                (0.0, 0.0, 0.111),
                (0.0, -0.041, -0.029),
                (0.0, -0.033, -0.191),
                (-0.336, 0.0, -0.367),
                (0.347, 0.0, -0.367),
                (0.0, -0.03, -0.191),
            ],
            0.031,
            p.bronze,
            6,
        )
        if i == 2:
            continue
        h = 1.256 + 0.213 * cos(i * 2.14)
        velvet(
            g.moved(z=-0.349 - h),
            0.551,
            h,
            (p.wine, p.indigo, p.hide, p.linen, p.cobalt, p.wine, p.indigo)[i],
            3,
            i * 0.741,
        )
    for i in range(3):
        pendant(
            p.moved(-1.46 + i * 1.461, 0.109, 4.91),
            1.891 - 0.239 * i,
            p.rose if i == 1 else p.honey,
            AMBER if i == 1 else None,
        )


def reserved(p):
    # Metal and leather dais elevated three risers above the main floor.
    # The floor stays open in front and the bench wraps back towards the stage.
    p.box(0.0, 0.04, 0.226, 5.194, 4.441, 0.448, p.graphite, cut=0.71, segments=4)
    pad(p.moved(y=0.04, z=0.371), 5.237, 4.482, 0.087, p.wood, 0.721, 0.019, n=4)
    p.rim(0.0, 0.04, 0.314, 5.28, 4.499, 0.048, 0.721, 0.053, p.bronze, 4)
    p.solid(0.0, 0.04, 0.226, 5.199, 4.446, 0.452, cut=0.641)
    deck = p.moved(z=0.451)
    banquette(deck, 1.674, -9.0, 189.0, 11, p.wine)
    table(deck.moved(y=0.298), 0.593, 2)
    for i in (-1.0, 1.0):
        p.drum(i * 1.938, -1.496, 0.879, 0.087, 0.087, 1.274, p.bronze, 9)
        p.drum(i * 1.938, -1.496, 1.481, 0.129, 0.129, 0.161, p.honey, 10)
        p.beam((i * 1.938, -1.496, 1.37), (i * 0.976, -2.113, 1.37), 0.081, p.bronze, n=7)
        p.box(i * 0.976, -2.113, 0.921, 0.129, 0.171, 0.997, p.graphite, cut=0.034)
        p.solid(i * 1.466, -1.816, 0.722, 1.071, 0.616, 1.349, cut=0.089)
    q = p.moved(y=-3.09)
    stair(q, 1.72, 0.907, 0.04, 0.452, 0.038)
    for i in range(3):
        z = 0.04 + 0.412 * (i + 0.5) / 3
        q.box(0.0, 0.151 + i * 0.303, 0.5 * z, 1.739, 0.302, z, p.wood)
        q.box(0.0, 0.029 + i * 0.303, z - 0.031, 1.756, 0.069, 0.057, p.brass)
        q.box(0.0, 0.018 + i * 0.303, z - 0.046, 1.236, 0.043, 0.021, p.arc)
    pendant(p.moved(y=0.336, z=4.94), 1.623, p.honey, OPAL)
    a = p.moved(y=2.037)
    velvet(a.moved(z=1.689), 4.6, 2.433, p.wine, 14, 0.169)
    for x in (-2.24, 2.24):
        a.drum(x, 0.0, 3.141, 0.077, 0.077, 3.56, p.bronze, 8)


def nook(p, tint, order):
    banquette(p, 1.218, 23.0, 155.0, 6, tint)
    table(p.moved(y=0.16), 0.473, order)
    pendant(p.moved(y=0.281, z=4.867), 1.717, p.honey if order % 2 else p.rose, AMBER if order % 2 else IRIS)


def build(m):
    coatcheck(m.moved(-7.531, 3.518, yaw=180.0))
    reserved(m.moved(8.696, 19.333))
    f = m.moved(8.626, 2.917, 0.039, yaw=180.0)
    nook(f, m.hide, 3)
    # Two booths under the slower, higher part of the return flight.
    for i in range(2):
        q = m.moved(-9.713, 8.372 + 3.623 * i, 0.039, yaw=90.0)
        banquette(q, 1.084, 19.0, 163.0, 5, m.indigo if i else m.wine)
        table(q.moved(y=0.194), 0.391, 1 + i, False)
        # Pull the lantern towards the wall. It is attached to the gallery
        # soffit beyond the moving headroom of the outer stair.
        pendant(q.moved(y=0.547, z=4.874), 2.161, m.honey, AMBER if i else None)
