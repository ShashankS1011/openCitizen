"""Everything on the outside of the Halcyon's hull: the four engines, the sponsons and landing
gear, the cargo ramp, the dorsal spine and its fittings, the two turret rings, the forward guns,
radiators, aerials and lights."""

from halcyon_kit import *                                        # noqa: F401,F403
from halcyon_plan import *                                       # noqa: F401,F403

GEAR_FEET = []      # ground contact points, for the report
GUNS = []           # the fixed forward muzzles
RAMP_SPLIT = 6.65   # where the aft cargo ramp folds (inner leaf seals the tail well)
RAMP_FOLD_LIFT = 0.07
RAMP_CLOSED_UP_DEG = 18.5


class _reflected:
    """Reflects across R = 0 to build a port-side moving part from starboard measurements."""

    def __init__(self, on=True):
        self.on = on

    def __enter__(self):
        self.saved = Context.matrix
        if self.on:
            Context.matrix = Matrix.Diagonal((1.0, -1.0, 1.0, 1.0)) @ self.saved

    def __exit__(self, *exc):
        Context.matrix = self.saved


# ----------------------------------------------------------------------------------------------
# Engines.
# ----------------------------------------------------------------------------------------------

def build_engine(rng):
    """One main engine, built round its own axis (local F is the ship's F; the nozzle blows aft)."""
    x0 = TAIL_END
    stations = [(x0 + 1.4, 1.52, 1.50, 6.0), (x0 - 0.05, 1.52, 1.50, 5.0), (x0 - 0.9, 1.48, 1.48, 2.8), (x0 - 1.75, 1.40, 1.40, 2.0), (x0 - 2.3, 1.31, 1.31, 2.0)]
    rings = [super_ring(f, rr, ru, p, count=24) for f, rr, ru, p in stations]
    loft_solid(rings, "armor_dark")
    loft = Loft(rings)
    curved = dict(kind="curve", min_size=0.9, max_size=2.8, chamfers=0.0, gap=0.018, heights=(0.035, 0.045))
    armor(loft, (1.02, 2.0, 0, 24), rng, "hull_primary", bolts=0.0, details=0.2, vents=0.03, **curved)
    for b in range(0, 24, 4):
        plate(loft, (2.0, 2.28, b, b + 4), "hull_accent", height=0.05, gap=0.01, kind="curve")
    armor(loft, (2.28, 3.0, 0, 24), rng, "hull_secondary", bolts=0.0, details=0.0, **curved)
    armor(loft, (3.0, 4.0, 0, 24), rng, "metal_dark", bolts=0.0, details=0.0, **curved)
    axis = (1, 0, 0)
    e1, e2 = Vector((0, 1, 0)), Vector((0, 0, 1))
    # Nozzle: shroud ring, petals, the liner inside them, the glowing core and its plug.
    revolve((0, 0, 0), axis, [(x0 - 2.22, 1.345), (x0 - 2.58, 1.33), (x0 - 2.70, 1.25), (x0 - 2.70, 1.10), (x0 - 2.22, 1.10)],
            ["metal_bare", "metal_bare", "metal_dark", "armor_dark", "armor_dark"], n=48, loop=True)
    petals = 18
    for i in range(petals):
        a0, a1 = 2 * math.pi * (i + 0.05) / petals, 2 * math.pi * (i + 0.95) / petals
        corners = []
        for f, radius in ((x0 - 2.60, 1.25), (x0 - 3.65, 1.03)):
            for a, rad in ((a0, radius), (a1, radius), (a1, radius - 0.05), (a0, radius - 0.05)):
                corners.append(Vector((f, 0, 0)) + (e1 * math.cos(a) + e2 * math.sin(a)) * rad)
        hexa(corners, "metal_dark", kind="hard")
        if i % 2 == 0:
            am = (a0 + a1) / 2
            radial = e1 * math.cos(am) + e2 * math.sin(am)
            cyl(Vector((x0 - 2.52, 0, 0)) + radial * 1.39, Vector((x0 - 3.15, 0, 0)) + radial * 1.19, 0.024, "metal_bare", n=6, kind="raw")
    revolve((0, 0, 0), axis, [(x0 - 2.45, 1.20), (x0 - 3.62, 0.985), (x0 - 3.62, 0.95), (x0 - 2.45, 1.10)], "armor_dark", n=36, loop=True, kind="raw")
    cyl((x0 - 2.50, 0, 0), (x0 - 2.72, 0, 0), 1.12, "engine_glow", n=36, kind="raw")
    revolve((0, 0, 0), axis, [(x0 - 2.72, 0.46), (x0 - 3.10, 0.42), (x0 - 3.55, 0.25), (x0 - 3.95, 0.0)], "metal_dark", n=24)
    revolve((0, 0, 0), axis, [(x0 - 2.74, 0.80), (x0 - 2.86, 0.80), (x0 - 2.86, 0.72), (x0 - 2.74, 0.72)], "metal_dark", n=36, loop=True)
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        radial = e1 * math.cos(a) + e2 * math.sin(a)
        bar(Vector((x0 - 2.82, 0, 0)) + radial * 0.40, Vector((x0 - 2.82, 0, 0)) + radial * 1.08, 0.03, 0.14, "metal_dark", up=(1, 0, 0), kind="raw")
    # A heat-exchanger fairing along the top of the cowl.
    hexa([V(x0 + 0.3, -0.42, 1.44), V(x0 + 0.3, 0.42, 1.44), V(x0 + 0.1, 0.46, 1.74), V(x0 + 0.1, -0.46, 1.74),
          V(x0 - 2.05, -0.34, 1.30), V(x0 - 2.05, 0.34, 1.30), V(x0 - 1.60, 0.40, 1.62), V(x0 - 1.60, -0.40, 1.62)], "hull_secondary", kind="plate")
    grille((x0 - 1.35, -0.30, 1.60), (x0 - 0.35, 0.30, 1.66), 0, pitch=0.09)


