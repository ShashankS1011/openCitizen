"""The blocks themselves (see blocks_kit.py for what a block is and how each kind lies on the grid).

Each is a function named for the block, registered with @block(family, kind, ...). It builds in block space with the
outpost toolkit's solids, lays down the plain solids that are bumped into (cbox and friends), and notes any lamp
(note_light) or place for a person (note_spot) it brings with it.

The look. These are the buildings and the plant of a spacefaring people, and must read so at a glance: nothing
here is a shed, a brick or a smokestack. What makes them so:
  * forms are canted and clipped: walls lean in, every plate and frame has its corners cut at 45 degrees, and
    nothing ends in a plain square box where an eight-sided one will do;
  * skins are layered: armour plates stand proud of a darker body with seams between them, on a flared skirt,
    under a heavy head; buildings stand ribbed with buttress fins and their corners are faceted pylons;
  * things are lit from within themselves: strips of light in ribs and under canopies, status lamps by every
    door, signs that glow, plant that shows the glow of what it holds;
  * buildings are made to be shipped and set down: bays of one size, feet under their skirts, kit on their roofs;
  * the plant runs on energies, not smoke: containment spheres in coil rings, cryogenic capsules, radiator
    fins, plasma vents, cutting-beam rigs, sealed conveyor tubes.
"""

import math

from mathutils import Vector

from blocks_kit import H, M, T, block, note_walk
from outpost_kit import (ball, bar, box, cbox, chexa, cprism, cyl, grille, hexa, lerp, loft_solid, note_light, note_spot, pipe, placed, prism,
                         revolve, ring_frame, text)

HALF = M / 2
IN = -T / 2          # a wall's inside face
SK = 0.45            # the top of a wall's skirt
HD = 2.95            # the foot of its head


# ----------------------------------------------------------------------------------------------
# Shared pieces: the clipped plate, the strip of light, the eight-sided solid.
# ----------------------------------------------------------------------------------------------

def profile(points_ru, f0, f1, slot, kind="plate"):
    """An outline drawn in (R, U) and drawn out along F from f0 to f1."""
    prism([(f0, r, u) for r, u in points_ru], (f1 - f0, 0.0, 0.0), slot, kind=kind)


def clipped(f0, f1, u0, u1, cut):
    """A rectangle in (F, U) with its corners cut off at 45 degrees: eight points."""
    cut = min(cut, (f1 - f0) * 0.45, (u1 - u0) * 0.45)
    return [(f0 + cut, u0), (f1 - cut, u0), (f1, u0 + cut), (f1, u1 - cut), (f1 - cut, u1), (f0 + cut, u1), (f0, u1 - cut), (f0, u0 + cut)]


def plate(f0, f1, u0, u1, r, slot="k_wall", cut=0.14, proud=0.035, sink=0.02, kind="plate", lean=0.0):
    """An armour plate with clipped corners standing proud of the face R = r (toward +R). `lean` is how far the face
    falls back per metre of height (a canted wall's)."""
    outline = clipped(f0, f1, u0, u1, cut)
    loft_solid([[(f, r - lean * (u - u0) - sink, u) for f, u in outline], [(f, r - lean * (u - u0) + proud, u) for f, u in outline]], slot, kind=kind)


def deck_plate(f0, f1, r0, r1, u, slot="k_roof", cut=0.14, proud=0.03, kind="floor"):
    """The same lying flat: a plate on a deck or a roof."""
    cut = min(cut, (f1 - f0) * 0.45, (r1 - r0) * 0.45)
    outline = [(f0 + cut, r0), (f1 - cut, r0), (f1, r0 + cut), (f1, r1 - cut), (f1 - cut, r1), (f0 + cut, r1), (f0, r1 - cut), (f0, r0 + cut)]
    loft_solid([[(f, r, u - 0.02) for f, r in outline], [(f, r, u + proud) for f, r in outline]], slot, kind=kind)


def strip(p0, p1, width=0.05, slot="k_lamp", out=(0.0, 1.0, 0.0), proud=0.012):
    """A strip of light let into a surface: a dark channel with the glow in it. `out` is the way the surface faces."""
    bar(p0, p1, proud * 2.0, width + 0.03, "k_dark", kind="raw", up=_side(p0, p1, out))
    a, b = Vector(p0) + Vector(out) * proud, Vector(p1) + Vector(out) * proud
    bar(a, b, proud, width, slot, kind="raw", up=_side(p0, p1, out))


def _side(p0, p1, out):
    along = (Vector(p1) - Vector(p0)).normalized()
    return along.cross(Vector(out)).normalized()


def status(f, u, r, slot="k_sign", size=0.05):
    """A small status lamp on a face R = r."""
    box((f - size, r, u - size), (f + size, r + 0.02, u + size), "k_dark", kind="raw")
    box((f - size * 0.6, r + 0.02, u - size * 0.6), (f + size * 0.6, r + 0.032, u + size * 0.6), slot, kind="raw")


def octa(centre, radius, u0, u1, slot, kind="plate", radius1=None, n=8, phase=None):
    """An upright eight-sided solid (a pylon, a housing), tapering if radius1 is given."""
    phase = math.pi / n if phase is None else phase
    rings = []
    for u, rad in ((u0, radius), (u1, radius if radius1 is None else radius1)):
        rings.append([(centre[0] + rad * math.cos(phase + 2 * math.pi * i / n), centre[1] + rad * math.sin(phase + 2 * math.pi * i / n), u) for i in range(n)])
    loft_solid(rings, slot, kind=kind)


def octa_rings(centre, stations, slot, kind="plate", n=8, phase=None):
    """The same through several heights: stations are (u, radius). Slot may be a function of the span's number."""
    phase = math.pi / n if phase is None else phase
    rings = [[(centre[0] + rad * math.cos(phase + 2 * math.pi * i / n), centre[1] + rad * math.sin(phase + 2 * math.pi * i / n), u) for i in range(n)] for u, rad in stations]
    loft_solid(rings, slot if isinstance(slot, str) else (lambda s, i: slot(s)), kind=kind)


def foot(f, r, slot="k_frame"):
    """A levelling foot under a skirt."""
    octa((f, r), 0.16, -0.06, 0.02, "k_dark", kind="raw")
    cyl((f, r, 0.02), (f, r, 0.12), 0.07, "k_metal", n=8, kind="raw")


# ----------------------------------------------------------------------------------------------
# HAB: the prefabricated bay. Outposts, mining camps, the working end of any port: shipped flat, set down on
# its feet, ribbed against the weather of whatever world it is.
# ----------------------------------------------------------------------------------------------

def r_at(u):
    """How far out the canted body's face is at a height."""
    return lerp(0.27, 0.17, (u - SK) / (HD - SK))


LEAN = (0.27 - 0.17) / (HD - SK)


def lining(f0, f1, u0, u1, slot="k_inner", r=IN):
    """The inside of a wall, between f0..f1 and u0..u1: a lining panel with clipped corners standing off the wall's
    own face (which shows as a seam of shadow round it)."""
    if f1 - f0 < 0.3 or u1 - u0 < 0.3:
        return
    with placed((0.0, 0.0, 0.0), forward=(-1.0, 0.0, 0.0)):
        a, b, face = -f1 + 0.05, -f0 - 0.05, -r + 0.015
        if u1 - u0 < 2.0 or b - a < 1.1:
            plate(a, b, u0 + 0.05, u1 - 0.05, face, slot, cut=0.1, proud=0.03, sink=0.0, kind="trim")
            return
        # A tall one is in three: a low panel, a service channel at the height of a hand with a line of light in it,
        # and the panels above, seamed where they meet.
        rail = u0 + 0.92
        plate(a, b, u0 + 0.05, rail - 0.02, face, slot, cut=0.08, proud=0.03, sink=0.0, kind="trim")
        box((a + 0.06, face - 0.005, rail - 0.02), (b - 0.06, face + 0.012, rail + 0.12), "k_dark", kind="raw")
        box((a + 0.2, face + 0.012, rail + 0.035), (b - 0.2, face + 0.018, rail + 0.06), "k_lamp", kind="raw")
        for end in (a + 0.12, b - 0.2):
            box((end, face + 0.012, rail + 0.02), (end + 0.08, face + 0.03, rail + 0.08), "k_trim", kind="raw")
        if b - a > 2.4:
            middle = (a + b) / 2
            plate(a, middle - 0.02, rail + 0.12, u1 - 0.05, face, slot, cut=0.1, proud=0.03, sink=0.0, kind="trim")
            plate(middle + 0.02, b, rail + 0.12, u1 - 0.05, face, slot, cut=0.1, proud=0.03, sink=0.0, kind="trim")
        else:
            plate(a, b, rail + 0.12, u1 - 0.05, face, slot, cut=0.1, proud=0.03, sink=0.0, kind="trim")


def skirting(f0, f1, r=IN, lamp=False):
    """Along the foot of a wall's inside: a dark kick board; and along its head, if wanted, a cove of light."""
    box((f0, r - 0.05, 0.0), (f1, r - 0.012, 0.14), "k_wall2", kind="raw")
    if lamp and f1 - f0 > 1.0:
        box((f0 + 0.15, r - 0.07, H - 0.34), (f1 - 0.15, r - 0.012, H - 0.26), "k_trim", kind="raw")
        box((f0 + 0.2, r - 0.06, H - 0.262), (f1 - 0.2, r - 0.02, H - 0.25), "k_lamp", kind="raw")


def hab_skirt(f0, f1):
    profile([(IN, 0.0), (0.48, 0.0), (0.48, 0.16), (0.28, SK), (IN, SK)], f0, f1, "k_wall2")
    box((f0, IN - 0.015, 0.0), (f1, IN, SK), "k_dark", kind="raw")
    skirting(f0, f1)
    cbox((f0, IN, 0.0), (f1, 0.4, SK))


def hab_body(f0, f1, u0=SK, u1=HD):
    hexa([(f0, IN, u0), (f1, IN, u0), (f1, r_at(u0), u0), (f0, r_at(u0), u0),
          (f0, IN, u1), (f1, IN, u1), (f1, r_at(u1), u1), (f0, r_at(u1), u1)], "k_dark", kind="raw")
    box((f0, IN - 0.015, u0), (f1, IN, u1), "k_dark", kind="raw")
    lining(f0, f1, u0, u1)
    cbox((f0, IN, u0), (f1, 0.24, u1))


def hab_head(f0=-HALF, f1=HALF):
    profile([(IN, HD), (0.2, HD), (0.31, HD + 0.11), (0.31, H - 0.2), (0.13, H), (IN, H)], f0, f1, "k_trim")
    box((f0, IN - 0.015, HD), (f1, IN, H), "k_trim", kind="raw")
    skirting(f0, f1, lamp=True)
    cbox((f0, IN, HD), (f1, 0.3, H))


def hab_plates(f0, f1, u0=SK + 0.08, u1=HD - 0.42, split=None, slot="k_wall"):
    """Armour plates over a span of body: one, or two with a seam at `split`."""
    edges = [f0 + 0.06] + ([split] if split is not None else []) + [f1 - 0.06]
    for a, b in zip(edges, edges[1:]):
        if b - a > 0.3:
            plate(a + 0.03, b - 0.03, u0, u1, r_at(u0), slot, lean=LEAN)


def hab_band(f0, f1):
    """The band of the building's colour under the head."""
    u0, u1 = HD - 0.34, HD - 0.1
    hexa([(f0, r_at(u0) - 0.01, u0), (f1, r_at(u0) - 0.01, u0), (f1, r_at(u0) + 0.03, u0), (f0, r_at(u0) + 0.03, u0),
          (f0, r_at(u1) - 0.01, u1), (f1, r_at(u1) - 0.01, u1), (f1, r_at(u1) + 0.03, u1), (f0, r_at(u1) + 0.03, u1)], "k_accent", kind="trim")


def hab_plain(f0=-HALF, f1=HALF, split=0.0, band=True):
    hab_skirt(f0, f1)
    hab_body(f0, f1)
    hab_plates(f0, f1, split=split)
    if band:
        hab_band(f0 + 0.06, f1 - 0.06)


def portal(f0, f1, u1, cut=0.28, width=0.2, r0=IN - 0.04, r1=0.52, slot="k_frame", sill_u=0.0, kind="plate"):
    """A heavy frame round an opening, its upper corners clipped: the opening is f0..f1 wide and u1 high."""
    outer = [(f0 - width, r0, sill_u), (f0 - width, r0, u1 + width - cut), (f0 - width + cut, r0, u1 + width),
             (f1 + width - cut, r0, u1 + width), (f1 + width, r0, u1 + width - cut), (f1 + width, r0, sill_u)]
    inner = [(f0, r0, sill_u), (f0, r0, u1 - cut), (f0 + cut, r0, u1), (f1 - cut, r0, u1), (f1, r0, u1 - cut), (f1, r0, sill_u)]
    ring_frame(outer, inner, (0.0, r1 - r0, 0.0), slot, kind=kind, closed=False)
    cbox((f0 - width, r0, sill_u), (f0, r1, u1))
    cbox((f1, r0, sill_u), (f1 + width, r1, u1))
    cbox((f0 - width, r0, u1), (f1 + width, r1, u1 + width))


def port_frame(f0, f1, u0, u1, cut=0.24, width=0.13, r0=IN - 0.03, r1=0.36, slot="k_frame"):
    """The frame of a viewport: eight-sided, deep."""
    outer = [(f, r0, u) for f, u in clipped(f0 - width, f1 + width, u0 - width, u1 + width, cut + width * 0.5)]
    inner = [(f, r0, u) for f, u in clipped(f0, f1, u0, u1, cut)]
    ring_frame(outer, inner, (0.0, r1 - r0, 0.0), slot, kind="plate", closed=True)


def hab_side_bays(f0, f1, top):
    """Skirt, body and plates either side of an opening f0..f1, and the body over it up to the head."""
    for a, b in ((-HALF, f0), (f1, HALF)):
        if b - a > 0.05:
            hab_skirt(a, b)
            hab_body(a, b)
            if b - a > 0.55:
                hab_plates(a, b - 0.2 if a < 0 else b, split=None) if a < 0 else hab_plates(a + 0.2, b, split=None)
    if top < HD - 0.02:
        hab_body(f0, f1, top, HD)


@block("hab", "wall", tags=("solid",))
def hab_wall():
    """A plain bay: two armour plates on the canted body, a service hatch low in one."""
    hab_plain()
    hab_head()
    plate(0.5, 1.5, 0.7, 1.25, r_at(0.7) + 0.035, "k_wall2", cut=0.08, proud=0.025, lean=LEAN)
    for f in (0.62, 1.38):
        status(f, 1.13, r_at(1.13) + 0.06, "k_dark", size=0.025)
    foot(-1.2, 0.3)
    foot(1.2, 0.3)


@block("hab", "wall", tags=("solid", "tech"))
def hab_wall_tech():
    """A bay carrying its services outside: a cabinet, a conduit trunk up to the head, a gas bottle in its cradle."""
    hab_plain(split=-0.4)
    hab_head()
    r = r_at(1.4)
    box((0.2, r, 0.75), (1.1, r + 0.32, 2.15), "k_wall2", kind="plate")
    plate(0.27, 1.03, 0.85, 2.05, r + 0.32, "k_tank", cut=0.1, proud=0.02)
    status(0.42, 1.9, r + 0.34, "k_sign")
    status(0.58, 1.9, r + 0.34, "k_beacon", size=0.035)
    box((0.5, r + 0.34, 1.2), (0.9, r + 0.355, 1.55), "k_sign", kind="raw")
    box((0.55, r, 2.15), (0.75, r + 0.16, HD + 0.1), "k_frame", kind="trim")
    octa((-1.2, r_at(0.9) + 0.26), 0.2, 0.55, 2.0, "k_tank", kind="plate")
    octa((-1.2, r_at(0.9) + 0.26), 0.2, 2.0, 2.18, "k_tank", kind="raw", radius1=0.09)
    for u in (0.8, 1.7):
        box((-1.45, r_at(u), u), (-0.95, r_at(u) + 0.3, u + 0.07), "k_frame", kind="raw")
    pipe([(-1.2, r_at(2.2) + 0.26, 2.18), (-1.2, r_at(2.2) + 0.26, 2.4), (-1.2, r_at(2.4) + 0.05, 2.5)], 0.035, "k_metal", n=6, kind="raw")
    cbox((0.2, 0.2, 0.75), (1.1, r + 0.32, 2.15))
    foot(-1.2, 0.3)
    foot(1.2, 0.3)


@block("hab", "wall", tags=("solid", "vent"))
def hab_wall_vent():
    """A bay with an air handler: an eight-sided intake with its fan behind slats, and the exhaust slots above."""
    hab_plain(split=None, band=False)
    hab_head()
    r = r_at(1.5)
    port_frame(-0.75, 0.75, 0.85, 2.15, cut=0.42, width=0.16, r1=r + 0.2, slot="k_trim")
    box((-0.75, r - 0.1, 0.85), (0.75, r - 0.06, 2.15), "k_dark", kind="raw")
    for i in range(7):
        u = 0.97 + i * 0.17
        hexa([(-0.74, r - 0.04, u), (0.74, r - 0.04, u), (0.74, r + 0.12, u - 0.08), (-0.74, r + 0.12, u - 0.08),
              (-0.74, r - 0.04, u + 0.03), (0.74, r - 0.04, u + 0.03), (0.74, r + 0.12, u - 0.05), (-0.74, r + 0.12, u - 0.05)], "k_metal", kind="raw")
    for f in (-1.55, 1.25):
        for i in range(3):
            box((f, r_at(2.3) + 0.03, 2.2 + i * 0.13), (f + 0.3, r_at(2.3) + 0.055, 2.27 + i * 0.13), "k_dark", kind="raw")
    hab_band(-HALF + 0.06, -0.95)
    hab_band(0.95, HALF - 0.06)
    status(1.5, 1.0, r_at(1.0) + 0.04, "k_sign")
    foot(-1.2, 0.3)
    foot(1.2, 0.3)


def hab_port(lit):
    o = (-0.85, 0.85, 1.25, 2.15)
    hab_skirt(-HALF, HALF)
    for a, b in ((-HALF, o[0]), (o[1], HALF)):
        hab_body(a, b)
    hab_body(o[0], o[1], SK, o[2])
    hab_body(o[0], o[1], o[3], HD)
    hab_plates(-HALF, -1.05)
    hab_plates(1.05, HALF)
    plate(-0.92, 0.92, SK + 0.08, 1.0, r_at(SK + 0.08), "k_wall", lean=LEAN)
    hab_band(-HALF + 0.06, HALF - 0.06)
    hab_head()
    port_frame(*o)
    box((o[0], 0.02, o[2]), (o[1], 0.045, o[3]), "glass", kind="raw")
    if lit:
        box((o[0], IN - 0.01, o[2]), (o[1], IN + 0.02, o[3]), "k_window", kind="raw")
    cbox((o[0], 0.0, o[2]), (o[1], 0.05, o[3]))
    # The blast shutter, run up clear of the glass, on its rails.
    plate(-0.95, 0.95, 2.22, 2.5, 0.37, "k_wall2", cut=0.08, proud=0.03)
    for f in (-1.02, 1.02):
        box((f - 0.03, 0.3, 1.2), (f + 0.03, 0.4, 2.55), "k_frame", kind="raw")
    foot(-1.2, 0.3)
    foot(1.2, 0.3)


@block("hab", "wall", tags=("window",))
def hab_wall_port():
    """A bay with a viewport, its blast shutter run up: a lit room behind."""
    hab_port(True)


@block("hab", "wall", tags=("window", "open"))
def hab_wall_port_open():
    """The same, seen through: for rooms that are gone into."""
    hab_port(False)


def hab_doorway(shut):
    o = (-0.7, 0.7, 2.4)
    hab_side_bays(o[0] - 0.2, o[1] + 0.2, o[2] + 0.2)
    hab_band(-HALF + 0.06, o[0] - 0.3)
    hab_band(o[1] + 0.3, HALF - 0.06)
    hab_head()
    portal(o[0], o[1], o[2])
    # The threshold plate with its chevrons, the lamp bar over the door, the lock panel beside it.
    box((o[0] - 0.1, IN - 0.04, -0.01), (o[1] + 0.1, 0.95, 0.03), "k_metal", kind="trim")
    for i in range(4):
        f = o[0] + 0.1 + i * 0.33
        hexa([(f, 0.55, 0.03), (f + 0.14, 0.55, 0.03), (f + 0.3, 0.9, 0.03), (f + 0.16, 0.9, 0.03),
              (f, 0.55, 0.034), (f + 0.14, 0.55, 0.034), (f + 0.3, 0.9, 0.034), (f + 0.16, 0.9, 0.034)], "k_hazard", kind="raw")
    strip((o[0] + 0.3, 0.52, o[2] + 0.1), (o[1] - 0.3, 0.52, o[2] + 0.1), width=0.06, slot="k_beacon" if shut else "k_lamp")
    box((o[1] + 0.26, 0.26, 1.15), (o[1] + 0.52, 0.34, 1.6), "k_trim", kind="trim")
    box((o[1] + 0.3, 0.34, 1.32), (o[1] + 0.48, 0.352, 1.55), "k_sign", kind="raw")
    status(o[1] + 0.39, 1.23, 0.34, "k_beacon" if shut else "k_sign", size=0.03)
    note_light("door_lamp", (0.0, 0.9, o[2]), colour=(1.0, 0.3, 0.2) if shut else (0.85, 0.95, 1.0), lumens=6000 if shut else 11000, radius=8.0)
    if shut:
        # Two leaves met on a slanting seam, a slit of glass in each.
        hexa([(o[0], 0.08, 0.0), (0.12, 0.08, 0.0), (0.12, 0.16, 0.0), (o[0], 0.16, 0.0),
              (o[0], 0.08, o[2]), (-0.12, 0.08, o[2]), (-0.12, 0.16, o[2]), (o[0], 0.16, o[2])], "k_accent", kind="trim")
        hexa([(0.12, 0.08, 0.0), (o[1], 0.08, 0.0), (o[1], 0.16, 0.0), (0.12, 0.16, 0.0),
              (-0.12, 0.08, o[2]), (o[1], 0.08, o[2]), (o[1], 0.16, o[2]), (-0.12, 0.16, o[2])], "k_wall2", kind="trim")
        box((-0.5, 0.16, 1.5), (-0.2, 0.17, 1.62), "glass", kind="raw")
        box((0.25, 0.16, 1.5), (0.55, 0.17, 1.62), "glass", kind="raw")
        cbox((o[0], 0.08, 0.0), (o[1], 0.16, o[2]))
    else:
        # The leaves drawn back into the wall: an edge of each shows in the frame.
        for f0, f1 in ((o[0], o[0] + 0.1), (o[1] - 0.1, o[1])):
            box((f0, 0.08, 0.02), (f1, 0.16, o[2] - 0.28), "k_accent", kind="trim")
    foot(-1.5, 0.3)
    foot(1.5, 0.3)


@block("hab", "wall", tags=("door",))
def hab_wall_door():
    """A pressure door standing open in its portal: lamp bar, lock panel, chevrons on the threshold."""
    hab_doorway(False)


@block("hab", "wall", tags=("door", "shut"))
def hab_wall_door_shut():
    """The same, shut and showing red: for buildings that are not gone into."""
    hab_doorway(True)


@block("hab", "wall", tags=("shopfront",))
def hab_wall_front():
    """An open front the width of the bay under a lit sign: a shop, a bar, a counter on to the street."""
    o = (-1.55, 1.55, 2.5)
    hab_skirt(-HALF, o[0] - 0.2)
    hab_skirt(o[1] + 0.2, HALF)
    hab_body(-HALF, o[0] - 0.2)
    hab_body(o[1] + 0.2, HALF)
    hab_body(o[0] - 0.2, o[1] + 0.2, o[2] + 0.2, HD)
    hab_head()
    portal(o[0], o[1], o[2], cut=0.36, width=0.22)
    # The sign over it: a dark board canted out, its face alight.
    hexa([(-1.5, 0.3, 2.86), (1.5, 0.3, 2.86), (1.5, 0.62, 2.8), (-1.5, 0.62, 2.8),
          (-1.5, 0.3, 3.5), (1.5, 0.3, 3.5), (1.5, 0.5, 3.5), (-1.5, 0.5, 3.5)], "k_trim", kind="plate")
    hexa([(-1.4, 0.62, 2.88), (1.4, 0.62, 2.88), (1.4, 0.635, 2.88), (-1.4, 0.635, 2.88),
          (-1.4, 0.52, 3.42), (1.4, 0.52, 3.42), (1.4, 0.535, 3.42), (-1.4, 0.535, 3.42)], "k_dark", kind="raw")
    # Flush lenses on the inclined face, with a strip of light either side.
    text("OPEN", (0., 0.62, 2.961), (1., 0., 0.), (0., -.10, .54), .055,
         "k_sign", depth=.008, sink=.004)
    for f in (-.992, .992):
        strip((f-.255, .595, 3.15), (f+.255, .595, 3.15), width=.026, slot="k_sign")
    box((o[0] - 0.05, IN - 0.04, -0.01), (o[1] + 0.05, 0.6, 0.03), "k_metal", kind="trim")
    strip((o[0] + 0.45, 0.2, o[2] - 0.005), (o[1] - 0.45, 0.2, o[2] - 0.005), width=0.08, out=(0.0, 0.0, -1.0))
    note_light("sign", (0.0, 1.0, 2.7), colour=(0.6, 0.95, 1.0), lumens=10000, radius=9.0)
    cbox((-1.5, 0.3, 2.8), (1.5, 0.62, 3.5))


@block("hab", "wall", tags=("garage",))
def hab_wall_bay():
    """A vehicle bay: a segmented door run up into its housing, warning lamps at the corners, chevrons on the jambs."""
    o = (-1.7, 1.7, 2.95)
    hab_skirt(-HALF, o[0] - 0.12)
    hab_skirt(o[1] + 0.12, HALF)
    hab_body(-HALF, o[0] - 0.12)
    hab_body(o[1] + 0.12, HALF)
    hab_head()
    portal(o[0], o[1], o[2], cut=0.4, width=0.16, r1=0.56)
    for i in range(3):
        box((o[0] + 0.38, 0.1, 2.5 + i * 0.15), (o[1] - 0.38, 0.17, 2.63 + i * 0.15), "k_accent", kind="trim")
    for f in (o[0] - 0.08, o[1] + 0.08):
        for i in range(4):
            box((f - 0.075, 0.56, 0.25 + i * 0.36), (f + 0.075, 0.572, 0.43 + i * 0.36), "k_hazard", kind="raw")
        octa((f, 0.5), 0.07, 3.05, 3.2, "k_beacon", kind="raw")
    box((o[0], IN - 0.04, -0.01), (o[1], 0.6, 0.025), "k_metal", kind="trim")
    note_light("bay_lamp", (0.0, 1.0, 3.0), colour=(1.0, 0.6, 0.3), lumens=9000, radius=9.0)


@block("hab", "post", tags=("post",))
def hab_rib():
    """The buttress fin at every grid node of a hab wall: it covers where two bays meet, and carries a strip of light."""
    profile([(IN - 0.02, 0.0), (0.74, 0.0), (0.74, 0.2), (0.43, 1.1), (0.36, 2.86), (0.47, 3.2), (0.47, H), (IN - 0.02, H)], -0.12, 0.12, "k_frame")
    hexa([(-0.03, 0.42, 1.3), (0.03, 0.42, 1.3), (0.03, 0.44, 1.3), (-0.03, 0.44, 1.3),
          (-0.03, 0.368, 2.7), (0.03, 0.368, 2.7), (0.03, 0.388, 2.7), (-0.03, 0.388, 2.7)], "k_lamp", kind="raw")
    octa((0.0, 0.6), 0.2, -0.06, 0.03, "k_dark", kind="raw")
    cbox((-0.12, IN, 0.0), (0.12, 0.45, H))


@block("hab", "corner", tags=("wall_corner",))
def hab_corner():
    """A faceted pylon at a building's corner, on its own foot."""
    octa_rings((0.0, 0.0), [(0.0, 0.78), (0.2, 0.78), (1.0, 0.56), (2.9, 0.5), (3.2, 0.6), (H, 0.6)], "k_frame")
    octa((0.0, 0.0), 0.95, -0.06, 0.04, "k_dark", kind="raw")
    a = math.radians(45.0)
    for u0, u1 in ((1.3, 2.7),):
        hexa([(0.53 * math.cos(a) - 0.03, 0.53 * math.sin(a) + 0.03, u0), (0.53 * math.cos(a) + 0.03, 0.53 * math.sin(a) - 0.03, u0),
              (0.55 * math.cos(a) + 0.03, 0.55 * math.sin(a) - 0.03, u0), (0.55 * math.cos(a) - 0.03, 0.55 * math.sin(a) + 0.03, u0),
              (0.48 * math.cos(a) - 0.03, 0.48 * math.sin(a) + 0.03, u1), (0.48 * math.cos(a) + 0.03, 0.48 * math.sin(a) - 0.03, u1),
              (0.5 * math.cos(a) + 0.03, 0.5 * math.sin(a) - 0.03, u1), (0.5 * math.cos(a) - 0.03, 0.5 * math.sin(a) + 0.03, u1)], "k_lamp", kind="raw")
    cprism([(0.55 * math.cos(math.radians(22.5 + 45 * i)), 0.55 * math.sin(math.radians(22.5 + 45 * i)), 0.0) for i in range(8)], (0, 0, H))


@block("hab", "tile", tags=("roof",))
def hab_roof():
    """A bay of roof deck: four clipped plates on a dark deck, tie-down rails between them."""
    box((-HALF, -HALF, 0.0), (HALF, HALF, 0.2), "k_dark", kind="raw", faces={"-u": "k_inner"})
    for i in range(2):
        for j in range(2):
            deck_plate(-HALF + i * 2 + 0.07, -HALF + i * 2 + 1.93, -HALF + j * 2 + 0.07, -HALF + j * 2 + 1.93, 0.2)
    box((-HALF, -0.03, 0.2), (HALF, 0.03, 0.26), "k_frame", kind="raw")
    cbox((-HALF, -HALF, 0.0), (HALF, HALF, 0.23))


@block("hab", "edge", tags=("roof_edge",))
def hab_cap():
    """The roof's edge: an armoured lid sloping back from the wall's head, marker lamps along its lip."""
    profile([(IN, 0.0), (0.34, 0.0), (0.34, 0.14), (-0.3, 0.66), (-0.62, 0.66), (-0.62, 0.2), (IN, 0.2)], -HALF, HALF, "k_wall2")
    plate_pts = [(-HALF + 0.12, 0.2, 0.26), (HALF - 0.12, 0.2, 0.26), (HALF - 0.12, -0.2, 0.585), (-HALF + 0.12, -0.2, 0.585)]
    n = Vector((0.0, 0.63, 0.776))
    hexa([Vector(p) - n * 0.01 for p in plate_pts] + [Vector(p) + n * 0.03 for p in plate_pts], "k_wall", kind="trim")
    for f in (-1.0, 1.0):
        box((f - 0.12, 0.34, 0.03), (f + 0.12, 0.352, 0.1), "k_lamp", kind="raw")
    cbox((-HALF, -0.62, 0.0), (HALF, 0.34, 0.66))


@block("hab", "corner", tags=("roof_corner",))
def hab_cap_corner():
    """Where two lids meet: a low turret, a beacon on it."""
    octa_rings((0.0, 0.0), [(0.0, 0.62), (0.16, 0.62), (0.7, 0.4), (0.78, 0.4)], "k_frame")
    octa((0.0, 0.0), 0.1, 0.78, 0.92, "k_beacon", kind="raw")
    cprism([(0.6 * math.cos(math.radians(22.5 + 45 * i)), 0.6 * math.sin(math.radians(22.5 + 45 * i)), 0.0) for i in range(8)], (0, 0, 0.78))


@block("hab", "edge", tags=("awning",))
def hab_canopy():
    """A visor over a door or a shop front: a wedge of roof on two raking arms, lit underneath."""
    out = 2.3
    profile([(0.3, 3.05), (out - 0.35, 3.05), (out, 2.82), (out, 2.74), (out - 0.4, 2.9), (0.3, 2.9)], -HALF + 0.05, HALF - 0.05, "k_wall2")
    deck_plate(-HALF + 0.25, HALF - 0.25, 0.45, out - 0.5, 3.05, slot="k_wall", cut=0.2)
    box((-HALF + 0.5, 0.6, 2.885), (HALF - 0.5, out - 0.6, 2.9), "k_panel", kind="raw")
    for f in (-1.75, 1.75):
        hexa([(f - 0.05, 0.3, 2.2), (f + 0.05, 0.3, 2.2), (f + 0.05, 0.3, 2.45), (f - 0.05, 0.3, 2.45),
              (f - 0.05, out - 0.5, 2.82), (f + 0.05, out - 0.5, 2.82), (f + 0.05, out - 0.5, 2.92), (f - 0.05, out - 0.5, 2.92)], "k_frame", kind="trim")
    note_light("canopy", (0.0, 1.3, 2.7), lumens=14000, radius=10.0)
    cbox((-HALF, 0.3, 2.9), (HALF, out, 3.05))


# ----------------------------------------------------------------------------------------------
# PLAZA: the port's own architecture. Trading houses, customs halls, company offices: smooth, tall-windowed,
# edged in light.
# ----------------------------------------------------------------------------------------------

