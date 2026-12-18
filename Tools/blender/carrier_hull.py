"""The Bastion's hull and everything on the outside of it.

The hull is angular but not a brick: slab sides up to the sheer, then a shoulder in two facets (a
steep one that leans in, the tumblehome, and a shallow one up to the roof), chamfered bilges, a
blunt prow raked back from a low stem, and a quarterdeck that slopes down to a boat-tail round
the engines. It is built as dark structural bodies (the keel slab, the port wall, the roof slab,
the stern and bow blocks, the brow over the hangar doorway) with armour plates standing on every
outside face, in strakes: a dark boot-topping, pale sides, an orange sheer stripe. The starboard
side is cut open from the deck to the brow for 36 m: the hangar's doorway. On the port spine
stands the bridge house: its port flank is the hull's own tumblehome carried on up from the
knuckle, its windscreen rakes back under a brow and runs down forward into a hood on the
forecastle, and aft of it a spine fairing runs down to the quarterdeck's break.
"""

from carrier_kit import *                                        # noqa: F401,F403
from carrier_plan import *                                       # noqa: F401,F403

GEAR_FEET = []      # ground contact points, for the report
GUNS = []           # the fixed forward muzzles
PORT_WALL_R = -11.95         # inner face of the hull's side structure
ROOF_UNDER = 6.66            # underside of the roof slab
BLISTER_U = -1.78            # underside of the gear blisters on the bilges
BELT = (1.30, 3.90, 0.24)    # the belt armour on the sides: from, to (U), and how far it stands proud
_a, _b = S2["foot_f"] + S2["way"] * 0.75, S2["head_f"]
WELL = (min(_a, _b) - 0.06, max(_a, _b) + 0.02, S2["r0"] - 0.12, S2["r1"] + 0.12)     # the upper stair's well through the roof: (f0, f1, r0, r1)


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
    """Colour blocking by where a plate is: dark undersides, a dark boot-topping, pale sides and decks."""
    roll = rng.random()
    if normal[2] < -0.5:
        return "armor_dark"
    if normal[2] > 0.5:
        return "hull_secondary" if roll < 0.10 else "hull_primary"
    if point[2] < 0.95:
        return "hull_secondary"
    return "hull_secondary" if roll < 0.05 else "hull_primary"


BIG = dict(kind="plate", max_size=3.6, min_size=1.3, heights=(0.04, 0.05, 0.07), gap=0.024, chamfers=0.0, bolts=0.0, details=0.10)
MID = dict(kind="plate", max_size=2.6, min_size=0.9, heights=(0.035, 0.045, 0.06), gap=0.02, chamfers=0.0, bolts=0.12, details=0.14)


def skin(corners, out, rng, slot=navy, **how):
    """Armour plates over a flat four-cornered face: corners (a0 b0), (a1 b0), (a1 b1), (a0 b1)."""
    c = [Vector(p) for p in corners]
    if (c[1] - c[0]).length < 0.3 or (c[3] - c[0]).length < 0.3:
        return
    loft = Loft([[c[0], c[3]], [c[1], c[2]]], closed=False, towards=out)
    armor(loft, (0, 1, 0, 1), rng, slot, **{**BIG, **how})


def extrude(outline, f0, f1, slot="armor_dark", kind="raw", tag="exterior", to=None):
    """A body of constant section: `outline` is [(r, u)], pushed from f0 to f1. With `to` the
    section changes evenly to that outline (same number of points) at f1."""
    rings = [[V(f0, r, u) for r, u in outline], [V(f1, r, u) for r, u in (to or outline)]]
    loft_solid(rings, slot, kind=kind)
    if tag:
        cloft(rings, tag)


def drop(f):
    """How far the roof, the shoulders and the sheer have come down at F: nothing forward of the
    quarterdeck's break, QUARTER_DROP at the transom."""
    return QUARTER_DROP * min(max((F_QUARTER - f) / (F_QUARTER - F_TRANSOM), 0.0), 1.0)


def hull_ring(f, half, keel, roof, sheer=None, t=None):
    """The hull's section at F as a ring of 10 points, from the keel's port edge round by
    starboard: keel, bilge, the sheer, the knuckle, the roof's edge, and back down the port side.
    The chamfers shrink with the beam (t) unless told otherwise."""
    t = max(0.42, half / HALF) if t is None else t
    sheer = roof - (ROOF_U - SHOULDER[1]) * t if sheer is None else sheer
    b0, b1 = half - (HALF - BILGE[0]) * t, keel + (BILGE[1] - KEEL_U) * t
    k0, k1 = half - (HALF - KNUCKLE[0]) * t, sheer + (KNUCKLE[1] - SHOULDER[1]) * t
    s0 = half - (HALF - SHOULDER[0]) * t
    return [V(f, -b0, keel), V(f, b0, keel), V(f, half, b1), V(f, half, sheer), V(f, k0, k1), V(f, s0, roof),
            V(f, -s0, roof), V(f, -k0, k1), V(f, -half, sheer), V(f, -half, b1)]


def stern_ring(f):
    d = drop(f)
    return hull_ring(f, HALF, KEEL_U, ROOF_U - d, SHOULDER[1] - d, 1.0)


def tail_ring():
    return hull_ring(F_TAIL, TAIL["half"], TAIL["keel"], TAIL["roof"], TAIL["sheer"], 1.0)


def spine_foot(f):
    """R of the starboard foot of the spine fairing and the bridge house at F."""
    t = min(max((f - SPINE_END["f"]) / (ISLAND_F[0] - SPINE_END["f"]), 0.0), 1.0)
    return SPINE_END["r"] + (ISLAND_R[1] - SPINE_END["r"]) * t


def under_hood(p):
    """Is a point of the forecastle under the bridge house's hood?"""
    f0, f1 = SCREEN["sill_f"], HOOD_TIP["f"]
    if not F_SHOULDER - 0.4 < p[0] < f1 - 0.35:
        return False
    t = min(max((p[0] - f0) / (f1 - f0), 0.0), 1.0)
    return -KNUCKLE[0] + (HOOD_TIP["r"][0] + KNUCKLE[0]) * t + 0.45 < p[1] < ISLAND_R[1] + (HOOD_TIP["r"][1] - ISLAND_R[1]) * t - 0.35


# ----------------------------------------------------------------------------------------------
# The midbody and stern: structure and plating.
# ----------------------------------------------------------------------------------------------

def side_strakes(f0, f1, r, out, rng):
    """The strakes of a vertical side: boot-topping, main belt, sheer stripe, top strake. The
    stripe and the top strake follow the sheer where it comes down along the quarterdeck."""
    d0, d1, sheer = drop(f0), drop(f1), SHOULDER[1]
    quad = lambda u0, u1, a=0.0, b=0.0: [V(f0, r, u0 - a * d0), V(f1, r, u0 - a * d1), V(f1, r, u1 - b * d1), V(f0, r, u1 - b * d0)]
    skin(quad(BILGE[1], 0.95), out, rng, "hull_secondary", **MID)
    skin(quad(0.95, sheer - 0.58, 0.0, 1.0), out, rng, navy, vents=0.012)
    stripe = quad(sheer - 0.58, sheer - 0.30, 1.0, 1.0)
    loft = Loft([[stripe[0], stripe[3]], [stripe[1], stripe[2]]], closed=False, towards=out)
    marks = breaks(0.0, 1.0, 3.0 / max(abs(f1 - f0), 3.0))
    for t0, t1 in zip(marks, marks[1:]):
        plate(loft, (t0, t1, 0.0, 1.0), "hull_accent", height=0.06, gap=0.012, kind="plate")
    skin(quad(sheer - 0.30, sheer + 0.004, 1.0, 1.0), out, rng, "hull_secondary", **{**MID, "details": 0.0})


