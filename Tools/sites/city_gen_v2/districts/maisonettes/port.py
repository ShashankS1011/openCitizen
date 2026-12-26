"""Tide House. A pilot cooperative built around a recovered pilot's cabin."""
from math import atan2, cos, degrees, hypot, pi, sin, tau

from .foyer import FLOOR
from .joinery import arch, flask, guard, screen


def _capsule(p, scale, colour):
    """Buoyant sender on its charging cradle."""
    s = scale
    p.lathe([(s * z, s * r) for z, r in (
        (-.008, .185), (.144, .235), (.232, .244), (.541, .291),
        (.698, .264), (.794, .174), (.864, .081), (.948, .081)
    )], colour, 12)
    p.solid(0, 0, s * .326, s * .46, s * .46, s * .683, cut=s * .133)
    for plat, z, r, h in ((p.darkport, .252, .291, .089), (p.darkport, .551, .321, .14),
                           (p.cyan, .572, .332, .038), (p.hull, .719, .273, .067)):
        p.ring(0, 0, s * z, s * r, s * r, s * .066, h * s, plat, 12)
    p.drum(0, 0, .833 * s, .048 * s, .048 * s, .463 * s, p.darkport, 7)
    p.drum(0, 0, 1.067 * s, .071 * s, .071 * s, .092 * s, p.warm, 8)


def _door(m):
    # A tapered deck frame. The two knuckles clasp the lip of the lower hull.
    for side in (-1., 1.):
        p = m.moved(side=side)
        profile = ((1.272, -.102, -.021), (1.411, .13, 1.541), (1.074, .059, 2.387),
                   (.54, .018, 2.737), (0., .018, 2.737))
        for dx, dy, w, d, coat, solid in (
            (.0, .0, .342, .674, m.darkport, True), (.041, -.322, .232, .154, m.blue, False),
            (-.063, -.391, .037, .039, m.cyan, False)
        ):
            rings = [[(x + (dx if x else 0.) + a * w, y + dy + b * d, z + c * w)
                      for a, b, c in ((-sx, -.5, -sz), (sx, -.5, sz), (sx, .5, sz), (-sx, .5, -sz))]
                     for (x, y, z), (sx, sz) in zip(profile, ((.5, 0), (.5, .061), (.399, .351),
                                                                (.116, .49), (0., .5)))]
            p.loft(rings, coat, solid)
        p.box(1.288, -.064, .211, .51, .972, .469, m.hull, True, cut=.179)
        p.box(1.288, -.053, .407, .523, .866, .101, m.blue, cut=.197)
        p.box(1.416, .024, 1.515, .47, .774, .268, m.darkport, True, cut=.095)
        for z in (.625, 1.456):
            p.elevation(1.335, -.314, z).drum(0, 0, .055, .084, .084, .164, m.hull, 8)
        p.beam((1.992, .089, 3.109), (3.144, .141, 2.116), .306, m.darkport, solid=True)
        p.box(3.263, .168, 1.487, .431, .742, 3.04, m.darkport, True, cut=.116)
        p.box(3.309, -.187, 1.202, .254, .251, 2.436, m.blue, True, cut=.083)
        for z in (.343, 1.586, 2.076):
            p.box(3.283, -.077, z, .378, .564, .106, m.hull, cut=.078)
    m.box(0., .132, 2.867, 6.885, .667, .413, m.darkport, True, cut=.132)
    m.box(0., -.13, 2.939, 6.701, .351, .162, m.blue, cut=.037)
    for side in (-1, 1):
        m.box(side * 2.032, -.311, 2.863, 1.442, .044, .063, m.warm)
    # Left bay. A tether wound round a spindle runs to a pair of guides.
    p = m.moved(-2.323, .018, FLOOR)
    p.box(0., .063, .244, 1.787, .907, .54, m.darkport, True, cut=.145)
    p.box(0., .063, .443, 1.791, .961, .094, m.hull, cut=.156)
    for s in (-1, 1):
        p.box(.635 * s, .108, .745, .176, .679, .955, m.blue, True, cut=.082)
        p.box(.512 * s, -.463, .164, .111, .332, .413, m.blue, True, cut=.047)
        p.section(.526 * s, .011, 1.056).drum(0., 0., 0., .541, .541, .123, m.darkport, 14, True)
        p.section(.744 * s, .011, 1.056).drum(0., 0., 0., .116, .116, .168, m.hull, 8)
    q = p.section(0., .011, 1.056)
    q.drum(0., 0., .0, .37, .37, 1.27, m.bronze, 16, True)
    for i in range(9):
        q.ring(0., 0., -.413 + i * .102, .413, .413, .065, .094, m.bronze, 16)
    for z in (.16, .339):
        p.beam((-.594, -.591, z), (.595, -.591, z), .068, m.hull, n=7)
    p.cable(((.104, -.377, 1.045), (.085, -.532, .766), (-.071, -.625, .343),
             (-.106, -.608, .211), (-.224, -.379, .085)), .076, m.bronze, 8)
    # A pair of tide senders returning from inspection. Pressure lines
    # enter through the same feed rail as the indoor work counter.
    p = m.moved(2.283, .037, FLOOR)
    p.box(0, .047, .297, 1.68, .916, .652, m.hull, True, cut=.103)
    p.box(0, .023, .62, 1.757, .969, .115, m.darkport, True, cut=.114)
    p.box(0, -.416, .297, 1.317, .091, .331, m.darkport, cut=.041)
    for i in range(4):
        p.box(-.321 + .215 * i, -.46, .311, .173, .066, .109, m.blue)
    for i, x in enumerate((-.344, .377)):
        _capsule(p.moved(x, -.073, .669), 1.119 - .228 * i, m.blue if i else m.hull)
        q = p.moved(x, .332)
        q.box(0, 0., 1.672, .147, .211, 2.093, m.darkport, True, cut=.051)
        q.box(0, -.063, 1.991, .266, .352, .212, m.blue, cut=.042)
        q.box(0, -.211, 1.958, .218, .145, .061, m.warm)


