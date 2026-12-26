"""The warm house. A hillside dyer's workroom, loggia and solar still."""
from math import cos, sin

from .foyer import FLOOR
from .joinery import arch, blade, flask, guard, screen, shade
from .orchard import rosette


def _jar(m, h, slip, *, planting=False):
    """Scored earthenware with an open well or a fitted heat lid."""
    m.lathe([(z * h, r * h) for z, r in (
        (-.008, .166), (.07, .169), (.29, .259), (.56, .301), (.71, .282),
        (.82, .207), (.87, .124), (.95, .124), (.98, .163)
    )], slip, 14)
    for z, r in ((.65, .308), (.964, .172)):
        m.ring(0, 0, z * h, r * h, r * h, .049 * h, .068 * h, m.bronze, 14)
    if planting:
        m.solid(0, 0, h * .45, .469 * h, .469 * h, .91 * h, cut=.105 * h)
        rosette(m.moved(z=.97 * h), .59 * h, 14, 17)
    else:
        m.drum(0, 0, .997 * h, .143 * h, .143 * h, .058 * h, m.timber, 12)
        m.drum(0, 0, 1.041 * h, .064 * h, .064 * h, .095 * h, m.bronze, 8)


def _lamp(m, length):
    """Pendant with a fluted copper hood. Parent is the hook on the joist."""
    p = m.moved(z=-length)
    p.drum(0, 0, .5 * length, .017, .017, length + .039, m.bronze, 6)
    p.drum(0, 0, -.035, .093, .093, .234, m.warm, 10)
    p.lathe(((-.063, .189), (.037, .178), (.088, .094), (.151, .064)), m.bronze, 12)
    p.drum(0, 0, -.151, .113, .113, .049, m.bronze, 9)
    for i in range(5):
        p.moved(yaw=i * 72.).beam((.101, 0, -.157), (.144, 0, .024), .018, m.bronze, n=5)


def _shop(m):
    # Three carved spans share stone shoes and deep bronze-tied posts.
    for x in (-3.341, -1.194, 1.194, 3.341):
        p = m.moved(x, -.027)
        p.box(0, .022, 1.472, .336, .51, 3.019, m.timber, True, cut=.077, segments=2)
        p.taper(0, 0, -.027, .514, .624, .116,
                ((0, 0.), (.262, .017), (.331, .063), (.504, .064)), m.sand, True)
        for z, w in ((.428, .403), (1.742, .396), (2.742, .504)):
            p.box(0, .006, z, w, .558, .112, m.bronze, cut=.059)
        for z in (.687, 1.417):
            p.elevation(0, -.241, z).drum(0, 0, .029, .075, .075, .101, m.bronze, 8)
    for i, x in enumerate((-2.268, 0., 2.268)):
        w = 2.133 if x == 0. else 1.87
        spring = 2.178 if i == 1 else 1.962
        p = m.moved(x, -.045)
        arch(p, w, spring, .61, .19, .487, m.sand, solid=True)
        arch(p.moved(y=-.25), w + .013, spring, .617, .079, .071, m.timber)
        arch(p.moved(y=-.284), w + .063, spring, .638, .024, .028, m.bronze)
        arch(p.moved(y=-.266), w + .173, spring, .741, .024, .073, m.warm)
        p.box(0, 0., 2.925, w + .245, .532, .283, m.sand, True, cut=.106)
        p.box(0, 0., 2.976, w + .242, .654, .081, m.timber)
        if not x:
            # A copper hook carries the family lamp on the central keystone.
            p.box(0, -.369, 2.892, .116, .572, .118, m.bronze, cut=.027)
            _lamp(p.moved(0, -.524, 2.878), .253)
            continue
        p.box(0, .047, .323, 1.972, .557, .683, m.plaster, True, cut=.096)
        p.box(0, .023, .656, 1.982, .68, .113, m.timber, True, cut=.078)
        p.elevation(0, -.225, .342).rim(0, 0, -.027, 1.446, .438, .048, .123, .062, m.bronze)
        p.box(0., -.261, .383, 1.205, .065, .172, m.sage, cut=.032)
        p.box(0., -.293, .377, .752, .038, .063, m.warm)
        for dx in (-.417, .417):
            p.box(dx, -.296, .35, .044, .072, .214, m.bronze)
        if x < 0.:
            _jar(p.moved(-.344, -.029, .71), .873, m.fabric, planting=True)
            _jar(p.moved(.211, -.126, .711), .634, m.sand)
            _jar(p.moved(.553, .007, .711), .381, m.wine)
        else:
            # Reels stored in the shadows behind a short woven window screen.
            for j in range(7):
                q = p.moved(.73 - .227 * j, .024, .708)
                height = 1.031 + .183 * cos(j * 1.114)
                q.drum(0, 0, .5 * height, .097, .097, height, (m.linen, m.wine, m.fabric)[j % 3], 10)
                for z in (.17, height - .14):
                    q.ring(0, 0, z, .104, .104, .017, .031, m.timber, 10)
            shade(p.moved(0, .127, 2.532), 1.87, .76, .119, m.wine, m.bronze, drop=.402)
            for j in range(6):
                p.box(-.775 + j * .31, -.623, 2.065, .114, .062, .127, m.linen)
    m.box(0., .112, 2.957, 6.987, .503, .274, m.timber, True)