def build_midbody(rng):
    b0, b1 = BILGE
    s0, sheer = SHOULDER
    k0, k1 = KNUCKLE
    fa, fq, fb = F_TRANSOM, F_QUARTER, F_SHOULDER - 0.3
    D = QUARTER_DROP
    wall_top = ROOF_UNDER + 0.04
    lean = lambda u: HALF - LEAN * (u - sheer)                              # R of the steep facet at height u
    roof = lambda d: [(-lean(ROOF_UNDER), ROOF_UNDER - d), (lean(ROOF_UNDER), ROOF_UNDER - d), (k0, k1 - d), (s0, ROOF_U - d), (-s0, ROOF_U - d), (-k0, k1 - d)]
    side = lambda d: [(-HALF, -0.2), (PORT_WALL_R, -0.2), (PORT_WALL_R, wall_top - d), (-lean(wall_top), wall_top - d), (-HALF, sheer - d)]
    other = lambda outline: [(-r, u) for r, u in reversed(outline)]
    with mirrored(False):
        # Keel slab and roof slab (the roof comes down along the quarterdeck).
        extrude([(-b0, KEEL_U), (b0, KEEL_U), (HALF, b1), (HALF, -0.16), (-HALF, -0.16), (-HALF, b1)], fa, fb)
        h0, h1, hr0, hr1 = WELL                                           # the upper stair's well goes up through it
        extrude(roof(D), fa, fq, to=roof(0.0))
        extrude(roof(0.0), fq, h0)
        extrude(roof(0.0), h1, fb)
        extrude([(hr1, ROOF_UNDER), (lean(ROOF_UNDER), ROOF_UNDER), (k0, k1), (s0, ROOF_U), (hr1, ROOF_U)], h0, h1)
        extrude([(-lean(ROOF_UNDER), ROOF_UNDER), (hr0, ROOF_UNDER), (hr0, ROOF_U), (-s0, ROOF_U), (-k0, k1)], h0, h1)
        # Port wall, in pieces round the gangway door.
        door = DOORS["gangway"]
        d0, d1 = door["at"][0] - door["width"] / 2 - 0.14, door["at"][0] + door["width"] / 2 + 0.14
        extrude(side(D), fa, fq, to=side(0.0))
        extrude(side(0.0), fq, d0)
        extrude(side(0.0), d1, fb)
        extrude([(-HALF, DOOR_H + 0.14), (PORT_WALL_R, DOOR_H + 0.14), (PORT_WALL_R, wall_top), (-lean(wall_top), wall_top), (-HALF, sheer)], d0, d1)
        # Starboard wall aft of the hangar; the transom and the boat-tail round the engines; the brow over the doorway.
        extrude(other(side(D)), fa, fq, to=other(side(0.0)))
        extrude(other(side(0.0)), fq, -HANGAR_F)
        extrude([(p[1], p[2]) for p in stern_ring(fa)], fa, fa + 0.25)
        tail = [stern_ring(fa), tail_ring()]
        loft_solid(tail, "armor_dark")
        cloft(tail, "exterior")
        extrude([(FRAME_R1 - 0.02, sheer), (HALF, sheer), (lean(wall_top), wall_top), (FRAME_R1 - 0.02, wall_top)], -HANGAR_F, fb, tag=None)
        # The deck apron outside the doorway.
        extrude([(FRAME_R1 - 0.02, -0.75), (12.5, -0.75), (APRON_R, -0.30), (APRON_R, -0.012), (FRAME_R1 - 0.02, -0.012)], -HANGAR_F - 0.55, HANGAR_F + 0.4)

        # Plating. Bottom and bilges.
        skin([V(fa, -b0, KEEL_U), V(fb, -b0, KEEL_U), V(fb, b0, KEEL_U), V(fa, b0, KEEL_U)], (0, 0, -1), rng, "armor_dark", vents=0.01)
        for s in (-1, 1):
            skin([V(fa, s * b0, KEEL_U), V(fb, s * b0, KEEL_U), V(fb, s * HALF, b1), V(fa, s * HALF, b1)], (0, s, -1), rng, "armor_dark")
        # Shoulders: the steep facet from the sheer to the knuckle, the shallow one on to the roof's edge.
        # (To port the bridge house and its spine fairing stand on the knuckle forward of the quarterdeck.)
        for s in (-1, 1):
            for f0, f1 in ((fa, fq), (fq, fb)):
                e0, e1 = drop(f0), drop(f1)
                skin([V(f0, s * HALF, sheer - e0), V(f1, s * HALF, sheer - e1), V(f1, s * k0, k1 - e1), V(f0, s * k0, k1 - e0)], (0, s, LEAN), rng, "hull_secondary",
                     **{**MID, "details": 0.06})
                if s > 0 or f1 <= fq:
                    skin([V(f0, s * k0, k1 - e0), V(f1, s * k0, k1 - e1), V(f1, s * s0, ROOF_U - e1), V(f0, s * s0, ROOF_U - e0)], (0, s * 0.4, 1), rng, "hull_secondary", **MID)
        # The roof: a flight deck's grey (for the white markings to stand on) over the hangar and down the quarterdeck.
        deck = lambda p, n, g: "hull_primary" if g.random() < 0.05 else "hull_secondary"
        edge = ISLAND_R[1] + 0.05
        for f0, f1, r0 in ((fq, ISLAND_F[0], SPINE_END["r"] - 0.1), (ISLAND_F[0], fb, edge)):
            skin([V(f0, r0, ROOF_U), V(f1, r0, ROOF_U), V(f1, s0, ROOF_U), V(f0, s0, ROOF_U)], (0, 0, 1), rng, deck, vents=0.015, details=0.12, heights=(0.05,))
        skin([V(fa, -s0, ROOF_U - D), V(fq, -s0, ROOF_U), V(fq, s0, ROOF_U), V(fa, s0, ROOF_U - D)], (0, 0, 1), rng, deck, vents=0.02, details=0.12, heights=(0.05,))
        # Sides.
        for f0, f1 in ((fa, fq), (fq, d0), (d1, fb)):
            side_strakes(f0, f1, -HALF, (0, -1, 0), rng)
        skin([V(d0, -HALF, DOOR_H + 0.14), V(d1, -HALF, DOOR_H + 0.14), V(d1, -HALF, sheer - 0.58), V(d0, -HALF, sheer - 0.58)], (0, -1, 0), rng, "hull_primary")
        box((d0 + 0.012, -HALF - 0.06, sheer - 0.568), (d1 - 0.012, -HALF + 0.02, sheer - 0.312), "hull_accent", kind="plate")
        skin([V(d0, -HALF, sheer - 0.30), V(d1, -HALF, sheer - 0.30), V(d1, -HALF, sheer + 0.004), V(d0, -HALF, sheer + 0.004)], (0, -1, 0), rng, "hull_secondary", details=0.0)
        for f0, f1 in ((fa, fq), (fq, -HANGAR_F - 0.02)):
            side_strakes(f0, f1, HALF, (0, 1, 0), rng)
        # The brow's lip over the doorway.
        skin([V(-HANGAR_F, FRAME_R1, sheer), V(fb, FRAME_R1, sheer), V(fb, HALF, sheer), V(-HANGAR_F, HALF, sheer)],
             (0, 0, -1), rng, "armor_dark", max_size=3.2, min_size=2.2, details=0.0)
        # The boat-tail's facets, and the transom between and round the engines.
        loft = Loft(tail)
        armor(loft, (0, 1, 0, 2), rng, "armor_dark", **{**MID, "details": 0.0})
        armor(loft, (0, 1, 9, 10), rng, "armor_dark", **{**MID, "details": 0.0})
        armor(loft, (0, 1, 2, 9), rng, "hull_secondary", **{**MID, "details": 0.0})
        h, low, high, top = TAIL["half"], TAIL["keel"] + (BILGE[1] - KEEL_U), TAIL["sheer"], TAIL["roof"]
        skin([V(F_TAIL, h - 0.1, low + 0.1), V(F_TAIL, -h + 0.1, low + 0.1), V(F_TAIL, -h + 0.1, high - 0.05), V(F_TAIL, h - 0.1, high - 0.05)], (-1, 0, 0), rng, "hull_secondary", **MID)
        inner = h - (HALF - SHOULDER[0])
        skin([V(F_TAIL, inner, high + 0.05), V(F_TAIL, -inner, high + 0.05), V(F_TAIL, -inner, top - 0.1), V(F_TAIL, inner, top - 0.1)], (-1, 0, 0), rng, "hull_secondary",
             **{**MID, "details": 0.0})
        build_apron(rng)


def build_apron(rng):
    """The deck apron outside the doorway: deck plates, a hazard edge, edge lights and safety nets."""
    f0, f1 = -HANGAR_F - 0.55, HANGAR_F + 0.4
    marks = breaks(f0, f1, 1.82)
    for a, b in zip(marks, marks[1:]):
        box((a + 0.006, FRAME_R1 + 0.004, -0.035), (b - 0.006, APRON_R - 0.30, 0.0), "deck_plate", kind="floor")
    with placed((f0, APRON_R - 0.30, 0.0)):
        stripes(f1 - f0, 0.30, thick=0.002, pitch=0.45, sink=0.03)
    cbox((f0, FRAME_R1, -0.3), (f1, APRON_R, 0.0), "floor")
    skin([V(f0, APRON_R, -0.30), V(f1, APRON_R, -0.30), V(f1, APRON_R, -0.012), V(f0, APRON_R, -0.012)], (0, 1, 0), rng, "hull_secondary", max_size=3.6, min_size=2.4, heights=(0.03,), details=0.0)
    skin([V(f0, 12.5, -0.75), V(f1, 12.5, -0.75), V(f1, APRON_R, -0.30), V(f0, APRON_R, -0.30)], (0, 0.5, -1), rng, "armor_dark", max_size=3.6, min_size=2.4, details=0.0)
    for f in breaks(f0 + 0.9, f1 - 0.9, 3.0):
        box((f - 0.16, APRON_R - 0.02, -0.20), (f + 0.16, APRON_R + 0.05, -0.06), "metal_dark", kind="hard")
        lamp("deck_edge", "light_white", (f - 0.11, APRON_R + 0.05, -0.17), (f + 0.11, APRON_R + 0.058, -0.09))
    # Safety nets: tubular frames standing out from the deck edge, each with a mesh of thin bars.
    for a, b in zip(marks[1::4], marks[3::4]):
        u = -0.34
        frame = [V(a, APRON_R - 0.05, u), V(a + 0.15, APRON_R + 1.05, u - 0.12), V(b - 0.15, APRON_R + 1.05, u - 0.12), V(b, APRON_R - 0.05, u)]
        pipe(frame, 0.035, "metal_dark", n=6)
        for t in (0.25, 0.5, 0.75):
            pipe([mix(frame[0], frame[3], t), mix(frame[1], frame[2], t)], 0.012, "metal_bare", n=4, kind="raw")
        for t in (0.33, 0.66):
            pipe([mix(frame[0], frame[1], t), mix(frame[3], frame[2], t)], 0.012, "metal_bare", n=4, kind="raw")


# ----------------------------------------------------------------------------------------------
# The bow block.
# ----------------------------------------------------------------------------------------------

BOW_F = (F_SHOULDER - 0.3, F_SHOULDER, 22.6, 27.4, 30.3)


def bow_rings():
    rings = [hull_ring(BOW_F[0], HALF, KEEL_U, ROOF_U)]
    for f in BOW_F[1:]:
        rings.append(hull_ring(f, *bow_section(f)))
    return rings


