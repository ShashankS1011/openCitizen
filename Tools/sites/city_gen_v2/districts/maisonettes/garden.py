"""Garden House. A private roof orchard inside a sweep of bronze sun sails."""
from math import cos, pi, sin

from . import orchard
from .foyer import FLOOR
from .joinery import arch, flask, guard, screen


def _open(m):
    # Warm glazed archivolts over a central entry with open side lights.
    q = m.moved(0, -.13)
    arch(q, 2.286, 1.656, 1.043, .226, .44, m.wood, solid=True, steps=21)
    arch(q.moved(y=-.233), 2.372, 1.656, 1.089, .083, .076, m.brass, steps=21)
    arch(q.moved(y=-.269), 2.414, 1.656, 1.109, .031, .022, m.warm, steps=21)
    for s in (-1, 1):
        col = q.moved(1.254 * s)
        col.box(0, 0, .814, .218, .444, 1.697, m.wood, True, cut=.039)
        col.box(0, -.234, .823, .086, .086, 1.682, m.brass)
        col.box(0, -.269, .835, .031, .044, 1.658, m.warm)
        col.box(0, 0, .181, .284, .494, .407, m.brass, True, cut=.067)
        p = m.moved(2.31 * s, .033, FLOOR)
        orchard.cove(p, 1.895, .897, .519, .525 if s > 0 else .646, 4, 13 + s)
        p.box(1.02 * s, .24, 1.511, .38, .62, 3.047, m.hull, True, cut=.118, segments=4)
        # A graduated set of light baffles screens the resting shelf from
        # the street without closing off either side of the arch.
        for i in range(5):
            v = p.moved((.794 - .19 * i) * s, .193, yaw=s * 29.)
            span = 2.60 - .234 * i
            v.box(0, 0, 3.064 - span * .5, .09, .301, span, m.wood, cut=.022)
            v.box(0, -.109, 3.094 - span, .097, .104, .14, m.brass, cut=.019)
    for x in (-2.43, 2.43):
        m.box(x, .187, 2.87, 2.22, .696, .317, m.hull, True, cut=.27, segments=4)
    m.box(0, -.079, 2.956, 4.39, .508, .145, m.wood, True, cut=.10)


def _room(m):
    # The inlaid orbit leads to a matched relief behind the reading seat.
    for x, y, radius, trim in ((0., 2.09, 1.51, m.wood), (0., 2.09, 1.454, m.brass),
                              (-.394, 2.09, .925, m.brass), (.592, 2.09, .695, m.wood)):
        m.ring(x, y, .024, radius, radius, .036, .012 if trim == m.wood else .016, trim, 34)
    m.drum(.428, 1.931, .023, .12, .12, .011, m.brass, 20)
    # Drop ceiling follows the long axis of the tea salon.
    ceiling = m.moved(0, 2.621, 3.019)
    ceiling.box(0, 0, .001, 5.54, 4.447, .122, m.hull, cut=.517, segments=6)
    ceiling.rim(0, 0, -.151, 4.94, 4.06, .076, .945, .119, m.brass, 6)
    ceiling.rim(0, 0, -.120, 4.838, 3.958, .067, .892, .082, m.warm, 6)
    for j in range(9):
        ceiling.box((j - 4) * .379, 0., -.086, .072, 3.294, .12, m.wood, cut=.034)
    for i, (x, y, r) in enumerate(((0, .3, .445), (-.41, -.11, .247), (.374, -.284, .153))):
        lid = ceiling.moved(x, y, -.35 - .052 * i)
        lid.drum(0, 0, .176, .023, .023, .405, m.brass, 8)
        lid.drum(0, 0, 0, r, r, .088, m.brass, 20)
        lid.drum(0, 0, -.048, r * .825, r * .825, .053, m.warm, 20)
    # The left reading alcove carries a relief made of interlocking orbits.
    p = m.moved(-3.25, 2.08, 1.748, 90).elevation()
    p.box(0, 0, .024, 2.362, 1.272, .072, m.wood, cut=.217, segments=4)
    p.box(0, 0, .054, 2.196, 1.138, .062, m.fabric, cut=.192, segments=4)
    for x, w, h in ((-.324, .566, .316), (.212, .641, .491), (.53, .302, .222)):
        p.ring(x, 0., .108, w, h, .028, .078, m.brass, 18)
    p.drum(-.498, .084, .118, .157, .157, .089, m.warm, 14)
    cabinet = m.moved(-2.47, 5.027, FLOOR)
    cabinet.box(0, -.187, 1.075, 1.142, .386, 2.172, m.wood, True, cut=.073)
    for i in range(2):
        for j in range(5):
            c = cabinet.elevation((i - .5) * .512, -.377, .294 + j * .394)
            c.plate(.47, .358, .04, m.hull, cut=.067, n=2)
            c.box(0, .036, .063, .182, .048, .059, m.brass, cut=.019)
    # Service at the florist's bench. A pair of cuttings on the lightbox,
    # three full flasks and some saplings occupy the watering station.
    table = m.moved(2.75, 2.08, FLOOR, -90)
    for j, x in enumerate((-.605, .525)):
        orchard.urn(table.moved(x, .105, .916), .422 if j == 0 else .512)
    table.box(0, .241, 1.679, 1.77, .252, .067, m.wood, True)
    for i in range(4):
        flask(table.moved(-.54 + i * .276, .184, 1.71),
              (.272, .323, .217, .356)[i], m.fabric if i % 2 else m.hull, m.brass)
    column = m.moved(2.567, 4.225, FLOOR)
    column.drum(0, 0, .352, .427, .427, .734, m.hull, 16, True)
    column.ring(0, 0, .563, .452, .452, .043, .087, m.brass, 16)
    orchard.urn(column.moved(z=.707), 1.473)


