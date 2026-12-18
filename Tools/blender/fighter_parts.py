"""The Shrike's outside, part by part: engine nacelles with their intakes and nozzles, wings,
fins, landing gear, guns, the boarding ladder, and the fittings and markings on the hull."""

import math
import random

from mathutils import Matrix, Vector

import fighter_kit as kit
from fighter_kit import (V, Loft, armor, ball, bar, blade_antenna, box, chamfer_ring, cyl, emit, fastener, grille, handhold, hexa, lamp,
                         lerp, loft_solid, mirrored, mix, note_light, on_surface, pipe, placed, plate, prism, rcs_block, revolve, sgn,
                         super_ring, world)
from fighter_hull import hull_paint
from fighter_plan import (CRANK_R, FIN, FIN_LEAN, FIN_ROOT, GEAR, INTAKE_RAKE, INTAKE_SWEEP, LADDER_F, MAIN_GEAR, NACELLE, NOSE_GEAR, NOZZLE_EXIT_F,
                          NOZZLE_R, NOZZLE_U, OUTER, S_AFT, S_BASE, S_CONE, S_HOOP, S_TIP, WING, body_half_width, in_body,
                          nacelle_at, ring_at, wing_at)

GUNS = []          # for report.json: where each muzzle is and which way it points
GEAR_FEET = []     # where each foot touches the ground
LADDER = {}        # the boarding ladder's measurements
STORES = []        # what hangs under the wings (modelled in place, part of the one mesh)


class left_side:
    """`with mirrored(False), left_side():` builds a one-off part on the left-hand side from the
    same right-hand measurements (everything inside is reflected across R = 0)."""

    def __enter__(self):
        self.saved = kit.Context.matrix
        kit.Context.matrix = self.saved @ Matrix.Diagonal((1.0, -1.0, 1.0, 1.0))

    def __exit__(self, *exc):
        kit.Context.matrix = self.saved


def loop_loft(rings, slot, kind="round"):
    """A ring-shaped solid through a run of closed rings, the last joined back to the first (an
    intake lip). `slot` is one name or one per ring-to-ring band."""
    n = len(rings[0])
    points = [Vector(p) for ring in rings for p in ring]
    faces, slots = [], []
    for s in range(len(rings)):
        t = (s + 1) % len(rings)
        for i in range(n):
            j = (i + 1) % n
            faces.append((s * n + i, s * n + j, t * n + j, t * n + i))
            slots.append(slot if isinstance(slot, str) else slot[s])
    emit(kind, points, faces, slots)


def wing_section(r, le, te, u, thick):
    chord = le - te
    return [V(le, r, u + 0.03), V(le - 0.18 * chord, r, u + thick / 2), V(le - 0.58 * chord, r, u + thick / 2), V(te, r, u + 0.022),
            V(te, r, u - 0.022), V(le - 0.58 * chord, r, u - thick * 0.4), V(le - 0.18 * chord, r, u - thick * 0.4), V(le, r, u - 0.03)]


def digits(text, height=0.36, slot="decal_dark", lift=0.003):
    """A number in seven-segment strokes on the local F-R plane (it reads along local F), centred
    on the local origin. Use numbers that read the same both ways round (808, 181): one side of
    the ship is the other's mirror image."""
    w, t = height * 0.5, height * 0.11
    segments = [(0.0, height / 2, w, t), (-w / 2, height / 4, t, height / 2), (w / 2, height / 4, t, height / 2), (0.0, 0.0, w, t),
                (-w / 2, -height / 4, t, height / 2), (w / 2, -height / 4, t, height / 2), (0.0, -height / 2, w, t)]
    glyphs = {"0": "1110111", "1": "0010010", "8": "1111111"}
    pitch = w * 1.55
    for index, character in enumerate(text):
        x0 = (index - (len(text) - 1) / 2) * pitch
        for on, (x, y, sw, sh) in zip(glyphs[character], segments):
            if on == "1":
                box((x0 + x - sw / 2, y - sh / 2, -0.02), (x0 + x + sw / 2, y + sh / 2, lift), slot, kind="raw")


# ----------------------------------------------------------------------------------------------
# Engines.
# ----------------------------------------------------------------------------------------------

def nacelle_ring(f, scale=1.0, shift=0.0, rake=False, count=32):
    """The nacelle's section at F, grown or shrunk about its middle. With rake=True the ring is
    tilted like the intake's mouth: its top leads its bottom and its inboard edge its outboard edge."""
    rc, uc, rr, ru, power = nacelle_at(f)
    ring = super_ring(f + shift, rr * scale, ru * scale, power, count=count, r=rc, u=uc)
    if rake:
        ring = [V(p[0] + INTAKE_RAKE * (p[2] - uc) - INTAKE_SWEEP * (p[1] - rc), p[1], p[2]) for p in ring]
    return ring