def build_bow(rng):
    rings = bow_rings()
    n = len(rings) - 1
    with mirrored(False):
        loft_solid(rings, "armor_dark")
        cloft(rings, "exterior")
        loft = Loft(rings)
        armor(loft, (1, n, 0, 1), rng, "armor_dark", **BIG)                               # bottom
        for b0, b1 in ((5.0, 5.43), (5.57, 6.0)):                                         # top: pale either side of a dark band, let in, down the middle
            armor(loft, (1, n, b0, b1), rng, navy, skip=under_hood, **{**BIG, "vents": 0.02})
        armor(loft, (1, n, 5.43, 5.57), rng, "hull_secondary", **{**MID, "heights": (0.02,), "max_size": 3.2, "min_size": 1.6, "details": 0.3, "bolts": 0.0})
        for b in (1, 9):
            armor(loft, (1, n, b, b + 1), rng, "armor_dark", **BIG)                       # bilges
        for b in (3, 4, 6, 7):
            armor(loft, (1, n, b, b + 1), rng, "hull_secondary", skip=under_hood, **MID)  # shoulders: steep and shallow facets
        boot = (0.95 - BILGE[1]) / (SHOULDER[1] - BILGE[1])
        lo, hi = (SHOULDER[1] - 0.58 - BILGE[1]) / (SHOULDER[1] - BILGE[1]), (SHOULDER[1] - 0.30 - BILGE[1]) / (SHOULDER[1] - BILGE[1])
        for base, way in ((2, 1), (9, -1)):                                               # sides: starboard counts up, port down
            at = lambda t: base + way * t
            band = lambda t0, t1: (1, n, min(at(t0), at(t1)), max(at(t0), at(t1)))
            armor(loft, band(0.0, boot), rng, "hull_secondary", **MID)
            armor(loft, band(boot, lo), rng, navy, **BIG)
            for a in range(1, n):
                plate(loft, (a + 0.004, a + 0.996, min(at(lo), at(hi)), max(at(lo), at(hi))), "hull_accent", height=0.06, gap=0.012, kind="plate")
            armor(loft, band(hi, 1.0), rng, "hull_secondary", **{**MID, "details": 0.0})
        # The stem: a dark block that closes the prow, with the sensor array let into its face.
        half, keel, roof = bow_section(BOW_F[-1])
        low = keel + (roof - keel) * 0.42                                 # the stem's face sits low: a longer rake above it than under it
        tip = [rings[-1], [V(F_BOW - 0.25, p[1] * 0.88, low + (p[2] - low) * 0.84) for p in rings[-1]],
               [V(F_BOW, p[1] * 0.80, low + (p[2] - low) * 0.72) for p in rings[-1]]]
        loft_solid(tip, "hull_secondary", kind="mass")
        cloft([tip[0], tip[2]], "exterior")
        mid = low + (keel + roof - 2 * low) / 2 * 0.72
        box((F_BOW - 0.02, -1.5, mid + 0.20), (F_BOW + 0.05, 1.5, mid + 1.15), "metal_dark", kind="hard")
        box((F_BOW + 0.05, -1.38, mid + 0.30), (F_BOW + 0.058, 1.38, mid + 1.05), "glass", kind="raw")
        for r in (-1.0, 0.0, 1.0):
            box((F_BOW + 0.02, r - 0.02, mid + 0.25), (F_BOW + 0.075, r + 0.02, mid + 1.10), "metal_dark", kind="raw")
        grille((F_BOW - 0.01, -1.5, mid - 0.95), (F_BOW + 0.03, 1.5, mid - 0.25), 2, pitch=0.10)
        # Tow lugs low on the stem, and the landing lights outboard of the guns.
        for s in (-1, 1):
            box((F_BOW - 0.05, s * 2.3 - 0.12, mid - 1.25), (F_BOW + 0.22, s * 2.3 + 0.12, mid - 0.85), "metal_dark", kind="hard")
            cyl((F_BOW + 0.10, s * 2.3 - 0.16, mid - 1.05), (F_BOW + 0.10, s * 2.3 + 0.16, mid - 1.05), 0.07, "metal_bare", n=10)
            box((F_BOW - 0.02, s * 3.95 - 0.36, mid - 0.02), (F_BOW + 0.05, s * 3.95 + 0.36, mid + 0.30), "metal_dark", kind="hard")
            lamp("landing", "light_white", (F_BOW + 0.05, s * 3.95 - 0.30, mid + 0.03), (F_BOW + 0.058, s * 3.95 + 0.30, mid + 0.25), )
        build_guns(mid)
    return rings


def build_guns(mid):
    """Two fixed guns in casemates on the stem."""
    for s, name in ((-1, "gun_port"), (1, "gun_starboard")):
        with placed((0.0, s * GUN_R, GUN_U)):
            box((F_BOW - 0.45, -0.42, -0.40), (F_BOW + 0.16, 0.42, 0.40), "hull_secondary", kind="plate")
            revolve((0, 0, 0), (1, 0, 0), [(F_BOW + 0.16, 0.30), (F_BOW + 0.30, 0.26), (F_BOW + 0.30, 0.15), (F_BOW + 0.16, 0.15)], "metal_dark", n=18, loop=True)
            cyl((F_BOW + 0.05, 0, 0), (GUN_MUZZLE_F - 0.02, 0, 0), 0.105, "metal_bare", n=16)
            revolve((0, 0, 0), (1, 0, 0), [(GUN_MUZZLE_F - 0.34, 0.105), (GUN_MUZZLE_F - 0.32, 0.16), (GUN_MUZZLE_F - 0.04, 0.16), (GUN_MUZZLE_F, 0.135),
                                           (GUN_MUZZLE_F, 0.075), (GUN_MUZZLE_F - 0.34, 0.075)], "metal_dark", n=18, loop=True)
            cyl((GUN_MUZZLE_F - 0.32, 0, 0), (GUN_MUZZLE_F - 0.2, 0, 0), 0.072, "armor_dark", n=12, kind="raw")
            for side in (-1, 1):
                box((GUN_MUZZLE_F - 0.27, side * 0.148, -0.05), (GUN_MUZZLE_F - 0.12, side * 0.166, 0.05), "armor_dark", kind="raw")
            cbox((F_BOW - 0.4, -0.4, -0.4), (GUN_MUZZLE_F, 0.4, 0.4), "exterior")
        GUNS.append({"name": name, "point": [GUN_MUZZLE_F, s * GUN_R, GUN_U], "direction": [1.0, 0.0, 0.0]})


# ----------------------------------------------------------------------------------------------
# Engines.
# ----------------------------------------------------------------------------------------------

def build_engine(rng):
    """One main engine, built round its own axis at the local origin (local F is the ship's F):
    a square-shouldered armoured cowl let into the transom, a ring of petals, the glowing throat."""
    x0, R = F_TRANSOM, ENGINE_RADIUS
    stations = [(x0 + 0.4, R * 1.10, R * 1.10, 7.0), (x0 - 0.10, R * 1.10, R * 1.10, 7.0), (x0 - 1.0, R * 1.06, R * 1.06, 4.5), (x0 - 1.9, R * 0.98, R * 0.98, 3.0), (x0 - 2.5, R * 0.90, R * 0.90, 2.2)]
    rings = [super_ring(f, rr, ru, p, count=24) for f, rr, ru, p in stations]
    loft_solid(rings, "armor_dark")
    loft = Loft(rings)
    curved = dict(kind="curve", min_size=1.0, max_size=3.0, chamfers=0.0, gap=0.02, heights=(0.04, 0.05), bolts=0.0)
    armor(loft, (1.02, 2.0, 0, 24), rng, "hull_primary", details=0.2, vents=0.04, **curved)
    for b in range(0, 24, 4):
        plate(loft, (2.0, 2.22, b, b + 4), "hull_accent", height=0.06, gap=0.012, kind="curve")
    armor(loft, (2.22, 3.0, 0, 24), rng, "hull_secondary", details=0.0, **curved)
    armor(loft, (3.0, 4.0, 0, 24), rng, "metal_dark", details=0.0, **curved)
    axis = (1, 0, 0)
    e1, e2 = Vector((0, 1, 0)), Vector((0, 0, 1))
    revolve((0, 0, 0), axis, [(x0 - 2.42, R * 0.925), (x0 - 2.80, R * 0.91), (x0 - 2.92, R * 0.85), (x0 - 2.92, R * 0.74), (x0 - 2.42, R * 0.74)],
            ["metal_bare", "metal_bare", "metal_dark", "armor_dark", "armor_dark"], n=48, loop=True)
    petals = 20
    for i in range(petals):
        a0, a1 = 2 * math.pi * (i + 0.05) / petals, 2 * math.pi * (i + 0.95) / petals
        corners = []
        for f, radius in ((x0 - 2.82, R * 0.85), (x0 - 3.78, R * 0.70)):
            for a, rad in ((a0, radius), (a1, radius), (a1, radius - 0.06), (a0, radius - 0.06)):
                corners.append(Vector((f, 0, 0)) + (e1 * math.cos(a) + e2 * math.sin(a)) * rad)
        hexa(corners, "metal_dark", kind="hard")
        if i % 2 == 0:
            am = (a0 + a1) / 2
            radial = e1 * math.cos(am) + e2 * math.sin(am)
            cyl(Vector((x0 - 2.70, 0, 0)) + radial * R * 0.95, Vector((x0 - 3.3, 0, 0)) + radial * R * 0.82, 0.03, "metal_bare", n=6, kind="raw")
    revolve((0, 0, 0), axis, [(x0 - 2.6, R * 0.82), (x0 - 3.75, R * 0.665), (x0 - 3.75, R * 0.64), (x0 - 2.6, R * 0.74)], "armor_dark", n=36, loop=True, kind="raw")
    cyl((x0 - 2.62, 0, 0), (x0 - 2.86, 0, 0), R * 0.76, "engine_glow", n=36, kind="raw")
    revolve((0, 0, 0), axis, [(x0 - 2.86, R * 0.32), (x0 - 3.20, R * 0.29), (x0 - 3.62, R * 0.17), (ENGINE_EXIT_F, 0.0)], "metal_dark", n=24)
    revolve((0, 0, 0), axis, [(x0 - 2.88, R * 0.55), (x0 - 3.0, R * 0.55), (x0 - 3.0, R * 0.49), (x0 - 2.88, R * 0.49)], "metal_dark", n=36, loop=True)
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        radial = e1 * math.cos(a) + e2 * math.sin(a)
        bar(Vector((x0 - 2.96, 0, 0)) + radial * R * 0.28, Vector((x0 - 2.96, 0, 0)) + radial * R * 0.74, 0.04, 0.18, "metal_dark", up=(1, 0, 0), kind="raw")
    cprism([V(x0 + 0.2, R * 1.08 * math.cos(a), R * 1.08 * math.sin(a)) for a in (math.pi / 4 * k + math.pi / 8 for k in range(8))], (-3.9, 0, 0), "exterior")


