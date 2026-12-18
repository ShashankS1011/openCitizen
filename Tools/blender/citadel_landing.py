"""What lets the Citadel land and load vehicles: the vehicle hall, the mouth in her starboard
side with its armoured frame, the ramp in three leaves, the six gear wells and the gear itself.

Static (part of ship.glb and of the collision model): the hall (floor, walls, ceiling, the archway
into the nave), the mouth's frame, the wells' fittings. Moving (each a mesh of its own, see
citadel_parts.PARTS): the three ramp leaves and their two rams, and for each of the six legs the
leg, its foot and the two doors of its well.

How the parts move is written as the Wyvern writes hers (make_ship_v3.part_motions; the game reads
it in SpaceShipSystems.cpp and places the parts in SpaceShipParts.cpp): every part is modelled
DEPLOYED (ramp down, gear down, doors open); its `turns` (a pivot, an axis and an angle each, in
ship space, applied in order) take it to where it is STOWED, scaled by how far stowed it is within
its `window` of its drive ("ramp" or "gear", 1 down, 0 stowed); a part with a `parent` then moves
with that part as well; an `aim` part is a telescopic ram that keeps reaching from a point on the
hull to a point on its parent.

The ramp (drive "ramp"). The inner leaf is hinged on the sill and swings up through 110 degrees
to stand in the mouth. The middle leaf is hinged to the inner's end by a pin over the deck and
folds back over it, deck to deck; the outer leaf is hinged to the middle's end by a pin under the
leaves and folds the other way, underside to underside: a Z. The middle and the outer leaf share
one window, so the outer leaf keeps the lowered ramp's own slope the whole time the middle leaf
swings over (as if on a parallel linkage) and is set down on the ground from above: nothing ever
dips below where it ends up, which is what lets her lower the ramp with her feet on the ground.

The gear (drive "gear"). Each leg is a pair of struts on a trunnion across the forward end of its
well, trailing aft to a four-pad foot. Its two doors open first (the first three tenths of the
drive); then the leg swings aft and up about the trunnion to lie along the well, while the foot,
which is its own part, turns about the ankle so that it stays level fore and aft and rolls over
to lie flat against the V flank.
"""

from citadel_kit import *                                        # noqa: F401,F403
from citadel_plan import *                                       # noqa: F401,F403
import citadel_hull as hull
from citadel_rooms import FLOOR_T, FRAME, hangar_bands, lean_text

GAUGE = 0.05                    # everything that stands beside the roadway stands this far back from its clear width
ROAD0, ROAD1 = ROAD_F[0] - GAUGE, ROAD_F[1] + GAUGE     # so these are where the piers, the kerbs and the archway's reveals begin
ROAD_W = ROAD1 - ROAD0
SLOPE = math.radians(HALL_SLOPE)
SLOPE_LEN = math.hypot(LANDING_R - VHALL_LEVEL_R, SILL_U)
CEIL = VHALL_U + 0.12           # the ceiling's panels: the beams and the light fittings under them come down to VHALL_U
SILL_GAP = 0.02                 # between the sill's edge and the lowered ramp
SEAT_EDGE = SILL_R - SILL_GAP
MOTIONS = {}                    # name: how the part moves (filled by register)


def xprism(f0, f1, outline, slot, kind="raw", tag=None):
    """A body of constant section along F: `outline` is [(r, u)]."""
    ring = [V(f0, r, u) for r, u in outline]
    prism(ring, (f1 - f0, 0, 0), slot, kind=kind)
    if tag:
        cprism(ring, (f1 - f0, 0, 0), tag)


def solid(lo, hi, slot="armor_dark", kind="raw", tag="exterior"):
    box(lo, hi, slot, kind=kind)
    if tag:
        cbox(lo, hi, tag)


# ----------------------------------------------------------------------------------------------
# The hall's floor: three stretches (level, the slope, the seat inside the sill).
# ----------------------------------------------------------------------------------------------

def slope_frame():
    """The slope's own frame: local F runs down it from its head, local U is square to it, local R is the ship's -F."""
    return placed((0.0, VHALL_LEVEL_R, 0.0), forward=(0.0, math.cos(SLOPE), -math.sin(SLOPE)), up=(0.0, math.sin(SLOPE), math.cos(SLOPE)))


def on_floor(f0, f1, r0, r1, top, slot, kind="raw", sink=0.008, tag=None):
    """A slab lying on the hall's floor between F f0..f1 and R r0..r1 (measured in plan), standing
    `top` over it and reaching `sink` under it. It is cut where the floor changes slope."""
    for a, b in ((NAVE, VHALL_LEVEL_R), (VHALL_LEVEL_R, LANDING_R), (LANDING_R, SEAT_EDGE)):
        lo, hi = max(r0, a), min(r1, b)
        if hi - lo < 0.004:
            continue
        if a == VHALL_LEVEL_R:
            with slope_frame():
                x0, x1 = (lo - VHALL_LEVEL_R) / math.cos(SLOPE), (hi - VHALL_LEVEL_R) / math.cos(SLOPE)
                box((x0, -f1, -sink), (x1, -f0, top), slot, kind=kind)
                if tag:
                    cbox((x0, -f1, -sink), (x1, -f0, top), tag)
        else:
            u = hall_floor_u((lo + hi) / 2)
            box((f0, lo, u - sink), (f1, hi, u + top), slot, kind=kind)
            if tag:
                cbox((f0, lo, u - sink), (f1, hi, u + top), tag)


def floor_point(f, r, above=0.0):
    """A point on the hall's floor (or `above` it, square to it)."""
    u = hall_floor_u(r)
    if VHALL_LEVEL_R < r < LANDING_R:
        return V(f, r + math.sin(SLOPE) * above, u + math.cos(SLOPE) * above)
    return V(f, r, u + above)


def tie_down(f, r):
    """A recessed lashing point: a dark cup flush with the floor with a bare bar across it."""
    up = Vector((0.0, math.sin(SLOPE), math.cos(SLOPE))) if VHALL_LEVEL_R < r < LANDING_R else Vector((0.0, 0.0, 1.0))
    c = floor_point(f, r)
    cyl(c - up * 0.03, c + up * 0.002, 0.16, "metal_dark", n=8, kind="raw")
    bar(c - Vector((0.13, 0, 0)) + up * 0.001, c + Vector((0.13, 0, 0)) + up * 0.001, 0.03, 0.008, "metal_bare", kind="raw", up=up)


def build_hall_floor():
    f0, f1 = VHALL_F
    under = hull.UNDER
    # The sub-floor, and the floor of the collision model: one section from the nave's deck to the sill.
    xprism(f0 - SLAB, f1 + SLAB, [(NAVE + 0.65, -0.012), (VHALL_LEVEL_R, -0.012), (LANDING_R, SILL_U - 0.012), (SEAT_EDGE, SILL_U - 0.012), (SEAT_EDGE, SILL_U - under),
                                  (LANDING_R, SILL_U - under), (VHALL_LEVEL_R, -under), (NAVE + 0.65, -under)], "armor_dark")
    lip = SILL_R + 0.004                                                     # (the floor runs on under the lowered leaf's very edge: no slot at the sill)
    cprism([V(f0 - SLAB, r, u) for r, u in ((NAVE + 0.6, 0.0), (VHALL_LEVEL_R, 0.0), (LANDING_R, SILL_U), (lip, SILL_U), (lip, SILL_U - 0.30),
                                             (LANDING_R, SILL_U - 0.30), (VHALL_LEVEL_R, -0.30), (NAVE + 0.6, -0.30))], (f1 - f0 + 2 * SLAB, 0, 0), "floor")
    # Deck plates: the roadway between the kerbs, a grated walkway down the forward side, a service strip down the after side.
    r_marks = breaks(NAVE, VHALL_LEVEL_R, 1.4) + breaks(VHALL_LEVEL_R, LANDING_R, 1.95)[1:]
    for a0, a1 in zip(breaks(ROAD0, ROAD1, 2.5), breaks(ROAD0, ROAD1, 2.5)[1:]):
        for b0, b1 in zip(r_marks, r_marks[1:]):
            on_floor(a0 + 0.006, a1 - 0.006, b0 + 0.006, b1 - 0.006, 0.0, "deck_plate", kind="floor", sink=0.035)
    for a0, a1, slot in ((f0, ROAD0 - 0.15, "floor_grate"), (ROAD1 + 0.15, f1, "floor_grate")):
        for b0, b1 in zip(r_marks, r_marks[1:]):
            on_floor(a0 + 0.006, a1 - 0.006, b0 + 0.006, b1 - 0.006, 0.0, slot, kind="floor", sink=0.035)
    # The seat inside the sill: bare threshold plates right across the mouth, hazard-striped along the sill's edge.
    for a0, a1 in zip(breaks(MOUTH_F[0], MOUTH_F[1], 2.65), breaks(MOUTH_F[0], MOUTH_F[1], 2.65)[1:]):
        on_floor(a0 + 0.006, a1 - 0.006, LANDING_R + 0.006, SEAT_EDGE - 0.004, 0.0, "metal_dark", kind="floor", sink=0.035)
    with placed((ROAD0, SEAT_EDGE - 0.42, SILL_U)):
        stripes(ROAD_W, 0.36, thick=0.004, pitch=0.6, sink=0.004)
    # Kerbs down both edges of the roadway on the slope (outside its clear width), each with a hazard cap. The level
    # stretch by the nave has none: the two side doors open on to it, and people cross it to the walkway.
    for a0, a1 in ((ROAD0 - 0.15, ROAD0), (ROAD1, ROAD1 + 0.15)):
        on_floor(a0, a1, VHALL_LEVEL_R, LANDING_R, 0.12, "metal_dark", kind="hard", sink=0.03, tag="floor")
        for r in breaks(VHALL_LEVEL_R + 0.3, LANDING_R - 0.6, 1.2)[:-1]:
            on_floor(a0 + 0.02, a1 - 0.02, r, r + 0.6, 0.125, "hazard", sink=-0.119)
        on_floor(a0, a1, NAVE + 0.75, VHALL_LEVEL_R, 0.003, "hazard")


