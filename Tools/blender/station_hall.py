"""Highport's arrivals hall: the building between the core and the landing deck. One high room
with the Well (a glazed opening in the floor that looks straight down at the planet) in the middle,
the dock office, a market and a bar along the back, and a window bay at each end: a sunken
observation lounge to the left, the bar's lounge to the right."""

from station_kit import *
from station_plan import *
from station_props import *
from station_exterior import hull_detail, dish
from station_deck import spread, FLOOR_GAP, paint

OCT = [math.radians(22.5 + 45.0 * k) for k in range(8)]
WINDOWS = ((-12.0, -4.4), (-3.6, 3.6), (4.4, 12.0))      # the front wall's windows on to the deck (R ranges)
WINDOW_SILL, WINDOW_HEAD = 0.9, 3.3
SKYLIGHTS = (-18.0, 0.0, 18.0)                            # centres (R) of the nave's skylights
SKY_HALF, SKY_F0, SKY_F1 = 3.0, 31.0, 36.0
HOLE = 4.4                                                # half the square hole in the floor slab round the Well
COUNTER_F0, COUNTER_F1 = 26.7, 27.3                       # the line of counters along the back of the hall


def oct_point(apothem, k, u):
    radius = apothem / math.cos(math.radians(22.5))
    return V(WELL_F + radius * math.cos(OCT[k % 8]), radius * math.sin(OCT[k % 8]), u)


def square_point(half, k, u):
    c, s = math.cos(OCT[k % 8]), math.sin(OCT[k % 8])
    scale = half / max(abs(c), abs(s))
    return V(WELL_F + c * scale, s * scale, u)


def oct_ring(inner, outer, u0, u1, slot, kind, square=False, collide=None):
    """Eight pieces of a flat ring round the Well, from the octagon of apothem `inner` out to the
    octagon of apothem `outer` or (square=True) to a square of half-side `outer`."""
    for k in range(8):
        outline = [oct_point(inner, k, u0), oct_point(inner, k + 1, u0)]
        if square:
            outline.append(square_point(outer, k + 1, u0))
            if k % 2 == 0:
                a = OCT[k] + math.radians(22.5)
                outline.append(V(WELL_F + outer * (1 if math.cos(a) > 0 else -1), outer * (1 if math.sin(a) > 0 else -1), u0))
            outline.append(square_point(outer, k, u0))
        else:
            outline += [oct_point(outer, k + 1, u0), oct_point(outer, k, u0)]
        if slot:
            prism(outline, (0, 0, u1 - u0), slot if isinstance(slot, str) else slot[k % len(slot)], kind=kind)
        if collide:
            cprism(outline, (0, 0, u1 - u0), collide)


def line_wall(a, b, facing, u0, u1, rng, dado=1.0, slot="interior_panel", max_size=2.6, min_size=1.0, skirting=True):
    """Lining panels on a wall face that runs from (f, r) point a to b and looks along `facing`."""
    out = (facing[0], facing[1], 0.0)
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    if length < 0.2:
        return
    low = u0
    if dado and u0 < dado:
        if skirting:
            bar(V(a[0], a[1], u0 + 0.06) + Vector(out) * 0.03, V(b[0], b[1], u0 + 0.06) + Vector(out) * 0.03, 0.06, 0.12, "metal_dark", kind="raw", up=(0, 0, 1))
        clad([V(a[0], a[1], u0 + 0.13), V(b[0], b[1], u0 + 0.13), V(b[0], b[1], dado), V(a[0], a[1], dado)], out, rng, slot="interior_dark", alt=(),
             grid=(max(1, int(round(length / 1.6))), 1), height=0.035, gap=0.012, sink=0.02, kind="hard", vary=0.0)
        low = dado
    clad([V(a[0], a[1], low), V(b[0], b[1], low), V(b[0], b[1], u1), V(a[0], a[1], u1)], out, rng, slot=slot, alt=(("interior_dark", 0.07),),
         max_size=max_size, min_size=min_size, height=0.025, gap=0.012, sink=0.02, kind="hard", vary=0.3)


def ceiling_panels(f0, f1, r0, r1, u, rng, size=2.2, slot="interior_panel"):
    clad([V(f0, r0, u), V(f1, r0, u), V(f1, r1, u), V(f0, r1, u)], (0, 0, -1), rng, slot=slot, alt=(("interior_dark", 0.12),),
         grid=(max(1, int(round((f1 - f0) / size))), max(1, int(round((r1 - r0) / size)))), height=0.03, gap=0.03, sink=0.02, kind="raw", vary=0.0)


def light_strip(lo, hi, note=None, lumens=45000, radius=16.0):
    """A ceiling light: a lit panel in a dark tray, hung just under the ceiling at hi[2]."""
    box((lo[0] - 0.06, lo[1] - 0.06, hi[2] - 0.09), (hi[0] + 0.06, hi[1] + 0.06, hi[2]), "metal_dark", kind="trim")
    box((lo[0], lo[1], hi[2] - 0.11), (hi[0], hi[1], hi[2] - 0.085), "light_white", kind="raw")
    if note:
        note_light(note, ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] - 0.25), (1.0, 0.95, 0.86), lumens, radius)


# ----------------------------------------------------------------------------------------------
# The shell: floor slab, walls, roof (the big solids), and their colliders.
# ----------------------------------------------------------------------------------------------

def shell(rng):
    top = SUBFLOOR
    with mirrored(True):
        prism([V(BACK_F, WALL_R, top), V(BACK_F, WALL_R, -2.0), V(BACK_F, 22.0, SLAB_U), V(BACK_F, HOLE, SLAB_U), V(BACK_F, HOLE, top)],
              (FACADE_F - BACK_F, 0, 0), "hull_secondary", kind="mass")
        cbox((WELL_F - HOLE, HOLE, SLAB_U), (WELL_F + HOLE, WALL_R, 0.0), "floor")
    box((BACK_F, -HOLE, SLAB_U), (WELL_F - HOLE, HOLE, top), "hull_secondary", kind="mass")
    box((WELL_F + HOLE, -HOLE, SLAB_U), (FACADE_F, HOLE, top), "hull_secondary", kind="mass")
    cbox((BACK_F, -WALL_R, SLAB_U), (WELL_F - HOLE, WALL_R, 0.0), "floor")
    cbox((WELL_F + HOLE, -WALL_R, SLAB_U), (FACADE_F, WALL_R, 0.0), "floor")
    oct_ring(WELL_A, HOLE, -0.8, 0.0, None, None, square=True, collide="floor")

    # Back wall, side walls round the bay portals, the low aisle ceilings, the nave roof with skylights.
    box((BACK_F, -WALL_R, top), (HALL_F0, WALL_R, ROOF_U), "hull_secondary", kind="mass")
    cbox((BACK_F, -WALL_R, 0.0), (HALL_F0, WALL_R, ROOF_U), "wall")
    with mirrored(True):
        for lo, hi in (((BACK_F, HALL_R, top), (BAY_F0, WALL_R, ROOF_U)), ((BAY_F1, HALL_R, top), (HALL_F1, WALL_R, ROOF_U)),
                       ((BAY_F0, HALL_R, BAY_H), (BAY_F1, WALL_R, ROOF_U))):
            box(lo, hi, "hull_secondary", kind="mass")
            cbox(lo, hi, "wall")
    for lo, hi in (((HALL_F0, -HALL_R, AISLE_H), (NAVE_F0, HALL_R, ROOF_U)), ((NAVE_F1, -HALL_R, AISLE_H), (HALL_F1, HALL_R, ROOF_U))):
        box(lo, hi, "hull_secondary", kind="mass")
        cbox(lo, hi, "ceiling")
    box((NAVE_F0, -HALL_R, NAVE_H), (SKY_F0, HALL_R, ROOF_U), "hull_secondary", kind="mass")
    box((SKY_F1, -HALL_R, NAVE_H), (NAVE_F1, HALL_R, ROOF_U), "hull_secondary", kind="mass")
    edges = [-HALL_R] + [c + d for c in SKYLIGHTS for d in (-SKY_HALF, SKY_HALF)] + [HALL_R]
    for i in range(0, len(edges), 2):
        box((SKY_F0, edges[i], NAVE_H), (SKY_F1, edges[i + 1], ROOF_U), "hull_secondary", kind="mass")
    cbox((NAVE_F0, -HALL_R, NAVE_H), (NAVE_F1, HALL_R, ROOF_U), "ceiling")
    for c in SKYLIGHTS:
        box((SKY_F0 - 0.05, c - SKY_HALF - 0.05, ROOF_U - 0.22), (SKY_F1 + 0.05, c + SKY_HALF + 0.05, ROOF_U - 0.18), "glass", kind="raw")
        outer = [V(SKY_F0 - 0.5, c - SKY_HALF - 0.5, ROOF_U), V(SKY_F1 + 0.5, c - SKY_HALF - 0.5, ROOF_U), V(SKY_F1 + 0.5, c + SKY_HALF + 0.5, ROOF_U), V(SKY_F0 - 0.5, c + SKY_HALF + 0.5, ROOF_U)]
        inner = [V(SKY_F0, c - SKY_HALF, ROOF_U), V(SKY_F1, c - SKY_HALF, ROOF_U), V(SKY_F1, c + SKY_HALF, ROOF_U), V(SKY_F0, c + SKY_HALF, ROOF_U)]
        ring_frame(outer, inner, (0, 0, 0.35), "hull_secondary", kind="mass")
        box((SKY_F0, c - 0.06, ROOF_U - 0.3), (SKY_F1, c + 0.06, ROOF_U - 0.12), "metal_dark", kind="raw")
        for f in (SKY_F0 + 1.67, SKY_F1 - 1.67):
            box((f - 0.05, c - SKY_HALF, ROOF_U - 0.3), (f + 0.05, c + SKY_HALF, ROOF_U - 0.12), "metal_dark", kind="raw")
        # Lining of the shaft under the glass, with a lit rim.
        for a, b, facing in (((SKY_F0, c - SKY_HALF), (SKY_F0, c + SKY_HALF), (1, 0)), ((SKY_F1, c - SKY_HALF), (SKY_F1, c + SKY_HALF), (-1, 0)),
                             ((SKY_F0, c - SKY_HALF), (SKY_F1, c - SKY_HALF), (0, 1)), ((SKY_F0, c + SKY_HALF), (SKY_F1, c + SKY_HALF), (0, -1))):
            clad([V(a[0], a[1], NAVE_H), V(b[0], b[1], NAVE_H), V(b[0], b[1], ROOF_U - 0.3), V(a[0], a[1], ROOF_U - 0.3)], (facing[0], facing[1], 0), rng,
                 slot="interior_panel", alt=(), grid=(2, 1), height=0.03, gap=0.02, sink=0.02, kind="raw", vary=0.0)
            bar(V(a[0], a[1], NAVE_H + 0.12) + V(facing[0], facing[1], 0) * 0.05, V(b[0], b[1], NAVE_H + 0.12) + V(facing[0], facing[1], 0) * 0.05, 0.04, 0.08, "light_white", kind="raw")

    # The front wall: solid stretches between the two doorways and three windows.
    solid = [(-WALL_R, -DOOR_R - DOOR_HALF), (-DOOR_R + DOOR_HALF, WINDOWS[0][0]), (WINDOWS[0][1], WINDOWS[1][0]), (WINDOWS[1][1], WINDOWS[2][0]),
             (WINDOWS[2][1], DOOR_R - DOOR_HALF), (DOOR_R + DOOR_HALF, WALL_R)]
    for a, b in solid:
        box((HALL_F1, a, top), (FACADE_F, b, FACADE_TOP), "hull_secondary", kind="mass")
    for side in (-1, 1):
        box((HALL_F1, side * DOOR_R - DOOR_HALF, DOOR_H), (FACADE_F, side * DOOR_R + DOOR_HALF, FACADE_TOP), "hull_secondary", kind="mass")
        cbox((HALL_F1, side * DOOR_R - DOOR_HALF, DOOR_H), (FACADE_F, side * DOOR_R + DOOR_HALF, FACADE_TOP), "wall")
    for a, b in WINDOWS:
        box((HALL_F1, a, top), (FACADE_F, b, WINDOW_SILL), "hull_secondary", kind="mass")
        box((HALL_F1, a, WINDOW_HEAD), (FACADE_F, b, FACADE_TOP), "hull_secondary", kind="mass")
    cbox((HALL_F1, -WALL_R, 0.0), (FACADE_F, -DOOR_R - DOOR_HALF, FACADE_TOP), "wall")
    cbox((HALL_F1, -DOOR_R + DOOR_HALF, 0.0), (FACADE_F, DOOR_R - DOOR_HALF, FACADE_TOP), "wall")
    cbox((HALL_F1, DOOR_R + DOOR_HALF, 0.0), (FACADE_F, WALL_R, FACADE_TOP), "wall")


