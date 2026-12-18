"""The Citadel's hull and everything on the outside of it.

The hull is a faceted, armoured wedge of constant decks and varying beam: a V keel, a vertical
belt, tumblehome above it, a flat roof. It is built as dark structural bodies (the keel block,
the two side walls, the roof slab, the frames round the two mouths, the roofed approach astern)
with armour plates standing on every outside face. Two blunt prow cheeks flank the launch mouth
and run back into the shoulders; two engine sponsons flank the recovery mouth; a long deckhouse
on the roof carries the bridge tower amidships-aft and fairs into the dorsal engine nacelles.
"""

from citadel_kit import *                                        # noqa: F401,F403
from citadel_plan import *                                       # noqa: F401,F403

GUNS = []           # the fixed forward muzzles (GEAR_FEET, where her six feet stand, is citadel_plan's)
FS = [k[0] for k in BEAM_KEYS]                                   # the main hull's stations
ROOF_T = 0.45                   # thickness of the roof slab
ROOF_UNDER = ROOF_U - ROOF_T
HALL_HOLE = (ROOMS["tower_hall"][0][0] - 0.15, ROOMS["tower_hall"][0][1] + 0.15, -4.45, 4.45)   # the roof is open under the tower's hall


class scaled:
    """`with scaled(1.5):` builds parts half as big again about the local origin."""

    def __init__(self, factor):
        self.factor = factor

    def __enter__(self):
        self.saved = Context.matrix
        Context.matrix = self.saved @ Matrix.Scale(self.factor, 4)

    def __exit__(self, *exc):
        Context.matrix = self.saved


def navy(point, normal, rng):
    """Colour blocking by where a plate is: dark undersides, pale sides and decks, a few dark patches."""
    roll = rng.random()
    if normal[2] < -0.3:
        return "armor_dark"
    if normal[2] > 0.5:
        return "hull_secondary" if roll < 0.08 else "hull_primary"
    return "hull_secondary" if roll < 0.04 else "hull_primary"


def deck_grey(point, normal, rng):
    return "hull_primary" if rng.random() < 0.06 else "hull_secondary"


BIG = dict(kind="plate", max_size=5.2, min_size=2.0, heights=(0.05, 0.07, 0.10), gap=0.035, chamfers=0.0, bolts=0.0, details=0.0)
MID = dict(kind="plate", max_size=3.6, min_size=1.4, heights=(0.05, 0.06, 0.09), gap=0.03, chamfers=0.0, bolts=0.0, details=0.05)
FINE = dict(kind="plate", max_size=2.2, min_size=0.9, heights=(0.035, 0.045, 0.06), gap=0.02, chamfers=0.0, bolts=0.0, details=0.10)


def skin(corners, out, rng, slot=navy, **how):
    """Armour plates over a flat four-cornered face: corners (a0 b0), (a1 b0), (a1 b1), (a0 b1)."""
    c = [Vector(p) for p in corners]
    if max((c[1] - c[0]).length, (c[2] - c[3]).length) < 0.3 or max((c[3] - c[0]).length, (c[2] - c[1]).length) < 0.3:
        return
    loft = Loft([[c[0], c[3]], [c[1], c[2]]], closed=False, towards=out)
    armor(loft, (0, 1, 0, 1), rng, slot, **{**BIG, **how})


def extrude(outline, f0, f1, slot="armor_dark", kind="raw", tag="exterior"):
    """A body of constant section: `outline` is [(r, u)], pushed from f0 to f1."""
    ring = [V(f0, r, u) for r, u in outline]
    prism(ring, (f1 - f0, 0, 0), slot, kind=kind)
    if tag:
        cprism(ring, (f1 - f0, 0, 0), tag)


def block(lo, hi, slot="armor_dark", kind="raw", tag="exterior"):
    box(lo, hi, slot, kind=kind)
    if tag:
        cbox(lo, hi, tag)


def body(rings, slot="armor_dark", kind="raw", tag="exterior"):
    loft_solid(rings, slot, kind=kind)
    if tag:
        cloft(rings, tag)


def plate_body(rings, rng, slots, how=None, skip=None, spans=None):
    """Plates over a lofted body. `slots` is one slot (name or function) or one per ring segment
    (None leaves that segment bare); `spans` limits the stations plated: (first, last)."""
    loft = Loft(rings)
    count = len(rings[0])
    a0, a1 = spans or (0, len(rings) - 1)
    for b in range(count):
        slot = slots if not isinstance(slots, (list, tuple)) else slots[b]
        if slot is None:
            continue
        armor(loft, (a0, a1, b, b + 1), rng, slot, **{**MID, **(how or {}), **({"skip": skip} if skip else {})})


# ----------------------------------------------------------------------------------------------
# The main hull: structure and plating.
# ----------------------------------------------------------------------------------------------

def covered(point):
    """Is this point of the main hull's side hidden under a sponson or a cheek?"""
    f, r, u = point[0], abs(point[1]), point[2]
    if f < -49.0 and r > 16.0 and -5.4 < u < 10.4:
        return True
    if f > 51.5 and r > 16.0 and u < roof_u(f) - 0.6:
        return True
    return False


def on_roof(point):
    """Is this point of the roof under the deckhouse, the tower or a dorsal nacelle?"""
    f, r = point[0], abs(point[1])
    if DECKHOUSE_F[0] - 12.0 < f < DECKHOUSE_F[1] - 1.5 and r < DECKHOUSE_HALF[0] - 0.3:
        return True
    if TOWER_F[0] < f < -3.5 and r < TOWER_HALF - 0.3:
        return True
    if f < DORSAL["f0"] + 3.0 and DORSAL["r"] - DORSAL["half_w"] < r < DORSAL["r"] + DORSAL["half_w"]:
        return True
    if 21.3 < f < 43.2 and r < 7.9:
        return True
    return False


UNDER = 0.32                    # the keel block stops this far under the vehicle hall's floor (the hall's own sub-floor fills it)


def well_at(f0, f1):
    """The gear well (its starboard leg's measurements) that the length f0..f1 of the hull lies in, or None."""
    mid = (f0 + f1) / 2
    for _, _, s, leg in gear_legs():
        if s > 0 and leg["well_f"][0] < mid < leg["well_f"][1]:
            return leg
    return None


def keel_ring(f, well=None, hall=False):
    """The keel block's section at F, port side first: the deck's underside, the belt's foot, the
    turn of the bilge, the V flank, the flat of the keel, and up the starboard side the same way.
    In the length of a gear well each flank has the well cut up into it; in the length of the
    vehicle hall the starboard top follows the underside of the hall's sloping floor instead."""
    w, out = half_beam(f), flank_out(f)
    ring = [V(f, -w, -0.16), V(f, -w, BELT[0]), V(f, -out, FLANK_U)]
    if well:
        (r1, r2), top = well["well_r"], well["well_top"]
        ring += [V(f, -r2, flank_u(f, r2)), V(f, -r2, top), V(f, -r1, top), V(f, -r1, flank_u(f, r1))]
    ring += [V(f, -KEEL_HALF, KEEL_U), V(f, KEEL_HALF, KEEL_U)]
    if well:
        ring += [V(f, r1, flank_u(f, r1)), V(f, r1, top), V(f, r2, top), V(f, r2, flank_u(f, r2))]
    ring.append(V(f, out, FLANK_U))
    if hall:
        # Up the bilge to just under the sill (never outboard of the ramp's hinge line), then in under the seat and up under the slope.
        seat = SILL_U - UNDER
        r = min(SILL_R - 0.05, bilge_r(f, seat) - 0.02)
        ring += [V(f, r, FLANK_U + (r - out) * (BELT[0] - FLANK_U) / FLANK_IN_BY), V(f, r, seat), V(f, LANDING_R, seat), V(f, VHALL_LEVEL_R, -UNDER),
                 V(f, NAVE + 0.5, -UNDER), V(f, NAVE + 0.5, -0.16)]
    else:
        ring += [V(f, w, BELT[0]), V(f, w, -0.16)]
    return ring


