"""Coil repair. An extended family lives over a pressure shop and its stores."""
from math import cos, sin, tau

from ...nightlane.metal import cubic
from .foyer import FLOOR
from .joinery import blade, flask, guard, screen


def _impeller(p, r, blade_count):
    """A removable rotor standing clear of a matt backplate."""
    p.drum(0, 0, .017 * r, r, r, .20 * r, p.graphite, 22, True)
    p.ring(0, 0, .153 * r, .974 * r, .974 * r, .086 * r, .18 * r, p.steel, 22)
    p.drum(0, 0, .248 * r, .345 * r, .345 * r, .39 * r, p.orange, 12)
    p.drum(0, 0, .423 * r, .192 * r, .192 * r, .158 * r, p.graphite, 8)
    for j in range(blade_count):
        fin = p.moved(yaw=j * 360. / blade_count)
        fin.loft([
            [(x * r, (y + s * w) * r, (z + t * h) * r)
             for s, t in ((-1., -1.), (1., -1.), (1., 1.), (-1., 1.))]
            for x, y, z, w, h in ((.312, -.026, .264, .089, .112), (.543, .071, .186, .102, .057),
                                  (.806, .23, .163, .052, .046))
        ], p.slate if j % 3 else p.steel)


def _hose(m, a, b, fall, thick, slot):
    x, y, z = a
    u, v, w = b
    arc = cubic(a, (x + .16 * (u - x), y, z - fall),
                (u - .37 * (u - x), v, w - .69 * fall), b, 9)
    m.cable(arc, thick, slot, 6)


def _bin(m, w, d, h, body):
    m.box(0, 0, .49 * h, w, d, h, body, True, cut=.067)
    m.box(0, -.5 * d, .61 * h, w * .47, .043, h * .139, m.graphite)
    for side in (-1, 1):
        m.box(side * .339 * w, 0, h * .49, .058, d + .04, h * 1.022, m.graphite, cut=.025)
        m.box(side * .339 * w, -.5 * d, h * .711, .081, .084, .093, m.steel, cut=.021)


def _forecourt(m):
    # The pump plinth takes a whole frontage module. A guard, lower
    # settling tank and supply line make the assembly readable from behind.
    base = m.moved(-2.312, .16, FLOOR)
    base.box(0, .061, .283, 1.977, 1.003, .613, m.graphite, True, cut=.112)
    base.box(0, .193, 1.603, 1.876, .459, 2.21, m.oxide, True, cut=.13)
    pump = base.elevation(0, .006, 1.502)
    _impeller(pump, .869, 14)
    pump.ring(0, 0, .288, .878, .878, .087, .183, m.orange, 24, True)
    pump.ring(0, 0, .365, .81, .81, .028, .04, m.amber, 24)
    for j in range(7):
        bridle = pump.moved(yaw=360. * j / 7.)
        bridle.box(0, .712, .44, .051, .32, .199, m.graphite)
        bridle.drum(0, .719, .532, .043, .043, .041, m.steel, 6)
    for k in range(6):
        v = -.56 + .224 * k
        w = (.744 ** 2 - v ** 2) ** .5
        pump.beam((v, -w, .508), (v, w, .508), .034, m.graphite, n=6)
    pump.ring(0, 0, .511, .759, .759, .046, .052, m.steel, 22)
    for j in range(3):
        base.box(0, -.463, .148 + .115 * j, 1.49, .079, .047, m.slate)
        base.drum(-.943, -.297 + .246 * j, 1.511, .079, .079, 3.046,
                  m.orange if j == 1 else m.steel, 8, True)
    for side in (-1, 1):
        p = m.moved(side * 1.12, -.05, FLOOR)
        p.box(0, 0, 1.499, .316, .554, 3.081, m.graphite, True, cut=.061)
        p.box(0, -.266, 1.252, .207, .196, 2.548, m.oxide, True, cut=.065)
        p.box(0, -.362, 1.6, .051, .041, 1.143, m.amber)
        for z in (.143, .381, 1.057, 2.12):
            p.box(0, -.32, z, .241, .138, .106, m.steel, cut=.024)
    m.box(0, -.017, 2.796, 6.724, .729, .55, m.graphite, True, cut=.099)
    # Roll shutter, half-retracted at the end of a shift.
    m.beam((-.943, -.397, 2.727), (1.047, -.397, 2.727), .489, m.slate, solid=True, n=14)
    for j in range(8):
        x = -.92 + .264 * j
        m.beam((x, -.397, 2.727), (x + .042, -.397, 2.727), .533, m.orange, n=12)
    for j in range(3):
        m.box(0, -.204, 2.67 - .132 * j, 2.174, .082, .116, m.oxide, True)
    m.box(0, -.212, 2.307, 2.113, .152, .081, m.graphite, True)
    m.box(.048, -.294, 2.307, 1.352, .057, .034, m.white)
    # Right-hand intake and a counter open to the walk.
    p = m.moved(2.384, .247, FLOOR)
    p.box(.066, 0, .401, 2.157, .638, .842, m.slate, True, cut=.057)
    p.box(.066, -.138, .856, 2.14, .938, .169, m.graphite, True, cut=.087)
    for i in range(4):
        p.box(.123, .149, 2.361 - .143 * i, 2.143, .087, .147, m.slate, True)
        p.box(.123, .101, 2.337 - .143 * i, 2.064, .051, .055, m.graphite)
    p.box(1.063, -.22, 1.513, .216, .746, 3.067, m.graphite, True, cut=.046)
    for x in (-.752, -.095, .56):
        p.elevation(x, -.304, .476).plate(.52, .511, .052, m.oxide, cut=.077, n=1)
    _bin(p.moved(.383, -.213, .936, 6.), .703, .478, .407, m.blue)
    flask(p.moved(-.61, -.277, .935), .338, m.steel, m.graphite)
    p.box(.237, -.061, 1.881, 1.431, .243, .089, m.graphite)
    p.box(.178, -.152, 1.834, 1.032, .103, .043, m.white)