def build_engines():
    rng = random.Random(31)
    names = ("main_port", "main_centre", "main_starboard")
    with mirrored(False):
        for name, r in zip(names, ENGINE_R):
            with placed((0.0, r, ENGINE_U)):
                build_engine(rng)
            NOZZLES.append({"name": name, "point": [ENGINE_EXIT_F, r, ENGINE_U], "direction": [-1.0, 0.0, 0.0], "radius": round(ENGINE_RADIUS * 0.76, 2)})
        # Between the engines: service panels with louvres and pipes; a tail light on the centre engine's cowl.
        x = F_TAIL - 0.08
        for r in (-3.8, 3.8):
            box((x - 0.06, r - 0.75, 0.7), (x, r + 0.75, 5.3), "hull_primary", kind="plate")
            grille((x - 0.10, r - 0.55, 1.0), (x - 0.06, r + 0.55, 2.2), 2, pitch=0.10)
            grille((x - 0.10, r - 0.55, 3.8), (x - 0.06, r + 0.55, 5.0), 2, pitch=0.10)
            pipe([V(x - 0.14, r - 0.3, 2.45), V(x - 0.14, r - 0.3, 3.55)], 0.07, "metal_bare", n=8)
            pipe([V(x - 0.14, r + 0.3, 2.45), V(x - 0.14, r + 0.3, 3.55)], 0.05, "hull_accent", n=8)
        for r in (-10.9, 10.9):
            box((x - 0.12, r - 0.35, 3.75), (x, r + 0.35, 4.15), "metal_dark", kind="hard")
            lamp("nav_white_tail", "light_white", (x - 0.13, r - 0.28, 3.81), (x - 0.12, r + 0.28, 4.09))


# ----------------------------------------------------------------------------------------------
# Landing gear.
# ----------------------------------------------------------------------------------------------

def build_gear():
    scale = 1.45
    spots = [(f, s * r, BLISTER_U) for f, r in MAIN_GEAR for s in (1, -1)] + [(NOSE_GEAR_F, 0.0, bow_section(NOSE_GEAR_F)[1])]
    names = ["main_aft_starboard", "main_aft_port", "main_fwd_starboard", "main_fwd_port", "nose"]
    with mirrored(False):
        for name, (f, r, keel) in zip(names, spots):
            top = (keel + GEAR) / scale
            with placed((f, r, -GEAR)), scaled(scale):
                gear_leg(top, twin=True)
            # The well the leg folds into: a dark recess with a rim, and its doors hanging open.
            with placed((f, r, keel)):
                box((-2.3, -1.25, -0.06), (1.5, 1.25, 0.05), "metal_dark", kind="raw")
                for side in (-1, 1):
                    hexa([V(1.5, side * 1.25, 0.0), V(-2.3, side * 1.25, 0.0), V(-2.3, side * 1.31, 0.0), V(1.5, side * 1.31, 0.0),
                          V(1.4, side * 1.62, -0.85), V(-2.2, side * 1.62, -0.85), V(-2.2, side * 1.68, -0.85), V(1.4, side * 1.68, -0.85)], "hull_secondary", kind="plate")
                    pipe([V(0.9, side * 1.20, 0.0), V(0.9, side * 1.48, -0.42)], 0.03, "metal_bare", n=6, kind="raw")
                    pipe([V(-1.7, side * 1.20, 0.0), V(-1.7, side * 1.48, -0.42)], 0.03, "metal_bare", n=6, kind="raw")
            GEAR_FEET.append({"name": name, "point": [f, r, -GEAR]})


# ----------------------------------------------------------------------------------------------
# The island.
# ----------------------------------------------------------------------------------------------

SKIN_T = 0.14                               # thickness of the house's outer skin
U_SILL, U_HEAD, U_EAVE = HOUSE_U


def port_lean(u):
    """R of the house's port flank at height u: the hull's tumblehome carried on up from the knuckle."""
    return -KNUCKLE[0] + LEAN * (u - KNUCKLE[1])


def stbd_lean(u, foot=ISLAND_R[1]):
    """R of the house's starboard flank at height u (it leans in from its foot on the roof)."""
    return foot - HOUSE_LEAN * (u - ROOF_U)


def house_a(f):
    """Where F falls between the house's two full-height stations (1 and 2 of house_rings)."""
    return 1.0 + (f - ISLAND_F[0]) / (ISLAND_F[1] - ISLAND_F[0])


def house_rings():
    """The superstructure's sections from aft to forward, each 8 points: the port foot, sill, head
    and eave, then the starboard eave, head, sill and foot. 0 is the spine fairing's aft end, 1 and
    2 the house at full height, 3 the windscreen's head (the eave has come down to it), 4 its sill
    (everything above has come down to that), 5 the hood's blunt tip (all of it has)."""
    pu, su = KNUCKLE[1], ROOF_U

    def ring(f, port_u, stbd_u, foot=ISLAND_R[1], foot_u=su - 0.1):
        return ([V(f, port_lean(u), u) for u in (pu,) + tuple(port_u)] +
                [V(f, stbd_lean(u, foot), u) for u in tuple(reversed(stbd_u)) + (foot_u,)])

    full = (U_SILL, U_HEAD, U_EAVE)
    end = SPINE_END
    kp, ks = (end["top"] - pu) / (U_EAVE - pu), (end["top"] - su) / (U_EAVE - su)
    aft = ring(end["f"], [pu + (u - pu) * kp for u in full], [su + (u - su) * ks for u in full], foot=end["r"])
    head, sill = (U_SILL, U_HEAD, U_HEAD), (SCREEN["sill_u"],) * 3
    tip = [V(HOOD_TIP["f"], HOOD_TIP["r"][0], HOOD_TIP["u"])] * 4 + [V(HOOD_TIP["f"], HOOD_TIP["r"][1], HOOD_TIP["u"])] * 4
    return [aft, ring(ISLAND_F[0], full, full), ring(ISLAND_F[1], full, full), ring(SCREEN["head_f"], head, head),
            ring(SCREEN["sill_f"], sill, sill, foot_u=su - 0.15), tip]


def skin_slab(loft, rect, slot="armor_dark", outer=0.0, inner=SKIN_T, kind="raw", tag=None):
    """A piece of the house's skin: a patch of ONE facet of the loft, as a slab from `outer` to
    `inner` below the surface (a negative `outer` stands proud). `rect` is (a0, a1, b0, b1), or
    four places (a, b) in order round the patch. A facet that has run out to an edge has three
    corners; one that has run out altogether is left out."""
    places = [(rect[0], rect[2]), (rect[1], rect[2]), (rect[1], rect[3]), (rect[0], rect[3])] if len(rect) == 4 and not isinstance(rect[0], tuple) else list(rect)
    corners = []
    for a, b in places:
        point = loft.point(a, b)
        if all((point - other).length > 2e-3 for other in corners):
            corners.append(point)
    if len(corners) < 3:
        return
    am, bm_ = sum(a for a, _ in places) / 4, sum(b for _, b in places) / 4
    normal = loft.quad_normal(min(int(math.floor(am)), loft.stations - 2), min(int(math.floor(bm_)), loft.b_max - 1))
    top = [point - normal * outer for point in corners]
    if slot:
        prism(top, -normal * (inner - outer), slot, kind=kind)
    if tag:
        cprism(top, -normal * (inner - outer), tag)


def frame_slab(loft, rect):
    """A piece of window frame: the skin in dark metal, standing a little proud."""
    skin_slab(loft, rect, "metal_dark", outer=-0.03, inner=0.10, kind="hard")


def pane(loft, rect):
    """A pane of glass in the skin's thickness."""
    skin_slab(loft, rect, "glass", outer=0.05, inner=0.074)


def glazing(loft, rect, panes, frame_lo, frame_hi, rng, fill="hull_secondary"):
    """A band of windows along one facet of the house's skin. `rect` is the facet patch; `panes`
    are (from, to) along a; frame_lo and frame_hi are the frame's widths (in b) at the band's two
    edges. Between and round the panes the skin is a dark frame standing a little proud; long
    blind stretches are armour plates of slot `fill`."""
    a0, a1, b0, b1 = rect
    metres = loft.size(rect)[0] / (a1 - a0)
    marks = [a0] + [x for one in sorted(panes) for x in one] + [a1]
    for k in range(0, len(marks), 2):                                    # the stretches between the panes
        x0, x1 = marks[k], marks[k + 1]
        if x1 - x0 < 1e-4:
            continue
        if (x1 - x0) * metres > 1.2:
            skin_slab(loft, (x0, x1, b0, b1))
            armor(loft, (x0, x1, b0, b1), rng, fill, max_size=2.6, min_size=0.9, heights=(0.035, 0.045), gap=0.02, chamfers=0.0, bolts=0.1, details=0.0)
        else:
            frame_slab(loft, (x0, x1, b0, b1))
    for x0, x1 in panes:
        frame_slab(loft, (x0, x1, b0, b0 + frame_lo))
        frame_slab(loft, (x0, x1, b1 - frame_hi, b1))
        pane(loft, (x0, x1, b0 + frame_lo, b1 - frame_hi))


