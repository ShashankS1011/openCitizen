"""Midnight noodles. A former steam cart with an upturned extractor hood."""
from math import cos, sin

from ...nightlane.metal import cubic
from . import FLOOR
from .common import TABLE, TOP
from .fittings import cup, dish, jug, pantry, pot, swag

STYLE = "noodle"
STOOL = "tripod"


def palette(m):
    return m.woodgrain, m.bronze, m.enamel, m.warm, m.wine


def _soup(m):
    # Glazed foot, flared porcelain lip and a dark meniscus.
    m.lathe(((-.003, .068), (.018, .069), (.044, .099), (.074, .119),
             (.121, .142), (.125, .132), (.091, .121)), m.enamel, 20)
    m.ring(0., 0., .098, .135, .135, .012, .014, m.wine, 20)
    m.drum(0., 0., .102, .129, .129, .016, m.bronze, 18)
    # A sliced egg, curling noodles and small onion rings.
    m.drum(-.055, .027, .113, .049, .039, .018, m.enamel, 10)
    m.drum(-.051, .027, .124, .025, .023, .009, m.orange, 9)
    for j in range(5):
        m.cable([(.024 + .012 * j + .022 * cos(i * .85 + j * .43),
                  -.068 + .014 * i, .112 + .004 * sin(i * 2.13 + j * .53)) for i in range(11)],
                .008, m.linen, 5)
    for i in range(6):
        m.ring(-.061 + i * .018, -.057 + .021 * sin(4.55 * i), .115,
               .013, .013, .006, .014, m.leaf, 8)
    for x in (.081, .104):
        m.beam((x, -.131, .121), (x - .056, .154, .147), .012, m.woodgrain, n=5)


def _service(m):
    # Counter for one. The hot bowl and tea rest on a small recessed tray.
    tray = m.moved(-.87, .951, TABLE, 86.)
    tray.box(0., 0., .005, .357, .346, .015, m.woodgrain, cut=.058, segments=2)
    _soup(tray.moved(z=.012))
    cup(m.moved(-.854, 1.258, TABLE, 129.), .071, m.wine, m.bronze)
    m.box(-.033, .103, .468, 1.448, .115, .654, m.wine, cut=.043)
    for j in range(16):
        x = -.704 + j * .089
        m.box(x, .052, .457, .041, .057, .584, m.woodgrain, cut=.019)
    m.box(-.041, .058, .457, 1.277, .067, .174, m.bronze, cut=.026)
    for x in (-.429, .346):
        m.box(x, .031, .457, .443, .043, .029, m.warm)
    relief = m.elevation(-.046, .032, .456)
    relief.drum(0, 0, .003, .161, .161, .032, m.wine, 14)
    relief.ring(0, 0, .017, .14, .14, .029, .017, m.bronze, 14)
    # A refill tap and catch basin in the small clear stretch of worktop.
    q = m.moved(.146, .314, TOP)
    q.drum(0., 0., .019, .063, .063, .053, m.bronze, 8)
    q.cable(((0., .0, .041), (0., 0., .253), (0., -.062, .302),
             (0., -.101, .302), (0., -.127, .269)), .03, m.steel, 7)
    q.drum(0., -.127, .248, .025, .025, .062, m.graphite, 9)
    q.drum(0., -.147, .017, .074, .078, .046, m.steel, 10)
    q.drum(0., -.147, .038, .057, .058, .012, m.graphite, 10)
    # An induction steamer. The lid hangs on the right side of its hinge.
    p = m.moved(.48, .356, TOP)
    p.drum(0., 0., .036, .259, .259, .084, m.graphite, 18, True)
    p.ring(0., 0., .081, .223, .223, .044, .046, m.honey, 18)
    p.lathe(((.068, .153), (.151, .212), (.296, .212), (.323, .229),
             (.335, .227), (.336, .201), (.276, .191)), m.steel, 20)
    p.drum(0, 0, .287, .194, .194, .027, m.bronze, 16)
    for x in (-.235, .235):
        p.box(x, 0., .262, .117, .253, .053, m.graphite, cut=.023)
    lid = p.moved(0., .213, .331).pitched(-57.)
    lid.drum(0., -.203, 0., .227, .227, .036, m.steel, 16)
    lid.drum(0., -.203, .041, .047, .047, .081, m.graphite, 9)
    p.beam((-.079, -.053, .294), (-.097, .219, .568), .018, m.bronze, n=7)
    # Stacked clean bowls and a group of chopsticks of slightly different lengths.
    q = m.moved(-.661, .225, TOP)
    for i in range(3):
        q.lathe(((.047 * i - .005, .064), (.047 * i + .081, .12),
                 (.047 * i + .124, .131), (.047 * i + .124, .121),
                 (.047 * i + .062, .09)), m.enamel, 13)
    q = m.moved(-.776, .519, TOP)
    q.drum(0, 0, .093, .078, .078, .201, m.wine, 10)
    q.ring(0, 0, .163, .083, .083, .015, .057, m.bronze, 10)
    for i in range(12):
        q.beam((.016 * sin(i), .013 * cos(i), .147),
               (.069 * sin(i * 3.93), .074 * cos(i * 5.796), .321 + .043 * sin(i)),
               .014, m.woodgrain, n=5)
    jug(m.moved(-.534, .551, TOP), .276, m.bronze, m.red, collar=m.linen)