def hall_markings():
    """Paint on the roadway: edge lines, a broken centre line, an arrow each way, a stop bar by the
    archway, a hazard band across the head of the slope, the hall's name."""
    paint = lambda a0, a1, b0, b1, slot="pad_paint": on_floor(a0, a1, b0, b1, 0.003, slot)
    for f in (ROAD0 + 0.25, ROAD1 - 0.37):
        paint(f, f + 0.12, NAVE + 0.2, LANDING_R - 0.1)
    for r in breaks(NAVE + 0.9, LANDING_R - 0.5, 2.4)[:-1]:
        paint(RAMP_F - 0.07, RAMP_F + 0.07, r, r + 1.2)
    paint(ROAD0 + 0.5, ROAD1 - 0.5, NAVE + 0.95, NAVE + 1.25)                       # the stop bar
    with placed((ROAD0, VHALL_LEVEL_R - 0.5, 0.0)):
        stripes(ROAD_W, 0.4, thick=0.003, pitch=0.6, sink=0.004)
    # Arrows on the slope: in (toward the nave) on the forward lane, out on the after lane.
    with slope_frame():
        for y, way in ((-(RAMP_F + 2.5), -1.0), (-(RAMP_F - 2.5), 1.0)):
            for x in (1.5, 3.9):
                tip, tail = x + way * 0.9, x - way * 0.9
                prism([V(tip, y, -0.004), V(x, y - 0.8, -0.004), V(x, y - 0.3, -0.004), V(tail, y - 0.3, -0.004), V(tail, y + 0.3, -0.004), V(x, y + 0.3, -0.004), V(x, y + 0.8, -0.004)],
                      (0, 0, 0.007), "hazard", kind="raw")
    floor_text("VEHICLE DECK", (RAMP_F, NAVE + 1.95, 0.0), (0, -1, 0), 0.07, "pad_paint", depth=0.003, sink=0.004)
    # Lashing points: four rows down each lane, on the level and down the slope.
    for f in (ROAD0 + 1.4, RAMP_F - 1.4, RAMP_F + 1.4, ROAD1 - 1.4):
        for r in (NAVE + 1.55, 14.2, 15.7, 17.2):
            tie_down(f, r)


# ----------------------------------------------------------------------------------------------
# The hall's walls, ceiling and the archway into the nave.
# ----------------------------------------------------------------------------------------------

def hall_wall(rng, forward):
    """One of the hall's two side walls (the after wall at VHALL_F[0], or the forward one), from
    the archway's pier out to the mouth's jamb: the slab with its doorway, and panelling whose foot
    follows the floor down the slope."""
    face = VHALL_F[1] if forward else VHALL_F[0]
    out = 1.0 if forward else -1.0                               # the way the slab lies from the wall's face
    door = DOORS["ramp_hall_fwd" if forward else "ramp_hall_aft"]
    d0, d1, dh = door["at"][1] - door["width"] / 2 - FRAME, door["at"][1] + door["width"] / 2 + FRAME, DOOR_H + FRAME
    r_in, r_out = NAVE + SLAB, LANDING_R
    foot = lambda r: hall_floor_u(r) - FLOOR_T
    # The slab, round the doorway.
    for lo, hi, low in ((r_in, d0, None), (d0, d1, dh), (d1, VHALL_LEVEL_R, None), (VHALL_LEVEL_R, r_out, None)):
        outline = [(lo, foot(lo) if low is None else low), (hi, foot(hi) if low is None else low), (hi, CEIL + 0.13), (lo, CEIL + 0.13)]
        xprism(face, face + out * SLAB, outline, "armor_dark", tag="wall")
    # Panelling: bays between ribs. The first bay holds the doorway.
    inward = -out
    marks = [r_in + 0.6, VHALL_LEVEL_R] + breaks(VHALL_LEVEL_R, r_out, 1.95)[1:]
    for r0, r1 in zip(marks, marks[1:]):
        a, b = r0 + 0.13, r1 - 0.13
        doorway = r0 < door["at"][1] < r1
        for u0, u1, slot, depth, kind in hangar_bands()[:5] + [(4.52, VHALL_U - 0.02, "interior_dark", 0.025, "trim")]:
            fa, fb = hall_floor_u(a), hall_floor_u(b)
            if doorway:
                pieces = [(a, d0 - 0.03, u0, u1), (d1 + 0.03, b, u0, u1), (d0 - 0.03, d1 + 0.03, max(u0, dh + 0.03), u1)]
                for p0, p1, q0, q1 in pieces:
                    if p1 - p0 > 0.06 and q1 - q0 > 0.05:
                        box((face, p0, q0), (face + inward * depth, p1, q1), slot, kind=kind)
                continue
            if u1 <= 0.36:                                                   # the skirting follows the floor
                outline = [(a, fa + u0), (b, fb + u0), (b, fb + u1), (a, fa + u1)]
            elif u0 < 0.5:                                                   # the dado stands on it and is level along its top
                outline = [(a, fa + u0), (b, fb + u0), (b, u1), (a, u1)]
            else:
                outline = [(a, u0), (b, u0), (b, u1), (a, u1)]
            prism([V(face - inward * 0.01, r, u) for r, u in outline], (inward * (depth + 0.01), 0, 0), slot, kind=kind)
    for r in marks[1:-1]:
        box((face, r - 0.12, hall_floor_u(r + 0.12) - 0.05), (face + inward * 0.16, r + 0.12, VHALL_U), "metal_dark", kind="trim")
    # What hangs on it: a floodlight in each bay, a status board, a fire point, a row of lashing rings.
    with placed((face, 0.0, 0.0), forward=(0, 1.0, 0), up=(0, 0, 1)):
        for r in (13.67, 15.6, 17.53):                                       # (local F is the ship's R here, local R her -F)
            with placed((r, -inward * 0.04, 4.05), forward=(0, -inward, -0.6)):
                box((0.0, -0.45, -0.18), (0.18, 0.45, 0.18), "metal_dark", kind="hard")
                box((0.18, -0.39, -0.13), (0.19, 0.39, 0.13), "light_white", kind="raw")
        box((14.1, 0.0, 1.62), (15.3, -inward * 0.07, 2.42), "metal_dark", kind="hard")
        box((14.16, -inward * 0.07, 1.80), (15.24, -inward * 0.075, 2.36), "screen", kind="raw")
        box((14.9, -inward * 0.07, 1.66), (15.24, -inward * 0.076, 1.76), "hazard", kind="raw")
        box((16.2, 0.0, -0.3), (16.84, -inward * 0.18, 0.9), "hull_accent", kind="hard")
        cyl((16.52, -inward * 0.18, 0.05), (16.52, -inward * 0.23, 0.05), 0.17, "metal_dark", n=12)
    for r in (13.67, 15.6, 17.53):
        note_light("vehicle_hall_flood", (face + inward * 0.3, r, 3.95), both_sides=False)


def build_hall_ceiling():
    f0, f1 = VHALL_F
    r0, r1 = NAVE + SLAB, LANDING_R
    box((f0 - SLAB, r0, CEIL + 0.014), (f1 + SLAB, r1, CEIL + 0.16), "armor_dark", kind="raw")
    cbox((f0 - SLAB, r0, CEIL), (f1 + SLAB, r1, CEIL + 0.30), "ceiling")
    # The step up to the mouth's head, where the folded leaves swing in under it.
    solid((f0 - SLAB, r1 - 0.15, CEIL), (f1 + SLAB, r1, FRAME_U[1]), "armor_dark", tag="ceiling")
    box((MOUTH_F[0], r1, CEIL + 0.03), (MOUTH_F[1], r1 + 0.02, MOUTH_HEAD), "interior_dark", kind="trim")
    box((MOUTH_F[0], r1 - 0.19, CEIL - 0.1), (MOUTH_F[1], r1 + 0.02, CEIL + 0.02), "hazard", kind="hard")
    # Beams across the hall, dark panels between them, and two rows of long light fittings.
    beams = [r0 + 0.6, VHALL_LEVEL_R] + breaks(VHALL_LEVEL_R, r1, 1.95)[1:-1]
    for r in beams:
        box((f0, r - 0.12, VHALL_U), (f1, r + 0.12, CEIL + 0.02), "metal_dark", kind="hard")
    cells = [r0] + beams + [r1 - 0.17]
    for b0, b1 in zip(cells, cells[1:]):
        for a0, a1 in zip(breaks(f0, f1, 3.0), breaks(f0, f1, 3.0)[1:]):
            box((a0 + 0.012, b0 + 0.13, CEIL), (a1 - 0.012, b1 - 0.13, CEIL + 0.03), "interior_dark", kind="trim")
        if b1 - b0 < 1.5:
            continue
        rm, length = (b0 + b1) / 2, min(b1 - b0 - 0.7, 1.5)
        for f in (RAMP_F - 3.0, RAMP_F + 3.0):
            box((f - 0.30, rm - length / 2 - 0.06, VHALL_U + 0.01), (f + 0.30, rm + length / 2 + 0.06, CEIL + 0.01), "metal_dark", kind="trim")
            lamp("vehicle_hall", "light_white", (f - 0.22, rm - length / 2, VHALL_U), (f + 0.22, rm + length / 2, VHALL_U + 0.01))
    # Services along the ceiling over the walkway: a duct and a pipe.
    box((f1 - 0.75, r0 + 0.9, VHALL_U + 0.005), (f1 - 0.25, r1 - 0.4, CEIL), "interior_dark", kind="hard")
    pipe([V(f0 + 0.35, r0 + 0.9, VHALL_U + 0.06), V(f0 + 0.35, r1 - 0.4, VHALL_U + 0.06)], 0.05, "hull_accent", n=8)