def plaza_base(f0, f1):
    """A dark plinth with a line of light along its top."""
    profile([(IN, 0.0), (0.2, 0.0), (0.2, 0.42), (0.14, 0.5), (IN, 0.5)], f0, f1, "k_wall2")
    box((f0, IN - 0.015, 0.0), (f1, IN, 0.5), "k_dark", kind="raw")
    skirting(f0, f1)
    strip((f0 + 0.06, 0.2, 0.33), (f1 - 0.06, 0.2, 0.33), width=0.035, slot="k_sign")
    cbox((f0, IN, 0.0), (f1, 0.2, 0.5))


def plaza_body(f0, f1, u0=0.5, u1=3.1):
    box((f0, IN, u0), (f1, 0.1, u1), "k_wall", kind="plate", faces={"-r": "k_dark"})
    lining(f0, f1, u0, u1)
    cbox((f0, IN, u0), (f1, 0.1, u1))


def plaza_head(f0=-HALF, f1=HALF):
    """A deep fascia, its lower edge cut back."""
    profile([(IN, 3.1), (0.1, 3.1), (0.3, 3.3), (0.3, H), (IN, H)], f0, f1, "k_trim")
    box((f0, IN - 0.015, 3.1), (f1, IN, H), "k_trim", kind="raw")
    skirting(f0, f1, lamp=True)
    cbox((f0, IN, 3.1), (f1, 0.3, H))


def seam(f, u0=0.5, u1=3.1, r=0.1):
    box((f - 0.012, r - 0.003, u0), (f + 0.012, r + 0.004, u1), "k_dark", kind="raw")


@block("plaza", "wall", tags=("solid",))
def plaza_wall():
    """A smooth panelled bay: three panels with their corners clipped, a seam of shadow between."""
    plaza_base(-HALF, HALF)
    plaza_body(-HALF, HALF)
    plaza_head()
    for a, b in ((-1.95, -0.7), (-0.63, 0.63), (0.7, 1.95)):
        plate(a, b, 0.58, 3.02, 0.1, "k_wall", cut=0.12, proud=0.03, sink=0.0)


@block("plaza", "wall", tags=("solid", "accent"))
def plaza_wall_fins():
    """A bay behind raking fins in the building's colour, light between them."""
    plaza_base(-HALF, HALF)
    plaza_body(-HALF, HALF)
    plaza_head()
    for i in range(5):
        f = -1.6 + i * 0.8
        hexa([(f - 0.04, 0.1, 0.5), (f + 0.04, 0.1, 0.5), (f + 0.04, 0.5, 0.5), (f - 0.04, 0.5, 0.5),
              (f - 0.04, 0.1, 3.1), (f + 0.04, 0.1, 3.1), (f + 0.04, 0.26, 3.1), (f - 0.04, 0.26, 3.1)], "k_accent", kind="trim")
        if i < 4:
            strip((f + 0.4, 0.1, 0.9), (f + 0.4, 0.1, 2.7), width=0.04, slot="k_sign")


@block("plaza", "wall", tags=("window",))
def plaza_wall_slits():
    """Three tall slits of window, clipped top and bottom: a lit room behind."""
    plaza_base(-HALF, HALF)
    plaza_body(-HALF, HALF)
    plaza_head()
    for f in (-1.3, 0.0, 1.3):
        outline = clipped(f - 0.34, f + 0.34, 0.8, 2.9, 0.2)
        outer = clipped(f - 0.44, f + 0.44, 0.7, 3.0, 0.26)
        ring_frame([(a, 0.1, u) for a, u in outer], [(a, 0.1, u) for a, u in outline], (0.0, 0.1, 0.0), "k_trim", kind="trim")
        loft_solid([[(a, 0.105, u) for a, u in outline], [(a, 0.125, u) for a, u in outline]], "k_window", kind="raw")
        loft_solid([[(a, 0.13, u) for a, u in outline], [(a, 0.15, u) for a, u in outline]], "glass", kind="raw")


@block("plaza", "wall", tags=("window", "open", "glazed"))
def plaza_wall_glazed():
    """Glass from plinth to fascia behind raking mullions: seen through."""
    plaza_base(-HALF, HALF)
    plaza_head()
    for a, b in ((-HALF, -1.86), (1.86, HALF)):
        plaza_body(a, b)
    box((-1.86, 0.0, 0.5), (1.86, 0.025, 3.1), "glass", kind="raw")
    cbox((-1.86, -0.02, 0.5), (1.86, 0.04, 3.1))
    for f0, f1 in ((-1.86, -0.62), (-0.62, 0.62), (0.62, 1.86)):
        bar((f0, 0.03, 0.5), (f1, 0.03, 3.1), 0.06, 0.1, "k_trim", kind="trim", up=(0, 1, 0))
    for f in (-1.86, 1.86):
        box((f - 0.05, -0.04, 0.5), (f + 0.05, 0.12, 3.1), "k_trim", kind="trim")


@block("plaza", "wall", tags=("door",))
def plaza_wall_door():
    """A wide doorway in a lit portal, its glass leaves drawn back, under a blade of canopy."""
    o = (-1.0, 1.0, 2.5)
    plaza_base(-HALF, o[0] - 0.24)
    plaza_base(o[1] + 0.24, HALF)
    plaza_body(-HALF, o[0] - 0.2)
    plaza_body(o[1] + 0.2, HALF)
    plaza_body(o[0] - 0.2, o[1] + 0.2, o[2] + 0.2, 3.1)
    plaza_head()
    portal(o[0], o[1], o[2], cut=0.32, width=0.22, r1=0.4, slot="k_trim")
    # The portal's inner edge alight all round.
    for p0, p1 in (((o[0] + 0.004, 0.2, 0.15), (o[0] + 0.004, 0.2, o[2] - 0.4)), ((o[1] - 0.004, 0.2, 0.15), (o[1] - 0.004, 0.2, o[2] - 0.4))):
        strip(p0, p1, width=0.05, slot="k_sign", out=(1.0 if p0[0] < 0 else -1.0, 0.0, 0.0))
    strip((o[0] + 0.4, 0.2, o[2] - 0.004), (o[1] - 0.4, 0.2, o[2] - 0.004), width=0.05, slot="k_sign", out=(0.0, 0.0, -1.0))
    for f0, f1 in ((o[0], o[0] + 0.12), (o[1] - 0.12, o[1])):
        box((f0, 0.02, 0.03), (f1, 0.06, o[2] - 0.34), "glass", kind="raw")
    profile([(0.3, 2.95), (1.6, 2.95), (1.9, 2.84), (1.6, 2.86), (0.3, 2.86)], -1.6, 1.6, "k_trim")
    box((-1.3, 0.5, 2.848), (1.3, 1.5, 2.86), "k_panel", kind="raw")
    box((o[0], IN - 0.04, -0.005), (o[1], 0.5, 0.02), "k_metal", kind="trim")
    note_light("door_lamp", (0.0, 1.0, 2.6), lumens=16000, radius=11.0)
    cbox((-1.6, 0.3, 2.84), (1.6, 1.9, 2.95))


@block("plaza", "wall", tags=("door", "shut"))
def plaza_wall_door_shut():
    """A service door, shut and showing red."""
    o = (-0.6, 0.6, 2.3)
    plaza_base(-HALF, o[0] - 0.2)
    plaza_base(o[1] + 0.2, HALF)
    plaza_body(-HALF, o[0] - 0.16)
    plaza_body(o[1] + 0.16, HALF)
    plaza_body(o[0] - 0.16, o[1] + 0.16, o[2] + 0.16, 3.1)
    plaza_head()
    portal(o[0], o[1], o[2], cut=0.22, width=0.16, r1=0.3, slot="k_trim")
    hexa([(o[0], 0.04, 0.0), (0.1, 0.04, 0.0), (0.1, 0.1, 0.0), (o[0], 0.1, 0.0),
          (o[0], 0.04, o[2]), (-0.1, 0.04, o[2]), (-0.1, 0.1, o[2]), (o[0], 0.1, o[2])], "k_accent", kind="trim")
    hexa([(0.1, 0.04, 0.0), (o[1], 0.04, 0.0), (o[1], 0.1, 0.0), (0.1, 0.1, 0.0),
          (-0.1, 0.04, o[2]), (o[1], 0.04, o[2]), (o[1], 0.1, o[2]), (-0.1, 0.1, o[2])], "k_wall2", kind="trim")
    strip((o[0] + 0.25, 0.3, o[2] + 0.08), (o[1] - 0.25, 0.3, o[2] + 0.08), width=0.05, slot="k_beacon")
    cbox((o[0], 0.04, 0.0), (o[1], 0.1, o[2]))


@block("plaza", "wall", tags=("shopfront",))
def plaza_wall_front():
    """An open front under a sign of light the width of the bay."""
    o = (-1.6, 1.6, 2.6)
    plaza_base(-HALF, o[0] - 0.22)
    plaza_base(o[1] + 0.22, HALF)
    plaza_body(-HALF, o[0] - 0.2)
    plaza_body(o[1] + 0.2, HALF)
    plaza_head()
    portal(o[0], o[1], o[2], cut=0.4, width=0.2, r1=0.36, slot="k_trim")
    box((-1.7, 0.3, 2.95), (1.7, 0.33, 3.5), "k_dark", kind="raw")
    loft_solid([[(f, 0.33, u) for f, u in clipped(-1.6, 1.6, 3.0, 3.45, 0.12)], [(f, 0.345, u) for f, u in clipped(-1.6, 1.6, 3.0, 3.45, 0.12)]], "k_trim", kind="raw")
    text("ARCADE", (0., .345, 3.063), (1., 0., 0.), (0., 0., 1.), .046,
         "k_sign", depth=.009, sink=.004)
    for f in (-1.148, 1.148):
        strip((f-.263, .354, 3.225), (f+.263, .354, 3.225), width=.024, slot="k_sign")
    box((o[0], IN - 0.04, -0.005), (o[1], 0.45, 0.02), "k_metal", kind="trim")
    strip((o[0] + 0.5, 0.2, o[2] - 0.004), (o[1] - 0.5, 0.2, o[2] - 0.004), width=0.08, out=(0.0, 0.0, -1.0))
    note_light("sign", (0.0, 0.9, 2.8), colour=(0.6, 0.95, 1.0), lumens=12000, radius=9.0)


@block("plaza", "wall", tags=("garage",))
def plaza_wall_bay():
    """A loading bay, its door run up, lit from within its frame."""
    o = (-1.7, 1.7, 2.95)
    plaza_base(-HALF, o[0] - 0.14)
    plaza_base(o[1] + 0.14, HALF)
    plaza_body(-HALF, o[0] - 0.12)
    plaza_body(o[1] + 0.12, HALF)
    plaza_head()
    portal(o[0], o[1], o[2], cut=0.4, width=0.16, r1=0.36, slot="k_trim")
    for i in range(2):
        box((o[0] + 0.4, 0.04, 2.6 + i * 0.16), (o[1] - 0.4, 0.1, 2.74 + i * 0.16), "k_accent", kind="trim")
    for f in (o[0] - 0.08, o[1] + 0.08):
        for i in range(3):
            box((f - 0.075, 0.36, 0.3 + i * 0.4), (f + 0.075, 0.372, 0.5 + i * 0.4), "k_hazard", kind="raw")


@block("plaza", "post", tags=("post",))
def plaza_pier():
    """A slim pier at each grid node of a plaza wall, a line of light up its face."""
    profile([(IN - 0.02, 0.0), (0.34, 0.0), (0.34, 0.5), (0.24, 0.6), (0.24, 3.0), (0.36, 3.2), (0.36, H), (IN - 0.02, H)], -0.14, 0.14, "k_wall2")
    strip((0.0, 0.24, 0.8), (0.0, 0.24, 2.85), width=0.04, slot="k_sign")
    cbox((-0.14, IN, 0.0), (0.14, 0.34, H))


@block("plaza", "corner", tags=("wall_corner",))
def plaza_corner():
    """The corner of a plaza building: clipped, a slot of light down the cut."""
    octa_rings((0.0, 0.0), [(0.0, 0.5), (0.5, 0.5), (0.6, 0.42), (3.0, 0.42), (3.2, 0.52), (H, 0.52)], "k_wall2", n=8)
    a = math.radians(45.0)
    c, s = math.cos(a), math.sin(a)
    hexa([(0.39 * c - 0.035, 0.39 * s + 0.035, 0.9), (0.39 * c + 0.035, 0.39 * s - 0.035, 0.9), (0.4 * c + 0.035, 0.4 * s - 0.035, 0.9), (0.4 * c - 0.035, 0.4 * s + 0.035, 0.9),
          (0.39 * c - 0.035, 0.39 * s + 0.035, 2.8), (0.39 * c + 0.035, 0.39 * s - 0.035, 2.8), (0.4 * c + 0.035, 0.4 * s - 0.035, 2.8), (0.4 * c - 0.035, 0.4 * s + 0.035, 2.8)], "k_sign", kind="raw")
    cprism([(0.45 * math.cos(math.radians(22.5 + 45 * i)), 0.45 * math.sin(math.radians(22.5 + 45 * i)), 0.0) for i in range(8)], (0, 0, H))


@block("plaza", "tile", tags=("roof",))
def plaza_roof():
    """A bay of roof terrace: pale plates on a dark deck."""
    box((-HALF, -HALF, 0.0), (HALF, HALF, 0.22), "k_dark", kind="raw", faces={"-u": "k_inner"})
    deck_plate(-HALF + 0.05, HALF - 0.05, -HALF + 0.05, HALF - 0.05, 0.22, cut=0.3)
    cbox((-HALF, -HALF, 0.0), (HALF, HALF, 0.25))


@block("plaza", "edge", tags=("roof_edge",))
def plaza_parapet():
    """A parapet leaning out over the fascia, a line of light under its lip."""
    profile([(IN, 0.0), (0.3, 0.0), (0.42, 0.75), (0.42, 0.95), (0.2, 0.95), (IN, 0.5)], -HALF, HALF, "k_wall")
    strip((-HALF + 0.1, 0.31, 0.06), (HALF - 0.1, 0.31, 0.06), width=0.04, slot="k_sign")
    cbox((-HALF, IN, 0.0), (HALF, 0.42, 0.95))


@block("plaza", "corner", tags=("roof_corner",))
def plaza_parapet_corner():
    """Where two parapets meet."""
    octa_rings((0.0, 0.0), [(0.0, 0.48), (0.75, 0.62), (1.0, 0.62)], "k_wall2")
    cprism([(0.6 * math.cos(math.radians(22.5 + 45 * i)), 0.6 * math.sin(math.radians(22.5 + 45 * i)), 0.0) for i in range(8)], (0, 0, 1.0))


@block("plaza", "edge", tags=("awning",))
def plaza_canopy():
    """A blade of canopy along a front, its under-side a field of light."""
    profile([(0.3, 3.0), (1.9, 3.0), (2.3, 2.86), (1.9, 2.9), (0.3, 2.9)], -HALF, HALF, "k_trim")
    box((-HALF + 0.3, 0.55, 2.888), (HALF - 0.3, 1.8, 2.9), "k_panel", kind="raw")
    for f in (-1.7, 1.7):
        bar((f, 0.3, 3.5), (f, 1.7, 3.0), 0.03, 0.03, "k_metal", kind="raw")
    note_light("canopy", (0.0, 1.2, 2.7), lumens=14000, radius=10.0)
    cbox((-HALF, 0.3, 2.86), (HALF, 2.3, 3.0))


# ----------------------------------------------------------------------------------------------
# Floors, paving and what joins storeys: used with either.
# ----------------------------------------------------------------------------------------------

@block("any", "tile", tags=("floor",))
def floor_tile():
    """A bay of floor: four deck plates, the ceiling of the room below under it."""
    box((-HALF, -HALF, -0.22), (HALF, HALF, -0.02), "k_dark", kind="raw", faces={"-u": "k_inner"})
    for i in range(2):
        for j in range(2):
            deck_plate(-HALF + i * 2 + 0.012, -HALF + i * 2 + 1.988, -HALF + j * 2 + 0.012, -HALF + j * 2 + 1.988, -0.02, slot="k_floor", cut=0.1, proud=0.02)
    cbox((-HALF, -HALF, -0.22), (HALF, HALF, 0.0))


@block("ground", "tile", tags=("slab",))
def slab_tile():
    """A bay of paving: four cast plates with clipped corners, studs where they meet."""
    box((-HALF, -HALF, -0.5), (HALF, HALF, -0.012), "k_base2", kind="raw")
    for i in range(2):
        for j in range(2):
            deck_plate(-HALF + i * 2 + 0.012, -HALF + i * 2 + 1.988, -HALF + j * 2 + 0.012, -HALF + j * 2 + 1.988, -0.012, slot="k_base", cut=0.12, proud=0.012)
    octa((0.0, 0.0), 0.1, -0.012, 0.0, "k_metal", kind="raw")
    cbox((-HALF, -HALF, -0.5), (HALF, HALF, 0.0))


@block("ground", "edge", tags=("slab_edge",))
def slab_edge():
    """A slab's edge, falling away to the ground so nothing meets a step."""
    pts = [(-HALF, 0.0, -0.5), (HALF, 0.0, -0.5), (HALF, 0.0, 0.0), (-HALF, 0.0, 0.0),
           (-HALF, 0.45, -0.5), (HALF, 0.45, -0.5), (HALF, 0.45, -0.08), (-HALF, 0.45, -0.08)]
    hexa(pts, "k_base2", kind="raw")
    chexa(pts)


@block("ground", "corner", tags=("slab_corner",))
def slab_corner():
    """The corner of a slab's falling edge."""
    pts = [(0.0, 0.0, -0.5), (0.45, 0.0, -0.5), (0.45, 0.0, -0.08), (0.0, 0.0, 0.0),
           (0.0, 0.45, -0.5), (0.45, 0.45, -0.5), (0.45, 0.45, -0.08), (0.0, 0.45, -0.08)]
    hexa(pts, "k_base2", kind="raw")
    chexa(pts)


@block("ground", "tile", tags=("tarmac",))
def yard_tile():
    """A bay of fused yard: the working ground, dark, with a guide line of studs."""
    box((-HALF, -HALF, -0.3), (HALF, HALF, 0.0), "k_base2", kind="raw")
    cbox((-HALF, -HALF, -0.3), (HALF, HALF, 0.0))


def rail_run(f0, f1, r, base, height=1.05, posts=3):
    """A guard rail along F: raking posts, a flat top rail, a panel of mesh below."""
    for i in range(posts):
        f = lerp(f0 + 0.05, f1 - 0.05, i / max(posts - 1, 1))
        hexa([(f - 0.03, r - 0.05, base), (f + 0.03, r - 0.05, base), (f + 0.03, r + 0.05, base), (f - 0.03, r + 0.05, base),
              (f - 0.03, r - 0.02, base + height), (f + 0.03, r - 0.02, base + height), (f + 0.03, r + 0.02, base + height), (f - 0.03, r + 0.02, base + height)], "k_frame", kind="raw")
    box((f0, r - 0.04, base + height), (f1, r + 0.04, base + height + 0.05), "k_metal", kind="trim")
    box((f0 + 0.05, r - 0.008, base + 0.12), (f1 - 0.05, r + 0.008, base + height - 0.1), "k_dark", kind="raw")
    cbox((f0, r - 0.04, base), (f1, r + 0.04, base + height + 0.05), tag="rail")


@block("any", "edge", tags=("balcony",))
def balcony():
    """A landing along a wall at a floor's level: a deck on raking brackets, railed, its edge alight."""
    out = 1.8
    box((-HALF, 0.3, -0.1), (HALF, out, 0.0), "k_wall2", kind="plate", faces={"+u": "k_floor"})
    for f in (-HALF + 0.08, 0.0, HALF - 0.08):
        hexa([(f - 0.05, 0.25, -0.9), (f + 0.05, 0.25, -0.9), (f + 0.05, 0.25, -0.1), (f - 0.05, 0.25, -0.1),
              (f - 0.05, out - 0.2, -0.22), (f + 0.05, out - 0.2, -0.22), (f + 0.05, out - 0.2, -0.1), (f - 0.05, out - 0.2, -0.1)], "k_frame", kind="trim")
    strip((-HALF + 0.1, out, -0.05), (HALF - 0.1, out, -0.05), width=0.03, slot="k_sign")
    rail_run(-HALF, HALF, out - 0.05, 0.0, posts=4)
    cbox((-HALF, 0.3, -0.1), (HALF, out, 0.0))


@block("any", "edge", cells=2, tags=("stair",))
def stair():
    """An outside stair along a wall, a storey high: up from the -F end to the +F end, landing at the floor above."""
    out0, out1 = 0.5, 1.75
    run0, run1 = -3.4, 2.0
    steps = 18
    rise, going = H / steps, (run1 - run0) / steps
    for i in range(steps):
        f = run0 + going * i
        box((f, out0, rise * (i + 1) - 0.04), (f + going + 0.03, out1, rise * (i + 1)), "k_wall2", kind="raw", faces={"+u": "k_floor"})
    for r in (out0 - 0.04, out1 + 0.04):
        hexa([(run0 - 0.1, r - 0.04, -0.02), (run0 + 0.5, r - 0.04, -0.02), (run0 + 0.5, r + 0.04, -0.02), (run0 - 0.1, r + 0.04, -0.02),
              (run1 - 0.5, r - 0.04, H), (run1 + 0.1, r - 0.04, H), (run1 + 0.1, r + 0.04, H), (run1 - 0.5, r + 0.04, H)], "k_frame", kind="plate")
        hexa([(run0, r - 0.03, 1.05), (run0 + 0.08, r - 0.03, 1.05), (run0 + 0.08, r + 0.03, 1.05), (run0, r + 0.03, 1.05),
              (run1 - 0.08, r - 0.03, H + 1.1), (run1, r - 0.03, H + 1.1), (run1, r + 0.03, H + 1.1), (run1 - 0.08, r + 0.03, H + 1.1)], "k_metal", kind="trim")
    box((run1, 0.3, H - 0.1), (M, out1 + 0.08, H), "k_wall2", kind="plate", faces={"+u": "k_floor"})
    rail_run(run1, M, out1 + 0.04, H, posts=3)
    octa(((run1 + M) / 2, out1 - 0.2), 0.16, 0.0, H - 0.1, "k_frame", kind="plate")
    strip((run0 + 0.4, out1 + 0.085, 0.25), (run1 - 0.3, out1 + 0.085, H - 0.12), width=0.03, slot="k_sign")
    chexa([(run0, out0, 0.0), (run0, out1, 0.0), (run0, out1, 0.02), (run0, out0, 0.02),
           (run1, out0, H - 0.02), (run1, out1, H - 0.02), (run1, out1, H), (run1, out0, H)], tag="ramp")
    cbox((run1, 0.3, H - 0.1), (M, out1, H))


# ----------------------------------------------------------------------------------------------
# What stands about a place: lights, roof kit, street furniture, cargo, fences.
# ----------------------------------------------------------------------------------------------

@block("prop", "free", tags=("lamp", "street"))
def light_pylon():
    """A street light: a raking blade six metres high, a bar of light under its head, toward +R."""
    octa((0.0, 0.0), 0.3, 0.0, 0.3, "k_wall2", kind="plate", radius1=0.2)
    profile([(-0.12, 0.3), (0.12, 0.3), (0.5, 5.3), (1.5, 5.75), (1.5, 5.95), (0.3, 5.9), (0.1, 5.5)], -0.07, 0.07, "k_frame")
    box((-0.12, 0.7, 5.56), (0.12, 1.45, 5.62), "k_lamp", kind="raw")
    strip((0.0, 0.2, 1.0), (0.0, 0.37, 3.4), width=0.03, slot="k_sign")
    note_light("street_lamp", (0.0, 1.2, 5.3), lumens=45000, radius=22.0)
    cbox((-0.12, -0.15, 0.0), (0.12, 0.3, 5.9))


@block("prop", "free", tags=("lamp", "yard"))
def flood_pylon():
    """A flood pylon, eleven metres: a faceted mast, a head of four light panels turned down toward +R."""
    octa_rings((0.0, 0.0), [(0.0, 0.5), (0.4, 0.5), (0.8, 0.26), (9.8, 0.16), (10.2, 0.3), (10.6, 0.3)], "k_frame")
    for f in (-0.9, -0.3, 0.3, 0.9):
        hexa([(f - 0.26, 0.05, 10.3), (f + 0.26, 0.05, 10.3), (f + 0.26, 0.65, 10.0), (f - 0.26, 0.65, 10.0),
              (f - 0.26, 0.05, 10.42), (f + 0.26, 0.05, 10.42), (f + 0.26, 0.75, 10.1), (f - 0.26, 0.75, 10.1)], "k_trim", kind="trim")
        hexa([(f - 0.22, 0.1, 10.27), (f + 0.22, 0.1, 10.27), (f + 0.22, 0.6, 10.02), (f - 0.22, 0.6, 10.02),
              (f - 0.22, 0.1, 10.285), (f + 0.22, 0.1, 10.285), (f + 0.22, 0.6, 10.035), (f - 0.22, 0.6, 10.035)], "k_lamp", kind="raw")
    box((-1.2, -0.1, 10.36), (1.2, 0.12, 10.5), "k_frame", kind="trim")
    octa((0.0, 0.0), 0.08, 10.6, 10.75, "k_beacon", kind="raw")
    strip((0.0, 0.24, 1.2), (0.0, 0.21, 4.5), width=0.03, slot="k_sign")
    note_light("flood", (0.0, 3.0, 9.5), lumens=160000, radius=45.0)
    cbox((-0.3, -0.3, 0.0), (0.3, 0.3, 10.6))


@block("prop", "free", tags=("roof_plant",))
def roof_unit():
    """An atmosphere unit for a roof: a clipped housing, an intake ring on top, a status strip."""
    profile([(-0.7, 0.0), (0.7, 0.0), (0.7, 0.7), (0.45, 0.95), (-0.45, 0.95), (-0.7, 0.7)], -1.0, 1.0, "k_wall2")
    plate(-0.85, 0.85, 0.12, 0.62, 0.7, "k_wall", cut=0.1, proud=0.02)
    octa((0.0, 0.0), 0.42, 0.95, 1.08, "k_trim", kind="plate")
    octa((0.0, 0.0), 0.32, 1.08, 1.1, "k_dark", kind="raw")
    strip((-0.6, 0.7, 0.06), (0.6, 0.7, 0.06), width=0.025, slot="k_sign")
    pipe([(1.0, 0.0, 0.4), (1.25, 0.0, 0.4), (1.25, 0.0, 0.03)], 0.05, "k_pipe", n=6, kind="raw")
    cbox((-1.0, -0.7, 0.0), (1.0, 0.7, 1.08))


@block("prop", "free", tags=("roof_plant",))
def roof_stack():
    """A heat exchanger: a short eight-sided stack of fins."""
    octa((0.0, 0.0), 0.34, 0.0, 0.12, "k_frame", kind="plate")
    for i in range(6):
        octa((0.0, 0.0), 0.36, 0.16 + i * 0.13, 0.2 + i * 0.13, "k_metal", kind="raw")
    octa((0.0, 0.0), 0.2, 0.12, 0.95, "k_dark", kind="raw")
    octa((0.0, 0.0), 0.3, 0.95, 1.05, "k_frame", kind="plate", radius1=0.2)
    cbox((-0.3, -0.3, 0.0), (0.3, 0.3, 1.05))


@block("prop", "free", tags=("roof_plant",))
def roof_cell():
    """A storage capsule lying in a cradle: water, air, whatever the building keeps."""
    for f in (-0.6, 0.6):
        profile([(-0.5, 0.0), (0.5, 0.0), (0.42, 0.3), (-0.42, 0.3)], f - 0.06, f + 0.06, "k_frame")
    octa_rings_f(-1.1, 1.1, 0.62, 0.42, "k_tank")
    for f in (-0.5, 0.5):
        octa_f(f - 0.04, f + 0.04, 0.62, 0.45, "k_frame")
    strip((-0.4, 0.42, 0.62), (0.4, 0.42, 0.62), width=0.04, slot="k_sign")
    cbox((-1.1, -0.45, 0.0), (1.1, 0.45, 1.05))


def octa_f(f0, f1, u, radius, slot, kind="plate", radius1=None, r=0.0):
    """An eight-sided solid lying along F, its axis at height u (and at R = r)."""
    rings = []
    for f, rad in ((f0, radius), (f1, radius if radius1 is None else radius1)):
        rings.append([(f, r + rad * math.cos(math.pi / 8 + math.pi / 4 * i), u + rad * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)])
    loft_solid(rings, slot, kind=kind)


def octa_rings_f(f0, f1, u, radius, slot, cap=0.22, kind="plate", r=0.0):
    """A capsule lying along F: eight-sided, its ends drawn in."""
    stations = [(f0, radius * 0.55), (f0 + cap, radius), (f1 - cap, radius), (f1, radius * 0.55)]
    rings = [[(f, r + rad * math.cos(math.pi / 8 + math.pi / 4 * i), u + rad * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)] for f, rad in stations]
    loft_solid(rings, slot, kind=kind)


@block("prop", "free", tags=("roof_plant", "solar"))
def collector():
    """A collector wing: a panel of dark cells on a raking arm, tilted toward +R."""
    octa((0.0, 0.0), 0.22, 0.0, 0.2, "k_frame", kind="plate")
    profile([(-0.08, 0.2), (0.08, 0.2), (0.2, 1.0), (0.05, 1.05)], -0.06, 0.06, "k_frame")
    with placed((0.0, 0.1, 1.05), forward=(1, 0, 0), up=(0.0, -0.5, 0.87)):
        loft_solid([[(f, r, 0.0) for f, r in [(-1.7, -0.9), (1.7, -0.9), (1.85, -0.75), (1.85, 0.75), (1.7, 0.9), (-1.7, 0.9), (-1.85, 0.75), (-1.85, -0.75)]],
                    [(f, r, 0.05) for f, r in [(-1.7, -0.9), (1.7, -0.9), (1.85, -0.75), (1.85, 0.75), (1.7, 0.9), (-1.7, 0.9), (-1.85, 0.75), (-1.85, -0.75)]]], "k_trim", kind="trim")
        for i in range(4):
            box((-1.7 + i * 0.86, -0.8, 0.05), (-1.7 + i * 0.86 + 0.8, 0.8, 0.06), "k_dark", kind="raw")
    cbox((-1.85, -0.8, 0.0), (1.85, 0.8, 1.6))


@block("prop", "free", tags=("mast",))
def comm_tower():
    """A communications tower, ten metres: a faceted spine carrying flat aerial panels, a beacon at its head."""
    octa_rings((0.0, 0.0), [(0.0, 0.55), (0.3, 0.55), (0.7, 0.24), (8.6, 0.13), (8.9, 0.2), (9.2, 0.2)], "k_frame")
    for index, (u, ang) in enumerate(((4.6, 20.0), (5.9, 140.0), (7.2, 260.0), (8.1, 60.0))):
        a = math.radians(ang)
        with placed((0.22 * math.cos(a), 0.22 * math.sin(a), u), forward=(-math.sin(a), math.cos(a), 0.0)):
            loft_solid([[(f, 0.1, z) for f, z in clipped(-0.3, 0.3, -0.5, 0.5, 0.1)], [(f, 0.17, z) for f, z in clipped(-0.3, 0.3, -0.5, 0.5, 0.1)]], "k_tank" if index % 2 else "k_wall", kind="trim")
            box((-0.04, 0.0, -0.1), (0.04, 0.1, 0.1), "k_frame", kind="raw")
    cyl((0.0, 0.0, 9.2), (0.0, 0.0, 10.6), 0.02, "k_metal", n=6, kind="raw")
    octa((0.0, 0.0), 0.1, 9.2, 9.36, "k_beacon", kind="raw")
    strip((0.0, 0.22, 1.0), (0.0, 0.19, 3.6), width=0.03, slot="k_sign")
    note_light("beacon", (0.0, 0.0, 9.6), colour=(1.0, 0.1, 0.05), lumens=3000, radius=8.0)
    cbox((-0.3, -0.3, 0.0), (0.3, 0.3, 9.2))


@block("prop", "free", tags=("dish",))
def sensor_dome():
    """A sensor dome on a faceted drum."""
    octa_rings((0.0, 0.0), [(0.0, 0.8), (0.25, 0.8), (0.4, 0.6), (1.1, 0.6), (1.2, 0.75)], "k_wall2")
    ball((0.0, 0.0, 1.2), 0.72, "k_tank", n=12, kind="round", squash=0.85)
    octa((0.0, 0.0), 0.76, 1.16, 1.24, "k_frame", kind="raw")
    strip((0.3, 0.52, 0.5), (0.3, 0.52, 1.0), width=0.03, slot="k_sign", out=(0.5, 0.86, 0.0))
    cbox((-0.7, -0.7, 0.0), (0.7, 0.7, 1.8))


@block("prop", "free", tags=("clutter", "crates"))
def cargo_cases():
    """A stack of cargo cases: clipped, banded, each with its latch plate and tell-tale."""
    def case(lo, hi, slot):
        f0, r0, u0 = lo
        f1, r1, u1 = hi
        c = 0.06
        profile([(r0 + c, u0), (r1 - c, u0), (r1, u0 + c), (r1, u1 - c), (r1 - c, u1), (r0 + c, u1), (r0, u1 - c), (r0, u0 + c)], f0, f1, slot)
        for f in (f0 + 0.12, f1 - 0.2):
            box((f, r0 - 0.01, u0 + 0.02), (f + 0.08, r1 + 0.01, u1 + 0.01), "k_frame", kind="raw")
        box(((f0 + f1) / 2 - 0.08, r1, (u0 + u1) / 2 - 0.05), ((f0 + f1) / 2 + 0.08, r1 + 0.015, (u0 + u1) / 2 + 0.05), "k_dark", kind="raw")
        box(((f0 + f1) / 2 - 0.03, r1 + 0.015, (u0 + u1) / 2 - 0.02), ((f0 + f1) / 2 + 0.03, r1 + 0.022, (u0 + u1) / 2 + 0.02), "k_sign", kind="raw")
    case((-0.9, -0.5, 0.0), (0.0, 0.5, 0.6), "k_tank")
    case((0.03, -0.5, 0.0), (0.95, 0.5, 0.6), "k_accent")
    case((-0.7, -0.45, 0.6), (0.3, 0.45, 1.15), "k_wall")
    case((0.35, -0.3, 0.6), (0.9, 0.3, 0.95), "k_tank")
    cbox((-0.9, -0.5, 0.0), (0.95, 0.5, 1.15))