# ----------------------------------------------------------------------------------------------
# Floors.
# ----------------------------------------------------------------------------------------------

def tile(f0, f1, r0, r1, slot="floor_tile", u=0.0):
    box((f0 + FLOOR_GAP, r0 + FLOOR_GAP, u - 0.04), (f1 - FLOOR_GAP, r1 - FLOOR_GAP, u), slot, kind="floor")


def floors(rng):
    f_lines = [HALL_F0, 25.75, 27.5, 28.5, 31.0, 33.5, 36.0, 38.5, 39.5, 41.25, HALL_F1]
    r_lines = spread(-HALL_R, -WELL_PLAZA, 8)[:-1] + spread(-WELL_PLAZA, WELL_PLAZA, 4)[:-1] + spread(WELL_PLAZA, HALL_R, 8)
    for i in range(len(f_lines) - 1):
        f0, f1 = f_lines[i], f_lines[i + 1]
        band = (f1 - f0) < 1.2
        for j in range(len(r_lines) - 1):
            r0, r1 = r_lines[j], r_lines[j + 1]
            if f0 >= WELL_F - WELL_PLAZA - 0.01 and f1 <= WELL_F + WELL_PLAZA + 0.01 and abs((r0 + r1) / 2) < WELL_PLAZA:
                continue
            fm, rm = (f0 + f1) / 2, (r0 + r1) / 2
            for a, b in ((f0, f1),) if band else ((f0, fm), (fm, f1)):
                tile(a, b, r0, rm, "interior_dark" if band else "floor_tile")
                tile(a, b, rm, r1, "interior_dark" if band else "floor_tile")
    # The plaza round the Well: a dark grating ring at the railing, big tiles out to the square.
    oct_ring(WELL_A - 0.12, WELL_A + 0.9, -0.04, 0.0, "floor_grate", "floor")
    oct_ring(WELL_A + 0.9, WELL_PLAZA, -0.04, 0.0, "floor_tile", "floor", square=True)
    oct_ring(WELL_A + 0.62, WELL_A + 0.80, -0.01, 0.003, "hazard", "raw")
    # Doorways: dark entrance grating through the wall, a warning line outside.
    for side in (-1, 1):
        c = side * DOOR_R
        for k in range(2):
            a, b = lerp(c - DOOR_HALF, c + DOOR_HALF, k / 2), lerp(c - DOOR_HALF, c + DOOR_HALF, (k + 1) / 2)
            tile(HALL_F1, FACADE_F, a, b, "floor_grate")
        with placed((FACADE_F + 0.05, c - DOOR_HALF, 0.0), forward=(0, 1, 0)):
            stripes(2 * DOOR_HALF, 0.35, pitch=0.35)
        with placed((HALL_F1 - 0.4, c - DOOR_HALF, 0.0), forward=(0, 1, 0)):
            stripes(2 * DOOR_HALF, 0.25, pitch=0.35)


# ----------------------------------------------------------------------------------------------
# The Well.
# ----------------------------------------------------------------------------------------------

def well(rng):
    depth = WELL_DEPTH
    wide = WELL_A + 1.1                    # the shaft widens downward so the view opens out
    for k in range(8):
        it, jt = oct_point(WELL_A - 0.12, k, -0.04), oct_point(WELL_A - 0.12, k + 1, -0.04)
        ib, jb = oct_point(wide, k, -depth - 0.12), oct_point(wide, k + 1, -depth - 0.12)
        ot, pt = square_point(HOLE + 0.05, k, -0.04), square_point(HOLE + 0.05, k + 1, -0.04)
        ob, pb = square_point(HOLE + 0.05, k, -depth - 0.12), square_point(HOLE + 0.05, k + 1, -depth - 0.12)
        hexa([it, jt, pt, ot, ib, jb, pb, ob], "interior_dark", kind="hard")
        # Lining panels down the shaft, a rib on each corner, two lit rings.
        mid = (it + jt + ib + jb) / 4
        inward = V(WELL_F, 0, mid[2]) - mid
        clad([it.lerp(ib, 0.08), jt.lerp(jb, 0.08), jt.lerp(jb, 0.92), it.lerp(ib, 0.92)], inward, rng, slot="interior_panel", alt=(("interior_dark", 0.2),),
             grid=(1, 3), height=0.03, gap=0.03, sink=0.02, kind="hard", vary=0.0)
        n = inward.normalized()
        bar(it + n * 0.02, ib + n * 0.02, 0.12, 0.10, "metal_bare", kind="trim", up=n)
        for t, slot in ((0.085, "light_white"), (0.90, "screen")):
            a, b = it.lerp(ib, t) + n * 0.045, jt.lerp(jb, t) + n * 0.045
            bar(a.lerp(b, 0.03), b.lerp(a, 0.03), 0.07, 0.03, slot, kind="raw", up=n)
    oct_ring(wide - 0.25, HOLE + 0.3, SLAB_U - 0.12, SLAB_U, "hull_secondary", "mass", square=True)
    oct_ring(wide - 0.05, wide + 0.02, -depth - 0.01, -depth + 0.07, "metal_dark", "raw")
    # The glass at the bottom: one eight-sided pane.
    prism([oct_point(wide - 0.02, k, -depth) for k in range(8)], (0, 0, 0.04), "glass", kind="raw")
    cprism([oct_point(HOLE, k, -depth - 0.3) for k in range(8)], (0, 0, 0.3), "glass_floor")
    # The railing: glass panels, a broad copper rail to lean on.
    for k in range(8):
        a, b = oct_point(WELL_A, k, 0.0), oct_point(WELL_A, k + 1, 0.0)
        railing(a, b, height=RAIL_H, glass=True, post_gap=1.3, slot="counter_top", ends=(True, False))
        bar(a + V(0, 0, RAIL_H + 0.01), b + V(0, 0, RAIL_H + 0.01), 0.16, 0.035, "counter_top", kind="trim")
    note_light("well_rim", (WELL_F, 0.0, -0.6), (0.75, 0.9, 1.0), 20000, 9.0)


# ----------------------------------------------------------------------------------------------
# Lining, ceilings, columns.
# ----------------------------------------------------------------------------------------------

def column(f, r, side):
    """A column under the edge of the nave; `side` (+1 or -1) is the way from it into the nave."""
    box((f - 0.45, r - 0.45, 0.0), (f + 0.45, r + 0.45, 0.22), "interior_dark", kind="hard")
    box((f - 0.3, r - 0.3, 0.22), (f + 0.3, r + 0.3, NAVE_H - 0.75), "interior_panel", kind="hard")
    box((f - 0.32, r - 0.32, 1.0), (f + 0.32, r + 0.32, 1.14), "hull_accent", kind="trim")
    box((f - 0.32, r - 0.32, 2.3), (f + 0.32, r + 0.32, 2.36), "metal_dark", kind="trim")
    lower = [V(f - 0.3, r - 0.3, NAVE_H - 0.75), V(f + 0.3, r - 0.3, NAVE_H - 0.75), V(f + 0.3, r + 0.3, NAVE_H - 0.75), V(f - 0.3, r + 0.3, NAVE_H - 0.75)]
    upper = [V(f - 0.3, r - 0.55, NAVE_H - 0.42), V(f + 0.3 + (0.9 if side > 0 else 0.0), r - 0.55, NAVE_H - 0.42),
             V(f + 0.3 + (0.9 if side > 0 else 0.0), r + 0.55, NAVE_H - 0.42), V(f - 0.3, r + 0.55, NAVE_H - 0.42)]
    if side < 0:
        upper = [V(f - 0.3 - 0.9, r - 0.55, NAVE_H - 0.42), V(f + 0.3, r - 0.55, NAVE_H - 0.42), V(f + 0.3, r + 0.55, NAVE_H - 0.42), V(f - 0.3 - 0.9, r + 0.55, NAVE_H - 0.42)]
    hexa(lower + upper, "interior_dark", kind="hard")
    for df in (-0.3, 0.3):
        for dr in (-0.3, 0.3):
            box((f + df - 0.035, r + dr - 0.035, 0.22), (f + df + 0.035, r + dr + 0.035, NAVE_H - 0.75), "metal_dark", kind="raw")
    box((f - 0.33, r - 0.33, 0.22), (f + 0.33, r + 0.33, 0.34), "metal_dark", kind="trim")
    box((f - 0.2, r - 0.31, 0.5), (f + 0.2, r + 0.31, 0.9), "interior_dark", kind="raw")
    for dr in (-0.305, 0.305):
        box((f - 0.05, r + dr - 0.012, 2.5), (f + 0.05, r + dr + 0.012, 3.6), "light_white", kind="raw")
    box((f + side * 0.305 - 0.012, r - 0.16, 1.35), (f + side * 0.305 + 0.012, r + 0.16, 1.85), "screen", kind="raw")
    cbox((f - 0.45, r - 0.45, 0.0), (f + 0.45, r + 0.45, NAVE_H), "wall")


def lining(rng):
    # Back wall, the two bands over the aisles, side walls.
    line_wall((HALL_F0, -HALL_R), (HALL_F0, HALL_R), (1, 0), 0.0, AISLE_H, rng)
    line_wall((NAVE_F0, -HALL_R), (NAVE_F0, HALL_R), (1, 0), AISLE_H, NAVE_H, rng, dado=None, max_size=3.4, min_size=1.3)
    line_wall((NAVE_F1, -HALL_R), (NAVE_F1, HALL_R), (-1, 0), AISLE_H, NAVE_H, rng, dado=None, max_size=3.4, min_size=1.3)
    for side in (-1, 1):
        r = side * HALL_R
        line_wall((HALL_F0, r), (BAY_F0, r), (0, -side), 0.0, AISLE_H, rng)
        line_wall((BAY_F1, r), (HALL_F1, r), (0, -side), 0.0, AISLE_H, rng)
        line_wall((NAVE_F0, r), (NAVE_F1, r), (0, -side), BAY_H, NAVE_H, rng, dado=None)
        box((BAY_F0, r - 0.06, BAY_H - 0.14), (BAY_F1, r + 0.06, BAY_H), "metal_dark", kind="trim")
    # Front wall inside: piers between the openings, and above them.
    cuts = [-HALL_R, -DOOR_R - DOOR_HALF - 0.35, -DOOR_R + DOOR_HALF + 0.35, WINDOWS[0][0], WINDOWS[0][1], WINDOWS[1][0], WINDOWS[1][1], WINDOWS[2][0], WINDOWS[2][1],
            DOOR_R - DOOR_HALF - 0.35, DOOR_R + DOOR_HALF + 0.35, HALL_R]
    for i in range(0, len(cuts), 2):
        line_wall((HALL_F1, cuts[i]), (HALL_F1, cuts[i + 1]), (-1, 0), 0.0, AISLE_H, rng, max_size=2.2, min_size=0.8)
    for a, b in WINDOWS:
        line_wall((HALL_F1, a), (HALL_F1, b), (-1, 0), 0.0, WINDOW_SILL - 0.06, rng, dado=WINDOW_SILL - 0.06)
        line_wall((HALL_F1, a), (HALL_F1, b), (-1, 0), WINDOW_HEAD + 0.06, AISLE_H, rng, dado=None)
    # Ceilings: panels, light strips over the aisles, beams and pendant lamps in the nave.
    ceiling_panels(HALL_F0, NAVE_F0, -HALL_R, HALL_R, AISLE_H, rng, size=2.0)
    ceiling_panels(NAVE_F1, HALL_F1, -HALL_R, HALL_R, AISLE_H, rng, size=2.0)
    edges = [-HALL_R] + [c + d for c in SKYLIGHTS for d in (-SKY_HALF, SKY_HALF)] + [HALL_R]
    ceiling_panels(NAVE_F0, SKY_F0, -HALL_R, HALL_R, NAVE_H, rng, size=3.0)
    ceiling_panels(SKY_F1, NAVE_F1, -HALL_R, HALL_R, NAVE_H, rng, size=3.0)
    for i in range(0, len(edges), 2):
        ceiling_panels(SKY_F0, SKY_F1, edges[i], edges[i + 1], NAVE_H, rng, size=2.5)
    for k, r in enumerate((-20.0, -11.0, -2.0, 7.0, 16.0, 22.5)):
        light_strip((25.6, r - 1.2, 0.0), (25.9, r + 1.2, AISLE_H), note="aisle_back" if k in (0, 2, 4) else None)
    for k, r in enumerate((-21.5, -12.0, -8.0, 0.0, 8.0, 12.0, 21.5)):
        light_strip((40.9, r - 1.2, 0.0), (41.2, r + 1.2, AISLE_H), note="aisle_front" if k in (0, 3, 6) else None)
    for r in COLUMN_R:
        box((NAVE_F0, r - 0.22, NAVE_H - 0.42), (NAVE_F1, r + 0.22, NAVE_H), "interior_dark", kind="hard")
    for f in (NAVE_F0 + 0.25, NAVE_F1 - 0.25):
        box((f - 0.25, -HALL_R, NAVE_H - 0.3), (f + 0.25, HALL_R, NAVE_H), "interior_dark", kind="hard")
    for r in (-9.0, 9.0):
        for f in (30.6, 36.4):
            for dr in (-1.2, 1.2):
                cyl((f, r + dr, NAVE_H - 0.03), (f, r + dr, NAVE_H - 1.2), 0.02, "metal_dark", n=5, kind="raw")
            box((f - 0.16, r - 1.6, NAVE_H - 1.34), (f + 0.16, r + 1.6, NAVE_H - 1.2), "metal_dark", kind="trim")
            box((f - 0.13, r - 1.55, NAVE_H - 1.37), (f + 0.13, r + 1.55, NAVE_H - 1.34), "light_white", kind="raw")
            note_light("nave_pendant", (f, r, NAVE_H - 1.5), (1.0, 0.95, 0.86), 70000, 20.0)
    for r in (-18.0, 18.0):
        note_light("nave_skylight", (33.5, r, NAVE_H - 0.5), (0.9, 0.95, 1.0), 50000, 18.0)
    # Pipes and a duct along the back aisle ceiling, a cable tray along the front one.
    for f, u, radius, slot in ((24.3, 3.45, 0.11, "metal_bare"), (24.3, 3.15, 0.07, "foil_gold")):
        pipe([V(f, -HALL_R + 0.1, u), V(f, HALL_R - 0.1, u)], radius, slot, n=8, kind="raw")
    for r in spread(-22.0, 22.0, 11):
        box((HALL_F0 + 0.03, r - 0.04, 3.0), (HALL_F0 + 0.44, r + 0.04, 3.62), "metal_dark", kind="raw")
    box((42.5, -HALL_R + 0.1, 3.5), (42.85, HALL_R - 0.1, 3.58), "metal_dark", kind="trim")
    # Columns.
    for r in COLUMN_R:
        column(COLUMN_F[0], r, 1)
        column(COLUMN_F[1], r, -1)