def build_archway():
    """The archway into the nave: two piers and a lintel inside the nave's wall, a frame on the
    wall's face, and a lit rim round the reveal. The opening is the roadway's width and the hall's height."""
    f0, f1 = VHALL_F
    r0, r1 = NAVE + SLAB, NAVE + 0.75
    for a0, a1 in ((f0, ROAD0), (ROAD1, f1)):
        solid((a0, r0, -FLOOR_T), (a1, r1, CEIL + 0.02), "interior_panel", kind="hard", tag="wall")
        box((a0, r0, 0.0), (a1, r1 + 0.03, 0.45), "metal_dark", kind="hard")
        box((a0, r0, 1.32), (a1, r1 + 0.02, 1.44), "hazard", kind="trim")
    solid((ROAD0, r0, VHALL_U), (ROAD1, r1, CEIL + 0.02), "metal_dark", kind="hard", tag="ceiling")
    # The reveal through the nave's wall, lined; and the lit rim.
    for f, way in ((ROAD0, -1.0), (ROAD1, 1.0)):
        box((f, NAVE - 0.02, 0.0), (f + way * 0.03, r0 + 0.01, VHALL_U), "metal_dark", kind="trim")
        lamp("archway_rim", "light_white", (f + way * 0.004, NAVE + 0.30, 0.35), (f + way * 0.03, NAVE + 0.42, VHALL_U - 0.3))
    box((ROAD0, NAVE - 0.02, VHALL_U), (ROAD1, r0 + 0.01, VHALL_U + 0.03), "metal_dark", kind="trim")
    lamp("archway_rim", "light_white", (ROAD0 + 0.3, NAVE + 0.30, VHALL_U + 0.004), (ROAD1 - 0.3, NAVE + 0.42, VHALL_U + 0.03))
    # The frame on the nave's face: dark jambs and head standing a little proud, hazard blocks up the jambs, the name over it.
    proud = NAVE - 0.07
    for f, way in ((ROAD0, -1.0), (ROAD1, 1.0)):
        box((f + way * 0.02, proud, 0.0), (f + way * 0.42, NAVE + 0.01, VHALL_U + 0.42), "metal_dark", kind="hard")
        cbox((f + way * 0.02, proud, 0.0), (f + way * 0.42, NAVE + 0.01, VHALL_U + 0.42), "wall")
        for k in range(5):
            box((f + way * 0.08, proud - 0.006, 0.3 + k * 0.95), (f + way * 0.36, proud, 0.78 + k * 0.95), "hazard", kind="raw")
    box((ROAD0, proud, VHALL_U + 0.02), (ROAD1, NAVE + 0.01, VHALL_U + 0.42), "metal_dark", kind="hard")
    box((ROAD0 + 0.2, proud - 0.012, VHALL_U + 0.02), (ROAD1 - 0.2, proud, VHALL_U + 0.08), "light_white", kind="raw")
    lean_text("VEHICLE DECK", (RAMP_F, proud - 0.004, VHALL_U + 0.62), (-1, 0, 0), (0, 0, 1), 0.085, "pad_paint")
    lean_text("RAMP", (RAMP_F, proud - 0.004, VHALL_U + 0.16), (-1, 0, 0), (0, 0, 1), 0.028, "hazard")
    # The threshold: a dark strip across the opening where the nave's deck meets the hall's.
    box((ROAD0, NAVE - 0.02, -0.035), (ROAD1, NAVE + 0.2, 0.0), "metal_dark", kind="floor")
    with placed((ROAD0, NAVE + 0.24, 0.0)):
        stripes(ROAD_W, 0.36, thick=0.003, pitch=0.6, sink=0.004)
    note_light("archway", (RAMP_F, NAVE + 0.4, VHALL_U - 0.2), both_sides=False)


def build_hall(rng):
    """The vehicle hall: everything of it inside the hull's side. (The mouth's frame is build_outside's.)"""
    with mirrored(False):
        build_hall_floor()
        hall_markings()
        hall_wall(rng, False)
        hall_wall(rng, True)
        build_hall_ceiling()
        build_archway()
        # Signs on the walls, the ramp's control stand by the mouth on the walkway's side, a rail between the walkway and the roadway's kerb.
        f0, f1 = VHALL_F
        lean_text("VEHICLE DECK", (f1 - 0.04, 15.6, 2.75), (0, 1, 0), (0, 0, 1), 0.07, "pad_paint")
        lean_text("TO HANGAR", (f0 + 0.04, 13.7, 2.85), (0, -1, 0), (0, 0, 1), 0.05, "pad_paint")
        lean_text("RAMP", (f0 + 0.04, 17.5, 2.75), (0, -1, 0), (0, 0, 1), 0.07, "hazard")
        with placed((f1 - 0.04, 17.6, SILL_U + 1.5 * (LANDING_R - 17.6) / (LANDING_R - VHALL_LEVEL_R)), forward=(0, -1, 0)):
            box((-0.35, -0.02, 0.0), (0.35, 0.30, 1.05), "interior_dark", kind="hard")
            hexa([V(-0.35, 0.30, 0.80), V(0.35, 0.30, 0.80), V(0.35, 0.02, 1.25), V(-0.35, 0.02, 1.25),
                  V(-0.35, 0.36, 0.84), V(0.35, 0.36, 0.84), V(0.35, 0.08, 1.29), V(-0.35, 0.08, 1.29)], "metal_dark", kind="hard")
            box((-0.26, 0.0, 1.42), (0.26, 0.05, 1.82), "metal_dark", kind="trim")
            box((-0.22, 0.05, 1.46), (0.22, 0.054, 1.78), "screen", kind="raw")
            box((-0.28, 0.0, 1.9), (-0.12, 0.06, 2.06), "light_green", kind="raw")
            box((0.12, 0.0, 1.9), (0.28, 0.06, 2.06), "light_red", kind="raw")
            cbox((-0.35, -0.02, 0.0), (0.35, 0.36, 1.3), "prop")
        NOTES["ramp_control"] = {"stand": point_dict((f1 - 0.75, 17.6, hall_floor_u(17.6))), "faces": [1.0, 0.0, 0.0],
                                 "note": "the ramp's control stand, on the walkway by the mouth"}


# ----------------------------------------------------------------------------------------------
# Outside: the mouth's frame, and the gear wells' fittings.
# ----------------------------------------------------------------------------------------------

def frame_section(r_max):
    """The section of one of the frame's two buttresses: a faceted pilaster from under the bilge to over the belt."""
    lo, hi = FRAME_U
    return [(WALL_IN, lo + 0.3), (r_max - 1.15, lo), (r_max - 0.35, lo), (r_max, lo + 0.5), (r_max, hi - 0.4), (r_max - 0.45, hi), (WALL_IN, hi)]