def build_nacelles():
    """One engine nacelle (mirrored): a raked box intake beside the cockpit, the body, and the nozzle."""
    front = NACELLE[0][0]
    outer_rings = [nacelle_ring(front, rake=True)] + [nacelle_ring(s[0]) for s in NACELLE[1:]]
    # The core is hollow at the front: its skin turns in at the mouth and runs back down the duct
    # to a floor where the compressor face is.
    duct = [nacelle_ring(front - 1.30, 0.78), nacelle_ring(front - 0.75, 0.82), nacelle_ring(front, 0.86, rake=True)]
    loft_solid(duct + outer_rings, lambda station, edge: "armor_dark" if station >= 2 else "metal_dark")
    loft = Loft(outer_rings)
    hidden = lambda p: in_body(p, grow=-0.035)
    rng = random.Random(31)
    curved = dict(kind="curve", min_size=0.40, skip=hidden)
    armor(loft, (0.20, 0.36, 0, 32), rng, "hull_secondary", max_size=1.4, chamfers=0.0, heights=(0.03,), details=0.0, bolts=0.0, **curved)
    for b in range(0, 32, 4):
        if not hidden(loft.point(0.41, b + 2)):
            plate(loft, (0.37, 0.45, b, b + 4), "hull_accent", height=0.036, gap=0.006, kind="curve")
    armor(loft, (0.46, 3.55, 0, 32), rng, hull_paint_low, max_size=1.35, vents=0.07, bolts=0.4, **curved)
    armor(loft, (3.55, 5, 0, 32), rng, "metal_dark", max_size=1.0, chamfers=0.0, details=0.0, **curved)

    # The intake lip: a bright ring round the mouth, a dark throat and a warning band inside.
    profile = [(1.004, -0.26), (1.034, -0.03), (1.022, 0.07), (0.965, 0.115), (0.905, 0.075), (0.872, -0.05), (0.862, -0.20), (0.850, -0.42)]
    lip = [nacelle_ring(front, scale, shift, rake=True) for scale, shift in profile]
    loop_loft(lip, ["hull_secondary", "metal_bare", "metal_bare", "metal_bare", "metal_dark", "hull_accent", "metal_dark", "armor_dark"])
    rc, uc, rr, ru, _ = nacelle_at(front)
    inner_r = body_half_width(front, uc) - 0.02          # the fuselage side is the mouth's inner wall
    # A splitter vane down the middle of the mouth, a ramp under the top lip, and the compressor face.
    mid = (inner_r + rc + rr) / 2
    lead = lambda u, r: front + INTAKE_RAKE * (u - uc) - INTAKE_SWEEP * (r - rc) - 0.20
    top, bottom, outer_r = uc + ru * 0.86, uc - ru * 0.86, rc + rr * 0.84
    hexa([V(lead(bottom, mid), mid - 0.02, bottom), V(lead(bottom, mid), mid + 0.02, bottom), V(lead(top, mid), mid + 0.02, top), V(lead(top, mid), mid - 0.02, top),
          V(front - 1.25, mid - 0.035, bottom), V(front - 1.25, mid + 0.035, bottom), V(front - 1.25, mid + 0.035, top), V(front - 1.25, mid - 0.035, top)], "metal_dark")
    hexa([V(lead(top, inner_r) + 0.04, inner_r, top + 0.02), V(lead(top, outer_r) + 0.04, outer_r, top + 0.02), V(lead(top, outer_r) + 0.04, outer_r, top - 0.03), V(lead(top, inner_r) + 0.04, inner_r, top - 0.03),
          V(front - 1.2, inner_r, top + 0.02), V(front - 1.2, outer_r, top + 0.02), V(front - 1.2, outer_r, top - 0.22), V(front - 1.2, inner_r, top - 0.22)], "hull_secondary")
    # A dark liner on the fuselage side where it is the mouth's inner wall, with a row of bleed slots.
    liner = [V(lead(bottom, inner_r) + 0.22, inner_r - 0.05, bottom - 0.04), V(lead(top, inner_r) + 0.22, inner_r - 0.05, top + 0.04),
             V(front - 1.0, inner_r - 0.05, top + 0.04), V(front - 1.0, inner_r - 0.05, bottom - 0.04)]
    prism(liner, (0, 0.085, 0), "metal_dark", kind="plate")
    for i in range(5):
        f = front - 0.30 - i * 0.10
        box((f - 0.02, inner_r + 0.03, uc - 0.26), (f + 0.02, inner_r + 0.039, uc + 0.26), "armor_dark", kind="raw")
    with placed((front - 1.28, rc, uc)):
        revolve((0, 0, 0), (1, 0, 0), [(0.0, 0.14), (0.14, 0.13), (0.26, 0.07), (0.31, 0.0)], ["metal_dark", "metal_bare", "hull_accent"], n=16)
        for i in range(11):
            a = 2 * math.pi * i / 11
            radial, tangent = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a)))
            rings = []
            for radius, chord in ((0.12, 0.05), (0.44, 0.10)):
                along, across = Vector((0.75, 0, 0)) + tangent * 0.66, Vector((0.66, 0, 0)) - tangent * 0.75
                centre = Vector((0.07, 0, 0)) + radial * radius
                rings.append([centre + along * chord * sc + across * 0.008 * st for sc, st in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            loft_solid(rings, "metal_bare", kind="fine")

    # Nozzle: shroud ring, petals, the liner inside them, the glowing core and its plug.
    with placed((NACELLE[-1][0], NOZZLE_R, NOZZLE_U)):
        axis = (1, 0, 0)
        e1, e2 = Vector((0, 1, 0)), Vector((0, 0, 1))
        reach = NOZZLE_EXIT_F - NACELLE[-1][0]            # negative: the petals' tips
        revolve((0, 0, 0), axis, [(0.10, 0.515), (-0.16, 0.525), (-0.24, 0.48), (-0.24, 0.40), (0.10, 0.40)],
                ["metal_bare", "metal_bare", "metal_dark", "armor_dark", "armor_dark"], n=40, loop=True)
        revolve((0, 0, 0), axis, [(0.02, 0.535), (-0.05, 0.535), (-0.05, 0.50), (0.02, 0.50)], "hull_accent", n=40, loop=True)
        petals = 14
        for i in range(petals):
            a0, a1 = 2 * math.pi * (i + 0.06) / petals, 2 * math.pi * (i + 0.94) / petals
            corners = []
            for f, radius in ((-0.14, 0.475), (reach, 0.385)):
                for a, rad in ((a0, radius), (a1, radius), (a1, radius - 0.028), (a0, radius - 0.028)):
                    corners.append(Vector((f, 0, 0)) + (e1 * math.cos(a) + e2 * math.sin(a)) * rad)
            hexa(corners, "metal_dark", kind="hard")
            if i % 2 == 0:
                am = (a0 + a1) / 2
                radial = e1 * math.cos(am) + e2 * math.sin(am)
                cyl(Vector((-0.12, 0, 0)) + radial * 0.535, Vector((-0.44, 0, 0)) + radial * 0.44, 0.013, "metal_bare", n=6, kind="raw")
        revolve((0, 0, 0), axis, [(-0.08, 0.455), (reach + 0.02, 0.36), (reach + 0.02, 0.34), (-0.08, 0.41)], "armor_dark", n=28, loop=True, kind="raw")
        cyl((-0.10, 0, 0), (-0.26, 0, 0), 0.42, "engine_glow", n=28, kind="raw")
        revolve((0, 0, 0), axis, [(-0.26, 0.17), (-0.42, 0.15), (-0.62, 0.0)], "metal_dark", n=16)
        revolve((0, 0, 0), axis, [(-0.27, 0.31), (-0.33, 0.31), (-0.33, 0.27), (-0.27, 0.27)], "metal_dark", n=28, loop=True)
        for i in range(8):
            a = 2 * math.pi * (i + 0.5) / 8
            radial = e1 * math.cos(a) + e2 * math.sin(a)
            bar(Vector((-0.31, 0, 0)) + radial * 0.15, Vector((-0.31, 0, 0)) + radial * 0.41, 0.016, 0.07, "metal_dark", up=(1, 0, 0), kind="raw")
    for side in (-1, 1):
        kit.NOZZLES.append({"name": "engine_" + ("left" if side < 0 else "right"), "point": [NOZZLE_EXIT_F, side * NOZZLE_R, NOZZLE_U],
                            "direction": [-1.0, 0.0, 0.0], "radius": 0.36})

    # On top: a raised fairing with a heat-exchanger grille, and a filler cap.
    hexa([V(-1.75, 1.02, 0.70), V(-1.75, 1.42, 0.70), V(-1.95, 1.46, 0.835), V(-1.95, 0.98, 0.835),
          V(-3.75, 0.98, 0.70), V(-3.75, 1.38, 0.70), V(-3.50, 1.40, 0.835), V(-3.50, 0.96, 0.835)], "hull_secondary", kind="plate")
    grille((-3.38, 1.00, 0.83), (-2.72, 1.36, 0.85), 0, pitch=0.06)
    box((-2.60, 1.03, 0.825), (-2.05, 1.38, 0.853), "hull_primary", kind="plate")
    for f in (-2.52, -2.13):
        for r in (1.08, 1.33):
            fastener((f, r, 0.853), (0, 0, 1), radius=0.009)
    with on_surface(loft, 1.45, 3.4):
        box((-0.34, -0.03, -0.02), (0.34, 0.03, 0.012), "metal_dark")
        lamp("formation", "light_white", (-0.31, -0.016, 0.012), (0.31, 0.016, 0.017))
    # A warning chevron and its label on the nacelle's side, behind the intake lip.
    with on_surface(loft, 0.66, 0.0, forward=(1, 0, 0)):
        prism([V(0.11, 0.0, -0.03), V(-0.06, 0.085, -0.03), V(-0.06, -0.085, -0.03)], (0, 0, 0.0315), "hazard", kind="raw")
        prism([V(0.045, 0.0, -0.03), V(-0.035, 0.04, -0.03), V(-0.035, -0.04, -0.03)], (0, 0, 0.0325), "decal_dark", kind="raw")
        for i, length in enumerate((0.16, 0.11)):
            box((-0.30, -0.035 + i * 0.04, -0.03), (-0.30 + length, -0.017 + i * 0.04, 0.0012), "decal_dark", kind="raw")
    # A conduit clipped along the nacelle's lower outboard corner, with a thin line beside it.
    run = [loft.point(a, 28.6) + loft.normal(a, 28.6).normalized() * 0.068 for a in (0.75, 1.0, 1.5, 2.0, 2.5, 3.0, 3.4)]
    pipe(run, 0.026, "metal_dark", n=8)
    pipe([p + Vector((0, 0.035, 0.04)) for p in run[1:-1]], 0.012, "hull_accent", n=6, kind="raw")
    for a in (0.9, 1.5, 2.0, 2.5, 3.0, 3.3):
        with on_surface(loft, a, 28.6):
            box((-0.035, -0.06, -0.02), (0.035, 0.06, 0.078), "metal_bare")
    for p in (run[0], run[-1]):
        ball(p - Vector((0, 0.03, -0.03)), 0.05, "metal_dark", n=10)
    # Underneath: a strake at the tail.
    prism([V(-4.25, 1.30, -0.36), V(-5.55, 1.24, -0.30), V(-5.78, 1.24, -0.66), V(-5.20, 1.27, -0.70)], (0, 0.07, 0), "hull_secondary", kind="plate")
    return loft


def hull_paint_low(point, normal, rng):
    """Nacelle colour blocking: the main colour on top and down the sides, the second colour underneath."""
    roll = rng.random()
    if normal[2] < -0.45:
        return "hull_secondary"
    return "hull_secondary" if roll < 0.06 else "hull_primary"


# ----------------------------------------------------------------------------------------------
# Wings and fins.
# ----------------------------------------------------------------------------------------------

def build_wings():
    """The cranked wing (mirrored): the inner panel sweeps back, the outer panel sweeps forward and
    carries a pod on its tip. Flaps along the trailing edge, a gun pod under the crank."""
    rings = [wing_section(*s) for s in WING]
    loft_solid(rings, "armor_dark")
    loft = Loft(rings)
    rng = random.Random(23)
    start = 0.25                                             # where the wing comes out of the nacelle
    for a0, a1 in ((start, 2.50), (2.62, 3)):
        armor(loft, (a0, a1, 0, 1), rng, "hull_secondary", max_size=1.6, min_size=0.4, bolts=0.4, details=0.1)   # the nose of the wing
        armor(loft, (a0, a1, 1, 2), rng, hull_paint, max_size=1.2, min_size=0.38, vents=0.06)                     # top, over the spar
    for a0, a1 in ((start + 0.02, 1.0), (1.0, 2.0), (2.0, 2.97)):                                                # flaps along the trailing edge
        plate(loft, (a0, a1, 2.10, 2.96), "hull_primary", height=0.04, gap=0.018)
    plate(loft, (start, 3, 2.0, 2.08), "metal_dark", height=0.018, gap=0.004)                                    # the hinge line
    armor(loft, (start, 3, 4, 7), rng, "hull_secondary", max_size=1.4, min_size=0.4, details=0.15)                # underside
    plate(loft, (start, 3, 7, 8), "metal_dark", height=0.018)                                                    # leading edge strip
    plate(loft, (start, 3, 3, 4), "metal_dark", height=0.012)                                                    # trailing edge
    # An accent band across the outer panel, a walkway strip by the root, vortex generators.
    for b0, b1 in ((0.0, 1.0), (1.0, 2.0)):
        plate(loft, (2.50, 2.62, b0, b1), "hull_accent", height=0.034, gap=0.008)
    for a in (0.40, 0.52):
        with on_surface(loft, a, 1.5, forward=(1, 0, 0)):
            box((-0.55, -0.022, -0.02), (0.55, 0.022, 0.002), "decal_dark", kind="raw")
    for i in range(8):
        with on_surface(loft, 1.15 + i * 0.22, 0.5, forward=(1, 0.25 if i % 2 else -0.25, 0)):
            prism([V(0.045, -0.004, -0.03), V(-0.055, -0.004, -0.03), V(-0.055, -0.004, 0.03), V(0.02, -0.004, 0.03)], (0, 0.008, 0), "metal_dark", kind="raw")
    # Flap hinge fairings under the wing.
    for a in (0.55, 1.45, 2.3):
        p = loft.point(a, 5.0)
        chord = loft.point(a, 4.0)[0] - p[0]               # negative: toward the trailing edge
        hexa([p + Vector(o) for o in ((0.36, -0.035, 0.0), (0.36, 0.035, 0.0), (0.28, 0.035, -0.08), (0.28, -0.035, -0.08),
                                      (chord * 0.8, -0.028, 0.035), (chord * 0.8, 0.028, 0.035), (chord * 0.7, 0.028, -0.035), (chord * 0.7, -0.028, -0.035))], "metal_dark")
    # Formation strip on top of the outer panel.
    with on_surface(loft, 2.25, 1.5, forward=loft.point(2.6, 1.5) - loft.point(1.9, 1.5)):
        box((-0.32, -0.03, -0.02), (0.32, 0.03, 0.012), "metal_dark")
        lamp("formation", "light_white", (-0.29, -0.016, 0.012), (0.29, 0.016, 0.017))

    # Tip pod: a slim faceted body that carries the navigation light, with a short blade behind it.
    le, te, u, _ = WING[-1][1:]
    tip_r = WING[-1][0] + 0.055
    with placed((0.0, tip_r, u)):
        revolve((le + 0.52, 0, 0), (-1, 0, 0), [(0.0, 0.0), (0.10, 0.045), (0.42, 0.082), (1.65, 0.082), (2.10, 0.05), (2.28, 0.0)],
                ["metal_dark", "hull_secondary", "hull_primary", "hull_secondary", "metal_dark"], n=10, start=math.pi / 10)
        revolve((le + 0.02, 0, 0), (-1, 0, 0), [(0.0, 0.090), (0.07, 0.090), (0.07, 0.07), (0.0, 0.07)], "hull_accent", n=10, loop=True, start=math.pi / 10)
        prism([V(te + 0.25, -0.012, 0.05), V(te - 0.10, -0.012, 0.05), V(te - 0.22, -0.012, 0.30), V(te - 0.02, -0.012, 0.30)], (0, 0.024, 0), "hull_secondary")
    with mirrored(False):
        for side, slot in ((-1, "light_red"), (1, "light_green")):
            r = side * (tip_r + 0.082)
            lamp("nav_" + ("red_port" if side < 0 else "green_starboard"), slot, (le - 0.55, r - side * 0.012, u - 0.028), (le - 0.16, r + side * 0.010, u + 0.028))
    return loft


def build_fins():
    """Two fins, one on each nacelle, leaning outward (mirrored). Rudders, accent tips, a formation
    strip and the hull number on the outboard face."""
    lean = math.radians(FIN_LEAN)
    with placed((0.0, FIN_ROOT[0], FIN_ROOT[1]), up=(0.0, -math.cos(lean), math.sin(lean))):
        rings = [wing_section(*s[:3], 0.0, s[3]) for s in FIN]
        loft_solid(rings, "armor_dark")
        loft = Loft(rings)
        rng = random.Random(41)
        start = 0.92                                       # where the fin's plating starts, above the boot round its foot
        for b0 in (0, 4):
            fixed = (b0, b0 + 2) if b0 == 0 else (b0 + 1, b0 + 3)
            rudder = (2.10, 2.96) if b0 == 0 else (4.04, 4.90)
            armor(loft, (start, 2.55, *fixed), rng, hull_paint, max_size=1.2, min_size=0.36, bolts=0.3, details=0.12)
            plate(loft, (start, 1.0, *rudder), "hull_primary", height=0.036, gap=0.014)
            plate(loft, (1.0, 2.0, *rudder), "hull_primary", height=0.036, gap=0.014)
            plate(loft, (2.0, 2.55, *rudder), "hull_primary", height=0.03, gap=0.012)
            armor(loft, (2.55, 3, b0, b0 + 3), rng, "hull_accent", max_size=3.0, min_size=0.8, bolts=0.0, chamfers=0.0, details=0.0)
        plate(loft, (start, 3, 7, 8), "metal_dark", height=0.014)
        plate(loft, (start, 3, 3, 4), "metal_dark", height=0.010)
        # A boot round the foot of the fin where it stands on the nacelle.
        (h0, le0, te0, t0), (h1, le1, te1, t1) = FIN[0], FIN[1]
        at = lambda h: (lerp(le0, le1, h / h1), lerp(te0, te1, h / h1), lerp(t0, t1, h / h1))
        boot = []
        for h, grow_le, grow_te, grow_t in ((-0.05, 0.24, 0.10, 0.17), (0.36, 0.17, 0.07, 0.15), (0.445, 0.05, 0.02, 0.05)):
            le, te, thick = at(h)
            boot.append(wing_section(h, le + grow_le, te - grow_te, 0.0, thick + grow_t))
        loft_solid(boot, "hull_secondary", kind="plate")
        with on_surface(loft, 2.2, 5.6, forward=(1, 0, 0)):
            box((-0.30, -0.035, -0.03), (0.30, 0.035, 0.010), "metal_dark")
            lamp("formation", "light_white", (-0.27, -0.018, 0.010), (0.27, 0.018, 0.015))
        with on_surface(loft, 1.45, 5.9, forward=(-1, 0, 0)):
            digits("808", height=0.30)
        # A tip cap with a small aerial.
        tip = FIN[-1]
        cyl((tip[1] - 0.30, tip[0] - 0.01, 0.0), (tip[1] - 0.30, tip[0] + 0.04, 0.0), 0.022, "metal_dark", n=8)
        cyl((tip[1] - 0.30, tip[0] + 0.03, 0.0), (tip[1] - 0.34, tip[0] + 0.13, 0.0), 0.008, "metal_dark", n=6, kind="raw")
    return loft


# ----------------------------------------------------------------------------------------------
# Landing gear.
# ----------------------------------------------------------------------------------------------

def gear_leg(top, side_brace=True, brace_reach=0.98, include_foot=True, include_strut=True, include_brace=True):
    """One landing gear leg, built upward from the middle of its foot on the ground. `top` is how
    far above the ground the leg disappears into the hull. Flags allow splitting the foot and
    telescoping drag brace into separate moving parts (nose gear)."""
    r0, r1 = -0.37, 0.37
    span, axle = 0.25, 0.27
    sleeve = axle + (top - axle) * 0.42
    if include_foot:
        # Foot: a sled pad with turned-up toe and heel, rubber sole, side rails and stiffening ribs.
        box((-0.52, r0, 0.035), (0.52, r1, 0.13), "armor_dark")
        for way, reach, lift in ((1, 0.74, 0.14), (-1, 0.70, 0.12)):        # toe, then heel
            hexa([V(way * 0.52, r0, 0.035), V(way * 0.52, r1, 0.035), V(way * 0.52, r1, 0.13), V(way * 0.52, r0, 0.13),
                  V(way * reach, r0 + 0.07, lift), V(way * reach, r1 - 0.07, lift), V(way * (reach - 0.02), r1 - 0.07, lift + 0.05),
                  V(way * (reach - 0.02), r0 + 0.07, lift + 0.05)], "armor_dark")
        box((-0.50, r0 + 0.03, 0.0), (0.50, r1 - 0.03, 0.04), "rubber", kind="raw")
        for r in (r0, r1):                                                   # rails along both edges, bolted on
            box((-0.47, r - 0.018, 0.06), (0.47, r + 0.018, 0.155), "metal_dark")
            for f in (-0.36, -0.12, 0.12, 0.36):
                fastener((f, r + 0.018 * sgn(r), 0.11), (0, sgn(r), 0), radius=0.014, slot="metal_bare")
        box((0.40, r0 + 0.03, 0.128), (0.50, r1 - 0.03, 0.136), "hazard", kind="raw")
        for r in (r0 + 0.12, r1 - 0.12):
            box((-0.38, r - 0.025, 0.13), (0.38, r + 0.025, 0.16), "metal_dark")
        hexa([V(0.34, -0.13, 0.13), V(0.34, 0.13, 0.13), V(-0.34, 0.13, 0.13), V(-0.34, -0.13, 0.13),
              V(0.13, -0.10, 0.27), V(0.13, 0.10, 0.27), V(-0.13, 0.10, 0.27), V(-0.13, -0.10, 0.27)], "metal_dark")
        cyl((0, -span, axle), (0, span, axle), 0.095, "metal_bare", n=18)
        for r in (-span, span):
            cyl((0, r - 0.02 * sgn(r), axle), (0, r + 0.035 * sgn(r), axle), 0.125, "metal_dark", n=18)
    if include_strut:
        # Sliding piston (bright) inside the fixed strut (dark), with collars.
        cyl((0, 0, axle), (0, 0, sleeve + 0.12), 0.088, "metal_bare", n=20)
        cyl((0, 0, sleeve), (0, 0, top + 0.22), 0.15, "metal_dark", n=20)
        for u in (sleeve - 0.01, top - 0.12):
            revolve((0, 0, u), (0, 0, 1), [(0.0, 0.185), (0.07, 0.185), (0.07, 0.13), (0.0, 0.13)], "metal_bare", n=20, loop=True)
        for i in range(8):
            a = 2 * math.pi * i / 8
            fastener((math.cos(a) * 0.16, math.sin(a) * 0.16, sleeve + 0.06), (0, 0, 1), radius=0.016, slot="metal_dark")
        # A rubber gaiter over the foot of the piston.
        boot, profile = axle + 0.085, []
        for k in range(5):
            profile += [(boot + k * 0.034, 0.100), (boot + k * 0.034 + 0.017, 0.128)]
        revolve((0, 0, 0), (0, 0, 1), [(boot - 0.01, 0.0)] + profile + [(boot + 0.17, 0.100), (boot + 0.18, 0.0)], "rubber", n=16)
        # Torque links: a scissor in front of the strut.
        elbow = V(0.46, 0, (sleeve + axle) / 2 + 0.06)
        for r in (-0.08, 0.08):
            bar(V(0.13, r, sleeve + 0.04), elbow + Vector((0, r, 0)), 0.035, 0.085, "metal_dark", up=(0, 1, 0))
            bar(elbow + Vector((0, r, 0)), V(0.09, r, axle + 0.03), 0.035, 0.085, "metal_dark", up=(0, 1, 0))
        cyl(elbow + Vector((0, -0.12, 0)), elbow + Vector((0, 0.12, 0)), 0.036, "metal_bare", n=10)
        foot_end = V(-0.10, 0, sleeve + 0.14)
        ball(foot_end, 0.075, "metal_dark", n=10)
        if include_brace:
            hull_end = V(-brace_reach, 0, top + 0.10)
            cyl(foot_end, mix(foot_end, hull_end, 0.5), 0.04, "metal_bare", n=12)
            cyl(mix(foot_end, hull_end, 0.42), hull_end, 0.065, "metal_dark", n=14)
        if side_brace:
            cyl(V(0.0, -0.11, sleeve + 0.16), V(0.0, -0.62, top + 0.08), 0.045, "metal_dark", n=12)
        # Hydraulic lines down the back of the strut.
        pipe([V(-0.17, 0.06, top + 0.1), V(-0.17, 0.06, sleeve + 0.05), V(-0.12, 0.09, axle + 0.12), V(-0.06, 0.13, axle + 0.02)], 0.016, "rubber", n=6, kind="raw")
        pipe([V(-0.17, -0.06, top + 0.1), V(-0.17, -0.06, sleeve + 0.2), V(-0.14, -0.08, sleeve + 0.02)], 0.013, "metal_bare", n=6, kind="raw")
        # Landing light on the strut.
        cyl((0.13, 0, top - 0.27), (0.25, 0, top - 0.27), 0.075, "metal_dark", n=14)
        cyl((0.25, 0, top - 0.27), (0.257, 0, top - 0.27), 0.06, "light_white", n=14, kind="raw")
        note_light("landing", (0.26, 0, top - 0.27))


def bay_door_panel(top, half, front, back, side, drop=0.34, slot="hull_secondary"):
    """One landing-gear bay door hanging open on `side` (-1 or +1) of a gear well."""
    hexa([V(front, side * half, top), V(back, side * half, top), V(back, side * (half + 0.03), top), V(front, side * (half + 0.03), top),
          V(front - 0.07, side * (half + 0.13), top - drop), V(back + 0.09, side * (half + 0.13), top - drop),
          V(back + 0.09, side * (half + 0.16), top - drop), V(front - 0.07, side * (half + 0.16), top - drop)], slot, kind="plate")
    for f in (lerp(front, back, 0.2), lerp(front, back, 0.8)):
        bar(V(f, side * (half - 0.14), top + 0.02), V(f, side * (half + 0.08), top - drop * 0.6), 0.025, 0.025, "metal_bare", kind="fine")
    for t in (0.08, 0.36, 0.64, 0.92):
        f = lerp(front, back, t)
        bar(V(f, side * (half - 0.012), top - 0.02), V(f, side * (half + 0.112), top - drop + 0.02), 0.05, 0.03, "metal_dark", kind="fine", up=(0, side, 0))
    bar(V(front - 0.06, side * (half + 0.145), top - drop), V(back + 0.08, side * (half + 0.145), top - drop), 0.035, 0.035, "hazard", kind="fine")


def _main_gear_geom():
    scale = 0.74
    f, r = MAIN_GEAR
    belly = nacelle_at(f)[1] - nacelle_at(f)[3] - 0.03
    top = (GEAR + belly) / scale
    return scale, f, r, belly, top


def _nose_gear_geom():
    scale = 0.66
    f, r = NOSE_GEAR
    belly = -0.40
    top = (GEAR + belly) / scale
    return scale, f, r, belly, top


def build_gear():
    """Static parts of the landing gear bays (the dark bay roofs in the nacelles and belly);
    the legs, feet, brace and bay doors are built separately as moving parts (see moving_parts())."""
    scale, f, r, _, top = _main_gear_geom()
    with placed((f, r, -GEAR), scale=scale):
        box((0.76, -0.34, top - 0.012), (-1.22, 0.34, top + 0.05), "metal_dark", kind="raw")
    for side in (-1, 1):
        GEAR_FEET.append({"name": "main_" + ("left" if side < 0 else "right"), "point": [f, side * r, -GEAR]})
    scale, f, r, _, top = _nose_gear_geom()
    with placed((f, r, -GEAR), scale=scale), mirrored(False):
        box((0.58, -0.26, top - 0.012), (-1.12, 0.26, top + 0.05), "metal_dark", kind="raw")
    GEAR_FEET.insert(0, {"name": "nose", "point": [f, r, -GEAR]})


# ----------------------------------------------------------------------------------------------
# Guns.
# ----------------------------------------------------------------------------------------------

def gun_barrel(length, shroud=0.40, bore=0.036):
    """A fixed gun's business end, built along local F from the local origin: a ribbed cooling
    shroud, the barrel and a slotted muzzle brake. Returns nothing; the muzzle is at F = length."""
    revolve((0, 0, 0), (1, 0, 0), [(-0.06, 0.092), (shroud, 0.078), (shroud, 0.05), (-0.06, 0.05)], "metal_dark", n=14, loop=True)
    for i in range(3):
        revolve((0.05 + i * (shroud - 0.12) / 2.0, 0, 0), (1, 0, 0), [(0.0, 0.089), (0.045, 0.087), (0.045, 0.06), (0.0, 0.06)], "metal_bare", n=14, loop=True)
    cyl((-0.06, 0, 0), (length - 0.02, 0, 0), bore, "metal_dark", n=12)
    revolve((length - 0.17, 0, 0), (1, 0, 0), [(0.0, 0.052), (0.17, 0.052), (0.17, 0.024), (0.0, 0.024)], "metal_bare", n=12, loop=True)
    for f in (length - 0.125, length - 0.065):
        box((f - 0.014, -0.056, -0.014), (f + 0.014, 0.056, 0.014), "armor_dark", kind="raw")
    cyl((length - 0.03, 0, 0), (length - 0.012, 0, 0), 0.026, "armor_dark", n=10, kind="raw")


def build_guns(wing):
    """Four fixed guns: a pair in a gondola under the chin, and one in a pod under each wing's crank."""
    # Chin gondola (one piece across the centreline) with a sensor eye between the barrels.
    stations = [(1.50, -0.37, 0.15, 0.03), (2.05, -0.435, 0.30, 0.118), (3.15, -0.43, 0.28, 0.115), (3.62, -0.42, 0.22, 0.09)]
    rings = [chamfer_ring(f, 0.0, u, w, h, min(w, h) * 0.5) for f, u, w, h in stations]
    with mirrored(False):
        loft_solid(rings, "armor_dark")
    loft = Loft(rings)
    rng = random.Random(61)
    with mirrored(False):
        armor(loft, (0.15, 3, 0, 3), rng, "hull_secondary", max_size=0.9, min_size=0.28, vents=0.15, details=0.2)
        armor(loft, (0.15, 3, 4, 8), rng, "hull_secondary", max_size=0.9, min_size=0.28, vents=0.15, details=0.2)
        box((3.60, -0.19, -0.495), (3.66, 0.19, -0.345), "metal_dark")
        cyl((3.62, 0, -0.42), (3.72, 0, -0.42), 0.062, "metal_dark", n=16)
        cyl((3.715, 0, -0.42), (3.725, 0, -0.42), 0.048, "glass", n=16, kind="raw")
    muzzle = 0.78
    with placed((3.60, 0.135, -0.42)):
        gun_barrel(muzzle, shroud=0.34)
    for side in (-1, 1):
        GUNS.append({"name": "chin_" + ("left" if side < 0 else "right"), "point": [round(3.60 + muzzle, 3), side * 0.135, -0.42], "direction": [1.0, 0.0, 0.0]})

    # Wing gun pod under the crank, sunk into the wing's underside.
    le, te, u, thick = wing_at(CRANK_R)
    under = u - thick * 0.4
    axis_u = under - 0.07
    stations = [(te + 0.95, axis_u + 0.06, 0.05, 0.04), (te + 1.45, axis_u + 0.01, 0.13, 0.12), (le + 0.02, axis_u, 0.14, 0.13), (le + 0.30, axis_u, 0.105, 0.10)]
    rings = [chamfer_ring(f, CRANK_R, pu, w, h, min(w, h) * 0.5) for f, pu, w, h in stations]
    loft_solid(rings, "armor_dark")
    loft = Loft(rings)
    armor(loft, (0.1, 3, 0, 8), rng, "hull_secondary", max_size=1.0, min_size=0.3, vents=0.12, details=0.2)
    muzzle = 0.95
    with placed((le + 0.30, CRANK_R, axis_u)):
        gun_barrel(muzzle, shroud=0.42)
    for side in (-1, 1):
        GUNS.append({"name": "wing_" + ("left" if side < 0 else "right"), "point": [round(le + 0.30 + muzzle, 3), side * CRANK_R, round(axis_u, 3)],
                     "direction": [1.0, 0.0, 0.0]})


# ----------------------------------------------------------------------------------------------
# The boarding ladder.
# ----------------------------------------------------------------------------------------------

LADDER_RAIL_R = 1.00
LADDER_SPLIT_U = -0.16


def build_ladder(outer):
    """Static fittings around the port boarding ladder: the stowage slot's dark mouth and door
    frame, the socket collars on the hull skin, the canopy's outside release handle, and the
    windscreen grab handles. The telescoping boarding ladder itself is built as moving parts
    (`ladder_upper` and `ladder_lower`, drive "ramp"; see moving_parts())."""
    top = 0.56
    rungs = [-GEAR + 0.38 + i * 0.30 for i in range(6)]
    sill = dict(OUTER)                                          # station F -> profile
    sill_u = lerp(sill[0.50][4][1], sill[1.10][4][1], (LADDER_F - 0.50) / 0.60)
    with mirrored(False), left_side():
        # Static mounting sockets on the port hull skin.
        for f in (LADDER_F - 0.19, LADDER_F + 0.19):
            hook_u = top + 0.08
            skin = body_half_width(f, hook_u)
            revolve((f, skin + 0.05, hook_u), (0, -1, 0), [(0.0, 0.030), (0.012, 0.045), (0.03, 0.045)], "metal_dark", n=10)
            brace_u = -0.06
            skin = body_half_width(f, brace_u)
            revolve((f, skin + 0.055, brace_u + 0.018), (0, -1, 0), [(0.0, 0.028), (0.012, 0.04), (0.03, 0.04)], "metal_dark", n=10)
        # The stowage slot's dark mouth and its door frame, and a toe-hold above the top rung.
        a = 7.0 + (LADDER_F - 0.50) / 0.60
        with on_surface(outer, a, 2.62, forward=(1, 0, 0)):
            box((-0.26, -0.16, -0.02), (0.26, 0.16, 0.004), "armor_dark", kind="raw")
            box((-0.27, 0.15, 0.0), (0.27, 0.17, 0.02), "metal_dark", kind="fine")
        with on_surface(outer, a, 3.30, forward=(1, 0, 0)):
            box((-0.15, -0.055, -0.03), (0.15, 0.055, 0.004), "armor_dark", kind="raw")
            box((-0.16, 0.055, -0.01), (0.16, 0.07, 0.012), "hazard", kind="fine")
    # The canopy's outside release, left side only: a recessed T-handle with its label.
    with mirrored(False), left_side():
        with on_surface(outer, 7.42, 3.32, forward=(1, 0, 0)):
            box((-0.075, -0.05, -0.03), (0.075, 0.05, 0.003), "armor_dark", kind="raw")
            box((-0.085, -0.06, -0.03), (0.085, -0.05, 0.010), "hazard", kind="fine")
            box((-0.085, 0.05, -0.03), (0.085, 0.06, 0.010), "hazard", kind="fine")
            cyl((-0.045, 0, 0.0), (-0.045, 0, 0.024), 0.008, "metal_bare", n=8, kind="raw")
            cyl((0.045, 0, 0.0), (0.045, 0, 0.024), 0.008, "metal_bare", n=8, kind="raw")
            cyl((-0.06, 0, 0.024), (0.06, 0, 0.024), 0.011, "light_red", n=8, kind="raw")
            for i, length in enumerate((0.10, 0.07)):
                box((0.12, 0.012 - i * 0.03, -0.03), (0.12 + length, 0.024 - i * 0.03, 0.0012), "decal_dark", kind="raw")
    # A grab handle each side on the hull by the windscreen, just under the sill rail.
    p = outer.point(7.75, 3.5)
    n = outer.normal(7.75, 3.5).normalized()
    handhold(p + n * 0.035 + Vector((0.13, 0, 0)), p + n * 0.035 + Vector((-0.13, 0, 0)), n, stand=0.055, slot="metal_bare")
    LADDER.update({"f": LADDER_F, "r": -LADDER_RAIL_R, "half_width": 0.19, "rungs_u": [round(u, 3) for u in rungs], "sill_u": round(sill_u + 0.045, 3),
                   "note": "retractable two-section boarding ladder on the port side (parts ladder_upper and ladder_lower, drive ramp); rungs every 0.30 m, the lowest 0.38 m above the ground"})


def build_ladder_upper():
    """Upper section of the port boarding ladder (retracted into the port hull cavity on drive 'ramp')."""
    rail_r = LADDER_RAIL_R
    top = 0.56
    rungs = [-GEAR + 0.38 + i * 0.30 for i in range(6)][3:]
    with mirrored(False), left_side():
        for f in (LADDER_F - 0.19, LADDER_F + 0.19):
            hook_u = top + 0.08
            # Hooks and stand-offs engage the hull sockets when deployed and stay outside the cockpit tub when stowed.
            pipe([V(f, rail_r, LADDER_SPLIT_U), V(f, rail_r, top), V(f, rail_r - 0.05, top + 0.06), V(f, 0.85, hook_u)], 0.021, "metal_bare", n=8)
            cyl((f, rail_r, LADDER_SPLIT_U - 0.01), (f, rail_r, LADDER_SPLIT_U + 0.04), 0.026, "metal_dark", n=8)
            brace_u = -0.06
            cyl((f, rail_r, brace_u), (f, 0.85, brace_u + 0.015), 0.016, "metal_dark", n=8)
        for u in rungs:
            cyl((LADDER_F - 0.19, rail_r, u), (LADDER_F + 0.19, rail_r, u), 0.017, "metal_bare", n=8)
            bar((LADDER_F - 0.14, rail_r, u + 0.012), (LADDER_F + 0.14, rail_r, u + 0.012), 0.05, 0.018, "rubber", kind="fine")


def build_ladder_lower():
    """Lower telescoping section of the port boarding ladder (nests up into ladder_upper before retracting)."""
    rail_r = LADDER_RAIL_R
    bottom = -GEAR + 0.30
    rungs = [-GEAR + 0.38 + i * 0.30 for i in range(6)][:3]
    with mirrored(False), left_side():
        for f in (LADDER_F - 0.19, LADDER_F + 0.19):
            cyl((f, rail_r, bottom), (f, rail_r, LADDER_SPLIT_U), 0.018, "metal_bare", n=8)
            cyl((f, rail_r, bottom - 0.004), (f, rail_r, bottom + 0.05), 0.025, "hazard", n=8)
        for u in rungs:
            cyl((LADDER_F - 0.19, rail_r, u), (LADDER_F + 0.19, rail_r, u), 0.017, "metal_bare", n=8)
            bar((LADDER_F - 0.14, rail_r, u + 0.012), (LADDER_F + 0.14, rail_r, u + 0.012), 0.05, 0.018, "rubber", kind="fine")


def _aim_frame(start, end):
    """Frame for a telescopic aim part (x along start->end, y = up x x, z = x x y), as 4x4 and report dict."""
    start, end = Vector(start), Vector(end)
    x = (end - start).normalized()
    y = Vector((0.0, 0.0, 1.0)).cross(x)
    y = y.normalized() if y.length > 1e-6 else Vector((0.0, 1.0, 0.0))
    z = x.cross(y)
    matrix = Matrix(((x[0], y[0], z[0], start[0]), (x[1], y[1], z[1], start[1]), (x[2], y[2], z[2], start[2]), (0.0, 0.0, 0.0, 1.0)))
    return matrix, {"origin": [round(float(v), 5) for v in start], "x": [round(float(v), 6) for v in x],
                    "y": [round(float(v), 6) for v in y], "z": [round(float(v), 6) for v in z],
                    "note": "this part's mesh is in this frame (x along it), not in ship space"}


def moving_parts():
    """Every moving part of the Shrike (retractable landing gear, gear bay doors, and telescoping
    port boarding ladder), modelled DEPLOYED, with SpaceShipParts.cpp motion definitions."""
    pt = lambda p: [round(float(p[0]), 4), round(float(p[1]), 4), round(float(p[2]), 4)]
    out = {}

    # Main landing gear (port and starboard): slide straight up into the engine nacelles; bay doors swing shut.
    m_scale, mf, mr, m_belly, m_top = _main_gear_geom()
    for side, sign in (("r", 1.0), ("l", -1.0)):
        def _build_main(sign=sign, mf=mf, mr=mr, m_scale=m_scale, m_top=m_top):
            with mirrored(False):
                if sign < 0:
                    with left_side(), placed((mf, mr, -GEAR), scale=m_scale):
                        gear_leg(m_top)
                else:
                    with placed((mf, mr, -GEAR), scale=m_scale):
                        gear_leg(m_top)
        out[f"gear_main_{side}"] = {
            "build": _build_main,
            "motion": {"drive": "gear", "window": [0.3, 1.0], "slide": [0.0, 0.0, 0.86]},
        }
        for which, out_s in (("in", -1.0), ("out", 1.0)):
            def _build_main_door(sign=sign, out_s=out_s, mf=mf, mr=mr, m_scale=m_scale, m_top=m_top):
                with mirrored(False):
                    if sign < 0:
                        with left_side(), placed((mf, mr, -GEAR), scale=m_scale):
                            bay_door_panel(m_top, 0.34, 0.74, -1.20, out_s, drop=0.34, slot="hull_secondary")
                    else:
                        with placed((mf, mr, -GEAR), scale=m_scale):
                            bay_door_panel(m_top, 0.34, 0.74, -1.20, out_s, drop=0.34, slot="hull_secondary")
            hinge_r = sign * (mr + out_s * 0.34 * m_scale)
            leaning = sign * out_s
            out[f"door_main_{which}_{side}"] = {
                "build": _build_main_door,
                "motion": {"drive": "gear", "window": [0.0, 0.3],
                           "turns": [{"pivot": pt((mf, hinge_r, m_belly)), "axis": [1.0, 0.0, 0.0], "deg": round(-105.0 * leaning, 2)}]},
            }

    # Nose landing gear: turns 90 deg about U then folds 90 deg aft under the cockpit floor; foot stays level; drag brace telescopes.
    n_scale, nf, nr, n_belly, n_top = _nose_gear_geom()
    nose_pivot = pt((nf, nr, -0.18))
    axle_u = -GEAR + 0.27 * n_scale
    sleeve = 0.27 + (n_top - 0.27) * 0.42
    hull_end = (nf - 0.90 * n_scale, nr, -GEAR + (n_top + 0.10) * n_scale)
    foot_end = (nf - 0.10 * n_scale, nr, -GEAR + (sleeve + 0.14) * n_scale)
    brace_len = (Vector(foot_end) - Vector(hull_end)).length
    brace_mat, brace_frame = _aim_frame(hull_end, foot_end)

    def _build_nose_leg():
        with placed((nf, nr, -GEAR), scale=n_scale), mirrored(False):
            gear_leg(n_top, side_brace=False, brace_reach=0.90, include_foot=False, include_strut=True, include_brace=False)

    def _build_nose_foot():
        with placed((nf, nr, -GEAR), scale=n_scale), mirrored(False):
            gear_leg(n_top, side_brace=False, brace_reach=0.90, include_foot=True, include_strut=False, include_brace=False)

    def _build_nose_brace():
        with mirrored(False):
            cyl((0.0, 0.0, 0.0), (brace_len * 0.58, 0.0, 0.0), 0.065 * n_scale, "metal_dark", n=14)
            cyl((brace_len * 0.50, 0.0, 0.0), (brace_len, 0.0, 0.0), 0.04 * n_scale, "metal_bare", n=12)

    out["gear_nose"] = {
        "build": _build_nose_leg,
        "motion": {"drive": "gear", "window": [0.3, 1.0],
                   "turns": [{"pivot": nose_pivot, "axis": [0.0, 0.0, 1.0], "deg": 90.0},
                             {"pivot": nose_pivot, "axis": [0.0, 1.0, 0.0], "deg": 90.0}]},
    }
    out["gear_nose_foot"] = {
        "build": _build_nose_foot,
        "motion": {"drive": "gear", "window": [0.3, 1.0], "parent": "gear_nose", "level": True,
                   "pivot": pt((nf, nr, axle_u))},
    }
    out["gear_nose_brace"] = {
        "build": _build_nose_brace,
        "frame": brace_mat,
        "motion": {"drive": "gear", "window": [0.3, 1.0], "parent": "gear_nose",
                   "aim": {"from": pt(hull_end), "to": pt(foot_end)}, "frame": brace_frame},
    }
    for side, sign in (("l", -1.0), ("r", 1.0)):
        def _build_nose_door(sign=sign, nf=nf, nr=nr, n_scale=n_scale, n_top=n_top):
            with placed((nf, nr, -GEAR), scale=n_scale), mirrored(False):
                bay_door_panel(n_top, 0.26, 0.56, -1.10, sign, drop=0.30, slot="armor_dark")
        out[f"door_nose_{side}"] = {
            "build": _build_nose_door,
            "motion": {"drive": "gear", "window": [0.0, 0.3],
                       "turns": [{"pivot": pt((nf, sign * 0.26 * n_scale, n_belly)), "axis": [1.0, 0.0, 0.0], "deg": round(-108.0 * sign, 2)}]},
        }

    # Port boarding ladder (drive "ramp"): lower section telescopes up into upper section, then the whole ladder slides flush into the hull cavity.
    out["ladder_upper"] = {
        "build": build_ladder_upper,
        "motion": {"drive": "ramp", "window": [0.0, 0.55], "slide": [0.0, 0.275, 0.02]},
    }
    out["ladder_lower"] = {
        "build": build_ladder_lower,
        "motion": {"drive": "ramp", "window": [0.45, 1.0], "parent": "ladder_upper", "slide": [0.0, 0.0, 0.79]},
    }
    return out


# ----------------------------------------------------------------------------------------------
# Fittings and markings.
# ----------------------------------------------------------------------------------------------

def build_fittings(outer, nacelle, wing):
    """Thrusters, aerials, probes, lights, hatches and markings."""
    # Reaction-control thruster clusters: on the nose, on the spine's flanks at the tail, under the tail.
    with on_surface(outer, S_BASE + 0.62, 2.5):
        rcs_block()
    with on_surface(outer, 1.45, 4.5):
        rcs_block()
    with mirrored(False), on_surface(outer, 0.62, 0.0, forward=(1, 0, 0)):
        rcs_block()
    # An L-shaped air-data probe low on each side of the nose, and a vane behind the sensor fairing.
    # (Nothing sticks out of the front of the nose: it ends in the fairing's flat face.)
    with on_surface(outer, S_BASE + 1.75, 2.5, forward=(1, 0, 0)):
        prism([V(0.03, -0.007, -0.02), V(-0.05, -0.007, -0.02), V(-0.02, -0.007, 0.075), V(0.02, -0.007, 0.075)], (0, 0.014, 0), "metal_dark", kind="fine")
        cyl((-0.02, 0, 0.066), (0.30, 0, 0.066), 0.011, "metal_bare", n=8, kind="raw")
        cyl((0.28, 0, 0.066), (0.34, 0, 0.066), 0.007, "metal_dark", n=6, kind="raw")
    # The fairing's flat front face: a dark sensor window in a bolted frame.
    face_f, face = OUTER[S_TIP]
    face_u = (face[0][1] + face[7][1]) / 2
    outline = [V(face_f - 0.01, r * 0.80, face_u + (u - face_u) * 0.72) for r, u in face]
    outline += [V(p[0], -p[1], p[2]) for p in reversed(outline[1:-1])]
    with mirrored(False):
        prism(outline, (0.028, 0, 0), "metal_dark", kind="plate")
        window = [V(face_f + 0.018, r * 0.60, face_u + 0.012 + (u - face_u) * 0.40) for r, u in face]
        window += [V(p[0], -p[1], p[2]) for p in reversed(window[1:-1])]
        prism(window, (0.004, 0, 0), "decal_dark", kind="raw")
        for r in (-0.118, 0.118):
            for u in (-0.042, 0.042):
                fastener((face_f + 0.018, r, face_u + u), (1, 0, 0), radius=0.007, slot="metal_bare")
    with on_surface(outer, S_CONE - 0.6, 3.5, forward=(1, 0, 0)):
        prism([V(0.05, -0.005, -0.02), V(-0.05, -0.005, -0.02), V(-0.09, -0.005, 0.06), V(-0.02, -0.005, 0.06)], (0, 0.010, 0), "metal_bare", kind="fine")
    with mirrored(False):
        # Along the spine: a blade aerial, the refuelling point, a beacon, a second aerial.
        # A dorsal fairing behind the canopy that carries on the canopy's line, with a heat-exchanger
        # grille let into its tail and an aerial on top.
        f0, f1 = OUTER[S_AFT][0] - 0.19, -3.45
        roof = lambda f: ring_at(f)[7][1]
        hexa([V(f0, -0.21, roof(f0) - 0.02), V(f0, 0.21, roof(f0) - 0.02), V(f0 - 0.10, 0.16, roof(f0 - 0.10) + 0.125), V(f0 - 0.10, -0.16, roof(f0 - 0.10) + 0.125),
              V(f1, -0.17, roof(f1) - 0.02), V(f1, 0.17, roof(f1) - 0.02), V(f1 + 0.50, 0.13, roof(f1 + 0.50) + 0.105), V(f1 + 0.50, -0.13, roof(f1 + 0.50) + 0.105)],
             "hull_secondary", kind="plate")
        top0, top1 = V(f0 - 0.10, 0, roof(f0 - 0.10) + 0.125), V(f1 + 0.50, 0, roof(f1 + 0.50) + 0.105)
        with placed(mix(top0, top1, 0.72), forward=top0 - top1):
            grille((-0.24, -0.095, -0.004), (0.24, 0.095, 0.012), 0, pitch=0.055)
        with placed(mix(top0, top1, 0.30), forward=top0 - top1):
            box((-0.22, -0.11, -0.01), (0.22, 0.11, 0.014), "hull_primary", kind="plate")
            for f in (-0.18, 0.18):
                for r in (-0.075, 0.075):
                    fastener((f, r, 0.014), (0, 0, 1), radius=0.008)
        with placed(mix(top0, top1, 0.30) + Vector((0, 0, 0.012)), forward=top0 - top1):
            blade_antenna(0.26)
        with on_surface(outer, 2.75, 7.0, forward=(1, 0, 0)):
            revolve((0, 0, 0), (0, 0, 1), [(-0.02, 0.10), (0.012, 0.10), (0.016, 0.085), (0.016, 0.0)], "metal_bare", n=16)
            revolve((0, 0, 0), (0, 0, 1), [(-0.02, 0.13), (0.006, 0.13), (0.006, 0.10), (-0.02, 0.10)], "hazard", n=16, loop=True)
            box((-0.05, -0.012, 0.016), (0.05, 0.012, 0.024), "metal_dark", kind="fine")
        with on_surface(outer, 2.2, 7.0, forward=(1, 0, 0)):
            cyl((0, 0, -0.01), (0, 0, 0.04), 0.06, "metal_dark", n=14)
            ball((0, 0, 0.055), 0.048, "light_red", n=12, kind="raw")
            note_light("beacon", (0, 0, 0.055))
        with on_surface(outer, 1.35, 7.0, forward=(1, 0, 0)):
            blade_antenna(0.24)
        # Under the belly: a beacon, an aerial, and a keel fairing with vents between the engines.
        with on_surface(outer, 8.5, 0.0, forward=(1, 0, 0)):
            cyl((0, 0, -0.01), (0, 0, 0.04), 0.06, "metal_dark", n=14)
            ball((0, 0, 0.055), 0.048, "light_red", n=12, kind="raw")
            note_light("beacon", (0, 0, 0.055))
        prism([V(-1.3, -0.24, -0.43), V(-1.7, -0.34, -0.43), V(-4.0, -0.34, -0.43), V(-4.5, -0.22, -0.43),
               V(-4.5, 0.22, -0.43), V(-4.0, 0.34, -0.43), V(-1.7, 0.34, -0.43), V(-1.3, 0.24, -0.43)], (0, 0, -0.09), "armor_dark", kind="plate")
        grille((-2.6, -0.26, -0.518), (-1.9, 0.26, -0.530), 0, pitch=0.07)
        grille((-3.8, -0.26, -0.518), (-3.1, 0.26, -0.530), 0, pitch=0.07)
        with placed((-4.25, 0.0, -0.49), forward=(1, 0, 0), up=(0, 0, -1)):
            blade_antenna(0.20, slot="metal_dark")
        # White tail light on the end of the stinger.
        tail_f, profile = OUTER[0]
        middle_u = (profile[0][1] + profile[7][1]) / 2
        rings = []
        for back, scale in ((-0.06, 1.04), (0.03, 1.0), (0.13, 0.72), (0.20, 0.42)):
            half = [V(tail_f - back, r * scale, middle_u + (u - middle_u) * scale) for r, u in profile]
            rings.append(half + [V(p[0], -p[1], p[2]) for p in reversed(half[1:-1])])
        loft_solid(rings, lambda station, edge: "metal_dark" if station < 2 else "armor_dark", kind="hard")
        lamp("nav_white_tail", "light_white", (tail_f - 0.208, -0.05, middle_u - 0.045), (tail_f - 0.20, 0.05, middle_u + 0.045))
    # Formation strips on the nose, access hatches on the lower hull, a rescue arrow by the canopy.
    with on_surface(outer, S_BASE + 1.2, 3.3, forward=(1, 0, 0)):
        box((-0.30, -0.03, -0.02), (0.30, 0.03, 0.010), "metal_dark")
        lamp("formation", "light_white", (-0.27, -0.016, 0.010), (0.27, 0.016, 0.015))
    # Three raked cooling gills each side of the nose, behind the gun bay: dark slots with a raised lip.
    for i in range(3):
        with on_surface(outer, S_BASE + 0.22 + i * 0.105, 3.30, forward=(1, 0, 0)):
            slot = [V(-0.022 - 0.045, -0.085, -0.03), V(0.022 - 0.045, -0.085, -0.03), V(0.022 + 0.045, 0.085, -0.03), V(-0.022 + 0.045, 0.085, -0.03)]
            prism(slot, (0, 0, 0.0312), "armor_dark", kind="raw")
            lip = [V(0.022 - 0.045, -0.085, -0.03), V(0.034 - 0.045, -0.085, -0.03), V(0.034 + 0.045, 0.085, -0.03), V(0.022 + 0.045, 0.085, -0.03)]
            prism(lip, (0, 0, 0.042), "metal_dark", kind="fine")
    for a, b in ((S_BASE - 1.5, 2.5), (S_HOOP + 0.95, 2.45)):
        with on_surface(outer, a, b):
            box((-0.22, -0.13, -0.03), (0.22, 0.13, 0.010), "hull_primary", kind="plate")
            for f in (-0.14, 0.14):
                cyl((f - 0.04, 0.13, 0.006), (f + 0.04, 0.13, 0.006), 0.012, "metal_bare", n=8, kind="raw")
            box((-0.03, -0.115, 0.010), (0.03, -0.07, 0.017), "metal_dark", kind="fine")
            box((-0.18, -0.02, 0.010), (-0.06, 0.02, 0.0115), "decal_dark", kind="raw")
    with on_surface(outer, S_BASE - 0.55, 3.30, forward=(0, 0, 1)):
        prism([V(0.10, 0.0, -0.03), V(-0.05, 0.07, -0.03), V(-0.05, -0.07, -0.03)], (0, 0, 0.0315), "hazard", kind="raw")
        for i, length in enumerate((0.13, 0.09)):
            box((-0.09 - i * 0.03, 0.10, -0.03), (-0.075 - i * 0.03, 0.10 + length, 0.0012), "decal_dark", kind="raw")
    # A bare blast plate on the keel ahead of the chin guns.
    plate(outer, (S_BASE + 2.78, S_CONE, 0, 1), "metal_bare", height=0.052, gap=0.03)
    # A dark anti-glare panel on the nose ahead of the windscreen.
    plate(outer, (S_BASE + 0.16, S_BASE + 1.0, 6.0, 7.0), "decal_dark", height=0.036, gap=0.03)


def build_stores():
    """A pylon under each outer wing panel, with a missile on its rail."""
    r = 3.30
    le, te, u, thick = wing_at(r)
    with placed((lerp(le, te, 0.46), r, u - thick * 0.4)):
        prism([V(0.50, -0.035, 0.06), V(-0.58, -0.035, 0.06), V(-0.44, -0.035, -0.17), V(0.30, -0.035, -0.17)], (0, 0.07, 0), "hull_secondary", kind="plate")
        box((0.44, -0.05, -0.215), (-0.52, 0.05, -0.165), "metal_dark")
        for f in (0.26, -0.34):
            box((f - 0.05, -0.03, -0.245), (f + 0.05, 0.03, -0.21), "metal_bare", kind="fine")
        for f in (0.36, 0.0, -0.40):
            fastener((f, 0.035, -0.05), (0, 1, 0), radius=0.012)
        axis = -0.31
        for side in (-1, 1):
            p = world((0.0, 0.0, axis))
            STORES.append({"name": "missile_" + ("left" if side < 0 else "right"), "kind": "missile on an under-wing pylon",
                           "point": [round(p[0], 3), round(side * p[1], 3), round(p[2], 3)], "direction": [1.0, 0.0, 0.0], "length": 1.88})
        revolve((0, 0, axis), (1, 0, 0), [(-0.95, 0.0), (-0.93, 0.068), (0.52, 0.068), (0.78, 0.046), (0.93, 0.0)],
                ["metal_dark", "hull_primary", "hull_primary", "metal_dark"], n=12)
        revolve((0.36, 0, axis), (1, 0, 0), [(0.0, 0.074), (0.07, 0.074), (0.07, 0.06), (0.0, 0.06)], "hull_accent", n=12, loop=True)
        revolve((-0.90, 0, axis), (1, 0, 0), [(0.0, 0.05), (-0.07, 0.058), (-0.07, 0.03), (0.0, 0.03)], "metal_dark", n=12, loop=True)
        for quarter in range(4):
            angle = math.pi / 4 + quarter * math.pi / 2
            radial = Vector((0, math.cos(angle), math.sin(angle)))
            across = radial.cross(Vector((1, 0, 0))) * 0.010
            for base, length, reach in ((Vector((-0.70, 0, axis)), 0.24, 0.19), (Vector((0.20, 0, axis)), 0.14, 0.13)):
                prism([base + radial * 0.06 + Vector((length, 0, 0)) - across / 2, base + radial * 0.06 + Vector((-length * 0.9, 0, 0)) - across / 2,
                       base + radial * reach + Vector((-length * 0.9, 0, 0)) - across / 2, base + radial * reach + Vector((-length * 0.25, 0, 0)) - across / 2],
                      across, "hull_secondary", kind="raw")


def build_parts(outer):
    nacelle = build_nacelles()
    wing = build_wings()
    build_fins()
    build_gear()
    build_guns(wing)
    build_stores()
    build_ladder(outer)
    build_fittings(outer, nacelle, wing)