def build_engines():
    rng = random.Random(31)
    with mirrored(True):
        for r in ENGINE_R[2:]:
            with placed((0.0, r, ENGINE_U)):
                build_engine(rng)
            cmesh_ring = [V(TAIL_END + 0.2, r + 1.45 * math.cos(a), ENGINE_U + 1.45 * math.sin(a)) for a in (math.pi / 4 * k + math.pi / 8 for k in range(8))]
            cprism(cmesh_ring, (-3.85, 0, 0), "exterior")
    for r in ENGINE_R:
        side = "port" if r < 0 else "starboard"
        NOZZLES.append({"name": f"main_{side}_{'outer' if abs(r) > 4 else 'inner'}", "point": [round(ENGINE_EXIT_F, 3), r, ENGINE_U],
                        "direction": [-1.0, 0.0, 0.0], "radius": 1.0})
    # Between the engines on the transom: service panels, a tail light, and the ramp floods under the tail.
    x = TAIL_END - 0.07
    with mirrored(False):
        box((x - 0.05, -0.55, 0.30), (x, 0.55, 2.35), "hull_primary", kind="plate")
        grille((x - 0.08, -0.40, 0.55), (x - 0.05, 0.40, 1.30), 2, pitch=0.08)
        box((x - 0.10, -0.26, 1.95), (x - 0.05, 0.26, 2.18), "metal_dark")
        lamp("nav_white_tail", "light_white", (x - 0.11, -0.20, 2.00), (x - 0.10, 0.20, 2.13))
        for r in (-1.6, 0.0, 1.6):
            box((TAIL_END + 0.25, r - 0.30, TAIL_UNDER - 0.10), (TAIL_END + 0.85, r + 0.30, TAIL_UNDER + 0.02), "metal_dark")
            lamp("ramp_flood", "light_white", (TAIL_END + 0.32, r - 0.22, TAIL_UNDER - 0.108), (TAIL_END + 0.78, r + 0.22, TAIL_UNDER - 0.10))
    with mirrored(True):
        box((x - 0.05, 4.05, 0.05), (x, 4.65, 2.60), "hull_primary", kind="plate")
        grille((x - 0.08, 4.15, 0.40), (x - 0.05, 4.55, 1.10), 2, pitch=0.08)
        pipe([V(x - 0.10, 4.20, 1.35), V(x - 0.10, 4.20, 2.45)], 0.05, "metal_bare", n=8)
        pipe([V(x - 0.10, 4.45, 1.35), V(x - 0.10, 4.45, 2.45)], 0.035, "hull_accent", n=8)


# ----------------------------------------------------------------------------------------------
# Sponsons and landing gear.
# ----------------------------------------------------------------------------------------------

def pod_ring(r, f0, f1, u0, u1, cut):
    c = cut
    return [V(f1 - c, r, u0), V(f1, r, u0 + c), V(f1, r, u1 - c), V(f1 - c, r, u1), V(f0 + c, r, u1), V(f0, r, u1 - c), V(f0, r, u0 + c), V(f0 + c, r, u0)]


SPONSON = [(3.20, -14.2, -1.8, -3.66, -2.20, 0.38), (4.70, -13.9, -2.3, -3.64, -2.36, 0.38),
           (6.30, -13.2, -3.2, -3.58, -2.60, 0.34), (6.85, -12.6, -4.0, -3.48, -2.78, 0.26)]


def build_sponsons():
    rng = random.Random(33)
    rings = [pod_ring(*s) for s in SPONSON]
    with mirrored(True):
        loft_solid(rings, "armor_dark")
        loft = Loft(rings)
        flat = dict(max_size=3.4, min_size=1.2, heights=(0.035, 0.045, 0.06), gap=0.02, chamfers=0.0, kind="curve")
        armor(loft, (0.25, 3, 1, 3), rng, "hull_secondary", bolts=0.2, details=0.15, **flat)        # leading face
        armor(loft, (0.25, 3, 3, 4), rng, "hull_primary", bolts=0.25, details=0.3, vents=0.02, **flat)   # top
        armor(loft, (0.25, 3, 4, 6), rng, "hull_secondary", bolts=0.2, details=0.15, **flat)
        armor(loft, (0.25, 3, 6, 9), rng, "armor_dark", bolts=0.1, details=0.1, **flat)            # underside and its chamfers
        # Tip cap, with the navigation light let into it.
        tip = SPONSON[-1]
        prism([p + Vector((0, 0.0, 0)) for p in pod_ring(tip[0] - 0.02, tip[1] + 0.15, tip[2] - 0.15, tip[3] + 0.08, tip[4] - 0.08, 0.2)], (0, 0.07, 0), "hull_secondary", kind="plate")
        box((-8.9, tip[0] + 0.03, -3.24), (-7.7, tip[0] + 0.075, -3.02), "metal_dark")
        # Hard points for collision.
        cprism([V(f, 3.4, u) for f, u in ((-14.0, -3.66), (-2.0, -3.66), (-2.0, -2.25), (-14.0, -2.25))], (0, 2.2, 0), "exterior")
        cprism([V(f, 5.6, u) for f, u in ((-13.3, -3.60), (-3.1, -3.60), (-3.1, -2.55), (-13.3, -2.55))], (0, 1.25, 0), "exterior")
        # Reaction-control clusters on the tip's shoulders.
        for a, b in ((2.3, 3.2), (2.3, 3.8)):
            with on_surface(loft, a, b, lift=0.05):
                rcs_block()
    tip = SPONSON[-1]
    with mirrored(False):
        for side, slot, name in ((-1, "light_red", "nav_red_port"), (1, "light_green", "nav_green_starboard")):
            r = side * (tip[0] + 0.075)
            lamp(name, slot, (-8.75, r, -3.20), (-7.85, r + side * 0.012, -3.06))