def build_frame(rng):
    """The armoured frame built out round the mouth in the starboard side: a buttress each side
    (standing proud of the belt, their faces square to the ramp), a lintel over, the sill beam
    under. Inside the buttresses the frame steps in twice: to the recess the inner leaf's armour
    slab stands in, and to the mouth itself."""
    lo, hi = FRAME_U
    how = dict(hull.FINE)
    for fore in (False, True):
        # (Built for the after buttress; the forward one is its image in the ramp's centreline.)
        at = (lambda f: 2 * RAMP_F - f) if fore else (lambda f: f)
        thin, mid, face = at(FRAME_F[0]), at(FRAME_F[0] + 0.55), at(RECESS_F[0])
        r_thin = half_beam(thin) - 0.12
        rings = [[V(f, r, u) for r, u in frame_section(r_max)] for f, r_max in ((thin, r_thin), (mid, FRAME_R), (face, FRAME_R))]
        hull.body(rings)
        way = (1.0 if fore else -1.0)
        # Plates on its outer face and on the chamfer that runs back into the belt; a hazard band down its inner corner.
        a, b = sorted((mid, face))
        hull.skin([V(a, FRAME_R, lo + 0.5), V(b, FRAME_R, lo + 0.5), V(b, FRAME_R, hi - 0.4), V(a, FRAME_R, hi - 0.4)], (0, 1, 0), rng, hull.navy, **how)
        hull.skin([V(thin, r_thin, lo + 0.5), V(mid, FRAME_R, lo + 0.5), V(mid, FRAME_R, hi - 0.4), V(thin, r_thin, hi - 0.4)], (way, 1, 0), rng, "hull_secondary", **how)
        hull.skin([V(a, FRAME_R - 0.45, hi), V(b, FRAME_R - 0.45, hi), V(b, FRAME_R, hi - 0.4), V(a, FRAME_R, hi - 0.4)], (0, 1, 1), rng, "hull_secondary", **how)
        hull.skin([V(a, FRAME_R - 0.35, lo), V(b, FRAME_R - 0.35, lo), V(b, FRAME_R, lo + 0.5), V(a, FRAME_R, lo + 0.5)], (0, 1, -1), rng, "armor_dark", **how)
        for k in range(7):
            u = SILL_U + 0.4 + k * 0.95
            box((face - way * 0.012, SEAT_STEP_R + 0.06, u), (face + way * 0.004, FRAME_R - 0.04, u + 0.5), "hazard", kind="raw")
        # The jamb inside it: in to the seat the slab shuts against, then the mouth's own jamb.
        j0, j1 = sorted((at(VHALL_F[0] - SLAB), at(MOUTH_F[0])))
        solid((j0, LANDING_R - 0.15, lo + 0.6), (j1, SEAT_STEP_R, hi))
        box((at(MOUTH_F[0]) + way * 0.0, LANDING_R, SILL_U), (at(MOUTH_F[0]) - way * 0.025, SEAT_STEP_R - 0.02, MOUTH_HEAD), "interior_dark", kind="trim")
        for k in range(6):
            u = SILL_U + 0.5 + k * 1.1
            box((at(MOUTH_F[0]) - way * 0.025, LANDING_R + 0.1, u), (at(MOUTH_F[0]) - way * 0.031, SEAT_STEP_R - 0.1, u + 0.55), "hazard", kind="raw")
        # A signal lamp on the buttress's face, the fixed half of the sill hinge, and the clevis the ram's foot is pinned in.
        fm = (mid + face) / 2
        box((fm - 0.2, FRAME_R, 2.4), (fm + 0.2, FRAME_R + 0.12, 3.3), "metal_dark", kind="hard")
        lamp("ramp_signal", "light_red", (fm - 0.13, FRAME_R + 0.12, 2.9), (fm + 0.13, FRAME_R + 0.135, 3.2))
        box((fm - 0.13, FRAME_R + 0.12, 2.5), (fm + 0.13, FRAME_R + 0.135, 2.8), "light_green", kind="raw")
        ram = ram_points(fore)[0]
        k0, k1 = sorted((face, ram[0] + way * 0.02))
        box((k0, ram[1] - 0.2, ram[2] - 0.22), (k1, ram[1] + 0.2, ram[2] + 0.22), "metal_dark", kind="hard")
    f0, f1 = RECESS_F
    # The head: over the mouth, in from the seat; and the lintel across the buttresses, outboard of it.
    solid((VHALL_F[0] - SLAB, LANDING_R - 0.15, MOUTH_HEAD), (VHALL_F[1] + SLAB, SEAT_STEP_R, hi))
    xprism(f0, f1, [(SEAT_STEP_R, RECESS_HEAD), (FRAME_R, RECESS_HEAD), (FRAME_R, hi - 0.4), (FRAME_R - 0.45, hi), (SEAT_STEP_R, hi)], "armor_dark", tag="exterior")
    hull.skin([V(f0, FRAME_R, RECESS_HEAD), V(f1, FRAME_R, RECESS_HEAD), V(f1, FRAME_R, hi - 0.4), V(f0, FRAME_R, hi - 0.4)], (0, 1, 0), rng, hull.navy, **how)
    hull.skin([V(f0, FRAME_R, hi - 0.4), V(f1, FRAME_R, hi - 0.4), V(f1, FRAME_R - 0.45, hi), V(f0, FRAME_R - 0.45, hi)], (0, 1, 1), rng, "hull_secondary", **how)
    box((f0 + 0.1, SEAT_STEP_R + 0.05, RECESS_HEAD - 0.012), (f1 - 0.1, FRAME_R - 0.05, RECESS_HEAD + 0.004), "hazard", kind="raw")
    for f in breaks(f0 + 1.2, f1 - 1.2, 2.8):                                # floodlights under the lintel, lighting the ramp
        box((f - 0.4, FRAME_R - 0.5, RECESS_HEAD - 0.1), (f + 0.4, FRAME_R - 0.12, RECESS_HEAD + 0.01), "metal_dark", kind="hard")
        box((f - 0.33, FRAME_R - 0.44, RECESS_HEAD - 0.11), (f + 0.33, FRAME_R - 0.18, RECESS_HEAD - 0.1), "light_white", kind="raw")
    note_light("ramp_flood", (RAMP_F - 2.8, FRAME_R - 0.3, RECESS_HEAD - 0.15), both_sides=False)
    note_light("ramp_flood", (RAMP_F + 2.8, FRAME_R - 0.3, RECESS_HEAD - 0.15), both_sides=False)
    lean_text("VEHICLE RAMP", (RAMP_F, FRAME_R + 0.065, RECESS_HEAD + 0.2), (1, 0, 0), (0, 0, 1), 0.05, "decal_dark", depth=0.012)
    # The sill beam under the seat, its outer face on the hinge line.
    xprism(MOUTH_F[0], MOUTH_F[1], [(WALL_IN - 0.1, SILL_U - 0.8), (SEAT_EDGE - 0.45, SILL_U - 0.8), (SEAT_EDGE, SILL_U - 0.4), (SEAT_EDGE, SILL_U - 0.012), (WALL_IN - 0.1, SILL_U - 0.012)],
           "armor_dark", tag="exterior")
    box((MOUTH_F[0] + 0.05, SEAT_EDGE - 0.004, SILL_U - 0.36), (MOUTH_F[1] - 0.05, SILL_R + 0.004, SILL_U - 0.006), "metal_dark", kind="raw")     # the hinge strip, right up to the leaf
    # Warning beacons under the head inside the mouth, either side.
    for f in (MOUTH_F[0] + 0.5, MOUTH_F[1] - 0.5):
        cyl((f, LANDING_R + 0.5, MOUTH_HEAD - 0.16), (f, LANDING_R + 0.5, MOUTH_HEAD), 0.12, "hazard", n=12, kind="raw")
        note_light("ramp_beacon", (f, LANDING_R + 0.5, MOUTH_HEAD - 0.2), both_sides=False)


def flank_point(f, r, proud=0.0):
    """A point of the starboard V flank at (F, R), or `proud` of it (out and down, square to it)."""
    n = flank_normal(f)
    return V(f, r + n[1] * proud, flank_u(f, r) + n[2] * proud)


def flank_slab(f0, f1, r0, r1, proud, sink, slot, kind="hard", tag=None):
    """A slab lying on the starboard V flank between F f0..f1 and R r0..r1, standing `proud` of it and reaching `sink` into it."""
    corners = [(f0, r0), (f1, r0), (f1, r1), (f0, r1)]
    points = [flank_point(f, r, -sink) for f, r in corners] + [flank_point(f, r, proud) for f, r in corners]
    hexa(points, slot, kind=kind)
    if tag:
        chexa(points, tag)


def build_well(leg, rng):
    """One gear well's fittings (the starboard well; the port one is built mirrored): a coaming
    round its mouth, the trunnion's bearings, frames across its roof, a lamp."""
    (f0, f1), (r0, r1), top = leg["well_f"], leg["well_r"], leg["well_top"]
    hf, hr, hu = leg["hinge"]
    t = 0.12
    for a, b, c, d in ((f0 - t, f1 + t, r0 - t, r0), (f0 - t, f1 + t, r1, r1 + t), (f0 - t, f0, r0, r1), (f1, f1 + t, r0, r1)):
        flank_slab(a, b, c, d, 0.13, 0.05, "metal_dark")
    for r, way in ((r0, 1.0), (r1, -1.0)):
        box((hf - 0.74, r, hu - 0.68), (hf + 0.74, r + way * 0.14, top), "metal_dark", kind="hard")
        cyl((hf, r + way * 0.14, hu), (hf, r + way * 0.20, hu), 0.56, "metal_bare", n=24)
        bolt_circle((hf, r + way * 0.20, hu), (0, way, 0), 0.47, 12, size=0.032)
    for f in breaks(f0 + 1.0, hf - 1.2, 1.45):
        box((f - 0.09, r0, top - 0.10), (f + 0.09, r1, top), "metal_dark", kind="trim")
    for r in (r0 + 0.02, r1 - 0.10):                                          # a hydraulic run along each wall
        pipe([V(f0 + 0.3, r + 0.04, top - 0.2), V(hf - 0.7, r + 0.04, top - 0.2)], 0.045, "metal_bare", n=6, kind="raw")
    box((hf - 2.4, hr - 0.5, top - 0.08), (hf - 1.4, hr + 0.5, top), "metal_dark", kind="hard")
    box((hf - 2.3, hr - 0.4, top - 0.09), (hf - 1.5, hr + 0.4, top - 0.08), "light_white", kind="raw")


def build_outside(rng):
    """Everything of the landing arrangements that is part of the hull's outside."""
    with mirrored(False):
        build_frame(rng)
    for name, side, s, leg in gear_legs():
        with reflected(s < 0), mirrored(False):
            build_well(leg, rng)
        hf, hr, hu = leg["hinge"]
        note_light("landing", (hf - 1.9, s * hr, leg["well_top"] - 0.15), both_sides=False)


# ----------------------------------------------------------------------------------------------
# Moving parts: the ramp's three leaves and its two rams.
# ----------------------------------------------------------------------------------------------