def reveal(inner, outer, inner_r, flank, slot="interior_dark"):
    """The lining of a window's embrasure, between a room's wall (its outer face at R = inner_r,
    the opening `inner` = (f0, f1, u0, u1)) and the glass in the house's leaning skin (`flank`
    gives R of the skin's outer face at a height; the pane is `outer`): four boards, splayed."""
    way = 1.0 if flank(inner[2]) > inner_r else -1.0
    out = lambda u: flank(u) - way * (SKIN_T - 0.02)
    t = 0.07

    def board(i0, i1, o0, o1):
        """i0, i1: opposite corners (f, u) of the board's end on the wall; o0, o1: on the skin."""
        (fa, ua), (fb, ub), (fc, uc), (fd, ud) = i0, i1, o0, o1
        hexa([V(fa, inner_r, ua), V(fb, inner_r, ua), V(fb, inner_r, ub), V(fa, inner_r, ub),
              V(fc, out(uc), uc), V(fd, out(uc), uc), V(fd, out(ud), ud), V(fc, out(ud), ud)], slot, kind="trim")

    (f0, f1, u0, u1), (g0, g1, v0, v1) = inner, outer
    board((f0 - t, u0 - t), (f1 + t, u0), (g0 - t, v0 - t), (g1 + t, v0))                          # sill
    board((f0 - t, u1), (f1 + t, u1 + t), (g0 - t, v1), (g1 + t, v1 + t))                          # head
    board((f0 - t, u0), (f0, u1), (g0 - t, v0), (g0, v1))                                          # jambs
    board((f1, u0), (f1 + t, u1), (g1, v0), (g1 + t, v1))


