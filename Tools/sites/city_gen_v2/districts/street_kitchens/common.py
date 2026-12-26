"""The flush deck, physical service reach and shared body clearances.

The customer and vendor have the same clear hand path through each style.
Low return tables face left and leave an open knee pocket by the stool.
"""
from . import FLOOR, SEAT, SLOTS

# Measured top surfaces for stock, bowls and fittings.
TOP = .963
TABLE = .813


def _floor(m, deck, trim, light):
    m.box(0., 1.247, -.004, 4.332, 1.934, .048, deck, True, cut=.043)
    # Fall to within three millimetres of the surrounding walk.
    section = ((.002, -.029), (.28, -.029), (.28, FLOOR), (.002, .003))
    m.section().loft([[(y, z, x) for y, z in section] for x in (-2.121, 2.121)], trim, True)
    for x in (-2.053, 1.09, 1.949):
        m.box(x, 1.171, .013, .064, 1.762, .023, trim, cut=.028)
    # A recessed light marks the right-hand working entrance.
    m.box(1.523, .449, .012, .693, .143, .025, trim, cut=.037)
    m.box(1.529, .435, .019, .521, .031, .016, light)


def _stool(p, body, trim, seat, kind):
    p.drum(0, 0, .023, .239, .239, .063, trim, 15, True)
    if kind == "stem":
        p.lathe(((.05, .203), (.097, .112), (.149, .062), (.273, .053),
                 (.317, .096), (.365, .202)), body, 12)
        p.drum(0, 0, .201, .087, .087, .302, -1, 9, True)
        p.ring(0, 0, .125, .112, .112, .068, .048, trim, 14)
    elif kind == "tripod":
        for yaw in (0, 120, 240):
            q = p.moved(yaw=yaw)
            q.beam((0., .134, .052), (0., .177, .328), .073, body, solid=True, n=6)
        p.ring(0, 0, .192, .187, .187, .035, .057, trim, 12)
    elif kind == "reel":
        # A cable reel, its winding still on the core.
        p.lathe(((.05, .217), (.083, .217), (.084, .127), (.113, .166), (.243, .171),
                 (.279, .127), (.28, .222), (.309, .222)), body, 14)
        p.drum(0., 0., .18, .176, .176, .101, trim, 14, True)
    elif kind == "cask":
        p.lathe(((.05, .179), (.117, .211), (.19, .224), (.265, .211), (.319, .186)), body, 12)
        for z, r in ((.107, .211), (.273, .213)):
            p.ring(0., 0., z, r, r, .021, .027, trim, 12)
        p.drum(0., 0., .19, .18, .18, .26, -1, 9, True)
    else:
        p.box(0, 0, .189, .332, .357, .286, body, True, cut=.078)
        p.box(0, 0, .238, .352, .381, .069, trim, cut=.097)
    p.drum(0., 0., .337, .25, .25, .082, trim, 16, True)
    # Top checks cover a five-point seated footprint on both meshes.
    p.drum(0., 0., (SEAT + .349) * .5, .235, .235, SEAT - .349, -1, 14, True)
    p.lathe(((.353, .237), (.389, .267), (.435, .262), (SEAT, .221)), seat, 18)


def _worktop(m, body, trim, top, light, block, lid, table):
    m.box(-.034, .371, .456, 1.761, .534, .902, body, True, cut=.071)
    m.box(-.034, .37, .087, 1.782, .576, .148, trim, True, cut=.073)
    m.box(-.034, .37, .838, 1.814, .587, .122, trim, True, cut=.087)
    m.taper(-.034, .365, TOP, 1.859, .646, .094,
            ((-.107, .041), (-.081, 0.), (-.024, 0.), (.0, .013)), top, True)
    for x in (-.813, .738):
        m.box(x, .103, .467, .109, .121, .664, trim, True, cut=.037)
    # A recessed latch gives both capsule and visible hand traces the same
    # short contact under the overhang, even on the ribbed outer shells.
    m.box(-.17, .089, .70, .19, .141, .092, trim, True, cut=.026)
    m.box(-.17, .023, .70, .11, .024, .029, body)
    # Twin pickup and preparation lips. Leave x=[-.385,.045] clear of stock.
    q = m.moved(-.17, .361, TOP)
    q.box(0., .0, .042, .345, .481, .106, block, True, cut=.047)
    q.box(0., .0, .109, .411, .584, .081, lid, True, cut=.077)
    for sign in (-1., 1.):
        q.box(0., .287 * sign, .109, .219, .031, .029, light)
        q.box(.178 * sign, 0., .149, .051, .409, .036, block, cut=.022)
    # Cantilevered dining shelf. Keep all supports on the vendor side so
    # seated feet and knees can project under the low left end of the top.
    m.box(-.864, .998, TABLE - .046, .425, 1.014, .092, table, True, cut=.074)
    m.box(-.793, 1.351, .383, .212, .204, .752, trim, True, cut=.039)
    m.box(-.823, .955, .697, .21, .876, .09, trim, True, cut=.027)
    m.box(-1.008, 1.001, .773, .146, .779, .035, trim)


def fit(m, design):
    """Lay the shared deck, counter, side table and stool in a style's palette.

    A style can name other coats for single surfaces in ``coats(m)``. All
    contact planes stay identical, so hands, trays and routes fit every one.
    """
    body, trim, top, glow, seat = design.palette(m)
    coats = dict(deck=body, curb=trim, block=trim, lid=body, table=top, stool=body)
    if hasattr(design, "coats"):
        coats.update(design.coats(m))
    _floor(m, coats["deck"], coats["curb"], glow)
    _worktop(m, body, trim, top, glow, coats["block"], coats["lid"], coats["table"])
    x, y, z = SLOTS[1]["point"]
    _stool(m.moved(x, y, z), coats["stool"], trim, seat, design.STOOL)
