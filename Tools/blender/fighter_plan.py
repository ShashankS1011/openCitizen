"""The Shrike's measurements: where everything is, shared by the fighter_*.py modules.

Ship space, in metres: F forward (toward the nose), R right, U up. The origin is on the centreline,
on the cockpit floor, under the front edge of the pilot's seat. Landed, the feet stand on U = -GEAR.
"""

import math

NAME = "ship_shrike"
GEAR = 1.25                    # cockpit floor height above the ground when landed
SEAT_F = -0.27                 # the middle of the seat pan; its front edge is at F = 0
SEAT_RISE = 0.09               # the seat stands on a low plinth
EYE = (SEAT_F - 0.10, 0.0, 1.37)

# Outer skin of the fuselage, tail to nose. Each station is F and eight points (R, U) from the keel
# up one side to the roof centreline: keel, keel edge, lower chine, lower side, waist (the canopy
# sill along the cockpit), shoulder, roof edge, roof centre. From the aft arch to the foot of the
# windscreen the last four are the canopy: a teardrop that peaks over the pilot's head. Behind it
# the spine falls away to a stinger between the engines; ahead of it the nose droops, so the pilot
# looks down over it, and ends blunt: a short full taper to a rounded sensor fairing about half as
# wide as the hull is at the foot of the windscreen. (Its top line is the old needle nose's, which
# lay just under the pilot's line of sight over the cowl: do not raise it.)
OUTER = [
    (-6.25, [(0.0, 0.12), (0.11, 0.12), (0.19, 0.18), (0.22, 0.31), (0.20, 0.44), (0.13, 0.50), (0.06, 0.52), (0.0, 0.52)]),
    (-5.30, [(0.0, -0.28), (0.34, -0.28), (0.58, -0.12), (0.66, 0.24), (0.60, 0.60), (0.40, 0.76), (0.20, 0.82), (0.0, 0.84)]),
    (-4.20, [(0.0, -0.42), (0.46, -0.42), (0.80, -0.20), (0.88, 0.26), (0.80, 0.72), (0.52, 0.94), (0.26, 1.03), (0.0, 1.06)]),
    (-3.00, [(0.0, -0.44), (0.48, -0.44), (0.84, -0.20), (0.93, 0.30), (0.84, 0.82), (0.56, 1.10), (0.28, 1.24), (0.0, 1.28)]),
    (-1.80, [(0.0, -0.42), (0.48, -0.42), (0.84, -0.16), (0.93, 0.33), (0.80, 0.92), (0.56, 1.22), (0.28, 1.42), (0.0, 1.47)]),
    (-0.90, [(0.0, -0.40), (0.46, -0.40), (0.82, -0.14), (0.92, 0.36), (0.78, 0.90), (0.62, 1.40), (0.32, 1.67), (0.0, 1.74)]),
    (-0.20, [(0.0, -0.38), (0.44, -0.38), (0.80, -0.12), (0.90, 0.36), (0.76, 0.88), (0.62, 1.42), (0.32, 1.73), (0.0, 1.80)]),
    (0.50, [(0.0, -0.37), (0.42, -0.37), (0.76, -0.12), (0.85, 0.35), (0.72, 0.84), (0.58, 1.33), (0.30, 1.60), (0.0, 1.66)]),
    (1.10, [(0.0, -0.36), (0.39, -0.36), (0.70, -0.12), (0.78, 0.33), (0.66, 0.78), (0.52, 1.12), (0.27, 1.30), (0.0, 1.34)]),
    (1.55, [(0.0, -0.35), (0.36, -0.35), (0.64, -0.12), (0.71, 0.31), (0.59, 0.72), (0.45, 0.90), (0.23, 0.96), (0.0, 0.98)]),
    (1.90, [(0.0, -0.34), (0.33, -0.34), (0.59, -0.12), (0.65, 0.29), (0.52, 0.66), (0.38, 0.685), (0.19, 0.697), (0.0, 0.70)]),
    (2.60, [(0.0, -0.336), (0.31, -0.336), (0.55, -0.138), (0.60, 0.185), (0.49, 0.45), (0.35, 0.477), (0.175, 0.494), (0.0, 0.50)]),
    (3.25, [(0.0, -0.331), (0.29, -0.331), (0.50, -0.155), (0.54, 0.08), (0.45, 0.275), (0.32, 0.30), (0.16, 0.318), (0.0, 0.325)]),
    (3.80, [(0.0, -0.324), (0.265, -0.324), (0.44, -0.173), (0.48, -0.01), (0.40, 0.14), (0.29, 0.165), (0.145, 0.177), (0.0, 0.182)]),
    # The sensor fairing: a blunt cap of three facet rings that ends in a flat face.
    (4.20, [(0.0, -0.315), (0.24, -0.315), (0.38, -0.20), (0.41, -0.07), (0.35, 0.045), (0.25, 0.068), (0.125, 0.081), (0.0, 0.085)]),
    (4.38, [(0.0, -0.30), (0.21, -0.30), (0.335, -0.195), (0.36, -0.085), (0.305, 0.01), (0.22, 0.03), (0.11, 0.042), (0.0, 0.045)]),
    (4.50, [(0.0, -0.265), (0.165, -0.265), (0.26, -0.19), (0.28, -0.105), (0.24, -0.035), (0.17, -0.02), (0.085, -0.012), (0.0, -0.01)]),
    (4.56, [(0.0, -0.22), (0.11, -0.22), (0.175, -0.175), (0.19, -0.125), (0.16, -0.08), (0.115, -0.068), (0.06, -0.062), (0.0, -0.06)]),
]
S_AFT, S_HOOP, S_BASE = 4, 5, 10       # stations: the canopy's aft arch, the hoop behind the pilot's head, the foot of the windscreen
S_CONE, S_TIP = 14, 17                 # where the dark sensor fairing on the nose starts, and its flat front face
# The nose as it was when it ran on to a needle (the stations ahead of the foot of the windscreen).
# Nothing is built from it: the plating is cut into panels as it was on that hull, station for
# station (there are as many stations from the windscreen to the fairing as there were to the old
# nose cone), so the plates aft of the windscreen are where they always were. See fighter_hull.build_plating.
OUTER_WAS = OUTER[:S_BASE + 1] + [
    (2.90, [(0.0, -0.33), (0.26, -0.33), (0.46, -0.15), (0.52, 0.12), (0.42, 0.34), (0.30, 0.385), (0.15, 0.41), (0.0, 0.42)]),
    (3.90, [(0.0, -0.31), (0.19, -0.31), (0.33, -0.18), (0.38, -0.01), (0.30, 0.11), (0.21, 0.14), (0.10, 0.155), (0.0, 0.16)]),
    (4.80, [(0.0, -0.31), (0.12, -0.31), (0.21, -0.24), (0.24, -0.16), (0.19, -0.095), (0.13, -0.078), (0.06, -0.068), (0.0, -0.065)]),
    (5.35, [(0.0, -0.325), (0.06, -0.325), (0.105, -0.295), (0.12, -0.26), (0.095, -0.225), (0.065, -0.21), (0.03, -0.202), (0.0, -0.20)]),
    (5.70, [(0.0, -0.335), (0.02, -0.335), (0.035, -0.325), (0.04, -0.315), (0.032, -0.305), (0.02, -0.30), (0.01, -0.297), (0.0, -0.295)]),
]
COCKPIT_WALL = {5: 0.22, 6: 0.20, 7: 0.20, 8: 0.20, 9: 0.20, 10: 0.20}      # side wall thickness below the sill
DECK_U = 0.80                          # the shelf behind the seat, under the rear pane
FRAME_DEPTH = 0.07                     # thickness of the hull wall round the canopy
ROUND = 0.36                           # how much of each edge of the canopy's section is taken up rounding a corner
GLASS_LIFT, GLASS_THICK = 0.012, 0.022 # the canopy glass: its outer face above the skin line, and its thickness