def build_structure():
    in_top = lambda f: wall_in(roof_u(f) - ROOF_T)
    with mirrored(False):
        # The keel block: everything under the hangar deck, bow face to stern face, in lengths: the
        # hull's own stations, the six gear wells, the vehicle hall.
        marks = set(FS) | set(VHALL_F)
        for _, _, s, leg in gear_legs():
            marks |= set(leg["well_f"])
        marks = sorted(marks)
        for f0, f1 in zip(marks, marks[1:]):
            well, hall = well_at(f0, f1), VHALL_F[0] <= (f0 + f1) / 2 <= VHALL_F[1]
            body([keel_ring(f0, well, hall), keel_ring(f1, well, hall)])
        # The roof slab, open under the tower's hall; forward it slopes down to the bow face.
        edge = in_top(0.0) + 0.02
        for f0, f1, r0, r1 in rects_minus(F_STERN, F_GLACIS, -edge, edge, [HALL_HOLE]):
            block((f0, r0, ROOF_UNDER), (f1, r1, ROOF_U))
        a, b = edge, in_top(F_BOW) + 0.02
        ua, ub = ROOF_U, roof_u(F_BOW)
        body([[V(F_GLACIS, -a, ua - ROOF_T), V(F_GLACIS, a, ua - ROOF_T), V(F_GLACIS, a, ua), V(F_GLACIS, -a, ua)],
              [V(F_BOW, -b, ub - ROOF_T), V(F_BOW, b, ub - ROOF_T), V(F_BOW, b, ub), V(F_BOW, -b, ub)]])
        # The bow frame's brow over the launch mouth, and the stern frame's lintel.
        m = MOUTH["bow"]
        block((m["f_in"], -NAVE, HANGAR_CLEAR), (m["f_out"], NAVE, ub - ROOF_T + 0.03))
        m = MOUTH["stern"]
        block((m["f_out"], -NAVE, HANGAR_CLEAR), (m["f_in"], NAVE, 9.3))
        # The roofed approach astern of the recovery mouth, and the stern face over it.
        block((F_STERN, -APPROACH_HALF, APPROACH_U), (m["f_out"], APPROACH_HALF, 9.3))
        block((F_STERN, -APPROACH_HALF, 9.3), (F_STERN + 0.5, APPROACH_HALF, ROOF_UNDER + 0.02))
        # The launch apron's chin, between the cheeks.
        chin = [[V(F_BOW - 0.1, -10.6, KEEL_U + 0.3), V(F_BOW - 0.1, 10.6, KEEL_U + 0.3), V(F_BOW - 0.1, 10.6, -0.012), V(F_BOW - 0.1, -10.6, -0.012)],
                [V(APRON_F, -10.6, -2.4), V(APRON_F, 10.6, -2.4), V(APRON_F, 10.6, -0.012), V(APRON_F, -10.6, -0.012)],
                [V(APRON_F + 1.1, -10.6, -1.0), V(APRON_F + 1.1, 10.6, -1.0), V(APRON_F + 1.1, 10.6, -0.30), V(APRON_F + 1.1, -10.6, -0.30)]]
        body(chin)
    # The side walls, from the deck to the roof. The port wall is whole; the starboard wall is cut
    # through by the vehicle hall's mouth: abaft and forward of the mouth's frame it is whole, over
    # the frame only its upper part is there (the frame and the hall fill in the rest).
    def wall_ring(f, foot=None):
        w, top = half_beam(f), roof_u(f)
        low = [V(f, WALL_IN, -0.16), V(f, w, -0.16), V(f, w, BELT[1])] if foot is None else [V(f, WALL_IN, foot), V(f, side_half(f, foot), foot)]
        return low + [V(f, w - CHINE[0], CHINE[1]), V(f, roof_half(f), top), V(f, in_top(f), top), V(f, in_top(f), top - ROOF_T), V(f, WALL_IN, 7.9)]

    with reflected():
        body([wall_ring(f) for f in FS])
    with mirrored(False):
        cut0, cut1 = VHALL_F[0] - SLAB, VHALL_F[1] + SLAB
        body([wall_ring(f) for f in FS if f < cut0] + [wall_ring(cut0)])
        body([wall_ring(cut0, FRAME_U[1]), wall_ring(cut1, FRAME_U[1])])
        body([wall_ring(cut1)] + [wall_ring(f) for f in FS if f > cut1])
    with mirrored(True):
        # The jambs of the two mouths, and the walls of the approach.
        m = MOUTH["bow"]
        block((m["f_in"], NAVE, -0.16), (m["f_out"], WALL_IN + 0.1, ub - ROOF_T + 0.03))
        m = MOUTH["stern"]
        block((m["f_out"], NAVE, -0.16), (m["f_in"], WALL_IN + 0.1, 9.3))
        block((F_STERN, APPROACH_HALF, -0.16), (m["f_out"], APPROACH_HALF + 0.9, 9.3))
        w = half_beam(F_STERN)
        extrude([(APPROACH_HALF, -0.16), (w, -0.16), (w, BELT[1]), (w - CHINE[0], CHINE[1]), (roof_half(F_STERN), ROOF_U), (APPROACH_HALF, ROOF_U)], F_STERN, F_STERN + 0.5)


def build_plating(rng):
    """Armour over the main hull, station to station."""
    K, KH = KEEL_U, KEEL_HALF
    stripe = dict(max_size=4.5, min_size=2.5, heights=(0.09,), details=0.0)
    strakes = [(BELT[0], 0.5, "hull_secondary", MID), (0.5, 4.05, navy, MID), (4.05, 4.4, "hull_accent", stripe), (4.4, BELT[1], "hull_secondary", MID)]
    with mirrored(False):
        for f0, f1 in zip(FS, FS[1:]):
            skin([V(f0, -KH, K), V(f1, -KH, K), V(f1, KH, K), V(f0, KH, K)], (0, 0, -1), rng, "armor_dark")
            a, b = roof_half(f0) - 0.05, roof_half(f1) - 0.05
            skin([V(f0, -a, roof_u(f0)), V(f1, -b, roof_u(f1)), V(f1, b, roof_u(f1)), V(f0, a, roof_u(f0))], (0, 0, 1), rng, deck_grey if f0 >= F_GLACIS else navy, skip=on_roof, vents=0.01)
    at = lambda f, u: V(f, side_half(f, u), u)

    def side(f0, f1, rng, skip, lowest=None):
        """One length of a side, from the turn of the bilge up to the roof's edge (or only what is above `lowest`)."""
        w0, w1 = half_beam(f0), half_beam(f1)
        if lowest is None:
            skin([V(f0, w0 - 0.8, -2.2), V(f1, w1 - 0.8, -2.2), V(f1, w1, BELT[0]), V(f0, w0, BELT[0])], (0, 1, -0.6), rng, "hull_secondary", skip=skip, **MID)
            for u0, u1, slot, how in strakes:
                skin([V(f0, w0, u0), V(f1, w1, u0), V(f1, w1, u1), V(f0, w0, u1)], (0, 1, 0), rng, slot, **{**how, "skip": skip})
        # Tumblehome: the lower facet in one strake, the upper in two with a dark sheer strake under the roof's edge.
        foot = BELT[1] if lowest is None else lowest
        skin([at(f0, foot), at(f1, foot), at(f1, CHINE[1]), at(f0, CHINE[1])], (0, 1, 0.2), rng, navy, **{**BIG, "skip": skip})
        t0, t1 = roof_u(f0), roof_u(f1)
        s0, s1 = CHINE[1] + (t0 - CHINE[1]) * 0.78, CHINE[1] + (t1 - CHINE[1]) * 0.78
        skin([at(f0, CHINE[1]), at(f1, CHINE[1]), at(f1, s1), at(f0, s0)], (0, 1, 0.5), rng, navy, **{**MID, "skip": skip})
        skin([at(f0, s0), at(f1, s1), at(f1, t1), at(f0, t0)], (0, 1, 0.5), rng, "hull_secondary", **{**MID, "skip": skip})

    # The lengths that the gear wells cut into (their V flanks are plated round the wells) and the one
    # that the vehicle hall's mouth cuts into (its two sides are plated apart). Where a length is
    # plated again below, its plates are still drawn here and thrown away, so that every other plate
    # of the hull falls exactly where it fell before she was given her gear and her ramp.
    welled = [(f0, f1) for f0, f1 in zip(FS, FS[1:]) if any(leg["well_f"][0] < f1 and leg["well_f"][1] > f0 for _, _, s, leg in gear_legs())]
    holed = [(f0, f1) for f0, f1 in zip(FS, FS[1:]) if f0 < FRAME_F[1] and f1 > FRAME_F[0]]
    with mirrored(True):
        for f0, f1 in zip(FS, FS[1:]):
            w0, w1 = half_beam(f0), half_beam(f1)
            with discarded((f0, f1) in welled):
                skin([V(f0, KH, K), V(f1, KH, K), V(f1, w1 - 0.8, -2.2), V(f0, w0 - 0.8, -2.2)], (0, 0.4, -1), rng, "armor_dark", skip=covered)
            with discarded((f0, f1) in holed):
                side(f0, f1, rng, covered)
    again = random.Random(113)
    with mirrored(True):
        # The V flanks round the wells: whole abaft and forward of each, a strip either side of it.
        for f0, f1 in welled:
            marks = sorted({f0, f1} | {f for _, _, s, leg in gear_legs() for f in leg["well_f"] if f0 < f < f1})
            for a, b in zip(marks, marks[1:]):
                well = well_at(a, b)
                runs = [(KH, None)] if well is None else [(KH, well["well_r"][0] - 0.12), (well["well_r"][1] + 0.12, None)]
                for r0, r1 in runs:
                    ra, rb = (flank_out(a), flank_out(b)) if r1 is None else (r1, r1)
                    if min(ra, rb) - r0 < 0.4:
                        continue
                    skin([V(a, r0, flank_u(a, r0)), V(b, r0, flank_u(b, r0)), V(b, rb, flank_u(b, rb)), V(a, ra, flank_u(a, ra))], (0, 0.4, -1), again, "armor_dark", skip=covered)
    for f0, f1 in holed:
        with reflected():
            side(f0, f1, again, covered)
        with mirrored(False):
            side(f0, FRAME_F[0], again, covered)
            side(FRAME_F[0], FRAME_F[1], again, covered, lowest=FRAME_U[1])
            side(FRAME_F[1], f1, again, covered)
    with mirrored(False):
        # The brow over the launch mouth; the stern face; the keel block's stern face under the approach; the chin.
        f, top = F_BOW, roof_u(F_BOW)
        skin([V(f, NAVE, HANGAR_CLEAR + 0.3), V(f, -NAVE, HANGAR_CLEAR + 0.3), V(f, -NAVE, top), V(f, NAVE, top)], (1, 0, 0), rng, "hull_secondary", **MID)
        f = F_STERN
        skin([V(f, -APPROACH_HALF, APPROACH_U + 0.5), V(f, APPROACH_HALF, APPROACH_U + 0.5), V(f, APPROACH_HALF, ROOF_U), V(f, -APPROACH_HALF, ROOF_U)], (-1, 0, 0), rng, "hull_secondary", **MID)
        skin([V(f, -APPROACH_HALF - 2.2, -6.0), V(f, APPROACH_HALF + 2.2, -6.0), V(f, APPROACH_HALF + 2.2, -0.4), V(f, -APPROACH_HALF - 2.2, -0.4)], (-1, 0, 0), rng, "armor_dark", **MID)
        skin([V(F_BOW, -10.5, KEEL_U + 0.3), V(APRON_F, -10.5, -2.4), V(APRON_F, 10.5, -2.4), V(F_BOW, 10.5, KEEL_U + 0.3)], (0.4, 0, -1), rng, "armor_dark")
        skin([V(APRON_F, -10.5, -2.4), V(APRON_F + 1.1, -10.5, -1.0), V(APRON_F + 1.1, 10.5, -1.0), V(APRON_F, 10.5, -2.4)], (1, 0, -1), rng, "hull_secondary", **MID)