def _workroom(m):
    # Flush service hatch, hose keys and a slatted footboard at the bench.
    cap = m.moved(-.48, 2.44, FLOOR, 12.)
    cap.drum(0, 0, -.005, .606, .606, .018, m.graphite, 16)
    cap.ring(0, 0, -.003, .545, .545, .038, .018, m.steel, 16)
    for j in range(5):
        k = cap.moved(yaw=j * 72.)
        k.box(.436, 0., .001, .071, .116, .010, m.oxide, cut=.031)
    m.box(2.09, 2.107, .018, 1.177, 2.335, .018, m.graphite, cut=.193)
    for i in range(13):
        m.box(2.09, 1.151 + .158 * i, .021, .838, .097, .018, m.slate, cut=.041)
    # Fly rail, extraction pipes and slung power feeds under the floor joists.
    for i, y in enumerate((.686, 2.487, 4.126)):
        m.box(0, y, 2.84, 6.687, .151, .404, m.graphite, True)
        m.box(0, y, 2.673, 6.578, .297, .106, m.oxide, True)
        m.box(.562 * (-1) ** i, y, 2.61, 2.336, .135, .06, m.white)
    for i in range(5):
        x = -1.194 - .29 * i
        m.beam((x, .225, 2.65), (x, 5.162, 2.65), .174 + .043 * (i % 2),
               m.orange if i == 1 else m.steel, n=8)
    m.box(2.789, 2.563, 2.452, .294, .186, .441, m.graphite, True, cut=.043)
    m.box(2.733, 2.538, 2.316, .315, .235, .073, m.orange, cut=.044)
    m.box(-3.206, 4.369, 1.702, .217, .238, .382, m.graphite, True, cut=.052)
    _hose(m, (1.619, .653, 2.764), (2.854, 2.565, 2.465), .565, .043, m.orange)
    _hose(m, (1.742, .653, 2.713), (2.718, 2.578, 2.465), .393, .075, m.black)
    _hose(m, (-2.65, 2.534, 2.709), (-3.186, 4.375, 1.743), .839, .063, m.orange)
    p = m.moved(2.75, 2.08, FLOOR, -90.)
    # Ring engine on the bench, jig and wall-mounted spanners.
    rotor = p.moved(-.515, .081, 1.28)
    _impeller(rotor.elevation(), .318, 12)
    rotor.box(0, .121, -.25, .307, .365, .257, m.steel, True, cut=.03)
    for i in range(4):
        q = p.elevation(.125 + .189 * i, .318, 1.914)
        q.drum(0, 0, .039, .041, .041, .117, m.orange, 8)
        q.ring(0, -.034, .085, .073, .073, .029, .048, m.steel, 9)
        q.box(0., -.183, .078, .057, .24, .044, m.steel, cut=.025)
        q.box(0, -.329, .079, .085, .211 + .054 * (i % 3), .063, m.blue, cut=.036)
    for i in range(3):
        flask(p.moved(.357 + .171 * i, .085, .916), .244 + .071 * i, m.slate, m.orange)
    # Fitted lockers and the resident's compressor hose behind the seat.
    p = m.moved(-3.247, 2.179, 1.618, 90)
    p.box(0, -.016, .081, 2.718, .061, 1.221, m.graphite)
    for i in range(3):
        q = p.elevation(-.853 + .828 * i, -.035, .073)
        q.box(0, 0, .042, .78, 1.148, .114, m.slate, True, cut=.079)
        q.box(.243, -.177, .121, .061, .274, .065, m.orange)
        for j in range(4):
            q.box(0., .221 + .078 * j, .113, .431, .033, .041, m.black)
    p = m.moved(-2.668, 4.349, FLOOR)
    p.drum(0, 0, .682, .455, .455, 1.389, m.blue, 12, True)
    for z in (.125, 1.208, 1.391):
        p.ring(0, 0, z, .49, .49, .056, .117, m.graphite, 12)
    p.drum(0, 0, 1.487, .108, .108, .218, m.steel, 8)
    p.drum(0, 0, 1.609, .182, .182, .056, m.orange, 9)
    _hose(p, (0, 0, 1.51), (-.516, .042, 1.661), .41, .062, m.black)
    # Hands busy repairing an induction head. The rear lift is shielded
    # behind a pair of impact shutters and no counter is advertised here.
    for j in range(8):
        m.box(-.33, 4.817, .592 + j * .221, 1.119, .059, .177, m.graphite)
    m.box(-.843, 4.786, 1.378, .068, .073, 1.789, m.orange)
    for j, (x, y, angle) in enumerate(((2.326, 4.275, -15.), (2.381, 4.382, -4.), (2.241, 4.41, 7.))):
        _bin(m.moved(x, y, FLOOR + .507 * j, angle), 1.051 - .123 * j, .746, .503,
             m.oxide if j != 1 else m.orange)