def _studio(m):
    # Loom story on the wall and its reflection in a small woven floor runner.
    p = m.moved(-3.249, 2.08, 1.748, 90).elevation()
    p.box(0, 0, .034, 2.282, 1.232, .088, m.timber, True, cut=.067)
    p.box(0, 0, .08, 2.103, 1.03, .034, m.wine)
    for i in range(7):
        u = p.moved(-.871 + i * .29, 0, .103, 45.)
        u.box(0, 0, 0, .179, .179, .026, m.linen if i % 2 else m.fabric, cut=.027)
        u.box(0, 0, .016, .082, .082, .022, m.bronze)
    for side in (-1, 1):
        p.box(0, side * .372, .105, 1.933, .036, .04, m.linen)
        for j in range(5):
            p.box((j - 2.) * .413, side * .23, .104, .234, .057, .034, m.bronze)
    m.box(0, 2.384, .017, 1.634, 3.38, .023, m.wine, cut=.134)
    m.rim(0, 2.384, .023, 1.506, 3.237, .032, .106, .008, m.linen)
    for j in range(9):
        x = (j - 4.) * .149
        for y in (1.039, 3.726):
            m.moved(x, y, .025, 45.).box(0, 0, 0, .092, .092, .011, m.bronze)
    # A coffered ceiling picks up the timber cornice behind the loom.
    for i, y in enumerate((.657, 1.69, 2.729, 3.768, 4.811)):
        m.box(0, y, 2.902, 6.562, .198, .351, m.timber, True, cut=.039)
        for sign in (-1, 1):
            m.box(sign * 2.921, y, 2.746, .398, .234, .16, m.bronze, True, cut=.071)
        if i in (1, 3):
            for x in (-1.916, 1.916):
                _lamp(m.moved(x, y, 2.777), .338 if x < 0. else .416)
    for i in range(9):
        m.box((i - 4.) * .569, 2.696, 3.014, .084, 4.803, .221, m.timber)
    # The dyer has a little wheel-and-spindle jig and three pots of colour.
    desk = m.moved(2.75, 2.08, FLOOR, -90.)
    disk = desk.elevation(-.491, .061, 1.279)
    disk.drum(0, 0, .006, .058, .058, .199, m.bronze, 8)
    disk.ring(0, 0, .011, .302, .302, .036, .058, m.timber, 20)
    for j in range(4):
        disk.moved(yaw=j * 45.).box(0, 0, .009, .033, .554, .034, m.bronze)
    desk.box(-.491, .144, 1.143, .121, .095, .458, m.timber, True)
    desk.box(0., .268, 1.698, 1.832, .211, .073, m.timber, True)
    for j in range(7):
        q = desk.moved(-.641 + .217 * j, .251, 1.728)
        flask(q, .257 + .037 * (j % 3), (m.sand, m.fabric, m.wine)[j % 3], m.bronze)
    for j, h in enumerate((.366, .495, .264)):
        _jar(desk.moved(.353 + j * .206, .095 + .078 * (j % 2), .918), h, (m.linen, m.wine, m.fabric)[j])
    # Hanging samples on a rack, and deep shelves of folded cloth.
    rack = m.moved(-2.481, 4.594, FLOOR)
    for x in (-.549, .549):
        rack.box(x, 0, .92, .11, .125, 1.852, m.timber, True, cut=.041)
        rack.box(x, 0, .057, .141, .493, .129, m.bronze, True, cut=.042)
    rack.beam((-.644, 0, 1.813), (.641, 0, 1.813), .092, m.bronze, solid=True, n=7)
    for j in range(6):
        height = .783 + .144 * ((2 * j) % 5)
        rack.box(-.429 + .174 * j, -.004, 1.813 - .47 * height, .18, .251, height,
                 (m.linen, m.wine, m.fabric)[j % 3], True, cut=.084)
    shelf = m.moved(2.461, 4.761, FLOOR)
    shelf.box(0, 0, 1.058, 1.27, .55, 2.132, m.timber, True, cut=.045)
    for i in range(4):
        p = shelf.moved(0., -.234, .138 + i * .495)
        p.box(0., -.043, .196, 1.097, .14, .419, m.black)
        for j, cloth in enumerate((m.linen, m.fabric, m.wine)):
            p.box(-.044 + .034 * ((j + 2 * i) % 4), -.143, .066 + j * .116,
                  .845, .251, .116, cloth, cut=.046)