@block("prop", "free", tags=("clutter", "barrels"))
def canisters():
    """Three pressure canisters in a rack, a gauge of light on each."""
    box((-0.75, -0.3, 0.0), (0.75, 0.3, 0.08), "k_frame", kind="trim")
    for f, slot in ((-0.48, "k_accent"), (0.0, "k_tank"), (0.48, "k_tank")):
        octa_rings((f, 0.0), [(0.08, 0.14), (0.16, 0.22), (0.95, 0.22), (1.08, 0.12), (1.16, 0.12)], slot)
        box((f - 0.02, 0.2, 0.4), (f + 0.02, 0.215, 0.8), "k_sign", kind="raw")
    box((-0.75, -0.27, 0.6), (0.75, -0.23, 0.66), "k_frame", kind="raw")
    box((-0.75, 0.23, 0.6), (0.75, 0.27, 0.66), "k_frame", kind="raw")
    cbox((-0.75, -0.3, 0.0), (0.75, 0.3, 1.16))


@block("prop", "free", tags=("clutter", "container"))
def cargo_pod():
    """A cargo pod six metres long: clipped in section, ribbed, its end doors toward +F, a tell-tale strip down its flank."""
    L, W, top = 3.0, 1.25, 2.6
    c = 0.3
    outline = [(-W + c, 0.12), (W - c, 0.12), (W, 0.12 + c), (W, top - c), (W - c, top), (-W + c, top), (-W, top - c), (-W, 0.12 + c)]
    profile(outline, -L, L, "k_tank")
    for f in (-L, -L / 3, L / 3, L - 0.14):
        profile([(r * 1.03, 0.12 + (u - 0.12) * 1.02 - 0.02) for r, u in outline], f, f + 0.14, "k_frame")
    for side in (-1.0, 1.0):
        for f0 in (-L + 0.3, -L / 3 + 0.3, L / 3 + 0.3):
            with placed((0.0, 0.0, 0.0), forward=(side, 0.0, 0.0)):
                plate(f0 * side if side > 0 else -f0 - 1.5, (f0 + 1.5) * side if side > 0 else -f0, 0.6, top - 0.5, W, "k_tank", cut=0.12, proud=0.025)
    strip((-L + 0.4, W, 0.5), (L - 0.4, W, 0.5), width=0.03, slot="k_sign")
    for r in (-0.6, 0.6):
        loft_solid([[(L, r + a, u) for a, u in clipped(-0.52, 0.52, 0.35, top - 0.3, 0.14)], [(L + 0.04, r + a, u) for a, u in clipped(-0.52, 0.52, 0.35, top - 0.3, 0.14)]], "k_accent", kind="trim")
        box((L + 0.04, r - 0.08, 1.2), (L + 0.07, r + 0.08, 1.5), "k_metal", kind="raw")
    for f in (-L + 0.35, L - 0.35):
        for r in (-W + 0.2, W - 0.2):
            octa((f, r), 0.14, 0.0, 0.12, "k_dark", kind="raw")
    cbox((-L, -W, 0.0), (L + 0.04, W, top))


@block("prop", "free", tags=("street", "seat"))
def bench():
    """A bench cast in one piece, its back toward -R, a line of light under its seat: two can sit."""
    profile([(-0.3, 0.0), (-0.22, 0.0), (-0.2, 0.36), (0.26, 0.4), (0.3, 0.46), (-0.16, 0.46), (-0.26, 0.95), (-0.34, 0.95)], -0.95, 0.95, "k_wall")
    for f in (-0.7, 0.7):
        profile([(-0.2, 0.0), (0.24, 0.0), (0.26, 0.4), (-0.2, 0.36)], f - 0.06, f + 0.06, "k_wall2")
    strip((-0.6, 0.26, 0.37), (0.6, 0.26, 0.37), width=0.025, slot="k_sign")
    for f in (-0.45, 0.45):
        note_spot("traveller", (f, 0.02, 0.0), (0.0, 1.0), pose="sit", note="seat 0.46 m up")
    cbox((-0.95, -0.34, 0.0), (0.95, 0.3, 0.46))
    cbox((-0.95, -0.34, 0.46), (0.95, -0.2, 0.95))


@block("prop", "free", tags=("street", "seat", "table"))
def table_set():
    """A cantilevered sci-fi table on dual faceted pedestals with recessed light inlay, tabletop datapad/glasses, and contoured benches: four can sit."""
    # Dual sculpted pedestals linked by a low floor runner
    box((-0.65, -0.06, 0.0), (0.65, 0.06, 0.05), "k_frame", kind="trim")
    for f in (-0.52, 0.52):
        profile([(-0.28, 0.0), (0.28, 0.0), (0.22, 0.08), (0.09, 0.68), (0.26, 0.72), (-0.26, 0.72), (-0.09, 0.68), (-0.22, 0.08)], f - 0.08, f + 0.08, "k_frame")
    # Multi-layered clipped tabletop with illuminated central strip
    deck_plate(-0.90, 0.90, -0.44, 0.44, 0.71, slot="k_wall2", cut=0.16, proud=0.03, kind="plate")
    deck_plate(-0.84, 0.84, -0.38, 0.38, 0.74, slot="k_wall", cut=0.14, proud=0.025, kind="trim")
    box((-0.56, -0.035, 0.76), (0.56, 0.035, 0.772), "k_sign", kind="raw")
    # Tabletop life: slim angled datapad + two drink tumblers
    box((-0.34, 0.14, 0.765), (-0.12, 0.28, 0.785), "k_dark", kind="raw")
    box((-0.32, 0.155, 0.785), (-0.14, 0.265, 0.79), "k_sign", kind="raw")
    for f, r in ((0.28, -0.18), (0.42, 0.16)):
        octa((f, r), 0.036, 0.765, 0.86, "glass", kind="raw")
        octa((f, r), 0.038, 0.765, 0.78, "k_metal", kind="raw")
    # Contoured benches with cushioned seats, low angled backrests, and under-seat glow
    for side in (-1.0, 1.0):
        for f in (-0.64, 0.64):
            profile([(side * 0.50, 0.0), (side * 0.80, 0.0), (side * 0.78, 0.38), (side * 0.52, 0.38)] if side > 0 else
                    [(side * 0.80, 0.0), (side * 0.50, 0.0), (side * 0.52, 0.38), (side * 0.78, 0.38)], f - 0.05, f + 0.05, "k_frame", kind="trim")
        lo_r, hi_r = sorted((side * 0.46, side * 0.84))
        deck_plate(-0.82, 0.82, lo_r, hi_r, 0.38, slot="k_wall2", cut=0.08, proud=0.05, kind="trim")
        deck_plate(-0.76, 0.76, lo_r + 0.04, hi_r - 0.04, 0.43, slot="k_fabric", cut=0.06, proud=0.035, kind="soft")
        strip((-0.65, side * 0.46, 0.39), (0.65, side * 0.46, 0.39), width=0.022, slot="k_sign", out=(0.0, -side, 0.0))
        for f in (-0.4, 0.4):
            note_spot("traveller", (f, side * 0.65, 0.0), (0.0, -side), pose="sit", note="seat 0.46 m up")
        cbox((-0.82, side * 0.65 - 0.2, 0.0), (0.82, side * 0.65 + 0.2, 0.46))
    cbox((-0.90, -0.44, 0.0), (0.90, 0.44, 0.77))


@block("prop", "free", tags=("street", "stall"))
def kiosk():
    """A trader's kiosk: a counter in a clipped booth under a visor, a sign alight over it, its front toward +R."""
    profile([(-0.9, 0.0), (0.9, 0.0), (0.9, 0.95), (0.55, 0.95), (0.55, 0.0)], -1.5, 1.5, "k_wall2")
    plate(-1.4, 1.4, 0.12, 0.85, 0.9, "k_wall", cut=0.12, proud=0.025)
    box((-1.55, 0.5, 0.95), (1.55, 1.0, 1.0), "k_trim", kind="trim")
    for f in (-1.45, 1.45):
        profile([(-0.9, 0.0), (-0.6, 0.0), (-0.6, 2.25), (-0.9, 2.5)], f - 0.06, f + 0.06, "k_frame")
    box((-1.5, -0.9, 0.0), (1.5, -0.82, 2.5), "k_wall2", kind="plate")
    profile([(-0.95, 2.5), (-0.95, 2.62), (1.0, 2.36), (1.3, 2.18), (1.0, 2.24), (-0.6, 2.25)], -1.6, 1.6, "k_wall")
    hexa([(-1.3, 1.0, 2.38), (1.3, 1.0, 2.38), (1.3, 1.02, 2.38), (-1.3, 1.02, 2.38),
          (-1.3, 0.78, 2.72), (1.3, 0.78, 2.72), (1.3, 0.8, 2.72), (-1.3, 0.8, 2.72)], "k_sign", kind="raw")
    for i in range(4):
        f = -1.1 + i * 0.75
        loft_solid([[(f + a, 0.55, 1.0), (f + a + 0.3, 0.55, 1.0), (f + a + 0.3, 0.9, 1.0), (f + a, 0.9, 1.0)] for a in (0.0,)] +
                   [[(f + 0.03, 0.58, 1.18), (f + 0.27, 0.58, 1.18), (f + 0.27, 0.87, 1.18), (f + 0.03, 0.87, 1.18)]], ("k_stock", "k_plant", "k_accent", "k_tank")[i], kind="trim")
    strip((-1.2, 0.9, 0.06), (1.2, 0.9, 0.06), width=0.025, slot="k_sign")
    note_spot("trader", (0.0, 0.0, 0.0), (0.0, 1.0), pose="stand", note="behind the kiosk's counter")
    note_walk([(0.7, 0.0), (2.0, 0.0), (2.0, 1.8)])
    note_light("sign", (0.0, 1.5, 2.2), colour=(0.6, 0.95, 1.0), lumens=7000, radius=7.0)
    cbox((-1.5, 0.5, 0.0), (1.5, 0.95, 1.0))
    cbox((-1.5, -0.9, 0.0), (1.5, -0.8, 2.5))


@block("prop", "free", tags=("street", "green"))
def planter():
    """A terraced sci-fi architectural planter: cantilevered dark plinth, clipped two-tier basin with perimeter light trim, and layered faceted foliage clusters."""
    # Cantilevered architectural plinth feet
    for f in (-0.72, 0.72):
        profile([(-0.30, 0.0), (0.30, 0.0), (0.26, 0.14), (-0.26, 0.14)], f - 0.14, f + 0.14, "k_frame", kind="trim")
    # Terraced two-tier clipped basin
    loft_solid([[(f, r, 0.12) for f, r in clipped(-0.96, 0.96, -0.38, 0.38, 0.16)],
                [(f, r, 0.24) for f, r in clipped(-1.04, 1.04, -0.45, 0.45, 0.18)],
                [(f, r, 0.50) for f, r in clipped(-1.04, 1.04, -0.45, 0.45, 0.18)]], "k_wall2", kind="plate")
    # Upper stepped collar rim with recessed perimeter glow channel
    loft_solid([[(f, r, 0.50) for f, r in clipped(-0.98, 0.98, -0.41, 0.41, 0.16)],
                [(f, r, 0.56) for f, r in clipped(-0.98, 0.98, -0.41, 0.41, 0.16)]], "k_dark", kind="raw")
    loft_solid([[(f, r, 0.56) for f, r in clipped(-1.02, 1.02, -0.44, 0.44, 0.17)],
                [(f, r, 0.64) for f, r in clipped(-0.96, 0.96, -0.40, 0.40, 0.16)]], "k_wall", kind="trim")
    for side in (-1.0, 1.0):
        strip((-0.78, side * 0.45, 0.42), (0.78, side * 0.45, 0.42), width=0.028, slot="k_sign", out=(0.0, side, 0.0))
    # Terraced soil bed & inner raised planter shelf
    box((-0.88, -0.32, 0.56), (0.88, 0.32, 0.62), "k_soil", kind="raw")
    box((-0.44, -0.24, 0.62), (0.44, 0.24, 0.72), "k_wall2", kind="trim")
    box((-0.38, -0.19, 0.70), (0.38, 0.19, 0.74), "k_soil", kind="raw")
    # Stylized layered sci-fi foliage: angled radiating fronds + multi-tier faceted architectural shrub tufts
    def shrub_cluster(cx, cy, base_u, height, spread, blades, twist=0.0):
        # Woody/dark core stem
        octa((cx, cy), spread * 0.14, base_u - 0.02, base_u + height * 0.55, "k_wood", kind="raw", n=6)
        # Radiating angled leaf blades / fronds in two tiers
        for tier, (u_frac, s_mul, tilt, n_b, h_mul) in enumerate(((0.18, 1.05, 0.58, blades, 0.62), (0.46, 0.72, 0.34, max(5, blades - 1), 0.78))):
            for i in range(n_b):
                ang = twist + tier * 0.45 + 2.0 * math.pi * i / n_b + (i % 2) * 0.12
                ca, sa = math.cos(ang), math.sin(ang)
                bl = spread * s_mul * (0.88 + 0.24 * ((i * 3 + tier) % 3) / 2.0)
                bh = height * h_mul * (0.85 + 0.25 * ((i + tier) % 2))
                w = bl * 0.34
                # Tapered angled frond blade (base -> mid arch -> pointed tip)
                sx, sy = -sa, ca
                p0 = (cx, cy, base_u + height * u_frac)
                p1 = (cx + ca * bl * 0.58, cy + sa * bl * 0.58, base_u + height * u_frac + bh * (1.0 - tilt * 0.45))
                p2 = (cx + ca * bl, cy + sa * bl, base_u + height * u_frac + bh * (1.0 - tilt))
                thick = 0.028
                rings = [
                    [(p0[0] - sx * w * 0.35, p0[1] - sy * w * 0.35, p0[2] - thick),
                     (p0[0] + sx * w * 0.35, p0[1] + sy * w * 0.35, p0[2] - thick),
                     (p0[0] + sx * w * 0.35, p0[1] + sy * w * 0.35, p0[2] + thick),
                     (p0[0] - sx * w * 0.35, p0[1] - sy * w * 0.35, p0[2] + thick)],
                    [(p1[0] - sx * w, p1[1] - sy * w, p1[2] - thick * 0.8),
                     (p1[0] + sx * w, p1[1] + sy * w, p1[2] - thick * 0.8),
                     (p1[0] + sx * w, p1[1] + sy * w, p1[2] + thick * 0.8),
                     (p1[0] - sx * w, p1[1] - sy * w, p1[2] + thick * 0.8)],
                    [(p2[0] - sx * 0.015, p2[1] - sy * 0.015, p2[2] - 0.01),
                     (p2[0] + sx * 0.015, p2[1] + sy * 0.015, p2[2] - 0.01),
                     (p2[0] + sx * 0.015, p2[1] + sy * 0.015, p2[2] + 0.01),
                     (p2[0] - sx * 0.015, p2[1] - sy * 0.015, p2[2] + 0.01)],
                ]
                loft_solid(rings, "k_plant", kind="raw")
        # Upright central architectural crown shoot
        octa_rings((cx, cy), [(base_u + height * 0.45, spread * 0.14), (base_u + height * 0.78, spread * 0.24), (base_u + height * 1.04, 0.02)], "k_plant", kind="raw", n=6)

    shrub_cluster(0.0, 0.0, 0.74, 0.78, 0.38, blades=7, twist=0.2)
    shrub_cluster(-0.62, 0.04, 0.62, 0.56, 0.30, blades=6, twist=0.8)
    shrub_cluster(0.62, -0.04, 0.62, 0.52, 0.29, blades=6, twist=1.4)
    cbox((-1.04, -0.45, 0.0), (1.04, 0.45, 0.66))


@block("prop", "free", tags=("street",))
def bollard():
    """A marker post with a ring of light."""
    octa_rings((0.0, 0.0), [(0.0, 0.16), (0.1, 0.16), (0.2, 0.1), (0.7, 0.1), (0.9, 0.06)], "k_frame")
    octa((0.0, 0.0), 0.105, 0.55, 0.62, "k_sign", kind="raw")
    cbox((-0.1, -0.1, 0.0), (0.1, 0.1, 0.9))


@block("prop", "free", tags=("sign",))
def sign_pylon():
    """A sign standing on its own: a tall clipped board alight, read from +R."""
    profile([(-0.18, 0.0), (0.18, 0.0), (0.12, 0.3), (0.1, 4.0), (0.02, 4.2), (-0.1, 4.2), (-0.12, 0.3)], -0.6, 0.6, "k_wall2")
    loft_solid([[(f, 0.1, u) for f, u in clipped(-0.5, 0.5, 1.1, 3.9, 0.14)], [(f, 0.112, u) for f, u in clipped(-0.5, 0.5, 1.1, 3.9, 0.14)]], "k_dark", kind="raw")
    # What it says: a mark at its head, lines of writing under it, a bar of another colour at its foot.
    loft_solid([[(f, 0.112, u) for f, u in clipped(-0.3, 0.3, 3.1, 3.7, 0.16)], [(f, 0.12, u) for f, u in clipped(-0.3, 0.3, 3.1, 3.7, 0.16)]], "k_sign", kind="raw")
    loft_solid([[(f, 0.12, u) for f, u in clipped(-0.17, 0.17, 3.23, 3.57, 0.09)], [(f, 0.124, u) for f, u in clipped(-0.17, 0.17, 3.23, 3.57, 0.09)]], "k_dark", kind="raw")
    # This common pylon remains valid across different ports.
    for word, base, pitch, material in (("PORT", 2.595, .034, "k_sign"),
                                        ("LOCAL", 2.264, .023, "k_panel"),
                                        ("TRADE", 1.956, .023, "k_panel")):
        text(word, (0., .112, base), (1., 0., 0.), (0., 0., 1.), pitch, material,
             depth=.008, sink=.003)
    for f in (-.166, 0., .166):
        loft_solid([[(f+x, r, 1.654+z) for x, z in ((-.042, 0.), (.0, .06),
                    (.042, .0), (.0, -.06))] for r in (.112, .12)], "k_sign", kind="raw")
    box((-0.38, 0.112, 1.24), (0.38, 0.12, 1.32), "k_beacon", kind="raw")
    strip((-0.45, 0.14, 0.5), (0.45, 0.14, 0.5), width=0.03, slot="k_lamp")
    note_light("sign", (0.0, 0.9, 2.6), colour=(0.6, 0.95, 1.0), lumens=6000, radius=8.0)
    cbox((-0.6, -0.18, 0.0), (0.6, 0.18, 4.2))


@block("prop", "edge", tags=("sign", "wall_sign"))
def sign_blade():
    """A blade sign standing out from a wall, alight on both faces."""
    profile([(0.3, 2.45), (1.5, 2.45), (1.6, 2.55), (1.6, 3.35), (1.5, 3.45), (0.3, 3.3)], -0.05, 0.05, "k_trim")
    for side in (-1.0, 1.0):
        loft_solid([[(side * 0.05, r, u) for r, u in clipped(0.5, 1.5, 2.56, 3.3, 0.08)], [(side * 0.062, r, u) for r, u in clipped(0.5, 1.5, 2.56, 3.3, 0.08)]], "k_dark", kind="raw")
        # The same header reads from both sides of the projecting blade.
        for title, base, pitch, ink in (("OPEN", 2.945, .034, "k_sign"),
                                         ("LOCAL", 2.696, .019, "k_panel")):
            text(title, (side*.062, 1., base), (0., -side, 0.), (0., 0., 1.),
                 pitch, ink, depth=.008, sink=.003)
    note_light("sign", (0.4, 1.0, 2.9), colour=(0.6, 0.95, 1.0), lumens=3500, radius=6.0)


@block("prop", "edge", tags=("fence",))
def fence():
    """Four metres of perimeter: two emitter posts and the field between them, drawn as bars of light."""
    for f in (-HALF, HALF):
        octa_rings((f, 0.0), [(0.0, 0.2), (0.15, 0.2), (0.3, 0.1), (2.2, 0.08), (2.3, 0.13), (2.45, 0.13)], "k_frame")
        octa((f, 0.0), 0.085, 2.45, 2.55, "k_beacon", kind="raw")
    for u in (0.5, 1.2, 1.9):
        box((-HALF + 0.1, -0.012, u - 0.012), (HALF - 0.1, 0.012, u + 0.012), "k_sign", kind="raw")
        for f in (-HALF + 0.1, HALF - 0.1):
            box((f - 0.04, -0.05, u - 0.05), (f + 0.04, 0.05, u + 0.05), "k_dark", kind="raw")
    cbox((-HALF, -0.06, 0.0), (HALF, 0.06, 2.3))


@block("prop", "edge", cells=2, tags=("fence", "gate"))
def fence_gate():
    """A gateway eight metres wide: two heavy pylons, lamps on their heads, the field between them down."""
    for f in (-M, M):
        octa_rings((f, 0.0), [(0.0, 0.5), (0.3, 0.5), (0.6, 0.3), (3.2, 0.26), (3.4, 0.36), (3.7, 0.36)], "k_frame")
        octa((f, 0.0), 0.2, 3.7, 3.86, "k_lamp", kind="raw")
        side = 1.0 if f < 0 else -1.0
        strip((f + side * 0.27, 0.0, 0.9), (f + side * 0.27, 0.0, 2.9), width=0.04, slot="k_sign", out=(side, 0.0, 0.0))
        for i in range(3):
            box((f - 0.2, 0.3, 0.9 + i * 0.3), (f + 0.2, 0.312, 1.05 + i * 0.3), "k_hazard", kind="raw")
        cbox((f - 0.4, -0.4, 0.0), (f + 0.4, 0.4, 3.7))
    box((-M, -0.15, -0.01), (M, 0.15, 0.015), "k_metal", kind="raw")
    note_light("gate_lamp", (0.0, 0.0, 3.6), lumens=24000, radius=14.0)


@block("prop", "edge", tags=("barrier",))
def barricade():
    """Four metres of armoured barricade: two clipped slabs, hazard-banded, a marker lamp on each."""
    for f0 in (-HALF, 0.0):
        profile([(-0.34, 0.0), (0.34, 0.0), (0.3, 0.3), (0.12, 0.95), (-0.12, 0.95), (-0.3, 0.3)], f0 + 0.04, f0 + 1.96, "k_wall2")
        for side in (-1.0, 1.0):
            hexa([(f0 + 0.3, side * 0.3, 0.32), (f0 + 1.7, side * 0.3, 0.32), (f0 + 1.7, side * 0.31, 0.32), (f0 + 0.3, side * 0.31, 0.32),
                  (f0 + 0.3, side * 0.245, 0.52), (f0 + 1.7, side * 0.245, 0.52), (f0 + 1.7, side * 0.255, 0.52), (f0 + 0.3, side * 0.255, 0.52)], "k_hazard", kind="raw")
        octa((f0 + 1.0, 0.0), 0.05, 0.95, 1.0, "k_beacon", kind="raw")
    cbox((-HALF, -0.34, 0.0), (HALF, 0.34, 0.95))


# ----------------------------------------------------------------------------------------------
# WORKS: the plant of a mine, a refinery, a yard. It runs on energies, not smoke: containment, cold, fields
# and beams. Each stands on the ground with its middle at the origin.
# ----------------------------------------------------------------------------------------------

def coil_ring(centre, radius, u, slot="k_frame", thick=0.16, tall=0.3, n=8, lit=None):
    """A field coil round a vessel: a heavy eight-sided ring, a line of light round it if `lit`."""
    outer = [(centre[0] + (radius + thick) * math.cos(math.pi / n + 2 * math.pi * i / n), centre[1] + (radius + thick) * math.sin(math.pi / n + 2 * math.pi * i / n), u) for i in range(n)]
    inner = [(centre[0] + (radius - 0.02) * math.cos(math.pi / n + 2 * math.pi * i / n), centre[1] + (radius - 0.02) * math.sin(math.pi / n + 2 * math.pi * i / n), u) for i in range(n)]
    ring_frame(outer, inner, (0.0, 0.0, tall), slot, kind="plate")
    if lit:
        glow = [(centre[0] + (radius + thick + 0.012) * math.cos(math.pi / n + 2 * math.pi * i / n), centre[1] + (radius + thick + 0.012) * math.sin(math.pi / n + 2 * math.pi * i / n), u + tall * 0.4) for i in range(n)]
        ring_frame(glow, outer_at(outer, u + tall * 0.4), (0.0, 0.0, tall * 0.2), lit, kind="raw")


def outer_at(ring, u):
    return [(p[0], p[1], u) for p in ring]


def strut_leg(top, footpoint, slot="k_frame", width=0.3):
    """A raking leg from a point on a vessel down to a foot on the ground."""
    t, b = Vector(top), Vector(footpoint)
    side = Vector((-(b - t).y, (b - t).x, 0.0))
    side = side.normalized() * (width / 2) if side.length > 1e-6 else Vector((width / 2, 0, 0))
    out = Vector((b.x - t.x, b.y - t.y, 0.0))
    out = out.normalized() * (width * 0.6) if out.length > 1e-6 else Vector((0, width * 0.6, 0))
    hexa([b - side - out, b + side - out, b + side + out, b - side + out,
          t - side * 0.7 - out * 0.7, t + side * 0.7 - out * 0.7, t + side * 0.7 + out * 0.7, t - side * 0.7 + out * 0.7], slot, kind="plate")
    octa((b.x, b.y), width * 1.1, b.z - 0.02, b.z + 0.12, "k_dark", kind="raw")


@block("works", "free", tags=("tank", "big"))
def cryo_tank():
    """A cryogenic capsule nine metres high: banded, clamped in three raking legs, a gauge of light up its side."""
    R = 2.4
    octa((0.0, 0.0), R + 0.7, 0.0, 0.25, "k_base", kind="plate", n=12)
    octa_rings((0.0, 0.0), [(0.6, R * 0.5), (1.4, R), (7.2, R), (8.3, R * 0.62), (8.7, R * 0.3), (9.0, R * 0.3)], "k_tank", n=12)
    for u in (2.2, 4.2, 6.2):
        coil_ring((0.0, 0.0), R, u, thick=0.1, tall=0.22, n=12)
    for ang in (30.0, 150.0, 270.0):
        a = math.radians(ang)
        strut_leg((R * 0.95 * math.cos(a), R * 0.95 * math.sin(a), 3.4), ((R + 1.5) * math.cos(a), (R + 1.5) * math.sin(a), 0.25), width=0.5)
    a = math.radians(90.0)
    for i in range(8):
        u = 1.7 + i * 0.6
        if abs(u - 2.3) < 0.25 or abs(u - 4.3) < 0.25 or abs(u - 6.3) < 0.25:
            continue
        box((-0.07, R * math.cos(math.pi / 12) - 0.01, u), (0.07, R * math.cos(math.pi / 12) + 0.03, u + 0.42), "k_sign", kind="raw")
    octa((0.0, 0.0), 0.5, 9.0, 9.3, "k_frame", kind="plate", n=8)
    pipe([(0.0, -R * 0.6, 8.2), (0.0, -R - 0.5, 8.2), (0.0, -R - 0.5, 0.4)], 0.14, "k_pipe", n=8)
    box((-0.4, -R - 0.9, 0.25), (0.4, -R - 0.2, 1.2), "k_wall2", kind="plate")
    status(0.0, 0.9, -R - 0.2 - 0.72, "k_sign")
    cprism([(R * math.cos(math.radians(a2)), R * math.sin(math.radians(a2)), 0.0) for a2 in range(0, 360, 45)], (0, 0, 9.0))


@block("works", "free", tags=("tank",))
def cell_bank():
    """Three storage capsules lying in a cradle, a manifold across their ends, tell-tales along each."""
    for f in (-2.4, 2.4):
        profile([(-2.7, 0.0), (2.7, 0.0), (2.5, 0.5), (-2.5, 0.5)], f - 0.15, f + 0.15, "k_frame")
    for r in (-1.7, 0.0, 1.7):
        octa_rings_f(-3.6, 3.6, 1.3, 0.8, "k_tank", cap=0.6, r=r)
        for f in (-2.4, 0.0, 2.4):
            octa_f(f - 0.07, f + 0.07, 1.3, 0.86, "k_frame", r=r)
        strip((-1.6, r + 0.8 * math.cos(math.pi / 8), 1.3), (1.6, r + 0.8 * math.cos(math.pi / 8), 1.3), width=0.05, slot="k_sign") if r > 1.0 else None
        box((-1.2, r - 0.05, 2.04), (1.2, r + 0.05, 2.07), "k_sign", kind="raw")
        pipe([(3.6, r, 1.3), (4.0, r, 1.3)], 0.1, "k_pipe", n=8, kind="raw")
    pipe([(4.0, -1.9, 1.3), (4.0, 1.9, 1.3), (4.0, 1.9, 0.15)], 0.13, "k_pipe", n=8)
    cbox((-3.6, -2.6, 0.0), (4.1, 2.6, 2.1))


@block("works", "free", tags=("tank", "big", "landmark"))
def containment():
    """A containment sphere seven metres through, held in an equatorial coil on four raking legs: what the works makes, glowing through its ports."""
    R, mid = 3.4, 5.0
    octa((0.0, 0.0), 2.0, 0.0, 0.3, "k_base", kind="plate")
    ball((0.0, 0.0, mid), R, "k_tank", n=16, kind="plate")
    coil_ring((0.0, 0.0), R - 0.05, mid - 0.3, thick=0.5, tall=0.6, lit="k_flame")
    for u, rad in ((mid + 2.2, R * 0.77), (mid - 2.2, R * 0.77)):
        coil_ring((0.0, 0.0), rad, u - 0.1, thick=0.14, tall=0.2)
    for i in range(4):
        a = math.radians(45.0 + 90.0 * i)
        strut_leg(((R + 0.3) * math.cos(a), (R + 0.3) * math.sin(a), mid - 0.2), ((R + 2.2) * math.cos(a), (R + 2.2) * math.sin(a), 0.0), width=0.6)
        b = math.radians(90.0 * i)
        with placed(((R - 0.12) * math.cos(b), (R - 0.12) * math.sin(b), mid + 1.2), forward=(-math.sin(b), math.cos(b), 0.0)):
            loft_solid([[(f, 0.0, z) for f, z in clipped(-0.4, 0.4, -0.3, 0.3, 0.14)], [(f, 0.22, z) for f, z in clipped(-0.4, 0.4, -0.3, 0.3, 0.14)]], "k_frame", kind="plate")
            loft_solid([[(f, 0.22, z) for f, z in clipped(-0.28, 0.28, -0.18, 0.18, 0.08)], [(f, 0.235, z) for f, z in clipped(-0.28, 0.28, -0.18, 0.18, 0.08)]], "k_flame", kind="raw")
    octa_rings((0.0, 0.0), [(0.3, 1.2), (mid - R + 0.3, 0.8)], "k_frame")
    octa_rings((0.0, 0.0), [(mid + R - 0.2, 0.9), (mid + R + 0.5, 0.7), (mid + R + 0.7, 0.3)], "k_frame")
    octa((0.0, 0.0), 0.1, mid + R + 0.7, mid + R + 0.86, "k_beacon", kind="raw")
    note_light("glow", (0.0, 0.0, mid), colour=(1.0, 0.6, 0.25), lumens=120000, radius=26.0)
    cprism([(R * 0.9 * math.cos(math.radians(a2)), R * 0.9 * math.sin(math.radians(a2)), 0.0) for a2 in range(0, 360, 45)], (0, 0, mid + R))


@block("works", "free", tags=("silo",))
def hopper_silo():
    """A hopper silo twelve metres high: a faceted bin on four legs, its chute lit, level lamps up its face."""
    octa_rings((0.0, 0.0), [(1.3, 0.45), (3.6, 2.2), (10.2, 2.2), (11.2, 1.5), (11.6, 1.5)], "k_tank", n=8)
    for u in (5.6, 8.0):
        coil_ring((0.0, 0.0), 2.2, u, thick=0.08, tall=0.2)
    for i in range(4):
        a = math.radians(45.0 + 90.0 * i)
        strut_leg((2.0 * math.cos(a), 2.0 * math.sin(a), 4.2), (2.9 * math.cos(a), 2.9 * math.sin(a), 0.0), width=0.4)
    octa((0.0, 0.0), 0.5, 0.95, 1.35, "k_frame", kind="plate")
    octa((0.0, 0.0), 0.36, 0.93, 0.95, "k_flame", kind="raw")
    for i in range(6):
        box((-0.12, 2.2 * math.cos(math.pi / 8), 4.3 + i * 0.95), (0.12, 2.2 * math.cos(math.pi / 8) + 0.02, 4.9 + i * 0.95), "k_sign" if i < 4 else "k_dark", kind="raw")
    cprism([(2.2 * math.cos(math.radians(a2)), 2.2 * math.sin(math.radians(a2)), 2.8) for a2 in range(0, 360, 45)], (0, 0, 8.8))
    for i in range(4):
        a = math.radians(45.0 + 90.0 * i)
        cbox((2.5 * math.cos(a) - 0.25, 2.5 * math.sin(a) - 0.25, 0.0), (2.5 * math.cos(a) + 0.25, 2.5 * math.sin(a) + 0.25, 4.0))