# ----------------------------------------------------------------------------------------------
# The prow cheeks.
# ----------------------------------------------------------------------------------------------

CHEEK_KEYS = [  # f, inner r, outer r, bottom u, top u
    (46.0, 19.6, 20.56, -1.0, 5.4), (52.5, 18.6, 21.4, -5.6, 12.9), (60.0, 18.4, 21.5, -6.3, 11.3), (63.0, 10.5, 21.3, -6.4, 10.6),
    (74.0, 10.5, 19.7, -5.3, 8.9), (80.0, 11.4, 18.0, -3.7, 7.3), (F_CHEEK, 12.5, 16.7, -2.5, 6.0)]


def cheek_ring(f, ri, ro, ub, ut):
    wide = ro - ri
    c1, c2 = min(2.3, wide * 0.45), min(1.9, wide * 0.4)
    return [V(f, ri, ub), V(f, ro - c1, ub), V(f, ro, ub + c1 * 1.15), V(f, ro, ut - c2 * 1.7), V(f, ro - c2, ut), V(f, ri, ut)]


def build_cheeks(rng):
    rings = [cheek_ring(*key) for key in CHEEK_KEYS]
    n = len(rings) - 1
    with mirrored(True):
        body(rings)
        loft = Loft(rings)
        armor(loft, (0, n, 0, 1), rng, "armor_dark", **BIG)                                   # underside
        armor(loft, (0, n, 1, 2), rng, "armor_dark", **MID)                                   # lower chamfer
        armor(loft, (0, n, 2, 3), rng, navy, **{**BIG, "vents": 0.01})                        # the flank
        armor(loft, (0, n, 3, 4), rng, "hull_secondary", **MID)                               # upper chamfer
        armor(loft, (0, n, 4, 5), rng, navy, **MID)                                           # the top
        armor(loft, (3, n, 5, 6), rng, "hull_secondary", **MID)                               # the inner face: the launch trench's wall
        # The blunt tip: a dark block with a sensor array, and a casemate gun.
        f, ri, ro, ub, ut = CHEEK_KEYS[-1]
        tip = [rings[-1], [V(f + 0.5, (ri + ro) / 2 + (p[1] - (ri + ro) / 2) * 0.84, (ub + ut) / 2 + (p[2] - (ub + ut) / 2) * 0.88) for p in rings[-1]]]
        body(tip, "hull_secondary", kind="mass")
        mid_r = (ri + ro) / 2
        box((f + 0.48, mid_r - 1.1, 2.9), (f + 0.58, mid_r + 1.1, 4.5), "metal_dark", kind="hard")
        box((f + 0.58, mid_r - 0.98, 3.02), (f + 0.59, mid_r + 0.98, 4.38), "glass", kind="raw")
        grille((f + 0.49, mid_r - 1.1, -1.5), (f + 0.55, mid_r + 1.1, -0.2), 2, pitch=0.16)
        lamp("landing", "light_white", (f + 0.5, mid_r - 0.8, 4.8), (f + 0.56, mid_r + 0.8, 5.1))
        with placed((0.0, GUN_R, GUN_U)):
            box((f - 0.4, -0.8, -0.8), (f + 0.62, 0.8, 0.8), "hull_secondary", kind="plate")
            revolve((0, 0, 0), (1, 0, 0), [(f + 0.62, 0.55), (f + 0.9, 0.48), (f + 0.9, 0.28), (f + 0.62, 0.28)], "metal_dark", n=20, loop=True)
            cyl((f + 0.3, 0, 0), (GUN_MUZZLE_F - 0.05, 0, 0), 0.20, "metal_bare", n=16)
            revolve((0, 0, 0), (1, 0, 0), [(GUN_MUZZLE_F - 0.6, 0.20), (GUN_MUZZLE_F - 0.56, 0.30), (GUN_MUZZLE_F - 0.06, 0.30), (GUN_MUZZLE_F, 0.25),
                                           (GUN_MUZZLE_F, 0.14), (GUN_MUZZLE_F - 0.6, 0.14)], "metal_dark", n=20, loop=True)
            cbox((f - 0.4, -0.8, -0.8), (GUN_MUZZLE_F, 0.8, 0.8), "exterior")
        # A bulwark light strip along the trench's edge, and a hazard band on the inner face by the mouth.
        for k in range(3):
            fa = 64.5 + k * 3.4
            box((fa, 10.40, 6.6), (fa + 2.2, 10.46, 6.9), "metal_dark", kind="hard")
            lamp("approach", "light_white", (fa + 0.1, 10.38, 6.66), (fa + 2.1, 10.40, 6.84))
    for s, name in ((-1, "gun_port"), (1, "gun_starboard")):
        GUNS.append({"name": name, "point": [GUN_MUZZLE_F, s * GUN_R, GUN_U], "direction": [1.0, 0.0, 0.0]})


# ----------------------------------------------------------------------------------------------
# Engines: the sponsons with three nozzles each, and the dorsal pair.
# ----------------------------------------------------------------------------------------------

SPONSON_KEYS = [  # f, inner r, outer r, half height, corner cut
    (-45.0, 19.9, 20.62, 3.4, 0.3), (-51.5, 18.4, 21.5, 6.9, 1.2), (-58.0, 18.4, 21.6, 7.6, 1.6), (-61.0, 12.8, 21.6, 7.6, 1.6),
    (-74.0, 12.8, 21.6, 7.6, 1.6), (-80.3, 13.3, 21.1, 7.2, 1.5)]