def build_island(rng):
    """The bridge house, the spine fairing aft of it and the hood forward of it: one skin through
    six sections (house_rings), plated in bands: pale below the windows, a dark band at window
    height that runs from the windscreen right down the spine fairing, pale above, an orange line
    under the dark band. The glass is in this skin; the rooms inside have plain openings behind it."""
    rings = house_rings()
    loft = Loft(rings, closed=False, centres=[V(ring[0][0], -8.4, 7.2) for ring in rings])
    (i0, i1), top = ISLAND_F, ISLAND_TOP
    w0, w1 = DECK_C + BRIDGE_WIN_U[0], DECK_C + BRIDGE_WIN_U[1]
    how = dict(max_size=2.6, min_size=0.9, heights=(0.035, 0.045), gap=0.02, chamfers=0.0, details=0.12, bolts=0.1)
    plain = {**how, "details": 0.0}
    special = {(1, 1), (1, 5), (3, 3)}                                      # the facets with windows in them
    with mirrored(False):
        # The skin: a slab under every facet (shut in the collision model, windows and all).
        for i in range(len(rings) - 1):
            for j in range(7):
                skin_slab(loft, (i, i + 1, j, j + 1), None if (i, j) in special else "armor_dark", tag="exterior")
        prism(rings[0], (SKIN_T, 0, 0), "armor_dark", kind="raw")                                 # the fairing's aft end
        cprism(rings[0], (SKIN_T, 0, 0), "exterior")

        # Windows down the sides of the house: the bridge's on both sides, the hall's to starboard. The
        # bridge's panes are the room's openings thrown outward from the pilot's eye, so the skin hides
        # nothing the room's own wall does not.
        margin = 0.05 / (U_HEAD - U_SILL)
        glass_u = (U_SILL + 0.05, U_HEAD - 0.05)
        throw = lambda f, inner, flank: EYE[0] + (f - EYE[0]) * abs(flank((w0 + w1) / 2) - EYE[1]) / abs(inner - EYE[1])
        for flank, inner, band, hall in ((port_lean, ROOMS["bridge"][1][0] - SLAB, 1, []), (stbd_lean, ROOMS["bridge"][1][1] + SLAB, 5, HALL_SIDE)):
            panes = [(a, b, a - 0.05, b + 0.05) for a, b in hall]
            panes += [(a, b, throw(a, inner, flank) - 0.04, min(throw(b, inner, flank) + 0.04, i1 - 0.03)) for a, b in BRIDGE_SIDE]
            glazing(loft, (1, 2, band, band + 1), [(house_a(g0), house_a(g1)) for _, _, g0, g1 in panes], margin, margin, rng)
            for a, b, g0, g1 in panes:
                reveal((a, b, w0, w1), (g0, g1) + glass_u, inner, flank)
        # The windscreen: three raked panes under the brow. Its two mullions lie along sight lines from
        # the pilot's eye (19.5 degrees either side of straight ahead), so each hides as little as it can.
        head_d, sill_d = SCREEN["head_f"] - EYE[0], SCREEN["sill_f"] - EYE[0]
        across = lambda a, r: 3.0 + (r - loft.point(a, 3.0)[1]) / (loft.point(a, 4.0)[1] - loft.point(a, 3.0)[1])      # b of R on the screen at a
        spread = math.tan(math.radians(19.5))
        edge, half_bar, rim = 0.022, 0.045, 0.045
        lines = []                                                       # b at the head (a = 3) and at the sill (a = 4) of each edge across the screen
        for k, (side, offset) in enumerate(((0, 0.0), (-1, -half_bar), (-1, half_bar), (1, -half_bar), (1, half_bar), (0, 0.0))):
            if side == 0:
                lines.append((3.0, 3.0) if k == 0 else (4.0, 4.0))
            else:
                lines.append((across(3.0, EYE[1] + side * head_d * spread + offset), across(4.0, EYE[1] + side * sill_d * spread + offset)))
        lines[0], lines[5] = (3.0 + edge, 3.0 + edge), (4.0 - edge, 4.0 - edge)
        at = lambda line, a: line[0] + (line[1] - line[0]) * (a - 3.0)
        strip = lambda l0, l1, a0, a1: [(a0, at(l0, a0)), (a1, at(l0, a1)), (a1, at(l1, a1)), (a0, at(l1, a0))]
        frame_slab(loft, (3.0, 4.0, 3.0, 3.0 + edge))
        frame_slab(loft, (3.0, 4.0, 4.0 - edge, 4.0))
        for k in range(5):
            if k % 2:
                frame_slab(loft, strip(lines[k], lines[k + 1], 3.0, 4.0))                          # a mullion
            else:
                frame_slab(loft, strip(lines[k], lines[k + 1], 3.0, 3.0 + rim))
                frame_slab(loft, strip(lines[k], lines[k + 1], 4.0 - rim, 4.0))
                pane(loft, strip(lines[k], lines[k + 1], 3.0 + rim, 4.0 - rim))
        # Behind it, the bay between the bridge's forward wall and the glass: a coaming that falls away
        # to the glass, a header, and a cheek each side shutting off the space behind the skin.
        wall_f = ROOMS["bridge"][0][1]
        sill_f, sill_u = SCREEN["sill_f"] - 0.16, SCREEN["sill_u"] + 0.03
        head_f, head_u = SCREEN["head_f"] - 0.20, U_HEAD
        pr, sr = port_lean(sill_u) + SKIN_T - 0.02, stbd_lean(sill_u) - SKIN_T + 0.02
        hexa([V(wall_f, pr, w0 - 0.14), V(wall_f, sr, w0 - 0.14), V(wall_f, sr, w0 - 0.02), V(wall_f, pr, w0 - 0.02),
              V(sill_f, pr, sill_u - 0.12), V(sill_f, sr, sill_u - 0.12), V(sill_f, sr, sill_u), V(sill_f, pr, sill_u)], "interior_dark", kind="trim")
        pr, sr = port_lean(head_u) + SKIN_T, stbd_lean(head_u) - SKIN_T
        hexa([V(wall_f, pr, w1 + 0.06), V(wall_f, sr, w1 + 0.06), V(wall_f, sr, w1 + 0.14), V(wall_f, pr, w1 + 0.14),
              V(head_f, pr, head_u - 0.04), V(head_f, sr, head_u - 0.04), V(head_f, sr, head_u + 0.04), V(head_f, pr, head_u + 0.04)], "interior_dark", kind="trim")
        for flank, inner in ((port_lean, ROOMS["bridge"][1][0] - SLAB), (stbd_lean, ROOMS["bridge"][1][1] + SLAB)):
            way = 1.0 if flank(w0) > inner else -1.0
            out = lambda u: flank(u) - way * (SKIN_T - 0.02)
            hexa([V(wall_f, inner, w0 - 0.14), V(wall_f, out(w0 - 0.14), w0 - 0.14), V(wall_f, out(w1 + 0.14), w1 + 0.14), V(wall_f, inner, w1 + 0.14),
                  V(wall_f + SLAB, inner, w0 - 0.14), V(wall_f + SLAB, out(w0 - 0.14), w0 - 0.14), V(wall_f + SLAB, out(w1 + 0.14), w1 + 0.14), V(wall_f + SLAB, inner, w1 + 0.14)],
                 "interior_dark", kind="trim")

        # Plating. Below the windows: pale, with the orange line along its top edge.
        for b0, b1, s0, s1 in ((0.0, 0.9, 0.9, 1.0), (6.1, 7.0, 6.0, 6.1)):
            armor(loft, (0, 4, b0, b1), rng, navy, **how)
            armor(loft, (4, 4.9, b0, b1), rng, navy, **plain)                                     # the hood's flanks
            for a in range(4):
                plate(loft, (a + 0.004, a + 0.996, s0, s1), "hull_accent", height=0.06, gap=0.012, kind="plate")
        # The dark band at window height: louvred panels down the spine fairing (the heat exchanger's),
        # blind armour abreast the hall, and the quarter panels beside the windscreen.
        for b in (1, 5):
            armor(loft, (0, 1, b, b + 1), rng, "hull_secondary", vents=0.45, **{**plain, "max_size": 2.2})
            plate(loft, (2.004, 2.996, b, b + 1), "hull_secondary", height=0.045, gap=0.02)
            plate(loft, (3.004, 3.9, b, b + 1), "hull_secondary", height=0.045, gap=0.02)
        # Above the windows: pale; the forehead over the windscreen; the fairing's top; the hood.
        for b in (2, 4):
            armor(loft, (0, 2, b, b + 1), rng, navy, **plain)
            plate(loft, (2.004, 2.9, b, b + 1), "hull_primary", height=0.04, gap=0.02)
        for k in (0, 2, 4):                                                # the forehead: a plate over each pane
            b0, b1 = (lines[k][0] + lines[k - 1][0]) / 2 if k else 3.0, (lines[k + 1][0] + lines[k + 2][0]) / 2 if k < 4 else 4.0
            plate(loft, (2.004, 2.996, b0, b1), "hull_primary", height=0.04, gap=0.02)
        armor(loft, (0, 1, 3, 4), rng, navy, vents=0.06, **how)
        armor(loft, (4, 5, 3, 4), rng, "hull_secondary", **{**how, "vents": 0.04})                # the hood: dark, to keep glare off the glass

        # The roof: a slab with chamfered eaves that runs out forward over the windscreen as a brow.
        e, rp, rs = U_EAVE, port_lean(U_EAVE), stbd_lean(U_EAVE)
        low = [(i0 - 0.9, rp - 0.03), (i1 - 0.3, rp - 0.14), (i1 + 0.85, rp + 0.50), (i1 + 0.85, rs - 0.50), (i1 - 0.3, rs + 0.14), (i0 - 0.9, rs + 0.03)]
        high = [(i0 + 0.5, rp + 0.14), (i1 - 0.35, rp + 0.14), (i1 + 0.50, rp + 0.66), (i1 + 0.50, rs - 0.66), (i1 - 0.35, rs - 0.14), (i0 + 0.5, rs - 0.14)]
        slab = [[V(f, r, e - 0.10) for f, r in low], [V(f, r, e + 0.05) for f, r in low], [V(f, r, top) for f, r in high]]
        loft_solid(slab, "hull_secondary", kind="mass")
        cloft([slab[0], slab[2]], "exterior")
        skin([V(i0 + 0.6, rp + 0.22, top), V(i1 - 0.45, rp + 0.22, top), V(i1 - 0.45, rs - 0.22, top), V(i0 + 0.6, rs - 0.22, top)], (0, 0, 1), rng, navy, **how)
        # The ship's number on the port flank; navigation lights at the brow's corners.
        lean_up = (0.0, LEAN, 1.0)
        text("07", (5.0, port_lean(7.25) - 0.05, 7.25), (-1, 0, 0), lean_up, 0.12, "decal_dark", depth=0.02, sink=0.0)
        lamp("nav_red_port", "light_red", (16.3, port_lean(10.26) - 0.07, 10.12), (16.9, port_lean(10.12) + 0.02, 10.26))
        lamp("nav_green_starboard", "light_green", (16.3, stbd_lean(10.12) - 0.02, 10.12), (16.9, stbd_lean(10.26) + 0.07, 10.26))
        # A grab rail under the windscreen, and the fairing's aft end: the heat exchanger's outlet.
        handhold(loft.point(4.0, 3.2) + Vector((0.1, 0, -0.06)), loft.point(4.0, 3.8) + Vector((0.1, 0, -0.06)), (0.35, 0, 1), stand=0.09)
        end = SPINE_END
        r0, r1 = port_lean(end["top"]) + 0.45, stbd_lean(end["top"], end["r"]) - 0.25
        box((end["f"] - 0.05, r0 - 0.12, ROOF_U + 0.18), (end["f"] + 0.02, r1 + 0.12, end["top"] - 0.12), "metal_dark", kind="hard")
        grille((end["f"] - 0.09, r0, ROOF_U + 0.28), (end["f"] - 0.05, r1, end["top"] - 0.22), 2, pitch=0.11)

        # On the roof, all on the house's centreline: a sensor dome forward, a long low intake, and
        # aft a mast like a fin, raked back, with the radar across its head.
        mr = (rp + rs) / 2
        revolve((13.6, mr, top), (0, 0, 1), [(-0.02, 0.72), (0.07, 0.72), (0.12, 0.64), (0.12, 0.0)], "metal_dark", n=28)
        ball((13.6, mr, top + 0.12), 0.56, "hull_primary", n=24, squash=0.6)
        prism([V(10.6, mr - 0.8, top - 0.02), V(6.2, mr - 0.8, top - 0.02), V(6.6, mr - 0.8, top + 0.46), V(9.2, mr - 0.8, top + 0.46)], (0, 1.6, 0), "hull_secondary", kind="plate")
        grille((6.8, mr - 0.48, top + 0.46), (8.9, mr + 0.48, top + 0.51), 0, pitch=0.14)
        cbox((6.2, mr - 0.8, top), (10.6, mr + 0.8, top + 0.46), "exterior")
        for dr in (-1.9, 1.9):
            with placed((11.9, mr + dr, top)):
                blade_antenna(0.5)
        fin = [V(5.2, mr - 0.2, top - 0.02), V(1.6, mr - 0.2, top - 0.02), V(0.1, mr - 0.2, top + 2.5), V(1.5, mr - 0.2, top + 2.5)]
        prism(fin, (0, 0.4, 0), "hull_secondary", kind="mass")
        prism([V(4.5, mr - 0.23, top + 0.25), V(2.1, mr - 0.23, top + 0.25), V(1.1, mr - 0.23, top + 1.9), V(2.25, mr - 0.23, top + 1.9)], (0, 0.46, 0), "hull_primary", kind="plate")
        box((5.6, mr - 0.5, top - 0.02), (1.2, mr + 0.5, top + 0.14), "hull_secondary", kind="plate")
        cprism(fin, (0, 0.4, 0), "exterior")
        head = V(0.8, mr, top + 2.5)
        box((head[0] - 0.75, mr - 0.26, head[2] - 0.02), (head[0] + 0.75, mr + 0.26, head[2] + 0.10), "metal_dark", kind="hard")
        box((head[0] - 0.16, mr - 1.5, head[2] + 0.16), (head[0] + 0.16, mr + 1.5, head[2] + 0.46), "hull_primary", kind="plate")      # the radar bar
        cyl(head + Vector((0, 0, 0.08)), head + Vector((0, 0, 0.18)), 0.2, "metal_dark", n=12)
        for dr in (-0.2, 0.2):
            cyl(head + Vector((-0.55, dr, 0.08)), head + Vector((-1.25, dr * 2.2, 1.35)), 0.016, "metal_dark", n=5, kind="raw")
        cyl(head + Vector((0.5, 0, 0.08)), head + Vector((0.5, 0, 0.62)), 0.03, "metal_dark", n=8)
        ball(head + Vector((0.5, 0, 0.68)), 0.10, "light_red", n=12, kind="raw")
        note_light("beacon", head + Vector((0.5, 0, 0.68)), both_sides=False)
        cbox((head[0] - 0.75, mr - 1.5, head[2]), (head[0] + 0.75, mr + 1.5, head[2] + 0.46), "exterior")


# ----------------------------------------------------------------------------------------------
# Roof, belly and sides: turret rings, girders, radiators, markings, the gangway.
# ----------------------------------------------------------------------------------------------

def turret_ring(t, base):
    """A drum with a bolted race for the game's turret to turn on. `base` is the hull surface it stands on."""
    s = t["up"][2]
    rise = abs(t["u"] - base)
    revolve((t["f"], t["r"], base), t["up"], [(-0.12, 2.05), (rise * 0.55, 1.82), (rise - 0.10, 1.46), (rise - 0.10, 1.32), (rise, 1.32), (rise, 0.0)],
            ["hull_secondary", "hull_primary", "metal_dark", "metal_dark", "metal_bare"], n=40, kind="curve")
    torus((t["f"], t["r"], t["u"] - s * 0.02), (0, 0, 1), 1.32, 0.035, "metal_dark", n=40, m=6)
    bolt_circle((t["f"], t["r"], t["u"] - s * 0.10), t["up"], 1.39, 20, size=0.026)
    cprism(ngon(1.7, min(base, t["u"]), n=10, centre=(t["f"], t["r"])), (0, 0, rise), "exterior")
    for i in range(4):
        a = math.pi / 4 + math.pi / 2 * i
        with placed((t["f"] + math.cos(a) * 1.72, t["r"] + math.sin(a) * 1.72, base + s * rise * 0.45), forward=(-math.sin(a), math.cos(a), 0)):
            box((-0.24, -0.10, -0.2), (0.24, 0.10, 0.2), "hazard", kind="hard")