def _kitchen(m):
    # Open service window between a copper boiler and the dry goods rack.
    m.box(0., 2.148, 1.333, 4.176, .122, 2.658, m.wine, True, cut=.046)
    pantry(m.moved(-.52, 2.022, FLOOR), 3.035, .359, .861,
           m.graphite, m.woodgrain, m.bronze, count=5)
    p = m.moved(-1.211, 2.02, .899)
    for x in (-.749, .749):
        p.box(x, 0, .791, .105, .403, 1.651, m.bronze, True, cut=.029)
    for j in range(3):
        p.box(0., .007, .419 + .489 * j, 1.491, .413, .058, m.woodgrain, True)
        p.box(0., -.089, .381 + .489 * j, 1.188, .095, .032, m.warm)
    for j in range(5):
        pot(p.moved(-.529 + .271 * j, -.068, .444), .122, .319 + .033 * (j % 2),
            m.enamel if j % 2 else m.wine, m.bronze, tie=m.woodgrain)
        jug(p.moved(-.544 + .271 * j, -.043, .932), .348 - .051 * sin(j * 3.41),
            (m.graphite, m.wine, m.red)[j % 3], m.bronze, collar=m.linen)
    for j in range(4):
        dish(p.moved(-.465 + .314 * j, -.044, .012), .145, m.enamel, stack=5 + j, n=10)
    # A burner, two saucepots and a set of turning ladles under extraction.
    p = m.moved(.315, 2.027, .882)
    p.box(0, 0, .027, 1.223, .395, .078, m.steel, True, cut=.029)
    for j, x in enumerate((-.394, .007, .408)):
        pot(p.moved(x, -.054, .062), .164, .279 + .072 * (j % 2), m.steel, m.graphite)
    p.box(.027, -.051, 1.147, 1.258, .15, .093, m.bronze)
    for j in range(6):
        x, z = -.443 + .191 * j, .666 + .089 * (j % 3)
        p.beam((x, -.142, z), (x, -.106, 1.155), .041, m.steel, n=6)
        q = p.elevation(x, -.137, z)
        if j % 3:
            q.drum(0., 0., 0., .082, .082, .083, m.steel, 9)
        else:
            q.box(0., -.061, 0., .122, .229, .044, m.bronze, cut=.021)
    p.box(0., -.023, 1.411, 1.387, .467, .348, m.graphite, True, cut=.129)
    p.box(0., -.162, 1.224, 1.046, .172, .066, m.warm)
    p = m.moved(1.546, 2.004, FLOOR)
    p.box(0., .012, 1.065, .977, .411, 2.156, m.steel, True, cut=.066)
    for i in range(2):
        x = -.229 + .462 * i
        p.box(x, -.154, 1.153, .351, .137, 1.802, m.graphite, cut=.04)
        p.box(x, -.163, 1.166, .281, .167, 1.189, m.bronze, cut=.074)
        p.box(x, -.247, 1.166, .04, .018, .889, m.honey)
        p.box(x, -.142, .447, .101, .222, .112, m.steel, cut=.034)
    # Make the back a working cooler casing with slotted grilles.
    for j in range(3):
        p = m.moved(-1.308 + j * 1.306, 2.211, 1.322, 180.)
        p.box(0., 0, 0., 1.206, .084, 2.429, m.woodgrain, cut=.031)
        p.box(0., -.037, -.382 + .71 * (j % 2), 1.089, .032, 1.151, m.graphite)
        for i in range(6):
            p.box(0., -.048, -.816 + .71 * (j % 2) + .174 * i, .93, .031, .104, m.bronze)


        # Round service ports and two wire runs on each compressor return.
        q = p.elevation(0., -.033, .705 - 1.417 * (j % 2))
        q.drum(0., 0., .008, .33, .33, .03, m.graphite, 16)
        q.ring(0., 0., .019, .343, .343, .034, .024, m.steel, 16)
        q.ring(0., 0., .023, .212, .212, .026, .014, m.bronze, 14)
        for x in (-.448, .441):
            q.box(x, 0., .021, .037, .733, .017, m.bronze)
            q.box(x, .021, .019, .079, .213, .032, m.steel)
        for angle in (14., 74., 134.):
            q.moved(yaw=angle).box(0., 0., .022, .572, .042, .017, m.bronze)
        q.drum(0., 0., .023, .069, .069, .021, m.honey, 9)
    # Bus lines between all three casings. Flush in the rear lighting bay.
    for i in range(4):
        x = (-1.94, -.637, .658, 1.93)[i]
        m.drum(x, 2.246, 1.326, .032, .032, 2.544, m.graphite, 7)
        for z in (.361, 1.028, 2.301):
            m.box(x, 2.228, z, .096, .097, .127, m.bronze, cut=.029)
    # Rush-hour towels drape over a little rail on the back-left side.
    p = m.moved(-2.094, 1.459, 1.145)
    p.beam((0., -.28, 0.), (0., .599, 0.), .061, m.woodgrain, n=7)
    for j in range(3):
        q = p.moved(.026, -.173 + j * .23, .021)
        q.box(0., 0., -.241, .132, .213, .511, m.linen if j == 0 else m.wine, cut=.039)
        for z in (-.423, -.369):
            q.box(0., 0., z, .157, .207, .034, m.bronze, cut=.027)