def rect_nozzle(r, u, hw, hh, f_face, f_exit, rng, vanes=5):
    """One rectangular nozzle: an armoured shroud standing out of a face at f_face to f_exit, a
    glowing throat deep inside it behind a row of baffles, and vectoring flaps top and bottom."""
    deep = f_face + 1.1
    lip = f_exit + 0.5
    outer0, inner0 = chamfer_ring(deep, r, u, hw + 0.42, hh + 0.42, 0.5), chamfer_ring(deep, r, u, hw, hh, 0.32)
    ring_frame(outer0, inner0, (lip - deep, 0, 0), "hull_secondary", kind="plate")
    outer1, inner1 = chamfer_ring(lip + 0.02, r, u, hw + 0.30, hh + 0.30, 0.42), chamfer_ring(lip + 0.02, r, u, hw + 0.03, hh + 0.03, 0.30)
    ring_frame(outer1, inner1, (-0.30, 0, 0), "metal_dark", kind="hard")
    back = f_face + 0.45                                                                                      # just proud of the face the nozzle stands on
    depth = back - lip
    box((back - 0.03, r - hw + 0.10, u - hh + 0.10), (back, r + hw - 0.10, u + hh - 0.10), "engine_glow", kind="raw")      # the glowing throat
    for way in (-1, 1):                                                                                       # its walls glow too, deep inside
        box((back - 0.42 * depth, r - hw + 0.02, u + way * hh), (back - 0.03, r + hw - 0.02, u + way * (hh - 0.03)), "engine_glow", kind="raw")
        box((back - 0.42 * depth, r + way * hw, u - hh + 0.02), (back - 0.03, r + way * (hw - 0.03), u + hh - 0.02), "engine_glow", kind="raw")
    v0, v1 = back - 0.40 * depth, back - 0.82 * depth
    for k in range(vanes):                                                                                    # baffles: upright vanes across the glow
        rr = r - hw + (k + 0.5) * 2 * hw / vanes
        hexa([V(v0, rr - 0.05, u - hh), V(v0, rr + 0.05, u - hh), V(v0, rr + 0.05, u + hh), V(v0, rr - 0.05, u + hh),
              V(v1, rr - 0.11, u - hh), V(v1, rr + 0.11, u - hh), V(v1, rr + 0.11, u + hh), V(v1, rr - 0.11, u + hh)], "metal_dark", kind="hard")
    for uu in (u - hh * 0.36, u + hh * 0.36):                                                                 # two cross bars tying the vanes
        box((lip + 0.50, r - hw, uu - 0.07), (lip + 0.72, r + hw, uu + 0.07), "metal_dark", kind="hard")
    for way in (-1, 1):                                                                                       # vectoring flaps
        u0 = u + way * (hh + 0.05)
        hexa([V(lip + 0.1, r - hw + 0.2, u0), V(lip + 0.1, r + hw - 0.2, u0), V(lip + 0.1, r + hw - 0.2, u0 + way * 0.26), V(lip + 0.1, r - hw + 0.2, u0 + way * 0.26),
              V(f_exit, r - hw + 0.45, u0 - way * 0.22), V(f_exit, r + hw - 0.45, u0 - way * 0.22), V(f_exit, r + hw - 0.45, u0 - way * 0.10), V(f_exit, r - hw + 0.45, u0 - way * 0.10)],
             "hull_accent", kind="plate")
        for rr in (r - hw * 0.5, r + hw * 0.5):
            cyl((lip + 0.25, rr, u0 + way * 0.30), (lip - 0.25, rr, u0 + way * 0.52), 0.09, "metal_bare", n=8)
    cbox((f_exit, r - hw - 0.4, u - hh - 0.4), (deep, r + hw + 0.4, u + hh + 0.4), "exterior")


def build_sponsons(rng):
    rings = [chamfer_ring(f, (a + b) / 2, SPONSON["u"], (b - a) / 2, hh, cut) for f, a, b, hh, cut in SPONSON_KEYS]
    n = len(rings) - 1
    hw, hh = SPONSON_NOZZLE
    with mirrored(True):
        body(rings)
        loft = Loft(rings)
        # chamfer_ring starts at the bottom's outer end: 0 lower outer chamfer, 1 outer face, 2 upper chamfer, 3 top, 4.. inner, 7 bottom.
        for b, slot, how in ((0, "armor_dark", MID), (1, navy, MID), (2, "hull_secondary", MID), (3, navy, MID), (7, "armor_dark", BIG)):
            armor(loft, (0, n, b, b + 1), rng, slot, **{**how, "vents": 0.015 if b == 1 else 0.0})
        for b in (4, 5, 6):
            armor(loft, (3, n, b, b + 1), rng, "hull_secondary", **MID)
        # The after face between the nozzles: dark plate, and the three nozzles.
        f = SPONSON_KEYS[-1][0]
        box((f - 0.12, SPONSON["r"] - 3.8, SPONSON["u"] - 7.0), (f, SPONSON["r"] + 3.8, SPONSON["u"] + 7.0), "metal_dark", kind="plate")
        for u in SPONSON_NOZZLE_U:
            rect_nozzle(SPONSON["r"], u, hw, hh, f - 0.6, F_NOZZLE, rng)
        # An accent band round the sponson forward of the nozzles, and heat-exchanger grilles on its flank.
        for b in (0, 1, 2, 3):
            plate(loft, (4.55, 4.75, b + 0.02, b + 0.98), "hull_accent", height=0.12, gap=0.02, kind="plate")
        for fa in (-66.0, -71.0):
            grille((fa - 1.6, 21.6, 0.2), (fa + 1.6, 21.72, 4.6), 0, pitch=0.22)
            box((fa - 1.75, 21.58, 0.05), (fa + 1.75, 21.66, 4.75), "metal_dark", kind="plate")
    for s, side in ((-1, "port"), (1, "starboard")):
        for u, level in zip(SPONSON_NOZZLE_U, ("lower", "middle", "upper")):
            NOZZLES.append({"name": f"main_{side}_{level}", "point": [F_NOZZLE, s * SPONSON["r"], u], "direction": [-1.0, 0.0, 0.0],
                            "radius": round(math.sqrt(4 * hw * hh / math.pi), 2), "half_width": hw, "half_height": hh})


def build_dorsal(rng):
    d = DORSAL
    keys = [(d["f0"] + 4.0, 1.2, 0.3, 0.2), (d["f0"], d["half_w"] * 0.8, d["half_h"] * 0.8, 0.7), (d["f0"] - 6.0, d["half_w"], d["half_h"], 0.9),
            (d["f1"] + 4.0, d["half_w"], d["half_h"], 0.9), (d["f1"], d["half_w"] * 0.93, d["half_h"] * 0.92, 0.8)]
    foot = ROOF_U - 0.3
    rings = [chamfer_ring(f, d["r"], foot + hh, hw, hh, cut) for f, hw, hh, cut in keys]
    n = len(rings) - 1
    hw, hh = DORSAL_NOZZLE
    with mirrored(True):
        body(rings)
        loft = Loft(rings)
        for b, slot in ((0, "hull_secondary"), (1, navy), (2, "hull_secondary"), (3, navy), (4, "hull_secondary"), (5, navy), (6, "hull_secondary")):
            armor(loft, (0, n, b, b + 1), rng, slot, **MID)
        armor(loft, (3.02, n, 7, 8), rng, "armor_dark", **MID)                                 # the underside, where it overhangs the stern
        for b in (1, 2, 3):
            plate(loft, (3.5, 3.7, b + 0.02, b + 0.98), "hull_accent", height=0.10, gap=0.02, kind="plate")
        f = d["f1"]
        u = foot + d["half_h"] * 0.92
        box((f - 0.12, d["r"] - 2.7, u - 1.95), (f, d["r"] + 2.7, u + 1.95), "metal_dark", kind="plate")
        rect_nozzle(d["r"], u, hw, hh, f - 0.6, f - 1.7, rng, vanes=4)
        # An intake on the nacelle's nose.
        grille((d["f0"] - 2.4, d["r"] - 1.6, foot + d["half_h"] * 1.86), (d["f0"] - 5.6, d["r"] + 1.6, foot + d["half_h"] * 2.0 + 0.1), 0, pitch=0.3)
    for s, side in ((-1, "port"), (1, "starboard")):
        NOZZLES.append({"name": f"dorsal_{side}", "point": [d["f1"] - 1.7, s * d["r"], round(u, 3)], "direction": [-1.0, 0.0, 0.0],
                        "radius": round(math.sqrt(4 * hw * hh / math.pi), 2), "half_width": hw, "half_height": hh})


# ----------------------------------------------------------------------------------------------
# The deckhouse and the bridge tower.
# ----------------------------------------------------------------------------------------------