LEAF_HALF = RAMP_W / 2 + RAMP_KERB_W            # half a leaf's width, kerbs and all
KERB_IN = RAMP_W / 2 + GAUGE                    # where a leaf's kerbs (and the hinges' knuckles, which are in them) begin: clear of the roadway's width
JOINT = 0.004                                   # the gap between two leaves' decks, lowered
TAN = math.tan(math.radians(RAMP_SLOPE))
GROUND_GAP = 0.005                              # the toe's flat stands this far over the ground (so the two never fight for the same pixels)
TOE_LIP = 0.035                                 # how thick the toe's edge is: the step from the ground on to the ramp
TOE_FROM = RAMP_LEN - 0.86                      # where the outer leaf's underside meets the ground: from here on it is a wedge lying on it
TOE_END = RAMP_LEN - (TOE_LIP + GROUND_GAP / math.cos(math.radians(RAMP_SLOPE))) / TAN
SLAB_REACH = 0.43                               # how far the inner leaf's armour slab runs on past its end (a ledge under the middle leaf's root)
pale = lambda point, normal, rng: "hull_secondary" if rng.random() < 0.07 else "hull_primary"


def ramp_frame():
    """The lowered ramp's own frame: local F runs down its deck from the sill, local U is square to
    the deck, local R is the ship's -F (so a point of it is (along, RAMP_F - f, above))."""
    return placed((RAMP_F, SILL_R, SILL_U), forward=RAMP_OUT, up=RAMP_UP)


def ground_under(x):
    """The ground (and the gap over it) in the ramp's frame: its height at `x` along the deck."""
    return (x - RAMP_LEN) * TAN + GROUND_GAP / math.cos(math.radians(RAMP_SLOPE))


def leaf_common(x0, x1, rng, root=0.0, body_to=None, skin_under=True):
    """What all three leaves share, from x0 to x1 along the ramp (in its frame): the deck (one clean
    plane at local U = 0: plates with hairline gaps, treads and paint a few millimetres proud),
    the two side girders with their kerbs, lit strips and hazard blocks, and the plated underside.
    `root` holds the body back from x0 (the inner leaf's root is cut back so that it clears the sill
    as it turns); `body_to` stops the body short of x1 (the outer leaf's toe)."""
    half, road = LEAF_HALF, KERB_IN
    x2 = x1 if body_to is None else body_to
    box((x0 + root * 0.2, -half, -0.06), (x2, half, -0.004), "metal_dark", kind="raw")
    cbox((x0, -half, -RAMP_T), (x2, half, 0.0), "floor")                    # (the simple collision mesh beside the part: the game walks on the part's own mesh)
    core = -(RAMP_T - 0.03)                                                 # the plates under it make up the leaf's depth
    box((x0 + root, -half + 0.3, core), (x2, half - 0.3, -0.06), "armor_dark", kind="raw")
    x_marks = breaks(x0, x2, 2.3)
    for a0, a1 in zip(x_marks, x_marks[1:]):
        for b0, b1 in zip(breaks(-road, road, 2.5), breaks(-road, road, 2.5)[1:]):
            box((a0 + 0.003, b0 + 0.003, -0.035), (a1 - 0.003, b1 - 0.003, 0.0), "deck_plate", kind="floor")
    for s in (-1.0, 1.0):
        box((x0 + root, s * (half - 0.30), -RAMP_T), (x2, s * half, -0.004), "hull_secondary", kind="hard")                 # girder
        box((x0 + 0.12, s * road, -0.004), (x2 - 0.12, s * half, RAMP_KERB_H), "metal_dark", kind="hard")                   # kerb
        box((x0 + 0.45, s * (road + 0.02), RAMP_KERB_H), (x2 - 0.45, s * (road + 0.07), RAMP_KERB_H + 0.006), "light_white", kind="raw")
        for x in breaks(x0 + 0.5, x2 - 1.0, 1.2):
            box((x, s * (half - 0.13), RAMP_KERB_H), (x + 0.55, s * (half - 0.02), RAMP_KERB_H + 0.004), "hazard", kind="raw")
            box((x, s * (half + 0.004), -0.22), (x + 0.55, s * half, -0.08), "hazard", kind="raw")
        box((x0 + 0.3, s * (road - 0.31), -0.004), (x2 - 0.2, s * (road - 0.19), 0.003), "pad_paint", kind="raw")          # edge line
    for x in breaks(x0 + 0.5, x2 - 0.5, 0.62):                                                                                # non-slip treads
        box((x - 0.04, -road + 0.47, -0.004), (x + 0.04, road - 0.47, 0.004), "metal_bare", kind="raw")
    for x in breaks(x0 + 0.8, x2 - 1.6, 2.6)[:-1]:                                                                            # a broken centre line
        box((x, -0.06, -0.004), (x + 1.3, 0.06, 0.0045), "pad_paint", kind="raw")
    # Hazard chevrons across the foot of the leaf, pointing down the ramp.
    xc = x2 - 0.75
    for y in (-3.75, -1.25, 1.25, 3.75):
        prism([V(xc + 0.45, y, -0.004), V(xc - 0.25, y - 0.8, -0.004), V(xc - 0.55, y - 0.8, -0.004), V(xc + 0.15, y, -0.004), V(xc - 0.55, y + 0.8, -0.004), V(xc - 0.25, y + 0.8, -0.004)],
              (0, 0, 0.009), "hazard", kind="raw")
    if skin_under:
        z = core
        hull.skin([V(x0 + root + 0.02, -half + 0.32, z), V(x2 - 0.02, -half + 0.32, z), V(x2 - 0.02, half - 0.32, z), V(x0 + root + 0.02, half - 0.32, z)], (0, 0, -1), rng, "armor_dark",
                  kind="plate", max_size=2.8, min_size=1.2, heights=(0.02, 0.03), gap=0.02, details=0.0)


def joint_cover(x):
    """A thin striped cover plate along the foot of a leaf, lapping a little over the next leaf's deck: the joint under it is never a slot."""
    box((x - 0.12, -RAMP_W / 2 + 0.05, 0.0), (x + 0.025, RAMP_W / 2 - 0.05, 0.004), "hazard", kind="raw")


def build_leaf_inner():
    """The inner leaf: hinged on the sill. Under it is the armour slab that is the mouth's door
    when the ramp is up: wider than the leaf and longer, so that it laps the frame's seat all
    round, and plated like the belt it stands in."""
    rng = random.Random(71)
    n, half = RAMP_LEAF, LEAF_HALF
    slab = half + RAMP_DOOR_LIP + 0.05
    low = -(RAMP_T + RAMP_DOOR_T)
    with ramp_frame(), mirrored(False):
        leaf_common(0.012, n - JOINT / 2, rng, root=0.11, skin_under=False)
        # The slab: under the leaf, and on past its end as a ledge the middle leaf's root lies on.
        box((0.17, -slab, low), (n, slab, -RAMP_T + 0.012), "armor_dark", kind="raw")
        cbox((0.17, -slab, low), (n + SLAB_REACH, slab, -RAMP_T), "wall")
        box((n, -slab, low), (n + SLAB_REACH, slab, -RAMP_T - 0.006), "armor_dark", kind="raw")
        # Its outer face: strakes that carry the belt's on across the mouth (stowed, `x` along the leaf is height over the sill).
        strakes = [(0.19, 0.5 - SILL_U, "hull_secondary", hull.MID), (0.5 - SILL_U, 4.05 - SILL_U, pale, hull.MID),
                   (4.05 - SILL_U, 4.4 - SILL_U, "hull_accent", dict(max_size=4.5, min_size=2.5, heights=(0.05,), details=0.0)),
                   (4.4 - SILL_U, n + SLAB_REACH - 0.02, "hull_secondary", hull.MID)]
        face = slab - 0.22
        for a, b, slot, how in strakes:
            hull.skin([V(a, -face, low), V(b, -face, low), V(b, face, low), V(a, face, low)], (0, 0, -1), rng, slot, **{**how, "details": 0.0, "heights": (0.03, 0.04, 0.05)})
        for s in (-1.0, 1.0):                                                                   # the bare edge strip, a hazard band along it
            box((0.5, s * (slab - 0.18), low - 0.004), (n + SLAB_REACH - 0.3, s * (slab - 0.06), low), "hazard", kind="raw")
        # The sill hinge's knuckles (on the hinge line, outside the roadway), and the lugs that carry the middle leaf's pin.
        for s in (-1.0, 1.0):
            cyl((0.0, s * (KERB_IN + 0.01), 0.0), (0.0, s * (half - 0.01), 0.0), 0.08, "metal_bare", n=14)
            box((n - 0.32, s * (KERB_IN + 0.01), 0.0), (n - 0.01, s * (KERB_IN + 0.09), RAMP_RISE + 0.03), "metal_dark", kind="hard")
        box((0.0, -RAMP_W / 2, -0.03), (0.03, RAMP_W / 2, 0.0), "metal_dark", kind="raw")          # the deck's edge on the hinge line
        with placed((0.04, -RAMP_W / 2, 0.0)):                                                   # a striped strip along the hinge
            stripes(0.3, RAMP_W, thick=0.004, pitch=0.6, sink=0.003)
        joint_cover(n)
        # The lugs the two rams' heads are pinned to, on the slab's edge strips.
        for fore in (False, True):
            head = ram_local(fore)
            box((head[0] - 0.22, head[1] - 0.09, head[2] - 0.12), (head[0] + 0.22, head[1] + 0.09, low + 0.01), "metal_dark", kind="hard")