def _lantern(p, span, shade, glow):
    q = p.moved(z=-span)
    r = .174
    q.drum(0., 0., span * .5, .016, .016, span + .023, p.graphite, 6)
    q.lathe(((-.201, .093), (-.137, .159), (0., r), (.137, .159), (.201, .097)), glow, 14)
    for z, w in ((-.182, .125), (-.111, .168), (0., .18), (.111, .166), (.179, .125)):
        q.ring(0., 0., z, w, w, .023, .02, shade, 14)
    for z in (-.205, .205):
        q.drum(0., 0., z, .124, .124, .063, p.bronze, 10)
    q.drum(0., 0., -.285, .039, .039, .128, shade, 7)


def _roof(m):
    for sign in (-1., 1.):
        for y in (.211, 2.074):
            p = m.moved(sign * 2.087, y)
            p.box(0, 0, 1.503, .143, .172, 3.063, m.wine, True, cut=.061)
            for z, height in ((.142, .328), (1.227, .147), (2.707, .452)):
                p.box(0, 0, z, .209, .237, height, m.bronze, True, cut=.053)
            p.box(0., -.095, .594, .039, .041, .588, m.honey)
        m.beam((sign * 2.085, .211, 2.857), (sign * 2.085, 2.074, 2.857),
               .159, m.woodgrain, solid=True)
        m.beam((sign * 2.082, .256, 2.169), (sign * 2.082, 1.056, 2.85),
               .097, m.bronze, solid=True)
    # Continuous upturned eaves, a narrow underside light and roof battens.
    def strip(a, b, y, d, h, thickness, material, count=18, solid=False):
        def rib(x):
            z = h + .296 * (x / 2.166) ** 4
            return [(x, y + s * .5 * d, z + t * .5 * thickness)
                    for s, t in ((-1., -1.), (1., -1.), (1., 1.), (-1., 1.))]
        m.loft([rib(a + i * (b - a) / count) for i in range(count + 1)], material, solid)
    strip(-2.208, 2.208, 1.138, 2.13, 2.733, .243, m.wine, solid=True)
    strip(-2.235, 2.235, .131, .238, 2.711, .081, m.bronze)
    strip(-2.131, 2.131, .227, .117, 2.612, .061, m.honey)
    strip(-2.222, 2.222, 1.152, 2.024, 2.881, .136, m.woodgrain)
    for i in range(14):
        x = -2.107 + .324 * i
        z = 2.963 + .296 * (x / 2.166) ** 4
        m.box(x, 1.149, z, .083, 2.073, .091, m.bronze)
    # Staggered curtain panels stopping above head height.
    rail = swag(m, (-1.449, .14, 2.667), (1.337, .134, 2.657), .119, m.bronze)
    for i in range(6):
        x, y, z = rail((i + .5) / 6.)
        h = .311 + .096 * sin(i * 1.179)
        p = m.moved(x, y, z)
        p.box(0., 0., -.466 * h, .438, .056, h, m.wine if i != 4 else m.woodgrain, cut=.024)
        p.box(0., -.014, -.883 * h, .431, .059, .031, m.bronze)
        for j in (1, 2):
            p.box(-.183, -.028, -.064 * j, .042, .032, .048, m.linen)
    for sign in (-1, 1):
        _lantern(m.moved(1.764 * sign, .35, 2.866), .517 - .043 * sign, m.wine, m.honey)
        _lantern(m.moved(2.028 * sign, 1.429, 2.861), .611, m.woodgrain, m.warm)
    m.box(0., 1.171, 2.569, 2.844, .189, .161, m.bronze, True)
    m.box(0., 1.171, 2.488, 2.346, .135, .052, m.warm)


