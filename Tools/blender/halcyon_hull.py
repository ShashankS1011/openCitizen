"""The Halcyon's hull: one shell from the stern to the chin under the windscreen, its plating and its glazing.

The hull is a single loft. Every station is a ring of 14 points up the right-hand side, from the
keel centreline to the roof centreline (the left is its mirror image):

     0 keel centre   1 keel edge   2 bilge   3 lower side   4 top of the lower hull
     5 chine (the outer edge of the upper hull's underside)   6 belt   7 sill
     8..12 the arch of the upper side and roof   13 roof centre

A handful of key rings are drawn by hand (HULL_KEYS); the stations between are interpolated so the
form flows (monotone cubics: flats stay flat, nothing overshoots). The shell has thickness: an
outer skin, an inner skin 15 cm inside it, joined round the openings (the bridge glazing, and the
ramp well in the upswept underside of the tail). Armour plates stand on the outer skin with dark
gaps between them, as on the Wyvern, but they wrap the form in long strakes.

The ship has no nose: the bridge windscreen is its front. Under the foot of the glass (the cowl)
the hull closes at once in a plain rounded chin, half a metre deep: the cowl's own section drawn
in to a stem on the centreline, round in plan and round in profile, so the strakes of plating (and
the orange cheek stripe) run round the front and meet their other halves. The head used to run on
to a needle-tipped beak five metres long. That older form is still worked out (WAS_KEYS): the hull
from the cowl aft is taken from it unchanged, and its plating is cut exactly as it was and simply
stopped at the cowl, so the bridge, its windows and all that is fitted to them are where they
always were.
"""

from halcyon_kit import *                                        # noqa: F401,F403
from halcyon_plan import *                                       # noqa: F401,F403

K = 14                      # points in a half ring
SKIN = 0.15                 # thickness of the shell
GLASS_LIFT, GLASS_THICK = 0.012, 0.030
TURNS = (0.0, 15.0, 30.0, 45.0, 60.0, 75.0, 90.0)


def upper(width, belt_u, sill_u, top_u, power):
    """Ring points 6 to 13: the belt, the sill, and the arch from the sill over to the roof centre."""
    points = [(width, belt_u)]
    e = 2.0 / power
    for turn in TURNS:
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        points.append((width * c ** e if turn < 90.0 else 0.0, sill_u + (top_u - sill_u) * s ** e))
    return points


def belly(width, belt_u, keel_u, power):
    """Ring points 0 to 5 for a section with no keel: a rounded underside from the centreline out to the belt."""
    e = 2.0 / power
    points = []
    for turn in (90.0, 72.0, 54.0, 36.0, 20.0, 7.0):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        points.append((width * c ** e if turn < 90.0 else 0.0, belt_u - (belt_u - keel_u) * s ** e))
    return points


KEEL = [(0.0, -3.75), (2.72, -3.75), (3.45, -3.35), (3.75, -2.20), (3.72, -0.62)]       # the lower hull amidships (points 0 to 4)
HOUSE_UP = upper(8.40, 0.30, 1.40, 3.40, 3.5)
NECK = belly(2.30, 0.20, -0.80, 3.0) + upper(2.30, 0.20, 1.00, 2.82, 4.0)
HEAD = belly(3.00, 0.10, -1.45, 2.6) + upper(3.00, 0.10, 0.95, 3.10, 2.6)
COWL = belly(1.30, 0.15, -0.85, 2.4) + upper(1.30, 0.15, 0.72, 0.86, 2.6)
BEAK = belly(0.60, -0.05, -0.55, 2.2) + upper(0.60, -0.05, 0.08, 0.18, 2.4)        # (the old needle beak: WAS_KEYS only)


def body_width(f):
    """The upper hull widens steadily from the shoulders of the neck back to the engine house."""
    return lerp(4.45, 3.70, (f - F_SHOULDER_AFT) / (F_BODY_FWD - F_SHOULDER_AFT))


def body(f, lower):
    width = body_width(f)
    top = lerp(3.48, 3.26, (f - F_SHOULDER_AFT) / (F_BODY_FWD - F_SHOULDER_AFT))
    return lower + [(max(width - 0.10, lower[-1][0] + 0.12), -0.35)] + upper(width, 0.20, 1.00, top, 3.5)