def build_leaf_middle():
    rng = random.Random(72)
    n, half = RAMP_LEAF, LEAF_HALF
    with ramp_frame(), mirrored(False):
        leaf_common(n + JOINT / 2, 2 * n - JOINT / 2, rng)
        for s in (-1.0, 1.0):                                                                   # the inner hinge: a pin over the deck, in the kerbs
            cyl((n, s * (KERB_IN + 0.01), RAMP_RISE), (n, s * (half - 0.01), RAMP_RISE), 0.085, "metal_bare", n=14)
            box((n + 0.01, s * (KERB_IN + 0.10), 0.0), (n + 0.32, s * (half - 0.02), RAMP_RISE + 0.03), "metal_dark", kind="hard")
        joint_cover(2 * n)
        under = -(RAMP_T + RAMP_DROP)
        for y in (-4.0, -1.7, 1.7, 4.0):                                                         # the outer hinge: pins under the leaves
            cyl((2 * n, y - 0.2, under), (2 * n, y + 0.2, under), 0.065, "metal_bare", n=12)
            box((2 * n - 0.26, y - 0.18, under - 0.02), (2 * n - 0.005, y + 0.18, -RAMP_T + 0.03), "metal_dark", kind="hard")


def build_leaf_outer():
    """The outer leaf. Its last 0.86 m is the toe: a wedge whose flat lies on the ground and whose
    deck runs on down to a lip 3.5 cm thick."""
    rng = random.Random(73)
    n, half = RAMP_LEAF, LEAF_HALF
    with ramp_frame(), mirrored(False):
        leaf_common(2 * n + JOINT / 2, RAMP_LEN, rng, body_to=TOE_FROM)
        under = -(RAMP_T + RAMP_DROP)
        for y in (-4.0, -1.7, 1.7, 4.0):
            box((2 * n + 0.005, y - 0.18, under - 0.02), (2 * n + 0.26, y + 0.18, -RAMP_T + 0.03), "metal_dark", kind="hard")
        wedge = [V(TOE_FROM, -half, 0.0), V(TOE_END, -half, 0.0), V(TOE_END, -half, ground_under(TOE_END)), V(TOE_FROM, -half, ground_under(TOE_FROM))]
        prism(wedge, (0, 2 * half, 0), "metal_dark", kind="raw")
        cprism(wedge, (0, 2 * half, 0), "floor")
        with placed((TOE_FROM + 0.06, -RAMP_W / 2, 0.0)):
            stripes(TOE_END - TOE_FROM - 0.12, RAMP_W, thick=0.004, pitch=0.6, sink=0.003)


RAM_OUT = LEAF_HALF + 0.08                      # how far either side of the ramp's centreline a ram lies (in the recess, outboard of the slab's edge strip)


def ram_points(fore):
    """A ram's two pins in ship space, ramp lowered: its foot in the clevis on the buttress, its head on the inner leaf's slab."""
    f = RAMP_F + (1.0 if fore else -1.0) * RAM_OUT
    return (f, 20.26, -2.55), ramp_point(4.0, -(RAMP_T + RAMP_DOOR_T + 0.24), f)


def ram_local(fore):
    """The ram's head in the ramp's own frame."""
    return (4.0, -(1.0 if fore else -1.0) * RAM_OUT, -(RAMP_T + RAMP_DOOR_T + 0.24))


def ram_frame(fore):
    """The frame a ram's mesh is in (as the Wyvern's brace: x along it from its foot, y = up x x, z = x x y), as a 4x4 and for the report."""
    start, end = (Vector(p) for p in ram_points(fore))
    x = (end - start).normalized()
    y = Vector((0.0, 0.0, 1.0)).cross(x).normalized()
    z = x.cross(y)
    matrix = Matrix(((x[0], y[0], z[0], start[0]), (x[1], y[1], z[1], start[1]), (x[2], y[2], z[2], start[2]), (0.0, 0.0, 0.0, 1.0)))
    return matrix, {"origin": [round(v, 5) for v in start], "x": [round(v, 6) for v in x], "y": [round(v, 6) for v in y], "z": [round(v, 6) for v in z],
                    "note": "this part's mesh is in this frame (x along it), not in ship space"}


def build_ram(fore):
    """A hydraulic ram, in its own frame: a barrel from its foot, the rod on to its head. The game stretches it along itself."""
    start, end = (Vector(p) for p in ram_points(fore))
    n = (end - start).length
    with mirrored(False):
        ball((0, 0, 0), 0.16, "metal_dark", n=14)
        cbox((0.0, -0.15, -0.15), (n, 0.15, 0.15), "prop")
        cyl((0.05, 0, 0), (n * 0.58, 0, 0), 0.14, "hull_secondary", n=18)
        revolve((n * 0.58, 0, 0), (1, 0, 0), [(-0.14, 0.165), (0.04, 0.165), (0.04, 0.09), (-0.14, 0.09)], "metal_dark", n=18, loop=True)
        revolve((0.16, 0, 0), (1, 0, 0), [(-0.05, 0.165), (0.05, 0.165), (0.05, 0.12), (-0.05, 0.12)], "metal_dark", n=18, loop=True)
        cyl((n * 0.55, 0, 0), (n - 0.05, 0, 0), 0.085, "metal_bare", n=16)
        ball((n, 0, 0), 0.15, "metal_dark", n=14)


def point3(p):
    return [round(float(p[0]), 4), round(float(p[1]), 4), round(float(p[2]), 4)]


def ramp_motions():
    f_axis = [1.0, 0.0, 0.0]
    motions = {
        "ramp_inner": {"drive": "ramp", "window": [0.0, 0.45], "turns": [{"pivot": point3(ramp_point(0.0)), "axis": f_axis, "deg": 90.0 + RAMP_SLOPE}]},
        "ramp_middle": {"drive": "ramp", "window": [0.4, 1.0], "parent": "ramp_inner",
                        "turns": [{"pivot": point3(ramp_point(RAMP_LEAF, RAMP_RISE)), "axis": f_axis, "deg": 180.0}]},
        "ramp_outer": {"drive": "ramp", "window": [0.4, 1.0], "parent": "ramp_middle",
                       "turns": [{"pivot": point3(ramp_point(2 * RAMP_LEAF, -(RAMP_T + RAMP_DROP))), "axis": f_axis, "deg": -180.0}]},
    }
    for fore, name in ((False, "ramp_ram_aft"), (True, "ramp_ram_fwd")):
        start, end = ram_points(fore)
        motions[name] = {"drive": "ramp", "window": [0.0, 0.45], "parent": "ramp_inner", "aim": {"from": point3(start), "to": point3(end)}, "frame": ram_frame(fore)[1]}
    return motions


# ----------------------------------------------------------------------------------------------
# Moving parts: the gear. Everything is built for the starboard leg; the port leg is its mirror image.
# ----------------------------------------------------------------------------------------------

def leg_frame(leg):
    """A leg's own frame, landed: the origin on the trunnion, local U up the leg, local F forward and square to it, local R the ship's R."""
    t = math.radians(GEAR_TRAIL)
    return placed(leg["hinge"], forward=(math.cos(t), 0.0, -math.sin(t)), up=(math.sin(t), 0.0, math.cos(t)))