# ----------------------------------------------------------------------------------------------
# The window bays.
# ----------------------------------------------------------------------------------------------

def bay(side, sunken, rng):
    """One window bay: side = -1 (left, the sunken lounge) or +1 (right, the bar's lounge)."""
    floor = LOUNGE_U if sunken else 0.0
    s = side

    def lean(u):
        return BAY_R + 0.3 + BAY_LEAN * (u - floor - 0.5)

    def P(f, x, u):
        return V(f, s * x, u)

    f0, f1 = BAY_F0, BAY_F1
    head = lean(BAY_H)
    # Shell: floor, sill, end walls, roof with a brow.
    prism([P(f0 - 0.8, WALL_R - 0.6, floor + SUBFLOOR), P(f0 - 0.8, BAY_R + 0.6, floor + SUBFLOOR), P(f0 - 0.8, BAY_R + 0.6, -1.6), P(f0 - 0.8, BAY_R - 1.6, -3.3), P(f0 - 0.8, WALL_R - 0.6, -3.3)],
          (f1 - f0 + 1.6, 0, 0), "hull_secondary", kind="mass")
    cbox((f0 - 0.8, s * (WALL_R - 0.1), -3.3), (f1 + 0.8, s * (BAY_R + 0.6), floor), "floor")
    box(P(f0, BAY_R, floor + SUBFLOOR), P(f1, BAY_R + 0.6, floor + 0.5), "hull_secondary", kind="mass")
    for fa, fb in ((f0 - 0.8, f0), (f1, f1 + 0.8)):
        prism([P(fa, WALL_R - 0.1, floor + SUBFLOOR), P(fa, BAY_R + 0.9, floor + SUBFLOOR), P(fa, head + 0.6, BAY_H), P(fa, head + 0.6, BAY_H + 0.8), P(fa, WALL_R - 0.1, BAY_H + 0.8)],
              (fb - fa, 0, 0), "hull_secondary", kind="mass")
        cbox((fa, s * (WALL_R - 0.1), floor), (fb, s * (head + 0.6), BAY_H + 0.8), "wall")
    hexa([P(f0 - 0.8, WALL_R - 0.1, BAY_H), P(f1 + 0.8, WALL_R - 0.1, BAY_H), P(f1 + 0.8, head + 1.3, BAY_H), P(f0 - 0.8, head + 1.3, BAY_H),
          P(f0 - 0.8, WALL_R - 0.1, BAY_H + 0.8), P(f1 + 0.8, WALL_R - 0.1, BAY_H + 0.8), P(f1 + 0.8, head + 0.9, BAY_H + 0.8), P(f0 - 0.8, head + 0.9, BAY_H + 0.8)],
         "hull_secondary", kind="mass")
    cbox((f0 - 0.8, s * (WALL_R - 0.1), BAY_H), (f1 + 0.8, s * (head + 1.3), BAY_H + 0.8), "ceiling")
    # The leaning window wall: mullions and five tall panes.
    sill = floor + 0.5
    mullions = spread(f0, f1, 5)
    for f in mullions:
        bar(P(f, lean(sill) + 0.05, sill - 0.05), P(f, lean(BAY_H) + 0.05, BAY_H + 0.02), 0.2, 0.3, "metal_dark", kind="hard", up=(0, s, 0))
    for k in range(5):
        a, b = mullions[k] + 0.08, mullions[k + 1] - 0.08
        hexa([P(a, lean(sill), sill), P(b, lean(sill), sill), P(b, lean(BAY_H), BAY_H), P(a, lean(BAY_H), BAY_H),
              P(a, lean(sill) + 0.035, sill), P(b, lean(sill) + 0.035, sill), P(b, lean(BAY_H) + 0.035, BAY_H), P(a, lean(BAY_H) + 0.035, BAY_H)], "glass", kind="raw")
    chexa([P(f0, lean(sill) - 0.1, floor), P(f1, lean(sill) - 0.1, floor), P(f1, lean(sill) + 0.3, floor), P(f0, lean(sill) + 0.3, floor),
           P(f0, lean(BAY_H) - 0.1, BAY_H), P(f1, lean(BAY_H) - 0.1, BAY_H), P(f1, lean(BAY_H) + 0.3, BAY_H), P(f0, lean(BAY_H) + 0.3, BAY_H)], "wall")
    cbox((f0, s * BAY_R, floor), (f1, s * (BAY_R + 0.6), sill), "wall")
    # A ledge on the sill to lean on, lit from under its lip.
    box(P(f0, BAY_R - 0.12, sill - 0.02), P(f1, BAY_R + 0.42, sill + 0.03), "counter_top", kind="hard")
    box(P(f0 + 0.2, BAY_R - 0.10, sill - 0.05), P(f1 - 0.2, BAY_R - 0.04, sill - 0.02), "sign_glow", kind="raw")
    line_wall((f0, s * BAY_R), (f1, s * BAY_R), (0, -s), floor, sill - 0.06, rng, dado=sill - 0.06, skirting=True)
    # Inside finish: end walls, ceiling with lamps.
    for f, facing in ((f0, (1, 0)), (f1, (-1, 0))):
        line_wall((f, s * HALL_R), (f, s * (BAY_R + 0.3)), facing, floor, BAY_H, rng, dado=floor + 1.0)
        for k in range(3):
            u0, u1 = lerp(sill, BAY_H, k / 3), lerp(sill, BAY_H, (k + 1) / 3)
            prism([P(f, BAY_R + 0.3, u0 + 0.02), P(f, lean(u0 + 0.02) + 0.05, u0 + 0.02), P(f, lean(u1 - 0.02) + 0.05, u1 - 0.02), P(f, BAY_R + 0.3, u1 - 0.02)],
                  (facing[0] * 0.03, 0, 0), "interior_panel", kind="raw")
    clad([P(f0, HALL_R + 0.1, BAY_H), P(f1, HALL_R + 0.1, BAY_H), P(f1, head, BAY_H), P(f0, head, BAY_H)], (0, 0, -1), rng, slot="interior_panel",
         alt=(("interior_dark", 0.15),), grid=(5, 3), height=0.03, gap=0.03, sink=0.02, kind="raw", vary=0.0)
    for k, f in enumerate((29.6, 33.5, 37.4)):
        lo, hi = P(f - 1.0, 28.2, 0.0), P(f + 1.0, 28.5, BAY_H)
        light_strip((min(lo[0], hi[0]), min(lo[1], hi[1]), 0.0), (max(lo[0], hi[0]), max(lo[1], hi[1]), BAY_H), note=("bay_window" if k != 1 else None), lumens=30000, radius=13.0)

    # Outside: plating on the bay's end walls, roof and underside.
    for f, out in ((f0 - 0.8, -1), (f1 + 0.8, 1)):
        clad([P(f, WALL_R, -3.3), P(f, BAY_R + 0.6, -1.6), P(f, head + 0.6, BAY_H + 0.8), P(f, WALL_R, BAY_H + 0.8)], (out, 0, 0), rng, grid=(2, 3), height=0.08,
             alt=(("hull_secondary", 0.2),))
    clad([P(f0 - 0.8, WALL_R, BAY_H + 0.8), P(f1 + 0.8, WALL_R, BAY_H + 0.8), P(f1 + 0.8, head + 0.9, BAY_H + 0.8), P(f0 - 0.8, head + 0.9, BAY_H + 0.8)], (0, 0, 1), rng,
         max_size=4.0, min_size=1.6, height=0.08, alt=(("hull_secondary", 0.2),), detail=hull_detail(0.0, 0.25))
    clad([P(f0 - 0.8, head + 1.3, BAY_H + 0.02), P(f1 + 0.8, head + 1.3, BAY_H + 0.02), P(f1 + 0.8, head + 0.9, BAY_H + 0.8), P(f0 - 0.8, head + 0.9, BAY_H + 0.8)],
         (0, s, 0.4), rng, slot="hull_accent", alt=(), grid=(5, 1), height=0.08)
    clad([P(f0 - 0.8, BAY_R + 0.6, floor + SUBFLOOR), P(f1 + 0.8, BAY_R + 0.6, floor + SUBFLOOR), P(f1 + 0.8, BAY_R + 0.6, -1.6), P(f0 - 0.8, BAY_R + 0.6, -1.6)], (0, s, 0), rng,
         grid=(5, 1), height=0.08, alt=(("hull_secondary", 0.2),))
    clad([P(f0 - 0.8, BAY_R + 0.6, -1.6), P(f1 + 0.8, BAY_R + 0.6, -1.6), P(f1 + 0.8, BAY_R - 1.6, -3.3), P(f0 - 0.8, BAY_R - 1.6, -3.3)], (0, s, -1), rng,
         grid=(5, 1), height=0.08, alt=(("hull_secondary", 0.3),))

    if not sunken:
        # The bar's lounge: floor level with the hall, sofas turned to the view, plants.
        for i, (a, b) in enumerate(zip(spread(f0, f1, 5)[:-1], spread(f0, f1, 5)[1:])):
            for j, (x0, x1) in enumerate(((HALL_R, 27.0), (27.0, 29.0), (29.0, BAY_R))):
                tile(a, b, min(s * x0, s * x1), max(s * x0, s * x1), "interior_dark" if j == 2 else "floor_tile")
        for f_start in (29.4, 35.2):
            with placed(P(f_start, 28.9, 0.0), forward=(s, 0, 0) if s > 0 else (-1, 0, 0)):
                bench(2.4, slot="seat_fabric")
        table(P(33.5, 28.9, 0.0), radius=0.42, height=0.5)
        planter(P(f0 + 0.15, 29.2, 0.0), P(f0 + 0.75, 30.9, 0.6), rng, plants=2, tall=1.4)
        planter(P(f1 - 0.75, 29.2, 0.0), P(f1 - 0.15, 30.9, 0.6), rng, plants=2, tall=1.4)
        note_spot("traveller", (33.5, s * 30.35, 0.0), (0, s, 0), "lean", "leaning on the sill of the bar lounge's window wall, looking out and down")
        return

    # The sunken observation lounge: a strip at hall level along the hall side, two ramps down at
    # the ends, the lounge floor in the middle and along the window.
    ramp_f = ((f0, f0 + RAMP_W), (f1 - RAMP_W, f1))
    for i, (a, b) in enumerate(zip(spread(f0, f1, 5)[:-1], spread(f0, f1, 5)[1:])):
        tile(a, b, min(s * HALL_R, s * RAMP_R0), max(s * HALL_R, s * RAMP_R0), "interior_dark")
    for a, b in ramp_f:
        hexa([P(a, RAMP_R0, floor + SUBFLOOR), P(b, RAMP_R0, floor + SUBFLOOR), P(b, RAMP_R1, floor + SUBFLOOR), P(a, RAMP_R1, floor + SUBFLOOR),
              P(a, RAMP_R0, 0.0), P(b, RAMP_R0, 0.0), P(b, RAMP_R1, floor), P(a, RAMP_R1, floor)], "floor_grate", kind="floor")
        chexa([P(a, RAMP_R0, floor - 0.5), P(b, RAMP_R0, floor - 0.5), P(b, RAMP_R1, floor - 0.5), P(a, RAMP_R1, floor - 0.5),
               P(a, RAMP_R0, 0.0), P(b, RAMP_R0, 0.0), P(b, RAMP_R1, floor), P(a, RAMP_R1, floor)], "floor")
        tile(a, b, min(s * RAMP_R1, s * BAY_R), max(s * RAMP_R1, s * BAY_R), "floor_tile", u=floor)
        # Grip strips across the ramp, and a sloped parapet with a copper rail on its lounge side.
        run = RAMP_R1 - RAMP_R0
        normal = Vector((0.0, -s * floor, run)).normalized()          # square to the ramp's surface
        for k in range(1, 8):
            x = RAMP_R0 + run * k / 8
            u = floor * (x - RAMP_R0) / run
            bar(P(a + 0.15, x, u) - normal * 0.007, P(b - 0.15, x, u) - normal * 0.007, 0.06, 0.02, "hazard" if k in (1, 7) else "metal_dark", kind="raw", up=normal)
        inner = b if a == f0 else a
        thick = 0.16 if a == f0 else -0.16
        hexa([P(inner, RAMP_R0, floor + SUBFLOOR), P(inner + thick, RAMP_R0, floor + SUBFLOOR), P(inner + thick, RAMP_R1, floor + SUBFLOOR), P(inner, RAMP_R1, floor + SUBFLOOR),
              P(inner, RAMP_R0, RAIL_H), P(inner + thick, RAMP_R0, RAIL_H), P(inner + thick, RAMP_R1, floor + RAIL_H), P(inner, RAMP_R1, floor + RAIL_H)], "interior_panel", kind="hard")
        chexa([P(inner, RAMP_R0, floor + SUBFLOOR), P(inner + thick, RAMP_R0, floor + SUBFLOOR), P(inner + thick, RAMP_R1, floor + SUBFLOOR), P(inner, RAMP_R1, floor + SUBFLOOR),
               P(inner, RAMP_R0, RAIL_H), P(inner + thick, RAMP_R0, RAIL_H), P(inner + thick, RAMP_R1, floor + RAIL_H), P(inner, RAMP_R1, floor + RAIL_H)], "railing")
        bar(P(inner + thick / 2, RAMP_R0 - 0.05, RAIL_H + 0.02), P(inner + thick / 2, RAMP_R1 + 0.05, floor + RAIL_H + 0.02), 0.22, 0.04, "counter_top", kind="trim")
    mid0, mid1 = ramp_f[0][1] + 0.16, ramp_f[1][0] - 0.16
    cols = spread(mid0, mid1, 3)
    for a, b in zip(cols[:-1], cols[1:]):
        for x0, x1 in ((RAMP_R0, 28.75), (28.75, BAY_R)):
            tile(a, b, min(s * x0, s * x1), max(s * x0, s * x1), "floor_tile", u=floor)
    # The drop from the hall-level strip to the lounge: a faced edge with a glass railing over it.
    box(P(mid0, RAMP_R0 - 0.04, floor + SUBFLOOR), P(mid1, RAMP_R0 + 0.03, -0.045), "interior_dark", kind="hard")
    railing(P(mid0 - 0.16, RAMP_R0 - 0.12, 0.0), P(mid1 + 0.16, RAMP_R0 - 0.12, 0.0), height=RAIL_H, glass=True, post_gap=1.5, slot="counter_top")
    planter(P(mid0 + 0.3, RAMP_R0 + 0.06, floor), P(mid1 - 0.3, RAMP_R0 + 0.6, floor + 0.45), rng, plants=6, tall=0.7)
    # Benches facing the view, a low table, and a viewer on a post at the glass.
    for f_start in (32.9, 36.3):
        with placed(P(f_start, 27.8, floor), forward=(-1, 0, 0) if s < 0 else (1, 0, 0)):
            bench(2.6, slot="fabric_teal")
    table(P(33.3, 27.85, floor), radius=0.32, height=0.48)
    post = P(34.8, 30.5, floor)
    cyl(post, post + V(0, 0, 1.25), 0.05, "metal_dark", n=8)
    revolve(post, (0, 0, 1), [(0.0, 0.2), (0.03, 0.2), (0.06, 0.06)], "metal_dark", n=10, kind="raw")
    aim = Vector((0.0, s * 0.8, -0.6)).normalized()
    eye = post + V(0, 0, 1.32)
    cyl(eye - aim * 0.3, eye + aim * 0.45, 0.07, "hull_secondary", n=10, radius1=0.09)
    cyl(eye + aim * 0.45, eye + aim * 0.47, 0.085, "glass", n=10, kind="raw")
    cyl(eye - aim * 0.36, eye - aim * 0.3, 0.045, "rubber", n=8, kind="raw")
    cbox((post[0] - 0.2, post[1] - 0.2, floor), (post[0] + 0.2, post[1] + 0.2, floor + 1.4), "prop")
    note_spot("traveller", (31.0, s * 30.3, floor), (0, s, 0), "lean", "at the sunken lounge's window wall, leaning on the sill and looking down at the planet")
    note_spot("traveller", (31.6, s * 27.85, floor), (0, s, 0), "sit", "on a bench in the sunken observation lounge, facing the view")