def gear_leg(top, twin=False, include_foot=True, include_strut=True, add_collision=False):
    """One landing gear leg, built upward from the middle of its foot on the ground (local origin).
    `top` is how far above the ground the leg disappears into the hull. Heavy and square: a big
    pad on a ball ankle, a fat oleo, scissor links in front and an A-brace behind."""
    pads = ((-0.62, 0.62),) if not twin else ((-1.38, -0.22), (0.22, 1.38))
    axle = 0.42
    sleeve = axle + (top - axle) * 0.48
    if include_foot:
        for r0, r1 in pads:
            mid = (r0 + r1) / 2
            outline = [V(0.80, r0 + 0.18, 0.05), V(0.80, r1 - 0.18, 0.05), V(0.62, r1, 0.05), V(-0.62, r1, 0.05),
                       V(-0.80, r1 - 0.18, 0.05), V(-0.80, r0 + 0.18, 0.05), V(-0.62, r0, 0.05), V(0.62, r0, 0.05)]
            prism(outline, (0, 0, 0.13), "armor_dark", kind="hard")
            prism([Vector((p[0] * 0.94, mid + (p[1] - mid) * 0.94, 0.0)) for p in outline], (0, 0, 0.055), "rubber", kind="raw")
            prism([Vector((p[0] * 0.78, mid + (p[1] - mid) * 0.74, 0.18)) for p in outline], (0, 0, 0.05), "metal_dark", kind="hard")
            for f in (-0.70, 0.70):
                box((f - 0.05, r0 + 0.22, 0.18), (f + 0.05, r1 - 0.22, 0.195), "hazard", kind="raw")
            for way in (-1, 1):                                              # stiffening webs up to the ankle
                hexa([V(way * 0.60, mid - 0.04, 0.18), V(way * 0.60, mid + 0.04, 0.18), V(way * 0.18, mid + 0.04, 0.18), V(way * 0.18, mid - 0.04, 0.18),
                      V(way * 0.24, mid - 0.04, 0.24), V(way * 0.24, mid + 0.04, 0.24), V(way * 0.18, mid + 0.04, 0.40), V(way * 0.18, mid - 0.04, 0.40)], "metal_dark")
            ball((0, mid, 0.36), 0.19, "metal_bare", n=16)
            revolve((0, mid, 0.23), (0, 0, 1), [(0.0, 0.26), (0.10, 0.26), (0.16, 0.20), (0.16, 0.0)], "metal_dark", n=20)
            bolt_circle((0, mid, 0.33), (0, 0, 1), 0.225, 8, size=0.018, slot="metal_bare")
        if twin:
            box((-0.16, -0.80, axle - 0.12), (0.16, 0.80, axle + 0.12), "metal_dark")
            cyl((0, -0.95, axle), (0, 0.95, axle), 0.10, "metal_bare", n=16)
        if add_collision:
            for r0, r1 in pads:
                cbox((-0.80, r0, 0.0), (0.80, r1, 0.20), "exterior")
    if include_strut:
        cyl((0, 0, axle - 0.02), (0, 0, sleeve + 0.15), 0.125, "metal_bare", n=24)
        cyl((0, 0, sleeve), (0, 0, top + 0.30), 0.215, "metal_dark", n=24)
        for u in (sleeve - 0.01, top - 0.16):
            revolve((0, 0, u), (0, 0, 1), [(0.0, 0.26), (0.09, 0.26), (0.09, 0.19), (0.0, 0.19)], "metal_bare", n=24, loop=True)
        bolt_circle((0, 0, sleeve + 0.08), (0, 0, 1), 0.225, 10, size=0.02, slot="metal_dark")
        # Rubber gaiter over the foot of the piston.
        boot, profile = axle + 0.10, []
        for k in range(5):
            profile += [(boot + k * 0.04, 0.14), (boot + k * 0.04 + 0.02, 0.175)]
        revolve((0, 0, 0), (0, 0, 1), [(boot - 0.01, 0.0)] + profile + [(boot + 0.20, 0.14), (boot + 0.21, 0.0)], "rubber", n=18)
        # Torque links: a scissor in front of the strut.
        elbow = V(0.62, 0, (sleeve + axle) / 2 + 0.10)
        for r in (-0.11, 0.11):
            bar(V(0.18, r, sleeve + 0.05), elbow + Vector((0, r, 0)), 0.05, 0.12, "metal_dark", up=(0, 1, 0))
            bar(elbow + Vector((0, r, 0)), V(0.12, r, axle + 0.04), 0.05, 0.12, "metal_dark", up=(0, 1, 0))
        cyl(elbow + Vector((0, -0.17, 0)), elbow + Vector((0, 0.17, 0)), 0.05, "metal_bare", n=12)
        # A-brace behind: two struts up and out to the hull, each with its own little piston.
        brace_span = 0.62 if twin else 0.42
        for side in (-1, 1):
            foot_end, hull_end = V(-0.16, side * 0.12, sleeve + 0.20), V(-1.10, side * brace_span, top + 0.10)
            cyl(foot_end, mix(foot_end, hull_end, 0.5), 0.05, "metal_bare", n=12)
            cyl(mix(foot_end, hull_end, 0.42), hull_end, 0.085, "metal_dark", n=14)
            ball(foot_end, 0.09, "metal_dark", n=10)
        # Hydraulic lines down the strut, and a landing light.
        pipe([V(-0.24, 0.07, top + 0.1), V(-0.24, 0.07, sleeve + 0.05), V(-0.17, 0.12, axle + 0.16), V(-0.08, 0.17, axle + 0.03)], 0.022, "rubber", n=6, kind="raw")
        pipe([V(-0.24, -0.07, top + 0.1), V(-0.24, -0.07, sleeve + 0.25), V(-0.20, -0.10, sleeve + 0.03)], 0.018, "metal_bare", n=6, kind="raw")
        cyl((0.19, 0, top - 0.34), (0.36, 0, top - 0.34), 0.11, "metal_dark", n=16)
        cyl((0.36, 0, top - 0.34), (0.37, 0, top - 0.34), 0.09, "light_white", n=16, kind="raw")
        note_light("landing", (0.37, 0, top - 0.34))
        if add_collision:
            cbox((-0.22, -0.22, 0.2), (0.22, 0.22, top + 0.2), "exterior")


