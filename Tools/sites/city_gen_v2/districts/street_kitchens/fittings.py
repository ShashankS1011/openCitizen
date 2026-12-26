"""Contact-scale ceramics, dry goods and exposed fasteners. Dimensions in metres."""
from math import cos, sin, tau


def globe(m, r, colour, *, h=None, n=9):
    h = r if h is None else h
    m.lathe([(z * h, a * r) for z, a in ((-.957, .285), (-.577, .816), (.0, 1.),
                                          (.613, .801), (.974, .261))], colour, n)


def jug(m, h, body, cap, *, collar=None, tall=False):
    w = .165 * h if tall else .271 * h
    m.lathe(((-.003, w * .85), (.05 * h, w), (.548 * h, w), (.65 * h, w * .86),
             (.746 * h, w * .439), (.967 * h, w * .412)), body, 9)
    m.drum(0, 0, .934 * h, .578 * w, .578 * w, .132 * h, cap, 8)
    if collar is not None:
        m.ring(0, 0, .391 * h, 1.063 * w, 1.063 * w, .157 * w, .193 * h, collar, 9)


def pot(m, r, height, material, lid, *, tie=None):
    """Short handled storage pot or reused ladling jug."""
    h = height
    m.lathe(((-.004, .68 * r), (.083 * h, .742 * r), (.38 * h, .971 * r),
             (.649 * h, r), (.844 * h, .799 * r), (.878 * h, .851 * r)), material, 11)
    m.drum(0, 0, .882 * h, .879 * r, .879 * r, .116 * h, lid, 11)
    m.drum(0, 0, .963 * h, .284 * r, .284 * r, .131 * h, lid, 8)
    if tie is not None:
        m.ring(0, 0, .623 * h, 1.04 * r, 1.04 * r, .111 * r, .08 * h, tie, 11)


def dish(m, r, colour, *, stack=1, n=14):
    """Return the level of the exposed well, for a serving on the last plate."""
    for i in range(stack):
        t = .104 * r * i
        m.lathe(((t - .003, .612 * r), (t + .061 * r, .81 * r),
                 (t + .183 * r, r), (t + .213 * r, .967 * r),
                 (t + .209 * r, .884 * r), (t + .112 * r, .667 * r)), colour, n)
    return t + .112 * r


def cup(m, r, body, drink, *, handle=True):
    h = r * 1.384
    m.lathe(((-.002, .585 * r), (.113 * h, .66 * r), (.659 * h, .924 * r),
             (h, r), (h, .904 * r), (.716 * h, .864 * r)), body, n=14)
    m.drum(0., 0., h * .832, .905 * r, .905 * r, .092 * h, drink, 14)
    if handle:
        m.elevation(.953 * r, 0., .561 * h).ring(0, 0, 0, .489 * r, .35 * h,
                                               .141 * r, .211 * r, body, 12)


def tap(m, handle, nozzle, *, length=.27):
    """A bent neck with a swivel and a small sprung valve."""
    m.drum(0, 0, .035, .046, .046, .087, handle, 9)
    m.cable(((0, 0, .057), (0, 0, length * .797), (0, -.024, length * .92),
             (0, -.053, length), (0, -.117, length), (0, -.151, length * .928),
             (0, -.157, length * .761)), .034, handle, 7)
    m.drum(0, -.155, .763 * length, .025, .025, .063, nozzle, 8)
    m.beam((0, 0, .062), (.051, 0, .136), .026, nozzle, n=6)


def cold_bin(m, width, depth, height, body, hinge, *, strap=None):
    """A sealed crate with a visible front closure and a rolled return."""
    w, d, h = width, depth, height
    cut = min(.067, .192 * d)
    m.box(0., 0., .477 * h, w, d, .972 * h, body, True, cut=cut)
    m.box(0., 0., .938 * h, w + .024, d + .02, .124 * h, hinge, True, cut=cut)
    m.box(0., -.5 * d, .509 * h, w * .441, .042, h * .219, hinge, cut=.02)
    for side in (-1, 1):
        if strap is not None:
            m.box(.336 * w * side, 0., .488 * h, .049, d + .042, 1.055 * h, strap, cut=.018)
        m.box(side * .334 * w, -.5 * d, .798 * h, .067, .083, .254 * h, hinge, cut=.019)


def pantry(m, width, depth, height, frame, door, pull, *, count=3):
    """The local origin is at the floor under the middle of the cupboard."""
    w = (width - .122) / count
    m.box(0, 0, .493 * height, width, depth, height, frame, True, cut=.048)
    for i in range(count):
        q = m.elevation((i + .5 - count * .5) * w, -.5 * depth, .528 * height)
        q.plate(w - .018, .813 * height, .031, door, cut=.053, n=1)
        q.box(0., .22 * height, .045, min(.273, .478 * w), .041, .053, pull, cut=.021)
        for j in range(3):
            q.box(0., (-.23 + .051 * j) * height, .034, .544 * w, .017, .013, frame)
    m.box(0, 0, .977 * height, width + .047, depth + .037, .064, door, True, cut=.051)


def bloom(m, radius, colour, centre, *, count=8):
    """Slightly curled petals around a different-coloured raised central disk."""
    for i in range(count):
        q = m.moved(yaw=360. * i / count)
        a = radius * (.958 + .057 * cos(i * 3.045))
        q.loft([[(x * a, (side * w + turn) * a, (z + face * thickness) * a)
                 for side, face in ((-1., -1.), (1., -1.), (1., 1.), (-1., 1.))]
                for x, w, z, turn, thickness in ((.071, .045, 0., .002, .063),
                                                (.673, .271, .047, .02, .056),
                                                (.984, .082, .231, .062, .039))], colour)
    m.drum(0., 0., .068 * radius, .242 * radius, .242 * radius, .194 * radius, centre, 9)


def coil(m, radius, rise, turns, thickness, material, n=12):
    """Open helix. Its bottom and top terminate at successive complete turns."""
    m.cable([(radius * cos(i * tau / n), radius * sin(i * tau / n), rise * i / (turns * n))
             for i in range(turns * n + 1)], thickness, material, 5)


def swag(m, start, end, drop, strand, *, diameter=.028, steps=12):
    """Hang a catenary-like cord and return the actual hook interpolation."""
    def line(t):
        x, y, z = (u + t * (v - u) for u, v in zip(start, end))
        return x, y, z - 4. * drop * t * (1. - t)
    m.cable([line(i / steps) for i in range(steps + 1)], diameter, strand, 6)
    return line