# Engine nacelles, front to back: F, the middle of the section (R, U), its half-width and
# half-height, and how square it is (2 = round, 5 = nearly a box). The intake is boxy and raked;
# the tail end is round to take the nozzle.
NACELLE = [
    (-0.95, 1.30, 0.18, 0.60, 0.56, 5.0),
    (-1.90, 1.30, 0.18, 0.61, 0.57, 5.0),
    (-3.10, 1.28, 0.18, 0.61, 0.57, 4.2),
    (-4.30, 1.24, 0.18, 0.59, 0.56, 3.4),
    (-5.20, 1.20, 0.19, 0.55, 0.53, 2.6),
    (-5.80, 1.18, 0.20, 0.50, 0.50, 2.0),
]
INTAKE_RAKE = 0.42                     # the intake's top lip leads its bottom lip by this much per metre of height
INTAKE_SWEEP = 0.38                    # and its inboard edge leads its outboard edge by this much per metre of width
NOZZLE_R, NOZZLE_U = 1.18, 0.20        # the engine axis at the nozzle
NOZZLE_EXIT_F = -6.52

# Wing, root to tip: R, leading edge F, trailing edge F, U, thickness. The inner panel sweeps back
# from the intake to the crank; the outer panel sweeps forward, and the whole wing droops.
WING = [
    (1.70, -1.62, -5.25, 0.22, 0.26),
    (2.55, -2.12, -4.25, 0.13, 0.20),
    (3.55, -1.36, -3.075, 0.025, 0.15),
    (4.55, -0.60, -1.90, -0.08, 0.10),
]
CRANK_R = 2.55                         # the wing guns hang under the crank

