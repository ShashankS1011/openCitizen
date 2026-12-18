"""Three shallow return units. Heat extraction, water refill and the cold stand."""

from __future__ import annotations

from math import cos, sin, tau
from random import Random

from . import front, plant
from .metal import COOL, MINT, cubic, louvres, strip


def lung(m, skin, hue):
    m.box(0.0, 0.704, 1.863, 3.567, 0.278, 3.637, m.tire)
    m.solid(0.0, 0.51, 1.899, 3.551, 0.941, 3.757)
    # Two independently sized extraction modules. Neither carries a name.
    g = m.elevation(-0.692, 0.549, 2.602)
    g.plate(1.843, 1.871, 0.216, skin, 0.246, 0.033, 3)
    g.moved(z=0.212).banding(1.746, 1.737, 0.093, 0.09, m.graphite, 0.23, 3)
    plant.wheel(g.moved(z=0.211), 0.753, m.steel, blades=12, tell=hue)
    for x in (-0.672, 0.672):
        for y in (-0.732, 0.732):
            u = g.moved(x, y, 0.286)
            u.drum(0.0, 0.0, 0.0, 0.083, 0.083, 0.136, m.graphite, 9)
            u.drum(0.0, 0.0, 0.063, 0.044, 0.044, 0.028, m.steel, 6)
    for i in range(2):
        b = m.elevation(1.013, 0.538, 1.643 + 1.216 * i)
        plant.cooler(b, 1.242, 1.163, m.graphite, tell=hue)
        b.moved(z=0.082).studs(1.083, 0.987, 0.049, m.steel)
    q = m.elevation(-0.721, 0.53, 0.844)
    louvres(q, 1.808, 1.416, skin, depth=0.186, count=11, cut=0.114)
    for x in (-0.52, 0.52):
        q.box(x, 0.0, 0.157, 0.087, 1.381, 0.183, m.graphite, cut=0.02)
    # Curved discharge pipes turn into a ground-level compressor. Rear
    # clips, pressure dial and flexible tails give the low unit a human scale.
    base = m.moved(1.041, 0.422, 0.541)
    base.box(0.0, 0.0, 0.0, 1.246, 0.596, 0.908, skin, cut=0.067, segments=2)
    base.elevation(0.0, -0.287).plate(1.136, 0.823, 0.056, m.graphite)
    plant.pressure(base.elevation(-0.26, -0.34), 0.222, m.bronze)
    plant.lock(base.elevation(0.227, -0.341), 0.464, 0.601, m.steel, tag=hue)
    for i in range(3):
        x = 0.647 + i * 0.201
        y = 0.164 + i * 0.053
        z = 0.974 + i * 0.132
        a = (-1.259 + i * 0.202, y, 0.032)
        path = [a, (-1.259 + i * 0.202, y, z - 0.266)]
        path += cubic(
            path[-1],
            (-1.259 + i * 0.202, y, z - 0.035),
            (-0.969 + i * 0.202, y, z),
            (-0.829 + i * 0.202, y, z),
            8,
        )[1:]
        path.append((x - 0.293, y, z))
        path.extend(cubic(path[-1], (x - 0.104, y, z), (x, y, z + 0.061), (x, y, 0.856), 9)[1:])
        m.cable(path, 0.102, (m.bronze, m.graphite, m.steel)[i], 10)
        for h in (0.189, 0.296, 0.611):
            m.drum(a[0], a[1], h, 0.068, 0.068, 0.077, m.graphite, 9)
    for i in (-1.0, 1.0):
        m.box(0.319, 0.299, 2.223 + 0.488 * i, 0.121, 0.696, 0.106, skin)
    p = m.moved(0.307, 0.019, 1.784)
    p.box(0.0, 0.103, 0.011, 0.166, 0.22, 3.457, m.graphite, cut=0.03)
    p.box(0.0, 0.0, 0.393, 0.083, 0.05, 1.729, hue)
    p.fixture("lamp", (0.0, -0.049, 0.464), (0.0, -0.62, -0.785), (0.076, 1.621), 785, 2.897, MINT)