# (name, F, ring, is it a corner?) from the stern forward. A ring of two numbers is a single point.
HULL_KEYS = [
    ("cap_aft", TAIL_END - 0.03, (0.0, 1.4), True),
    ("stern", TAIL_END, [(0.0, TAIL_UNDER), (2.72, TAIL_UNDER), (3.20, -0.69), (3.50, -0.66), (3.72, -0.62), (8.20, -0.45)] + HOUSE_UP, True),
    ("hinge", F_HINGE, KEEL + [(8.20, -0.45)] + HOUSE_UP, True),
    ("house", F_HOUSE, KEEL + [(8.20, -0.45)] + HOUSE_UP, False),
    ("shoulder_aft", F_SHOULDER_AFT, body(F_SHOULDER_AFT, KEEL), False),
    ("breast", F_BREAST, body(F_BREAST, KEEL), False),
    ("breast_mid", 7.4, body(7.4, [(0.0, -3.20), (1.60, -3.20), (2.50, -2.85), (3.00, -2.00), (3.30, -0.62)]), False),
    ("body_fwd", F_BODY_FWD, body(F_BODY_FWD, [(0.0, -2.45), (1.00, -2.45), (1.80, -2.20), (2.40, -1.60), (2.80, -0.75)]), False),
    ("neck", F_NECK, NECK, False),
    ("neck_fwd", F_NECK_FWD, NECK, False),
    ("head", F_HEAD, HEAD, False),
    ("bow", F_BOW, HEAD, False),
    ("cowl", F_COWL, COWL, False),
]
# The hull as it was with the long beak. Nothing is built from it, but the hull from the cowl aft
# is copied from it and the plating is cut into panels as it was on it (see Shell and build_plating).
WAS_KEYS = HULL_KEYS + [("beak", 23.3, BEAK, False), ("tip", 25.6, (0.0, -0.33), True)]

# The chin: the cowl's section drawn in to a stem (an upright line on the centreline) over
# CHIN_LENGTH. Its width falls away as a blunt ellipse does, and its depth closes with the square
# of that width: so it is round from above and from the side, and from in front every strake that
# runs round it is a level arch (were the depth to close in step with the width, they would be
# straight lines meeting in a V on the centreline, and the chin would look like a prow).
CHIN_LENGTH = F_TIP - F_COWL
CHIN_AT = (0.15, 0.26, 0.335, 0.38, 0.41, 0.418)    # stations between the cowl and the stem (metres ahead of the cowl)
STEM_U = (-0.30, 0.56)                       # the foot and the head of the stem


def chin_ring(ahead):
    s = min(ahead / CHIN_LENGTH, 1.0)
    wide = max(1.0 - s ** 2.6, 0.0) ** (1 / 2.6)
    closed = 1.0 - wide * wide
    keel, roof = COWL[0][1], COWL[-1][1]
    return [(r * wide, lerp(u, lerp(STEM_U[0], STEM_U[1], (u - keel) / (roof - keel)), closed)) for r, u in COWL]


HULL_KEYS = HULL_KEYS + [("chin_%d" % (n + 1), F_COWL + ahead, chin_ring(ahead), True) for n, ahead in enumerate(CHIN_AT)]
HULL_KEYS.append(("stem", F_TIP, chin_ring(CHIN_LENGTH), True))
FORCED = {"well_end": RAMP_WELL_END, "win_aft": 15.0}            # stations that must exist: the edges of openings
FINE = {"house", "breast", "breast_mid", "body_fwd", "neck_fwd", "bow", "cowl"}
MEDIUM = {"house"}     # key segments (named by their aft key) sampled closely
# The chin's stations are its keys, with none between.
CUTS = {name: 1 for name in ["cowl"] + ["chin_%d" % (n + 1) for n in range(len(CHIN_AT))]}