def build_roof(rng):
    from carrier_rooms import GIRDER_F
    s0, sheer = SHOULDER
    with mirrored(False):
        # The hangar roof's girders show on top as strongbacks, from the spine across to the shoulder.
        for f in GIRDER_F:
            r0 = spine_foot(f) + 0.12
            prism([V(f - 0.32, r0, ROOF_U - 0.02), V(f + 0.32, r0, ROOF_U - 0.02), V(f + 0.24, r0, ROOF_U + 0.42), V(f - 0.24, r0, ROOF_U + 0.42)],
                  (0, s0 - 0.5 - r0, 0), "hull_primary", kind="plate")
            box((f - 0.42, s0 - 0.5, ROOF_U - 0.02), (f + 0.42, s0 - 0.05, ROOF_U + 0.30), "metal_dark", kind="hard")
            for r in (-2.0, 3.0, 8.0):
                box((f - 0.40, r - 0.22, ROOF_U - 0.02), (f + 0.40, r + 0.22, ROOF_U + 0.14), "metal_dark", kind="hard")
            cbox((f - 0.32, r0, ROOF_U), (f + 0.32, s0 - 0.5, ROOF_U + 0.42), "exterior")
        # Radiators let into the quarterdeck, over engineering: combs of thin fins on dark beds,
        # built in the sloping deck's own frame (local F runs up the deck from the transom).
        with placed((F_TRANSOM, 0.0, ROOF_U - QUARTER_DROP), forward=(F_QUARTER - F_TRANSOM, 0.0, QUARTER_DROP)):
            for r0, r1 in ((-9.4, -5.6), (-3.2, -0.6), (4.2, 8.0)):
                f0, f1 = 1.1, 6.1
                box((f0, r0, 0.02), (f1, r1, 0.10), "hull_secondary", kind="plate")
                count = int((r1 - r0 - 0.3) / 0.36)
                for i in range(count):
                    r = r0 + 0.25 + i * (r1 - r0 - 0.5) / max(1, count - 1)
                    prism([V(f0 + 0.25, r - 0.03, 0.08), V(f1 - 0.25, r - 0.03, 0.08), V(f1 - 0.9, r - 0.03, 0.46), V(f0 + 0.5, r - 0.03, 0.46)],
                          (0, 0.06, 0), "metal_bare" if i % 3 else "metal_dark", kind="plate")
                for f in (f0 + 1.0, (f0 + f1) / 2, f1 - 1.4):
                    box((f - 0.06, r0 + 0.1, 0.27), (f + 0.06, r1 - 0.1, 0.34), "metal_dark")
                cbox((f0, r0, 0.0), (f1, r1, 0.46), "exterior")
            # A coaming across the quarterdeck's break.
            run = math.hypot(F_QUARTER - F_TRANSOM, QUARTER_DROP)
            box((run - 0.55, SPINE_END["r"] + 0.3, 0.0), (run - 0.15, s0 - 0.5, 0.16), "hull_primary", kind="plate")
        # Turret rings: dorsal on the roof, ventral under the keel.
        turret_ring(TURRET_DORSAL, ROOF_U)
        turret_ring(TURRET_VENTRAL, KEEL_U)
        # Markings on the roof: the ship's number, a centre line, and a hazard box round the dorsal ring.
        floor_text("07", (-13.9, 5.0, ROOF_U + 0.05), (1, 0, 0), 0.5, "pad_paint", depth=0.008, sink=0.02)
        for f in (-12.0, 0.0, 6.0, 12.0):
            box((f - 1.0, 2.88, ROOF_U + 0.03), (f + 1.0, 3.12, ROOF_U + 0.058), "pad_paint", kind="raw")
        for f0, f1 in zip((-18.2,) + GIRDER_F, GIRDER_F + (18.0,)):               # a white edge line inboard of the shoulder, and the bay numbers
            box((f0 + 0.5, s0 - 1.15, ROOF_U + 0.03), (f1 - 0.5, s0 - 0.95, ROOF_U + 0.058), "pad_paint", kind="raw")
        for number, f in enumerate(BAY_F, 1):
            floor_text(str(number), (f - 1.6, s0 - 2.3, ROOF_U + 0.05), (0, -1, 0), 0.26, "pad_paint", depth=0.008, sink=0.02)
        # Roof hatches, a docking collar and vents aft of the dorsal ring.
        with placed((-16.6, -2.4, ROOF_U + 0.05)):
            revolve((0, 0, 0), (0, 0, 1), [(-0.05, 0.95), (0.10, 0.95), (0.18, 0.86), (0.18, 0.70), (-0.05, 0.70)], ["metal_dark", "metal_bare", "metal_bare", "metal_dark", "metal_dark"], n=40, loop=True)
            revolve((0, 0, 0), (0, 0, 1), [(-0.05, 0.70), (0.10, 0.70), (0.12, 0.62), (0.12, 0.0)], "hull_secondary", n=40)
            bolt_circle((0, 0, 0.10), (0, 0, 1), 0.90, 16, size=0.024)
            box((-0.5, -0.05, 0.11), (0.5, 0.05, 0.16), "metal_dark")
        # Formation light strips on the shoulders' steep facets, and a belly beacon.
        for s in (-1, 1):
            for f in (-17.0, -6.0, 14.0):
                with placed((f, s * (HALF - LEAN * 0.42), sheer + 0.42 - drop(f)), forward=(1, 0, 0), up=(0, s, LEAN)):
                    box((-1.0, -0.09, 0.03), (1.0, 0.09, 0.10), "metal_dark")
                    lamp("formation", "light_white", (-0.9, -0.05, 0.10), (0.9, 0.05, 0.11))
        ball((-10.0, 0, KEEL_U - 0.14), 0.09, "light_red", n=12, kind="raw")
        cyl((-10.0, 0, KEEL_U - 0.11), (-10.0, 0, KEEL_U - 0.02), 0.12, "metal_dark", n=14)
        note_light("beacon", (-10.0, 0, KEEL_U - 0.14), both_sides=False)
        # Keel strakes.
        for r in (-3.0, 3.0):
            prism([V(15.0, r - 0.08, KEEL_U - 0.03), V(-23.0, r - 0.08, KEEL_U - 0.03), V(-22.4, r - 0.08, KEEL_U - 0.34), V(14.0, r - 0.08, KEEL_U - 0.34)], (0, 0.16, 0), "armor_dark", kind="plate")


def build_sides(rng):
    """The port side's shutters, name and number; reaction-control clusters; navigation lights."""
    with mirrored(False):
        r = -HALF - 0.07
        for f in [x for x in breaks(-16.6, 17.0, 2.8) if abs(x - GANG_F) > 1.6]:
            with placed((f, r, DECK_B + 1.45), forward=(1, 0, 0), up=(0, -1, 0)):
                box((-0.60, -0.36, -0.03), (0.60, 0.36, 0.04), "hull_secondary", kind="plate")
                box((-0.50, -0.26, 0.035), (0.50, 0.26, 0.045), "armor_dark", kind="raw")
                for k in range(4):
                    box((-0.48, -0.23 + k * 0.12, 0.04), (0.48, -0.23 + k * 0.12 + 0.08, 0.058), "metal_dark", kind="fine")
        build_belts(rng)
        # Bay numbers on the brow over the doorway, one over each bay.
        sheer = SHOULDER[1]
        for number, f in enumerate(BAY_F, 1):                              # on the shoulder's steep facet
            text(str(number), (f, HALF - LEAN * 0.25 + 0.07, sheer + 0.25), (1, 0, 0), (0, -LEAN, 1), 0.045, "pad_paint", depth=0.012, sink=0.0)
        for s in (-1, 1):
            for f in (-25.5, 17.0):                                        # reaction-control clusters: on the steep facet, and low on the quarter
                with placed((f, s * (HALF - LEAN * 0.42 + 0.06), sheer + 0.42 - drop(f)), forward=(1, 0, 0), up=(0, s, LEAN)):
                    with scaled(1.8):
                        rcs_block()
            with placed((-25.5, s * (HALF + 0.07), 0.3), forward=(1, 0, 0), up=(0, s, 0)):
                with scaled(1.8):
                    rcs_block()
        # A rub rail along each side above the boot-topping.
        pipe([V(F_TRANSOM + 0.5, -HALF - 0.10, 0.95), V(GANG_PLAT[0][0] - 0.3, -HALF - 0.10, 0.95)], 0.07, "metal_dark", n=8)
        pipe([V(GANG_PLAT[0][1] + 0.4, -HALF - 0.10, 0.95), V(F_SHOULDER - 0.5, -HALF - 0.10, 0.95)], 0.07, "metal_dark", n=8)
        pipe([V(F_TRANSOM + 0.5, HALF + 0.10, 0.95), V(-HANGAR_F - 0.9, HALF + 0.10, 0.95)], 0.07, "metal_dark", n=8)