def pierced(axis, inner, outer, c0, c1, u0, u1, holes, rng, slot=navy, **how):
    """A wall of the tower's outer skin: a slab between the planes `inner` and `outer` (both F,
    or both R, by `axis`), from c0 to c1 along the other horizontal axis and u0 to u1, with
    rectangular holes (a, b, ua, ub) right through it; plated on its outer face."""
    out_sign = 1.0 if outer > inner else -1.0
    point = (lambda c, u, d: V(d, c, u)) if axis == "f" else (lambda c, u, d: V(c, d, u))
    out = (out_sign, 0, 0) if axis == "f" else (0, out_sign, 0)
    marks = sorted({c0, c1} | {x for h in holes for x in h[:2]})
    for a, b in zip(marks, marks[1:]):
        u = u0
        spans = []
        for h in sorted((h for h in holes if h[0] - 1e-6 <= a and b <= h[1] + 1e-6), key=lambda h: h[2]):
            spans.append((u, h[2]))
            u = h[3]
        spans.append((u, u1))
        for lo, hi in spans:
            if hi - lo < 0.02:
                continue
            corners = [point(a, lo, inner), point(b, lo, inner), point(b, hi, inner), point(a, hi, inner)]
            hexa(corners + [point(a, lo, outer), point(b, lo, outer), point(b, hi, outer), point(a, hi, outer)], "armor_dark", kind="raw")
            chexa(corners + [point(a, lo, outer), point(b, lo, outer), point(b, hi, outer), point(a, hi, outer)], "exterior")
            skin([point(a, lo, outer), point(b, lo, outer), point(b, hi, outer), point(a, hi, outer)], out, rng, slot, **how)
    for a, b, ua, ub in holes:                                           # reveals: a frame lining each hole, proud of the plating
        t, proud = 0.07, outer + out_sign * 0.09
        for lo, hi in (((a - t, ua - t), (b + t, ua)), ((a - t, ub), (b + t, ub + t)), ((a - t, ua), (a, ub)), ((b, ua), (b + t, ub))):
            p = [point(lo[0], lo[1], inner), point(hi[0], lo[1], inner), point(hi[0], hi[1], inner), point(lo[0], hi[1], inner)]
            q = [point(lo[0], lo[1], proud), point(hi[0], lo[1], proud), point(hi[0], hi[1], proud), point(lo[0], hi[1], proud)]
            hexa(p + q, "metal_dark", kind="hard")


def house_ring(f, top=DECKHOUSE_TOP, grow=1.0):
    a, b = DECKHOUSE_HALF
    h = (top - ROOF_U) * grow
    return [V(f, -a, ROOF_U - 0.05), V(f, a, ROOF_U - 0.05), V(f, a - (a - b) * grow, ROOF_U + h), V(f, -a + (a - b) * grow, ROOF_U + h)]


def build_deckhouse(rng):
    """A low spine along the roof: aft of the tower it runs back between the dorsal nacelles to
    the stern, forward of it a short glacis."""
    (h0, h1), top = DECKHOUSE_F, DECKHOUSE_TOP
    t0 = TOWER_F[0]
    a, b = DECKHOUSE_HALF
    how = dict(MID)
    with mirrored(False):
        aft = [house_ring(h0 - 13.0, grow=0.5), house_ring(h0, grow=1.0), house_ring(t0 + 0.3)]
        body(aft)
        loft = Loft(aft)
        armor(loft, (0, 2, 1, 2), rng, navy, **how)
        armor(loft, (0, 2, 2, 3), rng, deck_grey, **{**how, "vents": 0.03})
        armor(loft, (0, 2, 3, 4), rng, navy, **how)
        skin([aft[0][0], aft[0][1], aft[0][2], aft[0][3]], (-1, 0, 0), rng, "hull_secondary", **how)
        fwd = [house_ring(-3.4), house_ring(h1 - 6.0), house_ring(h1 - 1.0, grow=0.25), house_ring(h1, grow=0.03)]
        body(fwd)
        loft = Loft(fwd)
        armor(loft, (0, 3, 1, 2), rng, navy, **how)
        armor(loft, (0, 3, 2, 3), rng, deck_grey, **{**how, "vents": 0.02})
        armor(loft, (0, 3, 3, 4), rng, navy, **how)
    with mirrored(True):
        # Vent trunks along the spine's shoulders.
        for f0, f1 in ((-53.0, -46.0), (-35.0, -29.0), (0.5, 4.5)):
            prism([V(f0, b - 0.1, top - 0.02), V(f1, b - 0.1, top - 0.02), V(f1 - 0.5, b - 0.3, top + 0.5), V(f0 + 0.5, b - 0.3, top + 0.5)], (0, -1.3, 0), "hull_secondary", kind="plate")
            grille((f0 + 0.8, b - 1.45, top + 0.5), (f1 - 0.8, b - 0.45, top + 0.56), 0, pitch=0.2)
            cbox((f0, b - 1.6, top), (f1, b - 0.1, top + 0.5), "exterior")


def offset_line(points, d):
    """An open run of plan points (f, r) moved `d` to its left (mitred corners)."""
    out = []
    normals = []
    for a, b in zip(points, points[1:]):
        t = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        normals.append(Vector((-t[1], t[0])))
    for i, p in enumerate(points):
        if i == 0:
            n = normals[0]
        elif i == len(points) - 1:
            n = normals[-1]
        else:
            n = normals[i - 1] + normals[i]
            n = n / n.dot(normals[i])
        out.append((p[0] + n[0] * d, p[1] + n[1] * d))
    return out


# The windscreen's sill line (the glass's inner face), starboard to port (so "left" of it is outboard), and its rake.
NOSE_LINE = [(-7.3, 4.5), (NOSE_F, NOSE_HALF), (NOSE_F, -NOSE_HALF), (-7.3, -4.5)]
RAKE = 0.30                     # how far the glass leans in per metre of height
WALL_T = 0.24


def nose_line(u, extra=0.0):
    """The windscreen wall's inner face at height u above deck D (it leans in as it rises), moved out by `extra`."""
    return offset_line(NOSE_LINE, (BRIDGE_WIN_U[0] - u) * RAKE + extra)


def build_windscreen(rng):
    """The bridge's raked windscreen: three big panes in a faceted nose, the wall under them and
    the header over them."""
    d = DECK_D
    s, h = BRIDGE_WIN_U
    top = ROOM_H + 0.20
    levels = lambda u, extra: [V(p[0], p[1], d + u) for p in nose_line(u, extra)]
    low_in, low_out = levels(-0.3, 0.0), levels(-0.3, WALL_T)
    sill_in, sill_out = levels(s, 0.0), levels(s, WALL_T)
    head_in, head_out = levels(h, 0.0), levels(h, WALL_T)
    top_in, top_out = levels(top, 0.0), levels(top, WALL_T)
    glass_a, glass_b = levels(s - 0.03, 0.10), levels(h + 0.03, 0.10)
    glass_c, glass_d = levels(s - 0.03, 0.135), levels(h + 0.03, 0.135)
    for i in range(3):
        j = i + 1
        for lo_in, lo_out, hi_in, hi_out in ((low_in, low_out, sill_in, sill_out), (head_in, head_out, top_in, top_out)):
            pts = [lo_in[i], lo_in[j], hi_in[j], hi_in[i], lo_out[i], lo_out[j], hi_out[j], hi_out[i]]
            hexa(pts, "armor_dark", kind="raw")
            chexa(pts, "exterior")
            skin([lo_out[i], lo_out[j], hi_out[j], hi_out[i]], hi_out[i] - hi_in[i], rng, navy, **FINE)
            skin([lo_in[j], lo_in[i], hi_in[i], hi_in[j]], hi_in[i] - hi_out[i], rng, "interior_dark", max_size=2.4, min_size=1.0, heights=(0.02,), gap=0.012, kind="trim", details=0.0)
        pane = [glass_a[i], glass_a[j], glass_b[j], glass_b[i], glass_c[i], glass_c[j], glass_d[j], glass_d[i]]
        middle = sum(pane, Vector()) / 8.0
        pane = [p + (middle - p) * 0.004 for p in pane]                   # each pane its own solid: they do not share corners
        hexa(pane, "glass", kind="raw")
        chexa(pane, "wall")
        # The frame: sill and head rails inside and out.
        for a, b, c, e in ((levels(s - 0.07, -0.03), levels(s, -0.03), levels(s - 0.07, WALL_T + 0.05), levels(s, WALL_T + 0.05)),
                           (levels(h, -0.03), levels(h + 0.07, -0.03), levels(h, WALL_T + 0.05), levels(h + 0.07, WALL_T + 0.05))):
            hexa([a[i], a[j], b[j], b[i], c[i], c[j], e[j], e[i]], "metal_dark", kind="hard")
    # Mullions at the two corners, and a jamb post at each end where the nose meets the tower's sides.
    for i in (1, 2):
        a, b = levels(s - 0.05, -0.05)[i], levels(h + 0.05, -0.05)[i]
        c, e = levels(s - 0.05, WALL_T + 0.07)[i], levels(h + 0.05, WALL_T + 0.07)[i]
        side = Vector((0.0, 0.09 if i == 1 else -0.09, 0.0))
        along = Vector((0.09, 0.0, 0.0))
        hexa([a - side - along, a + side, b + side, b - side - along, c - side, c + side + along, e + side + along, e - side], "metal_dark", kind="hard")
    for sgn_ in (-1, 1):
        lo, hi = (-7.62, sgn_ * 4.18, d - 0.3), (-7.14, sgn_ * TOWER_HALF, d + top)
        block(lo, hi, "armor_dark")
        skin([V(-7.14, sgn_ * 4.18, d - 0.3), V(-7.14, sgn_ * TOWER_HALF, d - 0.3), V(-7.14, sgn_ * TOWER_HALF, d + top), V(-7.14, sgn_ * 4.18, d + top)], (1, 0, 0), rng, "hull_secondary", **FINE)
        box((-7.62, sgn_ * 4.18, d), (-7.3, sgn_ * 4.5, d + ROOM_H), "interior_dark", kind="trim")
    # Wipers' park rail under the glass, outside.
    rail_pts = levels(s - 0.16, WALL_T + 0.08)
    pipe(rail_pts, 0.02, "metal_dark", n=6, kind="raw")
    NOTES["windscreen"] = {"sill_u": round(d + s, 3), "head_u": round(d + h, 3), "sill_line": [[round(p[0], 3), round(p[1], 3)] for p in NOSE_LINE]}


