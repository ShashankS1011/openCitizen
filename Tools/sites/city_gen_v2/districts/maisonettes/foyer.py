"""A flush threshold, an occupied lounge and a resident's work counter."""
from .joinery import flask, sconce

FLOOR = .024
SEAT = .46


def _base(m, style, wall, floor, trim):
    # The entrance apron slopes into the common room from the street.
    # A 1:20 fall brings the lip within 4 mm of the pavement.
    m.box(0, 2.445, -.007, 7.02, 5.65, .062, floor, True, cut=.039)
    ramp = ((-.798, -.036), (-.38, -.036), (-.38, FLOOR), (-.798, .0031))
    m.section().loft([[(y, z, x) for y, z in ramp] for x in (-3.459, 3.459)], trim, True)
    m.box(0, 5.143, 1.531, 6.91, .232, 3.108, wall, True)
    m.box(0, 2.49, 3.124, 7.048, 5.602, .208, trim, True, cut=.167, segments=3)
    for side in (-1, 1):
        m.box(3.368 * side, 2.62, 1.522, .24, 5.13, 3.108, wall, True)
        m.box(3.196 * side, 2.65, .179, .133, 4.806, .35, trim, True)
        # A recessed light slot capped by the inside wall soffit.
        m.box(3.103 * side, 2.62, 2.868, .34, 4.984, .32, trim, True, cut=.053)
        m.box(2.934 * side, 2.62, 2.918, .057, 4.447, .046, m.warm)
        m.box(1.033 * side, .321, .023, .046, 1.358, .012, trim)
        # The adjacent sidestreet sees a service joint, a standpipe, and
        # a shallow louvred air return instead of a featureless end cap.
        p = m.moved(3.481 * side, 2.72, 1.453, 90 * side)
        p.box(0, -.034, 0, 4.678, .093, 2.467, trim, cut=.029)
        for i in range(3):
            p.box((i - 1) * 1.494, -.078, 0, 1.443, .059, 2.337, wall, cut=.025)
        p.drum(-1.49, -.128, .098, .058, .058, 2.96, m.graphite, 8, True)
        for z in (-1.10, .127, 1.042):
            p.box(-1.49, -.133, z, .17, .119, .085, trim)
        vent = p.moved(.751, -.099, -.394)
        vent.box(0, 0, 0, 1.143, .078, .741, m.black)
        for j in range(6):
            vent.box(0, -.049, (j - 2.5) * .104, 1.055, .055, .067, trim)
    rear = m.moved(0, 5.25, 1.548, 180.)
    for x in (-2.26, 0, 2.26):
        rear.box(x, -.024, 0, 2.154, .061, 2.626, trim)
        rear.box(x, -.062, .26, 2.053, .048, 2.027, wall)
        rear.box(x, -.064, -1., 1.706, .067, .264, m.graphite)
        for i in range(3):
            rear.box(x, -.101, -.908 - .083 * i, 1.579, .024, .031, trim)
    if style in ("repair", "port"):
        for side in (-1, 1):
            ledge = m.moved(.77 * side, .35, .022)
            ledge.box(0, 0, 0, .212, 1.351, .014, m.black)
            for i in range(12):
                ledge.box(0, -.615 + .112 * i, .007, .19, .036, .009, m.steel)
    else:
        m.rim(0, 2.407, .018, 5.787, 4.438, .064, .591, .011, trim, 6)


def _portal(m, style, wall, floor, trim, accent, light):
    """Sealed access to the apartments. The whole lower lobby is public."""
    p = m.moved(0, 5.027, FLOOR)
    p.box(0, -.012, 1.393, 2.676, .173, 2.822, trim, True, cut=.069)
    q = p.elevation(0, -.096, 1.321)
    q.box(0, 0, .017, 2.23, 2.625, .046, m.black, True, cut=.238, segments=4)
    q.rim(0, 0, .031, 2.314, 2.734, .141, .269, .104, accent, 4)
    q.rim(0, 0, .053, 2.274, 2.695, .021, .243, .095, light, 4)
    for side in (-1, 1):
        lip = q.moved(.473 * side, 0, .039)
        lip.box(0, 0, 0, .915, 2.341, .072, floor, True, cut=.087)
        lip.box(0, .073, .045, .791, 1.941, .058, wall, cut=.11, segments=2)
        lip.box(-side * .293, .198, .067, .084, 1.269, .062, trim, cut=.032)
        lip.box(-side * .294, .418, .1, .025, .583, .018, light)
        lip.box(0, -1.031, .045, .83, .184, .057, trim, cut=.051)
    # Entry plate and lift handle, not a public service or walk target.
    lock = p.elevation(1.498, -.019, 1.164)
    lock.box(0, 0, .029, .183, .461, .152, trim, True, cut=.052)
    lock.drum(0, .071, .118, .066, .066, .087, accent, 12)
    lock.box(0, -.093, .111, .109, .026, .02, light)
    if style != "port":
        for side in (-1, 1):
            sconce(p.moved(side * 1.759, 0, 1.98), light, trim, length=.663)