def _gallery(m):
    m.box(0., 2.384, 3.237, 7.25, 5.787, .216, m.timber, True, cut=.163)
    m.box(0., 2.61, 4.704, 6.774, 4.792, 2.846, m.plaster, True, cut=.182)
    for i, sign in enumerate((-1, 1)):
        for j in range(2):
            screen(m.moved(sign * 3.383, 1.584 + 1.983 * j, 4.705, sign * 90),
                   1.285, 1.433, m.bronze, 9 + j, bars=2)
        screen(m.moved(sign * 1.707, 4.999, 4.711, 180.), 2.139, 1.602, m.timber, 3 + 4 * i)
        for x in (2.944, 1.93, .754):
            blade(m.moved(x * sign, .289, 3.182), .817, .657, m.timber)
    # Clipped latches join the lintel to the transfer rail.
    m.box(0., -.417, 3.13, 6.961, .331, .204, m.bronze, cut=.052)
    for i in range(11):
        x = -3.183 + .637 * i
        m.box(x, -.551, 3.13, .192, .177, .235, m.sage, cut=.054)
        if i in (1, 4, 7):
            m.box(x + .315, -.584, 3.104, .396, .043, .037, m.warm)
    # An old timber bay stands proud of the plaster, between two grilles.
    q = m.moved(-1.553, -.309, 4.663)
    q.box(0, .344, -.041, 3.263, .693, 2.722, m.timber, True, cut=.116)
    screen(q, 2.659, 1.819, m.bronze, 12, lights=1, bars=3)
    q.box(0, -.088, .988, 3.298, .272, .115, m.bronze)
    for i in range(9):
        q.box(-1.178 + i * .294, -.178, .777, .062, .065, .388, m.timber)
    q.box(0, -.175, .609, 2.963, .087, .074, m.timber)
    # A pair of slim night shutters slide on a rail in front of the sill.
    for sign in (-1, 1):
        x = 1.205 * sign
        q.box(x, -.147, -.153, .404, .178, 1.519, m.sage, True, cut=.061)
        q.box(x, -.211, -.141, .298, .104, 1.437, m.black, cut=.036)
        for j in range(10):
            q.box(x, -.272, -.772 + .136 * j, .314, .086, .112, m.bronze)
        q.box(x - sign * .185, -.209, -.21, .037, .083, .986, m.warm)
    q.box(0, -.132, -.967, 3.084, .324, .136, m.sand, True, cut=.064)
    for i in range(10):
        q.box(-1.347 + i * .297, -.012, -1.171, .213, .093, .319, m.sand, cut=.035)
    # A trellised drying balcony above the main workbench.
    m.box(1.58, -.117, 3.337, 3.524, 1.097, .219, m.sand, True, cut=.093)
    guard(m.moved(1.584, -.559, 3.441), 3.214, .958, m.bronze)
    guard(m.moved(3.191, -.128, 3.441, 90.), .858, .958, m.bronze)
    for i in range(2):
        p = m.moved(.926 + i * 1.467, .218, 4.689)
        screen(p, 1.094, 1.593, m.timber, 11 - 3 * i, bars=1)
        arch(p.moved(y=-.088), 1.118, .748, .251, .094, .262, m.bronze, steps=10)
        for x in (-.606, .606):
            p.box(x, -.068, .064, .097, .229, 1.403, m.bronze)
    for j, (w, cloth) in enumerate(((1.612, m.wine), (1.52, m.linen))):
        p = m.moved(.827 + j * 1.568, .198, 5.887)
        shade(p, w, .905, .121, cloth, m.timber, drop=.312)
    for x in (3.34, .071, -3.329):
        m.box(x, .161, 4.687, .161, .277, 2.931, m.timber, True, cut=.073)
        for z in (3.823, 5.563):
            m.box(x, .114, z, .184, .305, .104, m.bronze)
    m.box(0, 2.479, 6.099, 7.129, 5.606, .268, m.sand, True, cut=.227)
    m.rim(0, 2.479, 6.011, 7.173, 5.634, .093, .256, .07, m.timber, 3)