def tap(m, skin, hue):
    # Three meter heads with articulated dispenser arms in a common alcove.
    front.counter(m.moved(y=0.061), 3.302, 1.151, 0.712, m.graphite, ribbed=False)
    m.solid(0.0, 0.894, 2.153, 3.314, 0.689, 2.937)
    m.box(0.0, 1.083, 2.096, 3.529, 0.279, 3.094, m.graphite, cut=0.114)
    m.box(0.0, 0.42, 2.746, 3.371, 0.816, 0.234, skin, cut=0.054)
    for i in range(3):
        x = -1.043 + i * 1.043
        q = m.moved(x, 0.731, 0.713)
        q.drum(0.0, 0.0, 0.11, 0.348, 0.348, 0.191, m.steel, 24)
        q.ring(0.0, 0.0, 0.208, 0.301, 0.301, 0.031, 0.037, hue, 24)
        q.box(0.0, 0.206, 0.921, 0.739, 0.253, 1.892, m.tire, cut=0.061)
        # Ribbed central tank, two closures and the ceramic status strips.
        p = q.moved(y=-0.144, z=0.964)
        p.lathe(
            ((0.0, 0.168), (0.164, 0.294), (0.527, 0.312), (0.761, 0.233), (0.831, 0.139)),
            skin if i == 1 else m.steel,
            18,
        )
        for c in range(2):
            p.ring(0.0, 0.0, 0.229 + c * 0.276, 0.326, 0.326, 0.04, 0.068, m.graphite, 18)
            p.ring(0.0, 0.0, 0.243 + c * 0.276, 0.335, 0.335, 0.023, 0.016, hue, 18)
        p.drum(0.0, 0.0, 0.861, 0.115, 0.115, 0.241, m.graphite, 12)
        p.box(0.0, -0.297, 0.397, 0.121, 0.071, 0.584, m.tire, cut=0.024)
        for c in range(6):
            p.box(0.0, -0.337, 0.214 + 0.067 * c, 0.084, 0.019, 0.041, m.arc if c <= i * 2 else m.graphite)
        # Crank, bottle socket and a steel filler nozzle over a grate.
        q.drum(0.0, -0.144, 0.911, 0.092, 0.092, 0.199, m.bronze, 12)
        q.drum(0.0, -0.144, 0.816, 0.13, 0.13, 0.062, m.steel, 12)
        q.drum(0.0, -0.144, 0.742, 0.061, 0.061, 0.124, m.tire, 10)
        q.beam((0.0, -0.133, 0.879), (0.226, -0.526, 1.126), 0.041, m.graphite, n=8)
        q.beam((0.226, -0.526, 1.126), (0.226, -0.526, 1.258), 0.072, m.steel, n=9)
        g = m.moved(x, 0.307, 0.711)
        g.box(0.0, 0.0, 0.038, 0.689, 0.321, 0.076, m.tire, cut=0.036)
        for k in range(8):
            g.box((k - 3.5) * 0.074, 0.0, 0.076, 0.036, 0.269, 0.016, m.steel)
        if i != 1:
            front.bottle(q.moved(y=-0.1, z=0.206), 0.116, 0.461, skin if i else m.steel, m.graphite)
    for s in (-1.0, 1.0):
        q = m.moved(s * 1.506, 0.427, 1.661)
        q.box(0.0, 0.0, 0.0, 0.091, 0.716, 2.068, m.graphite, cut=0.023)
        q.box(0.0, -0.361, 0.0, 0.066, 0.037, 1.776, m.arc, cut=0.014)
    q = m.elevation(0.0, 0.113, 0.373)
    for i in (-1.0, 0.0, 1.0):
        plant.lock(q.moved(x=i * 1.031, z=0.025), 0.964, 0.406, skin, vents=i == 0, tag=m.steel)
    strip(m.moved(0.0, 0.138, 2.633).pitched(186.0), "fill", 2.821, m.white, COOL, 1080, 2.917)
    for j in range(5):
        m.box(0.0, 0.236, 2.918 + j * 0.169, 3.423, 0.164, 0.152, m.graphite if j % 2 else skin, cut=0.031)


