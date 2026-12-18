"""Exchange table on a pair of non-matching folding trestles."""

from .bench import arc, crock, lamp, pin, foot
from .sewn import runner
from ..nightlane.metal import cubic


def basin(p, r, h, ceramic, trim):
    p.lathe(
        [
            (-0.003, 0.399 * r),
            (0.138 * h, 0.428 * r),
            (0.32 * h, 0.646 * r),
            (0.711 * h, 0.904 * r),
            (h, r),
            (h, 0.917 * r),
            (0.612 * h, 0.76 * r),
            (0.258 * h, 0.387 * r),
        ],
        ceramic,
        15,
    )
    p.ring(0.0, 0.0, 0.934 * h, 1.019 * r, 1.019 * r, 0.021, 0.018, trim, 15)
    p.ring(0.0, 0.0, 0.463 * h, 0.766 * r, 0.766 * r, 0.014, 0.014, trim, 15)


def carafe(p, scale, clay, paint):
    r = 0.119 * scale
    h = 0.331 * scale
    crock(p, r, h, clay, paint)
    a = p.elevation(0.896 * r, 0.0, 0.617 * h)
    arc(a, -89.0, 107.0, 0.065 * scale, 0.022, paint, 12, ry=0.091 * scale)
    p.drum(0.0, 0.0, h * 0.966, 0.43 * r, 0.431 * r, 0.031 * scale, p.wood, 10)
    p.drum(0.0, 0.0, h + 0.014, 0.513 * r, 0.516 * r, 0.043 * scale, p.bronze, 11)
    for i in range(10):
        g = p.moved(yaw=36 * i).elevation(0.0, -0.91 * r, 0.671 * h)
        g.drum(0.0, 0.0, 0.0, 0.017, 0.027, 0.021, paint, 8)


def build(m):
    p = m.moved(-0.027, -0.636, yaw=2.5)
    p.box(0.0, 0.0, 0.781, 1.351, 0.654, 0.072, m.woodgrain, cut=0.041, segments=2)
    p.box(0.0, 0.0, 0.747, 1.284, 0.617, 0.042, m.steel, cut=0.048)
    p.box(0.0, 0.0, 0.821, 1.336, 0.637, 0.026, m.woodgrain, cut=0.029)
    for s in (-1.0, 1.0):
        q = p.moved(0.519 * s)
        for j in (-1.0, 1.0):
            foot(q.moved(y=0.251 * j), 0.046)
            q.beam(
                (0.029 * s, -0.256 * j, 0.725),
                (0.0, 0.251 * j, 0.061),
                0.069,
                m.cobalt if s > 0 else m.graphite,
                n=8,
            )
        q.box(0.0, 0.0, 0.421, 0.141, 0.114, 0.168, m.graphite, cut=0.024)
        pin(q.elevation(0.0, -0.047, 0.421), 0.076)
        q.box(0.0, 0.0, 0.717, 0.178, 0.613, 0.081, m.tire, cut=0.028)
    p.beam((-0.559, 0.0, 0.411), (0.556, 0.0, 0.418), 0.047, m.wood, n=7)
    p.solid(0.0, 0.0, 0.416, 1.277, 0.602, 0.832)
    # Hand-spun sample set under a slipping piece of patterned cloth.
    runner(p.moved(-0.253, -0.337, 0.848), 0.466, 0.589, 0.517, m.wine, m.linen, -0.029)
    for i in range(3):
        basin(
            p.moved(-0.334, -0.107, 0.846 + i * 0.072), 0.154, 0.158, m.enamel, m.blue if i < 2 else m.brass
        )
    for j in range(2):
        basin(p.moved(-0.026, -0.113, 0.834 + j * 0.079), 0.117, 0.129, m.blue, m.enamel)
    carafe(p.moved(0.298, -0.093, 0.835, yaw=-27.0), 0.897, m.red, m.enamel)
    # Additional stock on raised battens, within reach of the merchant.
    for x in (-0.514, 0.364):
        p.box(x, 0.154, 0.919, 0.127, 0.238, 0.19, m.wood, cut=0.031)
    p.box(-0.021, 0.134, 1.009, 1.119, 0.263, 0.047, m.woodgrain, cut=0.013)
    for i in range(3):
        a = p.moved(-0.385 + 0.303 * i, 0.123, 1.032, yaw=(-18.0, -47.0, 26.0)[i])
        carafe(a, (0.803, 1.334, 0.941)[i], [m.cobalt, m.enamel, m.blue][i], m.brass)
    # Bent illuminated frame. The hood loads the arm sideways. The lamp
    # end swivels below the brace, protected by its hand-rolled brass wire.
    a = p.moved(-0.566, 0.206, 0.0)
    a.beam((0.0, 0.0, 0.684), (0.0, 0.0, 2.038), 0.061, m.graphite, n=9)
    a.box(0.0, 0.0, 0.837, 0.141, 0.16, 0.223, m.bronze, cut=0.034)
    pin(a.elevation(0.0, -0.077, 0.838), 0.083)
    a.cable(
        cubic((0.0, 0.0, 1.847), (0.0, 0.0, 2.246), (0.42, -0.083, 2.001), (1.144, -0.167, 2.051), 12),
        0.047,
        m.brass,
        8,
    )
    a.beam((0.0, 0.0, 1.615), (0.374, -0.049, 2.077), 0.032, m.bronze, n=7)
    a.cable(
        cubic((0.0, 0.0, 0.848), (0.047, 0.073, 1.362), (-0.216, 0.0, 1.829), (0.217, -0.039, 2.069), 12),
        0.023,
        m.tire,
        6,
    )
    for i, (x, z) in enumerate(((0.428, 1.926), (1.047, 1.803))):
        a.beam((x, -0.143 * x, 2.074), (x, -0.145 * x, z), 0.021, m.graphite, n=6)
        lamp(a.moved(x, -0.145 * x, z), m.honey if i else m.jade)
    p.solid(-0.547, 0.206, 1.428, 0.106, 0.133, 1.221)
    # Staggered floor stock and a low ceramic order peeking out of the net.
    q = m.moved(0.304, -0.963, 0.0, yaw=12.0)
    q.box(0.0, 0.0, 0.037, 0.448, 0.376, 0.074, m.woodgrain, cut=0.039)
    q.rim(0.0, 0.0, 0.057, 0.463, 0.391, 0.029, 0.061, 0.317, m.wood, 2)
    for k in range(4):
        a = q.moved(-0.091 + 0.203 * (k % 2), -0.074 + 0.159 * (k // 2), 0.338, yaw=k * 15.0)
        crock(a, 0.073, 0.168 + 0.034 * (k % 3), m.enamel if k % 3 else m.blue, m.brass)
    for j in (0, 1):
        q.rim(0.0, 0.0, 0.071 + 0.181 * j, 0.479, 0.407, 0.019, 0.063, 0.041, m.bronze, 2)
    for s in (-1.0, 1.0):
        q.box(0.147 * s, -0.194, 0.227, 0.036, 0.029, 0.334, m.hide, cut=0.007)
        pin(q.elevation(0.147 * s, -0.206, 0.211), 0.047)
    q.box(0.0, 0.0, 0.338, 0.417, 0.349, 0.049, m.woodgrain, cut=0.036)
    q.solid(0.0, 0.0, 0.254, 0.431, 0.344, 0.508)
    # Two loops of the hand carrier extend beyond the parcel.
    for i in (-1.0, 1.0):
        arc(q.elevation(y=0.151 * i, z=0.363), 0.0, 180.0, 0.149, 0.022, m.hide, 12, ry=0.264)