def main_gear_door_panel(top, side):
    """One bay door hanging open on `side` (-1 inboard, +1 outboard) of a main sponson gear well."""
    hexa([V(0.95, side * 0.50, top), V(-1.45, side * 0.50, top), V(-1.45, side * 0.54, top), V(0.95, side * 0.54, top),
          V(0.88, side * 0.74, top - 0.52), V(-1.36, side * 0.74, top - 0.52), V(-1.36, side * 0.78, top - 0.52), V(0.88, side * 0.78, top - 0.52)],
         "hull_secondary", kind="plate")
    bar(V(0.90, side * 0.76, top - 0.52), V(-1.38, side * 0.76, top - 0.52), 0.05, 0.05, "hazard", kind="fine")
    for x in (0.5, -1.0):
        bar(V(x, side * 0.30, top + 0.02), V(x, side * 0.66, top - 0.34), 0.035, 0.035, "metal_bare", kind="fine")


def nose_gear_door_panel(top, side):
    """One bay door hanging open on `side` (-1 port, +1 starboard) of the nose gear well."""
    hexa([V(0.80, side * 0.42, top), V(-1.45, side * 0.42, top), V(-1.45, side * 0.46, top), V(0.80, side * 0.46, top),
          V(0.74, side * 0.62, top - 0.48), V(-1.36, side * 0.62, top - 0.48), V(-1.36, side * 0.66, top - 0.48), V(0.74, side * 0.66, top - 0.48)],
         "armor_dark", kind="plate")


def build_gear(shell):
    """Static gear bay recesses in the sponsons and breast keel; the retractable legs, feet and
    doors are exported as moving parts (see moving_parts())."""
    with mirrored(True):
        for f, r in MAIN_GEAR:
            top = -3.58 + GEAR
            with placed((f, r, -GEAR)):
                box((-1.45, -0.50, top - 0.03), (0.95, 0.50, top + 0.06), "metal_dark", kind="raw")
    for f, r in MAIN_GEAR:
        GEAR_FEET.extend([[f, r, -GEAR], [f, -r, -GEAR]])
    top = shell.bottom(NOSE_GEAR_F, 0.0) + GEAR + 0.02
    with placed((NOSE_GEAR_F, 0.0, -GEAR)), mirrored(False):
        box((-1.45, -0.42, top - 0.04), (0.80, 0.42, top + 0.08), "metal_dark", kind="raw")
    GEAR_FEET.extend([[NOSE_GEAR_F, -0.8, -GEAR], [NOSE_GEAR_F, 0.8, -GEAR]])


# ----------------------------------------------------------------------------------------------
# The cargo ramp.
# ----------------------------------------------------------------------------------------------

def ramp_frame():
    """The ramp's own frame: local F runs down the deck from the hinge, local U is square to the deck."""
    drop = DECK_LOWER + GEAR - 0.075
    angle = math.atan2(drop, RAMP_RUN)
    length = math.hypot(drop, RAMP_RUN)
    return (placed((RAMP_HINGE_F, 0.0, DECK_LOWER), forward=(-math.cos(angle), 0.0, -math.sin(angle)), up=(-math.sin(angle), 0.0, math.cos(angle))),
            length, angle)


def _ramp_ram_points(side_sign):
    """Actuator pins in ship space, ramp lowered: top clevis on the tail cheek, lower lug on ramp_inner."""
    frame, _, _ = ramp_frame()
    w = RAMP_HALF
    with frame:
        lug = world((2.25, -(w + 0.12), 0.10))
    lug = V(lug[0], side_sign * abs(lug[1]), lug[2])
    top = V(RAMP_HINGE_F - 3.3, side_sign * 2.60, -1.25)
    return top, lug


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


def build_ramp_leaf(inner=True):
    """One leaf of the folding aft cargo ramp (inner seals the tail well; outer folds deck-to-deck
    over it and carries the toe wedge). Built without static hull colliders: SpaceShipParts.cpp
    gives moving ramp parts complex collision from their own mesh."""
    frame, length, angle = ramp_frame()
    w = RAMP_HALF
    f0, f1 = (0.0, RAMP_SPLIT - 0.003) if inner else (RAMP_SPLIT + 0.003, length)
    depth = lambda x: lerp(-0.34, -0.045, x / length)
    with frame, mirrored(False):
        # The slab is a wedge: deep at the hinge, thin at the foot.
        hexa([V(f0, -w, depth(f0)), V(f0, w, depth(f0)), V(f0, w, -0.03), V(f0, -w, -0.03),
              V(f1, -w, depth(f1)), V(f1, w, depth(f1)), V(f1, w, -0.03), V(f1, -w, -0.03)], "armor_dark")
        # Deck plates: their tops at local U = 0 are the continuous walking surface.
        f = f0
        while f < f1 - 0.01:
            g = min(f + 0.96, f1)
            for r0, r1, slot in ((-w + 0.30, -0.012, "floor_grate"), (0.012, w - 0.30, "floor_grate")):
                box((f + 0.006, r0, -0.035), (g - 0.006, r1, 0.0), slot, kind="floor")
            for side in (-1, 1):
                box((f + 0.006, side * (w - 0.288), -0.035), (g - 0.006, side * w, 0.0), "hazard", kind="floor")
            f = g
        # Underside hull plating (closes the upswept tail underside when the ramp is up).
        segs = 4 if inner else 1
        a0, a1 = max(f0 + 0.12, 0.20), min(f1 - 0.10, length - 0.15)
        if a1 > a0 + 0.2:
            for i in range(segs):
                p0 = lerp(a0, a1, i / segs)
                p1 = lerp(a0, a1, (i + 1) / segs)
                d0, d1 = depth(p0), depth(p1)
                for r0, r1 in ((-w + 0.06, -0.02), (0.02, w - 0.06)):
                    hexa([V(p0 + 0.02, r0, d0 - 0.05), V(p0 + 0.02, r1, d0 - 0.05), V(p0 + 0.02, r1, d0 + 0.02), V(p0 + 0.02, r0, d0 + 0.02),
                          V(p1 - 0.02, r0, d1 - 0.05), V(p1 - 0.02, r1, d1 - 0.05), V(p1 - 0.02, r1, d1 + 0.02), V(p1 - 0.02, r0, d1 + 0.02)],
                         "armor_dark" if (i + (0 if inner else 1)) % 2 else "hull_secondary", kind="plate")
        # Side kerbs, actuator lugs (on inner leaf) and sill / fold hinge knuckles.
        for side in (-1, 1):
            k0, k1 = max(f0, 0.30), min(f1, length - 0.15)
            if k1 > k0 + 0.1:
                box((k0, side * w, -0.06), (k1, side * (w + 0.09), 0.10), "metal_dark")
            if inner:
                box((2.05, side * (w + 0.03), -0.10), (2.45, side * (w + 0.20), 0.16), "metal_bare")
            reach = (w + 0.09, w + 0.145) if inner else (w + 0.145, w + 0.20)
            cyl((RAMP_SPLIT, side * reach[0], RAMP_FOLD_LIFT), (RAMP_SPLIT, side * reach[1], RAMP_FOLD_LIFT), 0.055, "metal_bare", n=12)
            lug = (RAMP_SPLIT - 0.18, RAMP_SPLIT - 0.003) if inner else (RAMP_SPLIT + 0.003, RAMP_SPLIT + 0.18)
            box((lug[0], side * reach[0], -0.06), (lug[1], side * reach[1], RAMP_FOLD_LIFT), "metal_dark")
        if inner:
            for r in (-2.0, -1.2, -0.4, 0.4, 1.2, 2.0):
                cyl((0.02, r - 0.26, -0.17), (0.02, r + 0.26, -0.17), 0.12, "metal_bare", n=16)
            # Thin cover strip across the fold joint so there is never a walkable gap.
            box((RAMP_SPLIT - 0.10, -w + 0.04, 0.0), (RAMP_SPLIT + 0.018, w - 0.04, 0.004), "hazard", kind="raw")
    if not inner:
        # Toe plate: a wedge from the end of the outer leaf's deck down to the ground.
        foot = RAMP_HINGE_F - RAMP_RUN
        with mirrored(False):
            hexa([V(foot + 0.03, -w, -GEAR), V(foot + 0.03, w, -GEAR), V(foot + 0.03, w, -GEAR + 0.076), V(foot + 0.03, -w, -GEAR + 0.076),
                  V(foot - 0.42, -w, -GEAR), V(foot - 0.42, w, -GEAR), V(foot - 0.42, w, -GEAR + 0.008), V(foot - 0.42, -w, -GEAR + 0.008)], "metal_bare")