def _salon(m):
    m.taper(0., 2.334, 3.087, 7.324, 5.854, .796,
            ((-.031, .19), (.085, .041), (.256, 0.), (.351, .071)), m.hull, True, 5)
    m.rim(0, 2.334, 3.224, 7.344, 5.878, .078, .815, .049, m.brass, 5)
    m.rim(0, 2.334, 3.258, 7.333, 5.871, .051, .811, .045, m.warm, 5)
    # The lower pressure room looks over the trellis through a deep oriel.
    m.box(0, 2.655, 4.726, 6.588, 4.686, 2.724, m.hull, True, cut=.46, segments=5)
    m.box(1.343, .35, 4.73, 3.327, 1.219, 2.435, m.wood, True, cut=.419, segments=5)
    screen(m.moved(1.355, -.255, 4.76), 2.275, 1.77, m.brass, 14, lights=1)
    screen(m.moved(-1.582, .306, 4.759), 2.216, 1.796, m.wood, 5, bars=2)
    # Rolled pressure brow around the projecting breakfast room.
    bay = m.elevation(1.354, -.237, 4.759)
    bay.rim(0, 0, -.204, 2.921, 2.305, .153, .342, .463, m.hull, 6)
    bay.rim(0, 0, .215, 2.762, 2.143, .027, .266, .049, m.brass, 5)
    bay.rim(0, 0, .187, 2.653, 2.022, .042, .233, .081, m.warm, 5)
    for j in range(6):
        m.box(-.143 + j * .119, -.197, 4.731, .055, .258, 2.34, m.brass)
    guard(m.moved(-1.643, -.335, 3.424), 2.553, .899, m.brass)
    guard(m.moved(-2.919, .062, 3.424, -90), .801, .899, m.brass)
    guard(m.moved(-.366, .058, 3.424, 90), .796, .899, m.brass)
    for sign in (-1, 1):
        for j in range(2):
            screen(m.moved(sign * 3.289, 1.829 + j * 1.836, 4.802, 90 * sign),
                   1.464, 1.488, m.wood, 6 + j, bars=0)
        screen(m.moved(1.361 * sign, 4.996, 4.848, 180), 2.216, 1.414, m.brass, 11, bars=2)
    # The upper suite retreats on two sides to make a real garden terrace.
    m.box(0., 2.323, 6.095, 7.121, 5.67, .331, m.hull, True, cut=.656, segments=5)
    m.rim(0, 2.323, 6.052, 7.202, 5.725, .114, .68, .083, m.brass, 6)
    m.box(.356, 3.176, 7.473, 5.485, 3.688, 2.476, m.wood, True, cut=.316, segments=4)
    screen(m.moved(.362, 1.338, 7.454), 4.383, 1.881, m.brass, 1, bars=3)
    screen(m.moved(.362, 5.017, 7.45, 180.), 4.269, 1.566, m.hull, 8, bars=4)
    for x, sign in ((-2.385, -1.), (3.098, 1.)):
        screen(m.moved(x, 3.13, 7.387, 90 * sign), 2.351, 1.571, m.brass, 5, bars=2)
    for j in range(10):
        x = -2.085 + .181 * j
        m.moved(x, .875, 7.45, yaw=13.).box(0, 0, 0, .085, .586, 2.41, m.brass, cut=.039)
    m.box(-1.248, .93, 6.39, 1.942, 1.166, .143, m.hull, True, cut=.071)
    m.box(-1.248, .95, 8.547, 1.948, 1.211, .181, m.hull, True, cut=.076)
    # Angled upper sun shades are fastened to two perpendicular beams.
    for x in (.14, 2.522):
        m.box(x, .801, 8.56, .104, 1.47, .148, m.wood)
    for j in range(6):
        m.moved(1.36, .121 + .165 * j, 8.472).pitched(-18.).box(0, 0, 0, 2.748, .143, .084, m.brass)
    m.box(1.351, .112, 8.392, 2.525, .085, .082, m.warm, cut=.035)
    balcony = m.moved(0, 0, 6.253)
    orchard.cove(balcony.moved(-1.213, .229), 3.326, .884, .463, .558, 6, 6)
    guard(balcony.moved(.087, -.307), 5.604, .956, m.wood)
    for side in (-1, 1):
        guard(balcony.moved(side * 3.068, .584, yaw=side * 90), 1.54, .956, m.wood)
    guard(balcony.moved(-3.068, 3.032, yaw=-90.), 3.384, .956, m.wood)
    guard(balcony.moved(-2.496, 4.726, yaw=180.), 1.142, .956, m.wood)