@block("works", "free", cells=2, tags=("pipes",))
def conduit_bridge():
    """Eight metres of conduit bridge along F: a sealed trunk on raking pylons five metres up, a line of light along it."""
    for f in (-M + 0.3, M - 0.3):
        for side in (-1.0, 1.0):
            hexa([(f - 0.14, side * 2.0, 0.0), (f + 0.14, side * 2.0, 0.0), (f + 0.14, side * 1.6, 0.0), (f - 0.14, side * 1.6, 0.0),
                  (f - 0.1, side * 1.1, 4.3), (f + 0.1, side * 1.1, 4.3), (f + 0.1, side * 0.8, 4.3), (f - 0.1, side * 0.8, 4.3)], "k_frame", kind="plate")
            octa((f, side * 1.8), 0.4, -0.04, 0.12, "k_dark", kind="raw")
            cbox((f - 0.15, side * 1.4 - 0.4, 0.0), (f + 0.15, side * 1.4 + 0.4, 4.3))
        box((f - 0.12, -1.3, 4.2), (f + 0.12, 1.3, 4.45), "k_frame", kind="plate")
    profile([(-1.0, 4.45), (1.0, 4.45), (1.25, 4.7), (1.25, 5.5), (1.0, 5.75), (-1.0, 5.75), (-1.25, 5.5), (-1.25, 4.7)], -M, M, "k_tank")
    for f in (-M + 0.02, -1.4, 1.25, M - 0.17):
        profile([(-1.05, 4.4), (1.05, 4.4), (1.31, 4.68), (1.31, 5.52), (1.05, 5.8), (-1.05, 5.8), (-1.31, 5.52), (-1.31, 4.68)], f, f + 0.15, "k_frame")
    for side in (-1.0, 1.0):
        strip((-M + 0.4, side * 1.25, 5.1), (-1.6, side * 1.25, 5.1), width=0.06, slot="k_sign", out=(0.0, side, 0.0))
        strip((1.6, side * 1.25, 5.1), (M - 0.4, side * 1.25, 5.1), width=0.06, slot="k_sign", out=(0.0, side, 0.0))
        plate(-1.1, 1.1, 4.8, 5.4, 1.25, "k_wall2", cut=0.1, proud=0.03) if side > 0 else None
    for r, rad in ((-0.5, 0.16), (0.1, 0.11), (0.6, 0.2)):
        octa_f(-M, M, 5.75 + rad, rad, "k_pipe" if r else "k_metal", r=r)
    cbox((-M, -1.3, 4.2), (M, 1.3, 6.1))


@block("works", "free", tags=("pipes",))
def conduit_drop():
    """Where a conduit comes down to the ground: a faceted riser, a valve housing with its lamps, a stub out along +F."""
    profile([(-0.6, 0.0), (0.6, 0.0), (0.75, 0.2), (0.75, 5.6), (0.6, 5.8), (-0.6, 5.8), (-0.75, 5.6), (-0.75, 0.2)], -0.7, 0.7, "k_tank")
    for u in (1.4, 3.0, 4.6):
        box((-0.76, -0.82, u), (0.76, 0.82, u + 0.14), "k_frame", kind="plate")
    box((0.7, -0.6, 0.3), (1.6, 0.6, 1.5), "k_wall2", kind="plate")
    plate(-0.5, 0.5, 0.42, 1.38, 1.6, "k_wall", cut=0.1, proud=0.02) if False else None
    with placed((1.6, 0.0, 0.0), forward=(0.0, -1.0, 0.0)):
        plate(-0.5, 0.5, 0.42, 1.38, 0.0, "k_wall", cut=0.1, proud=0.025)
        status(-0.25, 1.15, 0.03, "k_sign")
        status(0.0, 1.15, 0.03, "k_sign")
        status(0.25, 1.15, 0.03, "k_beacon")
    octa_f(1.6, 2.0, 0.8, 0.3, "k_pipe")
    strip((0.0, 0.75, 1.7), (0.0, 0.75, 4.4), width=0.05, slot="k_sign")
    cbox((-0.7, -0.75, 0.0), (0.7, 0.75, 5.8))
    cbox((0.7, -0.6, 0.0), (2.0, 0.6, 1.5))


@block("works", "free", tags=("still", "tall", "landmark"))
def refinery_core():
    """A refining core twenty-four metres high: stacked faceted stages narrowing upward, each in its coil, light running up its seams, a field emitter at its head."""
    octa((0.0, 0.0), 3.0, 0.0, 0.4, "k_base", kind="plate")
    stages = [(0.4, 2.3), (5.0, 2.3), (5.6, 1.9), (11.0, 1.9), (11.6, 1.5), (17.0, 1.5), (17.6, 1.1), (21.5, 1.1), (22.3, 0.6), (23.2, 0.6)]
    octa_rings((0.0, 0.0), stages, "k_tank")
    for u, rad in ((5.0, 2.3), (11.0, 1.9), (17.0, 1.5), (21.5, 1.1)):
        coil_ring((0.0, 0.0), rad + 0.1, u - 0.15, thick=0.34, tall=0.9, lit="k_flame" if u < 20 else None)
    for u0, u1, rad in ((1.0, 4.4, 2.3), (6.4, 10.4, 1.9), (12.4, 16.4, 1.5), (18.2, 21.0, 1.1)):
        for k in (0, 2, 4, 6):
            a = math.radians(45.0 * k)
            c, s = math.cos(a), math.sin(a)
            reach = rad * math.cos(math.pi / 8)
            with placed((reach * c, reach * s, 0.0), forward=(-s, c, 0.0)):
                strip((0.0, 0.0, u0), (0.0, 0.0, u1), width=0.07, slot="k_sign")
                if k in (0, 4):
                    plate(-0.5, 0.5, u0 + 0.3, u0 + 1.5, 0.0, "k_wall2", cut=0.12, proud=0.04)
    # Its head: a crown of emitter vanes about a glowing throat.
    octa((0.0, 0.0), 0.42, 23.2, 23.5, "k_flame", kind="raw")
    for k in range(4):
        a = math.radians(45.0 + 90.0 * k)
        c, s = math.cos(a), math.sin(a)
        with placed((0.55 * c, 0.55 * s, 22.4), forward=(c, s, 0.0)):
            profile([(-0.05, 0.0), (0.05, 0.0), (0.05, 2.4), (-0.05, 2.4)], 0.0, 0.5, "k_frame", kind="trim")
            profile([(-0.04, 2.4), (0.04, 2.4), (0.04, 3.2), (-0.04, 3.2)], -0.1, 0.3, "k_frame", kind="trim")
    # Feed and draw-off: two faceted trunks down its flanks to housings at the foot.
    for side, slot in ((1.0, "k_pipe"), (-1.0, "k_metal")):
        pipe([(0.0, side * 1.4, 12.0), (0.0, side * 3.2, 12.0), (0.0, side * 3.2, 1.6)], 0.22, slot, n=8)
        profile([(side * 2.4, 0.0), (side * 4.0, 0.0), (side * 4.0, 1.4), (side * 3.7, 1.7), (side * 2.4, 1.7)] if side > 0 else
                [(side * 4.0, 0.0), (side * 2.4, 0.0), (side * 2.4, 1.7), (side * 3.7, 1.7), (side * 4.0, 1.4)], -0.9, 0.9, "k_wall2")
        cbox((-0.9, min(side * 2.4, side * 4.0), 0.0), (0.9, max(side * 2.4, side * 4.0), 1.7))
    octa((0.0, 0.0), 0.1, 25.6, 25.76, "k_beacon", kind="raw")
    note_light("glow", (0.0, 3.0, 8.0), colour=(1.0, 0.6, 0.25), lumens=90000, radius=24.0)
    note_light("beacon", (0.0, 0.0, 26.0), colour=(1.0, 0.1, 0.05), lumens=4000, radius=10.0)
    cprism([(2.4 * math.cos(math.radians(a2)), 2.4 * math.sin(math.radians(a2)), 0.0) for a2 in range(0, 360, 45)], (0, 0, 23.2))


@block("works", "free", tags=("stack", "tall"))
def plasma_vent():
    """A plasma vent twenty-six metres high: a slim faceted mast in three bracing fins, a column of blue fire held over its mouth by ring emitters."""
    octa((0.0, 0.0), 1.6, 0.0, 0.3, "k_base", kind="plate")
    octa_rings((0.0, 0.0), [(0.3, 0.7), (2.0, 0.45), (22.0, 0.3), (22.6, 0.5), (23.2, 0.5)], "k_frame")
    for k in range(3):
        a = math.radians(90.0 + 120.0 * k)
        c, s = math.cos(a), math.sin(a)
        with placed((0.0, 0.0, 0.0), forward=(-s, c, 0.0)):
            profile([(0.3, 0.3), (3.6, 0.3), (3.6, 0.7), (0.34, 13.0), (0.3, 13.0)], -0.07, 0.07, "k_frame")
        cbox((2.0 * c - 0.3, 2.0 * s - 0.3, 0.0), (2.0 * c + 0.3, 2.0 * s + 0.3, 3.0))
    for u in (23.6, 24.6, 25.6):
        coil_ring((0.0, 0.0), 0.7, u, thick=0.12, tall=0.16, lit="k_sign")
        for k in range(4):
            a = math.radians(45.0 + 90.0 * k)
            bar((0.45 * math.cos(a), 0.45 * math.sin(a), 23.2), (0.8 * math.cos(a), 0.8 * math.sin(a), u), 0.04, 0.04, "k_frame", kind="raw")
    octa_rings((0.0, 0.0), [(23.2, 0.3), (24.5, 0.42), (26.4, 0.3), (28.5, 0.0001)], "k_plasma", kind="raw")
    strip((0.0, 0.42, 3.0), (0.0, 0.31, 20.0), width=0.05, slot="k_sign")
    note_light("flare", (0.0, 0.0, 26.0), colour=(0.45, 0.7, 1.0), lumens=400000, radius=60.0)
    cbox((-0.6, -0.6, 0.0), (0.6, 0.6, 23.0))


@block("works", "free", cells=2, tags=("cooler",))
def radiator_array():
    """A bank of radiator fins eight metres long: tall clipped vanes glowing dull at their roots, on a trunk between two end housings."""
    profile([(-0.9, 0.0), (0.9, 0.0), (1.0, 0.3), (0.6, 0.9), (-0.6, 0.9), (-1.0, 0.3)], -M + 0.2, M - 0.2, "k_wall2")
    for f in (-M + 0.2, M - 1.1):
        profile([(-1.2, 0.0), (1.2, 0.0), (1.2, 1.3), (0.9, 1.6), (-0.9, 1.6), (-1.2, 1.3)], f, f + 0.9, "k_frame")
        status(f + 0.45, 1.0, 1.2, "k_sign")
    for i in range(9):
        f = -2.6 + i * 0.65
        loft_solid([[(f - 0.04, r, u) for r, u in [(-1.9, 0.9), (1.9, 0.9), (2.1, 1.2), (2.1, 5.2), (1.7, 5.6), (-1.7, 5.6), (-2.1, 5.2), (-2.1, 1.2)]],
                    [(f + 0.04, r, u) for r, u in [(-1.9, 0.9), (1.9, 0.9), (2.1, 1.2), (2.1, 5.2), (1.7, 5.6), (-1.7, 5.6), (-2.1, 5.2), (-2.1, 1.2)]]], "k_metal", kind="trim")
        box((f - 0.05, -1.2, 0.92), (f + 0.05, 1.2, 1.5), "k_flame", kind="raw")
    octa_f(-M + 1.0, M - 1.0, 3.2, 0.3, "k_pipe")
    note_light("glow", (0.0, 2.6, 1.6), colour=(1.0, 0.5, 0.2), lumens=30000, radius=12.0)
    cbox((-M + 0.2, -2.1, 0.0), (M - 0.2, 2.1, 5.6))


def tube(rise):
    """Eight metres of sealed conveyor along F: an eight-sided tube on raking pylons, rings of light where its sections join."""
    base = 4.0

    def at(f):
        return base + rise * (f + M) / (2 * M)
    rings = []
    for f in (-M, M):
        rings.append([(f, 0.75 * math.cos(math.pi / 8 + math.pi / 4 * i), at(f) + 0.75 * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)])
    loft_solid(rings, "k_tank", kind="plate")
    for f in (-M + 0.1, 0.0, M - 0.1):
        loft_solid([[(f - 0.1, 0.82 * math.cos(math.pi / 8 + math.pi / 4 * i), at(f) + 0.82 * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)],
                    [(f + 0.1, 0.82 * math.cos(math.pi / 8 + math.pi / 4 * i), at(f) + 0.82 * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)]], "k_frame", kind="plate")
        loft_solid([[(f - 0.03, 0.84 * math.cos(math.pi / 8 + math.pi / 4 * i), at(f) + 0.84 * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)],
                    [(f + 0.03, 0.84 * math.cos(math.pi / 8 + math.pi / 4 * i), at(f) + 0.84 * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)]], "k_sign", kind="raw")
    for f in (-2.0, 2.0):
        box((f - 0.5, 0.69, at(f) - 0.2), (f + 0.5, 0.71, at(f) + 0.2), "glass", kind="raw")
        box((f - 0.5, 0.6, at(f) - 0.2), (f + 0.5, 0.62, at(f) + 0.2), "k_stock", kind="raw")
    for f in (-M + 0.8, M - 0.8):
        for side in (-1.0, 1.0):
            hexa([(f - 0.14, side * 1.9, 0.0), (f + 0.14, side * 1.9, 0.0), (f + 0.14, side * 1.5, 0.0), (f - 0.14, side * 1.5, 0.0),
                  (f - 0.1, side * 0.75, at(f) - 0.5), (f + 0.1, side * 0.75, at(f) - 0.5), (f + 0.1, side * 0.5, at(f) - 0.5), (f - 0.1, side * 0.5, at(f) - 0.5)], "k_frame", kind="plate")
            octa((f, side * 1.7), 0.38, -0.04, 0.12, "k_dark", kind="raw")
            cbox((f - 0.15, side * 1.2 - 0.4, 0.0), (f + 0.15, side * 1.2 + 0.4, at(f) - 0.5))
        box((f - 0.12, -0.8, at(f) - 0.95), (f + 0.12, 0.8, at(f) - 0.6), "k_frame", kind="plate")
    chexa([(-M, -0.75, at(-M) - 0.75), (-M, 0.75, at(-M) - 0.75), (-M, 0.75, at(-M) + 0.75), (-M, -0.75, at(-M) + 0.75),
           (M, -0.75, at(M) - 0.75), (M, 0.75, at(M) - 0.75), (M, 0.75, at(M) + 0.75), (M, -0.75, at(M) + 0.75)])


@block("works", "free", cells=2, tags=("conveyor",))
def tube_conveyor():
    """A sealed conveyor tube, level, four metres up."""
    tube(0.0)


@block("works", "free", cells=2, tags=("conveyor", "incline"))
def tube_conveyor_rise():
    """The same climbing: four metres up at its -F end, six and a half at its +F end."""
    tube(2.5)


@block("works", "free", tags=("hopper",))
def ore_processor():
    """An ore processor: a faceted mill on a heavy base, its feed throat on top, a furnace slit alight in its face, a discharge under it."""
    profile([(-2.4, 0.0), (2.4, 0.0), (2.4, 0.8), (2.0, 1.2), (-2.0, 1.2), (-2.4, 0.8)], -2.4, 2.4, "k_wall2")
    octa_rings((0.0, 0.0), [(1.2, 2.1), (5.4, 2.1), (6.4, 1.3), (7.0, 1.3), (7.6, 1.7)], "k_tank")
    coil_ring((0.0, 0.0), 2.1, 2.4, thick=0.16, tall=0.4)
    coil_ring((0.0, 0.0), 2.1, 4.6, thick=0.16, tall=0.4)
    reach = 2.1 * math.cos(math.pi / 8)
    loft_solid([[(f, reach + 0.0, u) for f, u in clipped(-0.7, 0.7, 3.0, 4.3, 0.2)], [(f, reach + 0.14, u) for f, u in clipped(-0.7, 0.7, 3.0, 4.3, 0.2)]], "k_frame", kind="plate")
    for i in range(4):
        box((-0.55, reach + 0.14, 3.15 + i * 0.27), (0.55, reach + 0.155, 3.3 + i * 0.27), "k_flame", kind="raw")
    octa((0.0, 0.0), 1.35, 7.55, 7.62, "k_stock", kind="raw")
    plate(-1.6, 1.6, 0.15, 0.75, 2.4, "k_wall", cut=0.14, proud=0.03)
    status(1.9, 0.5, 2.4, "k_sign")
    profile([(-0.7, 0.3), (0.7, 0.3), (0.5, 1.1), (-0.5, 1.1)], -3.4, -2.4, "k_frame")
    box((-3.3, -0.55, 0.32), (-2.45, 0.55, 0.36), "k_flame", kind="raw")
    note_light("glow", (0.0, 3.2, 3.6), colour=(1.0, 0.55, 0.2), lumens=50000, radius=16.0)
    cbox((-2.4, -2.4, 0.0), (2.4, 2.4, 1.2))
    cprism([(2.1 * math.cos(math.radians(a2)), 2.1 * math.sin(math.radians(a2)), 1.2) for a2 in range(0, 360, 45)], (0, 0, 6.4))


@block("works", "free", cells=2, tags=("mine", "tall", "landmark"))
def beam_rig():
    """A cutting rig over a shaft: four raking legs twenty metres high meeting in a head that carries the beam emitter, its beam down the shaft, a collar of light at the shaft's mouth."""
    top = 17.0
    for i in range(4):
        a = math.radians(45.0 + 90.0 * i)
        c, s = math.cos(a), math.sin(a)
        strut_leg((1.5 * c, 1.5 * s, top), (6.5 * c, 6.5 * s, 0.0), width=0.9)
        b = math.radians(45.0 + 90.0 * (i + 1))
        for t in (0.35, 0.68):
            reach = lerp(6.5, 1.5, t)
            bar((reach * c, reach * s, top * t), (reach * math.cos(b), reach * math.sin(b), top * t), 0.18, 0.22, "k_frame", kind="trim")
        cbox((5.2 * c - 0.6, 5.2 * s - 0.6, 0.0), (5.2 * c + 0.6, 5.2 * s + 0.6, 4.0))
    octa_rings((0.0, 0.0), [(top - 1.0, 1.4), (top - 0.4, 2.2), (top + 1.4, 2.2), (top + 2.2, 1.2), (top + 2.8, 1.2)], "k_wall2")
    coil_ring((0.0, 0.0), 2.2, top + 0.2, thick=0.14, tall=0.5, lit="k_sign")
    # The emitter, hung under the head, and its beam.
    octa_rings((0.0, 0.0), [(top - 4.2, 0.35), (top - 3.6, 0.8), (top - 1.0, 0.8)], "k_frame")
    for u in (top - 3.3, top - 2.5, top - 1.7):
        coil_ring((0.0, 0.0), 0.8, u, thick=0.12, tall=0.2, lit="k_plasma")
    octa((0.0, 0.0), 0.11, 0.2, top - 4.2, "k_plasma", kind="raw")
    # The shaft's collar.
    outer = [(3.0 * math.cos(math.pi / 8 + math.pi / 4 * i), 3.0 * math.sin(math.pi / 8 + math.pi / 4 * i), 0.0) for i in range(8)]
    inner = [(2.2 * math.cos(math.pi / 8 + math.pi / 4 * i), 2.2 * math.sin(math.pi / 8 + math.pi / 4 * i), 0.0) for i in range(8)]
    ring_frame(outer, inner, (0.0, 0.0, 0.7), "k_wall2", kind="plate")
    octa((0.0, 0.0), 2.2, -0.2, 0.1, "k_dark", kind="raw")
    octa((0.0, 0.0), 1.2, 0.1, 0.14, "k_plasma", kind="raw")
    glow_in = [(2.2 * math.cos(math.pi / 8 + math.pi / 4 * i), 2.2 * math.sin(math.pi / 8 + math.pi / 4 * i), 0.5) for i in range(8)]
    glow_out = [(2.26 * math.cos(math.pi / 8 + math.pi / 4 * i), 2.26 * math.sin(math.pi / 8 + math.pi / 4 * i), 0.5) for i in range(8)]
    ring_frame(glow_out, glow_in, (0.0, 0.0, 0.08), "k_sign", kind="raw")
    octa((0.0, 0.0), 0.12, top + 2.8, top + 2.96, "k_beacon", kind="raw")
    note_light("glow", (0.0, 0.0, 3.0), colour=(0.45, 0.7, 1.0), lumens=160000, radius=30.0)
    note_light("beacon", (0.0, 0.0, top + 3.2), colour=(1.0, 0.1, 0.05), lumens=4000, radius=10.0)
    cprism(outer, (0, 0, 0.7))
    cbox((-2.2, -2.2, top - 1.0), (2.2, 2.2, top + 2.8))


@block("works", "free", cells=2, tags=("power",))
def power_cell():
    """A power cell six metres long: a clipped housing on skids, cooling vanes along its back, its core showing through a slit, a bus trunk out of one end."""
    profile([(-1.3, 0.2), (1.3, 0.2), (1.5, 0.5), (1.5, 2.2), (1.1, 2.7), (-1.1, 2.7), (-1.5, 2.2), (-1.5, 0.5)], -3.0, 3.0, "k_wall2")
    for side in (-1.0, 1.0):
        profile([(side * 1.0, 0.0), (side * 1.4, 0.0), (side * 1.4, 0.2), (side * 1.0, 0.2)] if side > 0 else
                [(side * 1.4, 0.0), (side * 1.0, 0.0), (side * 1.0, 0.2), (side * 1.4, 0.2)], -3.2, 3.2, "k_frame")
    for f0 in (-2.7, -0.8, 1.1):
        plate(f0, f0 + 1.6, 0.6, 2.1, 1.5, "k_wall", cut=0.16, proud=0.035)
    loft_solid([[(f, 1.535, u) for f, u in clipped(-2.2, 2.2, 1.25, 1.45, 0.08)], [(f, 1.55, u) for f, u in clipped(-2.2, 2.2, 1.25, 1.45, 0.08)]], "k_flame", kind="raw")
    for i in range(10):
        f = -2.5 + i * 0.55
        profile([(-0.9, 2.7), (0.9, 2.7), (0.7, 3.3), (-0.7, 3.3)], f, f + 0.08, "k_metal", kind="trim")
    octa_f(3.0, 3.6, 1.3, 0.5, "k_frame")
    octa_f(3.6, 3.9, 1.3, 0.34, "k_pipe")
    with placed((-3.0, 0.0, 0.0), forward=(0.0, 1.0, 0.0)):
        plate(-0.9, 0.9, 0.7, 2.1, 0.0, "k_wall", cut=0.2, proud=0.03)
        box((-0.4, 0.03, 1.2), (0.4, 0.045, 1.7), "k_sign", kind="raw")
        status(0.65, 0.95, 0.03, "k_beacon")
    note_light("glow", (0.0, 2.4, 1.4), colour=(1.0, 0.6, 0.25), lumens=24000, radius=10.0)
    cbox((-3.0, -1.5, 0.0), (3.6, 1.5, 3.3))


@block("works", "free", cells=2, tags=("crane", "landmark"))
def cargo_lifter():
    """A cargo lifter: a bridge twelve metres across (along R) on two faceted legs nine high, a field grapple hanging from its carriage, a pod held under it."""
    span, top = 6.0, 9.0
    for r in (-span, span):
        profile([(r - 0.7, 0.0), (r + 0.7, 0.0), (r + 0.4, 1.2), (r + 0.3, top), (r - 0.3, top), (r - 0.4, 1.2)], -1.1, 1.1, "k_accent")
        profile([(r - 0.9, 0.0), (r + 0.9, 0.0), (r + 0.9, 0.35), (r - 0.9, 0.35)], -2.2, 2.2, "k_frame")
        side = 1.0 if r < 0 else -1.0
        strip((0.0, r + side * 0.36, 1.6), (0.0, r + side * 0.31, top - 0.6), width=0.06, slot="k_sign", out=(0.0, side, 0.0))
        cbox((-2.2, r - 0.9, 0.0), (2.2, r + 0.9, 0.35))
        cbox((-1.1, r - 0.5, 0.35), (1.1, r + 0.5, top))
    profile([(-span - 1.2, top), (span + 1.2, top), (span + 1.2, top + 0.7), (span + 0.9, top + 1.0), (-span - 0.9, top + 1.0), (-span - 1.2, top + 0.7)], -0.8, 0.8, "k_accent")
    profile([(1.0, top - 0.4), (3.0, top - 0.4), (3.0, top), (1.0, top)], -1.0, 1.0, "k_wall2")
    octa((0.0, 2.0), 0.7, top - 0.9, top - 0.4, "k_frame", kind="plate")
    octa((0.0, 2.0), 0.5, top - 0.94, top - 0.9, "k_plasma", kind="raw")
    octa((0.0, 2.0), 0.06, 4.9, top - 0.94, "k_plasma", kind="raw")
    octa_rings((0.0, 2.0), [(4.5, 0.9), (4.7, 1.0), (4.9, 0.6)], "k_frame")
    # The pod it holds, a metre and a half clear of the ground.
    c = 0.25
    profile([(2.0 - 1.1 + c, 1.6), (2.0 + 1.1 - c, 1.6), (2.0 + 1.1, 1.6 + c), (2.0 + 1.1, 4.5 - c), (2.0 + 1.1 - c, 4.5), (2.0 - 1.1 + c, 4.5), (2.0 - 1.1, 4.5 - c), (2.0 - 1.1, 1.6 + c)], -1.6, 1.6, "k_tank")
    for f in (-1.6, 1.45):
        profile([(2.0 - 1.14, 1.56), (2.0 + 1.14, 1.56), (2.0 + 1.14, 4.54), (2.0 - 1.14, 4.54)], f, f + 0.15, "k_frame")
    note_light("flood", (0.0, 0.0, top - 0.6), lumens=90000, radius=28.0)
    cbox((-0.8, -span - 1.2, top), (0.8, span + 1.2, top + 1.0))
    cbox((-1.6, 0.9, 1.6), (1.6, 3.1, 4.5))


# ----------------------------------------------------------------------------------------------
# Landing pads.
# ----------------------------------------------------------------------------------------------

def pad(size, lamps):
    """A landing pad `size` metres across: eight-sided, plated, its rim alight, guide chevrons running in to a
    lit centre, beacon posts at four corners. A ship noses toward -F on it (so its ramp comes down toward +F)."""
    half = size / 2
    cut = size * 0.22
    outline = [(-half + cut, -half), (half - cut, -half), (half, -half + cut), (half, half - cut), (half - cut, half), (-half + cut, half), (-half, half - cut), (-half, -half + cut)]
    loft_solid([[(f, r, -0.5) for f, r in outline], [(f, r, -0.02) for f, r in outline]], "k_base2", kind="raw")
    # Its plating: bays of four metres, cut off where the pad's corners are.
    # proud=0.04 puts the top face at z=+0.02, sitting 2 cm proud of the skirt cap at z=0.0 so it never Z-fights.
    n = int(size / 4)
    for i in range(n):
        for j in range(n):
            f0, r0 = -half + i * 4, -half + j * 4
            corners = [(f0, r0), (f0 + 4, r0), (f0, r0 + 4), (f0 + 4, r0 + 4)]
            if all(abs(f) + abs(r) <= 2 * half - cut + 0.01 for f, r in corners):
                deck_plate(f0 + 0.02, f0 + 3.98, r0 + 0.02, r0 + 3.98, -0.02, slot="k_base", cut=0.16, proud=0.04)
    # The falling skirt all round, and the rim of light (grounded at z=0.0, rising 1.2 cm proud of the z=0.02 deck plates).
    grow = 0.5
    wide = [(f * (half + grow) / half, r * (half + grow) / half) for f, r in outline]
    loft_solid([[(f, r, -0.5) for f, r in wide], [(f, r, -0.1) for f, r in wide], [(f, r, 0.0) for f, r in outline]], "k_base2", kind="raw")
    rim_in = [(f * (half - 0.5) / half, r * (half - 0.5) / half, 0.0) for f, r in outline]
    rim_out = [(f * (half - 0.32) / half, r * (half - 0.32) / half, 0.0) for f, r in outline]
    ring_frame(rim_out, rim_in, (0.0, 0.0, 0.032), "k_sign", kind="raw")
    # The centre: a ring and a disc of light, and chevrons leading the nose in (sitting cleanly on the z=0.02 plating).
    radius = half * 0.3
    count = 24
    ring_o = [((radius + 0.2) * math.cos(2 * math.pi * i / count), (radius + 0.2) * math.sin(2 * math.pi * i / count), 0.02) for i in range(count)]
    ring_i = [((radius - 0.2) * math.cos(2 * math.pi * i / count), (radius - 0.2) * math.sin(2 * math.pi * i / count), 0.02) for i in range(count)]
    ring_frame(ring_o, ring_i, (0.0, 0.0, 0.01), "k_paint", kind="raw")
    octa((0.0, 0.0), radius * 0.28, 0.02, 0.032, "k_sign", kind="raw")
    for i in range(4):
        f = radius + 1.2 + i * (half - radius - 3.0) / 4
        for side in (-1.0, 1.0):
            hexa([(-f, 0.0, 0.02), (-f - 0.5, 0.0, 0.02), (-f - 0.5 + 1.2, side * 1.6, 0.02), (-f + 1.2, side * 1.6, 0.02),
                  (-f, 0.0, 0.03), (-f - 0.5, 0.0, 0.03), (-f - 0.5 + 1.2, side * 1.6, 0.03), (-f + 1.2, side * 1.6, 0.03)], "k_hazard", kind="raw")
    for i in range(lamps):
        a = 2 * math.pi * (i + 0.5) / lamps
        octa(((half * 0.62) * math.cos(a), (half * 0.62) * math.sin(a)), 0.16, 0.0, 0.05, "k_lamp", kind="raw")
    for f, r in ((half - cut * 0.5, half - cut * 0.5), (-half + cut * 0.5, half - cut * 0.5), (half - cut * 0.5, -half + cut * 0.5), (-half + cut * 0.5, -half + cut * 0.5)):
        octa_rings((f * 1.04, r * 1.04), [(-0.1, 0.4), (0.2, 0.4), (0.4, 0.2), (1.5, 0.16), (1.6, 0.22), (1.75, 0.22)], "k_frame")
        octa((f * 1.04, r * 1.04), 0.14, 1.75, 1.9, "k_beacon", kind="raw")
        cbox((f * 1.04 - 0.3, r * 1.04 - 0.3, 0.0), (f * 1.04 + 0.3, r * 1.04 + 0.3, 1.75))
    cprism([(f, r, -0.5) for f, r in outline], (0, 0, 0.5))
    cloft_ring = [[(f, r, -0.5) for f, r in wide], [(f, r, -0.1) for f, r in wide], [(f, r, 0.0) for f, r in outline]]
    from outpost_kit import cloft
    cloft(cloft_ring)


@block("ground", "free", cells=6, tags=("pad",))
def pad_24():
    """A landing pad twenty-four metres across: a fighter's, a courier's."""
    pad(24.0, 8)


@block("ground", "free", cells=10, tags=("pad",))
def pad_40():
    """A landing pad forty metres across: a freighter's."""
    pad(40.0, 12)


# ----------------------------------------------------------------------------------------------
# Indoors: what a room is fitted out with. Each stands against a wall behind it (toward -R) and faces +R.
# ----------------------------------------------------------------------------------------------