def build_ramp_ram(side_sign):
    """One telescoping hydraulic ramp actuator, built in its own aim frame (x along start->end)."""
    start, end = _ramp_ram_points(side_sign)
    n = (end - start).length
    with mirrored(False):
        ball((0.0, 0.0, 0.0), 0.13, "metal_bare", n=12)
        cyl((0.0, 0.0, 0.0), (n * 0.58, 0.0, 0.0), 0.10, "metal_dark", n=16)
        cyl((n * 0.55, 0.0, 0.0), (n, 0.0, 0.0), 0.055, "metal_bare", n=12)
        ball((n, 0.0, 0.0), 0.09, "metal_bare", n=12)


def build_ramp():
    """Static cheek mounting brackets for the ramp actuators, and report metadata. The folding
    ramp leaves and telescoping rams are built as moving parts (see moving_parts())."""
    _, _, angle = ramp_frame()
    top = V(RAMP_HINGE_F - 3.3, 2.60, -1.25)
    with mirrored(True):
        box((top[0] - 0.20, 2.54, top[2] - 0.18), (top[0] + 0.20, 2.72, top[2] + 0.18), "metal_dark")
    NOTES["ramp"] = {"hinge_f": RAMP_HINGE_F, "hinge_u": DECK_LOWER, "half_width": RAMP_HALF, "split_m": RAMP_SPLIT,
                     "slope_deg": round(math.degrees(angle), 2),
                     "note": "retractable two-leaf folding cargo ramp (parts ramp_inner, ramp_outer, ramp_ram_port, ramp_ram_starboard; drive ramp)"}