def _rooms(m):
    # The front half of the right-hand sleeping cabin was added after
    # the longer, weathered left one. Both are tied to the extraction spine.
    m.box(0, 2.44, 3.251, 7.213, 5.581, .319, m.slate, True, cut=.237)
    m.box(-1.625, 2.702, 6.12, 3.699, 4.878, 5.721, m.oxide, True, cut=.133)
    m.box(1.826, 2.745, 4.828, 3.251, 4.889, 3.079, m.graphite, True, cut=.218)
    m.box(1.727, .162, 4.773, 3.321, 1.051, 2.535, m.slate, True, cut=.268)
    screen(m.moved(1.816, -.359, 4.89), 2.426, 1.265, m.graphite, 13, lights=1, bars=2)
    for s in (-1., 1.):
        blade(m.moved(1.731 + s * .935, .401, 3.538), .907, .596, m.graphite)
    # Partially opened shell with uneven stamped shade blades.
    for j in range(7):
        n = m.moved(.634 + j * .408, -.581, 5.591 - (j % 3) * .038)
        n.pitched(-14. + j * 2.5).box(0., 0., 0., .387, .337, .164, m.orange, cut=.041)
    m.box(1.833, -.494, 5.664, 2.952, .324, .118, m.graphite)
    mound = m.moved(-1.68, .271, 4.665)
    screen(mound, 2.655, 1.747, m.steel, 13, bars=3)
    screen(m.moved(-1.804, .267, 7.272), 2.411, 1.728, m.graphite, 7, bars=2)
    for j in range(5):
        m.box(-1.716, .098, 5.565 - .152 * j, 2.852, .236, .147, m.slate)
    for x in (-3.302, -.061):
        m.box(x, .072, 6.143, .243, .522, 5.849, m.graphite, True, cut=.068)
        for j in range(7):
            m.box(x, -.162, 3.891 + j * .747, .276, .121, .105, m.orange)
    for i, z in enumerate((4.735, 7.335)):
        screen(m.moved(-3.474, 2.423, z, -90.), 2.696, 1.253, m.graphite, 8 + 2 * i, bars=2)
        screen(m.moved(-1.677, 5.14, z, 180.), 2.143, 1.146, m.slate, 5 + 3 * i)
    # Welded service deck and a salvage box by the left-hand window.
    m.box(-1.643, 1.963, 6.177, 3.832, 5.266, .222, m.graphite, True, cut=.12)
    guard(m.moved(-1.624, -.558, 6.273), 3.492, .881, m.orange)
    for x in (-3.364, .123):
        guard(m.moved(x, -.072, 6.273, 90.), .961, .881, m.orange)
    _bin(m.moved(-2.802, -.13, 6.278), .782, .605, .435, m.blue)
    # Back return of the cockpit and a late sleeping cell on the roof.
    screen(m.moved(3.449, 2.586, 4.898, 90.), 2.546, 1.581, m.slate, 8, bars=2)
    screen(m.moved(1.811, 5.167, 4.818, 180.), 2.13, 1.058, m.steel, 13)
    m.box(1.837, 2.473, 6.307, 3.401, 5.535, .209, m.slate, True, cut=.106)
    m.box(1.855, 3.327, 7.333, 2.922, 3.607, 2.11, m.blue, True, cut=.183)
    screen(m.moved(1.871, 1.523, 7.471), 2.278, 1.173, m.graphite, 10, lights=2, bars=0)
    for j in range(6):
        m.box(1.83, 1.234, 8.02 - .168 * j, 2.295, .585, .068, m.oxide, True)
    guard(m.moved(1.928, .149, 6.4), 2.933, .908, m.graphite)
    # Bundles gathered on the beam. Each cable ends inside a real strap.
    for x in (-.202, 2.951):
        m.box(x, -.267, 5.934, .15, .731, .291, m.graphite)
    for i in range(4):
        _hose(m, (-.20, -.478, 5.853 + .044 * i),
              (2.954, -.521, 5.896 + .033 * i), .468 + .146 * i, .045,
              (m.black, m.blue, m.black, m.graphite)[i])