@block("room", "free", tags=("bar",))
def bar_counter():
    """A layered sci-fi bar four metres long: canted armoured counter with backlit trim, tap dispenser and glasses, illuminated back-bar alcove, overhead light canopy, and three contoured stools."""
    # Main canted bar body + proud clipped armor fascia panels
    profile([(0.25, 0.0), (0.82, 0.0), (0.94, 0.18), (0.94, 1.02), (0.84, 1.12), (0.14, 1.12), (0.14, 1.0), (0.25, 0.9)], -1.9, 1.1, "k_wall2")
    for f0, f1 in ((-1.82, -0.92), (-0.86, 0.04), (0.10, 1.02)):
        plate(f0, f1, 0.24, 0.92, 0.94, "k_wall", cut=0.08, proud=0.03, sink=0.0, kind="trim")
    deck_plate(-1.96, 1.16, 0.08, 1.00, 1.11, slot="k_trim", cut=0.12, proud=0.045, kind="plate")
    strip((-1.78, 0.94, 0.12), (0.98, 0.94, 0.12), width=0.04, slot="k_sign")
    strip((-1.78, 0.98, 1.04), (0.98, 0.98, 1.04), width=0.025, slot="k_lamp")
    # Brushed metal customer footrail on brackets
    octa_f(-1.8, 1.0, 0.22, 0.028, "k_metal", kind="raw", r=1.08)
    for f in (-1.5, -0.4, 0.7):
        box((f - 0.02, 0.92, 0.19), (f + 0.02, 1.08, 0.24), "k_frame", kind="raw")
    # Countertop details: sleek dual tap tower + glasses + decanter
    profile([(0.34, 1.15), (0.48, 1.15), (0.44, 1.48), (0.58, 1.54), (0.58, 1.58), (0.36, 1.56), (0.32, 1.48)], -0.18, 0.18, "k_metal", kind="trim")
    box((-0.14, 0.56, 1.46), (0.14, 0.60, 1.54), "k_sign", kind="raw")
    for f, r, h in ((-1.32, 0.78, 0.11), (-1.18, 0.72, 0.12), (0.52, 0.76, 0.11), (-0.56, 0.68, 0.14)):
        octa((f, r), 0.038, 1.155, 1.155 + h, "glass", kind="raw")
        octa((f, r), 0.04, 1.155, 1.175, "k_metal", kind="raw")
    octa((-0.68, 0.62), 0.055, 1.155, 1.34, "k_accent", kind="raw", radius1=0.03)
    # (Its end toward +F is open: the way in behind it.)
    note_walk([(0.4, -0.2), (1.55, -0.2), (1.55, 2.0)])
    # Back-bar architectural wall unit with recessed illuminated display bays & overhead menu canopy
    profile([(-0.95, 0.0), (-0.50, 0.0), (-0.50, 0.92), (-0.68, 1.02), (-0.68, 2.55), (-0.95, 2.75)], -1.9, 1.9, "k_wall2")
    for f in (-1.9, -0.66, 0.66, 1.82):
        box((f, -0.72, 1.0), (f + 0.08, -0.44, 2.58), "k_frame", kind="trim")
    box((-1.82, -0.68, 1.05), (1.82, -0.66, 2.50), "k_dark", kind="raw")
    for u in (1.22, 1.66, 2.10):
        box((-1.82, -0.66, u), (1.82, -0.45, u + 0.032), "k_trim", kind="trim")
        box((-1.78, -0.65, u + 0.032), (1.78, -0.58, u + 0.044), "k_lamp", kind="raw")
        for i in range(11):
            f = -1.65 + i * 0.33
            if abs(f + 0.62) < 0.08 or abs(f - 0.70) < 0.08:
                continue
            bh = 0.24 + 0.10 * ((i * 5 + int(u * 10)) % 3) / 2.0
            slot = ("k_accent", "glass", "k_plant", "k_sign")[(i + int(u * 4)) % 4]
            octa_rings((f, -0.56), [(u + 0.035, 0.045), (u + 0.035 + bh * 0.65, 0.045), (u + 0.035 + bh * 0.8, 0.022), (u + 0.035 + bh, 0.024)], slot, kind="raw", n=6)
    # Overhead cantilevered bar header canopy with illuminated menu strip
    profile([(-0.95, 2.52), (0.85, 2.52), (0.98, 2.66), (0.98, 2.86), (0.82, 2.94), (-0.95, 2.94)], -1.9, 1.2, "k_trim", kind="plate")
    box((-1.7, 0.98, 2.68), (1.0, 0.995, 2.84), "k_sign", kind="raw")
    box((-1.7, 0.0, 2.505), (1.0, 0.75, 2.52), "k_panel", kind="raw")
    # Three ergonomic stools with footrest rings, cushioned seats, and low angled back-lips
    for f in (-1.4, -0.4, 0.6):
        octa((f, 1.38), 0.22, 0.0, 0.045, "k_frame", kind="raw")
        octa((f, 1.38), 0.045, 0.045, 0.72, "k_metal", kind="raw")
        octa((f, 1.38), 0.14, 0.24, 0.27, "k_metal", kind="raw")
        octa((f, 1.38), 0.21, 0.72, 0.78, "k_wall2", kind="trim")
        octa((f, 1.38), 0.19, 0.78, 0.83, "k_fabric", kind="soft")
        box((f - 0.15, 1.54, 0.78), (f + 0.15, 1.60, 0.96), "k_frame", kind="trim")
        note_spot("traveller", (f, 1.38, 0.0), (0.0, -1.0), pose="sit", note="bar stool, seat 0.83 m up")
    note_spot("bartender", (0.0, -0.15, 0.0), (0.0, 1.0), pose="stand", note="behind the bar")
    note_light("bar", (0.0, 0.3, 2.4), colour=(1.0, 0.8, 0.55), lumens=16000, radius=9.0)
    cbox((-1.9, 0.14, 0.0), (1.1, 0.94, 1.15))
    cbox((-1.9, -0.95, 0.0), (1.9, -0.50, 2.6))


@block("room", "free", tags=("shop",))
def shop_counter():
    """A shop's counter with its terminal, lit shelves of goods behind, someone selling."""
    profile([(0.25, 0.0), (0.8, 0.0), (0.9, 0.2), (0.9, 0.9), (0.8, 1.0), (0.2, 1.0)], -1.5, 1.5, "k_wall2")
    strip((-1.3, 0.9, 0.12), (1.3, 0.9, 0.12), width=0.04, slot="k_sign")
    hexa([(0.7, 0.35, 1.0), (1.25, 0.35, 1.0), (1.25, 0.5, 1.0), (0.7, 0.5, 1.0),
          (0.7, 0.3, 1.4), (1.25, 0.3, 1.4), (1.25, 0.36, 1.4), (0.7, 0.36, 1.4)], "k_trim", kind="trim")
    hexa([(0.75, 0.5, 1.03), (1.2, 0.5, 1.03), (1.2, 0.512, 1.03), (0.75, 0.512, 1.03),
          (0.75, 0.37, 1.36), (1.2, 0.37, 1.36), (1.2, 0.382, 1.36), (0.75, 0.382, 1.36)], "k_sign", kind="raw")
    profile([(-0.95, 0.0), (-0.5, 0.0), (-0.5, 2.3), (-0.7, 2.5), (-0.95, 2.5)], -1.9, 1.9, "k_frame")
    for u in (0.2, 0.75, 1.3, 1.85):
        box((-1.84, -0.5, u - 0.04), (1.84, -0.48, u), "k_lamp", kind="raw")
        for i in range(7):
            f = -1.65 + i * 0.52
            box((f, -0.5, u), (f + 0.36, -0.36, u + 0.16 + 0.3 * ((i * 7 + int(u * 10)) % 3) / 3), ("k_stock", "k_accent", "k_tank", "k_fabric")[(i + int(u * 3)) % 4], kind="trim")
    note_spot("trader", (0.0, -0.1, 0.0), (0.0, 1.0), pose="stand", note="behind the shop's counter")
    note_walk([(0.6, -0.12), (1.72, -0.12), (1.72, 1.9)])
    cbox((-1.5, 0.2, 0.0), (1.5, 0.9, 1.0))
    cbox((-1.9, -0.95, 0.0), (1.9, -0.36, 2.5))


@block("room", "free", tags=("workshop",))
def workbench():
    """A workbench under a lit tool wall, a part clamped on it, a tool chest beside: a mechanic's place."""
    profile([(-0.95, 0.0), (-0.2, 0.0), (-0.15, 0.85), (-0.15, 0.95), (-0.95, 0.95)], -1.5, 1.5, "k_wall2")
    deck_plate(-1.5, 1.5, -0.95, -0.12, 0.95, slot="k_trim", cut=0.08, proud=0.03, kind="trim")
    box((-1.5, -0.98, 1.2), (1.5, -0.94, 2.3), "k_frame", kind="plate")
    box((-1.4, -0.94, 2.18), (1.4, -0.925, 2.24), "k_lamp", kind="raw")
    for i in range(8):
        f = -1.3 + i * 0.36
        box((f, -0.94, 1.4 + 0.1 * (i % 3)), (f + 0.07, -0.9, 2.0 - 0.08 * (i % 2)), "k_metal", kind="raw")
    octa((0.6, -0.55), 0.2, 0.98, 1.3, "k_tank", kind="plate")
    box((-1.1, -0.75, 0.98), (-0.5, -0.4, 1.14), "k_accent", kind="trim")
    profile([(-0.9, 0.0), (-0.3, 0.0), (-0.3, 1.0), (-0.4, 1.1), (-0.9, 1.1)], 1.7, 2.4, "k_accent")
    for u in (0.3, 0.55, 0.8):
        box((1.76, -0.3, u), (2.34, -0.285, u + 0.03), "k_sign", kind="raw")
    note_spot("mechanic", (0.0, 0.45, 0.0), (0.0, -1.0), pose="stand", note="at the workbench")
    note_light("bench", (0.0, -0.3, 2.4), lumens=12000, radius=7.0)
    cbox((-1.5, -0.95, 0.0), (1.5, -0.15, 0.95))
    cbox((1.7, -0.9, 0.0), (2.4, -0.3, 1.1))


@block("room", "free", tags=("office",))
def desk():
    """A console desk: a clipped slab with a raked display alight on it, a seat behind: the dock master's."""
    profile([(-0.1, 0.0), (0.5, 0.0), (0.6, 0.15), (0.6, 0.7), (0.5, 0.78), (-0.2, 0.78), (-0.2, 0.7), (-0.1, 0.6)], -1.0, 1.0, "k_wall2")
    strip((-0.8, 0.6, 0.1), (0.8, 0.6, 0.1), width=0.03, slot="k_sign")
    hexa([(-0.6, 0.1, 0.78), (0.6, 0.1, 0.78), (0.6, 0.3, 0.78), (-0.6, 0.3, 0.78),
          (-0.6, 0.3, 1.3), (0.6, 0.3, 1.3), (0.6, 0.36, 1.3), (-0.6, 0.36, 1.3)], "k_trim", kind="trim")
    hexa([(-0.54, 0.095, 0.82), (0.54, 0.095, 0.82), (0.54, 0.1, 0.82), (-0.54, 0.1, 0.82),
          (-0.54, 0.285, 1.26), (0.54, 0.285, 1.26), (0.54, 0.29, 1.26), (-0.54, 0.29, 1.26)], "k_sign", kind="raw")
    octa((0.0, -0.7), 0.26, 0.0, 0.04, "k_frame", kind="raw")
    octa((0.0, -0.7), 0.05, 0.04, 0.42, "k_metal", kind="raw")
    profile([(-0.95, 0.42), (-0.45, 0.42), (-0.45, 0.5), (-0.86, 0.5), (-0.9, 1.05), (-0.98, 1.05)], -0.25, 0.25, "k_dark")
    note_spot("dock_master", (0.0, -0.6, 0.0), (0.0, 1.0), pose="stand", note="behind the desk")
    note_walk([(0.5, -0.65), (1.4, -0.65), (1.4, 1.6)])
    cbox((-1.0, -0.2, 0.0), (1.0, 0.6, 0.78))


@block("room", "free", tags=("hab",))
def bunks():
    """Two sleeping berths, one over the other, each a lit alcove; a locker at the foot."""
    profile([(-0.5, 0.0), (0.5, 0.0), (0.5, 2.0), (0.4, 2.1), (-0.5, 2.1)], -1.1, 1.1, "k_wall2")
    for u in (0.3, 1.2):
        box((-1.0, -0.4, u), (1.0, 0.505, u + 0.75), "k_dark", kind="raw")
        box((-0.96, -0.38, u), (0.96, 0.46, u + 0.16), "k_fabric", kind="soft")
        box((-0.95, -0.34, u + 0.16), (-0.55, 0.4, u + 0.24), "k_inner", kind="soft")
        box((-0.9, -0.39, u + 0.66), (0.9, -0.37, u + 0.7), "k_lamp", kind="raw")
    profile([(-0.5, 0.0), (0.5, 0.0), (0.5, 1.9), (0.4, 2.0), (-0.5, 2.0)], 1.15, 1.7, "k_frame")
    box((1.25, 0.5, 1.3), (1.6, 0.512, 1.6), "k_sign", kind="raw")
    cbox((-1.1, -0.5, 0.0), (1.7, 0.5, 2.1))


@block("room", "free", tags=("store",))
def shelving():
    """Cargo racking four metres long: three decks of cases, a tell-tale on each bay."""
    for f in (-1.9, 0.0, 1.9):
        profile([(-0.55, 0.0), (0.55, 0.0), (0.5, 3.0), (-0.5, 3.0)], f - 0.05, f + 0.05, "k_accent")
        box((f - 0.03, 0.5, 2.6), (f + 0.03, 0.52, 2.9), "k_sign", kind="raw")
    for i, u in enumerate((0.15, 1.1, 2.05)):
        box((-1.9, -0.5, u), (1.9, 0.5, u + 0.07), "k_frame", kind="trim")
        for k in range(4):
            f = -1.75 + k * 0.92
            h = 0.45 + 0.3 * ((k + i) % 3) / 2
            profile([(-0.36, u + 0.07), (0.36, u + 0.07), (0.42, u + 0.13), (0.42, u + h), (0.36, u + 0.07 + h), (-0.36, u + 0.07 + h), (-0.42, u + h), (-0.42, u + 0.13)], f, f + 0.78, ("k_stock", "k_tank", "k_wall", "k_accent")[(k + 2 * i) % 4], kind="trim")
    cbox((-1.95, -0.55, 0.0), (1.95, 0.55, 3.0))


@block("room", "free", tags=("lamp",))
def lamp_strip():
    """A light let down from a ceiling: a clipped pan with a field of light in it. Its top at U = 0."""
    deck_plate(-0.8, 0.8, -0.2, 0.2, -0.1, slot="k_trim", cut=0.08, proud=0.1, kind="trim")
    box((-0.7, -0.13, -0.125), (0.7, 0.13, -0.11), "k_lamp", kind="raw")
    note_light("room", (0.0, 0.0, -0.4), lumens=16000, radius=9.0)


# ----------------------------------------------------------------------------------------------
# DECK: the inside of a station or a ship's hall. A deck wall's dressed face is toward +R, into the hall; its
# back, toward -R, is hull plating. Halls are two storeys high: these stack.
# ----------------------------------------------------------------------------------------------

def deck_shell(f0=-HALF, f1=HALF, base=0.0, top=H, lower=True):
    """A bulkhead's body from f0 to f1: hull plating behind, and on the hall's side a dark kick band, the wall
    proper, and a trunk for cables along the top."""
    box((f0, IN, base), (f1, 0.1, top), "k_dark", kind="raw", faces={"-r": "k_wall2"})
    cbox((f0, IN - 0.06, base), (f1, 0.16, top))
    if lower:
        profile([(0.1, base), (0.24, base), (0.24, base + 0.3), (0.16, base + 0.42), (0.1, base + 0.42)], f0, f1, "k_wall2", kind="trim")
    profile([(0.1, top - 0.36), (0.3, top - 0.36), (0.3, top - 0.08), (0.22, top), (0.1, top)], f0, f1, "k_trim", kind="trim")
    for a in (f0 + 0.25, (f0 + f1) / 2, f1 - 0.65):
        box((a, 0.3, top - 0.28), (a + 0.4, 0.312, top - 0.16), "k_dark", kind="raw")
    # Hull plates on the back.
    with placed((0.0, 0.0, 0.0), forward=(-1.0, 0.0, 0.0)):
        for a, b in ((-f1 + 0.05, -(f0 + f1) / 2 - 0.03), (-(f0 + f1) / 2 + 0.03, -f0 - 0.05)):
            if b - a > 0.4:
                plate(a, b, base + 0.08, top - 0.08, -IN, "k_wall", cut=0.16, proud=0.04)


@block("deck", "wall", tags=("solid",))
def deck_wall():
    """A bulkhead bay: three wall panels with clipped corners, a strip of light over them."""
    deck_shell()
    for a, b in ((-1.94, -0.68), (-0.62, 0.62), (0.68, 1.94)):
        plate(a, b, 0.5, 2.9, 0.1, "k_inner", cut=0.12, proud=0.035, sink=0.0)
    strip((-1.8, 0.1, 3.06), (1.8, 0.1, 3.06), width=0.07, slot="k_lamp")
    note_light("hall", (0.0, 1.2, 2.9), lumens=9000, radius=8.0)


@block("deck", "wall", tags=("solid", "upper"))
def deck_wall_upper():
    """The bay above it in a hall two storeys high: panels, and a raking brace carried up toward the roof."""
    deck_shell(lower=False)
    for a, b in ((-1.94, -0.04), (0.04, 1.94)):
        plate(a, b, 0.1, 3.1, 0.1, "k_inner", cut=0.2, proud=0.035, sink=0.0)
    strip((-1.8, 0.14, 1.6), (1.8, 0.14, 1.6), width=0.04, slot="k_sign")


@block("deck", "wall", tags=("solid", "tech"))
def deck_wall_tech():
    """A bay of services: an access panel with its tell-tales, a run of pipes, a locker."""
    deck_shell()
    plate(-1.94, -0.2, 0.5, 2.9, 0.1, "k_inner", cut=0.12, proud=0.035, sink=0.0)
    plate(-1.5, -0.6, 1.0, 2.0, 0.135, "k_wall2", cut=0.1, proud=0.03)
    status(-1.3, 1.8, 0.165, "k_sign")
    status(-1.1, 1.8, 0.165, "k_sign")
    status(-0.9, 1.8, 0.165, "k_beacon")
    box((-1.4, 0.165, 1.15), (-0.7, 0.178, 1.6), "k_sign", kind="raw")
    for i, r in enumerate((0.2, 0.34, 0.48)):
        pipe([(0.1 + i * 0.22, r * 0.0 + 0.2, 0.42), (0.1 + i * 0.22, 0.2, 3.24)], 0.06, ("k_pipe", "k_metal", "k_pipe")[i], n=8, kind="raw")
    for u in (1.0, 2.2):
        box((0.0, 0.1, u), (0.66, 0.3, u + 0.08), "k_frame", kind="raw")
    profile([(0.1, 0.42), (0.55, 0.42), (0.55, 2.3), (0.45, 2.4), (0.1, 2.4)], 1.0, 1.9, "k_wall2")
    box((1.1, 0.55, 1.7), (1.8, 0.562, 2.2), "k_dark", kind="raw")
    cbox((1.0, 0.1, 0.0), (1.9, 0.55, 2.4))
    strip((-1.8, 0.1, 3.06), (-0.3, 0.1, 3.06), width=0.07, slot="k_lamp")


@block("deck", "wall", tags=("window",))
def deck_wall_port():
    """A great viewport on to space: eight-sided, deep-framed, nearly the bay's width."""
    o = (-1.5, 1.5, 0.9, 2.9)
    box((-HALF, IN, 0.0), (o[0], 0.1, H), "k_dark", kind="raw", faces={"-r": "k_wall2"})
    box((o[1], IN, 0.0), (HALF, 0.1, H), "k_dark", kind="raw", faces={"-r": "k_wall2"})
    box((o[0], IN, 0.0), (o[1], 0.1, o[2]), "k_dark", kind="raw", faces={"-r": "k_wall2"})
    box((o[0], IN, o[3]), (o[1], 0.1, H), "k_dark", kind="raw", faces={"-r": "k_wall2"})
    cbox((-HALF, IN - 0.06, 0.0), (HALF, 0.16, H))
    profile([(0.1, 0.0), (0.24, 0.0), (0.24, 0.3), (0.16, 0.42), (0.1, 0.42)], -HALF, HALF, "k_wall2", kind="trim")
    profile([(0.1, H - 0.36), (0.3, H - 0.36), (0.3, H - 0.08), (0.22, H), (0.1, H)], -HALF, HALF, "k_trim", kind="trim")
    port_frame(*o, cut=0.5, width=0.16, r0=IN - 0.1, r1=0.26, slot="k_frame")
    box((o[0], -0.02, o[2]), (o[1], 0.02, o[3]), "glass", kind="raw")
    plate(-1.94, -1.72, 0.5, 2.9, 0.1, "k_inner", cut=0.06, proud=0.035, sink=0.0)
    plate(1.72, 1.94, 0.5, 2.9, 0.1, "k_inner", cut=0.06, proud=0.035, sink=0.0)
    strip((-1.2, 0.26, 0.82), (1.2, 0.26, 0.82), width=0.03, slot="k_sign")


@block("deck", "wall", tags=("door",))
def deck_wall_door():
    """A pressure door through a bulkhead, standing open."""
    o = (-0.75, 0.75, 2.4)
    deck_shell(-HALF, o[0] - 0.2)
    deck_shell(o[1] + 0.2, HALF)
    box((o[0] - 0.2, IN, o[2] + 0.2), (o[1] + 0.2, 0.1, H), "k_dark", kind="raw", faces={"-r": "k_wall2"})
    cbox((o[0] - 0.2, IN - 0.06, o[2] + 0.2), (o[1] + 0.2, 0.16, H))
    portal(o[0], o[1], o[2], cut=0.3, width=0.2, r0=IN - 0.12, r1=0.34, slot="k_frame")
    for f0, f1 in ((o[0], o[0] + 0.1), (o[1] - 0.1, o[1])):
        box((f0, -0.03, 0.02), (f1, 0.05, o[2] - 0.3), "k_accent", kind="trim")
    strip((o[0] + 0.3, 0.34, o[2] + 0.1), (o[1] - 0.3, 0.34, o[2] + 0.1), width=0.06, slot="k_lamp")
    box((o[0] - 0.05, IN - 0.12, -0.005), (o[1] + 0.05, 0.5, 0.02), "k_metal", kind="trim")
    plate(-1.94, -1.05, 0.5, 2.9, 0.1, "k_inner", cut=0.1, proud=0.035, sink=0.0)
    plate(1.05, 1.94, 0.5, 2.9, 0.1, "k_inner", cut=0.1, proud=0.035, sink=0.0)
    note_light("door_lamp", (0.0, 0.8, 2.4), lumens=9000, radius=7.0)


@block("deck", "wall", cells=2, tags=("gate",))
def deck_wall_gate():
    """A hangar mouth eight metres wide and a storey high, the air held in by a field whose rim glows."""
    o = (-3.3, 3.3, 3.2)
    for f0, f1 in ((-M, o[0] - 0.25), (o[1] + 0.25, M)):
        box((f0, IN, 0.0), (f1, 0.1, H), "k_dark", kind="raw", faces={"-r": "k_wall2"})
        cbox((f0, IN - 0.06, 0.0), (f1, 0.16, H))
    box((o[0] - 0.25, IN, o[2] + 0.25), (o[1] + 0.25, 0.1, H), "k_dark", kind="raw", faces={"-r": "k_wall2"})
    portal(o[0], o[1], o[2], cut=0.6, width=0.25, r0=IN - 0.25, r1=0.45, slot="k_frame")
    # The field's rim, inside the frame all round, and hazard bands on the jambs.
    for p0, p1, out in (((o[0] + 0.004, 0.1, 0.2), (o[0] + 0.004, 0.1, o[2] - 0.7), (1.0, 0.0, 0.0)), ((o[1] - 0.004, 0.1, 0.2), (o[1] - 0.004, 0.1, o[2] - 0.7), (-1.0, 0.0, 0.0)),
                        ((o[0] + 0.7, 0.1, o[2] - 0.004), (o[1] - 0.7, 0.1, o[2] - 0.004), (0.0, 0.0, -1.0))):
        strip(p0, p1, width=0.12, slot="k_plasma", out=out)
    for f in (o[0] - 0.12, o[1] + 0.12):
        for i in range(4):
            box((f - 0.1, 0.45, 0.3 + i * 0.4), (f + 0.1, 0.462, 0.5 + i * 0.4), "k_hazard", kind="raw")
    box((o[0], IN - 0.25, -0.005), (o[1], 0.6, 0.02), "k_metal", kind="trim")
    note_light("gate_lamp", (0.0, 1.0, 3.0), colour=(0.5, 0.75, 1.0), lumens=30000, radius=14.0)


@block("deck", "post", tags=("post",))
def deck_rib():
    """The frame at every grid node of a bulkhead: a rib standing into the hall, light up its face."""
    profile([(0.1, 0.0), (0.5, 0.0), (0.5, 0.3), (0.34, 0.6), (0.34, 3.0), (0.6, H), (0.1, H)], -0.13, 0.13, "k_frame")
    strip((0.0, 0.34, 0.9), (0.0, 0.34, 2.8), width=0.04, slot="k_lamp")
    with placed((0.0, 0.0, 0.0), forward=(-1.0, 0.0, 0.0)):
        profile([(-IN, 0.0), (-IN + 0.22, 0.0), (-IN + 0.22, H), (-IN, H)], -0.16, 0.16, "k_frame")
    cbox((-0.13, IN - 0.22, 0.0), (0.13, 0.5, H))


@block("deck", "tile", tags=("ceiling",))
def deck_ceiling():
    """A bay of a hall's roof: beams, a field of light let into it, hull plating above."""
    box((-HALF, -HALF, 0.0), (HALF, HALF, 0.24), "k_dark", kind="raw", faces={"+u": "k_wall2"})
    for f in (-HALF, HALF):
        profile([(-HALF, -0.4), (HALF, -0.4), (HALF, 0.0), (-HALF, 0.0)], f - 0.12 if f > 0 else f, f if f > 0 else f + 0.12, "k_frame", kind="trim")
    for r in (-HALF + 0.06, HALF - 0.06):
        box((-HALF, r - 0.06, -0.25), (HALF, r + 0.06, 0.0), "k_frame", kind="raw")
    loft_solid([[(f, r, -0.06) for f, r in clipped(-1.2, 1.2, -1.2, 1.2, 0.3)], [(f, r, 0.0) for f, r in clipped(-1.2, 1.2, -1.2, 1.2, 0.3)]], "k_trim", kind="trim")
    loft_solid([[(f, r, -0.075) for f, r in clipped(-1.0, 1.0, -1.0, 1.0, 0.24)], [(f, r, -0.06) for f, r in clipped(-1.0, 1.0, -1.0, 1.0, 0.24)]], "k_panel", kind="raw")
    deck_plate(-HALF + 0.06, HALF - 0.06, -HALF + 0.06, HALF - 0.06, 0.24, slot="k_wall", cut=0.3, proud=0.10)
    note_light("hall", (0.0, 0.0, -0.6), lumens=30000, radius=13.0)
    cbox((-HALF, -HALF, 0.0), (HALF, HALF, 0.34))


# ----------------------------------------------------------------------------------------------
# More of what rooms are fitted out with: the plain end of it and the fine. As before each stands against a wall
# behind it (toward -R) and faces +R, unless it says it stands out on the floor.
# ----------------------------------------------------------------------------------------------

@block("room", "free", tags=("plain", "lockers"))
def lockers():
    """A row of five lockers, dented and numbered, a bench in front of them."""
    for i in range(5):
        f = -1.9 + i * 0.76
        profile([(-0.95, 0.0), (-0.45, 0.0), (-0.45, 1.95), (-0.52, 2.05), (-0.95, 2.05)], f + 0.02, f + 0.74, "k_wall2" if i % 2 else "k_tank")
        box((f + 0.12, -0.45, 1.45), (f + 0.64, -0.44, 1.75), "k_dark", kind="raw")
        box((f + 0.56, -0.45, 1.0), (f + 0.62, -0.43, 1.12), "k_metal", kind="raw")
        status(f + 0.2, 1.2, -0.45, "k_sign" if i != 3 else "k_beacon", size=0.025)
    profile([(0.05, 0.0), (0.13, 0.0), (0.13, 0.4), (0.4, 0.4), (0.4, 0.46), (0.0, 0.46), (0.0, 0.4), (0.05, 0.4)], -1.6, 1.6, "k_frame", kind="trim")
    for f in (-0.8, 0.8):
        note_spot("worker", (f, 0.2, 0.0), (0.0, 1.0), pose="sit", note="bench by the lockers, seat 0.46 m up")
    cbox((-1.9, -0.95, 0.0), (1.9, -0.45, 2.05))
    cbox((-1.6, 0.0, 0.0), (1.6, 0.4, 0.46))


@block("room", "free", tags=("plain", "galley"))
def galley():
    """A galley unit: a heater, a dispenser alight, a sink, shelves of ration packs over."""
    profile([(-0.95, 0.0), (-0.3, 0.0), (-0.25, 0.85), (-0.25, 0.95), (-0.95, 0.95)], -1.8, 1.8, "k_wall2")
    deck_plate(-1.8, 1.8, -0.95, -0.22, 0.95, slot="k_metal", cut=0.06, proud=0.03, kind="trim")
    box((-1.6, -0.9, 0.98), (-0.7, -0.4, 1.5), "k_tank", kind="plate")
    box((-1.5, -0.4, 1.08), (-0.8, -0.388, 1.4), "k_flame", kind="raw")
    profile([(-0.95, 0.98), (-0.45, 0.98), (-0.45, 1.9), (-0.55, 2.0), (-0.95, 2.0)], 0.9, 1.7, "k_frame")
    box((1.0, -0.45, 1.3), (1.6, -0.438, 1.75), "k_sign", kind="raw")
    box((-0.4, -0.8, 0.9), (0.6, -0.35, 0.96), "k_dark", kind="raw")
    box((-1.8, -0.95, 1.7), (0.7, -0.6, 1.74), "k_frame", kind="trim")
    for i in range(6):
        box((-1.7 + i * 0.4, -0.9, 1.74), (-1.4 + i * 0.4, -0.65, 1.95), ("k_stock", "k_accent", "k_fabric")[i % 3], kind="raw")
    note_spot("worker", (0.0, 0.3, 0.0), (0.0, -1.0), pose="stand", note="at the galley")
    note_light("room", (0.0, 0.0, 2.2), colour=(1.0, 0.85, 0.65), lumens=9000, radius=6.0)
    cbox((-1.8, -0.95, 0.0), (1.8, -0.22, 0.98))


@block("room", "free", tags=("plain", "terminal"))
def terminal():
    """A multi-screen sci-fi wall workstation: sculpted side cheeks, dual angled wing displays, raked key deck, overhead visor light, and swivel chair."""
    # Main sculpted console chassis + armored side cheeks
    profile([(-0.98, 0.0), (-0.58, 0.0), (-0.52, 0.78), (-0.16, 0.96), (-0.16, 1.06), (-0.56, 1.18), (-0.60, 2.04), (-0.98, 2.16)], -0.78, 0.78, "k_wall2")
    for side in (-1.0, 1.0):
        f0, f1 = sorted((side * 0.78, side * 0.88))
        profile([(-0.98, 0.0), (-0.52, 0.0), (-0.14, 0.92), (-0.14, 1.08), (-0.56, 1.24), (-0.54, 2.14), (-0.98, 2.22)], f0, f1, "k_frame", kind="trim")
    # Overhead hooded light visor
    profile([(-0.98, 2.08), (-0.34, 2.08), (-0.28, 2.18), (-0.98, 2.26)], -0.84, 0.84, "k_trim", kind="trim")
    box((-0.66, -0.58, 2.065), (0.66, -0.40, 2.08), "k_lamp", kind="raw")
    # Raked control key deck with split keypad & trackpad glows
    hexa([(-0.68, -0.54, 0.84), (0.68, -0.54, 0.84), (0.68, -0.52, 0.86), (-0.68, -0.52, 0.86),
          (-0.68, -0.22, 1.00), (0.68, -0.22, 1.00), (0.68, -0.20, 1.02), (-0.68, -0.20, 1.02)], "k_dark", kind="raw")
    for f0, f1, slot in ((-0.60, 0.14, "k_sign"), (0.24, 0.60, "k_panel")):
        hexa([(f0, -0.50, 0.87), (f1, -0.50, 0.87), (f1, -0.49, 0.88), (f0, -0.49, 0.88),
              (f0, -0.26, 0.99), (f1, -0.26, 0.99), (f1, -0.25, 1.00), (f0, -0.25, 1.00)], slot, kind="raw")
    # Central main screen + two angled telemetry wing screens
    box((-0.44, -0.60, 1.26), (0.44, -0.56, 1.94), "k_trim", kind="trim")
    box((-0.40, -0.56, 1.30), (0.40, -0.548, 1.90), "k_dark", kind="raw")
    box((-0.36, -0.548, 1.66), (0.36, -0.54, 1.84), "k_sign", kind="raw")
    box((-0.36, -0.548, 1.36), (0.08, -0.54, 1.60), "k_panel", kind="raw")
    box((0.14, -0.548, 1.36), (0.36, -0.54, 1.60), "k_sign", kind="raw")
    for side in (-1.0, 1.0):
        with placed((side * 0.62, -0.52, 1.58), forward=(math.cos(math.radians(-side * 22.0)), math.sin(math.radians(-side * 22.0)), 0.0)):
            box((-0.20, -0.02, -0.28), (0.20, 0.02, 0.28), "k_trim", kind="trim")
            box((-0.17, 0.02, -0.24), (0.17, 0.032, 0.24), "k_sign" if side < 0 else "k_panel", kind="raw")
    status(-0.68, 1.96, -0.58, "k_beacon", size=0.025)
    status(0.68, 1.96, -0.58, "k_sign", size=0.025)
    # Armored floor cable conduit
    pipe([(-0.65, -0.56, 0.2), (-0.65, -0.45, 0.05), (-0.95, -0.45, 0.05)], 0.04, "k_pipe", n=6, kind="raw")
    # Ergonomic swivel chair with contoured seat & backrest
    octa((0.0, 0.28), 0.24, 0.0, 0.04, "k_frame", kind="raw")
    octa((0.0, 0.28), 0.045, 0.04, 0.48, "k_metal", kind="raw")
    octa((0.0, 0.28), 0.20, 0.48, 0.55, "k_wall2", kind="trim")
    octa((0.0, 0.28), 0.18, 0.55, 0.59, "k_fabric", kind="soft")
    profile([(0.44, 0.50), (0.50, 0.50), (0.54, 0.96), (0.48, 0.98)], -0.18, 0.18, "k_frame", kind="trim")
    box((-0.15, 0.44, 0.68), (0.15, 0.49, 0.92), "k_fabric", kind="soft")
    note_spot("worker", (0.0, 0.28, 0.0), (0.0, -1.0), pose="sit", note="chair at the console, seat 0.59 m up")
    note_light("room", (0.0, -0.2, 1.8), colour=(0.6, 0.92, 1.0), lumens=4000, radius=4.5)
    cbox((-0.88, -0.98, 0.0), (0.88, -0.16, 2.2))