def build_leg(leg):
    """One heavy capital-class leg: a reinforced trunnion across the well, a faceted armoured
    crosshead with bearing brackets, two massive oleo struts flanked by double-beam armoured
    shrouds and auxiliary hydraulic cylinders down to a heavy axle beam and ankle socket;
    canted front armour shield with work-light strip and boxed rear torque links."""
    n = leg["length"] / GEAR_SCALE                               # (everything below is at the size it was drawn at)
    knee = -0.56 * n

    def canted_ring(z, x_back, x_front_mid, x_front_edge, y_mid, y_edge):
        """A faceted octagon-like section in the leg's X-Y plane, canted back at the outer edges
        so the armoured faces stay clear of the V flank when stowed."""
        return [
            V(x_back, -y_mid, z), V(x_back + 0.14, -y_edge, z), V(x_front_edge, -y_edge, z), V(x_front_mid, -y_mid, z),
            V(x_front_mid, y_mid, z), V(x_front_edge, y_edge, z), V(x_back + 0.14, y_edge, z), V(x_back, y_mid, z),
        ]

    with leg_frame(leg), hull.scaled(GEAR_SCALE), mirrored(False):
        # Reinforced trunnion shaft, machined end journals, and heavy canted crosshead housing.
        cyl((0, -1.46, 0), (0, 1.46, 0), 0.40, "metal_dark", n=24)
        for s in (-1.0, 1.0):
            cyl((0, s * 1.46, 0), (0, s * 1.51, 0), 0.27, "metal_bare", n=18)
            cyl((0, s * 1.32, 0), (0, s * 1.44, 0), 0.46, "metal_dark", n=22)
            bolt_circle((0, s * 1.44, 0), (0, s, 0), 0.37, 10, size=0.032, slot="metal_bare")
            # Reinforced trunnion bearing brackets hugging each outer cheek.
            y_lo, y_hi = sorted((s * 1.16, s * 1.36))
            box((-0.48, y_lo, -0.82), (0.35, y_hi, 0.46), "metal_dark", kind="hard")
            prism([V(0.35, s * 1.18, -0.82), V(0.35, s * 1.18, 0.34), V(0.18, s * 1.18, 0.48), V(-0.48, s * 1.18, 0.48), V(-0.48, s * 1.18, -0.82)],
                  (0, s * 0.18, 0), "hull_secondary", kind="plate")
        prism(canted_ring(-0.82, -0.58, 0.58, 0.36, 0.80, 1.32), (0, 0, 1.28), "hull_secondary", kind="plate")
        box((-0.56, -0.76, -0.70), (0.62, 0.76, 0.30), "hull_primary", kind="plate")
        box((0.60, -0.66, -0.56), (0.64, 0.66, 0.14), "hull_accent", kind="plate")

        # Heavy twin oleo struts, auxiliary hydraulic cylinders, drag braces and boxed torque links.
        for s in (-1.0, 1.0):
            y = s * 0.76
            cyl((0, y, -0.68), (0, y, knee), 0.45, "hull_secondary", n=28)                                   # main oleo cylinder
            revolve((0, y, -0.86), (0, 0, -1), [(-0.12, 0.50), (0.12, 0.50), (0.12, 0.42), (-0.12, 0.42)], "metal_dark", n=24, loop=True)
            revolve((0, y, knee), (0, 0, -1), [(-0.20, 0.51), (0.08, 0.51), (0.08, 0.34), (-0.20, 0.34)], "metal_dark", n=28, loop=True)
            bolt_circle((0, y, knee + 0.20), (0, 0, 1), 0.46, 12, size=0.034, slot="metal_bare")
            cyl((0, y, knee + 0.14), (0, y, -n + 0.56), 0.33, "metal_bare", n=24)                            # heavy chrome piston
            cyl((0, y, -n + 1.08), (0, y, -n + 0.58), 0.385, "rubber", n=22)                                 # ribbed dust gaiter
            for gu in (-n + 1.06, -n + 0.62):
                revolve((0, y, gu), (0, 0, 1), [(-0.04, 0.405), (0.04, 0.405), (0.04, 0.35), (-0.04, 0.35)], "metal_dark", n=20, loop=True)

            # Auxiliary high-pressure hydraulic actuator cylinder beside/ahead of each main oleo.
            hy = s * 0.42
            cyl((0.42, hy, -0.56), (0.42, hy, knee - 0.14), 0.16, "metal_dark", n=16)
            revolve((0.42, hy, knee - 0.14), (0, 0, -1), [(-0.08, 0.19), (0.04, 0.19), (0.04, 0.11), (-0.08, 0.11)], "metal_bare", n=16, loop=True)
            cyl((0.42, hy, knee - 0.10), (0.42, hy, -n + 0.74), 0.10, "metal_bare", n=14)
            ball((0.42, hy, -0.56), 0.19, "metal_dark", n=12)

            # Heavy angled drag brace from crosshead down to oleo collar.
            cyl(V(0.56, y * 0.84, -0.34), V(0.46, y * 0.84, knee + 0.10), 0.17, "metal_dark", n=14)
            ball(V(0.56, y * 0.84, -0.34), 0.22, "metal_dark", n=12)

            # Boxed double-arm torque scissor links behind each oleo (stayed within x >= -0.86 for well roof clearance).
            elbow = V(-0.77, y, (knee - n) / 2 + 0.22)
            for dy in (-0.11, 0.11):
                bar(V(-0.34, y + dy, knee + 0.04), elbow + Vector((0, dy, 0)), 0.07, 0.16, "metal_dark", up=(0, 1, 0))
                bar(elbow + Vector((0, dy, 0)), V(-0.26, y + dy, -n + 0.70), 0.07, 0.16, "metal_dark", up=(0, 1, 0))
            cyl(elbow - Vector((0, 0.20, 0)), elbow + Vector((0, 0.20, 0)), 0.085, "metal_bare", n=14)

            # Dual armoured hydraulic lines & manifold clips along the rear of each strut.
            pipe([V(-0.46, y + s * 0.12, -0.54), V(-0.46, y + s * 0.12, knee + 0.08), V(-0.36, y + s * 0.18, -n + 1.04)], 0.046, "rubber", n=8, kind="raw")
            pipe([V(-0.46, y + s * 0.24, -0.54), V(-0.46, y + s * 0.24, knee + 0.08), V(-0.36, y + s * 0.28, -n + 1.04)], 0.032, "metal_bare", n=8, kind="raw")

            # Double-beam armoured outer leg shroud cheek (canted beam along outer flank of each oleo).
            shroud_y0, shroud_y1 = sorted((s * 1.18, s * 1.38))
            box((-0.50, shroud_y0, knee - 0.18), (0.35, shroud_y1, -0.76), "hull_secondary", kind="plate")
            box((-0.34, shroud_y0 - (0.02 if s < 0 else 0.0), knee + 0.08),
                (0.24, shroud_y1 + (0.02 if s > 0 else 0.0), -0.96), "hull_primary", kind="plate")
            ay0, ay1 = sorted((s * 1.38, s * 1.405))
            box((-0.26, ay0, knee + 0.26), (0.18, ay1, knee + 0.50), "hull_accent", kind="raw")
            ry0, ry1 = sorted((s * 1.04, s * 1.38))
            for rz in (knee + 0.05, (knee - 0.80) / 2, -0.92):
                box((-0.54, ry0, rz - 0.07), (0.36, ry1, rz + 0.07), "metal_dark", kind="hard")

        # Canted faceted front armour shield across both oleos + hazard band & recessed work-light strip.
        shield = [
            V(0.36, -1.26, knee + 0.08), V(0.62, -0.74, knee + 0.08), V(0.62, 0.74, knee + 0.08), V(0.36, 1.26, knee + 0.08),
            V(0.26, 1.20, knee + 0.08), V(0.48, 0.70, knee + 0.08), V(0.48, -0.70, knee + 0.08), V(0.26, -1.20, knee + 0.08),
        ]
        prism(shield, (0, 0, -0.74 - (knee + 0.08)), "hull_primary", kind="plate")
        box((0.62, -0.68, knee + 0.42), (0.635, 0.68, knee + 0.74), "hazard", kind="raw")
        box((0.61, -0.58, -1.22), (0.64, 0.58, -0.96), "metal_dark", kind="hard")
        box((0.64, -0.48, -1.16), (0.65, 0.48, -1.02), "light_white", kind="raw")

        # Heavy central double-web spine linking the two oleos into one monumental dreadnought column.
        box((-0.50, -0.34, knee + 0.02), (0.50, 0.34, -0.76), "metal_dark", kind="hard")
        for rz in (knee + 0.25, (knee - 0.76) / 2, -1.00):
            box((-0.54, -0.40, rz - 0.08), (0.54, 0.40, rz + 0.08), "hull_secondary", kind="hard")

        # Massive faceted lower axle beam and armoured ankle socket.
        prism(canted_ring(-n + 0.18, -0.54, 0.56, 0.36, 0.78, 1.32), (0, 0, 0.68), "hull_secondary", kind="plate")
        box((-0.50, -0.76, -n + 0.28), (0.58, 0.76, -n + 0.76), "hull_primary", kind="plate")
        box((0.57, -0.66, -n + 0.40), (0.59, 0.66, -n + 0.60), "hazard", kind="raw")
        cbox((-0.56, -1.32, -n + 0.18), (0.56, 1.32, 0.48), "exterior")
        cyl((0, 0, -n + 0.86), (0, 0, -n + 0.18), 0.66, "metal_dark", n=28)                                  # heavy ankle socket
        revolve((0, 0, -n + 0.22), (0, 0, 1), [(0.0, 0.72), (0.14, 0.72), (0.18, 0.64), (0.18, 0.0)], "metal_bare", n=28)
        bolt_circle((0, 0, -n + 0.36), (0, 0, 1), 0.62, 12, size=0.034, slot="metal_dark")


def foot_pad(x, y, half_f=0.96, half_r=0.64):
    """One heavy armoured pad of a foot, about (x, y) in the foot's frame (the ankle's ball is its
    origin; the ground is GEAR_FOOT's depth under it)."""
    deep = -GEAR_FOOT["depth"] / GEAR_SCALE
    c = 0.24
    outline = lambda grow, z: [V(x + sx * grow, y + sy * grow, z) for sx, sy in ((half_f, -half_r + c), (half_f, half_r - c), (half_f - c, half_r), (-half_f + c, half_r),
                                                                                (-half_f, half_r - c), (-half_f, -half_r + c), (-half_f + c, -half_r), (half_f - c, -half_r))]
    # Heavy rubber grip sole at exact ground plane `deep`, armoured base plate, stepped canted carapace.
    prism(outline(0.97, deep), (0, 0, 0.095), "rubber", kind="raw")
    prism(outline(1.0, deep + 0.09), (0, 0, 0.19), "armor_dark", kind="hard")
    prism(outline(0.86, deep + 0.28), (0, 0, 0.08), "hull_secondary", kind="plate")
    prism(outline(0.68, deep + 0.36), (0, 0, 0.05), "metal_dark", kind="hard")
    # Corner armoured side cleats and hazard bumper bands.
    for sx in (-1.0, 1.0):
        hx0, hx1 = sorted((x + sx * (half_f - 0.16), x + sx * (half_f - 0.05)))
        box((hx0, y - half_r + 0.26, deep + 0.28), (hx1, y + half_r - 0.26, deep + 0.292), "hazard", kind="raw")
        cx0, cx1 = sorted((x + sx * (half_f - 0.32), x + sx * (half_f - 0.12)))
        for sy in (-1.0, 1.0):
            cy0, cy1 = sorted((y + sy * (half_r - 0.22), y + sy * (half_r - 0.04)))
            box((cx0, cy0, deep + 0.16), (cx1, cy1, deep + 0.31), "metal_dark", kind="hard")
    bolt_circle((x, y, deep + 0.41), (0, 0, 1), 0.42, 10, size=0.034, slot="metal_bare")