# ----------------------------------------------------------------------------------------------
# The front wall: doorways, windows, and its face to the landing deck.
# ----------------------------------------------------------------------------------------------

def facade(rng):
    face = FACADE_F
    for side in (-1, 1):
        c = side * DOOR_R
        # The doorway through the wall: lined reveals with lamp strips, a frame on each face.
        for sg in (-1, 1):
            r_face = c + sg * DOOR_HALF
            clad([V(HALL_F1, r_face, 0.03), V(face, r_face, 0.03), V(face, r_face, DOOR_H), V(HALL_F1, r_face, DOOR_H)], (0, -sg, 0), rng, slot="interior_panel", alt=(),
                 grid=(1, 2), height=0.04, gap=0.02, sink=0.02, kind="hard", vary=0.0)
            box((HALL_F1 + 0.65, r_face - sg * 0.04 - 0.012, 0.5), (HALL_F1 + 0.85, r_face - sg * 0.04 + 0.012, 2.7), "light_white", kind="raw")
        clad([V(HALL_F1, c - DOOR_HALF, DOOR_H), V(face, c - DOOR_HALF, DOOR_H), V(face, c + DOOR_HALF, DOOR_H), V(HALL_F1, c + DOOR_HALF, DOOR_H)], (0, 0, -1), rng,
             slot="interior_dark", alt=(), grid=(1, 2), height=0.04, gap=0.02, sink=0.02, kind="hard", vary=0.0)
        box((HALL_F1 + 0.5, c - 1.2, DOOR_H - 0.07), (HALL_F1 + 1.0, c + 1.2, DOOR_H - 0.04), "light_white", kind="raw")
        note_light("doorway", (HALL_F1 + 0.75, c, DOOR_H - 0.4), (1.0, 0.95, 0.86), 25000, 10.0)
        for f_face, out in ((HALL_F1, -1), (face, 1)):
            outer = [V(f_face, c - DOOR_HALF - 0.35, 0.0), V(f_face, c - DOOR_HALF - 0.35, DOOR_H + 0.35), V(f_face, c + DOOR_HALF + 0.35, DOOR_H + 0.35), V(f_face, c + DOOR_HALF + 0.35, 0.0)]
            inner = [V(f_face, c - DOOR_HALF + 0.07, 0.0), V(f_face, c - DOOR_HALF + 0.07, DOOR_H - 0.07), V(f_face, c + DOOR_HALF - 0.07, DOOR_H - 0.07), V(f_face, c + DOOR_HALF - 0.07, 0.0)]
            ring_frame(outer, inner, (out * 0.14, 0, 0), "hull_secondary", kind="hard", closed=False)
            for sg in (-1, 1):
                # Warning stripes up each jamb (the band is 0.28 wide, centred on the jamb).
                with placed((f_face + out * 0.145, c + sg * (DOOR_HALF + 0.14), 0.0), forward=(0, 0, 1), up=(out, 0, 0)):
                    with placed((0.0, -0.14, 0.0)):
                        stripes(DOOR_H, 0.28, thick=0.006, pitch=0.3, sink=0.0)
        # Outside: a hood over the door with a lamp under it and a lit sign over it.
        hexa([V(face, c - 2.9, 3.62), V(face + 2.6, c - 2.9, 3.44), V(face + 2.6, c + 2.9, 3.44), V(face, c + 2.9, 3.62),
              V(face, c - 2.9, 3.86), V(face + 2.6, c - 2.9, 3.60), V(face + 2.6, c + 2.9, 3.60), V(face, c + 2.9, 3.86)], "hull_secondary", kind="hard")
        box((face + 2.5, c - 2.9, 3.40), (face + 2.64, c + 2.9, 3.64), "hull_accent", kind="trim")
        for sg in (-1, 1):
            bar(V(face + 0.05, c + sg * 2.6, 5.0), V(face + 2.45, c + sg * 2.6, 3.72), 0.07, 0.07, "metal_dark", kind="trim")
        box((face + 0.7, c - 1.5, 3.50), (face + 1.9, c + 1.5, 3.56), "metal_dark", kind="trim")
        box((face + 0.8, c - 1.4, 3.47), (face + 1.8, c + 1.4, 3.50), "light_white", kind="raw")
        note_light("door_canopy", (face + 1.3, c, 3.2), (1.0, 0.95, 0.86), 40000, 16.0)
        box((face, c - 2.5, 4.02), (face + 0.09, c + 2.5, 4.92), "decal_dark", kind="hard")
        sign("ARRIVALS", (face + 0.09, c, 4.16), (1, 0, 0), 0.09, "sign_glow", depth=0.03)
        sign(f"PAD {1 if side < 0 else 2}", (face + 0.145, c, DOOR_H + 0.07), (1, 0, 0), 0.03, "pad_paint", depth=0.01)

    # Windows: glass set back from the outside face, frames and mullions.
    for a, b in WINDOWS:
        glass_f = face - 0.55
        box((glass_f, a - 0.05, WINDOW_SILL - 0.05), (glass_f + 0.035, b + 0.05, WINDOW_HEAD + 0.05), "glass", kind="raw")
        panes = 3
        for k in range(panes + 1):
            r = lerp(a, b, k / panes)
            box((glass_f - 0.06, r - 0.05, WINDOW_SILL), (glass_f + 0.10, r + 0.05, WINDOW_HEAD), "metal_dark", kind="trim")
        for f_face, out in ((HALL_F1, -1), (face, 1)):
            outer = [V(f_face, a - 0.22, WINDOW_SILL - 0.22), V(f_face, a - 0.22, WINDOW_HEAD + 0.22), V(f_face, b + 0.22, WINDOW_HEAD + 0.22), V(f_face, b + 0.22, WINDOW_SILL - 0.22)]
            inner = [V(f_face, a + 0.03, WINDOW_SILL + 0.03), V(f_face, a + 0.03, WINDOW_HEAD - 0.03), V(f_face, b - 0.03, WINDOW_HEAD - 0.03), V(f_face, b - 0.03, WINDOW_SILL + 0.03)]
            ring_frame(outer, inner, (out * 0.10, 0, 0), "hull_secondary" if out > 0 else "interior_dark", kind="hard")
        box((HALL_F1 - 0.12, a, WINDOW_SILL - 0.01), (glass_f, b, WINDOW_SILL + 0.03), "counter_top", kind="hard")
        for r_face, sg in ((a, 1), (b, -1)):
            box((HALL_F1, r_face - 0.012, WINDOW_SILL + 0.03), (face, r_face + 0.012, WINDOW_HEAD), "interior_panel", kind="raw")
        box((HALL_F1, a, WINDOW_HEAD - 0.012), (face, b, WINDOW_HEAD + 0.012), "interior_dark", kind="raw")

    # The deck face: dado, plating, the name, the orange band, a cornice.
    left, right = -WALL_R, WALL_R
    piers = [(left, -DOOR_R - DOOR_HALF - 0.35), (-DOOR_R + DOOR_HALF + 0.35, WINDOWS[0][0] - 0.22), (WINDOWS[2][1] + 0.22, DOOR_R - DOOR_HALF - 0.35), (DOOR_R + DOOR_HALF + 0.35, right)]
    for a, b in piers:
        clad([V(face, a, 0.03), V(face, b, 0.03), V(face, b, 1.2), V(face, a, 1.2)], (1, 0, 0), rng, slot="hull_secondary", alt=(), grid=(max(1, int((b - a) / 2.6)), 1),
             height=0.07, gap=0.03, sink=0.03, kind="plate", vary=0.0)
        clad([V(face, a, 1.2), V(face, b, 1.2), V(face, b, 3.95), V(face, a, 3.95)], (1, 0, 0), rng, max_size=2.8, min_size=1.2, height=0.045, gap=0.03, sink=0.03,
             kind="plate", alt=(("hull_secondary", 0.1),))
    clad([V(face, WINDOWS[0][0] - 0.22, 0.03), V(face, WINDOWS[2][1] + 0.22, 0.03), V(face, WINDOWS[2][1] + 0.22, WINDOW_SILL - 0.24), V(face, WINDOWS[0][0] - 0.22, WINDOW_SILL - 0.24)],
         (1, 0, 0), rng, slot="hull_secondary", alt=(), grid=(9, 1), height=0.07, gap=0.03, sink=0.03, kind="plate", vary=0.0)
    for a, b in ((WINDOWS[0][1] + 0.22, WINDOWS[1][0] - 0.22), (WINDOWS[1][1] + 0.22, WINDOWS[2][0] - 0.22)):
        clad([V(face, a, WINDOW_SILL - 0.22), V(face, b, WINDOW_SILL - 0.22), V(face, b, WINDOW_HEAD + 0.22), V(face, a, WINDOW_HEAD + 0.22)], (1, 0, 0), rng, slot="hull_accent",
             alt=(), grid=(1, 1), height=0.05, gap=0.03, sink=0.03, kind="plate", vary=0.0)
    clad([V(face, WINDOWS[0][0] - 0.22, WINDOW_HEAD + 0.24), V(face, WINDOWS[2][1] + 0.22, WINDOW_HEAD + 0.24), V(face, WINDOWS[2][1] + 0.22, 3.95), V(face, WINDOWS[0][0] - 0.22, 3.95)],
         (1, 0, 0), rng, grid=(9, 1), height=0.045, gap=0.03, sink=0.03, kind="plate", vary=0.0)
    for a, b in ((left, -DOOR_R - 3.0), (-DOOR_R + 3.0, DOOR_R - 3.0), (DOOR_R + 3.0, right)):
        clad([V(face, a, 3.98), V(face, b, 3.98), V(face, b, 7.5), V(face, a, 7.5)], (1, 0, 0), rng, max_size=3.6, min_size=1.6, height=0.045, gap=0.03, sink=0.03,
             kind="plate", alt=(("hull_secondary", 0.08),))
    for side in (-1, 1):
        c = side * DOOR_R
        clad([V(face, c - 3.0, 4.98), V(face, c + 3.0, 4.98), V(face, c + 3.0, 7.5), V(face, c - 3.0, 7.5)], (1, 0, 0), rng, grid=(2, 1), height=0.045, gap=0.03, sink=0.03,
             kind="plate")
    clad([V(face, left, 7.5), V(face, right, 7.5), V(face, right, 8.0), V(face, left, 8.0)], (1, 0, 0), rng, slot="hull_accent", alt=(), grid=(12, 1), height=0.06, gap=0.03,
         sink=0.03, kind="plate", vary=0.0)
    clad([V(face, left, 8.0), V(face, right, 8.0), V(face, right, FACADE_TOP), V(face, left, FACADE_TOP)], (1, 0, 0), rng, grid=(16, 1), height=0.045, gap=0.03, sink=0.03,
         kind="plate", alt=(("hull_secondary", 0.2),))
    box((HALL_F1 - 0.2, left, FACADE_TOP), (face + 0.25, right, FACADE_TOP + 0.35), "hull_secondary", kind="mass")
    sign("HIGHPORT", (face + 0.06, 0.0, 4.55), (1, 0, 0), 0.3, "pad_paint", depth=0.07)
    for r in (-11.0, 11.0):
        box((face, r - 0.9, 4.2), (face + 0.2, r + 0.9, 4.42), "metal_dark", kind="trim")
        box((face + 0.03, r - 0.8, 4.16), (face + 0.17, r + 0.8, 4.20), "light_white", kind="raw")