@block("room", "free", tags=("fine", "seat"))
def lounge():
    """A lounge seat: a deep clipped sofa round a low table of light, its back toward -R: three can sit."""
    profile([(-0.95, 0.0), (0.05, 0.0), (0.1, 0.34), (0.1, 0.44), (-0.5, 0.44), (-0.62, 0.95), (-0.95, 0.95)], -1.5, 1.5, "k_fabric", kind="soft")
    for f in (-1.5, 1.38):
        profile([(-0.95, 0.0), (0.1, 0.0), (0.1, 0.62), (-0.95, 0.72)], f, f + 0.12, "k_wall2", kind="trim")
    strip((-1.3, 0.1, 0.08), (1.3, 0.1, 0.08), width=0.03, slot="k_sign")
    octa((0.0, 0.85), 0.4, 0.0, 0.06, "k_trim", kind="trim")
    octa((0.0, 0.85), 0.12, 0.06, 0.34, "k_trim", kind="trim")
    octa((0.0, 0.85), 0.55, 0.34, 0.4, "k_trim", kind="trim")
    octa((0.0, 0.85), 0.45, 0.4, 0.412, "k_sign", kind="raw")
    for f in (-0.9, 0.0, 0.9):
        note_spot("traveller", (f, -0.2, 0.0), (0.0, 1.0), pose="sit", note="lounge seat, 0.44 m up")
    cbox((-1.5, -0.95, 0.0), (1.5, 0.1, 0.44))
    cbox((-1.5, -0.95, 0.44), (1.5, -0.55, 0.95))
    cbox((-0.5, 0.35, 0.0), (0.5, 1.35, 0.4))


@block("room", "free", tags=("fine", "display"))
def display_case():
    """A display case: a lit plinth under a tall clipped pane, something worth looking at inside."""
    profile([(-0.5, 0.0), (0.5, 0.0), (0.5, 0.8), (0.4, 0.9), (-0.4, 0.9), (-0.5, 0.8)], -0.7, 0.7, "k_wall2")
    box((-0.62, -0.42, 0.9), (0.62, 0.42, 0.915), "k_lamp", kind="raw")
    box((-0.62, -0.42, 0.915), (0.62, 0.42, 1.95), "glass", kind="raw")
    deck_plate(-0.68, 0.68, -0.48, 0.48, 1.95, slot="k_trim", cut=0.1, proud=0.08, kind="trim")
    octa_rings((0.0, 0.0), [(0.92, 0.2), (1.1, 0.12), (1.35, 0.22), (1.6, 0.05)], "k_accent")
    strip((-0.55, 0.5, 0.45), (0.55, 0.5, 0.45), width=0.03, slot="k_sign")
    note_light("room", (0.0, 0.6, 1.6), colour=(1.0, 0.92, 0.8), lumens=5000, radius=5.0)
    cbox((-0.7, -0.5, 0.0), (0.7, 0.5, 2.0))


@block("room", "free", tags=("fine", "table"))
def holo_table():
    """A tactical holographic projection table: ribbed octagonal pedestal, angled perimeter touch consoles, recessed optical emitter pit, and multi-ring orbital hologram."""
    # Stepped octagonal armored base with 4 radial buttress fins
    octa_rings((0.0, 0.0), [(0.0, 0.72), (0.12, 0.68), (0.24, 0.42), (0.76, 0.38), (0.86, 1.06), (0.96, 1.12)], "k_wall2", kind="plate")
    for k in range(4):
        a = math.radians(45.0 + 90.0 * k)
        with placed((0.0, 0.0, 0.0), forward=(math.cos(a), math.sin(a), 0.0)):
            profile([(0.36, 0.10), (0.68, 0.10), (0.68, 0.22), (0.94, 0.84), (0.36, 0.84)], -0.05, 0.05, "k_frame", kind="trim")
    # Outer beveled rim with 4 angled touch-console bays
    outer_rim = [(1.12 * math.cos(math.pi / 8 + math.pi / 4 * i), 1.12 * math.sin(math.pi / 8 + math.pi / 4 * i), 0.94) for i in range(8)]
    inner_rim = [(0.74 * math.cos(math.pi / 8 + math.pi / 4 * i), 0.74 * math.sin(math.pi / 8 + math.pi / 4 * i), 0.94) for i in range(8)]
    ring_frame(outer_rim, inner_rim, (0.0, 0.0, 0.06), "k_trim", kind="plate")
    for k in range(4):
        a = math.radians(90.0 * k)
        with placed((0.88 * math.cos(a), 0.88 * math.sin(a), 1.0), forward=(-math.sin(a), math.cos(a), 0.0)):
            box((-0.24, -0.10, 0.0), (0.24, 0.10, 0.02), "k_dark", kind="raw")
            box((-0.20, -0.07, 0.02), (0.20, 0.07, 0.028), "k_sign", kind="raw")
    # Recessed optical emitter pit + central glowing lens array
    octa((0.0, 0.0), 0.74, 0.84, 0.94, "k_dark", kind="raw")
    octa((0.0, 0.0), 0.34, 0.92, 0.955, "k_metal", kind="trim")
    octa((0.0, 0.0), 0.24, 0.955, 0.97, "k_plasma", kind="raw")
    octa((0.0, 0.0), 0.72, 0.935, 0.948, "k_sign", kind="raw")
    # Holographic orbital system: tilted orbital tracks, glowing central star/planet, orbiting marker nodes & projector cones
    for u, radius, thick in ((1.14, 0.68, 0.022), (1.32, 0.52, 0.02), (1.50, 0.34, 0.018)):
        ro = [(radius * math.cos(math.pi / 8 + math.pi / 4 * i), radius * math.sin(math.pi / 8 + math.pi / 4 * i), u) for i in range(8)]
        ri = [((radius - thick) * math.cos(math.pi / 8 + math.pi / 4 * i), (radius - thick) * math.sin(math.pi / 8 + math.pi / 4 * i), u) for i in range(8)]
        ring_frame(ro, ri, (0.0, 0.0, 0.016), "k_sign", kind="raw")
    # Orbital planet/station holographic blips
    for r_orb, ang_deg, u_orb, rad, slot in ((0.66, 35.0, 1.16, 0.055, "k_panel"), (0.50, 165.0, 1.34, 0.045, "k_beacon"), (0.32, 280.0, 1.52, 0.04, "k_plasma")):
        a = math.radians(ang_deg)
        octa_rings((r_orb * math.cos(a), r_orb * math.sin(a)), [(u_orb - rad, 0.005), (u_orb, rad), (u_orb + rad, 0.005)], slot, kind="raw", n=6)
    octa_rings((0.0, 0.0), [(1.18, 0.02), (1.34, 0.16), (1.50, 0.02)], "k_plasma", kind="raw", n=8)
    for ang in (0.0, 120.0, 240.0):
        a = math.radians(ang)
        note_spot("traveller", (1.55 * math.cos(a), 1.55 * math.sin(a), 0.0), (-math.cos(a), -math.sin(a)), pose="stand", note="at the chart table")
    note_light("room", (0.0, 0.0, 1.85), colour=(0.55, 0.88, 1.0), lumens=9000, radius=7.0)
    cbox((-1.0, -1.0, 0.0), (1.0, 1.0, 1.0))


@block("room", "free", tags=("fine", "desk"))
def reception():
    """A reception desk: a long curved front alight along its foot, a screen let into its top, someone behind it."""
    count = 7
    for i in range(count):
        a0, a1 = math.radians(-50.0 + 100.0 * i / count), math.radians(-50.0 + 100.0 * (i + 1) / count)
        hexa([(2.2 * math.sin(a0), 2.2 * math.cos(a0) - 1.6, 0.0), (2.2 * math.sin(a1), 2.2 * math.cos(a1) - 1.6, 0.0),
              (1.7 * math.sin(a1), 1.7 * math.cos(a1) - 1.6, 0.0), (1.7 * math.sin(a0), 1.7 * math.cos(a0) - 1.6, 0.0),
              (2.25 * math.sin(a0), 2.25 * math.cos(a0) - 1.6, 1.08), (2.25 * math.sin(a1), 2.25 * math.cos(a1) - 1.6, 1.08),
              (1.7 * math.sin(a1), 1.7 * math.cos(a1) - 1.6, 1.08), (1.7 * math.sin(a0), 1.7 * math.cos(a0) - 1.6, 1.08)], "k_wall", kind="plate")
        hexa([(2.21 * math.sin(a0), 2.21 * math.cos(a0) - 1.6, 0.06), (2.21 * math.sin(a1), 2.21 * math.cos(a1) - 1.6, 0.06),
              (2.2 * math.sin(a1), 2.2 * math.cos(a1) - 1.6, 0.06), (2.2 * math.sin(a0), 2.2 * math.cos(a0) - 1.6, 0.06),
              (2.215 * math.sin(a0), 2.215 * math.cos(a0) - 1.6, 0.12), (2.215 * math.sin(a1), 2.215 * math.cos(a1) - 1.6, 0.12),
              (2.2 * math.sin(a1), 2.2 * math.cos(a1) - 1.6, 0.12), (2.2 * math.sin(a0), 2.2 * math.cos(a0) - 1.6, 0.12)], "k_sign", kind="raw")
    box((-0.4, 0.15, 1.08), (0.4, 0.5, 1.1), "k_sign", kind="raw")
    note_spot("dock_master", (0.0, -0.4, 0.0), (0.0, 1.0), pose="stand", note="behind the reception desk")
    note_walk([(0.6, -0.5), (2.1, -0.5), (2.1, 1.6)])
    note_light("room", (0.0, 0.4, 2.3), lumens=11000, radius=7.0)
    cbox((-1.7, 0.0, 0.0), (1.7, 0.65, 1.08))


@block("room", "free", tags=("clinic",))
def med_bed():
    """A treatment couch under a scanner arm, a monitor alight at its head."""
    profile([(-0.4, 0.0), (0.4, 0.0), (0.3, 0.5), (-0.3, 0.5)], -0.5, 0.5, "k_wall2")
    deck_plate(-1.05, 1.05, -0.42, 0.42, 0.55, slot="k_inner", cut=0.12, proud=0.12, kind="soft")
    profile([(-0.95, 0.0), (-0.75, 0.0), (-0.75, 1.8), (-0.1, 2.0), (0.3, 2.0), (0.3, 1.9), (-0.1, 1.86), (-0.6, 1.7), (-0.95, 1.7)], -0.15, 0.15, "k_frame")
    box((-0.3, -0.2, 1.84), (0.3, 0.32, 1.9), "k_lamp", kind="raw")
    profile([(-0.95, 0.9), (-0.8, 0.9), (-0.75, 1.5), (-0.95, 1.55)], -1.2, -0.6, "k_trim", kind="trim")
    box((-1.15, -0.78, 1.0), (-0.65, -0.768, 1.45), "k_sign", kind="raw")
    note_light("room", (0.0, 0.3, 1.7), lumens=8000, radius=5.0)
    cbox((-1.05, -0.42, 0.0), (1.05, 0.42, 0.67))


@block("room", "free", tags=("fine", "screen"))
def wall_screen():
    """A wide display hung on a wall (the wall 1.1 m toward -R): a dark glass with a chart, a picture and lines of
    writing alight on it, a line of light under it."""
    profile([(-1.09, 1.0), (-1.0, 0.96), (-0.98, 2.42), (-1.09, 2.5)], -1.5, 1.5, "k_frame")
    box((-1.42, -0.985, 1.06), (1.42, -0.972, 2.36), "k_dark", kind="raw")
    for i, tall in enumerate((0.22, 0.4, 0.3, 0.55, 0.48, 0.7, 0.62)):
        box((-1.3 + i * 0.15, -0.972, 1.2), (-1.2 + i * 0.15, -0.965, 1.2 + tall), "k_sign", kind="raw")
    box((-1.3, -0.972, 2.1), (-0.3, -0.965, 2.22), "k_panel", kind="raw")
    box((0.0, -0.972, 1.2), (1.3, -0.965, 1.86), "k_panel", kind="raw")
    box((0.08, -0.965, 1.28), (0.6, -0.962, 1.78), "k_dark", kind="raw")
    for i, wide in enumerate((1.3, 0.9, 1.1)):
        box((0.0, -0.972, 2.18 - i * 0.1), (wide, -0.965, 2.23 - i * 0.1), "k_sign", kind="raw")
    box((-1.4, -1.02, 0.9), (1.4, -0.99, 0.93), "k_lamp", kind="raw")
    status(1.36, 1.0, -0.985, "k_beacon", size=0.02)
    note_spot("traveller", (0.3, 0.3, 0.0), (0.0, -1.0), pose="stand", note="reading the wall screen")
    note_light("room", (0.0, -0.4, 1.7), colour=(0.6, 0.9, 1.0), lumens=5000, radius=5.0)
    cbox((-1.5, -1.09, 0.96), (1.5, -0.97, 2.5))


@block("room", "free", tags=("plain", "vending"))
def vending():
    """A sci-fi automated dispenser against a wall: beveled armored cabinet, glass-fronted backlit showcase with product canisters, side touchpad, illuminated pickup hatch, and glowing marquee."""
    # Main sculpted armored cabinet + proud side cheek armor with cooling louvers
    profile([(-1.09, 0.0), (-0.48, 0.0), (-0.42, 0.14), (-0.42, 1.98), (-0.54, 2.16), (-1.09, 2.16)], -0.68, 0.68, "k_wall2")
    for side in (-1.0, 1.0):
        f0, f1 = sorted((side * 0.68, side * 0.74))
        profile([(-1.04, 0.08), (-0.48, 0.08), (-0.45, 1.94), (-1.04, 2.08)], f0, f1, "k_wall", kind="trim")
    # Recessed illuminated product showcase behind glass (left/center)
    box((-0.56, -0.76, 0.74), (0.24, -0.44, 1.88), "k_dark", kind="raw")
    box((-0.58, -0.45, 0.72), (0.26, -0.415, 1.90), "k_frame", kind="trim")
    box((-0.54, -0.435, 0.76), (0.22, -0.42, 1.86), "glass", kind="raw")
    for row in range(3):
        u_s = 0.80 + row * 0.35
        box((-0.54, -0.72, u_s), (0.22, -0.48, u_s + 0.025), "k_trim", kind="raw")
        box((-0.52, -0.72, u_s + 0.28), (0.20, -0.68, u_s + 0.305), "k_lamp", kind="raw")
        for col in range(4):
            f_c = -0.46 + col * 0.19
            slot = ("k_accent", "k_tank", "k_plant", "k_sign")[(row * 3 + col) % 4]
            octa((f_c, -0.58), 0.055, u_s + 0.025, u_s + 0.22, slot, kind="raw", n=6)
    # Right-hand interactive touchpad & payment slot
    box((0.30, -0.43, 0.96), (0.60, -0.412, 1.62), "k_dark", kind="raw")
    box((0.34, -0.412, 1.24), (0.56, -0.402, 1.56), "k_sign", kind="raw")
    for r_k in range(3):
        for c_k in range(3):
            box((0.35 + c_k * 0.07, -0.412, 1.00 + r_k * 0.07), (0.40 + c_k * 0.07, -0.404, 1.05 + r_k * 0.07), "k_panel", kind="raw")
    status(0.45, 1.72, -0.42, "k_beacon", size=0.028)
    # Recessed illuminated dispensing chute at bottom
    box((-0.52, -0.66, 0.20), (0.52, -0.42, 0.56), "k_dark", kind="raw")
    box((-0.48, -0.48, 0.52), (0.48, -0.43, 0.545), "k_lamp", kind="raw")
    box((-0.48, -0.46, 0.24), (0.48, -0.43, 0.44), "k_metal", kind="trim")
    # Glowing canted marquee header
    hexa([(-0.62, -0.43, 1.94), (0.62, -0.43, 1.94), (0.62, -0.41, 1.94), (-0.62, -0.41, 1.94),
          (-0.62, -0.52, 2.12), (0.62, -0.52, 2.12), (0.62, -0.50, 2.12), (-0.62, -0.50, 2.12)], "k_sign", kind="raw")
    note_spot("traveller", (0.0, 0.25, 0.0), (0.0, -1.0), pose="stand", note="at the dispenser")
    note_light("room", (0.0, 0.0, 1.4), colour=(0.6, 0.95, 1.0), lumens=4000, radius=5.0)
    cbox((-0.74, -1.09, 0.0), (0.74, -0.42, 2.16))


@block("room", "free", tags=("fine", "pillar"))
def pillar_light():
    """A column of light standing on a floor: an eight-sided foot and head, four blades between them with light let
    into their edges."""
    octa((0.0, 0.0), 0.42, 0.0, 0.12, "k_wall2", kind="plate", radius1=0.34)
    octa((0.0, 0.0), 0.3, 0.12, 0.5, "k_frame", kind="plate", radius1=0.2)
    octa((0.0, 0.0), 0.11, 0.5, 2.7, "k_lamp", kind="raw")
    for ang in (0.0, 90.0, 180.0, 270.0):
        with placed((0.0, 0.0, 0.0), forward=(math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0.0)):
            profile([(0.13, 0.5), (0.26, 0.5), (0.2, 2.7), (0.13, 2.7)], -0.03, 0.03, "k_trim", kind="trim")
    octa((0.0, 0.0), 0.2, 2.7, 3.1, "k_frame", kind="plate", radius1=0.34)
    note_light("room", (0.0, 0.0, 1.8), lumens=9000, radius=7.0)
    cbox((-0.3, -0.3, 0.0), (0.3, 0.3, 3.1))


@block("room", "free", tags=("plain", "ceiling"))
def ceiling_duct():
    """Under a ceiling (its top at U = 0), along F: a trunk of ducting on hangers, a cable tray beside it."""
    profile([(-0.75, -0.14), (-0.2, -0.14), (-0.1, -0.24), (-0.1, -0.46), (-0.2, -0.56), (-0.75, -0.56), (-0.85, -0.46), (-0.85, -0.24)], -HALF, HALF, "k_tank")
    for f in (-1.2, 1.2):
        profile([(-0.78, -0.12), (-0.18, -0.12), (-0.07, -0.23), (-0.07, -0.47), (-0.18, -0.58), (-0.78, -0.58), (-0.88, -0.47), (-0.88, -0.23)], f - 0.05, f + 0.05, "k_frame", kind="trim")
        box((f - 0.03, -0.5, -0.14), (f + 0.03, -0.44, 0.0), "k_frame", kind="raw")
        box((f - 0.02, 0.5, -0.3), (f + 0.02, 0.54, 0.0), "k_frame", kind="raw")
    profile([(0.3, -0.34), (0.75, -0.34), (0.75, -0.24), (0.72, -0.24), (0.72, -0.31), (0.33, -0.31), (0.33, -0.24), (0.3, -0.24)], -HALF, HALF, "k_metal", kind="trim")
    for r, rad, slot in ((0.42, 0.035, "k_pipe"), (0.53, 0.025, "k_dark"), (0.62, 0.03, "k_accent")):
        octa_f(-HALF, HALF, -0.27, rad, slot, kind="raw", r=r)
    status(0.0, -0.35, -0.09, "k_sign", size=0.03)


@block("room", "free", tags=("fine", "ceiling"))
def ceiling_coffer():
    """Under a ceiling (its top at U = 0): a coffer of four clipped panels with a cross of soft light between them."""
    for f0, f1 in ((-1.7, -0.08), (0.08, 1.7)):
        for r0, r1 in ((-1.7, -0.08), (0.08, 1.7)):
            deck_plate(f0, f1, r0, r1, -0.1, slot="k_inner", cut=0.18, proud=0.1, kind="trim")
    box((-1.6, -0.05, -0.05), (1.6, 0.05, -0.035), "k_panel", kind="raw")
    box((-0.05, -1.6, -0.05), (0.05, 1.6, -0.035), "k_panel", kind="raw")
    deck_plate(-0.24, 0.24, -0.24, 0.24, -0.13, slot="k_trim", cut=0.08, proud=0.13, kind="trim")
    status(0.0, -0.14, 0.0, "k_sign", size=0.03)


@block("any", "free", tags=("bridge", "skybridge"))
def skybridge():
    """Four metres of covered way between two buildings, along F, its floor at U = 0 (stood at the height of a
    floor above the street): a deck, glass walls between raking frames, a roof, a line of light along its keel."""
    profile([(-1.3, -0.3), (1.3, -0.3), (1.5, -0.08), (1.5, 0.06), (-1.5, 0.06), (-1.5, -0.08)], -HALF, HALF, "k_wall2")
    deck_plate(-HALF + 0.04, HALF - 0.04, -1.2, 1.2, 0.06, slot="k_floor", cut=0.12, proud=0.02)
    profile([(-1.5, 2.6), (1.5, 2.6), (1.5, 2.72), (1.2, 2.95), (-1.2, 2.95), (-1.5, 2.72)], -HALF, HALF, "k_roof")
    for side in (-1.0, 1.0):
        a, b = sorted((side * 1.36, side * 1.385))
        box((-HALF, a, 0.06), (HALF, b, 2.6), "glass", kind="raw")
        low, high = sorted((side * 1.3, side * 1.5))
        box((-HALF, low, 0.06), (HALF, high, 0.42), "k_wall", kind="plate")
        strip((-HALF + 0.3, side * 1.5, 0.24), (HALF - 0.3, side * 1.5, 0.24), width=0.04, slot="k_sign", out=(0.0, side, 0.0))
        for f in (-HALF, 0.0, HALF):
            # (A frame at each end and the middle, raking in toward the roof.)
            f0, f1 = max(-HALF, f - 0.09), min(HALF, f + 0.09)
            hexa([(f0, side * 1.3, 0.06), (f1, side * 1.3, 0.06), (f1, side * 1.56, 0.06), (f0, side * 1.56, 0.06),
                  (f0, side * 1.3, 2.72), (f1, side * 1.3, 2.72), (f1, side * 1.5, 2.72), (f0, side * 1.5, 2.72)] if side > 0 else
                 [(f0, side * 1.56, 0.06), (f1, side * 1.56, 0.06), (f1, side * 1.3, 0.06), (f0, side * 1.3, 0.06),
                  (f0, side * 1.5, 2.72), (f1, side * 1.5, 2.72), (f1, side * 1.3, 2.72), (f0, side * 1.3, 2.72)], "k_frame", kind="plate")
        cbox((-HALF, min(side * 1.3, side * 1.5), 0.0), (HALF, max(side * 1.3, side * 1.5), 2.7))
    box((-HALF + 0.2, -0.1, -0.33), (HALF - 0.2, 0.1, -0.3), "k_lamp", kind="raw")
    box((-1.2, -0.3, 2.56), (1.2, 0.3, 2.6), "k_panel", kind="raw")
    note_light("street_lamp", (0.0, 0.0, -0.6), lumens=14000, radius=10.0)
    note_light("room", (0.0, 0.0, 2.2), lumens=6000, radius=6.0)
    cbox((-HALF, -1.5, -0.3), (HALF, 1.5, 0.06))
    cbox((-HALF, -1.5, 2.6), (HALF, 1.5, 2.95))


@block("prop", "free", tags=("gate", "landmark"))
def arch_pylon():
    """One leg of a gateway over a street: a faceted pylon eight metres high leaning in toward +R, where the beam
    it carries springs from; light let into its face, a beacon on its head."""
    octa((0.0, 0.0), 0.95, 0.0, 0.35, "k_base", kind="plate", radius1=0.8)
    hexa([(-0.55, -0.6, 0.35), (0.55, -0.6, 0.35), (0.55, 0.6, 0.35), (-0.55, 0.6, 0.35),
          (-0.38, 0.1, 7.0), (0.38, 0.1, 7.0), (0.38, 1.1, 7.0), (-0.38, 1.1, 7.0)], "k_wall", kind="plate")
    hexa([(-0.62, -0.66, 0.35), (0.62, -0.66, 0.35), (0.62, -0.2, 0.35), (-0.62, -0.2, 0.35),
          (-0.45, 0.05, 7.6), (0.45, 0.05, 7.6), (0.45, 0.45, 7.6), (-0.45, 0.45, 7.6)], "k_frame", kind="plate")
    hexa([(-0.42, 0.4, 6.2), (0.42, 0.4, 6.2), (0.42, 2.0, 6.5), (-0.42, 2.0, 6.5),
          (-0.42, 0.4, 7.5), (0.42, 0.4, 7.5), (0.42, 2.0, 7.3), (-0.42, 2.0, 7.3)], "k_frame", kind="plate")
    for side in (-1.0, 1.0):
        strip((side * 0.5, 0.42, 1.2), (side * 0.4, 0.86, 5.9), width=0.05, slot="k_sign", out=(side, 0.0, 0.0))
    box((-0.2, -0.05, 7.6), (0.2, 0.3, 7.72), "k_beacon", kind="raw")
    plate(-0.3, 0.3, 1.0, 2.2, -0.62, "k_wall2", cut=0.08, proud=0.03, lean=-0.07)
    note_light("sign", (0.0, 1.6, 4.0), colour=(0.6, 0.95, 1.0), lumens=12000, radius=12.0)
    cbox((-0.6, -0.65, 0.0), (0.6, 0.9, 7.6))


@block("prop", "free", tags=("gate", "landmark"))
def arch_beam():
    """Four metres of a gateway's beam, along F, 6.5 m up: a clipped box girder, a board alight on each face with
    what the place is called, a line of light along its foot."""
    profile([(-0.42, 6.5), (0.42, 6.5), (0.5, 6.62), (0.5, 7.18), (0.42, 7.3), (-0.42, 7.3), (-0.5, 7.18), (-0.5, 6.62)], -HALF, HALF, "k_wall")
    for f in (-HALF, HALF - 0.14):
        profile([(-0.46, 6.44), (0.46, 6.44), (0.56, 6.6), (0.56, 7.2), (0.46, 7.36), (-0.46, 7.36), (-0.56, 7.2), (-0.56, 6.6)], f, f + 0.14, "k_frame")
    for side in (-1.0, 1.0):
        lo, hi = sorted((side * 0.5, side * 0.512))
        box((-1.6, lo, 6.68), (1.6, hi, 7.12), "k_dark", kind="raw")
        lo, hi = sorted((side * 0.512, side * 0.52))
        loft_solid([[(f, lo, u) for f, u in clipped(-1.48, -1.08, 6.74, 7.06, 0.1)], [(f, hi, u) for f, u in clipped(-1.48, -1.08, 6.74, 7.06, 0.1)]], "k_sign", kind="raw")
        for f0, f1, u0, u1, slot in ((-0.9, 1.45, 6.94, 7.04, "k_sign"), (-0.9, 0.7, 6.8, 6.88, "k_sign"), (0.85, 1.45, 6.76, 6.88, "k_panel")):
            box((f0, lo, u0), (f1, hi, u1), slot, kind="raw")
    box((-HALF + 0.2, -0.12, 6.47), (HALF - 0.2, 0.12, 6.5), "k_lamp", kind="raw")
    note_light("street_lamp", (0.0, 0.0, 6.0), lumens=20000, radius=14.0)


@block("prop", "free", tags=("landmark", "square"))
def monument():
    """What stands in the middle of a square: a faceted spire nine metres high in two halves, a body of light held
    between them, a ring hung round it; a stepped base to sit on, light let into its risers."""
    octa((0.0, 0.0), 3.1, 0.0, 0.24, "k_base", kind="plate", radius1=3.0)
    octa((0.0, 0.0), 2.3, 0.24, 0.5, "k_base2", kind="plate", radius1=2.2)
    octa((0.0, 0.0), 2.32, 0.3, 0.34, "k_lamp", kind="raw")
    octa((0.0, 0.0), 1.1, 0.5, 0.95, "k_frame", kind="plate", radius1=0.85)
    octa_rings((0.0, 0.0), [(0.95, 0.8), (1.3, 0.62), (4.6, 0.42), (5.0, 0.2)], "k_wall", kind="plate")
    for ang in range(4):
        a = math.radians(45.0 + 90.0 * ang)
        way = (math.cos(a), math.sin(a))
        strip((way[0] * 0.63, way[1] * 0.63, 1.5), (way[0] * 0.45, way[1] * 0.45, 4.4), width=0.05, slot="k_sign", out=(way[0], way[1], 0.0))
    octa_rings((0.0, 0.0), [(5.05, 0.05), (5.5, 0.42), (5.95, 0.05)], "k_plasma", kind="raw")
    octa_rings((0.0, 0.0), [(6.0, 0.2), (6.4, 0.4), (8.6, 0.24), (9.0, 0.1)], "k_wall", kind="plate")
    octa((0.0, 0.0), 0.12, 9.0, 9.12, "k_beacon", kind="raw")
    coil_ring((0.0, 0.0), 1.5, 5.36, slot="k_frame", thick=0.14, tall=0.28, lit="k_sign")
    for ang in range(4):
        a = math.radians(90.0 * ang)
        way = (math.cos(a), math.sin(a))
        side = (-way[1], way[0])
        hexa([(way[0] * 0.5 - side[0] * 0.05, way[1] * 0.5 - side[1] * 0.05, 5.42), (way[0] * 0.5 + side[0] * 0.05, way[1] * 0.5 + side[1] * 0.05, 5.42),
              (way[0] * 1.42 + side[0] * 0.05, way[1] * 1.42 + side[1] * 0.05, 5.42), (way[0] * 1.42 - side[0] * 0.05, way[1] * 1.42 - side[1] * 0.05, 5.42),
              (way[0] * 0.5 - side[0] * 0.05, way[1] * 0.5 - side[1] * 0.05, 5.56), (way[0] * 0.5 + side[0] * 0.05, way[1] * 0.5 + side[1] * 0.05, 5.56),
              (way[0] * 1.42 + side[0] * 0.05, way[1] * 1.42 + side[1] * 0.05, 5.56), (way[0] * 1.42 - side[0] * 0.05, way[1] * 1.42 - side[1] * 0.05, 5.56)], "k_frame", kind="plate")
        note_spot("traveller", (way[0] * 2.6, way[1] * 2.6, 0.24), (way[0], way[1]), pose="sit", note="on the monument's step, seat 0.5 m up")
    note_light("street_lamp", (0.0, 0.0, 5.5), colour=(0.6, 0.9, 1.0), lumens=40000, radius=24.0)
    note_light("sign", (2.6, 0.0, 0.8), colour=(1.0, 0.95, 0.85), lumens=6000, radius=8.0)
    note_walk([(3.8, -3.8), (3.8, 3.8), (-3.8, 3.8), (-3.8, -3.8), (3.8, -3.8)])
    cbox((-2.2, -2.2, 0.0), (2.2, 2.2, 0.5))
    cbox((-0.8, -0.8, 0.5), (0.8, 0.8, 9.0))


# ----------------------------------------------------------------------------------------------
# HULL: the outside of a station's hall (the back of its deck walls). Outside is toward +R, the hull's own
# plating at R = 0.14; a hall is two storeys high (7.2 m) under a roof 0.34 m thick.
# ----------------------------------------------------------------------------------------------

@block("deck", "post", tags=("hull", "buttress"))
def hull_buttress():
    """Where bay meets bay on a hall's outside: a buttress raking out from the hull's foot to above its roof, light
    let into its edge, a marker lamp on its head."""
    profile([(0.1, 0.0), (1.5, 0.0), (1.5, 0.5), (0.72, 3.2), (0.56, 6.7), (0.95, 7.3), (0.95, 7.75), (0.1, 7.75)], -0.22, 0.22, "k_frame")
    profile([(0.1, 0.0), (1.7, 0.0), (1.7, 0.16), (1.56, 0.3), (0.1, 0.3)], -0.34, 0.34, "k_wall2")
    strip((0.0, 1.375, 1.0), (0.0, 0.825, 2.9), width=0.07, slot="k_sign")
    strip((0.0, 0.705, 3.8), (0.0, 0.59, 6.3), width=0.04, slot="k_lamp")
    box((-0.1, 0.5, 7.75), (0.1, 0.8, 7.83), "k_beacon", kind="raw")
    for side in (-1.0, 1.0):
        a, b = sorted((side * 0.22, side * 0.245))
        box((a, 0.3, 3.6), (b, 0.6, 4.3), "k_dark", kind="raw")
    note_light("door_lamp", (0.0, 1.5, 2.2), colour=(0.6, 0.95, 1.0), lumens=6000, radius=8.0)
    cbox((-0.22, 0.1, 0.0), (0.22, 1.5, 3.0))


@block("deck", "edge", tags=("hull", "cornice"))
def hull_cornice():
    """Along the head of a hall's outside wall (its foot at U = 0, the roof's own height): a clipped cornice
    standing out over the wall, a line of light under its lip, housings along its top."""
    profile([(0.14, -0.36), (0.5, -0.36), (0.82, -0.04), (0.82, 0.46), (0.5, 0.78), (-0.4, 0.78), (-0.4, 0.34), (0.14, 0.34)], -HALF, HALF, "k_wall2")
    strip((-HALF + 0.3, 0.82, 0.2), (HALF - 0.3, 0.82, 0.2), width=0.06, slot="k_sign")
    for f in (-1.2, 0.3):
        plate(f, f + 0.9, 0.0, 0.42, 0.82, "k_wall", cut=0.06, proud=0.03, sink=0.0)
    box((-1.7, -0.2, 0.78), (-0.9, 0.3, 0.98), "k_frame", kind="plate")
    box((0.6, -0.1, 0.78), (1.0, 0.2, 1.1), "k_metal", kind="plate")
    status(0.8, 1.0, 0.2, "k_beacon", size=0.03)
    cbox((-HALF, -0.4, 0.34), (HALF, 0.82, 0.78))