def build_tower(rng):
    """The bridge tower: a base tier round the tower's hall with a flared foot under the bridge,
    the bridge tier with its raked windscreen and side windows, a visor roof, a sensor house on
    top with the mast, a gallery round the bridge tier's foot, and a fairing aft."""
    (t0, t1), half, top = TOWER_F, TOWER_HALF, TOWER_TOP
    d = DECK_D
    base = ROOF_U - 0.05
    wall_top = d + ROOM_H + 0.20
    w0, w1 = d + BRIDGE_WIN_U[0], d + BRIDGE_WIN_U[1]
    how = dict(FINE)
    foot_f = ROOMS["tower_hall"][0][1] + 0.8
    with mirrored(False):
        side = [(a, b, w0, w1) for a, b in BRIDGE_SIDE]
        pierced("r", half - 0.25, half, t0, t1 - 0.3, base, wall_top, side, rng, **how)
        pierced("r", -half + 0.25, -half, t0, t1 - 0.3, base, wall_top, side, rng, **how)
        pierced("f", t0 + 0.25, t0, -half, half, base, wall_top, [], rng, **how)
        build_windscreen(rng)
        # The base tier's front, under the bridge: a solid foot that flares forward as it goes down.
        nl = nose_line(-0.3, WALL_T)
        low = [V(foot_f, half - 0.25, base), V(t1 - 0.1, half, base), V(-2.6, 3.0, base), V(-2.6, -3.0, base), V(t1 - 0.1, -half, base), V(foot_f, -half + 0.25, base)]
        high = [V(foot_f, half - 0.25, d - 0.3), V(t1 - 0.1, half, d - 0.3), V(nl[1][0], nl[1][1], d - 0.3), V(nl[2][0], nl[2][1], d - 0.3), V(t1 - 0.1, -half, d - 0.3),
                V(foot_f, -half + 0.25, d - 0.3)]
        body([low, high])
        loft = Loft([low, high])
        for b_ in (1, 2, 3):
            armor(loft, (0, 1, b_, b_ + 1), rng, navy if b_ != 2 else "hull_secondary", **how)
        box((-2.9, -1.6, base + 0.9), (-2.5, 1.6, base + 1.9), "metal_dark", kind="hard")           # a searchlight housing low on the foot
        lamp("landing", "light_white", (-2.5, -1.4, base + 1.05), (-2.46, 1.4, base + 1.75))
        # The roof: a slab with chamfered eaves that overhangs the windscreen as a visor.
        e = 0.45
        nose = nose_line(ROOM_H + 0.2, WALL_T + 0.55)
        outline = [(t0 - 0.2, half + e), (nose[0][0], half + e)] + nose[1:3] + [(nose[3][0], -half - e), (t0 - 0.2, -half - e)]
        inner = [(t0 + 0.5, half - 0.5), (nose[0][0] - 0.3, half - 0.5), (nose[1][0] - 0.8, nose[1][1] - 0.5), (nose[2][0] - 0.8, nose[2][1] + 0.5),
                 (nose[3][0] - 0.3, -half + 0.5), (t0 + 0.5, -half + 0.5)]
        low = [V(f, r, wall_top - 0.02) for f, r in outline]
        mid = [V(f, r, wall_top + 0.16) for f, r in outline]
        high = [V(f, r, top) for f, r in inner]
        body([low, mid, high], "hull_secondary", kind="mass")
        skin([high[0], high[1], high[4], high[5]], (0, 0, 1), rng, deck_grey, **how)
        # The sensor house on the roof: a smaller tier with a dark band of glazing, and the mast on it.
        c0, c1 = CROWN_F
        crown = [[V(c0, 3.1, top - 0.05), V(c1, 3.1, top - 0.05), V(c1, -3.1, top - 0.05), V(c0, -3.1, top - 0.05)],
                 [V(c0 + 0.9, 2.3, CROWN_TOP), V(c1 - 1.6, 2.3, CROWN_TOP), V(c1 - 1.6, -2.3, CROWN_TOP), V(c0 + 0.9, -2.3, CROWN_TOP)]]
        body(crown)
        loft = Loft(crown)
        for b_ in range(4):
            armor(loft, (0.0, 0.42, b_, b_ + 1), rng, navy, **how)
            armor(loft, (0.80, 1.0, b_, b_ + 1), rng, "hull_secondary", **how)
            plate(loft, (0.44, 0.78, b_ + 0.03, b_ + 0.97), "glass", height=0.05, gap=0.03, kind="raw")
        skin([crown[1][0], crown[1][1], crown[1][2], crown[1][3]], (0, 0, 1), rng, deck_grey, **how)
        build_mast(CROWN_TOP, top)
        # A fairing aft of the tower: a wedge running down to the spine's top.
        deck = DECKHOUSE_TOP - 0.05
        wedge = [[V(t0 - 11.0, -2.4, deck), V(t0 - 11.0, 2.4, deck), V(t0 - 11.0, 2.2, deck + 0.3), V(t0 - 11.0, -2.2, deck + 0.3)],
                 [V(t0 + 0.05, -half + 0.6, deck), V(t0 + 0.05, half - 0.6, deck), V(t0 + 0.05, half - 1.6, wall_top - 0.6), V(t0 + 0.05, -half + 1.6, wall_top - 0.6)]]
        body(wedge)
        loft = Loft(wedge)
        for b_ in (1, 2, 3):
            armor(loft, (0, 1, b_, b_ + 1), rng, navy if b_ != 2 else deck_grey, **how)
        # A gallery round the foot of the bridge tier: both sides and across the back, with a rail.
        from citadel_rooms import rail
        u = d - 0.32
        for lo, hi in (((t0 - 0.8, half, u - 0.12), (t1 - 0.4, half + 0.8, u)), ((t0 - 0.8, -half - 0.8, u - 0.12), (t1 - 0.4, -half, u)), ((t0 - 0.8, -half, u - 0.12), (t0, half, u))):
            block(lo, hi, "metal_dark", kind="hard")
        rail([V(t1 - 0.45, half + 0.74, u), V(t0 - 0.74, half + 0.74, u), V(t0 - 0.74, -half - 0.74, u), V(t1 - 0.45, -half - 0.74, u)], posts=1.6, collide=False)
        for f in breaks(t0 + 0.5, t1 - 1.0, 3.2):
            for s_ in (-1, 1):
                prism([V(f - 0.06, s_ * half, u - 0.12), V(f - 0.06, s_ * (half + 0.75), u - 0.12), V(f - 0.06, s_ * half, u - 0.95)], (0.12, 0, 0), "metal_dark", kind="hard")
        # An accent band under the windows round the tower, and the ship's number.
        for r, s_ in ((-half, -1), (half, 1)):
            box((t0 + 0.2, r + s_ * 0.05, w0 - 0.46), (t1 - 0.5, r + s_ * 0.12, w0 - 0.30), "hull_accent", kind="plate")
            text("01", (-17.5, r + s_ * 0.075, DECK_C + 0.9), (s_, 0, 0), (0, 0, 1), 0.26, "decal_dark", depth=0.02, sink=0.0)
        lamp("nav_red_port", "light_red", (-9.0, -half - 0.47, wall_top - 0.02), (-8.2, -half - 0.45, wall_top + 0.12))
        lamp("nav_green_starboard", "light_green", (-9.0, half + 0.45, wall_top - 0.02), (-8.2, half + 0.47, wall_top + 0.12))