def _drying(m):
    # The near edge of the sheet follows the real clothesline. Humidity
    # keeps the lower ends curled over the sill on the leeward side.
    for x in (.263, 3.147):
        m.drum(x, .486, 1.021, .055, .055, 2.078, m.timber, 9, True)
        m.drum(x, .486, 2.061, .083, .083, .112, m.bronze, 10)
        m.beam((x, .486, 1.973), (x, 1.994, 1.673), .062, m.bronze, n=6)

    def line(x):
        u = (x - .263) / 2.884
        return x, .488 + .183 * u * (1. - u), 1.991 - .686 * u * (1. - u)

    m.cable([line(.263 + 2.884 * i / 14.) for i in range(15)], .026, m.bronze, 6)
    for i, (x, w, height, colour) in enumerate((
        (.651, .491, .871, m.wine), (1.111, .338, .711, m.linen),
        (1.763, .882, 1.337, m.fabric), (2.614, .613, 1.066, m.linen)
    )):
        rings = []
        for t in (1., .89, .56, .19, 0.):
            run = []
            for side, depth in ((-1., -.024), (1., -.024), (1., .024), (-1., .024)):
                a, b, c = line(x + side * w * .5)
                run.append((a + t * (.032 + .074 * sin(i * 2.43)),
                            b + depth + .137 * sin(3.15 * t) + .071 * side * t,
                            c - t * height + .032))
            rings.append(run)
        m.loft(rings, colour)
        for sign in (-1, 1):
            a, b, c = line(x + sign * .36 * w)
            m.box(a, b, c, .056, .094, .144, m.timber, cut=.022)