def build_foot(leg):
    """A leg's monumental four-pad armoured foot: heavy ankle ball and socket cup, massive canted
    rocker beam with diagonal gussets, reinforced transverse bogie axles and four wide armoured pads."""
    with placed(leg["ankle"]), hull.scaled(GEAR_SCALE), mirrored(False):
        ball((0, 0, 0), 0.48, "metal_bare", n=24)
        revolve((0, 0, -0.46), (0, 0, 1), [(0.0, 0.74), (0.14, 0.74), (0.30, 0.52), (0.30, 0.0)], "metal_dark", n=28)
        bolt_circle((0, 0, -0.32), (0, 0, 1), 0.64, 12, size=0.032, slot="metal_bare")
        # Massive central rocker beam with canted side armour cheeks.
        box((-1.72, -0.42, -0.50), (1.72, 0.42, -0.06), "hull_secondary", kind="plate")
        box((-1.56, -0.34, -0.10), (1.56, 0.34, -0.01), "hull_primary", kind="plate")
        cbox((-2.02, -1.36, -GEAR_FOOT["depth"] / GEAR_SCALE), (2.02, 1.36, -0.04), "exterior")
        box((-1.15, -0.435, -0.40), (1.15, 0.435, -0.27), "hazard", kind="raw")
        for s in (-1.0, 1.0):
            ay0, ay1 = sorted((s * 0.42, s * 0.45))
            box((-1.40, ay0, -0.24), (1.40, ay1, -0.13), "hull_accent", kind="raw")
        for x in (-1.06, 1.06):
            cyl((x, -1.16, -0.34), (x, 1.16, -0.34), 0.20, "metal_bare", n=18)
            box((x - 0.36, -0.56, -0.48), (x + 0.36, 0.56, -0.18), "metal_dark", kind="hard")
            for y in (-0.72, 0.72):
                foot_pad(x, y)
                box((x - 0.56, y - 0.12, -0.46), (x + 0.56, y + 0.12, -0.20), "metal_dark", kind="hard")
                cyl((x, y - 0.26, -0.34), (x, y + 0.26, -0.34), 0.28, "metal_dark", n=18)
                # Diagonal load-transfer brace from ankle hub to each pad knuckle.
                bar(V(0.0, 0.0, -0.20), V(x, y * 0.85, -0.30), 0.14, 0.14, "hull_secondary", kind="hard")


def door_hinge(leg, inboard):
    """A well door's hinge line (a point on it and its direction), and how far it turns from shut to open (degrees about that line)."""
    (f0, f1), (r0, r1) = leg["well_f"], leg["well_r"]
    r = r0 if inboard else r1
    a, b = flank_point(f0, r), flank_point(f1, r)
    slope = math.degrees(math.atan2(FLANK_U - KEEL_U, flank_out((f0 + f1) / 2) - KEEL_HALF))
    return (a + b) / 2, (b - a).normalized(), (-(GEAR_DOOR_OPEN + slope) if inboard else 180.0 - GEAR_DOOR_OUT - slope)


def build_gear_door(leg, inboard):
    """One of a well's two long doors, modelled open: an armoured skin that lies flush in the flank
    when shut, frames on its inner face. The inboard door hangs from its hinge along the well's
    edge, leaning away from the leg; the outboard door swings on past that until it stands out
    from the flank like a shelf, clear of the leg and out of the way of anyone looking at it."""
    rng = random.Random(81 + (1 if inboard else 0))
    (f0, f1), (r0, r1) = leg["well_f"], leg["well_r"]
    mid = (r0 + r1) / 2
    a, b = (r0 + 0.015, mid - 0.012) if inboard else (mid + 0.012, r1 - 0.015)
    f0, f1 = f0 + 0.03, f1 - 0.03
    pivot, axis, deg = door_hinge(leg, inboard)
    with turned(pivot, axis, deg), mirrored(False):
        flank_slab(f0, f1, a, b, 0.045, 0.07, "armor_dark", kind="raw", tag="exterior")
        hull.skin([flank_point(f0 + 0.03, a + 0.03, 0.045), flank_point(f1 - 0.03, a + 0.03, 0.045), flank_point(f1 - 0.03, b - 0.03, 0.045), flank_point(f0 + 0.03, b - 0.03, 0.045)],
                  flank_normal((f0 + f1) / 2), rng, "armor_dark", kind="plate", max_size=3.2, min_size=1.3, heights=(0.03, 0.045), gap=0.02, details=0.0)
        for f in breaks(f0 + 0.5, f1 - 0.5, 1.2):
            flank_slab(f - 0.06, f + 0.06, a + 0.1, b - 0.1, -0.07, 0.15, "metal_dark", kind="trim")
        edge = r0 + 0.02 if inboard else r1 - 0.14
        flank_slab(f0 + 0.2, f1 - 0.2, edge, edge + 0.12, -0.07, 0.15, "metal_dark", kind="trim")
        free = b - 0.16 if inboard else a + 0.04
        flank_slab(f0 + 0.2, f1 - 0.2, free, free + 0.12, 0.096, -0.089, "hazard", kind="raw")


def gear_motions():
    motions = {}
    for name, side, s, leg in gear_legs():
        key = f"gear_{name}_{side}"
        there = lambda p: point3((p[0], s * p[1], p[2]))
        motions[key] = {"drive": "gear", "window": [0.25, 1.0], "turns": [{"pivot": there(leg["hinge"]), "axis": [0.0, 1.0, 0.0], "deg": round(leg["swing"], 3)}]}
        # The foot: first it rolls about a fore-and-aft line through the ankle to lie against the flank, then it turns back
        # against the leg's swing (so that the two together leave it level fore and aft); then it goes with the leg.
        motions[key + "_foot"] = {"drive": "gear", "window": [0.25, 1.0], "parent": key,
                                  "turns": [{"pivot": there(leg["ankle"]), "axis": [1.0, 0.0, 0.0], "deg": round(s * leg["roll"], 3)},
                                            {"pivot": there(leg["ankle"]), "axis": [0.0, 1.0, 0.0], "deg": round(-leg["swing"], 3)}]}
        for inboard, which in ((True, "in"), (False, "out")):
            pivot, axis, deg = door_hinge(leg, inboard)
            # (Mirrored in the centreline, a turn about a line keeps its line's image and changes its sense.)
            motions[f"{key}_door_{which}"] = {"drive": "gear", "window": [0.0, 0.3],
                                              "turns": [{"pivot": there(pivot), "axis": [round(axis[0], 6), round(s * axis[1], 6), round(axis[2], 6)], "deg": round(-s * deg, 3)}]}
    return motions


def register(parts):
    """Adds the ramp's and the gear's parts to citadel_parts.PARTS: how each is built and how it moves."""
    MOTIONS.clear()
    MOTIONS.update(ramp_motions())
    MOTIONS.update(gear_motions())
    leaves = (("ramp_inner", build_leaf_inner, "the ramp's inner leaf, hinged on the sill; under it the armour slab that shuts the mouth. Modelled lowered"),
              ("ramp_middle", build_leaf_middle, "the ramp's middle leaf, pinned to the inner leaf's end; it folds back over it, deck to deck. Modelled lowered"),
              ("ramp_outer", build_leaf_outer, "the ramp's outer leaf with the toe, pinned to the middle leaf's end; it folds under it. It shares the middle leaf's "
                                               "window, which keeps it at the lowered ramp's slope all the way over. Modelled lowered"))
    for name, build, note in leaves:
        parts[name] = dict(build=build, motion=MOTIONS[name], note=note)
    for fore, name in ((False, "ramp_ram_aft"), (True, "ramp_ram_fwd")):
        parts[name] = dict(build=(lambda fore=fore: build_ram(fore)), motion=MOTIONS[name], frame=ram_frame(fore)[0],
                           note="a hydraulic ram from the mouth's frame to the inner leaf: a telescopic part in a frame of its own (see aim and frame)")
    for name, side, s, leg in gear_legs():
        key = f"gear_{name}_{side}"

        def sided(build, s=s):
            def run():
                with reflected(s < 0):
                    build()
            return run

        parts[key] = dict(build=sided(lambda leg=leg: build_leg(leg)), motion=MOTIONS[key],
                          note="a landing gear leg (the %s pair, %s side), modelled down; it swings aft and up about its trunnion into its well" % (name, side))
        parts[key + "_foot"] = dict(build=sided(lambda leg=leg: build_foot(leg)), motion=MOTIONS[key + "_foot"],
                                    note="that leg's four-pad foot, modelled on the ground; it goes with the leg, staying level fore and aft and rolling over to lie against the flank")
        for inboard, which in ((True, "in"), (False, "out")):
            parts[f"{key}_door_{which}"] = dict(build=sided(lambda leg=leg, inboard=inboard: build_gear_door(leg, inboard)), motion=MOTIONS[f"{key}_door_{which}"],
                                                note="a door of that leg's well (the %sboard one), modelled open; it shuts flush in the flank" % which)