def _chart(p, r):
    """Bearing rose. Graduations and swinging needles are all built into the dial."""
    p.drum(0., 0., .015, r, r, .142, p.darkport, 22, True)
    for rad, t, z, paint in ((.968, .071, .089, p.bronze), (.856, .023, .087, p.cyan),
                             (.636, .019, .093, p.blue), (.329, .034, .087, p.blue)):
        p.ring(0., 0., z, r * rad, r * rad, r * t, z - .041, paint, 24)
    for j in range(18):
        n = p.moved(yaw=j * 20.)
        n.box(0., .749 * r, .096, .022, r * (.191 if j % 3 == 0 else .081), .036, p.hull)
    p.drum(0., 0., .143, .094 * r, .094 * r, .156, p.bronze, 9)
    for i, angle in enumerate((37., -72., -141.)):
        n = p.moved(yaw=angle)
        n.box(0., .336 * r, .134 + .032 * i, .031, .682 * r, .038, p.warm if not i else p.hull)


def _pilots(m):
    for i, y in enumerate((.544, 1.914, 3.293, 4.667)):
        for side in (-1., 1.):
            p = m.moved(0, y, 0, side=side)
            p.beam((3.161, 0, 2.314), (1.938, 0, 2.853), .186, m.darkport, .129, True)
            p.box(3.174, 0., 2.378, .216, .211, .312, m.darkport, True, cut=.074)
            p.box(1.491, 0, 2.914, 2.994, .178, .241, m.darkport, True)
            p.box(1.447, 0, 2.801, .91, .192, .084, m.blue)
            p.box(1.447, 0, 2.751, .627, .111, .051, m.cyan)
        if i % 2:
            m.box(0, y, 2.802, 1.526, .432, .173, m.darkport, True, cut=.081)
            m.box(0, y, 2.718, 1.267, .207, .069, m.warm, cut=.073)
    # Steel instrument mount behind the resting shelf.
    panel = m.moved(-3.249, 2.091, 1.778, 90.).elevation()
    panel.box(0., 0., .019, 2.764, 1.327, .089, m.blue, True, cut=.211, segments=3)
    _chart(panel.moved(z=.063), .619)
    for x in (-.943, .943):
        q = panel.moved(x, .041, .064)
        q.box(0, 0., .002, .484, .926, .075, m.black, cut=.071)
        for j in range(6):
            q.box(-.066 * cos(j * 2.073), .315 - .131 * j, .047, .224, .043, .048,
                  m.cyan if j in (1, 3) else m.brass)
    # Cranked brass wheel of the inner hatch and a lifebelt on the wall.
    hatch = m.elevation(0., 4.824, 1.351)
    hatch.drum(0., 0., .041, .104, .104, .194, m.darkport, 10, True)
    for angle in (0., 60., 120.):
        hatch.moved(yaw=angle).box(0., 0., .108, .589, .052, .066, m.bronze)
    hatch.ring(0, 0, .116, .351, .351, .064, .063, m.bronze, 18)
    buoy = m.elevation(-2.21, 5.028, 1.819)
    buoy.box(0, .516, .127, .172, .134, .302, m.darkport)
    buoy.ring(0, 0, .126, .561, .561, .179, .217, m.blue, 24, True)
    for angle in (24., 114., 204., 294.):
        buoy.moved(yaw=angle).box(0, .476, .118, .164, .222, .269, m.hull, cut=.069)
    berth = m.moved(2.407, 4.684, FLOOR)
    berth.box(0., .071, 1.074, 1.42, .585, 2.172, m.darkport, True, cut=.119)
    for i in range(3):
        q = berth.elevation(-.431 + .431 * i, -.197, 1.105)
        q.plate(.411, 1.872, .063, m.hull, cut=.123, n=2)
        q.box(.132, .026, .058, .054, .377, .073, m.bronze)
        q.box(0., .703, .067, .184, .057, .041, m.blue)
    # Hull lockers keep a waterproof stowage bag and folded sea blankets
    # off the deck. The height leaves the whole lifebelt within reach.
    bag = m.moved(-2.401, 4.49, FLOOR, 8.)
    bag.box(0, 0, .298, 1.156, .693, .622, m.darkport, True, cut=.189, segments=3)
    bag.box(0, 0, .583, 1.192, .726, .123, m.hull, True, cut=.203, segments=3)
    bag.box(.044, -.07, .675, .726, .494, .126, m.indigo, True, cut=.119)
    bag.box(.023, -.071, .759, .639, .515, .091, m.blue, True, cut=.093)
    for x in (-.39, .391):
        bag.box(x, -.271, .314, .067, .186, .64, m.blue, cut=.027)
        bag.box(x, -.344, .511, .087, .072, .119, m.bronze)
    # At the pilot's desk smaller senders await calibration.
    p = m.moved(2.75, 2.08, FLOOR, -90)
    for x, coat in ((-.493, m.blue), (.617, m.hull)):
        _capsule(p.moved(x, .103, .916), .407, coat)
        _chart(p.elevation(x, .341, 1.687), .289)
    for j in range(3):
        flask(p.moved(.314, .069 + .087 * j, .917), .193, m.bronze, m.hull)
    p.box(.048, .261, 1.73, .347, .224, .571, m.blue, cut=.045)
    for j in range(3):
        p.elevation(.054, .149, 1.566 + .141 * j).drum(0, 0, .036, .047, .047, .073,
                                                     m.warm if j == 2 else m.darkport, 8)
    # Deck arcs follow the central viewer's turning point.
    for r, coat in ((.674, m.bronze), (.868, m.darkport)):
        m.ring(0., 2.08, .021, r, r, .046, .017, coat, 24)
    for n in range(12):
        m.moved(0, 2.08, .024, yaw=30. * n).box(.76, 0, -.002, .079, .076, .014, m.blue)