def _roof(m):
    # Offset gable. Heavy slatted solar hoods run up both sides and close
    # on an insulated ridge. The shorter east pitch opens to the drying yard.
    p = m.moved(-1.54, .513, 6.195)
    gable = [(-1.767, 0), (1.767, 0), (1.767, 2.143), (.565, 3.818), (-1.767, 2.143)]
    p.elevation().loft([[(x, z, y) for x, z in gable] for y in (-4.482, 0.)], m.plaster, True)
    for x in (-1.701, 1.70):
        p.box(x, 2.243, 1.076, .226, 4.666, 2.251, m.timber, True, cut=.103)
    screen(p.moved(0, .003, 1.197), 2.381, 1.597, m.timber, 2, lights=2, bars=2)
    screen(p.moved(0, 4.481, 1.17, 180), 2.245, 1.308, m.timber, 7, bars=3)
    for j in range(2):
        screen(p.moved(-1.76, 1.153 + 2.166 * j, 1.177, -90.), 1.278, 1.256,
               m.timber, 7 + j, bars=1)
    p.box(0, -.126, .354, 3.564, .446, .171, m.sand, True, cut=.071)
    for j in range(5):
        p.box(-1.547 + .132 * j, -.048, 1.226, .068, .246, 1.638, m.timber, cut=.031)
    front = p.elevation(.365, .01, 2.756)
    front.drum(0, 0, .043, .421, .421, .124, m.bronze, 20)
    front.drum(0, 0, .119, .367, .367, .071, m.black, 20)
    front.ring(0, 0, .166, .296, .296, .053, .058, m.warm, 20)
    for j in range(5):
        a = (j - 2.) * .128
        front.box(0, a, .184, 2. * (.379 ** 2 - a * a) ** .5, .066, .092, m.timber)
    for side, tip in ((-1., -2.056), (1., 2.011)):
        peak = (.565, 3.818)
        z = 3.818 - (tip - .565) * 1.675 / (side * 1.767 - .565)
        for j in range(13):
            y = -.574 + .431 * j
            p.beam((tip, y, z), (peak[0], y, peak[1]), .17, m.bronze if j % 6 == 0 else m.timber,
                   n=6)
        # An actual overhang and roof face under the slender thermal ribs.
        a, b = sorted(((tip, z), peak))
        profile = [(a[0], a[1] - .121), (b[0], b[1] - .121), b, a]
        p.elevation().loft([[(x, h, y) for x, h in profile] for y in (-4.686, .654)], m.sage, True)
        p.box(tip, 2.027, z, .153, 5.361, .207, m.bronze, True)
    p.box(.565, 2.028, 3.808, .198, 5.493, .236, m.bronze, True, cut=.089)
    p.box(.565, 2.028, 3.861, .238, 5.294, .066, m.warm)
    # Rear still, terrace, and screened access to the line.
    m.box(1.769, 3.484, 7.128, 3.091, 3.167, 1.923, m.plaster, True, cut=.101)
    screen(m.moved(1.761, 1.902, 7.174), 2.156, 1.392, m.timber, 5, bars=2)
    screen(m.moved(3.311, 3.518, 7.136, 90.), 1.762, 1.174, m.timber, 3, bars=1)
    m.box(1.728, 3.475, 8.132, 3.351, 3.54, .198, m.timber, True, cut=.079)
    m.box(1.728, 3.475, 8.214, 3.42, 3.581, .098, m.sand, True, cut=.043)
    p = m.moved(1.864, 3.532, 8.243)
    p.lathe(((-.071, 1.127), (.144, 1.121), (.415, .966), (.733, .679),
             (.927, .402), (1.126, .254), (1.381, .225)), m.bronze, 20)
    p.solid(0, 0, .339, 1.69, 1.69, .771, cut=.41)
    for i, (r, z) in enumerate(((1.147, .153), (.991, .436), (.261, 1.157))):
        p.ring(0, 0, z, r, r, .081, .081, m.timber if i < 2 else m.warm, 20)
    p.drum(0, 0, 1.389, .317, .317, .126, m.sage, 12)
    p.cable(((.0, .0, .571), (.689, .0, .754), (1.191, 0, .754),
             (1.218, 0, .114), (1.216, -1.26, .016)), .109, m.bronze, 8)
    # Insulated spindle with an oval toroid on the apex. Pressure lines
    # follow a shared corner onto the first-floor extraction rail.
    p.drum(0., 0., 1.736, .099, .099, .683, m.timber, 10, True)
    p.drum(0., 0., 1.762, .141, .141, .316, m.warm, 10)
    p.drum(0., 0., 2.074, .186, .186, .158, m.bronze, 10)
    for angle in (13., 103.):
        arc = p.moved(0., 0., 1.756, yaw=angle).elevation()
        arc.ring(0, 0, 0, .612, .407, .062, .081, m.bronze, 20)
    for j in range(2):
        x = 3.446 + .141 * j
        m.cable(((3.08, 2.267 + .21 * j, 8.277), (x, 2.27 + .21 * j, 8.277),
                 (x, 2.23 + .21 * j, 7.847), (x, 2.23 + .21 * j, 6.368),
                 (x, 2.012, 6.145), (x, .354 + .191 * j, 6.136),
                 (x, .273 + .191 * j, 5.958), (x, .273 + .191 * j, 3.309),
                 (3.283, .273 + .191 * j, 3.2)), .108, m.bronze if j else m.sage, 8)
    for z in (3.762, 5.515):
        m.box(3.441, .391, z, .441, .469, .142, m.sage, True, cut=.049)
        m.box(3.624, .237, z, .105, .053, .068, m.warm)
    guard(m.moved(.012, -.162, 6.226), 6.593, .884, m.timber)
    guard(m.moved(3.308, .917, 6.227, 90.), 2.154, .884, m.timber)
    guard(m.moved(-3.281, .334, 6.229, -90.), .989, .884, m.timber)
    _drying(m.moved(z=6.229))


def house(m):
    _shop(m)
    _studio(m)
    _gallery(m)
    _roof(m)
