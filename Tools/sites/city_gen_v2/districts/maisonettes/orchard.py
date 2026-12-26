"""Botanical fittings of the Garden House, integral to its shared mesh."""
from math import cos, pi, sin, tau

from ...nightlane.metal import cubic


def rosette(m, scale, count=16, seed=0):
    """Cupped, keeled leaves. Overlap each petiole on a curling central bud."""
    m.drum(0, 0, .074 * scale, .062 * scale, .062 * scale, .21 * scale, m.leaf, 7)

    for i in range(count):
        q = m.moved(yaw=137.51 * i + 41 * seed)
        curl = i / count
        length = scale * (.765 + .208 * sin(1.87 * i + seed))
        reach = length * (1. - .67 * curl ** 3)
        half = scale * (.112 + .028 * cos(3.32 * i + seed))

        def point(t):
            y = .145 * length * t * sin(i * 30.84 + t)
            z = scale * (.017 + .07 * curl) + length * t * (.81 + .83 * curl - 1.04 * t)
            return reach * t, y, z

        rings = []
        for t in (.28, .74):
            x, y, z = point(t)
            rings.append([(x, y + half * side, z + half * h) for side, h in
                          ((-.93, .19), (0., -.21), (1., .31))])
        coat = m.leaf if i % 4 or i < 4 else m.fabric
        q.band(rings[0], rings[1], coat)
        for a, b in ((0, 1), (1, 2), (2, 0)):
            q.face((rings[0][b], rings[0][a], point(0.)), coat)
            q.face((rings[1][a], rings[1][b], point(1.)), coat)


def urn(m, size):
    a = size
    m.lathe([(z * a, r * a) for z, r in (
        (-.01, .24), (.056, .24), (.094, .29), (.48, .292), (.669, .18), (.73, .216)
    )], m.hull, 13)
    m.drum(0, 0, .714 * a, .25 * a, .25 * a, .063 * a, m.brass, 14)
    rosette(m.moved(z=.722 * a), a * .92, 16, 17)


def cove(m, w, d, h, scale, count, seed=1):
    m.taper(0, 0, 0, w, d, .19,
            ((-.009, .08), (.087, .053), (.86 * h, 0.), (h, .019)), m.hull, True, n=3)
    m.rim(0, 0, .74 * h, w + .025, d + .025, .049, .203, .05, m.brass, 3)
    m.box(0, 0, h, w - .09, d - .08, .047, m.wood, cut=.16, segments=3)
    for i in range(count):
        x = (w - .57) * (i / (count - 1) - .5)
        rosette(m.moved(x, .076 * sin(i * 3.01 + seed), h + .015),
                scale * (.89 + .24 * cos(i * 2.9 + seed)), 19, seed + i)


def tree(m):
    """Two generations of a windswept crown growing over the roof balustrade."""
    # Cistern, bolted root screen and irrigation return.
    m.drum(0, 0, .085, .95, .95, .207, m.wood, 22, True)
    m.ring(0, 0, .182, .981, .981, .094, .398, m.hull, 22, True)
    m.ring(0, 0, .29, .992, .992, .038, .056, m.brass, 22)
    m.drum(0, 0, .238, .902, .902, .117, m.graphite, 22)
    # Branches start inside the trunk. The largest fork also carries a
    # closed proxy so that the tree cannot be walked through from the roof.
    trunk = cubic((0, 0, .26), (.28, .10, .76), (-.47, .2, .90), (-.14, .159, 1.69), 8)
    m.cable(trunk, lambda t: .33 - .16 * t, m.wood, 9)
    m.beam((0, 0, .30), (-.185, .145, 1.626), .285, -1, solid=True, n=6)
    for i, (u, v, z, j) in enumerate((
        (-1.21, -.06, 1.60, 5), (-.68, .99, 1.78, 5),
        (.396, -.87, 1.88, 6), (1.06, .39, 2.29, 7),
        (-.41, -.62, 2.27, 8), (-.34, .53, 2.578, 8)
    )):
        a = trunk[j]
        arm = cubic(a, (.48 * u, .52 * v, a[2] + .22), (u, .73 * v, z - .46), (u, v, z), 5)
        m.cable(arm, lambda t: .154 - .094 * t, m.wood, 7)
        rosette(m.moved(u, v, z), .681, 23, i)
        for k in range(4):
            angle = (k / 4. + i * .307) * tau
            b = u + .413 * cos(angle), v + .436 * sin(angle), z - .11 + k * .04
            m.beam(arm[3], b, .052, m.wood, n=5)
            rosette(m.moved(*b), .501, 14, 4 + i * 4 + k)
