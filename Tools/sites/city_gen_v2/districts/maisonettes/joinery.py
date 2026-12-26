"""Joinery in local elevations. A framed unit faces -Y and fixes to Y=0."""
from math import ceil, cos, pi, sin

from ...windward.panes import window


def arch(m, width, spring, rise, trim, depth, coat, *, solid=False, steps=16):
    """Elliptical head of a physical lintel, open below the spring line."""
    rings = []
    for i in range(steps + 1):
        angle = i * pi / steps
        rings.append([
            ((.5 * width + t) * cos(angle), y * depth, spring + (rise + t) * sin(angle))
            for t, y in ((0., -.5), (trim, -.5), (trim, .5), (0., .5))
        ])
    m.loft(rings, coat, solid)


def screen(m, width, height, border, room, *, lights=0, bars=1, reveal=.116):
    """Recess the glass inside the frame. A pressure wall supports the back."""
    m.box(0, -.018, 0, width + .134, .052, height + .146, m.black, True, cut=.02)
    window(m, 0., -.061, 0., width, height, room, screen=lights)
    q = m.elevation(0, -.042)
    q.rim(0, 0, -.015, width + .154, height + .168, .095, .112, reveal, border)
    q.rim(0, 0, .011, width + .007, height + .015, .031, .048, .028, m.graphite)
    for j in range(bars):
        x = width * ((j + 1) / (bars + 1) - .5)
        m.box(x, -.09, 0., .058, .083, height, border)
    m.box(0., -.099, -.5 * height - .043, width + .19, .227, .073, border, cut=.03)


def blade(m, depth, drop, coat):
    """Load-bearing fin descending from the underside of a projecting eave."""
    start = [(x, .029, -drop * z) for x, z in ((-.081, 1.), (.081, 1.), (.081, .02), (-.081, .02))]
    end = [(x, -depth, -z) for x, z in ((-.053, .117), (.053, .117), (.053, -.021), (-.053, -.021))]
    m.loft([start, end], coat, True)


def guard(m, width, height, hand, *, solid=True):
    """Light balustrade. A thin physical plate keeps the opening between reels safe."""
    if solid:
        m.solid(0, 0, .5 * height, width, .075, height)
    n = ceil(width / 1.33)
    for i in range(n + 1):
        x = (i / n - .5) * width
        m.box(x, 0., .48 * height, .065, .092, height, m.graphite)
        m.box(x, 0., .079, .109, .127, .164, hand)
    for i in (.23, .56):
        m.box(0., 0., i * height, width, .044, .037, m.graphite)
    m.box(0., 0., height, width + .079, .114, .081, hand, cut=.042)


def shade(m, width, depth, sag, coat, edge, *, drop=.26, steps=8):
    """A continuous tensioned suncloth, supported at the rail and both ends."""
    rings = []
    for i in range(steps + 1):
        t = i / steps
        z = -drop * t - sag * 4. * t * (1. - t)
        rings.append([(x * width, -t * depth, z + h) for x, h in
                      ((-.5, -.019), (.5, -.019), (.5, .019), (-.5, .019))])
    m.loft(rings, coat)
    for x in (-.475 * width, .475 * width):
        m.beam((x, .045, -.47), (x, -depth, -drop - .036), .071, edge, n=7)
        m.box(x, 0., -.268, .113, .11, .532, edge)
    m.box(0, -.012, .006, width + .08, .126, .102, edge)
    m.box(0, -depth, -drop - .038, width + .096, .086, .085, edge)


def flask(m, height, coat, cap):
    """A refillable flask, open-necked body and a screw lid."""
    r = .238 * height
    m.lathe(((-.006, .78 * r), (.09 * height, r), (.63 * height, r),
             (.8 * height, .48 * r), (.94 * height, .48 * r)), coat, n=9)
    m.drum(0., 0., .933 * height, .585 * r, .585 * r, .134 * height, cap, 8)


def sconce(m, glass, rim, *, length=.49):
    """Guarded wall light. The lamp itself uses only an emissive inlay."""
    m.box(0, -.029, 0, .182, .085, length + .131, m.black, cut=.042)
    m.drum(0, -.099, 0, .064, .073, length, glass, 10)
    for side in (-1, 1):
        m.drum(0, -.099, length * .49 * side, .093, .097, .071, rim, 10)
        m.box(side * .059, -.149, 0, .024, .026, length, rim)