# ----------------------------------------------------------------------------------------------
# The roof and the hall's outside.
# ----------------------------------------------------------------------------------------------

def outside(rng):
    # Roof plating round the skylights, with plant on it.
    edges = [-WALL_R] + [c + d for c in SKYLIGHTS for d in (-SKY_HALF - 0.5, SKY_HALF + 0.5)] + [WALL_R]
    detail = hull_detail(0.0, 0.3)
    clad([V(BACK_F, -WALL_R, ROOF_U), V(SKY_F0 - 0.5, -WALL_R, ROOF_U), V(SKY_F0 - 0.5, WALL_R, ROOF_U), V(BACK_F, WALL_R, ROOF_U)], (0, 0, 1), rng, max_size=5.0, min_size=2.0,
         height=0.08, alt=(("hull_secondary", 0.2),), detail=detail)
    clad([V(SKY_F1 + 0.5, -WALL_R, ROOF_U), V(HALL_F1 - 0.2, -WALL_R, ROOF_U), V(HALL_F1 - 0.2, WALL_R, ROOF_U), V(SKY_F1 + 0.5, WALL_R, ROOF_U)], (0, 0, 1), rng, max_size=5.0,
         min_size=2.0, height=0.08, alt=(("hull_secondary", 0.2),), detail=detail)
    for i in range(0, len(edges), 2):
        clad([V(SKY_F0 - 0.5, edges[i], ROOF_U), V(SKY_F1 + 0.5, edges[i], ROOF_U), V(SKY_F1 + 0.5, edges[i + 1], ROOF_U), V(SKY_F0 - 0.5, edges[i + 1], ROOF_U)], (0, 0, 1), rng,
             max_size=5.0, min_size=2.0, height=0.08, alt=(("hull_secondary", 0.2),))
    for r, w in ((-9.5, 4.0), (8.0, 5.0)):
        box((SKY_F1 + 1.2, r, ROOF_U), (SKY_F1 + 3.6, r + w, ROOF_U + 1.5), "hull_secondary", kind="mass")
        grille((SKY_F1 + 3.6, r + 0.3, ROOF_U + 0.3), (SKY_F1 + 3.7, r + w - 0.3, ROOF_U + 1.2), 2, pitch=0.2)
    for r in (-22.0, 22.0):
        pipe([V(BACK_F + 1.0, r, ROOF_U + 0.4), V(HALL_F1 - 0.5, r, ROOF_U + 0.4)], 0.22, "foil_gold", n=6, kind="raw")
    # A walkway with railings across the roof behind the parapet, a comms mast, dishes, tanks.
    box((HALL_F1 - 2.6, -WALL_R + 1.0, ROOF_U + 0.08), (HALL_F1 - 1.2, WALL_R - 1.0, ROOF_U + 0.2), "floor_grate", kind="raw")
    for f in (HALL_F1 - 2.6, HALL_F1 - 1.2):
        with placed((0, 0, ROOF_U + 0.2)):
            railing((f, -WALL_R + 1.0, 0.0), (f, WALL_R - 1.0, 0.0), post_gap=3.0, collide=False, kick=False)
    cyl((SKY_F0 - 2.0, 9.0, ROOF_U), (SKY_F0 - 2.0, 9.0, ROOF_U + 9.0), 0.16, "metal_dark", n=6, kind="raw", radius1=0.06)
    for u, half in ((ROOF_U + 4.0, 1.4), (ROOF_U + 6.0, 1.0), (ROOF_U + 7.6, 0.6)):
        box((SKY_F0 - 2.05, 9.0 - half, u), (SKY_F0 - 1.95, 9.0 + half, u + 0.08), "metal_dark", kind="raw")
    ball((SKY_F0 - 2.0, 9.0, ROOF_U + 9.1), 0.14, "light_red", n=6, kind="raw")
    for (f, r), radius, lean_to in (((SKY_F0 - 1.6, -10.5), 1.5, (0.5, -0.4)), ((SKY_F1 + 1.9, 20.5), 1.1, (0.6, 0.5))):
        cyl((f, r, ROOF_U), (f, r, ROOF_U + 1.6), 0.14, "metal_dark", n=6, kind="raw")
        with placed((f, r, ROOF_U + 2.0), forward=(-lean_to[1], lean_to[0], 0), up=(lean_to[0], lean_to[1], 0.75)):
            dish(radius)
    for r in (-24.0, -21.6):
        revolve((SKY_F1 + 1.0, r, ROOF_U + 1.0), (1, 0, 0), [(0.0, 0.0), (0.3, 0.8), (0.8, 1.0), (2.4, 1.0), (2.9, 0.8), (3.2, 0.0)], "hull_primary", n=10, kind="raw")
        revolve((SKY_F1 + 2.4, r, ROOF_U + 1.0), (1, 0, 0), [(0.0, 1.05), (0.4, 1.05), (0.4, 0.98), (0.0, 0.98)], "foil_gold", n=10, kind="raw", loop=True)
        box((SKY_F1 + 1.6, r - 0.5, ROOF_U), (SKY_F1 + 1.9, r + 0.5, ROOF_U + 0.5), "metal_dark", kind="raw")
        box((SKY_F1 + 3.3, r - 0.5, ROOF_U), (SKY_F1 + 3.6, r + 0.5, ROOF_U + 0.5), "metal_dark", kind="raw")
    for i, f in enumerate((BACK_F + 2.0, BACK_F + 4.6)):
        box((f, -16.0 + i * 30.0, ROOF_U), (f + 2.0, -13.0 + i * 30.0, ROOF_U + 1.2), "hull_secondary", kind="mass")
        grille((f + 0.2, -16.05 + i * 30.0, ROOF_U + 0.25), (f + 1.8, -16.0 + i * 30.0, ROOF_U + 0.95), 2, pitch=0.12)
    # The facade's back (above the roof), the side walls and the underside.
    clad([V(HALL_F1 - 0.2, -WALL_R, ROOF_U), V(HALL_F1 - 0.2, WALL_R, ROOF_U), V(HALL_F1 - 0.2, WALL_R, FACADE_TOP), V(HALL_F1 - 0.2, -WALL_R, FACADE_TOP)], (-1, 0, 0), rng,
         grid=(12, 1), height=0.08, alt=(("hull_secondary", 0.2),))
    with mirrored(True):
        mrng = random.Random(31)
        for a, b, lo in ((BACK_F, BAY_F0 - 0.8, -2.0), (BAY_F1 + 0.8, FACADE_F - 2.5, -2.0), (BAY_F0 - 0.8, BAY_F1 + 0.8, BAY_H + 0.8)):
            clad([V(a, WALL_R, lo), V(b, WALL_R, lo), V(b, WALL_R, ROOF_U), V(a, WALL_R, ROOF_U)], (0, 1, 0), mrng, max_size=4.0, min_size=1.6, height=0.08,
                 alt=(("hull_secondary", 0.15),), detail=hull_detail(0.0, 0.2))
        clad([V(BACK_F, WALL_R, -2.0), V(FACADE_F, WALL_R, -2.0), V(FACADE_F, 22.0, SLAB_U), V(BACK_F, 22.0, SLAB_U)], (0, 1, -1), mrng, grid=(6, 1), height=0.08,
             alt=(("hull_secondary", 0.25),))
        clad([V(BACK_F, HOLE + 0.4, SLAB_U), V(FACADE_F, HOLE + 0.4, SLAB_U), V(FACADE_F, 22.0, SLAB_U), V(BACK_F, 22.0, SLAB_U)], (0, 0, -1), mrng, max_size=6.0, min_size=2.5,
             height=0.08, alt=(("hull_secondary", 0.25),), detail=hull_detail(0.0, 0.25))
    for a, b in ((BACK_F, WELL_F - HOLE - 0.4), (WELL_F + HOLE + 0.4, FACADE_F)):
        clad([V(a, -HOLE - 0.4, SLAB_U), V(b, -HOLE - 0.4, SLAB_U), V(b, HOLE + 0.4, SLAB_U), V(a, HOLE + 0.4, SLAB_U)], (0, 0, -1), rng, grid=(2, 2), height=0.08,
             alt=(("hull_secondary", 0.25),))