def moving_parts(shell):
    """Every moving part of the Halcyon (retractable landing gear legs, feet, bay doors, and
    folding aft cargo ramp + rams), modelled DEPLOYED, with SpaceShipParts.cpp motion dicts."""
    pt = lambda p: [round(float(p[0]), 4), round(float(p[1]), 4), round(float(p[2]), 4)]
    out = {}

    # Folding aft cargo ramp (drive "ramp"): outer leaf folds deck-to-deck over inner leaf, then inner swings up shut in the tail well.
    _, _, angle = ramp_frame()
    down = Vector((-math.cos(angle), 0.0, -math.sin(angle)))
    normal = Vector((-math.sin(angle), 0.0, math.cos(angle)))
    hinge = V(RAMP_HINGE_F, 0.0, DECK_LOWER)
    fold = hinge + down * RAMP_SPLIT + normal * RAMP_FOLD_LIFT
    close_deg = round(math.degrees(angle) + RAMP_CLOSED_UP_DEG, 3)

    out["ramp_inner"] = {
        "build": lambda: build_ramp_leaf(inner=True),
        "motion": {"drive": "ramp", "window": [0.0, 0.65],
                   "turns": [{"pivot": pt(hinge), "axis": [0.0, 1.0, 0.0], "deg": close_deg}]},
    }
    out["ramp_outer"] = {
        "build": lambda: build_ramp_leaf(inner=False),
        "motion": {"drive": "ramp", "window": [0.60, 1.0], "parent": "ramp_inner",
                   "turns": [{"pivot": pt(fold), "axis": [0.0, 1.0, 0.0], "deg": 180.0}]},
    }
    for s, sname in ((-1.0, "port"), (1.0, "starboard")):
        start, end = _ramp_ram_points(s)
        fmat, fdict = _aim_frame(start, end)
        out[f"ramp_ram_{sname}"] = {
            "build": (lambda s=s: build_ramp_ram(s)),
            "frame": fmat,
            "motion": {"drive": "ramp", "window": [0.0, 0.65], "parent": "ramp_inner",
                       "aim": {"from": pt(start), "to": pt(end)}, "frame": fdict},
        }

    # Main landing gear (drive "gear"): four legs in the lower sponsons fold fore/aft toward each other inside the sponson cavity.
    main_top = -3.58 + GEAR
    main_specs = (("aft", MAIN_GEAR[0][0], MAIN_GEAR[0][1], -90.0), ("fwd", MAIN_GEAR[1][0], MAIN_GEAR[1][1], 90.0))
    for pos, mf, mr, fold_deg in main_specs:
        for side, sign in (("r", 1.0), ("l", -1.0)):
            key = f"gear_main_{pos}_{side}"
            piv = pt((mf, sign * mr, -3.02))

            def _build_leg(sign=sign, mf=mf, mr=mr, main_top=main_top):
                with mirrored(False), _reflected(sign < 0), placed((mf, mr, -GEAR)):
                    gear_leg(main_top, include_foot=False, include_strut=True)

            def _build_foot(sign=sign, mf=mf, mr=mr, main_top=main_top):
                with mirrored(False), _reflected(sign < 0), placed((mf, mr, -GEAR)):
                    gear_leg(main_top, include_foot=True, include_strut=False)

            out[key] = {
                "build": _build_leg,
                "motion": {"drive": "gear", "window": [0.3, 1.0],
                           "turns": [{"pivot": piv, "axis": [0.0, 0.0, 1.0], "deg": 90.0 * sign},
                                     {"pivot": piv, "axis": [0.0, 1.0, 0.0], "deg": fold_deg}]},
            }
            out[key + "_foot"] = {
                "build": _build_foot,
                "motion": {"drive": "gear", "window": [0.3, 1.0], "parent": key, "level": True,
                           "pivot": pt((mf, sign * mr, -GEAR + 0.42))},
            }
            for which, out_s in (("in", -1.0), ("out", 1.0)):
                def _build_door(sign=sign, out_s=out_s, mf=mf, mr=mr, main_top=main_top):
                    with mirrored(False), _reflected(sign < 0), placed((mf, mr, -GEAR)):
                        main_gear_door_panel(main_top, out_s)
                hinge_r = sign * (mr + out_s * 0.50)
                leaning = sign * out_s
                out[f"door_main_{pos}_{which}_{side}"] = {
                    "build": _build_door,
                    "motion": {"drive": "gear", "window": [0.0, 0.3],
                               "turns": [{"pivot": pt((mf, hinge_r, -3.58)), "axis": [1.0, 0.0, 0.0], "deg": round(-112.0 * leaning, 2)}]},
                }

    # Nose landing gear (drive "gear"): slides straight up into the tall forward breast compartment ahead of gunnery; bay doors swing shut.
    nose_belly = shell.bottom(NOSE_GEAR_F, 0.0) + 0.02
    nose_top = nose_belly + GEAR

    def _build_nose():
        with placed((NOSE_GEAR_F, 0.0, -GEAR)), mirrored(False):
            gear_leg(nose_top, twin=True, include_foot=True, include_strut=True)

    out["gear_nose"] = {
        "build": _build_nose,
        "motion": {"drive": "gear", "window": [0.3, 1.0], "slide": [0.0, 0.0, 2.25]},
    }
    for side, sign in (("l", -1.0), ("r", 1.0)):
        def _build_nose_door(sign=sign, nose_top=nose_top):
            with placed((NOSE_GEAR_F, 0.0, -GEAR)), mirrored(False):
                nose_gear_door_panel(nose_top, sign)
        out[f"door_nose_{side}"] = {
            "build": _build_nose_door,
            "motion": {"drive": "gear", "window": [0.0, 0.3],
                       "turns": [{"pivot": pt((NOSE_GEAR_F, sign * 0.42, nose_belly)), "axis": [1.0, 0.0, 0.0], "deg": round(-110.0 * sign, 2)}]},
        }
    return out


# ----------------------------------------------------------------------------------------------
# Dorsal spine, turret rings, radiators, aerials.
# ----------------------------------------------------------------------------------------------

SPINE = [(1.30, -0.12), (1.16, 0.50), (0.74, 0.80), (0.0, 0.80)]     # half section: (R, U above the roof)