def _orchard(m):
    m.box(0, 2.587, 8.745, 6.669, 4.884, .263, m.hull, True, cut=.614, segments=6)
    m.rim(0, 2.587, 8.669, 6.708, 4.927, .125, .633, .068, m.brass, 6)
    orchard.tree(m.moved(-1.155, 1.964, 8.875))
    for side in (-1, 1):
        guard(m.moved(.015, 2.59 + side * 2.172, 8.868), 5.503, .812, m.wood)
        guard(m.moved(side * 2.794, 2.566, 8.868, yaw=90.), 4.379, .812, m.wood)
    # A gang of continuous ribs rises, turns in over the roof and carries
    # the horizontal sun shields. The garden can grow past their open lip.
    for i in range(6):
        p = m.moved(1.649, .808 + .746 * i, 10.072)
        arch(p, 2.651, 0., 1.513, .107, .096, m.brass, solid=i in (0, 5), steps=19)
        for side in (-1, 1):
            p.box(side * 1.379, 0., -.627, .105, .103, 1.26, m.wood, True)
    for i in range(7):
        angle = (.104 + i * .091) * pi
        x = 1.649 + 1.353 * cos(angle)
        z = 10.072 + 1.55 * sin(angle)
        m.moved(x, 2.69, z, 90.).pitched(180. * angle / pi - 90.).box(
            0, 0, 0, 4.087, .307, .071, m.hull, True, cut=.031)
    m.box(.279, 2.66, 10.078, .174, 4.108, .122, m.wood, True)
    m.box(3.026, 2.66, 10.075, .185, 4.084, .135, m.wood, True)
    # A pair of loungers beneath the ribs. Leave a metre-wide return
    # behind the table to reach the pressure closet from the tree side.
    for y in (1.096, 2.868):
        p = m.moved(2.241, y, 8.875, -90. + (y - 2.) * 13.)
        p.box(0, 0, .191, .573, .533, .396, m.wood, True, cut=.144, segments=3)
        p.box(0, 0, .396, .748, .629, .137, m.fabric, True, cut=.138, segments=4)
        p.moved(0, .244, .61).pitched(-13.).box(0, 0, 0, .728, .157, .634, m.hull, True, cut=.069)
        for x in (-.348, .348):
            p.box(x, .049, .433, .086, .598, .376, m.brass, cut=.042)
    p = m.moved(2.038, 2.005, 8.873)
    p.drum(0, 0, .122, .119, .119, .29, m.brass, 10, True)
    p.drum(0, 0, .270, .312, .312, .076, m.wood, 16, True)
    for x in (-.157, .13):
        flask(p.moved(x, 0., .306), .283, m.hull, m.brass)
    # Staggered rear pressure closet sits under the outermost ribs.
    m.box(1.661, 4.147, 9.703, 1.938, 1.369, 1.714, m.hull, True, cut=.246, segments=4)
    screen(m.moved(1.651, 3.462, 9.801), 1.108, 1.214, m.wood, 8)


def house(m):
    _open(m)
    _room(m)
    _salon(m)
    _orchard(m)