# ----------------------------------------------------------------------------------------------
# Counters along the back of the hall: the dock office, the market stalls, the bar.
# ----------------------------------------------------------------------------------------------

def counter(r0, r1, top="metal_bare", body="interior_dark", height=1.0, stripe="hull_accent", foot_rail=False):
    """A length of counter along the back line, between R = r0 and r1; customers stand on its +F side."""
    box((COUNTER_F0 + 0.04, r0, 0.0), (COUNTER_F1 - 0.04, r1, height - 0.04), body, kind="hard")
    box((COUNTER_F0 - 0.06, r0 - 0.03, height - 0.04), (COUNTER_F1 + 0.10, r1 + 0.03, height), top, kind="hard")
    box((COUNTER_F1 - 0.04, r0 + 0.04, 0.0), (COUNTER_F1 - 0.01, r1 - 0.04, 0.1), "metal_dark", kind="raw")
    count = max(1, int(round((r1 - r0) / 1.2)))
    for k in range(count):
        a, b = lerp(r0, r1, k / count) + 0.03, lerp(r0, r1, (k + 1) / count) - 0.03
        box((COUNTER_F1 - 0.045, a, 0.14), (COUNTER_F1 - 0.01, b, height - 0.2), "interior_panel", kind="trim")
    if stripe:
        box((COUNTER_F1 - 0.05, r0 + 0.02, height - 0.17), (COUNTER_F1, r1 - 0.02, height - 0.08), stripe, kind="raw")
    if foot_rail:
        pipe([V(COUNTER_F1 + 0.16, r0 + 0.1, 0.2), V(COUNTER_F1 + 0.16, r1 - 0.1, 0.2)], 0.022, "metal_bare", n=8, kind="raw")
        for r in spread(r0 + 0.3, r1 - 0.3, max(2, count // 2)):
            pipe([V(COUNTER_F1 - 0.04, r, 0.2), V(COUNTER_F1 + 0.16, r, 0.2)], 0.014, "metal_bare", n=6, kind="raw")
    cbox((COUNTER_F0 - 0.06, r0, 0.0), (COUNTER_F1 + 0.10, r1, height), "prop")


def partition(r, height=2.4, f1=COUNTER_F1):
    box((HALL_F0, r - 0.06, 0.0), (f1, r + 0.06, height), "interior_panel", kind="hard")
    box((HALL_F0, r - 0.075, height - 0.08), (f1 + 0.02, r + 0.075, height + 0.02), "metal_dark", kind="trim")
    cbox((HALL_F0, r - 0.06, 0.0), (f1, r + 0.06, height), "wall")


def terminal(point, facing):
    """A small counter-top terminal whose screen faces `facing`."""
    with on_wall(point, facing):
        box((-0.08, -0.08, 0.0), (0.08, 0.08, 0.02), "metal_dark", kind="raw")
        cyl((0, 0, 0.02), (0, 0, 0.16), 0.018, "metal_dark", n=6, kind="raw")
        hexa([V(-0.2, -0.02, 0.14), V(0.2, -0.02, 0.14), V(0.2, 0.0, 0.14), V(-0.2, 0.0, 0.14),
              V(-0.2, -0.08, 0.42), V(0.2, -0.08, 0.42), V(0.2, -0.06, 0.42), V(-0.2, -0.06, 0.42)], "metal_dark", kind="trim")
        hexa([V(-0.18, 0.0, 0.155), V(0.18, 0.0, 0.155), V(0.18, 0.004, 0.155), V(-0.18, 0.004, 0.155),
              V(-0.18, -0.058, 0.405), V(0.18, -0.058, 0.405), V(0.18, -0.054, 0.405), V(-0.18, -0.054, 0.405)], "screen", kind="raw")


def shelves(r0, r1, rng, levels=(1.0, 1.5, 2.0), depth=0.4, goods=("bottle",), back=None):
    """Shelving on the back wall between R = r0 and r1, stocked."""
    f0 = HALL_F0 + 0.05
    if back:
        box((f0, r0, levels[0] - 0.1), (f0 + 0.03, r1, levels[-1] + 0.55), back, kind="raw")
    for r in (r0, r1):
        box((f0, r - 0.025, 0.0), (f0 + depth, r + 0.025, levels[-1] + 0.6), "metal_dark", kind="trim")
    for u in levels:
        box((f0, r0, u - 0.03), (f0 + depth, r1, u), "metal_dark", kind="trim")
        r = r0 + 0.12
        while r < r1 - 0.15:
            kind = rng.choice(goods)
            if kind == "bottle":
                h = rng.uniform(0.22, 0.34)
                radius = rng.uniform(0.035, 0.05)
                slot = rng.choice(("glass", "hull_accent", "cargo_teal", "counter_top", "glass", "plant_green", "metal_bare", "cargo_rust"))
                f = f0 + depth * rng.uniform(0.45, 0.7)
                revolve((f, r, u), (0, 0, 1), [(0.0, radius), (h * 0.6, radius), (h * 0.75, radius * 0.4), (h, radius * 0.4)], slot, n=6, kind="raw")
                r += radius * 2 + rng.uniform(0.02, 0.09)
            elif kind == "box":
                w, h = rng.uniform(0.2, 0.45), rng.uniform(0.15, 0.36)
                if r + w > r1 - 0.1:
                    break
                box((f0 + 0.06, r, u), (f0 + depth - rng.uniform(0.03, 0.1), r + w, u + h),
                    rng.choice(("hull_secondary", "cargo_teal", "hull_accent", "cargo_rust", "interior_panel", "hazard", "hull_primary")), kind="trim")
                r += w + rng.uniform(0.03, 0.15)
            else:
                w = rng.uniform(0.3, 0.5)
                if r + w > r1 - 0.1:
                    break
                box((f0 + 0.05, r, u), (f0 + depth - 0.04, r + w, u + 0.12), "metal_dark", kind="trim")
                for i in range(3):
                    for j in range(2):
                        ball((f0 + 0.12 + j * 0.13, r + w * (i + 0.5) / 3, u + 0.14), 0.055, rng.choice(("plant_green", "hull_accent", "hazard", "cargo_rust")), n=6, kind="raw")
                r += w + rng.uniform(0.05, 0.15)
    cbox((f0 - 0.05, r0, 0.0), (f0 + depth, r1, levels[-1] + 0.6), "prop")


def band_sign(string, r, slot="sign_glow", pixel=0.07, u=4.25, board=True, facing=1):
    """A lit sign on the band over an aisle (facing=1: the back band, read from the nave)."""
    f = NAVE_F0 if facing > 0 else NAVE_F1
    half = text_width(string, pixel) / 2 + 0.25
    if board:
        box((f, r - half, u - 0.2), (f + facing * 0.08, r + half, u + 7 * pixel + 0.2), "decal_dark", kind="hard")
    sign(string, (f + facing * 0.08, r, u), (facing, 0, 0), pixel, slot, depth=0.03)


def dock_office(rng):
    """The arrivals desk in the middle of the back aisle, under the big board."""
    counter(-3.2, 3.2, height=1.08)
    partition(-4.5)
    partition(4.5)
    sign("DOCK OFFICE", (COUNTER_F1 + 0.001, 0.0, 0.42), (1, 0, 0), 0.035, "pad_paint", depth=0.006)
    for r in (-2.2, 0.0, 2.2):
        terminal((COUNTER_F0 + 0.2, r, 1.08), (-1, 0, 0))
    box((COUNTER_F0 + 0.05, 0.9, 1.08), (COUNTER_F1 - 0.05, 1.5, 1.1), "rubber", kind="raw")
    box((COUNTER_F0 + 0.1, -1.3, 1.08), (COUNTER_F0 + 0.4, -0.9, 1.3), "hull_secondary", kind="trim")
    # The wall behind: three status screens over a run of lockers.
    for r in (-2.9, 0.0, 2.9):
        with on_wall((HALL_F0 + 0.03, r, 1.75), (1, 0, 0)):
            wall_screen(2.5, 1.35, rows=6, rng=rng)
    for k in range(8):
        a = -4.3 + k * 1.075
        box((HALL_F0 + 0.03, a + 0.02, 0.0), (HALL_F0 + 0.5, a + 1.055, 1.5), "interior_panel" if k % 3 else "hull_secondary", kind="hard")
        box((HALL_F0 + 0.5, a + 0.85, 0.7), (HALL_F0 + 0.52, a + 0.95, 0.9), "metal_bare", kind="raw")
    cbox((HALL_F0, -4.3, 0.0), (HALL_F0 + 0.5, 4.3, 1.5), "prop")
    stool((25.75, -1.6, 0.0), height=0.62)
    # The big board on the band above, with its name in lights.
    with on_wall((NAVE_F0 + 0.03, 0.0, 3.98), (1, 0, 0)):
        wall_screen(8.0, 1.1, rows=5, rng=rng)
    sign("ARRIVALS - DEPARTURES", (NAVE_F0 + 0.04, 0.0, 5.17), (1, 0, 0), 0.045, "sign_glow", depth=0.03)
    note_spot("dock_master", (25.75, 0.6, 0.0), (1, 0, 0), "stand", "behind the dock office counter, under the arrivals board")


def stall(r0, r1, gap_at_low, rng, name, goods, body, top="metal_bare"):
    """A market stall in the back aisle between R = r0 and r1, with a 0.9 m way in at one end."""
    a, b = (r0 + 0.9, r1) if gap_at_low else (r0, r1 - 0.9)
    counter(a, b, top=top, body=body, height=0.95, stripe=None)
    shelves(r0 + 0.15, r1 - 0.15, rng, goods=goods)
    # Goods on the counter: trays, jars, small crates, a scale.
    r = a + 0.25
    while r < b - 0.6:
        kind = rng.choice(goods + ("crate",))
        if kind == "tray":
            box((COUNTER_F0 + 0.02, r, 0.95), (COUNTER_F1 - 0.02, r + 0.5, 1.03), "metal_dark", kind="trim")
            for i in range(3):
                for j in range(3):
                    ball((COUNTER_F0 + 0.13 + j * 0.16, r + 0.09 + i * 0.16, 1.05), 0.065, rng.choice(("plant_green", "hull_accent", "hazard", "cargo_rust", "plant_green")), n=6, kind="raw")
            r += 0.62
        elif kind == "bottle":
            for i in range(rng.randint(2, 4)):
                h = rng.uniform(0.2, 0.3)
                revolve((COUNTER_F0 + rng.uniform(0.15, 0.4), r + i * 0.12, 0.95), (0, 0, 1), [(0.0, 0.045), (h * 0.6, 0.045), (h * 0.75, 0.018), (h, 0.018)],
                        rng.choice(("glass", "cargo_teal", "counter_top", "hull_accent")), n=6, kind="raw")
            r += 0.6
        else:
            w = rng.uniform(0.35, 0.55)
            crate((COUNTER_F0 + 0.08, r, 0.95), (COUNTER_F1 - 0.1, r + w, 0.95 + rng.uniform(0.2, 0.34)), rng.choice(("hull_secondary", "cargo_teal", "cargo_rust")), collide=False, label=False)
            r += w + 0.15
    terminal((COUNTER_F0 + 0.18, b - 0.3, 0.95), (-1, 0, 0))
    # A lamp over the counter and the stall's sign on the band above.
    mid = (r0 + r1) / 2
    cyl((COUNTER_F1 - 0.2, mid, AISLE_H - 0.03), (COUNTER_F1 - 0.2, mid, 2.75), 0.012, "metal_dark", n=5, kind="raw")
    revolve((COUNTER_F1 - 0.2, mid, 2.52), (0, 0, 1), [(0.0, 0.2), (0.16, 0.09), (0.23, 0.03), (0.23, 0.0)], "counter_top", n=10, kind="raw")
    ball((COUNTER_F1 - 0.2, mid, 2.52), 0.06, "light_white", n=6, kind="raw")
    band_sign(name, mid, pixel=0.055, u=4.2)


def awning(r0, r1, slot, rng):
    """A canvas awning over a pair of stalls, hung from the band and propped on two poles."""
    top_f, top_u, low_f, low_u = NAVE_F0 + 0.05, 3.72, NAVE_F0 + 1.45, 2.92
    hexa([V(top_f, r0, top_u), V(low_f, r0, low_u), V(low_f, r1, low_u), V(top_f, r1, top_u),
          V(top_f, r0, top_u + 0.03), V(low_f, r0, low_u + 0.03), V(low_f, r1, low_u + 0.03), V(top_f, r1, top_u + 0.03)], slot, kind="trim")
    count = int((r1 - r0) / 0.42)
    for k in range(count):
        a, b = lerp(r0, r1, k / count), lerp(r0, r1, (k + 1) / count)
        if k % 2 == 0:
            box((low_f - 0.012, a, low_u - 0.2), (low_f + 0.012, b, low_u + 0.01), slot, kind="raw")
        else:
            box((low_f - 0.012, a, low_u - 0.12), (low_f + 0.012, b, low_u + 0.01), "pad_paint", kind="raw")
    pipe([V(low_f, r0 - 0.05, low_u + 0.045), V(low_f, r1 + 0.05, low_u + 0.045)], 0.02, "metal_dark", n=6, kind="raw")
    for r in (r0 + 0.1, r1 - 0.1):
        pipe([V(NAVE_F0 + 0.06, r, 3.0), V(low_f, r, low_u + 0.03)], 0.016, "metal_dark", n=5, kind="raw")


def market(rng):
    partition(-13.5)
    partition(-22.25)
    for mid in (-18.0, -9.0):
        box((HALL_F0, mid - 0.05, 0.0), (COUNTER_F0, mid + 0.05, 1.5), "interior_panel", kind="hard")
        cbox((HALL_F0, mid - 0.05, 0.0), (COUNTER_F0, mid + 0.05, 1.5), "wall")
    # The ways in behind the counters are at the low partitions, clear of the columns.
    stall(-22.1, -18.1, False, rng, "PROVISIONS", ("tray", "tray", "box"), "cargo_rust", top="counter_top")
    stall(-17.9, -13.65, True, rng, "TEA - SPICE", ("bottle", "tray", "bottle"), "cargo_teal", top="counter_top")
    stall(-13.35, -9.1, False, rng, "SHIP PARTS", ("box", "box", "crate"), "hull_secondary")
    stall(-8.9, -4.65, True, rng, "CHARTS", ("box", "bottle"), "interior_dark")
    awning(-22.0, -13.75, "fabric_awning", rng)
    awning(-13.25, -4.75, "fabric_teal", rng)
    note_spot("trader", (25.75, -20.0, 0.0), (1, 0, 0), "stand", "behind the provisions stall's counter")
    note_spot("trader", (25.75, -11.2, 0.0), (1, 0, 0), "stand", "behind the ship-parts stall's counter")
    # The stores corner beyond the last partition.
    crate((HALL_F0 + 0.1, -24.8, 0.0), (HALL_F0 + 1.3, -23.6, 1.0), "hull_secondary")
    crate((HALL_F0 + 0.2, -24.7, 1.0), (HALL_F0 + 1.1, -23.8, 1.8), "cargo_teal", collide=False)
    crate((HALL_F0 + 1.5, -24.8, 0.0), (HALL_F0 + 2.6, -23.5, 0.8), "cargo_rust")
    drum((HALL_F0 + 0.5, -22.9, 0.0), slot="hull_accent")
    drum((HALL_F0 + 1.2, -23.1, 0.0), slot="hull_primary")
    cbox((HALL_F0, -25.0, 1.0), (HALL_F0 + 1.3, -23.6, 1.8), "prop")
    # A free-standing stall out in the hall: a long table of goods under a canvas on four poles.
    f0, f1, r0, r1 = 32.6, 34.2, -17.6, -14.2
    box((f0, r0, 0.82), (f1, r1, 0.88), "counter_top", kind="hard")
    for f in (f0 + 0.08, f1 - 0.08):
        for r in (r0 + 0.08, r1 - 0.08):
            box((f - 0.04, r - 0.04, 0.0), (f + 0.04, r + 0.04, 0.82), "metal_dark", kind="trim")
    box((f0 + 0.05, r0 + 0.05, 0.25), (f1 - 0.05, r1 - 0.05, 0.29), "metal_dark", kind="trim")
    cbox((f0, r0, 0.0), (f1, r1, 0.88), "prop")
    for i in range(5):
        r = r0 + 0.2 + i * 0.66
        if i % 2 == 0:
            box((f0 + 0.15, r, 0.88), (f1 - 0.15, r + 0.5, 0.96), "metal_dark", kind="trim")
            for a in range(4):
                for b in range(2):
                    ball((f0 + 0.35 + a * 0.3, r + 0.14 + b * 0.22, 0.99), 0.075, rng.choice(("plant_green", "hull_accent", "hazard", "cargo_rust")), n=6, kind="raw")
        else:
            crate((f0 + 0.2, r, 0.88), (f1 - 0.3, r + 0.48, 1.16), rng.choice(("cargo_teal", "hull_secondary")), collide=False, label=False)
    crate((f0 + 0.2, r0 + 0.3, 0.29), (f0 + 1.0, r0 + 1.1, 0.75), "hull_secondary", collide=False)
    for f in (f0 - 0.25, f1 + 0.25):
        for r in (r0 - 0.25, r1 + 0.25):
            cyl((f, r, 0.0), (f, r, 2.95), 0.03, "metal_dark", n=6, kind="raw")
            revolve((f, r, 0.0), (0, 0, 1), [(0.0, 0.14), (0.03, 0.14), (0.05, 0.04)], "metal_dark", n=8, kind="raw")
            cbox((f - 0.05, r - 0.05, 0.0), (f + 0.05, r + 0.05, 2.95), "prop")
    mid_f, mid_r = (f0 + f1) / 2, (r0 + r1) / 2
    for fa, fb in ((f0 - 0.4, mid_f), (mid_f, f1 + 0.4)):
        ua, ub = (2.86, 3.2) if fa < mid_f else (3.2, 2.86)
        hexa([V(fa, r0 - 0.4, ua), V(fb, r0 - 0.4, ub), V(fb, r1 + 0.4, ub), V(fa, r1 + 0.4, ua),
              V(fa, r0 - 0.4, ua + 0.03), V(fb, r0 - 0.4, ub + 0.03), V(fb, r1 + 0.4, ub + 0.03), V(fa, r1 + 0.4, ua + 0.03)], "fabric_awning", kind="trim")
    note_spot("trader", (34.95, -15.9, 0.0), (-1, 0, 0), "stand", "beside the free-standing stall in the hall")
    crate_stack((35.0, -18.3, 0.0), rng, cols=1, rows=1, levels=2, size=(0.9, 0.8, 0.6))


def bar_area(rng):
    """The bar, "The Well", along the back aisle to the right of the dock office."""
    r0, r1 = 6.2, 22.0
    counter(r0, r1, top="counter_top", body="interior_dark", height=1.1, stripe=None, foot_rail=True)
    box((COUNTER_F1 + 0.02, r0 + 0.1, 1.0), (COUNTER_F1 + 0.06, r1 - 0.1, 1.035), "sign_glow", kind="raw")
    box((HALL_F0, r1 - 0.06, 0.0), (COUNTER_F1, r1 + 0.06, 1.1), "interior_dark", kind="hard")
    cbox((HALL_F0, r1 - 0.06, 0.0), (COUNTER_F1, r1 + 0.06, 1.1), "wall")
    # Back bar: lit shelves of bottles, a mirror-dark panel, the taps, a till.
    shelves(6.6, 13.6, rng, levels=(1.15, 1.6, 2.05, 2.5), depth=0.32, goods=("bottle",), back="window_lit")
    shelves(14.4, 21.6, rng, levels=(1.15, 1.6, 2.05, 2.5), depth=0.32, goods=("bottle",), back="window_lit")
    box((HALL_F0 + 0.03, 6.6, 0.0), (HALL_F0 + 0.62, 21.6, 0.95), "interior_dark", kind="hard")
    box((HALL_F0 + 0.0, 6.5, 0.95), (HALL_F0 + 0.66, 21.7, 0.99), "counter_top", kind="hard")
    for r in (9.0, 12.2, 16.5, 19.6):
        box((COUNTER_F0 + 0.18, r - 0.2, 1.1), (COUNTER_F0 + 0.34, r + 0.2, 1.16), "metal_dark", kind="trim")
        for k in range(3):
            rr = r - 0.13 + k * 0.13
            pipe([V(COUNTER_F0 + 0.26, rr, 1.16), V(COUNTER_F0 + 0.26, rr, 1.42), V(COUNTER_F0 + 0.16, rr, 1.42), V(COUNTER_F0 + 0.16, rr, 1.36)], 0.014, "metal_bare", n=6, kind="raw")
            box((COUNTER_F0 + 0.24, rr - 0.012, 1.42), (COUNTER_F0 + 0.28, rr + 0.012, 1.52), ("hull_accent", "cargo_teal", "metal_dark")[k], kind="raw")
    terminal((COUNTER_F0 + 0.2, 14.0, 1.1), (-1, 0, 0))
    for r in (7.2, 10.4, 17.8, 20.6):
        for k in range(rng.randint(2, 4)):
            cyl((COUNTER_F0 + 0.3 + (k % 2) * 0.1, r + k * 0.09, 1.1), (COUNTER_F0 + 0.3 + (k % 2) * 0.1, r + k * 0.09, 1.22), 0.035, "glass", n=6, kind="raw")
    # A rack of glasses hung over the bar.
    for f in (COUNTER_F0 + 0.1, COUNTER_F1 - 0.1):
        pipe([V(f, r0 + 0.6, AISLE_H - 0.03), V(f, r0 + 0.6, 2.45), V(f, r1 - 0.6, 2.45), V(f, r1 - 0.6, AISLE_H - 0.03)], 0.016, "metal_bare", n=6, kind="raw")
    for r in spread(r0 + 1.0, r1 - 1.0, 18):
        cyl((COUNTER_F0 + 0.3, r, 2.3), (COUNTER_F0 + 0.3, r, 2.44), 0.035, "glass", n=6, kind="raw")
    box((COUNTER_F0 + 0.05, r0 + 0.5, 2.44), (COUNTER_F1 - 0.05, r1 - 0.5, 2.47), "metal_dark", kind="trim")
    # Stools along the front, the sign on the band above.
    for r in (7.2, 8.4, 9.6, 10.8, 12.0, 16.2, 17.4, 18.6, 19.8, 21.0):
        stool((COUNTER_F1 + 0.48, r, 0.0))
    band_sign("THE WELL", 13.5, slot="neon_pink", pixel=0.13, u=4.25)
    band_sign("BAR", 21.0, slot="sign_glow", pixel=0.09, u=4.4)
    note_light("bar_back", (25.2, 14.0, 2.9), (1.0, 0.8, 0.55), 30000, 12.0)
    note_spot("bartender", (25.7, 11.0, 0.0), (1, 0, 0), "stand", "behind the bar")
    note_spot("traveller", (COUNTER_F1 + 0.62, 14.75, 0.0), (-1, 0, 0), "lean", "leaning on the bar")
    # Tables and chairs out in the hall.
    for (f, r), seats in (((31.6, 9.3), 3), ((36.0, 9.8), 2), ((31.4, 15.6), 3), ((35.9, 16.2), 3)):
        table((f, r, 0.0), radius=0.5)
        for k in range(seats):
            a = 2 * math.pi * k / seats + rng.uniform(0, 1.5)
            chair((f + 0.85 * math.cos(a), r + 0.85 * math.sin(a), 0.0), (-math.cos(a), -math.sin(a), 0))
        for k in range(rng.randint(1, 3)):
            cyl((f + rng.uniform(-0.25, 0.25), r + rng.uniform(-0.25, 0.25), 0.74), (f + rng.uniform(-0.25, 0.25), r + rng.uniform(-0.25, 0.25), 0.86), 0.035, "glass", n=6, kind="raw")


def seating(rng):
    """The front aisle: benches under the windows, an information post by each door, machines and luggage."""
    for a, b in WINDOWS:
        for k in range(2):
            start = lerp(a, b, (k + 0.5) / 2) - 1.3
            with placed((HALL_F1 - 0.42, start, 0.0), forward=(0, 1, 0)):
                bench(2.6)                  # sitters face into the hall (local +R = -F)
    # Information posts inside each door.
    for side in (-1, 1):
        f, r = 39.85, side * 11.2
        box((f - 0.12, r - 0.35, 0.0), (f + 0.12, r + 0.35, 2.05), "interior_dark", kind="hard")
        box((f - 0.14, r - 0.3, 1.0), (f - 0.12, r + 0.3, 1.9), "screen", kind="raw")
        box((f + 0.12, r - 0.3, 1.0), (f + 0.14, r + 0.3, 1.9), "screen", kind="raw")
        box((f - 0.16, r - 0.38, 2.05), (f + 0.16, r + 0.38, 2.12), "hull_accent", kind="trim")
        cbox((f - 0.14, r - 0.35, 0.0), (f + 0.14, r + 0.35, 2.12), "prop")
    # Right-hand end: vending machines and lockers against the front wall.
    for k, (slot, lit) in enumerate((("hull_accent", "screen"), ("cargo_teal", "window_lit"), ("hull_secondary", "screen"))):
        r = 20.2 + k * 1.25
        box((HALL_F1 - 0.85, r, 0.0), (HALL_F1 - 0.04, r + 1.1, 2.1), slot, kind="hard")
        box((HALL_F1 - 0.87, r + 0.1, 0.9), (HALL_F1 - 0.85, r + 0.75, 1.9), lit, kind="raw")
        box((HALL_F1 - 0.88, r + 0.82, 1.2), (HALL_F1 - 0.85, r + 1.0, 1.6), "metal_dark", kind="raw")
        box((HALL_F1 - 0.88, r + 0.15, 0.25), (HALL_F1 - 0.85, r + 0.75, 0.5), "decal_dark", kind="raw")
    cbox((HALL_F1 - 0.88, 20.2, 0.0), (HALL_F1, 23.85, 2.1), "prop")
    # Left-hand end: a luggage trolley and cargo waiting to go out.
    crate_stack((HALL_F1 - 1.5, -24.6, 0.0), rng, cols=1, rows=3, levels=2, size=(1.1, 1.0, 0.8))
    # Signs on the front band, read on the way out to the pads.
    band_sign("PAD 1", -17.0, pixel=0.08, u=4.3, facing=-1)
    band_sign("PAD 2", 17.0, pixel=0.08, u=4.3, facing=-1)
    band_sign("HIGHPORT DOCKS", 0.0, slot="pad_paint", pixel=0.09, u=4.6, board=False, facing=-1)
    with on_wall((NAVE_F1 - 0.03, -8.5, 4.15), (-1, 0, 0)):
        wall_screen(3.2, 1.2, rows=4, rng=rng)
    with on_wall((NAVE_F1 - 0.03, 8.5, 4.15), (-1, 0, 0)):
        wall_screen(3.2, 1.2, rows=4, rng=rng)
    # Planters in the hall, and a guard by the right-hand door.
    planter((39.6, -5.6, 0.0), (40.2, -3.4, 0.55), rng, plants=3, tall=1.2)
    planter((39.6, 3.4, 0.0), (40.2, 5.6, 0.55), rng, plants=3, tall=1.2)
    note_spot("guard", (41.6, 20.0, 0.0), (0, -1, 0), "stand", "inside the right-hand door, watching arrivals")
    note_spot("traveller", (WELL_F + WELL_A + 0.5, 0.9, 0.0), (-1, 0, 0), "lean", "at the Well's railing, looking down at the planet")


def furnishings(rng):
    """The things that make the hall look used: way-finding on the floor and overhead, seats out in
    the hall, bins, luggage, notices and vents on the walls, air ducts under the nave roof."""
    # Guide lines let into the floor from each door, and words where they part.
    for side in (-1, 1):
        r = side * DOOR_R
        for dr in (-0.9, 0.9):
            box((39.75, r + dr - 0.03, -0.01), (HALL_F1 - 0.5, r + dr + 0.03, 0.002), "metal_bare", kind="raw")
        for f in (40.4, 41.3, 42.2):
            prism([V(f - 0.35, r, -0.01), V(f, r - 0.45, -0.01), V(f + 0.12, r - 0.45, -0.01), V(f - 0.23, r, -0.01), V(f + 0.12, r + 0.45, -0.01), V(f, r + 0.45, -0.01)],
                  (0, 0, 0.013), "pad_paint", kind="raw")
    floor_text("MARKET", (39.95, -17.0), (-1, 0), 0.05, "pad_paint")
    floor_text("THE WELL - BAR", (39.95, 17.0), (-1, 0), 0.05, "pad_paint")
    floor_text("DOCK OFFICE", (28.9, 0.0), (-1, 0), 0.06, "pad_paint")
    # Hanging signs inside each door, under the aisle ceiling (their undersides at 3.05 m).
    for side, words in ((-1, "< MARKET   DOCK OFFICE >"), (1, "< DOCK OFFICE   BAR >")):
        r = side * DOOR_R
        half = text_width(words, 0.035) / 2 + 0.2
        box((40.3, r - half, 3.05), (40.38, r + half, 3.5), "decal_dark", kind="hard")
        for dr in (-half + 0.3, half - 0.3):
            cyl((40.34, r + dr, 3.5), (40.34, r + dr, AISLE_H - 0.03), 0.012, "metal_dark", n=5, kind="raw")
        sign(words, (40.38, r, 3.15), (1, 0, 0), 0.035, "sign_glow", depth=0.015)
        sign("PADS >" if side < 0 else "< PADS", (40.3, r, 3.15), (-1, 0, 0), 0.035, "sign_glow", depth=0.015)
    # A seating island between the market and the Well: two benches back to back and a planter.
    with placed((32.2, -9.6, 0.0), forward=(1, 0, 0)):
        bench(2.6)
    with placed((34.8, -10.3, 0.0), forward=(-1, 0, 0)):
        bench(2.6)
    planter((35.0, -10.25, 0.0), (35.9, -9.65, 0.5), rng, plants=2, tall=1.0)
    planter((31.1, -10.25, 0.0), (32.0, -9.65, 0.5), rng, plants=2, tall=1.0)
    # Luggage left by the benches and at the door: soft bags and hard cases.
    for (f, r), slot, size in (((33.0, -8.95), "cargo_teal", (0.5, 0.3, 0.34)), ((33.6, -8.9), "seat_fabric", (0.34, 0.26, 0.5)), ((34.3, -11.0), "cargo_rust", (0.6, 0.36, 0.3)),
                              ((42.0, -6.0), "seat_fabric", (0.3, 0.5, 0.36)), ((42.05, 1.2), "hull_accent", (0.32, 0.55, 0.4)), ((42.0, 9.6), "cargo_teal", (0.3, 0.46, 0.5)),
                              ((30.0, 28.2), "cargo_rust", (0.5, 0.3, 0.3))):
        box((f, r, 0.0), (f + size[0], r + size[1], size[2]), slot, kind="soft")
        box((f + size[0] * 0.3, r + size[1] * 0.4, size[2]), (f + size[0] * 0.7, r + size[1] * 0.6, size[2] + 0.04), "rubber", kind="raw")
        cbox((f, r, 0.0), (f + size[0], r + size[1], size[2]), "prop")
    # Bins beside some columns.
    for f, r in ((COLUMN_F[1] - 0.75, 13.5), (COLUMN_F[1] - 0.75, -13.5), (COLUMN_F[0] + 0.75, 22.5), (COLUMN_F[0] + 0.75, -4.5)):
        revolve((f, r, 0.0), (0, 0, 1), [(0.0, 0.2), (0.02, 0.22), (0.7, 0.24), (0.7, 0.19), (0.66, 0.19), (0.66, 0.0)], "metal_bare", n=10, kind="raw")
        revolve((f, r, 0.5), (0, 0, 1), [(0.0, 0.243), (0.1, 0.243), (0.1, 0.23), (0.0, 0.23)], "hull_accent", n=10, kind="raw", loop=True)
        cbox((f - 0.24, r - 0.24, 0.0), (f + 0.24, r + 0.24, 0.7), "prop")
    # Notices, vents and service panels on the walls.
    for f, facing_r in ((25.5, 1), (41.5, 1), (25.5, -1), (41.5, -1)):
        r = -facing_r * (HALL_R - 0.03)
        with on_wall((f, r, 0.0), (0, facing_r, 0)):
            box((-0.55, 0.0, 2.75), (0.55, 0.05, 3.25), "metal_dark", kind="trim")
            for k in range(6):
                box((-0.5, 0.04, 2.8 + k * 0.075), (0.5, 0.07, 2.84 + k * 0.075), "interior_dark", kind="raw")
            box((-0.4, 0.0, 1.25), (0.4, 0.035, 2.3), "decal_dark", kind="trim")
            box((-0.36, 0.035, 1.3), (0.36, 0.045, 2.26), ("hull_accent", "cargo_teal", "screen", "fabric_awning")[int(f + facing_r) % 4], kind="raw")
            box((-0.3, 0.045, 2.0), (0.3, 0.05, 2.18), "pad_paint", kind="raw")
            box((-0.3, 0.045, 1.4), (0.1, 0.05, 1.5), "pad_paint", kind="raw")
            box((0.75, 0.0, 0.9), (1.05, 0.12, 1.5), "hull_accent", kind="hard")
            box((0.79, 0.12, 1.0), (1.01, 0.13, 1.4), "glass", kind="raw")
            cyl((0.9, 0.05, 0.98), (0.9, 0.05, 1.36), 0.05, "light_red", n=8, kind="raw")
    for r in (-23.0, -20.6, 13.6, 20.2):
        with on_wall((HALL_F1 - 0.03, r, 0.0), (-1, 0, 0)):
            box((-0.3, 0.0, 1.3), (0.3, 0.03, 2.2), "decal_dark", kind="trim")
            box((-0.26, 0.03, 1.34), (0.26, 0.04, 2.16), ("screen", "hull_accent", "cargo_teal", "fabric_awning")[int(abs(r)) % 4], kind="raw")
            box((-0.2, 0.04, 1.95), (0.2, 0.045, 2.08), "pad_paint", kind="raw")
    # Air ducts along both sides of the nave, hung from the bands, with outlets.
    for f, face in ((NAVE_F0 + 0.8, 1), (NAVE_F1 - 0.8, -1)):
        cyl((f, -HALL_R + 0.4, 5.7), (f, HALL_R - 0.4, 5.7), 0.26, "metal_bare", n=10, kind="raw")
        for r in spread(-22.0, 22.0, 8):
            revolve((f, r - 0.06, 5.7), (0, 1, 0), [(0.0, 0.285), (0.12, 0.285), (0.12, 0.25), (0.0, 0.25)], "metal_dark", n=10, kind="raw", loop=True)
            box((f - 0.03, r + 0.3, 5.7), (f + 0.03, r + 0.36, NAVE_H - 0.03), "metal_dark", kind="raw")
            box((f + face * 0.2, r + 1.2, 5.52), (f + face * 0.34, r + 2.2, 5.88), "metal_dark", kind="raw")
    # Banners hung on the bands between the signs.
    for r, slot in ((-23.6, "fabric_awning"), (4.6, "fabric_teal"), (-4.6, "fabric_awning")):
        box((NAVE_F0 + 0.04, r - 0.45, 4.0), (NAVE_F0 + 0.07, r + 0.45, 6.1), slot, kind="raw")
        box((NAVE_F0 + 0.03, r - 0.5, 6.08), (NAVE_F0 + 0.1, r + 0.5, 6.14), "metal_dark", kind="raw")
        box((NAVE_F0 + 0.07, r - 0.3, 5.3), (NAVE_F0 + 0.075, r + 0.3, 5.7), "pad_paint", kind="raw")
    for r, slot in ((-23.6, "fabric_teal"), (23.6, "fabric_awning")):
        box((NAVE_F1 - 0.07, r - 0.45, 4.0), (NAVE_F1 - 0.04, r + 0.45, 6.1), slot, kind="raw")
        box((NAVE_F1 - 0.1, r - 0.5, 6.08), (NAVE_F1 - 0.03, r + 0.5, 6.14), "metal_dark", kind="raw")


def build_hall(rng):
    with section("hall_shell"):
        shell(rng)
    with section("hall_floor"):
        floors(rng)
    with section("hall_well"):
        well(rng)
    with section("hall_lining"):
        lining(rng)
    with section("hall_bays"):
        bay(-1, True, random.Random(41))
        bay(1, False, random.Random(42))
    with section("hall_facade"):
        facade(rng)
    with section("hall_outside"):
        outside(rng)
    with section("hall_office"):
        dock_office(rng)
    with section("hall_market"):
        market(rng)
    with section("hall_bar"):
        bar_area(rng)
    with section("hall_seating"):
        seating(rng)
    with section("hall_furnishings"):
        furnishings(rng)
    return {}