def build_mast(top, roof):
    """The mast and sensors: a raked pylon with yards and a radar bar on the sensor house (its top
    is `top`), a big dish aft of it and a sensor dome forward on the tower's roof (`roof`), whips."""
    mf = -18.0
    box((mf - 1.6, -1.4, top - 0.02), (mf + 1.6, 1.4, top + 0.3), "hull_secondary", kind="plate")
    pylon = [[V(mf - 1.3, -0.55, top + 0.3), V(mf + 1.3, -0.55, top + 0.3), V(mf + 1.3, 0.55, top + 0.3), V(mf - 1.3, 0.55, top + 0.3)],
             [V(mf - 1.9, -0.22, top + 6.4), V(mf - 0.9, -0.22, top + 6.4), V(mf - 0.9, 0.22, top + 6.4), V(mf - 1.9, 0.22, top + 6.4)]]
    loft_solid(pylon, "hull_secondary", kind="plate")
    cbox((mf - 1.9, -1.4, top), (mf + 1.6, 1.4, top + 6.4), "exterior")
    for u, half_r in ((2.2, 3.0), (4.2, 2.1)):                                 # yards
        f = mf - 0.1 - u * 0.16
        box((f - 0.14, -half_r, top + u), (f + 0.14, half_r, top + u + 0.16), "metal_dark", kind="hard")
        for s in (-1, 1):
            cyl((f, s * half_r, top + u + 0.16), (f, s * half_r, top + u + 1.1), 0.03, "metal_dark", n=6, kind="raw")
            box((f - 0.2, s * (half_r - 0.7) - 0.25, top + u + 0.16), (f + 0.2, s * (half_r - 0.7) + 0.25, top + u + 0.5), "hull_primary", kind="hard")
    with placed((mf - 1.4, 0.0, top + 6.4)):
        cyl((0, 0, 0), (0, 0, 0.3), 0.22, "metal_dark", n=12)
        box((-0.2, -2.5, 0.3), (0.2, 2.5, 0.9), "hull_primary", kind="plate")                  # the radar bar
        cyl((0, 0, 0.9), (-0.25, 0, 2.8), 0.03, "metal_dark", n=6, kind="raw")
    ball((mf - 1.65, 0.0, top + 9.25), 0.12, "light_red", n=12, kind="raw")
    note_light("beacon", (mf - 1.65, 0.0, top + 9.25), both_sides=False)
    with placed((-23.5, 0.0, roof + 0.2), forward=(-1.0, 0.0, 0.7)):                          # the dish
        cyl((-0.3, 0, -0.1), (0.5, 0, 0.0), 0.3, "metal_dark", n=12)
        revolve((0.4, 0, 0), (1, 0, 0), [(0.0, 0.0), (0.06, 0.7), (0.32, 1.25), (0.50, 1.4), (0.42, 1.4), (0.14, 0.75), (-0.06, 0.0)], "metal_bare", n=28)
        cyl((0.4, 0, 0), (1.2, 0, 0), 0.03, "metal_dark", n=6, kind="raw")
    revolve((-9.4, 0.0, roof), (0, 0, 1), [(-0.02, 1.1), (0.10, 1.1), (0.18, 0.95), (0.18, 0.0)], "metal_dark", n=28)
    ball((-9.4, 0.0, roof + 0.18), 0.85, "hull_primary", n=24, squash=0.7)
    for f, r, height in ((-13.6, 1.6, 0.9), (-13.6, -1.6, 0.9), (-20.6, 1.7, 0.7)):
        with placed((f, r, top)), scaled(1.6):
            blade_antenna(height / 1.6)


# ----------------------------------------------------------------------------------------------
# Turret mounts, gun tubs, and the rest of the outside.
# ----------------------------------------------------------------------------------------------

def turret_ring(t):
    """A drum with a bolted race for the game's turret to turn on. It stands square on its seat
    (the roof, a gun tub, the keel's V flank): `at` is its foot, `up` the way it faces."""
    up = Vector(t["up"])
    foot = Vector(t.get("at", (t["f"], t["r"], t["base"])))
    rise = (Vector((t["f"], t["r"], t["u"])) - foot).length
    revolve(foot, up, [(-0.12, 2.25), (rise * 0.55, 1.95), (rise - 0.10, 1.48), (rise - 0.10, 1.32), (rise, 1.32), (rise, 0.0)],
            ["hull_secondary", "hull_primary", "metal_dark", "metal_dark", "metal_bare"], n=32, kind="curve")
    torus(foot + up * (rise - 0.02), up, 1.32, 0.035, "metal_dark", n=32, m=6)
    bolt_circle(foot + up * (rise - 0.10), up, 1.39, 16, size=0.03)
    with placed(foot, forward=(1, 0, 0), up=up):
        cprism(ngon(1.8, 0.0, n=10), (0, 0, rise), "exterior")
        for i in range(4):
            a = math.pi / 4 + math.pi / 2 * i
            with placed((math.cos(a) * 1.9, math.sin(a) * 1.9, rise * 0.42), forward=(-math.sin(a), math.cos(a), 0)):
                box((-0.3, -0.12, -0.24), (0.3, 0.12, 0.24), "hazard", kind="hard")


def build_tubs(rng):
    """The gun tubs on the waist: a faceted shelf built out from the belt under each flank mount."""
    with mirrored(True):
        for t in TURRETS:
            if not t["name"].startswith("flank") or t["r"] < 0:
                continue
            f, w = t["f"], half_beam(t["f"])
            out = t["r"] + 1.9
            top = [V(f - 4.6, w - 0.3, TUB_U), V(f - 2.6, out, TUB_U), V(f + 2.6, out, TUB_U), V(f + 4.6, w - 0.3, TUB_U)]
            low = [V(f - 3.2, w - 0.3, TUB_U - 3.4), V(f - 2.0, w + 0.5, TUB_U - 3.4), V(f + 2.0, w + 0.5, TUB_U - 3.4), V(f + 3.2, w - 0.3, TUB_U - 3.4)]
            body([low, top], "armor_dark")
            loft = Loft([low, top])
            for b_ in (0, 1, 2):
                armor(loft, (0, 1, b_, b_ + 1), rng, "hull_secondary" if b_ != 1 else navy, **MID)
            prism([p + Vector((0, 0, 0.0)) for p in top], (0, 0, 0.08), "hull_secondary", kind="plate")
            for a_, b_ in zip(top, top[1:]):                                   # a low bulwark round the tub
                d_ = (b_ - a_).normalized()
                n_ = Vector((d_[1], -d_[0], 0.0))
                if n_[1] < 0:
                    n_ = -n_
                hexa([a_, b_, b_ + Vector((0, 0, 0.55)), a_ + Vector((0, 0, 0.55)), a_ - n_ * 0.16, b_ - n_ * 0.16, b_ - n_ * 0.16 + Vector((0, 0, 0.55)), a_ - n_ * 0.16 + Vector((0, 0, 0.55))],
                     "hull_primary", kind="plate")