def _roof(m):
    m.box(-1.658, 2.553, 8.974, 3.952, 5.354, .262, m.graphite, True, cut=.183)
    m.box(1.857, 3.281, 8.445, 3.136, 3.914, .209, m.graphite, True, cut=.151)
    # A weather hood cantilevers over the service balcony.
    for x in (-3.287, -.154):
        m.box(x, -.094, 8.761, .148, .986, .281, m.slate, True)
    for i in range(12):
        p = m.moved(-3.326 + .299 * i, -.167, 8.847)
        p.pitched(11.).box(0, 0, 0, .259, 1.006, .088, m.oxide if i % 5 else m.slate)
    # Vertical expansion tank isolated in a hexagonal crash frame.
    p = m.moved(-1.824, 2.972, 9.091)
    p.drum(0, 0, .893, 1.095, 1.095, 1.814, m.slate, 18, True)
    p.lathe(((1.729, 1.087), (1.93, .941), (2.069, .602), (2.132, .33)), m.orange, 18)
    p.drum(0, 0, 2.21, .311, .311, .174, m.graphite, 11, True)
    for z in (.171, 1.542):
        p.ring(0, 0, z, 1.163, 1.163, .184, .226, m.graphite, 18)
    p.ring(0, 0, 2.0, 1.29, 1.29, .106, .115, m.slate, 18)
    for j in range(6):
        x, y = 1.237 * cos(j * tau / 6.), 1.237 * sin(j * tau / 6.)
        p.box(x, y, 1.019, .155, .147, 2.085, m.graphite, True)
        p.box(x, y, 1.59, .201, .194, .114, m.orange)
    # Raised feed and return lines are anchored in the vent housing.
    for i in range(3):
        u = m.moved(.834 + .923 * i, 3.671, 8.525)
        u.box(0, 0, .416, .897, 2.328, .936, m.slate, True, cut=.117)
        u.box(0, 0, .94, .657, 1.849, .192, m.graphite, True, cut=.088)
        for j in range(7):
            u.box(0, -.729 + .249 * j, 1.035, .612, .098, .069, m.steel)
        start = (.834 + .923 * i, 2.548, 9.108)
        m.cable(cubic(start, (.597 + .923 * i, .19, 9.38),
                      (-1.123, .094, 9.372 + .242 * i), (-1.775, 2.017, 9.825 + .211 * i)),
                .144, m.orange if i == 0 else m.graphite, 8)
    # Off-centre aerial with a three-strut insulating yoke.
    base = m.moved(-.227, .786, 9.093)
    base.drum(0, 0, 1.342, .046, .046, 2.719, m.steel, 8)
    for i in range(4):
        base.drum(0, 0, 1.676 + i * .177, .139, .139, .072, m.graphite, 9)
    for angle in (20, 145, 250):
        q = base.moved(yaw=angle)
        q.beam((.408, .0, -.142), (0., 0., 1.679), .074, m.steel, n=6)
    base.drum(0, 0, 2.721, .068, .068, .104, m.amber, 8)


def house(m):
    _forecourt(m)
    _workroom(m)
    _rooms(m)
    _roof(m)