def build_spine(shell):
    stations = [(12.3, 0.35, 0.15), (11.4, 0.75, 0.8), (9.0, 0.85, 1.0), (6.0, 1.0, 1.0), (2.0, 1.0, 1.0), (-2.0, 1.0, 1.0), (-7.0, 1.0, 1.0),
                (-10.0, 1.15, 1.0), (-13.5, 1.15, 1.0), (-16.6, 1.15, 0.9), (-17.9, 0.8, 0.25)]

    def half(f, wide, high):
        base = shell.top(f, 1.1 * wide)
        return [V(f, r * wide, base + (u * high if u > 0 else u)) for r, u in SPINE]

    halves = [half(*s) for s in stations]
    with mirrored(False):
        loft_solid([h + [V(p[0], -p[1], p[2]) for p in reversed(h[:-1])] for h in halves], "armor_dark")
    loft = HullLoft(list(reversed(halves)))
    rng = random.Random(13)
    n = len(stations) - 1
    with mirrored(True):
        armor(loft, (0, n, 0, 1), rng, "hull_secondary", max_size=3.0, min_size=1.0, vents=0.10, bolts=0.0, chamfers=0.0, kind="curve", gap=0.018, details=0.1)
        armor(loft, (0, n, 1, 2), rng, "hull_secondary", max_size=3.2, min_size=1.0, chamfers=0.0, kind="curve", gap=0.018, bolts=0.0, details=0.1)
        armor(loft, (0, n, 2, 3), rng, "hull_primary", max_size=3.2, min_size=1.0, chamfers=0.0, kind="curve", gap=0.018, bolts=0.0, details=0.3)
    top = lambda f: shell.top(f, 1.1) + 0.80
    with mirrored(False):
        # The dorsal turret ring: a drum on the spine with a bolted race for the turret to turn on.
        t = TURRET_DORSAL
        base = shell.top(t["f"], 1.3)
        revolve((t["f"], 0, 0), (0, 0, 1), [(base - 0.15, 1.85), (base + 0.74, 1.66), (t["u"] - 0.10, 1.42), (t["u"] - 0.10, 1.30), (t["u"], 1.30), (t["u"], 0.0)],
                ["hull_secondary", "hull_primary", "metal_dark", "metal_dark", "metal_bare"], n=40, kind="curve")
        torus((t["f"], 0, t["u"] - 0.02), (0, 0, 1), 1.30, 0.035, "metal_dark", n=40, m=6)
        bolt_circle((t["f"], 0, t["u"] - 0.10), (0, 0, 1), 1.36, 20, size=0.026)
        cprism(ngon(1.6, base - 0.1, n=10, centre=(t["f"], 0.0)), (0, 0, t["u"] - base + 0.1), "exterior")
        for i in range(4):
            a = math.pi / 4 + math.pi / 2 * i
            with placed((t["f"] + math.cos(a) * 1.60, math.sin(a) * 1.60, base + 0.55), forward=(-math.sin(a), math.cos(a), 0)):
                box((-0.22, -0.10, -0.2), (0.22, 0.10, 0.26), "hazard", kind="hard")
        # A sensor dome, a docking collar with its hatch, the beacon and aerials.
        with placed((9.6, 0.0, top(9.6) - 0.02)):
            revolve((0, 0, 0), (0, 0, 1), [(-0.03, 0.62), (0.05, 0.62), (0.09, 0.55), (0.09, 0.0)], "metal_dark", n=32)
            ball((0, 0, 0.09), 0.48, "hull_secondary", n=28, squash=0.62)
        with placed((3.6, 0.0, top(3.6))):
            revolve((0, 0, 0), (0, 0, 1), [(-0.05, 0.82), (0.08, 0.82), (0.16, 0.74), (0.16, 0.60), (-0.05, 0.60)],
                    ["metal_dark", "metal_bare", "metal_bare", "metal_dark", "metal_dark"], n=44, loop=True)
            revolve((0, 0, 0), (0, 0, 1), [(-0.05, 0.60), (0.09, 0.60), (0.11, 0.54), (0.11, 0.0)], "hull_secondary", n=44)
            box((-0.44, -0.05, 0.10), (0.44, 0.05, 0.14), "metal_dark")
            cyl((0, 0, 0.10), (0, 0, 0.17), 0.12, "metal_bare", n=18)
            bolt_circle((0, 0, 0.08), (0, 0, 1), 0.78, 16, size=0.024)
            for i in range(4):
                a = math.pi / 4 + math.pi / 2 * i
                box((math.cos(a) * 0.68 - 0.07, math.sin(a) * 0.68 - 0.07, 0.14), (math.cos(a) * 0.68 + 0.07, math.sin(a) * 0.68 + 0.07, 0.19), "hazard", kind="fine")
        for f, height in ((7.2, 0.62), (0.4, 0.5), (-8.6, 0.55)):
            with placed((f, 0.0, top(f) + 0.02)):
                blade_antenna(height)
        f = -1.0
        cyl((f, 0, top(f)), (f, 0, top(f) + 0.10), 0.10, "metal_dark", n=14)
        ball((f, 0, top(f) + 0.13), 0.08, "light_red", n=12, kind="raw")
        note_light("beacon", (f, 0, top(f) + 0.13))
        # A mast behind the bridge: two whips and a small dish.
        f = 13.3
        u = shell.top(f)
        box((f - 0.35, -0.30, u - 0.05), (f + 0.35, 0.30, u + 0.10), "hull_secondary", kind="plate")
        prism([V(f + 0.22, -0.035, u + 0.08), V(f - 0.28, -0.035, u + 0.08), V(f - 0.62, -0.035, u + 1.35), V(f - 0.40, -0.035, u + 1.35)], (0, 0.07, 0), "hull_secondary", kind="plate")
        cyl((f - 0.52, 0, u + 1.33), (f - 0.90, 0, u + 2.9), 0.014, "metal_dark", n=6, kind="raw")
        with placed((f - 0.12, 0.0, u + 0.78), forward=(1.0, 0.0, 0.45)):
            revolve((0, 0, 0), (1, 0, 0), [(0.10, 0.0), (0.12, 0.20), (0.20, 0.34), (0.24, 0.36), (0.20, 0.36), (0.09, 0.21), (0.06, 0.0)], "metal_bare", n=24)
            cyl((0.10, 0, 0), (0.38, 0, 0), 0.016, "metal_dark", n=6, kind="raw")
    with mirrored(True):
        handhold((6.4, 1.02, top(6.4) - 0.20), (4.9, 1.02, top(4.9) - 0.20), (0, 0.7, 0.7))
        handhold((2.3, 1.02, top(2.3) - 0.20), (0.9, 1.02, top(0.9) - 0.20), (0, 0.7, 0.7))
        # Radiators on the engine house: combs of thin fins on a dark bed, either side of the spine.
        bed = lambda f, r: shell.top(f, r)
        f0, f1 = -16.9, -10.9
        for r0, r1 in ((1.9, 3.5), (4.5, 6.9)):
            u = min(bed(f0, r1), bed(f1, r1)) - 0.02
            hexa([V(f0, r0, bed(f0, r0) - 0.10), V(f0, r1, bed(f0, r1) - 0.10), V(f0, r1, bed(f0, r1) + 0.10), V(f0, r0, bed(f0, r0) + 0.10),
                  V(f1, r0, bed(f1, r0) - 0.10), V(f1, r1, bed(f1, r1) - 0.10), V(f1, r1, bed(f1, r1) + 0.10), V(f1, r0, bed(f1, r0) + 0.10)], "hull_secondary", kind="plate")
            count = int((r1 - r0 - 0.2) / 0.34)
            for i in range(count):
                r = r0 + 0.2 + i * (r1 - r0 - 0.4) / max(1, count - 1)
                ub = bed(-13.9, r)
                prism([V(f0 + 0.25, r - 0.03, ub + 0.05), V(f1 - 0.25, r - 0.03, ub + 0.05), V(f1 - 0.65, r - 0.03, ub + 0.52), V(f0 + 0.45, r - 0.03, ub + 0.52)],
                      (0, 0.06, 0), "metal_bare" if i % 3 else "metal_dark", kind="plate")
            for f in (f0 + 0.9, (f0 + f1) / 2, f1 - 1.1):
                box((f - 0.06, r0 + 0.1, bed(f, r0) + 0.30), (f + 0.06, r1 - 0.1, bed(f, r1) + 0.36), "metal_dark")
        # Formation light strips along the house's leading edge, and RCS clusters on its tips.
        for a, b in ((shell.S["hinge"] + 0.5, 6.5), (shell.S["stern"] + 0.6, 6.5)):
            with on_surface(shell.outer, a, b, lift=0.06):
                rcs_block()
        with on_surface(shell.outer, shell.S["house"] - 0.5, 7.5, lift=0.06):
            box((-0.9, -0.07, -0.03), (0.9, 0.07, 0.014), "metal_dark")
            lamp("formation", "light_white", (-0.82, -0.035, 0.014), (0.82, 0.035, 0.022))
        for a, b in ((shell.S["head"] + 0.5, 5.5), (shell.S["neck"] + 0.8, 6.5)):
            with on_surface(shell.outer, a, b, lift=0.05):
                rcs_block()
    # The ventral turret ring: a shallow fairing under the keel.
    with mirrored(False):
        t = TURRET_VENTRAL
        keel = shell.bottom(t["f"], 0.0)
        revolve((t["f"], 0, 0), (0, 0, -1), [(-keel - 0.12, 1.70), (-keel + 0.06, 1.55), (-t["u"] - 0.02, 1.42), (-t["u"] - 0.02, 1.30), (-t["u"], 1.30), (-t["u"], 0.0)],
                ["armor_dark", "hull_secondary", "metal_dark", "metal_dark", "metal_bare"], n=40, kind="curve")
        bolt_circle((t["f"], 0, t["u"] + 0.03), (0, 0, -1), 1.36, 20, size=0.026)
        cprism(ngon(1.55, t["u"], n=10, centre=(t["f"], 0.0)), (0, 0, keel - t["u"] + 0.1), "exterior")
        # A belly beacon and two keel strakes for it to hide behind.
        f = -9.0
        ball((f, 0, -3.83), 0.08, "light_red", n=12, kind="raw")
        cyl((f, 0, -3.82), (f, 0, -3.74), 0.10, "metal_dark", n=14)
        note_light("beacon", (f, 0, -3.83))
    with mirrored(True):
        prism([V(4.6, 2.55, -3.74), V(-10.6, 2.55, -3.74), V(-10.3, 2.55, -3.98), V(4.0, 2.55, -3.98)], (0, 0.12, 0), "armor_dark", kind="plate")