def _hood(m):
    # A sculpted bowl forms the real chimney termination. The three bends
    # rise from the open upper lip. They are luminous tubes, not particles.
    p = m.moved(-.645, 1.027, 2.919)
    p.drum(0., 0., .126, .481, .481, .307, m.graphite, 18, True)
    p.drum(0., 0., .127, .494, .494, .065, m.honey, 18)
    p.lathe(((.196, .34), (.307, .61), (.451, .796), (.655, .899),
             (.692, .901), (.689, .828), (.444, .612)), m.wine, 22)
    p.ring(0, 0, .656, .924, .924, .064, .068, m.honey, 22)
    p.ring(0, 0, .454, .809, .809, .067, .054, m.bronze, 22)
    p.drum(0, 0, .432, .699, .699, .363, -1, 14, True)
    for i in range(3):
        x = -.327 + .29 * i
        h = (.973, 1.048, .905)[i]
        arc = cubic((x, -.011, .426), (x + .137, -.163, .86),
                    (x - .164, -.23, .871), (x - .061, -.237, h), 10)
        tail = cubic(arc[-1], (x + .031, -.237, h + .176),
                     (x + .254, -.115, h + .111), (x + .055, -.018, h + .457), 9)
        p.cable([*arc, *tail[1:]], .069, m.warm if i == 1 else m.honey, 8)
    for x in (.461, .689):
        p.beam((x - .251, .044, .426), (x + .435, .248, 1.263), .081, m.woodgrain, n=7)
    # Grease catcher and service return to the pressure bank below.
    q = m.moved(1.202, 1.511, 2.971)
    q.box(0, 0, .214, 1.041, .923, .541, m.graphite, True, cut=.102)
    q.box(0, 0, .469, 1.061, .942, .137, m.steel, True, cut=.057)
    for j in range(7):
        q.box(0., -.33 + .112 * j, .528, .797, .046, .069, m.graphite)
    for i in range(2):
        q.cable(((-.22 + .33 * i, -.371, .265), (-.248 + .331 * i, -.917, .243),
                 (-.424 + .321 * i, -.972 - .13 * i, .151), (-1.51, -.726, .129)),
                .113, m.bronze, 8)


def build(m):
    _service(m)
    _kitchen(m)
    _roof(m)
    _hood(m)