def _bench(p, style, trim, cushion, accent):
    """The seat plane is SEAT above the floor and is open to the right."""
    # Corner supports and a shallow toe kick. Let the low collision envelope
    # end at the real seat, not at the top of an arm or the back cushion.
    p.solid(0, .02, .5 * SEAT, 1.801, .63, SEAT, cut=.077)
    p.box(0, .023, .171, 1.572, .494, .338, trim, cut=.112, segments=2)
    p.box(0, .026, .316, 1.82, .676, .104, accent, cut=.136, segments=3)
    p.box(0, .377, .645, 1.818, .158, .697, trim, True, cut=.062)
    for sign in (-1, 1):
        p.box(.819 * sign, .021, .175, .136, .571, .363, trim, cut=.045)
        p.box(.859 * sign, .066, .468, .111, .58, .296, accent, True, cut=.047)
    p.taper(0, -.014, .352, 1.602, .572, .112,
            ((0., .027), (.029, 0.), (.077, 0.), (SEAT - .352, .031)), cushion, n=3)
    for i in (-1, 0, 1):
        back = p.moved(.52 * i, .239, .68)
        back.elevation().taper(0, 0, -.066, .506, .477, .077,
                              ((0., .013), (.101, 0.), (.144, .042)), cushion)
        if style in ("repair", "port"):
            back.box(.155, -.079, .04, .042, .02, .243, trim)
    table = p.moved(1.296, .043, 0.)
    table.drum(0, 0, .058, .209, .209, .132, trim, 12, True)
    table.drum(0, 0, .259, .065, .065, .393, accent, 10)
    table.drum(0, 0, .437, .277, .277, .059, trim, 16, True)
    flask(table.moved(-.068, .072, .465), .219, accent, trim)
    book = table.moved(.056, -.085, .466, -23.)
    book.box(0, 0, .016, .202, .154, .038, cushion, cut=.017)
    book.box(0, .006, .036, .178, .126, .012, p.linen)


def _station(p, trim, accent, worktop, glow):
    """Stand 55 cm off the drawer face. Keep the midline clear of pulls."""
    p.box(0, .231, .426, 1.998, .462, .864, trim, True, cut=.053)
    p.box(0, .176, .867, 2.093, .557, .103, worktop, True, cut=.068)
    p.box(0, .405, 1.482, 2.077, .174, 1.447, trim, True)
    p.box(0, .167, 1.045, .443, .418, .26, worktop, True, cut=.046)
    p.box(0, -.044, 1.054, .386, .023, .14, p.black, True, cut=.011)
    p.box(0, -.064, 1.06, .317, .029, .033, glow)
    for side in (-1, 1):
        p.box(.895 * side, .224, 1.575, .113, .356, 1.321, accent, True, cut=.033)
        for i in range(3):
            x, z = side * .521, .197 + .232 * i
            p.elevation(x, .004, z).plate(.819, .191, .031, worktop, cut=.042, n=1)
            p.box(x, -.041, z + .018, .334, .032, .041, accent)
    p.box(0, .175, 2.165, 2.117, .461, .158, accent, True, cut=.042)
    p.box(0, .051, 2.073, 1.574, .119, .051, glow)


def room(m, style):
    wall, floor, trim, accent, seat, light = {
        "garden": (m.hull, m.stone, m.wood, m.brass, m.fabric, m.warm),
        "repair": (m.slate, m.deck, m.graphite, m.orange, m.hide, m.amber),
        "hillside": (m.plaster, m.sand, m.timber, m.bronze, m.wine, m.warm),
        "port": (m.hull, m.deck, m.darkport, m.blue, m.indigo, m.cyan),
    }[style]
    _base(m, style, wall, floor, trim)
    _portal(m, style, wall, floor, trim, accent, light)
    _bench(m.moved(-2.60, 2.08, FLOOR, 90), style, trim, seat, accent)
    _station(m.moved(2.75, 2.08, FLOOR, -90), trim, accent, floor, light)