# ----------------------------------------------------------------------------------------------
# The two fixed forward guns, in pods on the flanks of the breast.
# ----------------------------------------------------------------------------------------------

def build_guns(shell):
    with mirrored(True), placed((0.0, GUN_R, GUN_U)):
        stations = [(5.6, 0.30, 0.34, 2.6), (6.3, 0.46, 0.50, 3.2), (8.6, 0.46, 0.50, 3.2), (9.5, 0.36, 0.38, 2.6), (9.9, 0.24, 0.24, 2.0)]
        rings = [super_ring(f, rr, ru, p, count=16) for f, rr, ru, p in stations]
        loft_solid(rings, "armor_dark")
        loft = Loft(rings)
        rng = random.Random(71)
        armor(loft, (0.1, 3, 0, 16), rng, "hull_secondary", max_size=2.4, min_size=0.9, chamfers=0.0, kind="curve", bolts=0.0, vents=0.06)
        armor(loft, (3, 4, 0, 16), rng, "metal_dark", max_size=2.4, min_size=0.9, chamfers=0.0, kind="curve", bolts=0.0, details=0.0)
        # The pylon that carries the pod on the hull.
        hexa([V(6.1, -0.95, -0.10), V(6.1, -0.95, 0.42), V(6.1, -0.30, 0.30), V(6.1, -0.30, -0.14),
              V(8.4, -1.30, 0.05), V(8.4, -1.30, 0.50), V(8.4, -0.30, 0.30), V(8.4, -0.30, -0.14)], "hull_secondary", kind="plate")
        # Barrel: a jacket with cooling slots, the tube, and a slotted muzzle brake.
        axis = (1, 0, 0)
        revolve((0, 0, 0), axis, [(9.8, 0.20), (10.0, 0.20), (10.05, 0.17), (11.2, 0.17), (11.25, 0.14), (9.8, 0.14)], "metal_dark", n=20, loop=True)
        cyl((9.7, 0, 0), (GUN_MUZZLE_F - 0.02, 0, 0), 0.105, "metal_bare", n=18)
        for i in range(6):
            a = 2 * math.pi * i / 6
            for f in (10.25, 10.72):
                with placed((f, 0.172 * math.cos(a), 0.172 * math.sin(a)), up=(0, math.cos(a), math.sin(a))):
                    box((0.0, -0.035, -0.01), (0.32, 0.035, 0.004), "armor_dark", kind="raw")
        revolve((0, 0, 0), axis, [(GUN_MUZZLE_F - 0.52, 0.105), (GUN_MUZZLE_F - 0.50, 0.165), (GUN_MUZZLE_F - 0.05, 0.165), (GUN_MUZZLE_F, 0.14),
                                  (GUN_MUZZLE_F, 0.075), (GUN_MUZZLE_F - 0.52, 0.075)], "metal_dark", n=20, loop=True)
        for f in (GUN_MUZZLE_F - 0.40, GUN_MUZZLE_F - 0.25):
            for side in (-1, 1):
                box((f, side * 0.150, -0.05), (f + 0.09, side * 0.170, 0.05), "armor_dark", kind="raw")
        cyl((GUN_MUZZLE_F - 0.5, 0, 0), (GUN_MUZZLE_F - 0.35, 0, 0), 0.072, "armor_dark", n=12, kind="raw")
        cbox((5.8, -0.5, -0.5), (9.9, 0.5, 0.5), "exterior")
    for side, name in ((-1, "gun_port"), (1, "gun_starboard")):
        GUNS.append({"name": name, "point": [GUN_MUZZLE_F, side * GUN_R, GUN_U], "direction": [1.0, 0.0, 0.0]})


def build_outside(shell):
    with section("engines"):
        build_engines()
    with section("sponsons"):
        build_sponsons()
    with section("gear"):
        build_gear(shell)
    with section("ramp"):
        build_ramp()
    with section("spine"):
        build_spine(shell)
    with section("guns"):
        build_guns(shell)