def catch(g, s, coat, fins):
    """Small 3D silver swimmer, laid on one side. Twin fins and ventral keel."""
    rows = []
    for x, half, rise in (
        (-0.53, 0.02, 0.114),
        (-0.32, 0.061, 0.057),
        (-0.12, 0.133, 0.064),
        (0.164, 0.173, 0.088),
        (0.336, 0.121, 0.066),
        (0.441, 0.034, 0.021),
    ):
        rows.append([(s * x, s * half * cos(t), s * rise * sin(t)) for t in (tau * k / 8 for k in range(8))])
    g.loft(rows, coat)
    for side in (-1.0, 1.0):
        g.beam(
            (-0.321 * s, 0.0, -0.022 * s), (-0.51 * s, side * 0.18 * s, 0.0), 0.046 * s, fins, depth=0.129 * s
        )
        g.beam(
            (0.114 * s, side * 0.097 * s, 0.036 * s),
            (-0.062 * s, side * 0.211 * s, 0.03 * s),
            0.036 * s,
            fins,
            depth=0.018,
        )
    g.drum(0.271 * s, 0.035 * s, 0.073 * s, 0.029 * s, 0.029 * s, 0.038 * s, g.tire, 8)


def ice(m, skin, hue):
    # Rear brine jacket. The side station is not a walkable false front.
    m.box(0.0, 1.299, 1.862, 5.564, 0.339, 3.617, m.tire, cut=0.047)
    m.solid(0.0, 1.229, 2.097, 5.46, 0.57, 2.887)
    q = m.moved(0.0, 0.107)
    front.counter(q, 5.498, 1.297, 0.866, m.steel, ribbed=False)
    for i in range(4):
        x = (i - 1.5) * 1.307
        g = m.elevation(x, 0.131, 0.484)
        plant.lock(g, 1.234, 0.549, skin, vents=i % 2 == 0, tag=hue)
    rng = Random(484)
    for j in range(3):
        x = (j - 1) * 1.679
        g = m.moved(x, 0.59, 0.852).pitched(11.0)
        g.box(0.0, 0.0, 0.036, 1.616, 0.936, 0.118, m.graphite, cut=0.071)
        g.rim(0.0, 0.0, 0.062, 1.613, 0.931, 0.039, 0.084, 0.134, m.steel)
        g.box(0.0, 0.0, 0.081, 1.551, 0.877, 0.107, m.enamel, cut=0.039)
        for col in range(5):
            p = g.moved((col - 2) * 0.281, 0.0, 0.159, yaw=74.0 + rng.uniform(-9.0, 7.0))
            catch(p, rng.uniform(0.584, 0.748), m.steel if col % 2 else skin, m.bronze)
        for i in range(14):
            g.moved(
                rng.uniform(-0.718, 0.718), rng.choice((-0.341, 0.341)), 0.139, yaw=rng.uniform(-21.0, 39.0)
            ).box(0.0, 0.0, 0.0, 0.047, 0.053, 0.042, m.enamel, cut=0.009)
    strip(m.moved(0.0, 0.237, 2.38).pitched(180.0), "counter", 3.611, m.arc, COOL, 1350, 3.8)
    m.box(0.0, 0.297, 2.417, 5.528, 0.457, 0.162, m.steel, cut=0.069)
    for x in (-2.47, -1.631, 1.626, 2.474):
        m.box(x, 0.249, 2.962, 0.061, 0.081, 1.236, m.graphite)
        m.beam((x, 0.266, 2.457), (x, 1.211, 3.126), 0.063, m.steel)
    for side in (-1.0, 1.0):
        b = m.elevation(side * 1.803, 1.133, 1.754)
        plant.ribs(b, 1.701, 1.023, m.steel, steps=9)
        g = m.elevation(side * 1.531, 1.127, 2.936)
        plant.cooler(g, 1.834, 0.84, m.graphite, pair=True, tell=hue)
    plant.lock(m.elevation(0.0, 1.139, 1.721), 1.349, 0.873, skin, vents=True, tag=hue)
    # Catch baskets and line floats hang below an offset ceiling rail.
    m.beam((-2.771, 0.833, 2.594), (2.774, 0.833, 2.594), 0.062, m.bronze, n=8)
    for i in range(5):
        g = m.moved(-2.092 + i * 1.022, 0.817, 1.616)
        for k in range(2):
            g.beam((0.154 * (2 * k - 1), 0.0, 0.17), (0.0, 0.0, 1.0), 0.017, m.graphite, n=6)
        g.taper(0.0, 0.0, 0.0, 0.537, 0.401, 0.069, ((0.0, 0.042), (0.138, 0.0), (0.237, 0.0)), skin)
        for z in (0.025, 0.126, 0.219):
            g.rim(0.0, 0.0, z, 0.548, 0.423, 0.034, 0.062, 0.031, m.steel)