def _bridge(m):
    # A real, folded sweep of glazing wraps the front out to both returns.
    surface = ((-3.329, .829), (-2.05, -.371), (.731, -.371), (3.326, .942),
               (3.326, 4.686), (2.865, 5.009), (-2.849, 5.009), (-3.329, 4.579))

    def shell(points, slot):
        m.loft([[(x * scale, 2.285 + (y - 2.285) * scale, z) for x, y in surface]
                for z, scale in points], slot, True)

    m.box(0, 2.406, 3.244, 7.146, 5.612, .247, m.hull, True, cut=.371, segments=3)
    shell(((3.268, .944), (3.63, 1.), (5.445, 1.), (5.796, 1.028)), m.hull)
    shell(((3.354, .971), (3.578, 1.031), (3.761, 1.012)), m.blue)
    shell(((5.324, 1.008), (5.607, 1.076), (5.86, 1.081)), m.darkport)
    shell(((5.837, 1.088), (5.934, 1.088), (6.016, 1.062)), m.hull)
    for j, (a, b) in enumerate(zip(surface, surface[1:] + surface[:1])):
        x, y = b[0] - a[0], b[1] - a[1]
        width = hypot(x, y)
        if width < 1.5:
            continue
        yaw = degrees(atan2(y, x))
        p = m.moved(.5 * (a[0] + b[0]), .5 * (a[1] + b[1]), 4.563, yaw)
        if j == 5:
            for s in (-1., 1.):
                screen(p.moved(s * 1.43, .007), 2.398, 1.279, m.darkport, 6, bars=2)
        else:
            screen(p.moved(y=.007), width - .368, 1.37, m.darkport, 10 + (j % 4),
                   lights=2 if j < 3 else 0, bars=0 if j == 0 else 1)
        p.box(0, -.112, .938, width - .168, .218, .139, m.blue)
        p.box(0, -.227, .926, width - .484, .076, .054, m.cyan)
        p.box(0, -.089, -.792, width - .171, .121, .123, m.darkport, cut=.047)
        for s in (-1, 1):
            u = p.moved(s * (.5 * width - .096), -.061)
            u.box(0, 0, .039, .143, .169, 1.788, m.blue, True, cut=.043)
            for z in (-.45, .463):
                u.box(0, -.028, z, .162, .197, .107, m.hull)
    # A slender bank of angular shock mounts holds the prow over the door.
    for x in (-1.907, -.118, .64):
        m.box(x, -.234, 3.505, .216, .798, .407, m.darkport, True, cut=.086)
        m.box(x, -.605, 3.486, .123, .124, .138, m.hull, cut=.04)