# Fins: one on each nacelle, leaning outward. (distance up the fin, leading edge F, trailing edge F, thickness)
FIN_ROOT = (1.40, 0.50)                # R, U of the foot of the fin
FIN_LEAN = 18.0                        # degrees outward from upright
FIN = [(0.0, -3.70, -5.72, 0.17), (0.50, -4.12, -5.80, 0.15), (1.35, -4.84, -6.04, 0.11), (2.12, -5.48, -6.34, 0.07)]

NOSE_GEAR = (1.05, 0.0)                # F, R of each leg's foot
MAIN_GEAR = (-3.55, 1.34)
LADDER_F = 0.62                        # the boarding ladder hangs down the left side here
BOARDING = (LADDER_F, -1.62)           # where somebody stands to climb it


def lerp(a, b, t):
    return a + (b - a) * t


def ring_at(f):
    """The fuselage's half section at any F: eight (R, U) points."""
    if f <= OUTER[0][0]:
        return list(OUTER[0][1])
    for (f0, a), (f1, b) in zip(OUTER, OUTER[1:]):
        if f <= f1:
            t = (f - f0) / (f1 - f0)
            return [(lerp(p[0], q[0], t), lerp(p[1], q[1], t)) for p, q in zip(a, b)]
    return list(OUTER[-1][1])


def axis_height(f):
    """The height of the middle of the fuselage at F (halfway from keel to roof)."""
    ring = ring_at(f)
    return (ring[0][1] + ring[7][1]) / 2


def body_half_width(f, u):
    """How far out the fuselage skin is at (F, U); 0 above the roof or below the keel."""
    if f < OUTER[0][0] or f > OUTER[-1][0]:
        return 0.0
    ring = ring_at(f)
    best = 0.0
    for (r0, u0), (r1, u1) in zip(ring, ring[1:]):
        if min(u0, u1) <= u <= max(u0, u1) and abs(u1 - u0) > 1e-9:
            best = max(best, lerp(r0, r1, (u - u0) / (u1 - u0)))
    return best


def in_body(point, grow=0.0):
    """Is this ship-space point inside the fuselage (grown by `grow` metres)?"""
    return abs(point[1]) < body_half_width(point[0], point[2]) + grow


def nacelle_at(f):
    """The nacelle's section at F: (middle R, middle U, half-width, half-height, squareness)."""
    if f >= NACELLE[0][0]:
        return NACELLE[0][1:]
    for a, b in zip(NACELLE, NACELLE[1:]):
        if f >= b[0]:
            t = (a[0] - f) / (a[0] - b[0])
            return tuple(lerp(x, y, t) for x, y in zip(a[1:], b[1:]))
    return NACELLE[-1][1:]


def in_nacelle(point, grow=0.0):
    """Is this ship-space point inside an engine nacelle (grown by `grow` metres)?"""
    f, r, u = point[0], abs(point[1]), point[2]
    if not NACELLE[-1][0] <= f <= NACELLE[0][0] + 0.3:
        return False
    rc, uc, rr, ru, power = nacelle_at(f)
    return (abs(r - rc) / (rr + grow)) ** power + (abs(u - uc) / (ru + grow)) ** power < 1.0


def wing_at(r):
    """The wing at span station R: (leading edge F, trailing edge F, U, thickness)."""
    r = abs(r)
    for a, b in zip(WING, WING[1:]):
        if r <= b[0]:
            t = max(0.0, (r - a[0]) / (b[0] - a[0]))
            return tuple(lerp(x, y, t) for x, y in zip(a[1:], b[1:]))
    return WING[-1][1:]


def fin_point(height, f, across=0.0):
    """A ship-space point on the right-hand fin: `height` metres up it from its foot, at F, and
    `across` metres off its middle plane (positive outboard)."""
    lean = math.radians(FIN_LEAN)
    return (f, FIN_ROOT[0] + height * math.sin(lean) + across * math.cos(lean),
            FIN_ROOT[1] + height * math.cos(lean) - across * math.sin(lean))