def pchip(xs, ys, corners):
    """Tangents for a monotone cubic through (xs, ys): returns (left, right) tangent at every key."""
    n = len(xs)
    d = [(ys[k + 1] - ys[k]) / (xs[k + 1] - xs[k]) for k in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = d[0], d[-1]
    for k in range(1, n - 1):
        if d[k - 1] * d[k] > 0.0:
            h0, h1 = xs[k] - xs[k - 1], xs[k + 1] - xs[k]
            w1, w2 = 2 * h1 + h0, h1 + 2 * h0
            m[k] = (w1 + w2) / (w1 / d[k - 1] + w2 / d[k])
    left = [d[k - 1] if (corners[k] and k > 0) else m[k] for k in range(n)]
    right = [d[k] if (corners[k] and k < n - 1) else m[k] for k in range(n)]
    return left, right


class Shell:
    def __init__(self, keys=None, was=None):
        """`was`: an older form of the same hull, the same as far forward as the cowl. Every
        station up to the cowl is taken from it as it stands."""
        keys = keys or HULL_KEYS
        cuts = {} if keys is WAS_KEYS else CUTS
        self.was = was
        self.key_f = [key[1] for key in keys]
        rings = [[tuple(key[2])] * K if len(key[2]) == 2 and not isinstance(key[2][0], tuple) else list(key[2]) for key in keys]
        self.is_point = [len(key[2]) == 2 and not isinstance(key[2][0], tuple) for key in keys]
        corners = [key[3] for key in keys]
        for ring in rings:
            assert len(ring) == K, len(ring)
        # Tangents for every coordinate of every ring point.
        self.curves = []
        for j in range(K):
            for axis in (0, 1):
                ys = [ring[j][axis] for ring in rings]
                self.curves.append((ys, *pchip(self.key_f, ys, corners)))
        # The stations: every key and forced station, and enough between.
        breaks = sorted([(key[1], key[0]) for key in keys] + [(f, name) for name, f in FORCED.items()])
        self.fs, self.S = [], {}
        for (f0, name0), (f1, _) in zip(breaks, breaks[1:]):
            aft_key = max((key for key in keys if key[1] <= f0 + 1e-9), key=lambda key: key[1])[0]
            step = 0.46 if aft_key in MEDIUM else 0.62 if aft_key in FINE else 1.35
            count = cuts.get(name0) or max(1, int(math.ceil((f1 - f0) / step - 1e-6)))
            self.S[name0] = len(self.fs)
            self.fs += [f0 + (f1 - f0) * i / count for i in range(count)]
        self.S[breaks[-1][1]] = len(self.fs)
        self.fs.append(breaks[-1][0])
        self.count = len(self.fs)
        self.point_station = [any(abs(f - kf) < 1e-9 and point for kf, point in zip(self.key_f, self.is_point)) for f in self.fs]
        self.rings2d = [self.ring_at(f) for f in self.fs]
        self.outer_rings = [[V(f, r, u) for r, u in ring] for f, ring in zip(self.fs, self.rings2d)]
        kept = 0
        if was is not None:
            kept = self.S["cowl"] + 1
            assert kept == was.S["cowl"] + 1 and all(abs(a - b) < 1e-9 for a, b in zip(self.fs[:kept], was.fs[:kept]))
            self.rings2d[:kept] = [list(ring) for ring in was.rings2d[:kept]]
            self.outer_rings[:kept] = [[p.copy() for p in ring] for ring in was.outer_rings[:kept]]
        self.outer = HullLoft(self.outer_rings)
        # Does the hull end in a stem (its last ring an upright line on the centreline, where the
        # two sides meet) and not in a point?
        self.stem = not self.point_station[-1] and all(abs(p[1]) < 1e-9 for p in self.outer_rings[-1])
        self.inner_rings = []
        for i in range(self.count):
            if i < kept:
                self.inner_rings.append([p.copy() for p in was.inner_rings[i]])
                continue
            ring = []
            for j in range(K):
                p = self.outer_rings[i][j]
                if self.point_station[i] or (self.stem and i == self.count - 1):
                    ring.append(p + Vector((SKIN if i == 0 else -SKIN, 0.0, 0.0)))
                    continue
                n = self.outer.normal(float(i), float(j))
                if j in (0, K - 1):
                    n = Vector((n[0], 0.0, n[2]))
                q = p - n * SKIN
                ring.append(Vector((q[0], max(q[1], 0.0), q[2])))      # (never across the centreline, however narrow the hull)
            self.inner_rings.append(ring)
        self.inner = HullLoft(self.inner_rings, inward=True)
        self.open = {}              # (station, ring cell): what the opening is ("glass" or "ramp")

    def ring_at(self, f):
        """The ring at any F: [(r, u)] * 14."""
        xs = self.key_f
        k = max(0, min(len(xs) - 2, max(i for i in range(len(xs)) if xs[i] <= f + 1e-9) if f >= xs[0] else 0))
        h = xs[k + 1] - xs[k]
        t = min(max((f - xs[k]) / h, 0.0), 1.0)
        h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
        values = [ys[k] * h00 + h * right[k] * h10 + ys[k + 1] * h01 + h * left[k + 1] * h11 for ys, left, right in self.curves]
        return [(max(values[2 * j], 0.0) if j not in (0, K - 1) else 0.0, values[2 * j + 1]) for j in range(K)]

    def station(self, f):
        """The (fractional) station number of F."""
        for i in range(self.count - 1):
            if f <= self.fs[i + 1]:
                return i + min(max((f - self.fs[i]) / (self.fs[i + 1] - self.fs[i]), 0.0), 1.0)
        return float(self.count - 1)

    def section(self, f, inner=False):
        """The right-hand half section at F as [(r, u)], from the built rings."""
        a = self.station(f)
        i = min(int(a), self.count - 2)
        t = a - i
        rings = self.inner_rings if inner else self.outer_rings
        return [(lerp(p[1], q[1], t), lerp(p[2], q[2], t)) for p, q in zip(rings[i], rings[i + 1])]

    def half_width(self, f, u, inner=False):
        """How far from the centreline the skin is at (F, U): the outermost crossing, or 0."""
        ring = self.section(f, inner)
        best = 0.0
        for (r0, u0), (r1, u1) in zip(ring, ring[1:]):
            if (u0 - u) * (u1 - u) <= 0.0 and abs(u1 - u0) > 1e-9:
                best = max(best, lerp(r0, r1, (u - u0) / (u1 - u0)))
        return best

    def top(self, f, r=0.0, inner=False):
        """The height of the roof at (F, R)."""
        ring = self.section(f, inner)
        best = None
        for (r0, u0), (r1, u1) in zip(ring[6:], ring[7:]):
            if (r0 - r) * (r1 - r) <= 0.0 and abs(r1 - r0) > 1e-9:
                u = lerp(u0, u1, (r - r0) / (r1 - r0))
                best = u if best is None else max(best, u)
        return ring[-1][1] if best is None else best

    def bottom(self, f, r=0.0):
        ring = self.section(f)
        best = None
        for (r0, u0), (r1, u1) in zip(ring[:6], ring[1:7]):
            if (r0 - r) * (r1 - r) <= 0.0 and abs(r1 - r0) > 1e-9:
                u = lerp(u0, u1, (r - r0) / (r1 - r0))
                best = u if best is None else min(best, u)
        return ring[0][1] if best is None else best

    def outline(self, f, inner=True, inset=0.0, u_min=None):
        """The whole section at F as a closed outline of V(f, r, u), pulled in by `inset`."""
        half = self.section(f, inner)
        if u_min is not None:
            half = [(r, max(u, u_min)) for r, u in half]
        centre_u = (half[0][1] + half[-1][1]) / 2
        if inset:
            pulled = []
            for r, u in half:
                d = Vector((r, u - centre_u))
                length = max(d.length, 1e-6)
                pulled.append((r * max(0.0, 1 - inset / length), centre_u + (u - centre_u) * max(0.0, 1 - inset / length)))
            half = pulled
        return [V(f, r, u) for r, u in half] + [V(f, -r, u) for r, u in reversed(half[1:-1])]

    def margin(self, f, r, u):
        """How far inside the inner skin the point is, measured sideways (negative: it pokes out)."""
        return self.half_width(f, u, inner=True) - abs(r)

    # -- building -----------------------------------------------------------------------------

    def open_cells(self, a0, a1, b0, b1, what):
        for i in range(a0, a1):
            for j in range(b0, b1):
                self.open[(i, j)] = what

    def build(self):
        """The shell as one closed solid for the right-hand side (it is mirrored and welded)."""
        S = self.count
        index = lambda i, j, layer: layer * S * K + i * K + (0 if self.point_station[i] else j)
        points = [p for ring in self.outer_rings for p in ring] + [p for ring in self.inner_rings for p in ring]
        inside = lambda i: "interior_panel" if self.fs[i] >= F_NECK_FWD - 0.01 else "interior_dark"
        faces, slots = [], []

        def add(face, slot):
            clean = [v for n, v in enumerate(face) if v != face[n - 1]]
            if len(set(clean)) >= 3:
                faces.append(clean)
                slots.append(slot)

        for i in range(S - 1):
            for j in range(K - 1):
                if (i, j) in self.open:
                    continue
                for layer, slot in ((0, "armor_dark"), (1, inside(i))):
                    add([index(i, j, layer), index(i + 1, j, layer), index(i + 1, j + 1, layer), index(i, j + 1, layer)], slot)
                edges = (((i - 1, j), (i, j), (i, j + 1)), ((i + 1, j), (i + 1, j), (i + 1, j + 1)),
                         ((i, j - 1), (i, j), (i + 1, j)), ((i, j + 1), (i, j + 1), (i + 1, j + 1)))
                for (ni, nj), (ia, ja), (ib, jb) in edges:
                    if nj < 0 or nj >= K - 1:
                        continue                                    # the centreline: the mirror image joins on here
                    if ni >= S - 1 and self.stem:
                        continue                                    # the stem: the two sides close on each other
                    if (ni, nj) in self.open or ni < 0 or ni >= S - 1:
                        add([index(ia, ja, 0), index(ib, jb, 0), index(ib, jb, 1), index(ia, ja, 1)], "metal_dark")
        with mirrored(True):
            emit("shell", points, faces, slots)

    def collide(self):
        """The outer skin, thinned out, for the collision model (windows closed, ramp well open)."""
        named = set(self.S.values())
        stations = [i for i in range(self.count) if i in named or i % 2 == 0]
        rings = [0, 1, 2, 3, 4, 5, 6, 7, 9, 11, 13]
        points = [self.outer_rings[i][j] for i in stations for j in rings]
        faces = []
        for a, (i0, i1) in enumerate(zip(stations, stations[1:])):
            for b, (j0, j1) in enumerate(zip(rings, rings[1:])):
                if all(self.open.get((i, j)) == "ramp" for i in range(i0, i1) for j in range(j0, j1)):
                    continue
                quad = [a * len(rings) + b, (a + 1) * len(rings) + b, (a + 1) * len(rings) + b + 1, a * len(rings) + b + 1]
                if len({tuple(round(c, 4) for c in points[q]) for q in quad}) >= 3:
                    faces.append(quad)
        with mirrored(True):
            cmesh(points, faces, "exterior")

    def full_ring(self, i, lift=0.0):
        """The whole ring at station i (both sides), lifted off the skin."""
        half = [self.outer_rings[i][j] + self.outer.normal(float(i), float(j)) * lift for j in range(K)]
        half[0], half[-1] = Vector((half[0][0], 0.0, half[0][2])), Vector((half[-1][0], 0.0, half[-1][2]))
        return half + [Vector((p[0], -p[1], p[2])) for p in reversed(half[1:-1])]


# ----------------------------------------------------------------------------------------------
# Plating.
# ----------------------------------------------------------------------------------------------

def paint(point, normal, rng):
    """Colour blocking by where a plate is: dark undersides and keel, an orange breast, pale sides and roof."""
    f, r, u = point
    roll = rng.random()
    if normal[2] < -0.6:
        return "armor_dark"
    if u < -0.55 and f < 10.8:
        if f > 5.7 and normal[0] > 0.10:
            return "hull_accent"
        return "hull_secondary"
    return "hull_secondary" if roll < 0.06 else "hull_primary"


def build_plating(shell):
    S = shell.S
    rng = random.Random(11)
    # The strakes are laid on the hull as it was with the long beak, which is this hull as far
    # forward as the cowl, and cut into panels exactly as they were; but every plate stops at the
    # cowl, and whatever was fitted to a plate ahead of it is dropped (see halcyon_kit.plate and
    # bucket). So nothing aft of the cowl has moved. The chin has plating of its own: build_chin.
    outer = shell.was.outer
    outer.ends_at = S["cowl"]
    Context.ends_f = F_COWL - 0.25
    first, last = S["stern"], shell.was.S["tip"] - 2
    sa = lambda a, b, metres: step_a(outer, a, b, metres)
    near = lambda p: p[2] < -1.0 and -19.0 < p[0] < 8.0          # bolts only where somebody walks past the plate
    big = dict(kind="curve", max_size=4.4, min_size=1.6, heights=(0.04, 0.05, 0.07), gap=0.022, chamfers=0.0, bolts=0.25, details=0.14, seen=near)
    mid = dict(kind="curve", max_size=3.4, min_size=1.15, heights=(0.035, 0.045, 0.06), gap=0.02, chamfers=0.0, bolts=0.25, details=0.18, seen=near)
    with mirrored(True):
        # The bottom: dark slabs. The ramp well is left open.
        armor(outer, (first, S["well_end"], 0, 2), rng, "armor_dark", **big)
        armor(outer, (S["well_end"], S["hinge"], 1, 2), rng, "armor_dark", **big)
        armor(outer, (S["hinge"], last, 0, 2), rng, paint, vents=0.012, **big)
        # Lower sides, and the underside of the upper hull where it overhangs them.
        armor(outer, (first, last, 2, 4), rng, paint, **mid)
        armor(outer, (first, S["shoulder_aft"], 4, 5), rng, "armor_dark", vents=0.015, **big)
        armor(outer, (S["shoulder_aft"], last, 4, 5), rng, paint, **mid)
        # The sheer strake: a dark belt from the stern to the shoulders of the neck, pale on the head.
        for a in range(first, S["neck"]):
            plate(outer, (a, a + 1, 5.06, 5.94), "hull_secondary", height=0.055, gap=0.012, kind="curve")
        armor(outer, (S["neck"], last, 5, 6), rng, paint, **mid)
        # Sides up to the sill.
        armor(outer, (first, S["win_aft"] - 1, 6, 7), rng, paint, vents=0.012, **mid)
        armor(outer, (S["win_aft"] - 1, S["cowl"], 6.24, 6.78), rng, paint, **mid)
        for a in range(S["win_aft"] - 1, S["cowl"]):                 # the cheek stripe under the bridge windows
            plate(outer, (a, a + 1, 6.03, 6.21), "hull_accent", height=0.05, gap=0.012, kind="curve")
        armor(outer, (sa(S["cowl"], 6, 0.29), last, 6, 7), rng, paint, **mid)
        # The window band: pale on the body, a dark visor round the glazing from the neck forward.
        armor(outer, (first, S["neck"], 7, 9), rng, paint, **mid)
        armor(outer, (S["neck"], sa(S["win_aft"], 8, -0.17), 7, 9), rng, "hull_secondary", **mid)
        # Roof. (The glazing takes its place from the bow frame to the cowl.)
        armor(outer, (first, S["house"], 9, 13), rng, paint, vents=0.015, **big)
        armor(outer, (S["house"], sa(S["win_aft"], 9, -0.18), 9, 13), rng, paint, **mid)
        armor(outer, (sa(S["win_aft"], 9, -0.18), sa(S["bow"], 11, -0.085), 9.33, 13), rng, paint, **mid)
        armor(outer, (sa(S["cowl"], 10, 0.27), last, 7, 13), rng, "hull_primary", **mid)
    Context.ends_f = None
    with mirrored(False):
        # The transom: the back face of the engine house between the engines.
        ring = [Vector((TAIL_END + 0.05, p[1], p[2])) for p in shell.outline(TAIL_END, inner=False, inset=0.14)]
        prism(ring, (-0.12, 0, 0), "hull_secondary", kind="plate")


def build_chin(shell):
    """The plating of the chin. Every strake that comes forward along the head carries on round
    the front as one piece and meets itself on the other side: the dark keel, the pale sides, the
    orange cheek stripe, and on top the lip under the foot of the windscreen, which is the cowl
    frame itself run on to the stem. Nothing stands on the chin: no cap, no window, no probe."""
    S, outer = shell.S, shell.outer
    cowl, stem = S["cowl"], S["stem"]
    stations = [float(i) for i in range(cowl + 1, stem + 1)]

    def lifted(a, b, height, bounds):
        p = outer.point(a, b) + outer.normal(a, b, bounds) * height
        return Vector((p[0], 0.0 if a >= stem - 1e-6 else max(p[1], 0.0), p[2]))

    def round_the_front(b0, b1, slot, top, start=0.10):
        """One band from the cowl on the right-hand side, round the stem, to the cowl on the left."""
        a_values = [cowl + start] + stations
        b_values = grid_values(b0, b1)
        bounds = (a_values[0], float(stem), b0, b1)
        layers = []
        for height in (top, -0.04):
            layer = []
            for b in b_values:
                line = [lifted(a, b, height, bounds) for a in a_values]
                layer.append(line + [Vector((p[0], -p[1], p[2])) for p in reversed(line[:-1])])
            layers.append(layer)
        grid_solid(layers[0], layers[1], slot, "curve")

    def across_the_middle(rows, slot, top):
        """A patch that lies across the centreline and runs to the stem: every row ends on the
        centreline and the last row is the stem itself. It is one solid, both sides, with the
        points on the centreline shared between them."""
        a_all, b_all = [a for row in rows for a, _ in row], [b for row in rows for _, b in row]
        bounds = (min(a_all), float(stem), min(b_all), max(b_all))
        layers = [[[lifted(a, b, height, bounds) for a, b in row] for row in rows] for height in (top, -0.04)]
        count, across = len(rows), len(rows[0])
        points, numbers = [], {}

        def at(layer, i, j, side):
            middle = i == count - 1 or j == across - 1
            key = (layer, i, j, 1 if middle else side)
            if key not in numbers:
                p = layers[layer][i][j]
                numbers[key] = len(points)
                points.append(Vector((p[0], 0.0 if middle else side * p[1], p[2])))
            return numbers[key]

        faces = []
        for side in (1, -1):
            for layer in (0, 1):
                faces += [[at(layer, i, j, side), at(layer, i, j + 1, side), at(layer, i + 1, j + 1, side), at(layer, i + 1, j, side)]
                          for i in range(count - 1) for j in range(across - 1)]
            faces += [[at(0, 0, j, side), at(0, 0, j + 1, side), at(1, 0, j + 1, side), at(1, 0, j, side)] for j in range(across - 1)]
            faces += [[at(0, i, 0, side), at(0, i + 1, 0, side), at(1, i + 1, 0, side), at(1, i, 0, side)] for i in range(count - 1)]
        emit("curve", points, faces, slot)

    with mirrored(False):
        # The keel.
        across_the_middle([[(a, b) for b in (1.96, 1.0, 0.0)] for a in [cowl + 0.10] + stations], "armor_dark", 0.045)
        # The sides, the cheek stripe, and the strake under the lip.
        round_the_front(2.04, 3.96, "armor_dark", 0.045)
        round_the_front(4.05, 4.95, "hull_primary", 0.045)
        round_the_front(5.06, 5.94, "hull_primary", 0.045)
        round_the_front(6.03, 6.21, "hull_accent", 0.052)
        round_the_front(6.24, 6.78, "hull_primary", 0.045)
        # The lip: the cowl across the foot of the windscreen, carried forward over the top of the chin.
        rings = (6.82, 7, 8, 9, 10, 11, 12, 13)
        rows = [[(step_a(outer, cowl, b, -0.05), b) for b in rings], [(cowl, b) for b in rings]] + [[(a, b) for b in rings] for a in stations]
        across_the_middle(rows, "hull_secondary", 0.058)


# ----------------------------------------------------------------------------------------------
# The bridge glazing: a wrap-round windscreen from the bow frame down to the cowl, and a long side
# window each side that runs back from it. Frames are hull plating over dark seals.
# ----------------------------------------------------------------------------------------------

def build_glazing(shell):
    S, outer = shell.S, shell.outer
    aft, bow, cowl = S["win_aft"], S["bow"], S["cowl"]
    sa = lambda a, b, metres: step_a(outer, a, b, metres)
    hull, seal = "hull_secondary", "metal_dark"

    def band(rows, top, slot=hull, seam=False, wide=None):
        """A frame member: hull plating, and under it a dark seal that reaches through the wall."""
        slab_on(outer, rows, slot, top, -0.04, kind="curve", seam=seam)
        slab_on(outer, wide or rows, seal, 0.03, -(SKIN + 0.02), kind="hard", seam=seam)

    # Glass.
    with mirrored(True):
        rows = [[(a, b) for b in (6.95, 7.0, 8.0, 9.0, 9.07)] for a in [sa(aft, 8, -0.04)] + list(range(aft, bow)) + [bow - 0.01]]
        upper_face = [[outer.point(a, b) + outer.normal(a, b) * GLASS_LIFT for a, b in row] for row in rows]
        lower_face = [[outer.point(a, b) + outer.normal(a, b) * (GLASS_LIFT - GLASS_THICK) for a, b in row] for row in rows]
        grid_solid(upper_face, lower_face, "glass", "raw")
    with mirrored(False):
        slab_on(outer, [[(a, b) for b in (6.95, 7, 8, 9, 10, 11, 12, 13)] for a in list(range(bow, cowl + 1)) + [sa(cowl, 9, 0.04)]],
                "glass", GLASS_LIFT, GLASS_LIFT - GLASS_THICK, kind="raw", seam=True)
    # Sill rail from the back of the side window to the cowl; the brow rail over the side window.
    with mirrored(True):
        stations = [sa(aft, 7, -0.16)] + list(range(aft, cowl + 1))
        band([[(a, 6.80), (a, 7.0), (a, 7.07)] for a in stations], 0.055, wide=[[(a, 6.86), (a, 7.0), (a, 7.10)] for a in stations])
        stations = [sa(aft, 9, -0.16)] + list(range(aft, bow + 1))
        band([[(a, 8.90), (a, 9.0), (a, 9.30)] for a in stations], 0.050, wide=[[(a, 8.85), (a, 9.0), (a, 9.24)] for a in stations])
        # The rear frame of the side window.
        band([[(sa(aft, b, m) if m else aft, b) for b in (6.82, 7.0, 8.0, 9.0, 9.28)] for m in (-0.16, 0.0, 0.05)], 0.060,
             wide=[[(sa(aft, b, m) if m else aft, b) for b in (6.9, 7.0, 8.0, 9.0, 9.2)] for m in (-0.10, 0.0, 0.08)])
    with mirrored(False):
        rings = (6.82, 7, 8, 9, 10, 11, 12, 13)
        # The bow frame: the one hoop across the canopy.
        band([[(sa(bow, b, m) if m else bow, b) for b in rings] for m in (-0.075, 0.0, 0.075)], 0.066, seam=True,
             wide=[[(sa(bow, b, m) if m else bow, b) for b in rings] for m in (-0.10, 0.0, 0.10)])
        # The seal across the foot of the windscreen. (The cowl over it is the chin's lip: build_chin.)
        slab_on(outer, [[(sa(cowl, b, m) if m else cowl, b) for b in rings] for m in (-0.08, 0.0, 0.05)], seal, 0.03, -(SKIN + 0.02), kind="hard", seam=True)


def side_text(shell, string, f_mid, u, pixel, slot="decal_dark"):
    """Lettering on both sides of the hull, reading the right way round from outside."""
    height = u + 3.5 * pixel
    slope = (shell.half_width(f_mid + 1.0, height) - shell.half_width(f_mid - 1.0, height)) / 2.0
    for side in (1, -1):
        origin = (f_mid, side * shell.half_width(f_mid, height), u)
        text(string, origin, (side, slope, 0.0), (0, 0, 1), pixel, slot, depth=0.068, sink=0.0)


def build_markings(shell):
    """The name on the hull, armoured shutters along the crew deck, and the sensors under the chin."""
    outer = shell.outer
    with mirrored(False):
        side_text(shell, "HALCYON", 2.6, 0.30, 0.085)
        side_text(shell, "KF-207", -7.6, -1.72, 0.06, slot="hull_primary")
        # Chin sensor ball under the head, and a landing light either side of it.
        f = 16.4
        u = shell.bottom(f, 0.0)
        revolve((f, 0, 0), (0, 0, -1), [(-u - 0.06, 0.62), (-u + 0.05, 0.62), (-u + 0.10, 0.52), (-u + 0.10, 0.0)], "metal_dark", n=28)
        ball((f, 0, u - 0.12), 0.44, "hull_secondary", n=24, squash=0.75)
        cyl((f + 0.30, 0, u - 0.26), (f + 0.46, 0, u - 0.30), 0.13, "metal_dark", n=14)
        cyl((f + 0.46, 0, u - 0.30), (f + 0.47, 0, u - 0.3025), 0.10, "glass", n=14, kind="raw")
    with mirrored(True):
        # Shutters: armoured ports along the crew deck.
        for f in (2.3, 4.0, 5.7, 7.4, -1.6, -3.3):
            with on_surface(outer, shell.station(f), 7.55, lift=0.045):
                box((-0.52, -0.33, -0.03), (0.52, 0.33, 0.035), "hull_secondary", kind="plate")
                box((-0.42, -0.23, 0.03), (0.42, 0.23, 0.04), "armor_dark", kind="raw")
                for k in range(4):
                    box((-0.40, -0.20 + k * 0.105, 0.035), (0.40, -0.20 + k * 0.105 + 0.07, 0.052), "metal_dark", kind="fine")
                for x in (-0.47, 0.47):
                    for y in (-0.27, 0.27):
                        fastener((x, y, 0.035), (0, 0, 1), radius=0.016)
        # A landing light in each cheek of the head. (The air-data probes went with the nose.)
        with on_surface(outer, shell.S["bow"] + 1.5, 4.3, lift=0.04):
            box((-0.30, -0.17, -0.04), (0.30, 0.17, 0.02), "metal_dark")
            lamp("landing", "light_white", (-0.24, -0.12, 0.02), (0.24, 0.12, 0.03))
        # Rub rails along the lower hull, above the sponsons, and a row of mooring rings.
        for u, f0, f1 in ((-1.05, -10.8, 4.6), (-2.02, -1.4, 4.6)):
            pts = [V(f, shell.half_width(f, u) + 0.07, u) for f in (f0, (f0 + f1) / 2, f1)]
            pipe(pts, 0.055, "metal_dark", n=8)
            for f in (f0 + 0.5, (f0 + f1) / 2, f1 - 0.5):
                box((f - 0.10, shell.half_width(f, u) - 0.02, u - 0.09), (f + 0.10, shell.half_width(f, u) + 0.06, u + 0.09), "metal_dark")


def check_fit(shell):
    """How much room each room's lining has inside the inner skin (metres, sideways); negative pokes out."""
    result = {}
    for name in ROOM_ORDER:
        if name == "bridge":
            continue
        (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
        worst = 99.0
        for f in (f0 - SLAB, (f0 + f1) / 2, f1 + SLAB):
            for u in (u0 - SLAB, (u0 + u1) / 2, u1 + SLAB):
                if name == "cargo" and f < RAMP_HINGE_F and u < u1:
                    continue
                worst = min(worst, shell.margin(f, max(abs(r0), abs(r1)) + SLAB, u))
        result[name] = round(worst, 3)
    return result


def build_hull(build=True):
    shell = Shell(was=Shell(WAS_KEYS))
    S = shell.S
    shell.open_cells(S["win_aft"], S["bow"], 7, 9, "glass")
    shell.open_cells(S["bow"], S["cowl"], 7, 13, "glass")
    shell.open_cells(S["well_end"], S["hinge"], 0, 1, "ramp")
    print("FIT " + str(check_fit(shell)))
    if not build:
        return shell
    with section("shell"):
        shell.build()
        shell.collide()
    with section("plating"):
        build_plating(shell)
    with section("glazing"):
        build_glazing(shell)
        build_chin(shell)
    with section("markings"):
        build_markings(shell)
    return shell