def _cabin(m):
    # Barrel-vaulted quarters carry the oculus; the exposed structure is
    # continuous all the way from the outside footing to the opposite cheek.
    p = m.moved(-1.537, .539, 5.993)
    shape = [(-1.741, 0.), (1.741, 0.)]
    shape.extend((1.741 * cos(i * pi / 16.), 1.861 + 1.419 * sin(i * pi / 16.))
                 for i in range(17))
    p.elevation().loft([[(x, z, d) for x, z in shape] for d in (-4.449, 0.)], m.darkport, True)
    p.box(0, 2.181, .112, 3.681, 4.513, .283, m.blue, True, cut=.142)
    for i in range(5):
        q = p.moved(y=.088 + i * 1.058)
        arch(q, 3.392, 1.86, 1.389, .196, .154, m.hull, solid=i in (0, 4), steps=18)
        for s in (-1, 1):
            q.box(1.794 * s, 0., .957, .196, .176, 1.849, m.hull, True, cut=.052)
    for j in range(6):
        angle = (.107 + .155 * j) * pi
        x, z = 1.79 * cos(angle), 1.862 + 1.451 * sin(angle)
        p.moved(x, 2.197, z, 90.).pitched(degrees(angle) - 90.).box(
            0, 0, 0, 4.561, .204, .124, m.blue, cut=.041)
    # A standard room chart is cropped by a true circular outer bezel.
    screen(p.moved(0, .004, 1.595), 2.084, 2.091, m.darkport, 4, lights=1, bars=0)
    lens = p.elevation(0, -.158, 1.595)
    lens.drum(0, .0, -.082, .029, .029, .188, m.darkport, 9)
    lens.ring(0, 0, .022, 1.514, 1.514, .523, .193, m.hull, 32, True)
    lens.ring(0, 0, .106, 1.251, 1.251, .216, .229, m.blue, 32)
    lens.ring(0, 0, .224, 1.149, 1.149, .047, .046, m.cyan, 32)
    lens.ring(0, 0, .144, 1.468, 1.468, .062, .094, m.darkport, 32)
    for j in range(12):
        r = lens.moved(yaw=30 * j + 15.)
        r.box(0., 1.391, .154, .124, .349, .232, m.darkport, cut=.057)
        r.drum(0., 1.371, .258, .046, .046, .112, m.bronze, 7)
    for angle in (0., 90.):
        lens.moved(yaw=angle).box(0., 0., .058, 2.104, .064, .138, m.darkport)
    lens.drum(0., 0., .163, .102, .102, .161, m.bronze, 10)
    for i in range(4):
        screen(p.moved(-1.731, .606 + 1.058 * i, 1.078, -90.), .684, 1.172,
               m.darkport, 4 + i, bars=0)
    screen(p.moved(0., 4.448, 1.322, 180.), 2.636, 1.544, m.hull, 8, bars=2)