@block("deck", "corner", tags=("hull", "corner"))
def hull_corner():
    """The corner of a hall's outside: a faceted tower from the ground to above the roof, light up its outer
    edges, a beacon on its head."""
    octa_rings((0.2, 0.2), [(0.0, 1.5), (0.5, 1.5), (0.9, 1.15), (6.9, 0.95), (7.5, 1.25), (8.3, 1.25), (8.7, 0.8)], "k_frame", kind="plate")
    octa((0.2, 0.2), 0.5, 8.7, 9.1, "k_wall2", kind="plate", radius1=0.3)
    octa((0.2, 0.2), 0.16, 9.1, 9.3, "k_beacon", kind="raw")
    for way in ((1.0, 0.0), (0.0, 1.0)):
        strip((0.2 + way[0] * 1.07, 0.2 + way[1] * 1.07, 1.4), (0.2 + way[0] * 0.9, 0.2 + way[1] * 0.9, 6.6), width=0.07, slot="k_sign", out=(way[0], way[1], 0.0))
    octa((0.2, 0.2), 1.27, 7.8, 7.9, "k_lamp", kind="raw")
    note_light("street_lamp", (1.6, 1.6, 6.5), lumens=30000, radius=18.0)
    cbox((-0.9, -0.9, 0.0), (1.3, 1.3, 8.7))


@block("deck", "edge", cells=2, tags=("hull", "portal"))
def hull_portal():
    """Round a hangar mouth on the hall's outside: two raking jambs, a hood standing out over the mouth with the
    station's name alight on its brow and guide lights under it."""
    for side in (-1.0, 1.0):
        a, b = sorted((side * 3.95, side * 5.3))
        profile([(0.14, 0.0), (2.2, 0.0), (2.2, 0.6), (1.2, 4.0), (1.9, 4.6), (1.9, 5.6), (0.14, 6.2)], a, b, "k_frame")
        strip((side * 5.3, 1.9, 1.0), (side * 5.3, 1.3, 3.6), width=0.09, slot="k_sign", out=(side, 0.0, 0.0))
        for i in range(4):
            lo, hi = sorted((side * 3.95, side * 3.93))
            box((lo, 0.5, 0.4 + i * 0.5), (hi, 1.4, 0.62 + i * 0.5), "k_hazard", kind="raw")
        cbox((a, 0.14, 0.0), (b, 2.0, 4.0))
    profile([(0.14, 3.9), (1.6, 3.9), (2.6, 4.3), (2.6, 5.3), (1.9, 5.9), (0.14, 6.3)], -3.95, 3.95, "k_wall2")
    box((-3.2, 2.6, 4.45), (3.2, 2.612, 5.2), "k_dark", kind="raw")
    loft_solid([[(f, 2.612, u) for f, u in clipped(-3.0, -2.3, 4.55, 5.1, 0.14)], [(f, 2.62, u) for f, u in clipped(-3.0, -2.3, 4.55, 5.1, 0.14)]], "k_sign", kind="raw")
    for f0, f1, u0, u1, slot in ((-2.0, 2.9, 4.84, 5.06, "k_sign"), (-2.0, 1.2, 4.58, 4.72, "k_sign"), (1.5, 2.9, 4.56, 4.72, "k_panel")):
        box((f0, 2.612, u0), (f1, 2.62, u1), slot, kind="raw")
    for f in (-3.0, -1.5, 0.0, 1.5, 3.0):
        box((f - 0.25, 0.9, 3.87), (f + 0.25, 1.4, 3.9), "k_lamp", kind="raw")
    for f in (-3.6, 3.6):
        box((f - 0.1, 2.3, 5.9), (f + 0.1, 2.5, 6.0), "k_beacon", kind="raw")
    note_light("gate_lamp", (0.0, 3.2, 3.6), colour=(0.6, 0.85, 1.0), lumens=40000, radius=18.0)
    cbox((-3.95, 0.14, 3.9), (3.95, 2.6, 6.2))



# ----------------------------------------------------------------------------------------------
# TOWER: high-rise sci-fi architecture (4 to 9 storeys). Sweeping vertical blades, canted
# spandrels, dark curtain glazing, monumental crowns, lobbies, and spires.
# ----------------------------------------------------------------------------------------------

def tower_spandrel(f0=-HALF, f1=HALF):
    """Bottom & top structural canted spandrel bands of a tower storey."""
    profile([(IN, 0.0), (0.34, 0.0), (0.38, 0.34), (0.24, 0.56), (IN, 0.56)], f0, f1, "k_wall2")
    profile([(IN, 3.04), (0.24, 3.04), (0.38, 3.24), (0.38, H), (IN, H)], f0, f1, "k_trim")
    box((f0, IN - 0.015, 0.0), (f1, IN, H), "k_dark", kind="raw")
    skirting(f0, f1, lamp=True)
    cbox((f0, IN, 0.0), (f1, 0.38, 0.56))
    cbox((f0, IN, 3.04), (f1, 0.38, H))


@block("tower", "wall", tags=("solid",))
def tower_wall():
    """A high-rise tower bay: heavy canted armor cladding between vertical blade pilasters, recessed vertical accent light."""
    tower_spandrel()
    box((-HALF, IN, 0.56), (HALF, 0.16, 3.04), "k_wall", kind="plate", faces={"-r": "k_dark"})
    lining(-HALF, HALF, 0.56, 3.04)
    # Two vertical structural side blade pilasters
    for f in (-HALF + 0.14, HALF - 0.14):
        profile([(0.14, 0.0), (0.50, 0.0), (0.54, 0.56), (0.44, 3.04), (0.52, H), (0.14, H)], f - 0.14, f + 0.14, "k_frame")
    # Proud clipped central armor plates
    for a, b in ((-1.64, -0.06), (0.06, 1.64)):
        plate(a, b, 0.64, 2.96, 0.16, "k_wall", cut=0.14, proud=0.05, sink=0.0)
    # Recessed vertical architectural light slit down the center seam
    strip((0.0, 0.16, 0.72), (0.0, 0.16, 2.88), width=0.045, slot="k_sign")
    cbox((-HALF, IN, 0.56), (HALF, 0.24, 3.04))


@block("tower", "wall", tags=("window", "glazed"))
def tower_wall_glazed():
    """A high-rise curtain-wall bay: recessed lit windows behind canted armored sun-louvres and vertical mullions."""
    tower_spandrel()
    for a, b in ((-HALF, -1.78), (1.78, HALF)):
        box((a, IN, 0.56), (b, 0.22, 3.04), "k_frame", kind="plate")
    # Recessed lit interior glass plane
    box((-1.78, -0.02, 0.56), (1.78, 0.02, 3.04), "k_window", kind="raw")
    box((-1.78, 0.04, 0.56), (1.78, 0.065, 3.04), "glass", kind="raw")
    # Three vertical raking mullions + angled horizontal brise-soleil blades
    for f in (-0.90, 0.0, 0.90):
        profile([(0.06, 0.56), (0.34, 0.56), (0.28, 3.04), (0.06, 3.04)], f - 0.045, f + 0.045, "k_frame", kind="trim")
    for u in (1.18, 2.42):
        hexa([(-1.76, 0.08, u), (1.76, 0.08, u), (1.76, 0.34, u - 0.08), (-1.76, 0.34, u - 0.08),
              (-1.76, 0.08, u + 0.045), (1.76, 0.08, u + 0.045), (1.76, 0.34, u - 0.035), (-1.76, 0.34, u - 0.035)], "k_trim", kind="trim")
    strip((-1.6, 0.36, 0.28), (1.6, 0.36, 0.28), width=0.03, slot="k_sign")
    cbox((-HALF, IN, 0.56), (HALF, 0.24, 3.04))


@block("tower", "wall", tags=("solid", "accent"))
def tower_wall_fins():
    """A signature high-rise architectural fin bay: five deep sweeping tapered blades with recessed light channels between them."""
    tower_spandrel()
    box((-HALF, IN, 0.56), (HALF, 0.16, 3.04), "k_wall2", kind="plate", faces={"-r": "k_dark"})
    lining(-HALF, HALF, 0.56, 3.04)
    for i in range(5):
        f = -1.6 + i * 0.8
        profile([(0.14, 0.0), (0.64, 0.0), (0.68, 0.56), (0.56, 3.04), (0.62, H), (0.14, H)], f - 0.055, f + 0.055, "k_accent" if i % 2 == 0 else "k_wall", kind="trim")
        if i < 4:
            strip((f + 0.4, 0.16, 0.68), (f + 0.4, 0.16, 2.92), width=0.04, slot="k_sign")
    cbox((-HALF, IN, 0.0), (HALF, 0.52, H))


@block("tower", "corner", tags=("wall_corner",))
def tower_corner():
    """A monumental chamfered skyscraper corner pylon with twin recessed light reveals running full storey height."""
    octa_rings((0.0, 0.0), [(0.0, 0.72), (0.56, 0.72), (0.68, 0.62), (2.96, 0.62), (3.12, 0.74), (H, 0.74)], "k_frame", n=8)
    # Outer chamfered armor spine plate on the 45° diagonal
    a = math.radians(45.0)
    ca, sa = math.cos(a), math.sin(a)
    with placed((0.58 * ca, 0.58 * sa, 0.0), forward=(-sa, ca, 0.0)):
        plate(-0.24, 0.24, 0.64, 2.96, 0.0, "k_wall", cut=0.06, proud=0.06, sink=0.0)
        strip((-0.18, 0.02, 0.66), (-0.18, 0.02, 2.94), width=0.035, slot="k_sign")
        strip((0.18, 0.02, 0.66), (0.18, 0.02, 2.94), width=0.035, slot="k_sign")
    cprism([(0.66 * math.cos(math.radians(22.5 + 45 * i)), 0.66 * math.sin(math.radians(22.5 + 45 * i)), 0.0) for i in range(8)], (0, 0, H))


@block("tower", "edge", tags=("roof_edge", "crown"))
def tower_crown():
    """A sweeping 2.4m-tall skyscraper crown parapet leaning out over the facade with illuminated crest channel and mechanical louvers."""
    profile([(IN, 0.0), (0.38, 0.0), (0.64, 1.45), (0.64, 2.15), (0.34, 2.40), (-0.30, 2.40), (-0.42, 1.85), (-0.42, 0.25), (IN, 0.25)], -HALF, HALF, "k_wall2")
    for f0, f1 in ((-1.86, -0.08), (0.08, 1.86)):
        plate(f0, f1, 0.35, 1.95, 0.54, "k_wall", cut=0.14, proud=0.05, sink=0.0, lean=-0.12)
    # Heavy vertical crown ribs
    for f in (-HALF + 0.14, 0.0, HALF - 0.14):
        profile([(0.34, 0.0), (0.76, 1.45), (0.76, 2.30), (0.42, 2.55), (0.20, 2.55), (0.20, 0.0)], f - 0.08, f + 0.08, "k_frame", kind="trim")
    strip((-HALF + 0.15, 0.64, 1.95), (HALF - 0.15, 0.64, 1.95), width=0.08, slot="k_sign")
    strip((-HALF + 0.15, 0.42, 0.14), (HALF - 0.15, 0.42, 0.14), width=0.05, slot="k_lamp")
    cbox((-HALF, -0.42, 0.0), (HALF, 0.72, 2.45))


@block("tower", "corner", tags=("roof_corner", "crown"))
def tower_crown_corner():
    """Monumental corner fin turret terminating two tower crowns, with vertical crest blade and aviation beacon."""
    octa_rings((0.0, 0.0), [(0.0, 0.74), (1.45, 0.96), (2.40, 0.90), (2.95, 0.56), (3.20, 0.44)], "k_frame", n=8)
    octa((0.0, 0.0), 0.98, 1.88, 2.02, "k_sign", kind="raw")
    octa((0.0, 0.0), 0.14, 3.20, 3.45, "k_beacon", kind="raw")
    cprism([(0.82 * math.cos(math.radians(22.5 + 45 * i)), 0.82 * math.sin(math.radians(22.5 + 45 * i)), 0.0) for i in range(8)], (0, 0, 3.2))


@block("tower", "free", cells=2, tags=("mast", "landmark", "spire"))
def tower_spire():
    """An eighteen-metre rooftop skyscraper spire: stepped faceted pedestal, four sweeping aerodynamic fins around a glowing light core, sensor rings, and aviation beacon."""
    # Stepped octagonal armored pedestal base
    octa_rings((0.0, 0.0), [(0.0, 2.4), (0.6, 2.4), (1.4, 1.8), (3.8, 1.5), (4.6, 1.0), (14.8, 0.24), (16.6, 0.10), (18.0, 0.03)], "k_wall2", n=8)
    # Four sweeping external blade fins
    for k in range(4):
        a = math.radians(45.0 + 90.0 * k)
        with placed((0.0, 0.0, 0.0), forward=(math.cos(a), math.sin(a), 0.0)):
            profile([(0.85, 0.6), (2.75, 0.6), (2.75, 1.4), (1.45, 6.0), (0.75, 11.8), (0.28, 15.2), (0.20, 15.2)], -0.09, 0.09, "k_frame", kind="plate")
            strip((0.0, 2.25, 1.6), (0.0, 1.15, 7.6), width=0.07, slot="k_sign")
    # Glowing vertical light core slits + twin emitter rings
    for u, rad in ((4.2, 1.65), (7.8, 1.15), (11.2, 0.72)):
        coil_ring((0.0, 0.0), rad, u, thick=0.14, tall=0.26, lit="k_sign")
    octa((0.0, 0.0), 0.22, 14.8, 15.6, "k_lamp", kind="raw")
    octa((0.0, 0.0), 0.14, 17.7, 18.2, "k_beacon", kind="raw")
    note_light("beacon", (0.0, 0.0, 18.4), colour=(1.0, 0.12, 0.06), lumens=8000, radius=16.0)
    note_light("sign", (0.0, 0.0, 8.0), colour=(0.55, 0.9, 1.0), lumens=24000, radius=20.0)
    cprism([(2.2 * math.cos(math.radians(a2)), 2.2 * math.sin(math.radians(a2)), 0.0) for a2 in range(0, 360, 45)], (0, 0, 4.6))
    cbox((-0.9, -0.9, 4.6), (0.9, 0.9, 16.0))


@block("tower", "wall", tags=("window", "open", "lobby"))
def tower_lobby_wall():
    """A monumental ground-floor tower lobby bay: dark granite plinth, raking architectural piers, full transparent glazing, illuminated header soffit."""
    profile([(IN, 0.0), (0.36, 0.0), (0.36, 0.36), (0.24, 0.46), (IN, 0.46)], -HALF, HALF, "k_wall2")
    profile([(IN, 3.04), (0.24, 3.04), (0.46, 3.24), (0.46, H), (IN, H)], -HALF, HALF, "k_trim")
    skirting(-HALF, HALF, lamp=True)
    # Raking structural lobby piers at edges
    for f in (-HALF + 0.22, HALF - 0.22):
        profile([(IN, 0.0), (0.58, 0.0), (0.44, 3.04), (0.52, H), (IN, H)], f - 0.22, f + 0.22, "k_frame")
    # Transparent full-bay glass with crisp mullion bars
    box((-1.56, 0.02, 0.46), (1.56, 0.05, 3.04), "glass", kind="raw")
    for f in (-0.52, 0.52):
        box((f - 0.035, 0.0, 0.46), (f + 0.035, 0.16, 3.04), "k_metal", kind="trim")
    box((-1.56, 0.22, 3.025), (1.56, 0.42, 3.045), "k_panel", kind="raw")
    cbox((-HALF, IN, 0.0), (HALF, 0.38, H))


@block("tower", "wall", tags=("door", "lobby"))
def tower_lobby_door():
    """A grand tower entrance: wide open clipped portal with recessed light reveal, retracted glass leaves, and deep sweeping cantilevered marquee canopy."""
    o = (-1.25, 1.25, 2.75)
    for a, b in ((-HALF, o[0] - 0.22), (o[1] + 0.22, HALF)):
        profile([(IN, 0.0), (0.54, 0.0), (0.42, 3.04), (0.48, H), (IN, H)], a, b, "k_frame")
    profile([(IN, 3.04), (0.24, 3.04), (0.48, 3.24), (0.48, H), (IN, H)], -HALF, HALF, "k_trim")
    portal(o[0], o[1], o[2], cut=0.38, width=0.22, r1=0.50, slot="k_trim")
    # Glowing portal reveal strips
    for p0, p1, out in (((o[0] + 0.005, 0.24, 0.15), (o[0] + 0.005, 0.24, o[2] - 0.45), (1.0, 0.0, 0.0)),
                        ((o[1] - 0.005, 0.24, 0.15), (o[1] - 0.005, 0.24, o[2] - 0.45), (-1.0, 0.0, 0.0)),
                        ((o[0] + 0.45, 0.24, o[2] - 0.005), (o[1] - 0.45, 0.24, o[2] - 0.005), (0.0, 0.0, -1.0))):
        strip(p0, p1, width=0.06, slot="k_sign", out=out)
    for f0, f1 in ((o[0], o[0] + 0.14), (o[1] - 0.14, o[1])):
        box((f0, 0.02, 0.02), (f1, 0.07, o[2] - 0.4), "glass", kind="raw")
    # Deep cantilevered marquee canopy projecting 2.4 m out
    profile([(0.44, 3.02), (2.15, 3.02), (2.45, 3.16), (2.45, 3.44), (2.10, 3.54), (0.44, 3.54)], -1.9, 1.9, "k_wall2")
    box((-1.65, 2.45, 3.22), (1.65, 2.465, 3.38), "k_sign", kind="raw")
    box((-1.55, 0.65, 3.005), (1.55, 1.95, 3.02), "k_panel", kind="raw")
    box((o[0], IN - 0.04, -0.005), (o[1], 0.70, 0.02), "k_metal", kind="trim")
    note_light("door_lamp", (0.0, 1.4, 2.8), lumens=22000, radius=13.0)
    cbox((-1.9, 0.44, 3.02), (1.9, 2.45, 3.54))


@block("tower", "post", tags=("post", "buttress"))
def tower_buttress():
    """A deep external architectural tower buttress rib standing at a grid node, with glowing spine channel."""
    profile([(IN - 0.02, 0.0), (0.98, 0.0), (0.98, 0.45), (0.68, 1.8), (0.58, 3.1), (0.72, 3.4), (0.72, H), (IN - 0.02, H)], -0.18, 0.18, "k_frame")
    strip((0.0, 0.80, 0.6), (0.0, 0.60, 3.0), width=0.055, slot="k_sign")
    cbox((-0.18, IN, 0.0), (0.18, 0.82, H))


# ----------------------------------------------------------------------------------------------
# PORT LANDMARKS, TERRACES & WALKABLE ARCHITECTURE
# ----------------------------------------------------------------------------------------------

@block("prop", "free", cells=2, tags=("landmark", "tower", "control"))
def control_tower():
    """A multi-storey canted air-traffic control tower (19.5 m tall): armoured shaft with three sweeping buttresses, cantilevered 360° glass observation deck, visor roof, and radar masts."""
    # Heavy faceted base pedestal + tapering armored shaft
    octa_rings((0.0, 0.0), [(0.0, 2.8), (0.5, 2.8), (1.2, 2.2), (9.8, 1.65), (10.5, 2.4)], "k_wall2", n=8)
    # Three sweeping external raking structural buttress fins
    for k in range(3):
        a = math.radians(90.0 + 120.0 * k)
        with placed((0.0, 0.0, 0.0), forward=(math.cos(a), math.sin(a), 0.0)):
            profile([(1.4, 0.0), (3.4, 0.0), (3.4, 0.8), (2.2, 8.8), (3.4, 10.6), (1.6, 10.6)], -0.24, 0.24, "k_frame")
            strip((0.0, 3.05, 1.4), (0.0, 2.35, 8.2), width=0.07, slot="k_sign")
    # Entry airlock collar at ground level (+R face)
    profile([(1.8, 0.0), (3.1, 0.0), (3.1, 2.7), (2.7, 3.1), (1.8, 3.1)], -1.0, 1.0, "k_frame")
    box((-0.7, 3.08, 0.0), (0.7, 3.14, 2.4), "k_accent", kind="trim")
    strip((-0.65, 3.14, 2.55), (0.65, 3.14, 2.55), width=0.06, slot="k_lamp")
    # Cantilevered octagonal observation cab (U = 10.5..14.0) with outward-raked panoramic glazing
    octa_rings((0.0, 0.0), [(10.5, 2.4), (11.1, 3.6), (11.6, 3.8)], "k_wall", n=8)
    octa((0.0, 0.0), 3.82, 11.2, 11.32, "k_sign", kind="raw", n=8)
    # Recessed lit control room core + outward-raked glass cab
    octa((0.0, 0.0), 2.5, 11.6, 13.5, "k_window", kind="raw", n=8)
    octa_rings((0.0, 0.0), [(11.6, 3.55), (13.6, 4.05)], "glass", kind="raw", n=8)
    # Eight angled corner window mullions
    for i in range(8):
        a = math.radians(22.5 + 45.0 * i)
        bar((3.58 * math.cos(a), 3.58 * math.sin(a), 11.55), (4.10 * math.cos(a), 4.10 * math.sin(a), 13.65), 0.16, 0.22, "k_frame", kind="trim")
    # Deep overhanging faceted visor roof
    octa_rings((0.0, 0.0), [(13.55, 4.15), (13.85, 4.75), (14.35, 4.55), (14.85, 3.2), (15.1, 2.6)], "k_wall2", n=8)
    # Roof comms equipment: sensor dome + twin aerial masts + aviation beacon
    octa_rings((0.0, 0.0), [(15.1, 1.3), (15.6, 1.3), (16.4, 0.6), (16.8, 0.3)], "k_frame", n=8)
    ball((0.0, 0.0, 16.4), 0.95, "k_tank", n=10, kind="round", squash=0.75)
    for f, h_m in ((-1.8, 19.4), (1.8, 18.2)):
        octa_rings((f, 0.0), [(14.9, 0.16), (h_m, 0.05)], "k_frame", n=6)
        octa((f, 0.0), 0.10, h_m, h_m + 0.22, "k_beacon", kind="raw")
    note_light("beacon", (-1.8, 0.0, 19.6), colour=(1.0, 0.12, 0.06), lumens=8000, radius=16.0)
    note_light("street_lamp", (0.0, 0.0, 12.6), colour=(0.65, 0.92, 1.0), lumens=45000, radius=26.0)
    cprism([(2.8 * math.cos(math.radians(a2)), 2.8 * math.sin(math.radians(a2)), 0.0) for a2 in range(0, 360, 45)], (0, 0, 14.8))


@block("works", "free", cells=2, tags=("pad", "crane", "landmark"))
def pad_gantry():
    """A thirteen-metre landing-pad service gantry and umbilical crane: heavy armoured tower with cantilevered fueling boom projecting toward +R, floodlights, and top beacon."""
    # Heavy stabilizer base feet + canted gantry spine tower
    profile([(-1.6, 0.0), (1.6, 0.0), (1.4, 0.6), (-1.4, 0.6)], -1.8, 1.8, "k_base2")
    profile([(-1.2, 0.6), (1.2, 0.6), (1.0, 11.4), (1.4, 12.2), (-0.8, 12.2), (-1.2, 11.4)], -1.1, 1.1, "k_wall2")
    for u in (2.2, 5.0, 7.8):
        plate(-0.85, 0.85, u, u + 2.1, 1.08, "k_wall", cut=0.14, proud=0.05)
    # Hazard bands at base
    for i in range(4):
        box((-1.0 + i * 0.55, 1.2, 0.7), (-0.7 + i * 0.55, 1.22, 1.3), "k_hazard", kind="raw")
    strip((-0.95, 1.12, 1.8), (-0.95, 1.04, 10.6), width=0.06, slot="k_sign")
    strip((0.95, 1.12, 1.8), (0.95, 1.04, 10.6), width=0.06, slot="k_sign")
    # Cantilevered articulated umbilical/service boom projecting 6.8 m toward +R
    profile([(0.8, 9.2), (6.6, 10.2), (7.0, 10.6), (7.0, 11.4), (6.4, 11.8), (0.8, 11.8)], -0.65, 0.65, "k_accent")
    # Diagonal raking support strut under boom
    bar((0.0, 1.0, 5.2), (0.0, 5.4, 10.1), 0.36, 0.36, "k_frame", kind="plate")
    # Service pipes along boom + hanging umbilical coupler head
    for f in (-0.38, 0.38):
        pipe([(f, 0.8, 10.8), (f, 6.4, 11.2), (f, 6.4, 8.6)], 0.11, "k_pipe", n=6)
    octa_rings((0.0, 6.4), [(7.6, 0.42), (8.2, 0.62), (9.6, 0.58)], "k_frame", n=8)
    octa((0.0, 6.4), 0.45, 7.52, 7.6, "k_lamp", kind="raw")
    # Floodlight bar + top aviation beacon
    box((-0.6, 4.0, 9.65), (0.6, 5.6, 9.76), "k_lamp", kind="raw")
    octa((0.0, 0.3), 0.16, 12.2, 12.5, "k_beacon", kind="raw")
    note_light("flood", (0.0, 5.2, 9.2), lumens=140000, radius=38.0)
    note_light("beacon", (0.0, 0.3, 12.7), colour=(1.0, 0.12, 0.06), lumens=6000, radius=12.0)
    cbox((-1.5, -1.5, 0.0), (1.5, 1.5, 12.2))
    cbox((-0.7, 1.2, 9.2), (0.7, 7.0, 11.8))


@block("prop", "edge", cells=2, tags=("pad", "barrier"))
def blast_wall():
    """An eight-metre angled thruster blast deflector framing landing pads: canted composite shield (+R faces pad), heavy rear hydraulic struts, hazard trim, and warning lamps."""
    # Heavy ground anchor plinth
    box((-M, -1.6, 0.0), (M, 0.65, 0.32), "k_base2", kind="plate")
    # Main canted blast deflector shield leaning back from +R (pad side) toward -R
    profile([(0.45, 0.25), (0.65, 0.25), (-0.75, 3.15), (-1.05, 3.15), (-1.05, 2.85), (0.20, 0.25)], -M + 0.06, M - 0.06, "k_wall2")
    # Three proud ribbed armor deflection panels on the pad-facing slope
    for f0 in (-3.6, -1.1, 1.4):
        hexa([(f0, 0.58, 0.48), (f0 + 2.2, 0.58, 0.48), (f0 + 2.2, 0.66, 0.52), (f0, 0.66, 0.52),
              (f0, -0.58, 2.88), (f0 + 2.2, -0.58, 2.88), (f0 + 2.2, -0.50, 2.92), (f0, -0.50, 2.92)], "k_wall", kind="plate")
    # Hazard chevron top & base strips
    for i in range(8):
        f = -3.6 + i * 0.96
        box((f, -0.78, 3.15), (f + 0.50, -0.66, 3.20), "k_hazard", kind="raw")
    # Four heavy rear raking buttress struts
    for f in (-3.2, -1.05, 1.05, 3.2):
        profile([(-1.55, 0.30), (-1.15, 0.30), (-0.40, 2.40), (-0.75, 2.40)], f - 0.14, f + 0.14, "k_frame", kind="plate")
    # Warning beacons at ends
    for f in (-3.7, 3.7):
        octa((f, -0.88), 0.10, 3.15, 3.34, "k_beacon", kind="raw")
    strip((-3.4, 0.44, 0.85), (3.4, 0.44, 0.85), width=0.05, slot="k_sign")
    cbox((-M, -1.5, 0.0), (M, 0.65, 3.2))


@block("ground", "edge", tags=("terrace", "wall"))
def terrace_wall():
    """A 4m-wide, 3.6m-tall monumental retaining wall for multi-level elevated plazas: canted architectural concrete face, structural ribs, upper cove light, and integrated parapet guard rail."""
    # Canted retaining wall body (R = -0.25..+0.48 at base, tapering to +0.18 at U = H)
    profile([(-0.25, -0.4), (0.50, -0.4), (0.50, 0.25), (0.20, H), (-0.25, H)], -HALF, HALF, "k_base")
    # Proud recessed architectural concrete/armor panel face
    plate(-1.72, 1.72, 0.45, H - 0.45, 0.44, "k_wall2", cut=0.14, proud=0.05, sink=0.0, lean=0.09)
    # Heavy vertical structural ribs at bay ends
    for f in (-HALF + 0.16, HALF - 0.16):
        profile([(-0.1, 0.0), (0.64, 0.0), (0.36, H), (-0.1, H)], f - 0.16, f + 0.16, "k_frame")
    # Upper overhanging plaza coping lip + downward cove light strip
    profile([(-0.25, H - 0.28), (0.42, H - 0.28), (0.46, H), (-0.25, H)], -HALF, HALF, "k_trim")
    strip((-HALF + 0.2, 0.42, H - 0.14), (HALF - 0.2, 0.42, H - 0.14), width=0.05, slot="k_lamp")
    # Sleek safety parapet guard rail on top of the terrace edge (U = H..H+1.05)
    rail_run(-HALF, HALF, 0.28, H, height=1.02, posts=3)
    note_light("street_lamp", (0.0, 1.4, H - 0.3), lumens=14000, radius=11.0)
    cbox((-HALF, -0.25, -0.4), (HALF, 0.50, H))


@block("ground", "corner", tags=("terrace", "corner"))
def terrace_corner():
    """Monumental corner bastion where two elevated terrace walls meet, rising to parapet height with a glowing corner marker."""
    octa_rings((0.0, 0.0), [(-0.4, 0.74), (0.3, 0.74), (H, 0.56), (H + 1.08, 0.52)], "k_frame", n=8)
    octa((0.0, 0.0), 0.56, H + 0.88, H + 0.96, "k_sign", kind="raw", n=8)
    cprism([(0.65 * math.cos(math.radians(22.5 + 45 * i)), 0.65 * math.sin(math.radians(22.5 + 45 * i)), -0.4) for i in range(8)], (0, 0, H + 1.5))


@block("ground", "edge", cells=2, tags=("terrace", "stair"))
def grand_stair():
    """A 4m-wide monumental terraced staircase climbing a full storey (U = 0..H) from R = +5.6 up to an elevated terrace edge at R = 0, with sculpted cheek walls, central handrail, and riser accent lights."""
    run0, run1 = 5.6, 0.0
    steps = 18
    rise = H / steps
    going = (run0 - run1) / steps
    # Solid stepped base core + crisp treads with subtle glowing riser accent on every 3rd step
    for i in range(steps):
        r_front = run0 - i * going
        r_back = run0 - (i + 1) * going
        u_top = (i + 1) * rise
        box((-1.68, r_back - 0.04, max(0.0, u_top - 0.36)), (1.68, r_front, u_top), "k_base", kind="raw", faces={"+u": "k_floor"})
        if i % 3 == 0:
            box((-1.52, r_front - 0.005, u_top - rise * 0.45), (1.52, r_front + 0.01, u_top - rise * 0.25), "k_sign", kind="raw")
    # Solid stepped under-carriage so there are no gaps underneath
    profile([(run1, -0.3), (run0, -0.3), (run0, 0.05), (run1, H - 0.15)], -1.72, 1.72, "k_base2", kind="raw")
    # Sculpted flanking cheek walls with illuminated coping rails
    for side in (-1.0, 1.0):
        f0, f1 = sorted((side * 1.68, side * 2.02))
        profile([(run1 - 0.1, -0.3), (run0 + 0.2, -0.3), (run0 + 0.2, 1.05), (run1 - 0.1, H + 1.05)], f0, f1, "k_wall2")
        bar((side * 1.85, run0 + 0.1, 1.12), (side * 1.85, run1 - 0.05, H + 1.12), 0.10, 0.06, "k_metal", kind="trim")
        strip((side * 2.02, run0 - 0.3, 0.65), (side * 2.02, run1 + 0.3, H + 0.55), width=0.04, slot="k_sign", out=(side, 0.0, 0.0))
        cbox((f0, run1, 0.0), (f1, run0 + 0.2, H + 1.05))
    # Central sleek divider handrail
    for r_p, u_p in ((run0 - 0.4, 0.25), (run0 * 0.5, H * 0.5), (run1 + 0.4, H - 0.25)):
        octa((0.0, r_p), 0.045, u_p, u_p + 1.0, "k_frame", kind="raw", n=6)
    bar((0.0, run0 - 0.3, 1.2), (0.0, run1 + 0.2, H + 0.85), 0.06, 0.05, "k_metal", kind="trim")
    note_light("street_lamp", (0.0, 2.8, H + 0.4), lumens=18000, radius=14.0)
    note_walk([(0.0, 6.4, 0.0), (0.0, 2.8, H * 0.5), (0.0, -0.8, H)])
    # Smooth walkable ramp collider
    chexa([(-1.68, run0, 0.0), (1.68, run0, 0.0), (1.68, run0, 0.04), (-1.68, run0, 0.04),
           (-1.68, run1, H - 0.04), (1.68, run1, H - 0.04), (1.68, run1, H), (-1.68, run1, H)], tag="ramp")