def build_fittings(rng):
    """Turret rings, belts, lights, the name, reaction-control clusters, the keel fin."""
    with mirrored(False):
        for t in TURRETS:
            turret_ring(t)
        # A ventral gondola amidships (sensors and the keel's strongback), and a belly beacon. It is
        # shallow: landed, the ground is 1.1 m under the keel, and nothing but the gear reaches below BELLY_U.
        K = KEEL_U
        deep = K - BELLY_U - 0.18
        keys = [(-25.0, 2.0, 1.0, 0.25), (-17.0, 5.2, 4.1, deep), (19.0, 5.2, 4.1, deep), (27.0, 2.0, 1.0, 0.25)]
        gondola = [[V(f, -ht, K + 0.05), V(f, ht, K + 0.05), V(f, hb, K - deep), V(f, -hb, K - deep)] for f, ht, hb, deep in keys]
        body(gondola)
        loft = Loft(gondola)
        armor(loft, (0, 3, 1, 2), rng, "hull_secondary", **MID)
        armor(loft, (0, 3, 2, 3), rng, "armor_dark", **MID)
        armor(loft, (0, 3, 3, 4), rng, "hull_secondary", **MID)
        for f in (-12.0, -4.0, 4.0, 12.0):                                 # sensor windows along its flanks, and a scanner bar under it
            for s in (-1, 1):
                with placed((f, s * 4.65, K - deep / 2 + 0.02), forward=(1, 0, 0), up=(0, s * (deep + 0.05), -1.1)):
                    box((-1.4, -0.22, 0.02), (1.4, 0.22, 0.12), "metal_dark", kind="hard")
                    box((-1.25, -0.13, 0.12), (1.25, 0.13, 0.13), "glass", kind="raw")
        box((-8.0, -0.35, BELLY_U + 0.03), (10.0, 0.35, K - deep + 0.02), "metal_dark", kind="raw")
        ball((1.0, 0.9, BELLY_U + 0.14), 0.11, "light_red", n=12, kind="raw")
        note_light("beacon", (1.0, 0.9, BELLY_U + 0.14), both_sides=False)
        # The missile deck forward of the spine: a raised armoured slab with two blocks of launch hatches.
        m0, m1, mh, top = 21.0, 43.5, 8.2, ROOF_U + 0.85
        slab = [[V(m0, -mh, ROOF_U - 0.05), V(m1, -mh, ROOF_U - 0.05), V(m1, mh, ROOF_U - 0.05), V(m0, mh, ROOF_U - 0.05)],
                [V(m0 + 0.9, -mh + 0.9, top), V(m1 - 0.9, -mh + 0.9, top), V(m1 - 0.9, mh - 0.9, top), V(m0 + 0.9, mh - 0.9, top)]]
        body(slab)
        loft = Loft(slab)
        for b_ in range(4):
            armor(loft, (0, 1, b_, b_ + 1), rng, "hull_secondary", **MID)
        skin([V(m0 + 0.9, -1.0, top), V(m1 - 0.9, -1.0, top), V(m1 - 0.9, 1.0, top), V(m0 + 0.9, 1.0, top)], (0, 0, 1), rng, deck_grey, **MID)
        for s in (-1, 1):
            box((m0 + 1.2, s * 1.2, top - 0.02), (m1 - 1.2, s * (mh - 1.2), top + 0.06), "armor_dark", kind="raw")
            for i in range(9):
                for j in range(3):
                    f, r = m0 + 2.4 + i * 2.2, s * (2.3 + j * 2.0)
                    box((f - 0.92, r - 0.82, top + 0.04), (f + 0.92, r + 0.82, top + 0.16), "hull_primary" if (i + j) % 5 else "hull_accent", kind="plate")
                    box((f + 0.70, r - 0.5, top + 0.16), (f + 0.84, r + 0.5, top + 0.19), "metal_dark", kind="raw")
        # The ship's name and number.
        for s in (-1, 1):
            w = half_beam(-37.0) + 0.04 + 0.34
            along = (s * 14.0, half_beam(-30.0) - half_beam(-44.0), 0.0)
            text("CITADEL", (-37.0, s * (w + 0.005), 2.1), along, (0, 0, 1), 0.2, "decal_dark", depth=0.03, sink=0.02)
            text("CV-01", (-37.0, s * (w + 0.005), 1.35), along, (0, 0, 1), 0.08, "decal_dark", depth=0.03, sink=0.02)
        # Her number, large, on both prow cheeks.
        (fa, _, ra, _, _), (fb, _, rb, _, _) = CHEEK_KEYS[3], CHEEK_KEYS[4]
        for s in (-1, 1):
            text("01", ((fa + fb) / 2, s * ((ra + rb) / 2 + 0.12), 0.2), (s * (fb - fa), rb - ra, 0.0), (0, 0, 1), 0.5, "decal_dark", depth=0.02, sink=0.14)
    def trench(f0, f1):
        """A length of the service trench along the tumblehome's foot: two pipes and a box every five metres."""
        a, b = V(f0, half_beam(f0) + 0.05, BELT[1] + 0.1), V(f1, half_beam(f1) + 0.05, BELT[1] + 0.1)
        pipe([a, b], 0.16, "metal_dark", n=8)
        pipe([a + Vector((0, -0.2, 0.42)), b + Vector((0, -0.2, 0.42))], 0.09, "metal_bare", n=6)
        count = int((f1 - f0) / 5.0)
        for k in range(1, count):
            p = a.lerp(b, k / count)
            box((p[0] - 0.4, p[1] - 0.25, p[2] - 0.3), (p[0] + 0.4, p[1] + 0.22, p[2] + 0.7), "hull_secondary", kind="plate")

    def port_light(f, u):
        w = side_half(f, u)
        box((f - 0.55, w - 0.3, u - 0.20), (f + 0.55, w + 0.16, u + 0.20), "metal_dark", kind="hard")
        box((f - 0.42, w + 0.16, u - 0.10), (f + 0.42, w + 0.175, u + 0.10), "light_white", kind="raw")

    # What follows runs the length of both sides, but the starboard side has the vehicle hall's
    # mouth and its frame in it: `holed` tells the lengths that are built side by side for that.
    m0, m1 = FRAME_F[0] - 0.3, FRAME_F[1] + 0.3
    holed = lambda f0, f1: f0 < m1 and f1 > m0
    with mirrored(True):
        # Belt armour: long slabs with clipped corners along the waist, broken at the gun tubs.
        for f0, f1 in ((-44.0, -30.0), (-29.0, -15.5), (-4.4, 2.4)):
            belt_panel(f0, f1, rng)
        # A recessed service trench along the tumblehome's foot: a dark strip with pipes and boxes.
        for f0, f1 in zip(FS[1:-1], FS[2:]):
            f1 = min(f1, 50.0)
            f0 = max(f0, -47.0)
            if f1 - f0 >= 2.0 and not holed(f0, f1):
                trench(f0, f1)
        # Rows of small lit ports along the tumblehome (deck M's and deck B's levels): they give her scale.
        for u, f0, f1, step in ((6.6, -44.0, 47.0, 3.4), (11.0, -46.0, 47.0, 2.6)):
            for f in breaks(f0, f1, step):
                if any(abs(f - t["f"]) < 5.2 for t in TURRETS if t["name"].startswith("flank")) and u < 8.0:
                    continue
                if not (u < 8.0 and holed(f, f)):
                    port_light(f, u)
    for port in (True, False):
        with reflected(port), mirrored(False):
            for f0, f1 in ((13.6, 27.0), (28.0, 44.0)) if port else ((13.6, m0), (m1, 44.0)):
                belt_panel(f0, f1, rng)
            for f0, f1 in zip(FS[1:-1], FS[2:]):
                if holed(f0, f1):
                    for a, b in ((f0, f1),) if port else ((f0, m0), (m1, f1)):
                        trench(a, b)
            for f in breaks(-44.0, 47.0, 3.4):
                if holed(f, f) and port:
                    port_light(f, 6.6)
    with mirrored(True):
        # Reaction-control clusters at the shoulders and quarters; formation lights along the roof's edge.
        for f, u in ((44.0, 8.0), (-44.0, 11.8), (44.0, -1.6)):
            w = side_half(f, u)
            with placed((f, w + 0.12, u), forward=(1, 0, 0), up=(0, 1, 0.33 if u > BELT[1] else 0.0)), scaled(3.2):
                rcs_block()
        for f in (-40.0, -5.0, 22.0, 44.0):
            r = roof_half(f) - 0.9
            box((f - 2.0, r - 0.14, ROOF_U + 0.06), (f + 2.0, r + 0.14, ROOF_U + 0.16), "metal_dark")
            lamp("formation", "light_white", (f - 1.9, r - 0.08, ROOF_U + 0.16), (f + 1.9, r + 0.08, ROOF_U + 0.18))
        # Strongbacks across the roof forward of the deckhouse, over the hangar's girders.
        for f in (24.0, 31.5, 39.0):
            prism([V(f - 0.5, 8.6, ROOF_U - 0.02), V(f + 0.5, 8.6, ROOF_U - 0.02), V(f + 0.36, 8.6, ROOF_U + 0.5), V(f - 0.36, 8.6, ROOF_U + 0.5)], (0, roof_half(f) - 10.0, 0), "hull_primary", kind="plate")


def belt_panel(f0, f1, rng):
    """One slab of applique armour on the belt (starboard; mirrored), standing proud of the strakes."""
    u0, u1, proud, c = 0.9, 3.75, 0.34, 0.5
    w0, w1 = half_beam(f0) + 0.04, half_beam(f1) + 0.04
    at = lambda f: w0 + (w1 - w0) * (f - f0) / (f1 - f0)
    ring = [V(f0 + c, at(f0 + c), u0), V(f1 - c, at(f1 - c), u0), V(f1, at(f1), u0 + c), V(f1, at(f1), u1 - c), V(f1 - c, at(f1 - c), u1), V(f0 + c, at(f0 + c), u1),
            V(f0, at(f0), u1 - c), V(f0, at(f0), u0 + c)]
    prism(ring, (0, proud, 0), "hull_primary" if rng.random() < 0.7 else "hull_secondary", kind="plate")
    cbox((f0, min(w0, w1), u0), (f1, max(w0, w1) + proud, u1), "exterior")
    for f in (f0 + 0.6, f1 - 0.6):
        for u in (u0 + 0.6, u1 - 0.6):
            fastener((f, at(f) + proud, u), (0, 1, 0), radius=0.07)


def build_hull():
    rng = random.Random(11)
    with section("structure"):
        build_structure()
    with section("plating"):
        build_plating(rng)
    with section("cheeks"):
        build_cheeks(rng)
    with section("engines"):
        build_sponsons(random.Random(31))
        build_dorsal(random.Random(32))
    with section("deckhouse"):
        build_deckhouse(rng)
    with section("tower"):
        build_tower(random.Random(12))
    with section("fittings"):
        build_tubs(rng)
        build_fittings(rng)
    with section("landing"):
        import citadel_landing
        citadel_landing.build_outside(random.Random(41))
    NOTES["gear"] = "six legs in wells in the keel's V flanks: see citadel_landing.py"