def _beacon(m):
    deck = m.moved(1.702, 3.331, 5.993)
    deck.box(0, .063, .728, 2.862, 3.137, 1.505, m.hull, True, cut=.248, segments=3)
    for j, yaw in enumerate((0., 90., 180.)):
        p = deck.moved(yaw=yaw)
        p = p.moved(y=(-1.492, -1.428, -1.626)[j])
        p.box(0, 0, .744, 2.198, .117, .941, m.darkport, True, cut=.048)
        for k in range(6):
            p.moved(0, -.097, .386 + k * .14).pitched(-21.).box(0, 0, 0, 2.167, .19, .079, m.blue)
        p.box(0., -.069, 1.249, 1.033, .179, .107, m.darkport, cut=.04)
        p.box(0., -.146, 1.251, .872, .063, .061, m.warm)
    deck.box(0., .037, 1.473, 3.153, 3.39, .211, m.darkport, True, cut=.172)
    # Bowed signal dish, support feed and tripod.
    q = deck.moved(.012, -.063, 1.553)
    q.drum(0, 0, .066, 1.168, 1.168, .174, m.hull, 20, True)
    q.drum(0, 0, .371, .659, .659, .493, m.blue, 14, True)
    q.ring(0, 0, .517, .672, .672, .075, .083, m.cyan, 16)
    for sign in (-1, 1):
        q.box(sign * .548, 0, .92, .172, .254, 1.159, m.hull, True, cut=.061)
    q.beam((-.726, 0., 1.158), (.726, 0., 1.158), .251, m.bronze, solid=True, n=10)
    bowl = q.moved(0., 0., 1.159, yaw=17.).pitched(52.)
    bowl.drum(0., 0., .106, .319, .319, .408, m.darkport, 12, True)
    radii = (.195, .512, .874, 1.166, 1.357)
    rings = []
    for r, t in ([(r, .0) for r in radii] + [(r, .113) for r in reversed(radii)]):
        rings.append([(r * cos(a * tau / 22.), r * sin(a * tau / 22.), .26 + .31 * r * r + t)
                      for a in range(22)])
    for i, (a, b) in enumerate(zip(rings, rings[1:] + rings[:1])):
        bowl.band(a, b, m.blue if i == 4 else m.hull, solid=True)
    bowl.ring(0, 0, .894, 1.405, 1.405, .083, .114, m.darkport, 22)
    for j in range(3):
        r = bowl.moved(yaw=j * 120.)
        r.beam((0, 1.268, .791), (.0, .0, 1.549), .056, m.darkport, n=6)
    bowl.drum(0., 0., 1.57, .146, .146, .319, m.darkport, 10)
    bowl.drum(0., 0., 1.755, .081, .081, .139, m.cyan, 9)
    guard(m.moved(.307, .527, 6.009, 90.), .911, .903, m.blue)
    guard(m.moved(1.545, .078, 6.006), 2.463, .903, m.blue)
    guard(m.moved(3.165, 1.601, 6.003, 90.), 1.302, .903, m.blue)
    guard(m.moved(2.962, .521, 6.007, 65.), 1.019, .903, m.blue)
    for i in range(2):
        _capsule(m.moved(1.042 + i * .889, .967, 6.012), 1.11 - .227 * i, m.hull if i else m.blue)


def house(m):
    _door(m)
    _pilots(m)
    _bridge(m)
    _cabin(m)
    _beacon(m)