def build_gangway():
    """Outside the lobby's port door: a platform, and an accommodation ladder down the ship's
    side to the ground (it descends aft), both with rails."""
    from carrier_rooms import rail
    (p0, p1), (q0, q1) = GANG_PLAT
    rise = GEAR / GANG_RISERS
    going = 0.28
    run = (GANG_RISERS - 1) * going
    a, b = GANG_R
    with mirrored(False):
        box((p0, q0, -0.10), (p1, q1 + 0.05, -0.035), "metal_dark", kind="hard")
        box((p0 + 0.02, q0 + 0.02, -0.035), (p1 - 0.02, q1, 0.0), "floor_grate", kind="floor")
        cbox((p0, q0, -0.25), (p1, q1 + 0.4, 0.0), "floor")
        for f in (p0 + 0.12, p1 - 0.12):                                    # brackets back to the hull
            prism([V(f - 0.05, q1, -0.10), V(f - 0.05, q0 + 0.1, -0.10), V(f - 0.05, q1, -1.0)], (0.10, 0, 0), "metal_dark", kind="hard")
        rail([V(p1 - 0.04, q1 - 0.05, 0.0), V(p1 - 0.04, q0 + 0.04, 0.0), V(p0 + 0.04, q0 + 0.04, 0.0)])
        # The ladder: stringers, treads, a rail each side; a ramp in the collision model.
        with placed((p0, (a + b) / 2, 0.0), forward=(-1, 0, 0)):
            h = (b - a) / 2
            for y in (-h + 0.03, h - 0.03):
                bar(V(-0.05, y, -0.14), V(run - 0.12, y, -GEAR + 0.21), 0.05, 0.28, "metal_dark", kind="trim")
                pipe([V(0.0, y, 1.0), V(run, y, -GEAR + 1.0), V(run + 0.25, y, -GEAR + 0.9), V(run + 0.25, y, -GEAR)], 0.022, "metal_bare", n=8)
                for t in (0.0, 0.33, 0.66, 1.0):
                    x = run * t
                    pipe([V(x, y, -GEAR * t + 1.0), V(x, y, max(-GEAR * t - 0.05, -GEAR))], 0.016, "metal_dark", n=6, kind="raw")
            for k in range(GANG_RISERS - 1):
                x, u = k * going, -(k + 1) * rise
                box((x - 0.01, -h + 0.06, u - 0.035), (x + going + 0.02, h - 0.06, u), "floor_grate", kind="floor")
                box((x - 0.012, -h + 0.06, u - 0.012), (x + 0.03, h - 0.06, u + 0.004), "hazard", kind="raw")
            box((run - 0.1, -h - 0.1, -GEAR), (run + 0.5, h + 0.1, -GEAR + 0.05), "metal_dark", kind="hard")           # foot plate
            chexa([V(0.0, -h, -0.25), V(0.0, h, -0.25), V(0.0, h, 0.0), V(0.0, -h, 0.0),
                   V(run, -h, -GEAR - 0.25), V(run, h, -GEAR - 0.25), V(run, h, -GEAR), V(run, -h, -GEAR)], "floor")
            for y in (-h - 0.03, h - 0.02):
                chexa([V(0.0, y, 0.0), V(0.0, y + 0.05, 0.0), V(0.0, y + 0.05, 1.0), V(0.0, y, 1.0),
                       V(run, y, -GEAR), V(run, y + 0.05, -GEAR), V(run, y + 0.05, -GEAR + 1.0), V(run, y, -GEAR + 1.0)], "wall")
        # A light over the door, and the lettering beside it.
        f = DOORS["gangway"]["at"][0]
        box((f - 0.5, -HALF - 0.16, DOOR_H + 0.36), (f + 0.5, -HALF - 0.05, DOOR_H + 0.50), "metal_dark", kind="hard")
        lamp("gangway", "light_white", (f - 0.44, -HALF - 0.14, DOOR_H + 0.352), (f + 0.44, -HALF - 0.07, DOOR_H + 0.36))
    NOTES["ramp"] = {"kind": "accommodation ladder down the port side from the lobby door", "head": [p0, round((a + b) / 2, 3), 0.0],
                     "foot": [round(GANG_FOOT_F, 3), round((a + b) / 2, 3), -GEAR], "width": round(b - a, 2), "risers": GANG_RISERS, "rise_m": round(rise, 3),
                     "going_m": going, "note": "modelled lowered, part of the one mesh; steps in the mesh, a ramp in the collision model"}


def build_hull():
    rng = random.Random(11)
    with section("midbody"):
        build_midbody(rng)
    with section("bow"):
        build_bow(rng)
        build_bow_ridge()
        build_bow_numbers()
    with section("engines"):
        build_engines()
    with section("gear"):
        build_blisters(rng)
        build_gear()
    with section("island"):
        build_island(random.Random(12))
    with section("roof"):
        build_roof(rng)
    with section("sides"):
        build_sides(rng)
    with section("gangway"):
        build_gangway()


def belt_panel(f0, f1, side, slot, rng):
    """One slab of applique armour on a side: a long plate with clipped corners, standing proud of the strakes."""
    u0, u1, proud = BELT
    r = side * (HALF + 0.03)
    c = 0.28
    outline = [V(f0 + c, r, u0), V(f1 - c, r, u0), V(f1, r, u0 + c), V(f1, r, u1 - c), V(f1 - c, r, u1), V(f0 + c, r, u1), V(f0, r, u1 - c), V(f0, r, u0 + c)]
    prism(outline, (0, side * proud, 0), slot, kind="plate")
    face = r + side * proud
    for f in (f0 + 0.35, f1 - 0.35):
        for u in (u0 + 0.35, (u0 + u1) / 2, u1 - 0.35):
            fastener((f, face, u), (0, side, 0), radius=0.035)
    if rng.random() < 0.5 and f1 - f0 > 3.0:
        fm = (f0 + f1) / 2 + rng.uniform(-0.8, 0.8)
        grille((fm - 0.5, min(face, face + side * 0.03), u0 + 0.45), (fm + 0.5, max(face, face + side * 0.03), u0 + 1.0), 2, pitch=0.09)


def build_belts(rng):
    """Belt armour along the port side (broken at the gangway) and on the starboard quarter, with
    the ship's name and number lettered on it."""
    u0, u1, proud = BELT
    runs = [(-1, -26.3, GANG_FOOT_F - 1.2, 3), (-1, GANG_PLAT[0][1] + 1.0, F_SHOULDER - 0.8, 3), (1, -26.3, -HANGAR_F - 0.9, 1)]
    for side, a, b, count in runs:
        step = (b - a) / count
        for k in range(count):
            dark = (side < 0 and k == count - 1 and a < -20)
            belt_panel(a + k * step + 0.10, a + (k + 1) * step - 0.10, side, "hull_secondary" if dark else "hull_primary", rng)
        cbox((a, side * HALF, u0), (b, side * (HALF + proud + 0.03), u1), "exterior")
    face = HALF + 0.03 + proud + 0.004
    text("BASTION", (-16.55, -face, 2.25), (-1, 0, 0), (0, 0, 1), 0.14, "decal_dark", depth=0.012, sink=0.0)
    text("CVL-07", (-16.55, -face, 1.65), (-1, 0, 0), (0, 0, 1), 0.06, "decal_dark", depth=0.012, sink=0.0)
    text("BASTION", (-22.7, face, 2.25), (1, 0, 0), (0, 0, 1), 0.14, "decal_dark", depth=0.012, sink=0.0)
    text("CVL-07", (-22.7, face, 1.65), (1, 0, 0), (0, 0, 1), 0.06, "decal_dark", depth=0.012, sink=0.0)
    text("07", (10.0, -face, 1.85), (-1, 0, 0), (0, 0, 1), 0.22, "decal_dark", depth=0.012, sink=0.0)


def build_blisters(rng):
    """The gear blisters: a faired pod on the bilge over each main leg, both sides."""
    full = [(9.9, KEEL_U - 0.02), (10.5, BLISTER_U), (12.75, BLISTER_U), (13.2, -1.30), (13.2, -0.55), (12.45, -0.12)]
    cr, cu = 11.9, -0.75
    small = [(cr + (r - cr) * 0.72, cu + (u - cu) * 0.45) for r, u in full]
    how = dict(kind="curve", max_size=2.6, min_size=0.9, heights=(0.035, 0.045), gap=0.02, chamfers=0.0, bolts=0.0, details=0.1)
    with mirrored(True):
        for f, r in MAIN_GEAR:
            rings = [[V(x, a, b) for a, b in ring] for x, ring in ((f - 4.3, small), (f - 3.3, full), (f + 2.6, full), (f + 3.6, small))]
            loft_solid(rings, "armor_dark")
            loft = Loft(rings)
            armor(loft, (0, 3, 0, 2), rng, "armor_dark", **how)
            armor(loft, (0, 3, 2, 5), rng, "hull_secondary", **how)
            cbox((f - 3.8, 10.2, BLISTER_U), (f + 3.1, 13.2, -0.3), "exterior")


def build_bow_numbers():
    """The ship's number, large, on both bows."""
    f0, f1 = 23.3, 26.9
    w0, w1 = bow_section(f0)[0], bow_section(f1)[0]
    mid = ((f0 + f1) / 2, (w0 + w1) / 2 + 0.085)
    with mirrored(True):                                              # the rub rail carries on round the bows
        pipe([V(f, bow_section(f)[0] + 0.10, 0.95) for f in (F_SHOULDER + 0.3, 22.6, 27.2)], 0.07, "metal_dark", n=8)
        for f in (20.4, 21.6):                                         # and a pair of hawse vents under the stripe
            with placed((f, bow_section(f)[0] + 0.07, 4.55), forward=(4.0, bow_section(f + 2.0)[0] - bow_section(f - 2.0)[0], 0.0), up=(0, 1, 0)):
                box((-0.42, -0.30, -0.03), (0.42, 0.30, 0.04), "hull_secondary", kind="plate")
                for k in range(4):
                    box((-0.34, -0.22 + k * 0.115, 0.035), (0.34, -0.22 + k * 0.115 + 0.07, 0.055), "metal_dark", kind="fine")
    with mirrored(False):
        text("07", (mid[0], mid[1], 2.3), (f1 - f0, w1 - w0, 0.0), (0, 0, 1), 0.27, "decal_dark", depth=0.012, sink=0.03)
        text("07", (mid[0], -mid[1], 2.3), (f0 - f1, w1 - w0, 0.0), (0, 0, 1), 0.27, "decal_dark", depth=0.012, sink=0.03)


def build_bow_ridge():
    """A vent trunk on the centreline of the forecastle."""
    with mirrored(False):
        for f0, f1 in ((19.2, 22.0),):
            box((f0, -0.45, bow_section(f1)[2] - 0.05), (f1, 0.45, bow_section(f0)[2] + 0.22), "hull_secondary", kind="plate")
            grille((f0 + 0.3, -0.32, bow_section(f0)[2] + 0.22), (f1 - 0.3, 0.32, bow_section(f0)[2] + 0.27), 0, pitch=0.14)