@block("plaza", "wall", tags=("overhang", "window"))
def cantilever_bay():
    """An overhanging upper-storey cantilevered bay projecting 1.35 m outward on sculpted raking brackets, with panoramic raked window slit and downward soffit light."""
    # Rear structural wall spine + interior lining
    box((-HALF, IN, 0.0), (HALF, 0.12, H), "k_dark", kind="raw")
    lining(-HALF, HALF, 0.1, H - 0.2)
    # Sculpted canted overhang body projecting out to R = 1.35 m
    profile([(0.10, 0.55), (1.15, 0.82), (1.35, 1.08), (1.35, 3.12), (1.10, 3.45), (0.30, H), (0.10, H)], -HALF + 0.08, HALF - 0.08, "k_wall")
    # Two heavy raking structural under-brackets
    for f in (-1.55, 1.55):
        profile([(0.08, 0.0), (0.38, 0.0), (1.20, 0.85), (1.20, 1.05), (0.08, 0.80)], f - 0.12, f + 0.12, "k_frame")
    # Panoramic recessed glowing window band across cantilevered face
    box((-1.68, 1.24, 1.38), (1.68, 1.355, 2.74), "k_dark", kind="raw")
    box((-1.62, 1.33, 1.44), (1.62, 1.352, 2.68), "k_window", kind="raw")
    box((-1.62, 1.355, 1.44), (1.62, 1.375, 2.68), "glass", kind="raw")
    for f in (-0.56, 0.56):
        box((f - 0.04, 1.34, 1.42), (f + 0.04, 1.44, 2.70), "k_trim", kind="trim")
    # Downward soffit light panel illuminating the street/sidewalk below
    box((-1.35, 0.40, 0.66), (1.35, 0.96, 0.68), "k_panel", kind="raw")
    strip((-1.65, 1.36, 1.12), (1.65, 1.36, 1.12), width=0.04, slot="k_sign")
    note_light("canopy", (0.0, 0.85, 0.4), lumens=12000, radius=10.0)
    cbox((-HALF, IN, 0.0), (HALF, 0.14, H))
    cbox((-HALF, 0.14, 0.65), (HALF, 1.38, H))


@block("plaza", "tile", tags=("roof", "vault"))
def vault_roof():
    """A faceted sci-fi vaulted roof bay: chamfered arched shell with structural ribs and a central illuminated clerestory ridge."""
    # Structural flat ceiling soffit deck at U = 0
    box((-HALF, -HALF, 0.0), (HALF, HALF, 0.20), "k_dark", kind="raw", faces={"-u": "k_inner"})
    # Faceted 5-segment vault shell spanning R = -HALF..+HALF, rising to U = 1.65
    vault_pts = [(-HALF, 0.20), (-1.45, 1.18), (-0.55, 1.62), (0.55, 1.62), (1.45, 1.18), (HALF, 0.20),
                 (HALF - 0.24, 0.20), (1.28, 1.00), (0.48, 1.38), (-0.48, 1.38), (-1.28, 1.00), (-HALF + 0.24, 0.20)]
    profile(vault_pts, -HALF, HALF, "k_roof")
    # Three proud external structural arch ribs
    rib_pts = [(-HALF, 0.20), (-1.52, 1.26), (-0.58, 1.74), (0.58, 1.74), (1.52, 1.26), (HALF, 0.20),
               (HALF - 0.14, 0.20), (1.40, 1.16), (0.52, 1.60), (-0.52, 1.60), (-1.40, 1.16), (-HALF + 0.14, 0.20)]
    for f in (-HALF, -0.10, HALF - 0.20):
        profile(rib_pts, f, f + 0.20, "k_frame", kind="trim")
    # Clerestory glass & light ridge along top crown
    box((-HALF + 0.22, -0.44, 1.60), (HALF - 0.22, 0.44, 1.68), "k_panel", kind="raw")
    box((-HALF + 0.22, -0.46, 1.68), (HALF - 0.22, 0.46, 1.71), "glass", kind="raw")
    cbox((-HALF, -HALF, 0.0), (HALF, HALF, 1.72))


@block("plaza", "corner", tags=("wall_corner", "chamfer"))
def chamfer_corner():
    """A monumental 45° wide chamfered architectural corner bay with vertical glazed slit, raking fins, and recessed light reveal."""
    # Wide octagonal corner drum with pronounced 45° face toward (+F, +R)
    octa_rings((0.0, 0.0), [(0.0, 1.08), (0.48, 1.08), (0.58, 0.94), (3.02, 0.94), (3.16, 1.12), (H, 1.12)], "k_wall", n=8)
    a = math.radians(45.0)
    ca, sa = math.cos(a), math.sin(a)
    with placed((0.88 * ca, 0.88 * sa, 0.0), forward=(-sa, ca, 0.0)):
        # Recessed vertical window slit on the 45° diagonal face
        box((-0.26, -0.02, 0.68), (0.26, 0.02, 2.94), "k_window", kind="raw")
        box((-0.26, 0.025, 0.68), (0.26, 0.045, 2.94), "glass", kind="raw")
        for f in (-0.34, 0.34):
            profile([(0.0, 0.56), (0.24, 0.56), (0.18, 3.04), (0.0, 3.04)], f - 0.06, f + 0.06, "k_frame", kind="trim")
        strip((-0.28, 0.05, 0.72), (-0.28, 0.05, 2.90), width=0.035, slot="k_sign")
        strip((0.28, 0.05, 0.72), (0.28, 0.05, 2.90), width=0.035, slot="k_sign")
    cprism([(1.02 * math.cos(math.radians(22.5 + 45 * i)), 1.02 * math.sin(math.radians(22.5 + 45 * i)), 0.0) for i in range(8)], (0, 0, H))


@block("room", "free", tags=("stair", "interior"))
def interior_stair():
    """An indoor walkable sci-fi staircase climbing one storey (U = 0..H) along F from -1.8 to +1.8: cantilevered treads, glowing riser strips, glass balustrades, and walkable ramp collider."""
    run0, run1 = -1.8, 1.8
    half_w = 0.82
    steps = 16
    rise = H / steps
    going = (run1 - run0) / steps
    # Twin central structural stringer beams
    for r in (-0.42, 0.42):
        hexa([(run0 - 0.1, r - 0.07, 0.0), (run0 + 0.35, r - 0.07, 0.0), (run0 + 0.35, r + 0.07, 0.0), (run0 - 0.1, r + 0.07, 0.0),
              (run1 - 0.35, r - 0.07, H - 0.08), (run1 + 0.1, r - 0.07, H - 0.08), (run1 + 0.1, r + 0.07, H - 0.08), (run1 - 0.35, r + 0.07, H - 0.08)], "k_frame", kind="plate")
    # Cantilevered sci-fi treads with glowing under-nose accent strip
    for i in range(steps):
        f0 = run0 + i * going
        u_t = (i + 1) * rise
        box((f0, -half_w, u_t - 0.055), (f0 + going + 0.03, half_w, u_t), "k_wall2", kind="trim", faces={"+u": "k_floor"})
        if i % 2 == 0:
            box((f0 - 0.005, -half_w + 0.12, u_t - 0.05), (f0 + 0.01, half_w - 0.12, u_t - 0.03), "k_sign", kind="raw")
    # Glass and metal balustrades along both sides
    for side in (-1.0, 1.0):
        r = side * (half_w + 0.03)
        bar((run0, r, 0.95), (run1, r, H + 0.95), 0.05, 0.05, "k_metal", kind="trim")
        hexa([(run0, r - 0.012, 0.15), (run0, r + 0.012, 0.15), (run0, r + 0.012, 0.92), (run0, r - 0.012, 0.92),
              (run1, r - 0.012, H + 0.15), (run1, r + 0.012, H + 0.15), (run1, r + 0.012, H + 0.92), (run1, r - 0.012, H + 0.92)], "glass", kind="raw")
        for f_p, u_p in ((run0 + 0.1, 0.1), (0.0, H * 0.5), (run1 - 0.1, H - 0.1)):
            octa((f_p, r), 0.03, u_p, u_p + 0.92, "k_frame", kind="raw", n=6)
        cbox((run0, r - 0.04, 0.0), (run1, r + 0.04, H + 0.95), tag="rail")
    note_light("room", (0.0, 0.0, H * 0.5 + 1.4), lumens=9000, radius=7.0)
    note_walk([(run0 - 0.5, 0.0, 0.0), (0.0, 0.0, H * 0.5), (run1 + 0.5, 0.0, H)])
    chexa([(run0, -half_w, 0.0), (run0, half_w, 0.0), (run0, half_w, 0.04), (run0, -half_w, 0.04),
           (run1, -half_w, H - 0.04), (run1, half_w, H - 0.04), (run1, half_w, H), (run1, -half_w, H)], tag="ramp")


@block("room", "wall", tags=("interior", "partition"))
def interior_partition():
    """A sleek double-sided interior doorway divider wall: wide clipped portal opening, frosted glass side transoms, and recessed ambient light trim."""
    o = (-0.90, 0.90, 2.52)
    for a, b in ((-HALF, o[0] - 0.14), (o[1] + 0.14, HALF)):
        box((a, -0.09, 0.0), (b, 0.09, 1.05), "k_wall2", kind="plate")
        box((a, -0.09, 2.56), (b, 0.09, H), "k_wall2", kind="plate")
        box((a + 0.08, -0.015, 1.05), (b - 0.08, 0.015, 2.56), "glass", kind="raw")
        for side in (-1.0, 1.0):
            strip((a + 0.12, side * 0.09, 0.95), (b - 0.12, side * 0.09, 0.95), width=0.03, slot="k_sign", out=(0.0, side, 0.0))
        cbox((a, -0.10, 0.0), (b, 0.10, H))
    box((o[0] - 0.14, -0.09, o[2] + 0.14), (o[1] + 0.14, 0.09, H), "k_wall2", kind="plate")
    portal(o[0], o[1], o[2], cut=0.28, width=0.14, r0=-0.12, r1=0.12, slot="k_trim")
    strip((o[0] + 0.35, 0.0, o[2] - 0.005), (o[1] - 0.35, 0.0, o[2] - 0.005), width=0.06, slot="k_lamp", out=(0.0, 0.0, -1.0))
    cbox((o[0] - 0.14, -0.10, o[2]), (o[1] + 0.14, 0.10, H))


@block("prop", "free", cells=3, tags=("gate", "landmark", "arch"))
def monument_arch():
    """A grand twelve-metre-wide, ten-metre-tall triumphal sci-fi starport concourse arch spanning along R, with canted twin pylons, illuminated soffit ribs, and beacons."""
    span = 6.2
    top = 9.8
    # Twin monumental raking pylons at R = -span and R = +span
    for side in (-1.0, 1.0):
        r0 = side * (span + 1.4)
        r1 = side * (span - 0.3)
        lo_r, hi_r = sorted((r0, r1))
        box((-1.3, lo_r - 0.2, 0.0), (1.3, hi_r + 0.2, 0.45), "k_base2", kind="plate")
        hexa([(-1.0, side * (span + 1.2), 0.45), (1.0, side * (span + 1.2), 0.45), (1.0, side * (span - 0.1), 0.45), (-1.0, side * (span - 0.1), 0.45),
              (-0.75, side * (span + 0.3), top), (0.75, side * (span + 0.3), top), (0.75, side * (span - 1.2), top), (-0.75, side * (span - 1.2), top)], "k_wall", kind="plate")
        # Outer dark armor fin & vertical light channel
        hexa([(-1.12, side * (span + 1.32), 0.45), (1.12, side * (span + 1.32), 0.45), (1.12, side * (span + 0.85), 0.45), (-1.12, side * (span + 0.85), 0.45),
              (-0.84, side * (span + 0.42), top + 0.8), (0.84, side * (span + 0.42), top + 0.8), (0.84, side * (span - 0.05), top + 0.8), (-0.84, side * (span - 0.05), top + 0.8)], "k_frame", kind="plate")
        for f_s in (-1.0, 1.0):
            strip((f_s * 0.90, side * (span + 0.45), 1.4), (f_s * 0.72, side * (span - 0.35), top - 1.2), width=0.08, slot="k_sign", out=(f_s, 0.0, 0.0))
        octa((0.0, side * (span + 0.1)), 0.18, top + 0.8, top + 1.08, "k_beacon", kind="raw")
        cbox((-1.2, min(side * (span + 1.3), side * (span - 0.2)), 0.0), (1.2, max(side * (span + 1.3), side * (span - 0.2)), top))
    # Sweeping arched crown span bridging between the two pylons
    profile([(-span - 0.2, top - 1.4), (-span + 1.4, top - 1.8), (span - 1.4, top - 1.8), (span + 0.2, top - 1.4),
             (span + 0.2, top + 0.4), (span - 1.2, top + 0.9), (-span + 1.2, top + 0.9), (-span - 0.2, top + 0.4)], -0.92, 0.92, "k_wall2")
    for f_s in (-1.0, 1.0):
        lo_f, hi_f = sorted((f_s * 0.92, f_s * 0.95))
        box((lo_f, -span + 1.8, top - 0.95), (hi_f, span - 1.8, top - 0.35), "k_sign", kind="raw")
    box((-0.35, -span + 1.6, top - 1.82), (0.35, span - 1.6, top - 1.78), "k_lamp", kind="raw")
    note_light("street_lamp", (0.0, 0.0, top - 2.2), lumens=48000, radius=28.0)


# ----------------------------------------------------------------------------------------------
# ORBITAL STATION SUPERSTRUCTURE (deck/hull): deep keel spines, thermal radiator wings,
# solar collector wings, docking arms, reactor pods, comms spires, hangar approach arches,
# and armored flight-deck skirts.
# ----------------------------------------------------------------------------------------------

@block("deck", "free", cells=2, tags=("hull", "keel"))
def hull_keel():
    """Eight metres of deep under-deck orbital keel spine along F (U = -6.5..0.0): canted armored keel plates, cross-braced structural truss ribs, and navigation light strips."""
    # Main tapered armored under-deck keel hull
    profile([(-3.2, 0.0), (3.2, 0.0), (2.8, -1.6), (1.8, -5.2), (1.0, -6.5), (-1.0, -6.5), (-1.8, -5.2), (-2.8, -1.6)], -M, M, "k_wall2")
    # Heavy external structural keel frames at ends & middle
    for f in (-M, -0.22, M - 0.44):
        profile([(-3.45, 0.0), (3.45, 0.0), (3.05, -1.7), (2.05, -5.3), (1.18, -6.7), (-1.18, -6.7), (-2.05, -5.3), (-3.05, -1.7)], f, f + 0.44, "k_frame")
    # Diagonal cross-bracing struts & glowing keel guidance strips
    for side in (-1.0, 1.0):
        strip((-M + 0.6, side * 2.35, -3.4), (M - 0.6, side * 2.35, -3.4), width=0.10, slot="k_sign", out=(0.0, side, 0.0))
        bar((-M + 0.5, side * 3.1, -0.6), (0.0, side * 1.9, -5.4), 0.16, 0.16, "k_frame", kind="trim")
        bar((M - 0.5, side * 3.1, -0.6), (0.0, side * 1.9, -5.4), 0.16, 0.16, "k_frame", kind="trim")
    # Under-slung keel sensor pod
    octa_rings((0.0, 0.0), [(-6.5, 0.8), (-7.2, 0.55), (-7.45, 0.25)], "k_trim", n=8)
    octa((0.0, 0.0), 0.18, -7.6, -7.45, "k_beacon", kind="raw")
    cbox((-M, -3.2, -6.5), (M, 3.2, 0.0))


@block("deck", "free", cells=2, tags=("hull", "keel"))
def hull_keel_cap():
    """Sweeping faceted bow/stern prow cap for an orbital station's keel spine, tapering forward along +F for 8 m."""
    rings = [
        [(-M, -3.2, 0.0), (-M, 3.2, 0.0), (-M, 2.8, -1.6), (-M, 1.8, -5.2), (-M, 1.0, -6.5), (-M, -1.0, -6.5), (-M, -1.8, -5.2), (-M, -2.8, -1.6)],
        [(0.0, -2.6, 0.0), (0.0, 2.6, 0.0), (0.0, 2.2, -1.3), (0.0, 1.3, -4.2), (0.0, 0.7, -5.0), (0.0, -0.7, -5.0), (0.0, -1.3, -4.2), (0.0, -2.2, -1.3)],
        [(M, -1.2, 0.0), (M, 1.2, 0.0), (M, 1.0, -0.7), (M, 0.6, -1.8), (M, 0.35, -2.2), (M, -0.35, -2.2), (M, -0.6, -1.8), (M, -1.0, -0.7)],
    ]
    loft_solid(rings, "k_wall2", kind="plate")
    # Forward navigation beacon & glowing trim
    octa((M - 0.2, 0.0), 0.22, -2.5, -2.15, "k_beacon", kind="raw")
    cbox((-M, -3.2, -6.5), (M, 3.2, 0.0))


@block("deck", "free", cells=4, tags=("hull", "radiator"))
def hull_radiator():
    """An eighteen-metre ribbed orbital thermal radiator wing boom extending outward along +R: articulated root truss, twin coolant manifolds, 12 glowing heat-dissipation vanes, and wingtip beacon."""
    # Root armored mounting bulkhead & truss boom extending along +R (0..18 m)
    box((-1.6, 0.0, -1.6), (1.6, 1.4, 1.6), "k_frame", kind="plate")
    for u in (-0.85, 0.85):
        bar((0.0, 0.8, u), (0.0, 17.8, u * 0.65), 0.34, 0.28, "k_frame", kind="plate")
        for f in (-0.42, 0.42):
            pipe([(f, 0.8, u * 0.55), (f, 17.2, u * 0.4)], 0.12, "k_pipe", n=6)
    # 12 large clipped thermal radiator vanes along the boom, glowing warm orange at their roots
    for i in range(12):
        r = 2.0 + i * 1.32
        taper = 1.0 - (i / 14.0) * 0.22
        w = 3.2 * taper
        h_v = 1.65 * taper
        # Upper & lower cantilevered flat clipped thermal vane
        loft_solid([[(f, r - 0.06, u) for f, u in clipped(-w, w, -h_v, h_v, 0.45)],
                    [(f, r + 0.06, u) for f, u in clipped(-w, w, -h_v, h_v, 0.45)]], "k_metal", kind="trim")
        # Glowing thermal core band near manifold root
        box((-w * 0.72, r - 0.075, -0.34), (w * 0.72, r + 0.075, 0.34), "k_flame", kind="raw")
    # Wingtip emitter cap & beacon
    box((-0.6, 17.6, -0.7), (0.6, 18.4, 0.7), "k_wall2", kind="plate")
    octa((0.0, 18.4), 0.16, -0.18, 0.18, "k_beacon", kind="raw")
    note_light("glow", (0.0, 10.0, 0.0), colour=(1.0, 0.48, 0.16), lumens=40000, radius=22.0)
    cbox((-3.2, 0.0, -1.7), (3.2, 18.4, 1.7))


@block("deck", "free", cells=4, tags=("hull", "solar"))
def hull_solar_wing():
    """A twenty-metre orbital solar/energy collector wing array extending outward along +R: cantilevered structural spine mast, twin framed photovoltaic wings with clipped outer tips, and wingtip strobe."""
    # Root armored swivel drum & central structural spine extending along +R (0..20 m)
    octa_rings((0.0, 0.0), [(-1.2, 1.3), (1.2, 1.3)], "k_frame", n=8)
    box((-0.42, 0.4, -0.32), (0.42, 19.6, 0.32), "k_frame", kind="plate")
    strip((0.0, 1.2, 0.33), (0.0, 19.2, 0.33), width=0.06, slot="k_sign", out=(0.0, 0.0, 1.0))
    # 5 pairs of framed collector wing panels (port & starboard along +/-F)
    for i in range(5):
        r0 = 1.6 + i * 3.55
        r1 = r0 + 3.25
        span_f = 4.6 - i * 0.22
        for side in (-1.0, 1.0):
            f_in = side * 0.52
            f_out = side * span_f
            lo_f, hi_f = sorted((f_in, f_out))
            # Outer clipped frame + dark solar cell inset + silver grid bus bars
            deck_plate(lo_f, hi_f, r0, r1, -0.05, slot="k_trim", cut=0.35, proud=0.10, kind="trim")
            box((lo_f + 0.16, r0 + 0.16, 0.05), (hi_f - 0.16, r1 - 0.16, 0.07), "k_dark", kind="raw")
            box((lo_f + 0.16, r0 + 0.16, -0.07), (hi_f - 0.16, r1 - 0.16, -0.05), "k_dark", kind="raw")
            # Cross-rib bus bar
            mid_r = 0.5 * (r0 + r1)
            box((lo_f + 0.10, mid_r - 0.04, -0.075), (hi_f - 0.10, mid_r + 0.04, 0.075), "k_metal", kind="raw")
            # Structural cross-arm connecting wing bay to central spine
            box((min(0.0, f_in), mid_r - 0.12, -0.14), (max(0.0, f_in), mid_r + 0.12, 0.14), "k_frame", kind="trim")
    # Wingtip beacon pod
    box((-0.5, 19.4, -0.4), (0.5, 20.2, 0.4), "k_wall2", kind="plate")
    octa((0.0, 20.2), 0.18, -0.18, 0.18, "k_beacon", kind="raw")
    cbox((-4.6, 0.0, -0.6), (4.6, 20.2, 0.6))


@block("deck", "free", cells=4, tags=("hull", "dock"))
def hull_dock_arm():
    """A sixteen-metre orbital docking arm extending outward along +R: armored octagonal transfer tube, under-slung structural truss, guide lights, and pressurized airlock docking collar."""
    # Root armored bulkhead collar
    box((-2.2, 0.0, 0.0), (2.2, 1.4, 4.4), "k_wall2", kind="plate")
    # Main octagonal armored transfer corridor tube (axis along +R at U = 2.2)
    with placed((0.0, 0.0, 0.0), forward=(0.0, 1.0, 0.0)):
        octa_f(0.8, 14.6, 2.2, 1.65, "k_wall", kind="plate")
        for along in (2.8, 6.2, 9.6, 13.0):
            octa_f(along - 0.22, along + 0.22, 2.2, 1.82, "k_frame", kind="plate")
        # Heavy terminal airlock docking collar ring (at +R = 14.6..16.2)
        octa_f(14.6, 15.6, 2.2, 2.25, "k_wall2", kind="plate")
        octa_f(15.6, 16.1, 2.2, 1.95, "k_metal", kind="trim")
        octa_f(16.05, 16.18, 2.2, 1.45, "k_dark", kind="raw")
        octa_f(15.2, 15.38, 2.2, 2.30, "k_sign", kind="raw")
    # Under-slung structural truss keel supporting the arm
    for side in (-1.0, 1.0):
        bar((side * 1.1, 0.6, 0.4), (side * 1.1, 14.4, 0.6), 0.22, 0.22, "k_frame", kind="trim")
        strip((side * 1.68, 1.8, 2.2), (side * 1.68, 14.2, 2.2), width=0.09, slot="k_sign", out=(side, 0.0, 0.0))
        for r_s in (3.0, 6.5, 10.0, 13.5):
            bar((side * 1.1, r_s - 1.5, 0.5), (side * 1.35, r_s, 1.4), 0.14, 0.14, "k_frame", kind="raw")
    # Docking alignment beacons on terminal collar
    for f_b, u_b in ((-2.1, 2.2), (2.1, 2.2), (0.0, 4.3), (0.0, 0.1)):
        octa((f_b, 15.9), 0.14, u_b - 0.14, u_b + 0.14, "k_beacon", kind="raw")
    note_light("beacon", (0.0, 16.4, 2.2), colour=(0.55, 0.9, 1.0), lumens=24000, radius=18.0)
    cbox((-2.2, 0.0, 0.0), (2.2, 16.2, 4.4))


@block("deck", "free", cells=2, tags=("hull", "reactor"))
def hull_reactor_pod():
    """An external orbital fusion containment pod: armored octagonal containment vessel clamped in twin field-coil rings, glowing plasma vents, radial cooling fins, and structural mounts."""
    # Heavy mounting plinth & cradle
    box((-2.8, -2.6, -0.6), (2.8, 2.6, 0.6), "k_frame", kind="plate")
    # Main octagonal fusion containment drum
    octa_rings((0.0, 0.0), [(0.6, 2.4), (1.4, 3.0), (5.2, 3.0), (6.0, 2.2), (6.6, 1.4)], "k_wall2", n=8)
    # Twin heavy magnetic containment coil rings with glowing plasma channels
    for u in (2.2, 4.2):
        coil_ring((0.0, 0.0), 3.05, u, thick=0.38, tall=0.56, lit="k_plasma")
    # Four radial armored cooling fin banks + glowing plasma core vents
    for k in range(4):
        a = math.radians(45.0 + 90.0 * k)
        with placed((0.0, 0.0, 0.0), forward=(math.cos(a), math.sin(a), 0.0)):
            profile([(2.6, 1.2), (4.1, 1.4), (4.2, 4.8), (2.6, 5.2)], -0.18, 0.18, "k_frame", kind="plate")
            box((-0.10, 3.9, 1.8), (0.10, 4.24, 4.4), "k_flame", kind="raw")
        b = math.radians(90.0 * k)
        with placed((2.82 * math.cos(b), 2.82 * math.sin(b), 3.2), forward=(-math.sin(b), math.cos(b), 0.0)):
            box((-0.65, 0.0, -0.45), (0.65, 0.14, 0.45), "k_dark", kind="raw")
            for j in range(3):
                box((-0.55, 0.14, -0.32 + j * 0.28), (0.55, 0.16, -0.18 + j * 0.28), "k_plasma", kind="raw")
    # Top plasma emitter cap & beacon
    octa((0.0, 0.0), 0.85, 6.6, 7.1, "k_plasma", kind="raw", n=8)
    octa((0.0, 0.0), 0.18, 7.1, 7.36, "k_beacon", kind="raw")
    note_light("glow", (0.0, 0.0, 3.6), colour=(0.45, 0.78, 1.0), lumens=110000, radius=32.0)
    cprism([(3.4 * math.cos(math.radians(a2)), 3.4 * math.sin(math.radians(a2)), 0.0) for a2 in range(0, 360, 45)], (0, 0, 7.0))


@block("deck", "free", cells=2, tags=("hull", "spire", "mast"))
def hull_spire():
    """A twenty-two-metre orbital station communications and sensor superstructure mast: armored command drum base, faceted tapering spine, phased-array antenna paddles, emitter rings, and high beacon."""
    # Armored octagonal command drum base (U = 0..5.2)
    octa_rings((0.0, 0.0), [(0.0, 3.0), (0.8, 3.0), (1.4, 2.5), (4.6, 2.3), (5.2, 1.6)], "k_wall2", n=8)
    # Recessed lit bridge/sensor slits on command drum
    for k in range(4):
        a = math.radians(90.0 * k)
        with placed((2.32 * math.cos(a), 2.32 * math.sin(a), 3.0), forward=(-math.sin(a), math.cos(a), 0.0)):
            box((-0.95, 0.0, -0.35), (0.95, 0.06, 0.35), "k_window", kind="raw")
            box((-0.95, 0.06, -0.35), (0.95, 0.08, 0.35), "glass", kind="raw")
    # Tapering faceted main sensor mast spine (U = 5.2..21.5)
    octa_rings((0.0, 0.0), [(5.2, 1.4), (9.5, 0.85), (15.5, 0.48), (19.8, 0.24), (21.5, 0.10)], "k_frame", n=8)
    # Four external sweeping structural fins on lower mast
    for k in range(4):
        a = math.radians(45.0 + 90.0 * k)
        with placed((0.0, 0.0, 0.0), forward=(math.cos(a), math.sin(a), 0.0)):
            profile([(1.2, 4.6), (2.6, 4.6), (1.4, 10.5), (0.6, 14.5), (0.5, 14.5)], -0.10, 0.10, "k_wall", kind="trim")
            strip((0.0, 2.1, 5.4), (0.0, 1.15, 11.2), width=0.06, slot="k_sign")
    # Stacked phased-array antenna paddles & emitter rings
    for u, rad, span in ((8.8, 1.8, 2.6), (13.2, 1.35, 3.4), (16.8, 0.95, 2.2)):
        coil_ring((0.0, 0.0), rad, u, thick=0.16, tall=0.28, lit="k_sign")
        for side in (-1.0, 1.0):
            box((side * (rad + 0.1), -0.16, u - 0.12), (side * (rad + span), 0.16, u + 0.12), "k_frame", kind="trim")
            box((side * (rad + span - 0.6), -0.45, u - 0.85), (side * (rad + span - 0.45), 0.45, u + 0.85), "k_tank", kind="trim")
    # Top navigation beacon
    octa((0.0, 0.0), 0.22, 21.4, 22.0, "k_beacon", kind="raw")
    note_light("beacon", (0.0, 0.0, 22.2), colour=(1.0, 0.12, 0.06), lumens=10000, radius=18.0)
    note_light("street_lamp", (0.0, 0.0, 13.5), colour=(0.55, 0.9, 1.0), lumens=35000, radius=24.0)
    cprism([(2.8 * math.cos(math.radians(a2)), 2.8 * math.sin(math.radians(a2)), 0.0) for a2 in range(0, 360, 45)], (0, 0, 5.2))
    cbox((-1.2, -1.2, 5.2), (1.2, 1.2, 20.0))


@block("deck", "free", cells=4, tags=("hull", "hangar", "landmark"))
def hull_hangar_arch():
    """A monumental 20m-wide, 12.5m-tall hooded orbital hangar bay approach portal spanning along R: sweeping canted gantry piers, heavy angled brow hood, approach guide lights, and top beacons."""
    span = 10.0
    top = 12.2
    # Massive canted gantry piers at R = -span and R = +span
    for side in (-1.0, 1.0):
        with placed((0.0, side * (span + 0.7), 0.0), forward=(0.0, 1.0, 0.0)):
            profile([(-2.8, 0.0), (2.8, 0.0), (2.4, 1.4), (1.8, 9.6), (2.6, 10.6), (2.6, top), (-2.6, top), (-2.6, 10.6), (-1.8, 9.6), (-2.4, 1.4)],
                    -1.1, 1.1, "k_wall2")
        # Inward-facing structural bevel rib + hazard chevrons + vertical approach guide lights
        for i in range(5):
            lo_r, hi_r = sorted((side * (span - 0.40), side * (span - 0.46)))
            box((-1.2, lo_r, 0.8 + i * 1.1), (1.2, hi_r, 1.35 + i * 1.1), "k_hazard", kind="raw")
        for f_s in (-1.8, 1.8):
            strip((f_s, side * (span + 0.7), 1.4), (f_s, side * (span + 0.7), 9.8), width=0.14, slot="k_sign", out=(1.0 if f_s > 0 else -1.0, 0.0, 0.0))
        octa((0.0, side * (span + 0.7)), 0.28, top, top + 0.5, "k_beacon", kind="raw")
        cbox((-2.6, min(side * (span + 1.8), side * (span - 0.4)), 0.0), (2.6, max(side * (span + 1.8), side * (span - 0.4)), top))
    # Heavy canted armored brow hood spanning overhead between the two piers (U = 9.4..12.6)
    profile([(-span - 0.4, 9.6), (-span + 1.4, 9.2), (span - 1.4, 9.2), (span + 0.4, 9.6),
             (span + 0.4, top + 0.4), (span - 1.6, top + 0.8), (-span + 1.6, top + 0.8), (-span - 0.4, top + 0.4)], -2.4, 2.4, "k_wall")
    # Illuminated approach chevron sign strip on both +F and -F faces of the brow
    for f_s in (-1.0, 1.0):
        lo_f, hi_f = sorted((f_s * 2.4, f_s * 2.44))
        box((lo_f, -span + 2.4, 10.2), (hi_f, span - 2.4, 11.4), "k_dark", kind="raw")
        lo2, hi2 = sorted((f_s * 2.44, f_s * 2.47))
        box((lo2, -span + 3.0, 10.55), (hi2, span - 3.0, 11.05), "k_sign", kind="raw")
    # Runway approach overhead flood panels under the brow
    for r_l in (-6.0, -3.0, 0.0, 3.0, 6.0):
        box((-1.4, r_l - 0.65, 9.15), (1.4, r_l + 0.65, 9.20), "k_lamp", kind="raw")
    note_light("gate_lamp", (0.0, 0.0, 8.6), colour=(0.65, 0.90, 1.0), lumens=120000, radius=38.0)
    cbox((-2.4, -span - 0.4, 9.2), (2.4, span + 0.4, top + 0.8))


@block("deck", "edge", cells=2, tags=("hull", "skirt"))
def hull_deck_skirt():
    """Eight metres of heavy beveled under-deck orbital flight-deck hull skirt (U = -2.8..0.0), giving landing decks thick armored ship-hull mass instead of thin slabs."""
    profile([(-1.2, -2.8), (0.2, -2.8), (1.1, -1.2), (1.1, -0.1), (0.4, 0.0), (-1.2, 0.0)], -M, M, "k_wall2")
    for f in (-M, -0.18, M - 0.36):
        profile([(-1.2, -2.95), (0.35, -2.95), (1.32, -1.2), (1.32, 0.06), (0.35, 0.06), (-1.2, 0.06)], f, f + 0.36, "k_frame")
    strip((-M + 0.4, 1.12, -0.65), (M - 0.4, 1.12, -0.65), width=0.08, slot="k_sign")
    # Low armored edge curb / docking guide rail along deck lip
    box((-M, 0.25, 0.0), (M, 0.60, 0.36), "k_frame", kind="trim")
    cbox((-M, -1.2, -2.8), (M, 1.1, 0.36))


@block("deck", "corner", tags=("hull", "skirt", "corner"))
def hull_deck_corner():
    """Heavy faceted armored corner bastion for an orbital flight-deck skirt (U = -3.2..+1.4), with under-slung thruster pod and corner navigation beacon."""
    octa_rings((0.0, 0.0), [(-3.2, 1.1), (-1.2, 1.65), (0.0, 1.65), (0.4, 1.4), (1.2, 1.1)], "k_frame", n=8)
    octa((0.0, 0.0), 1.68, -0.75, -0.55, "k_sign", kind="raw", n=8)
    octa((0.0, 0.0), 0.20, 1.2, 1.5, "k_beacon", kind="raw")
    cprism([(1.5 * math.cos(math.radians(22.5 + 45 * i)), 1.5 * math.sin(math.radians(22.5 + 45 * i)), -3.2) for i in range(8)], (0, 0, 4.4))
