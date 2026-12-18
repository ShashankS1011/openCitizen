"""Highport's landing deck: the plated floor with two pads, the flank buildings and wing walls
that shelter it, the atmosphere-field frame round its openings, the structure under it and the
things standing on the apron."""

from station_kit import *
from station_plan import *
from station_props import *
from station_exterior import hull_detail, sgn_zero

FLOOR_GAP = 0.006            # half the gap between two floor plates


def spread(start, end, count):
    return [lerp(start, end, i / count) for i in range(count + 1)]


R_LINES = spread(-49, -41, 2)[:-1] + spread(-41, -5, 8)[:-1] + spread(-5, 5, 2)[:-1] + spread(5, 41, 8)[:-1] + spread(41, 49, 2)
F_LINES = spread(DECK_F0, 61, 4) + spread(62, 98, 8)[:-1] + spread(98, 103.6, 2)


def deck_floor(rng):
    box((DECK_F0 - 2.5, -FLANK_R, -DECK_SLAB), (DECK_F1, FLANK_R, SUBFLOOR), "hull_secondary", kind="mass")
    cbox((DECK_F0 - 2.5, -FLANK_R, -DECK_SLAB), (DECK_F1, FLANK_R, 0.0), "floor")
    for i in range(len(F_LINES) - 1):
        f0, f1 = F_LINES[i], F_LINES[i + 1]
        drain = abs(f0 - 61.0) < 1e-6
        for j in range(len(R_LINES) - 1):
            r0, r1 = R_LINES[j], R_LINES[j + 1]
            if drain:
                for k in range(3):
                    a, b = lerp(r0, r1, k / 3), lerp(r0, r1, (k + 1) / 3)
                    box((f0 + FLOOR_GAP, a + FLOOR_GAP, -0.05), (f1 - FLOOR_GAP, b - FLOOR_GAP, 0.0), "floor_grate", kind="floor")
            elif f0 >= 61.5 and f1 <= 98.5:
                box((f0 + FLOOR_GAP, r0 + FLOOR_GAP, -0.05), (f1 - FLOOR_GAP, r1 - FLOOR_GAP, 0.0), "deck_plate", kind="floor")
            else:
                # Smaller plates where people walk: the apron behind the pads and the strip along the front.
                fm, rm = (f0 + f1) / 2, (r0 + r1) / 2
                for a, b in ((f0, fm), (fm, f1)):
                    for c, d in ((r0, rm), (rm, r1)):
                        box((a + FLOOR_GAP, c + FLOOR_GAP, -0.05), (b - FLOOR_GAP, d - FLOOR_GAP, 0.0), "deck_plate", kind="floor")


def paint(p0, p1, width, slot="pad_paint"):
    """A painted line on the deck between two (f, r) points; it stands 3 mm proud."""
    bar(V(p0[0], p0[1], -0.0035), V(p1[0], p1[1], -0.0035), width, 0.013, slot, kind="raw")


def stud(f, r, slot, radius=0.11):
    cyl((f, r, -0.01), (f, r, 0.004), radius, slot, n=8, kind="raw")
    revolve((f, r, -0.01), (0, 0, 1), [(0.0, radius + 0.09), (0.013, radius + 0.09), (0.013, radius), (0.0, radius)], "metal_dark", n=8, kind="raw", loop=True)


def pad_markings():
    half = PAD_SIZE / 2
    for number, (cf, cr) in enumerate(PADS, start=1):
        edge = half - 0.25
        for a, b in (((-edge, -half), (-edge, half)), ((edge, -half), (edge, half)), ((-half, -edge), (half, -edge)), ((-half, edge), (half, edge))):
            paint((cf + a[0], cr + a[1]), (cf + b[0], cr + b[1]), 0.5)
        revolve((cf, cr, -0.01), (0, 0, 1), [(0.0, 12.0), (0.013, 12.0), (0.013, 11.5), (0.0, 11.5)], "pad_paint", n=64, kind="raw", loop=True)
        revolve((cf, cr, -0.01), (0, 0, 1), [(0.0, 5.6), (0.013, 5.6), (0.013, 5.4), (0.0, 5.4)], "hazard", n=40, kind="raw", loop=True)
        floor_text(str(number), (cf + 3.15, cr), (-1, 0), 0.9, "pad_paint")
        # Centreline out to the front edge with an arrow head, and a stop bar for the nose.
        for k in range(4):
            f = cf + 12.6 + k * 1.3
            paint((f, cr), (f + 0.8, cr), 0.3)
        prism([V(cf + half - 0.9, cr, -0.01), V(cf + half - 2.3, cr - 1.1, -0.01), V(cf + half - 2.3, cr + 1.1, -0.01)], (0, 0, 0.013), "pad_paint", kind="raw")
        paint((cf + 9.75, cr - 2.5), (cf + 9.75, cr + 2.5), 0.3, "hazard")
        # Where the tail ramp comes down: a striped keep-clear box, and the pad's name for people.
        with placed((cf - 12.6, cr - 2.2, 0.0)):
            stripes(4.1, 4.4, pitch=0.6)
        for a, b in (((-12.7, -2.3), (-8.4, -2.3)), ((-12.7, 2.3), (-8.4, 2.3)), ((-12.7, -2.3), (-12.7, 2.3)), ((-8.4, -2.3), (-8.4, 2.3))):
            paint((cf + a[0], cr + a[1]), (cf + b[0], cr + b[1]), 0.12)
        floor_text(f"PAD {number}", (cf - half + 1.0, cr), (1, 0), 0.2, "pad_paint")
        # Corner blocks.
        for sf in (-1, 1):
            for sr in (-1, 1):
                with placed((cf + sf * half - (2.4 if sf > 0 else 0.0), cr + sr * half - (2.4 if sr > 0 else 0.0), 0.0)):
                    stripes(2.4, 2.4, pitch=0.6)
        # Lights: blue studs round the edge, amber round the circle, green at the corners.
        for k in range(9):
            t = -half + 0.25 + k * (PAD_SIZE - 0.5) / 8
            for f, r in ((cf + t, cr - half - 0.45), (cf + t, cr + half + 0.45), (cf - half - 0.45, cr + t), (cf + half + 0.45, cr + t)):
                stud(f, r, "light_green" if k in (0, 8) else "light_blue")
        for k in range(12):
            a = 2 * math.pi * (k + 0.5) / 12
            stud(cf + 12.6 * math.cos(a), cr + 12.6 * math.sin(a), "light_amber", 0.09)
        # Tie-down points let into the deck where the plates meet.
        for a in range(-3, 4):
            for b in range(-3, 4):
                if abs(a) == 3 or abs(b) == 3 or (a + b) % 2 == 0:
                    f, r = cf + a * 4.5, cr + b * 4.5
                    revolve((f, r, -0.02), (0, 0, 1), [(0.0, 0.16), (0.022, 0.16), (0.022, 0.07), (0.0, 0.07)], "metal_dark", n=8, kind="raw", loop=True)
                    box((f - 0.012, r - 0.07, -0.02), (f + 0.012, r + 0.07, 0.003), "metal_bare", kind="raw")


def deck_edge(rng):
    # Kerb and railing along the open front edge.
    blocks = 49
    for i in range(blocks):
        r0, r1 = lerp(-DECK_R, DECK_R, i / blocks), lerp(-DECK_R, DECK_R, (i + 1) / blocks)
        box((DECK_F1 - 0.4, r0 + 0.01, -0.03), (DECK_F1, r1 - 0.01, KERB_H), "hazard" if i % 2 == 0 else "decal_dark", kind="trim")
    with placed((0, 0, KERB_H)):
        railing((DECK_F1 - 0.2, -DECK_R, 0.0), (DECK_F1 - 0.2, DECK_R, 0.0), height=DECK_RAIL, post_gap=2.0, collide=False)
    cbox((DECK_F1 - 0.4, -DECK_R, 0.0), (DECK_F1, DECK_R, KERB_H + DECK_RAIL), "railing")
    # The lip beyond the railing: a sloped nose with warning stripes, and the field emitter bar.
    prism([V(DECK_F1, -DECK_R, SUBFLOOR), V(DECK_F1 + 1.0, -DECK_R, -0.5), V(DECK_F1 + 2.6, -DECK_R, -2.4), V(DECK_F1 + 2.6, -DECK_R, -DECK_SLAB), V(DECK_F1, -DECK_R, -DECK_SLAB)],
          (0, 2 * DECK_R, 0), "hull_secondary", kind="mass")
    cprism([V(DECK_F1, -DECK_R, 0.0), V(DECK_F1 + 1.0, -DECK_R, -0.5), V(DECK_F1 + 2.6, -DECK_R, -2.4), V(DECK_F1 + 2.6, -DECK_R, -DECK_SLAB), V(DECK_F1, -DECK_R, -DECK_SLAB)],
           (0, 2 * DECK_R, 0), "exterior")
    slope = Vector((1.9, 0.0, 1.6)).normalized()
    with placed((DECK_F1 + 2.55, -DECK_R, -2.34), forward=(0, 1, 0), up=slope):
        stripes(2 * DECK_R, 2.3, thick=0.04, pitch=2.0, sink=0.05)
    box((DECK_F1 + 0.05, -DECK_R, -0.34), (DECK_F1 + 0.55, DECK_R, -0.04), "metal_dark", kind="trim")
    box((DECK_F1 + 0.15, -DECK_R + 0.2, -0.06), (DECK_F1 + 0.45, DECK_R - 0.2, -0.02), "field_glow", kind="raw")
    box((DECK_F1 + 2.6, -DECK_R, -DECK_SLAB), (DECK_F1 + 2.75, DECK_R, -2.6), "hull_primary", kind="raw")
    # Approach light bars reaching out ahead of the deck, one on each pad's centreline and one between.
    for r0 in (PADS[0][1], 0.0, PADS[1][1]):
        box((DECK_F1 + 2.4, r0 - 0.3, -3.4), (DECK_F1 + 19.0, r0 + 0.3, -2.8), "metal_dark", kind="mass")
        bar(V(DECK_F1 + 2.6, r0, -3.9), V(DECK_F1 + 11.0, r0, -3.1), 0.25, 0.25, "metal_dark", kind="raw")
        cbox((DECK_F1 + 2.4, r0 - 0.3, -3.4), (DECK_F1 + 19.0, r0 + 0.3, -2.8), "exterior")
        for k, f in enumerate((DECK_F1 + 7.0, DECK_F1 + 11.0, DECK_F1 + 15.0, DECK_F1 + 19.0)):
            half = 3.2 - k * 0.5
            box((f - 0.15, r0 - half, -3.0), (f + 0.15, r0 + half, -2.7), "metal_dark", kind="raw")
            for r in spread(r0 - half + 0.3, r0 + half - 0.3, 4):
                box((f - 0.22, r - 0.22, -2.72), (f + 0.22, r + 0.22, -2.55), "light_white" if r0 != 0.0 else "light_amber", kind="raw")


def hangar_door(f0, f1, top, rng):
    """A big roller door in the right-hand flank's deck wall (mirrored to the left)."""
    r = DECK_R
    slats = 10
    for k in range(slats):
        u0, u1 = lerp(0.0, top, k / slats), lerp(0.0, top, (k + 1) / slats)
        slot = "hazard" if k == 0 else ("hull_secondary" if k == 6 else "hull_primary")
        box((f0 + 0.05, r + 0.40, u0 + 0.02), (f1 - 0.05, r + 0.62, u1 - 0.02), slot, kind="plate")
        if k == 6:
            for i in range(6):
                a, b = lerp(f0, f1, (i + 0.15) / 6), lerp(f0, f1, (i + 0.85) / 6)
                box((a, r + 0.36, u0 + 0.14), (b, r + 0.42, u1 - 0.14), "window_lit" if rng.random() < 0.5 else "decal_dark", kind="raw")
    # Guide rails, jamb stripes, header with a lamp strip and beacons.
    for f in (f0, f1):
        box((f - 0.12, r + 0.25, 0.0), (f + 0.12, r + 0.62, top), "metal_dark", kind="trim")
    for origin_f in (f0, f1 + 0.6):
        with placed((origin_f, r - 0.07, 0.0), forward=(0, 0, 1), up=(0, -1, 0)):
            stripes(top, 0.6, thick=0.012, pitch=0.6)
    box((f0 - 0.8, r - 0.28, top), (f1 + 0.8, r + 0.6, top + 0.55), "hull_secondary", kind="hard")
    box((f0 + 0.5, r - 0.20, top - 0.06), (f1 - 0.5, r + 0.1, top), "light_white", kind="raw")
    for f in (f0 - 0.4, f1 + 0.4):
        cyl((f, r - 0.3, top + 0.28), (f, r - 0.52, top + 0.28), 0.16, "metal_dark", n=10, kind="raw")
        cyl((f, r - 0.52, top + 0.28), (f, r - 0.62, top + 0.28), 0.13, "light_amber", n=10, kind="raw")
    # Threshold stripes painted on the deck in front of the door.
    with placed((f0, r - 1.3, 0.0)):
        stripes(f1 - f0, 1.2, pitch=0.8)


def flank(rng):
    """The right-hand flank building (mirrored to the left)."""
    r0, r1, f0, f1, top = DECK_R, FLANK_R, DECK_F0, DECK_F1, FLANK_TOP
    box((f0, r0 + 0.62, -DECK_SLAB), (f1, r1, top), "armor_dark", kind="mass")
    cbox((f0, r0, -DECK_SLAB), (f1, r1, top), "wall")
    doors = ((56.0, 70.0), (80.0, 94.0))
    door_top = 7.6
    regions = [(f0, doors[0][0] - 0.6, 0.0), (doors[0][0] - 0.6, doors[0][1] + 0.6, door_top + 0.55), (doors[0][1] + 0.6, doors[1][0] - 0.6, 0.0),
               (doors[1][0] - 0.6, doors[1][1] + 0.6, door_top + 0.55), (doors[1][1] + 0.6, f1, 0.0)]
    for a, b, base in regions:
        box((a, r0, base), (b, r0 + 0.7, top), "armor_dark", kind="mass")
        if base == 0.0:
            clad([V(a, r0, 0.03), V(b, r0, 0.03), V(b, r0, 1.2), V(a, r0, 1.2)], (0, -1, 0), rng, slot="hull_secondary", alt=(), grid=(max(1, int((b - a) / 3.2)), 1),
                 height=0.07, gap=0.03, sink=0.03, kind="plate", vary=0.0)
            clad([V(a, r0, 1.2), V(b, r0, 1.2), V(b, r0, 8.3), V(a, r0, 8.3)], (0, -1, 0), rng, max_size=3.6, min_size=1.5, height=0.045, gap=0.03, sink=0.03,
                 kind="plate", alt=(("hull_secondary", 0.12),))
        clad([V(a, r0, 8.3), V(b, r0, 8.3), V(b, r0, 8.8), V(a, r0, 8.8)], (0, -1, 0), rng, slot="hull_accent", alt=(), grid=(max(1, int((b - a) / 4.0)), 1),
             height=0.06, gap=0.03, sink=0.03, kind="plate", vary=0.0)
        clad([V(a, r0, 8.8), V(b, r0, 8.8), V(b, r0, top), V(a, r0, top)], (0, -1, 0), rng, grid=(max(1, int((b - a) / 3.4)), 1), height=0.045, gap=0.03, sink=0.03,
             kind="plate", alt=(("hull_secondary", 0.15),))
    for a, b in doors:
        hangar_door(a, b, door_top, rng)
    # A personnel hatch between the two big doors, with a keypad and a lamp over it.
    hf = 75.0
    box((hf - 1.0, r0 - 0.16, 0.0), (hf + 1.0, r0 + 0.1, 2.75), "hull_secondary", kind="hard")
    box((hf - 0.72, r0 - 0.21, 0.04), (hf + 0.72, r0, 2.45), "hull_primary", kind="plate")
    box((hf - 0.4, r0 - 0.225, 1.45), (hf + 0.4, r0 - 0.2, 2.05), "decal_dark", kind="raw")
    box((hf - 0.72, r0 - 0.225, 0.95), (hf + 0.72, r0 - 0.2, 1.1), "hazard", kind="raw")
    box((hf + 1.15, r0 - 0.14, 1.2), (hf + 1.45, r0, 1.6), "metal_dark", kind="trim")
    box((hf + 1.2, r0 - 0.15, 1.42), (hf + 1.4, r0 - 0.135, 1.56), "screen", kind="raw")
    box((hf - 0.6, r0 - 0.3, 2.82), (hf + 0.6, r0, 2.95), "metal_dark", kind="trim")
    box((hf - 0.5, r0 - 0.28, 2.79), (hf + 0.5, r0 - 0.04, 2.825), "light_white", kind="raw")
    # A fuel point: a striped cabinet with couplings and a coiled hose.
    ff = 72.6
    box((ff - 0.7, r0 - 0.45, 0.0), (ff + 0.7, r0, 1.9), "hull_accent", kind="hard")
    with placed((ff - 0.7, r0 - 0.46, 1.5), forward=(1, 0, 0), up=(0, -1, 0)):
        stripes(1.4, 0.3, thick=0.006, pitch=0.25)
    for k in range(3):
        cyl((ff - 0.4 + k * 0.4, r0 - 0.45, 0.9), (ff - 0.4 + k * 0.4, r0 - 0.62, 0.9), 0.09, "metal_bare", n=8, kind="raw")
    revolve((ff, r0 - 0.5, 0.42), (0, 1, 0), [(0.0, 0.34), (0.16, 0.34), (0.16, 0.2), (0.0, 0.2)], "rubber", n=14, kind="raw", loop=True)
    cbox((ff - 0.7, r0 - 0.62, 0.0), (ff + 0.7, r0, 1.9), "prop")
    # Pipes along the wall under the orange band, on brackets, with drops beside the doors.
    for u, radius, slot in ((9.25, 0.13, "foil_gold"), (9.62, 0.09, "metal_bare"), (9.9, 0.09, "metal_bare")):
        pipe([V(f0 + 0.2, r0 - 0.3, u), V(f1 - 0.6, r0 - 0.3, u)], radius, slot, n=8, kind="raw")
    for f in spread(f0 + 2.0, f1 - 2.0, 9):
        box((f - 0.06, r0 - 0.48, 9.05), (f + 0.06, r0, 10.1), "metal_dark", kind="raw")
    for f in (doors[0][0] - 1.6, doors[1][1] + 1.6):
        pipe([V(f, r0 - 0.3, 9.25), V(f, r0 - 0.22, 9.0), V(f, r0 - 0.22, 0.3), V(f, r0 - 0.02, 0.2)], 0.07, "metal_bare", n=6, kind="raw")
    # Lamps on the wall between the doors.
    for f in (51.0, 73.0, 77.0, 99.0):
        box((f - 0.7, r0 - 0.22, 7.2), (f + 0.7, r0, 7.42), "metal_dark", kind="trim")
        box((f - 0.62, r0 - 0.2, 7.16), (f + 0.62, r0 - 0.04, 7.21), "light_white", kind="raw")

    # Outer wall (facing space), roof, and the things on the roof.
    clad([V(f0, r1, -DECK_SLAB), V(f1, r1, -DECK_SLAB), V(f1, r1, top), V(f0, r1, top)], (0, 1, 0), rng, max_size=7.5, min_size=3.0, height=0.10,
         alt=(("hull_secondary", 0.10),), vary=0.3)
    box((f0 + 3.0, r1, -3.2), (f1 - 3.0, r1 + 0.2, -2.4), "hull_accent", kind="raw")
    clad([V(f0, r0 + 0.7, top), V(f1, r0 + 0.7, top), V(f1, r1, top), V(f0, r1, top)], (0, 0, 1), rng, max_size=6.0, min_size=2.5, height=0.08,
         alt=(("hull_secondary", 0.2),), detail=hull_detail(0.0, 0.3))
    box((f0, r0, top), (f1, r0 + 0.5, top + 0.8), "hull_secondary", kind="mass")
    box((f0, r1 - 0.4, top), (f1, r1, top + 0.5), "hull_secondary", kind="mass")
    for f in (58.0, 75.0, 92.0):
        box((f - 0.25, r0 + 0.1, top + 0.8), (f + 0.25, r0 + 0.5, top + 1.9), "metal_dark", kind="trim")
        with placed((f, r0 + 0.1, top + 1.7), forward=(0, -1, 0)):
            floodlight(tilt=0.7, size=1.1)
        note_light("deck_flood", (f, r0 - 1.5, top + 1.2), (1.0, 0.96, 0.88), 600000, 85.0)
    for f, w, h in ((64.0, 5.0, 2.2), (83.0, 7.0, 1.6), (96.0, 4.0, 2.8)):
        box((f, r0 + 3.0, top), (f + w, r1 - 2.2, top + h), "hull_secondary", kind="mass")
        grille((f + 0.4, r0 + 2.9, top + 0.4), (f + w - 0.4, r0 + 3.0, top + h - 0.4), 2, pitch=0.3)
        box((f + 0.5, r0 + 3.6, top + h), (f + w - 0.5, r1 - 2.8, top + h + 0.25), "metal_dark", kind="raw")
    for f in (52.0, 71.0):
        cyl((f, r1 - 3.0, top), (f, r1 - 3.0, top + 3.2), 0.7, "metal_dark", n=10, kind="raw", radius1=0.55)
        revolve((f, r1 - 3.0, top + 3.2), (0, 0, 1), [(0.0, 0.8), (0.3, 0.8), (0.3, 0.45), (0.0, 0.45)], "hull_secondary", n=10, kind="raw", loop=True)
    # The prow at the front end.
    back = [V(f1, r0, -DECK_SLAB), V(f1, r1, -DECK_SLAB), V(f1, r1, top), V(f1, r0, top)]
    front = [V(f1 + 6.5, r0 + 2.8, -1.4), V(f1 + 6.5, r1 - 2.8, -1.4), V(f1 + 6.5, r1 - 2.8, 7.2), V(f1 + 6.5, r0 + 2.8, 7.2)]
    hexa(back + front, "hull_secondary", kind="mass")
    chexa(back + front, "exterior")
    centre = Vector((f1 + 3.0, (r0 + r1) / 2, 3.0))
    for i in range(4):
        j = (i + 1) % 4
        quad = [back[i].lerp(front[i], 0.06), back[j].lerp(front[j], 0.06), back[j].lerp(front[j], 0.94), back[i].lerp(front[i], 0.94)]
        mid = (quad[0] + quad[1] + quad[2] + quad[3]) / 4
        clad(quad, mid - centre, rng, slot="hull_primary" if i % 2 else "hull_accent", alt=(), grid=(2, 2) if i % 2 else (2, 1), height=0.10, gap=0.08)
    box((f1 + 6.5, r0 + 3.3, -0.9), (f1 + 6.75, r1 - 3.3, 6.7), "armor_dark", kind="raw")
    # The field frame's upright at the deck's front corner.
    box((f1, r0 - 0.05, 0.0), (f1 + 0.5, r0 + 0.45, top), "metal_dark", kind="trim")
    box((f1 + 0.1, r0 - 0.08, 0.3), (f1 + 0.4, r0 + 0.1, top - 0.3), "field_glow", kind="raw")


def wing_wall(rng):
    """The wall across the back of the deck between the hall and the right-hand flank (mirrored)."""
    r0, r1, f0, f1, top = WALL_R, FLANK_R, DECK_F0 - 2.5, DECK_F0, FACADE_TOP
    box((f0, r0, -DECK_SLAB), (f1, r1, top), "armor_dark", kind="mass")
    cbox((f0, r0, -DECK_SLAB), (f1, r1, top), "wall")
    a, b = r0, DECK_R
    cols = int((b - a) / 3.2)
    clad([V(f1, a, 0.03), V(f1, b, 0.03), V(f1, b, 1.2), V(f1, a, 1.2)], (1, 0, 0), rng, slot="hull_secondary", alt=(), grid=(cols, 1), height=0.07, gap=0.03, sink=0.03,
         kind="plate", vary=0.0)
    clad([V(f1, a, 1.2), V(f1, b, 1.2), V(f1, b, 4.9), V(f1, a, 4.9)], (1, 0, 0), rng, max_size=3.6, min_size=1.5, height=0.045, gap=0.03, sink=0.03, kind="plate",
         alt=(("hull_secondary", 0.1),))
    # A lit gallery window strip, the orange band and a cornice.
    box((f1 - 0.1, a + 1.0, 5.0), (f1 + 0.06, b - 1.0, 6.5), "hull_secondary", kind="hard")
    for k in range(8):
        w0, w1 = lerp(a + 1.2, b - 1.2, k / 8) + 0.1, lerp(a + 1.2, b - 1.2, (k + 1) / 8) - 0.1
        box((f1 + 0.02, w0, 5.2), (f1 + 0.09, w1, 6.3), "window_lit" if k not in (2, 5) else "decal_dark", kind="raw")
    clad([V(f1, a, 6.6), V(f1, b, 6.6), V(f1, b, 7.5), V(f1, a, 7.5)], (1, 0, 0), rng, grid=(cols, 1), height=0.045, gap=0.03, sink=0.03, kind="plate")
    clad([V(f1, a, 7.5), V(f1, b, 7.5), V(f1, b, 8.0), V(f1, a, 8.0)], (1, 0, 0), rng, slot="hull_accent", alt=(), grid=(cols // 2, 1), height=0.06, gap=0.03, sink=0.03,
         kind="plate", vary=0.0)
    clad([V(f1, a, 8.0), V(f1, b, 8.0), V(f1, b, top), V(f1, a, top)], (1, 0, 0), rng, grid=(cols, 1), height=0.045, gap=0.03, sink=0.03, kind="plate",
         alt=(("hull_secondary", 0.2),))
    box((f0 - 0.2, r0, top), (f1 + 0.25, r1, top + 0.35), "hull_secondary", kind="mass")
    # Back, top and underside (seen from space and from the hall's bay windows).
    clad([V(f0, r0, -DECK_SLAB), V(f0, r1, -DECK_SLAB), V(f0, r1, top), V(f0, r0, top)], (-1, 0, 0), rng, max_size=6.5, min_size=2.5, height=0.10,
         alt=(("hull_secondary", 0.15),), detail=hull_detail(0.15, 0.2))
    # Pipes and a cable tray along the foot of the wall, lamps over it.
    for u, radius, slot in ((4.55, 0.10, "metal_bare"), (4.25, 0.07, "foil_gold")):
        pipe([V(f1 + 0.22, a + 0.3, u), V(f1 + 0.22, b - 0.2, u)], radius, slot, n=8, kind="raw")
    for r in spread(a + 1.5, b - 1.5, 5):
        box((f1, r - 0.05, 4.1), (f1 + 0.36, r + 0.05, 4.7), "metal_dark", kind="raw")
    for r in (33.0, 43.0):
        box((f1, r - 0.7, 3.5), (f1 + 0.22, r + 0.7, 3.72), "metal_dark", kind="trim")
        box((f1 + 0.04, r - 0.62, 3.46), (f1 + 0.2, r + 0.62, 3.51), "light_white", kind="raw")
    note_light("apron_wall", (f1 + 1.0, 38.0, 3.3), (1.0, 0.95, 0.86), 60000, 22.0)


def field_frame(rng):
    """The frame round the deck's openings (right-hand half; mirrored): pylons on the flank roof,
    truss beams round the top, and the glowing emitter strips that hold the air in."""
    r, base, top = 54.0, FLANK_TOP, FRAME_TOP
    for f in (48.0, 75.0, 102.0):
        lower = [V(f - 1.3, r - 1.3, base), V(f + 1.3, r - 1.3, base), V(f + 1.3, r + 1.3, base), V(f - 1.3, r + 1.3, base)]
        upper = [V(f - 0.8, r - 0.8, top + 1.6), V(f + 0.8, r - 0.8, top + 1.6), V(f + 0.8, r + 0.8, top + 1.6), V(f - 0.8, r + 0.8, top + 1.6)]
        hexa(lower + upper, "hull_secondary", kind="mass")
        cbox((f - 1.3, r - 1.3, base), (f + 1.3, r + 1.3, top + 1.6), "exterior")
        for i in range(4):
            j = (i + 1) % 4
            mid = (lower[i] + lower[j]) / 2 - V(f, r, base)
            clad([lower[i], lower[j], upper[j], upper[i]], mid, rng, grid=(1, 4), height=0.08, gap=0.08, alt=(("hull_accent", 0.12),))
        bar(V(f, r - 1.36, base + 0.8), V(f, r - 0.92, top - 0.6), 0.5, 0.1, "field_glow", kind="raw", up=(0, -1, 0))
        box((f - 1.6, r - 1.6, base), (f + 1.6, r + 1.6, base + 0.5), "metal_dark", kind="mass")
        ball((f, r, top + 2.0), 0.35, "light_red", n=8, kind="raw")
    # Side beam along the deck's edge: two chords and a web of diagonals.
    for u, size in ((top, 0.7), (top + 2.2, 0.45)):
        box((48.0, r - size, u - size), (102.0, r + size, u + size), "hull_secondary", kind="mass")
    cbox((48.0, r - 0.7, top - 0.7), (102.0, r + 0.7, top + 2.6), "exterior")
    nodes = spread(48.0, 102.0, 12)
    for k in range(12):
        a, b = (top + 0.5, top + 1.9) if k % 2 == 0 else (top + 1.9, top + 0.5)
        bar(V(nodes[k], r, a), V(nodes[k + 1], r, b), 0.3, 0.3, "metal_dark", kind="raw")
    box((49.5, r - 0.82, top - 0.5), (100.5, r - 0.7, top + 0.1), "field_glow", kind="raw")
    for f in nodes[1:-1]:
        box((f - 0.35, r - 1.0, top - 0.75), (f + 0.35, r - 0.6, top + 0.3), "metal_dark", kind="raw")
    # Cross beams over the back and the front of the deck (half of each; the mirror makes the rest).
    for f, face in ((48.0, 1.0), (102.0, -1.0)):
        for u, size in ((top, 0.7), (top + 2.2, 0.45)):
            box((f - size, 0.0, u - size), (f + size, r, u + size), "hull_secondary", kind="mass")
        cbox((f - 0.7, 0.0, top - 0.7), (f + 0.7, r, top + 2.6), "exterior")
        cross = spread(0.0, r, 6)
        for k in range(6):
            a, b = (top + 0.5, top + 1.9) if k % 2 == 0 else (top + 1.9, top + 0.5)
            bar(V(f, cross[k], a), V(f, cross[k + 1], b), 0.3, 0.3, "metal_dark", kind="raw")
        box((f + face * 0.7, 0.0, top - 0.5), (f + face * 0.82, r - 1.5, top + 0.1), "field_glow", kind="raw")
        for rr in cross[1:-1]:
            box((f + face * 0.6, rr - 0.35, top - 0.75), (f + face * 1.0, rr + 0.35, top + 0.3), "metal_dark", kind="raw")
    box((102.0 - 0.3, 0.0, top - 0.84), (102.0 + 0.3, r - 1.5, top - 0.7), "field_glow", kind="raw")
    # A flood lamp under the front beam over each pad's nose, lighting the front of the deck.
    box((101.0, PADS[1][1] - 0.6, top - 1.1), (102.0, PADS[1][1] + 0.6, top - 0.7), "metal_dark", kind="raw")
    box((101.1, PADS[1][1] - 0.5, top - 1.14), (101.9, PADS[1][1] + 0.5, top - 1.1), "light_white", kind="raw")
    note_light("deck_flood_front", (100.5, PADS[1][1], top - 1.6), (1.0, 0.96, 0.88), 500000, 70.0)
    # Braces from the pylons to the beams.
    for f, df in ((48.0, 1.0), (75.0, 1.0), (75.0, -1.0), (102.0, -1.0)):
        bar(V(f + df * 0.9, r, top - 7.0), V(f + df * 7.0, r, top - 0.6), 0.4, 0.4, "hull_secondary", kind="raw")
    for f in (48.0, 102.0):
        bar(V(f, r - 0.9, top - 7.0), V(f, r - 7.0, top - 0.6), 0.4, 0.4, "hull_secondary", kind="raw")


def underside(rng):
    for f in spread(50.0, 100.0, 7):
        box((f - 0.6, -FLANK_R + 1.0, -DECK_SLAB - 1.6), (f + 0.6, FLANK_R - 1.0, -DECK_SLAB), "hull_secondary", kind="mass")
    clad([V(DECK_F0 - 2.5, -FLANK_R, -DECK_SLAB), V(DECK_F1, -FLANK_R, -DECK_SLAB), V(DECK_F1, FLANK_R, -DECK_SLAB), V(DECK_F0 - 2.5, FLANK_R, -DECK_SLAB)],
         (0, 0, -1), rng, max_size=9.0, min_size=4.0, height=0.10, alt=(("hull_secondary", 0.25),), detail=hull_detail(0.0, 0.22))
    with mirrored(True):
        box((DECK_F0 - 2.0, 28.8, -DECK_SLAB - 2.8), (DECK_F1 + 1.0, 31.2, -DECK_SLAB), "hull_secondary", kind="mass")
        for (start, end, radius) in ((V(88.0, 30.0, -6.6), V(15.0, 9.5, -31.0), 1.25), (V(62.0, 30.0, -6.6), V(17.0, 12.0, -19.0), 0.8)):
            cyl(start, end, radius, "hull_primary", n=10, kind="raw")
            axis = (end - start).normalized()
            for t in (0.03, 0.5, 0.97):
                p = start.lerp(end, t)
                revolve(p - axis * 0.5, axis, [(0.0, radius + 0.25), (1.0, radius + 0.25), (1.0, radius - 0.05), (0.0, radius - 0.05)],
                        "hull_accent" if t == 0.5 else "hull_secondary", n=10, kind="raw", loop=True)
            e1, e2 = perpendiculars(axis)
            ring = [e1 * radius + e2 * radius, e1 * radius - e2 * radius, -e1 * radius - e2 * radius, -e1 * radius + e2 * radius]
            chexa([start + o for o in ring] + [end + o for o in ring], "exterior")
        box((84.0, 27.5, -8.6), (92.0, 32.5, -DECK_SLAB - 2.6), "hull_secondary", kind="mass")
        # Tanks slung under the deck.
        for f in (70.0, 77.0):
            revolve((f, 7.0, -7.0), (0, 1, 0), [(0.0, 0.0), (0.8, 1.6), (2.0, 2.2), (14.0, 2.2), (15.2, 1.6), (16.0, 0.0)], "hull_primary", n=12, kind="raw")
            for rr in (10.0, 15.0, 20.0):
                revolve((f, rr, -7.0), (0, 1, 0), [(0.0, 2.3), (0.5, 2.3), (0.5, 2.1), (0.0, 2.1)], "foil_gold" if rr == 15.0 else "metal_dark", n=12, kind="raw", loop=True)
                box((f - 0.2, rr, -6.0), (f + 0.2, rr + 0.5, -DECK_SLAB), "metal_dark", kind="raw")
    cyl(V(52.0, 19.9, -18.8), V(52.0, -19.9, -18.8), 0.5, "hull_secondary", n=8, kind="raw")


def cargo_box(lo, hi, slot, long_axis=1):
    """A deck cargo container between two corners, ribbed along its long sides."""
    a = [min(lo[i], hi[i]) for i in range(3)]
    b = [max(lo[i], hi[i]) for i in range(3)]
    box(a, b, slot, kind="hard")
    short = 1 - long_axis
    count = max(2, int((b[long_axis] - a[long_axis]) / 0.6))
    for i in range(count):
        t0, t1 = (i + 0.2) / count, (i + 0.8) / count
        c, d = list(a), list(b)
        c[long_axis], d[long_axis] = lerp(a[long_axis], b[long_axis], t0), lerp(a[long_axis], b[long_axis], t1)
        c[short] -= 0.035
        d[short] += 0.035
        c[2] += 0.18
        d[2] -= 0.18
        box(c, d, slot, kind="raw")
    for end in (a[long_axis], b[long_axis]):
        c, d = [a[0] - 0.04, a[1] - 0.04, a[2]], [b[0] + 0.04, b[1] + 0.04, b[2] + 0.04]
        c[long_axis], d[long_axis] = end - 0.07, end + 0.07
        box(c, d, "metal_dark", kind="trim")
    c, d = list(a), list(b)
    c[long_axis] = d[long_axis] = b[long_axis]
    for k in (0.3, 0.7):
        p = lerp(a[short], b[short], k)
        e, g = [0, 0, a[2] + 0.2], [0, 0, b[2] - 0.2]
        e[long_axis], g[long_axis] = b[long_axis] + 0.07, b[long_axis] + 0.11
        e[short], g[short] = p - 0.03, p + 0.03
        box(e, g, "metal_bare", kind="raw")
    cbox(a, b, "prop")


def tug():
    """A little deck tractor: local F forward, origin under its middle."""
    for f in (-0.75, 0.75):
        for r in (-0.62, 0.62):
            cyl((f, r - 0.11, 0.3), (f, r + 0.11, 0.3), 0.3, "rubber", n=14, kind="round")
            cyl((f, r - 0.12, 0.3), (f, r + 0.12, 0.3), 0.14, "metal_bare", n=8, kind="raw")
    box((-1.25, -0.5, 0.26), (1.3, 0.5, 0.66), "hazard", kind="hard")
    box((0.35, -0.5, 0.66), (1.3, 0.5, 0.98), "hazard", kind="hard")
    grille((1.3, -0.4, 0.45), (1.33, 0.4, 0.9), 2, pitch=0.07)
    box((-1.25, -0.72, 0.5), (1.3, -0.5, 0.56), "metal_dark", kind="trim")
    box((-1.25, 0.5, 0.5), (1.3, 0.72, 0.56), "metal_dark", kind="trim")
    box((-0.9, -0.3, 0.66), (-0.35, 0.3, 0.76), "seat_fabric", kind="soft")
    box((-1.05, -0.3, 0.7), (-0.9, 0.3, 1.25), "seat_fabric", kind="soft")
    pipe([V(0.3, 0.0, 0.9), V(0.0, 0.0, 1.12)], 0.025, "metal_dark", n=6)
    revolve((0.0, 0.0, 1.12), (-0.8, 0, 0.6), [(0.0, 0.19), (0.03, 0.19), (0.03, 0.155), (0.0, 0.155)], "rubber", n=12, kind="raw", loop=True)
    pipe([V(-1.2, -0.45, 0.66), V(-1.2, -0.45, 1.9), V(-1.2, 0.45, 1.9), V(-1.2, 0.45, 0.66)], 0.035, "metal_dark", n=6)
    cyl((-1.2, 0.0, 1.93), (-1.2, 0.0, 2.05), 0.07, "light_amber", n=8, kind="raw")
    box((1.33, -0.42, 0.3), (1.4, 0.42, 0.42), "metal_dark", kind="trim")
    for r in (-0.36, 0.36):
        box((1.31, r - 0.08, 0.72), (1.34, r + 0.08, 0.84), "light_white", kind="raw")
    box((-1.5, -0.06, 0.34), (-1.25, 0.06, 0.4), "metal_dark", kind="raw")
    cbox((-1.3, -0.72, 0.0), (1.4, 0.72, 1.0), "prop")
    cbox((-1.25, -0.5, 0.0), (-0.85, 0.5, 2.0), "prop")


def trailer(rng):
    """A flatbed cargo trolley: local F forward, origin under its middle."""
    for f in (-1.0, 1.0):
        for r in (-0.6, 0.6):
            cyl((f, r - 0.08, 0.2), (f, r + 0.08, 0.2), 0.2, "rubber", n=12, kind="round")
    box((-1.5, -0.75, 0.36), (1.5, 0.75, 0.46), "metal_dark", kind="hard")
    box((1.5, -0.05, 0.36), (2.1, 0.05, 0.42), "metal_dark", kind="raw")
    for f in (-1.47, 1.47):
        pipe([V(f, -0.72, 0.46), V(f, -0.72, 1.05), V(f, 0.72, 1.05), V(f, 0.72, 0.46)], 0.025, "hazard", n=6)
    crate((-1.3, -0.6, 0.46), (-0.2, 0.55, 1.2), "cargo_teal", collide=False)
    crate((0.0, -0.62, 0.46), (1.25, 0.1, 1.0), "hull_accent", collide=False)
    crate((0.15, -0.5, 1.0), (0.95, 0.0, 1.45), "hull_secondary", collide=False)
    drum((0.9, 0.42, 0.46), 0.24, 0.72, "cargo_rust", collide=False)
    cbox((-1.5, -0.75, 0.0), (1.5, 0.75, 1.45), "prop")


def bowser():
    """A fuel bowser: a tank on a four-wheeled cart. Local F along the tank, origin under its middle."""
    for f in (-1.2, 1.2):
        for r in (-0.7, 0.7):
            cyl((f, r - 0.1, 0.26), (f, r + 0.1, 0.26), 0.26, "rubber", n=14, kind="round")
    box((-1.8, -0.62, 0.3), (1.8, 0.62, 0.5), "metal_dark", kind="hard")
    revolve((-1.7, 0.0, 1.22), (1, 0, 0), [(0.0, 0.0), (0.12, 0.5), (0.3, 0.72), (2.8, 0.72), (2.98, 0.5), (3.1, 0.0)], "hull_primary", n=16, kind="round")
    for f in (-1.0, -0.15, 0.7):
        revolve((f, 0.0, 1.22), (1, 0, 0), [(0.0, 0.745), (0.14, 0.745), (0.14, 0.7), (0.0, 0.7)], "hull_accent" if f == -0.15 else "metal_dark", n=16, kind="raw", loop=True)
        box((f, -0.5, 0.5), (f + 0.14, 0.5, 0.75), "metal_dark", kind="raw")
    box((1.45, -0.55, 0.5), (1.8, 0.55, 1.5), "hull_secondary", kind="hard")
    box((1.8, -0.4, 0.9), (1.815, 0.0, 1.3), "screen", kind="raw")
    revolve((1.82, 0.28, 1.05), (1, 0, 0), [(0.0, 0.3), (0.2, 0.3), (0.2, 0.14), (0.0, 0.14)], "rubber", n=14, kind="raw", loop=True)
    cyl((0.2, 0.0, 1.94), (0.2, 0.0, 2.04), 0.16, "metal_bare", n=10, kind="raw")
    with placed((-1.0, -0.73, 0.9), forward=(1, 0, 0), up=(0, -1, 0)):
        stripes(1.6, 0.25, thick=0.004, pitch=0.25, sink=0.0)
    box((-2.4, -0.05, 0.36), (-1.8, 0.05, 0.42), "metal_dark", kind="raw")
    cbox((-1.8, -0.75, 0.0), (2.05, 0.75, 2.0), "prop")


def tool_chest(width=1.2):
    """A roll-about tool chest against a wall: local F along it from 0, it faces local +R."""
    box((0.0, 0.0, 0.1), (width, 0.6, 1.0), "hull_accent", kind="hard")
    for k in range(4):
        u = 0.18 + k * 0.2
        box((0.04, 0.6, u), (width - 0.04, 0.615, u + 0.17), "hull_accent", kind="trim")
        box((width * 0.3, 0.615, u + 0.07), (width * 0.7, 0.635, u + 0.1), "metal_bare", kind="raw")
    box((-0.02, -0.02, 1.0), (width + 0.02, 0.62, 1.04), "metal_dark", kind="trim")
    for f in (0.1, width - 0.1):
        cyl((f, 0.3, 0.0), (f, 0.3, 0.1), 0.05, "rubber", n=6, kind="raw")
    cbox((0.0, 0.0, 0.0), (width, 0.62, 1.04), "prop")


def podium():
    """The dock master's stand on the apron: a console under a little canopy. It faces local +F
    (toward the pads); the dock master stands behind it."""
    box((-0.1, -0.9, 0.0), (0.5, 0.9, 0.95), "hull_secondary", kind="hard")
    hexa([V(-0.18, -0.95, 0.95), V(0.55, -0.95, 0.95), V(0.55, 0.95, 0.95), V(-0.18, 0.95, 0.95),
          V(-0.18, -0.95, 1.06), V(0.55, -0.95, 1.30), V(0.55, 0.95, 1.30), V(-0.18, 0.95, 1.06)], "metal_dark", kind="hard")
    slope = Vector((-0.24, 0.0, 0.73)).normalized()
    with placed((0.18, 0.0, 1.185), forward=(0, 1, 0), up=slope):
        for f0, f1, slot in ((-0.85, -0.3, "screen"), (-0.22, 0.28, "screen"), (0.36, 0.85, "decal_dark")):
            box((f0, -0.26, 0.0), (f1, 0.26, 0.012), slot, kind="raw")
        for k in range(5):
            box((0.4 + k * 0.09, -0.2, 0.012), (0.46 + k * 0.09, -0.12, 0.022), ("light_green", "light_amber", "light_red", "light_white", "light_green")[k], kind="raw")
    with placed((0.5, -0.9, 0.3), forward=(0, 1, 0), up=(1, 0, 0)):
        stripes(1.8, 0.3, thick=0.006, pitch=0.3, sink=0.0)
    for r in (-1.1, 1.1):
        box((-0.6, r - 0.05, 0.0), (-0.5, r + 0.05, 2.75), "metal_dark", kind="trim")
        box((-0.7, r - 0.14, 0.0), (-0.4, r + 0.14, 0.04), "metal_dark", kind="raw")
    hexa([V(-1.0, -1.3, 2.72), V(0.9, -1.3, 2.86), V(0.9, 1.3, 2.86), V(-1.0, 1.3, 2.72),
          V(-1.0, -1.3, 2.80), V(0.9, -1.3, 2.94), V(0.9, 1.3, 2.94), V(-1.0, 1.3, 2.80)], "hull_primary", kind="hard")
    box((-0.4, -0.8, 2.70), (0.3, 0.8, 2.74), "light_white", kind="raw")
    cyl((-0.55, 0.0, 2.8), (-0.55, 0.0, 3.6), 0.04, "metal_dark", n=6, kind="raw")
    cyl((-0.55, 0.0, 3.6), (-0.55, 0.0, 3.74), 0.08, "light_amber", n=8, kind="raw")
    cbox((-0.18, -0.95, 0.0), (0.55, 0.95, 1.3), "prop")
    for r in (-1.1, 1.1):
        cbox((-0.62, r - 0.07, 0.0), (-0.48, r + 0.07, 2.75), "prop")


def apron(rng):
    """Everything standing on the strip of deck between the hall and the pads."""
    # Walkways from the two doors to the pads, with bollard lamps, and the safety line.
    for side in (-1, 1):
        r = side * DOOR_R
        for dr in (-1.7, 1.7):
            paint((DECK_F0 + 0.5, r + dr), (60.4, r + dr), 0.12)
        for f in spread(49.0, 59.0, 5):
            prism([V(f + 0.5, r, -0.01), V(f, r - 0.6, -0.01), V(f + 0.18, r - 0.6, -0.01), V(f + 0.68, r, -0.01), V(f + 0.18, r + 0.6, -0.01), V(f, r + 0.6, -0.01)],
                  (0, 0, 0.013), "pad_paint", kind="raw")
        for f in (50.0, 55.0, 60.0):
            for dr in (-2.0, 2.0):
                bollard_light((f, r + dr, 0.0))
    for a, b in ((-DECK_R, -DOOR_R - 1.8), (-DOOR_R + 1.8, DOOR_R - 1.8), (DOOR_R + 1.8, DECK_R)):
        with placed((60.5, a, 0.0), forward=(0, 1, 0)):
            stripes(b - a, 0.4, pitch=0.5)
    for a in (-40.5, -27.0, -11.0, 5.0, 21.5, 34.0):
        with placed((61.6, a, 0.0), forward=(0, 1, 0)):
            barrier(2.0)
            with placed((2.3, 0, 0)):
                barrier(2.0)
            with placed((4.6, 0, 0)):
                barrier(2.0)

    # The dock master's podium between the walkways.
    with placed((57.0, 0.0, 0.0)):
        podium()
    note_spot("worker", (56.25, 0.0, 0.0), (1, 0, 0), "stand", "the deck marshal, behind the podium on the apron, watching both pads")
    note_light("apron_podium", (57.0, 0.0, 2.6), (1.0, 0.95, 0.85), 30000, 14.0)

    # Benches and planters against the hall's front wall, between the doors.
    for r in (-4.2, 6.8):
        with placed((DECK_F0 + 0.75, r, 0.0), forward=(0, -1, 0)):
            bench(2.6)
    planter((DECK_F0 + 0.35, -1.2, 0.0), (DECK_F0 + 1.05, 1.2, 0.55), rng, plants=3, tall=1.1)
    for r in (-13.6, 13.6):
        planter((DECK_F0 + 0.35, r - 0.9, 0.0), (DECK_F0 + 1.05, r + 0.9, 0.55), rng, plants=2, tall=1.3)

    # Right side: cargo. Containers against the wing wall, pallets of crates, drums, a tug with a trolley.
    cargo_box((DECK_F0 + 0.5, 29.5, 0.0), (DECK_F0 + 2.9, 35.5, 2.6), "hull_accent")
    cargo_box((DECK_F0 + 0.5, 36.0, 0.0), (DECK_F0 + 2.9, 42.0, 2.6), "cargo_teal")
    cargo_box((DECK_F0 + 0.6, 32.5, 2.6), (DECK_F0 + 2.8, 38.5, 5.0), "hull_primary")
    cargo_box((DECK_F0 + 0.6, 45.6, 0.0), (DECK_F0 + 6.6, 48.0, 2.6), "cargo_rust", long_axis=0)
    crate_stack((DECK_F0 + 4.2, 30.0, 0.0), rng, cols=2, rows=2, levels=2)
    crate_stack((DECK_F0 + 4.6, 37.2, 0.0), rng, cols=2, rows=1, levels=3, size=(1.1, 1.3, 0.8))
    crate_stack((DECK_F0 + 8.0, 43.5, 0.0), rng, cols=3, rows=2, levels=2, size=(1.0, 1.0, 1.0))
    for f, r, slot in ((53.2, 34.2, "hull_accent"), (53.9, 34.5, "hull_accent"), (53.5, 35.1, "cargo_teal"), (51.0, 41.8, "cargo_rust"), (51.7, 42.1, "cargo_rust")):
        drum((f, r, 0.0), slot=slot)
    with placed((57.5, 31.0, 0.0), forward=(0.25, -1, 0)):
        tug()
        with placed((-3.4, 0.0, 0.0)):
            trailer(rng)
    note_spot("worker", (52.0, 28.6, 0.0), (0.2, 1, 0), "stand", "checking the cargo stacked against the wing wall")

    # Left side: servicing. A work bench and tool chests against the wing wall, a fuel bowser, parts.
    with on_wall((DECK_F0 + 0.12, -36.0, 0.0), (1, 0, 0)):
        box((-1.6, 0.0, 0.86), (1.6, 0.8, 0.94), "metal_bare", kind="hard")
        for f in (-1.5, 1.5):
            box((f - 0.05, 0.05, 0.0), (f + 0.05, 0.75, 0.86), "metal_dark", kind="trim")
        box((-1.5, 0.1, 0.2), (1.5, 0.7, 0.24), "metal_dark", kind="trim")
        box((-1.6, 0.0, 0.94), (1.6, 0.06, 2.0), "metal_dark", kind="trim")
        for k in range(7):
            box((-1.4 + k * 0.42, 0.06, 1.25 + (k % 3) * 0.12), (-1.3 + k * 0.42, 0.09, 1.75), "metal_bare", kind="raw")
        box((0.5, 0.2, 0.94), (1.1, 0.6, 1.2), "hull_secondary", kind="trim")
        box((-1.2, 0.15, 0.94), (-0.5, 0.55, 1.06), "hazard", kind="trim")
        cyl((-0.1, 0.4, 0.94), (-0.1, 0.4, 1.3), 0.06, "metal_dark", n=8, kind="raw")
        box((-0.8, 0.02, 2.05), (0.8, 0.3, 2.12), "metal_dark", kind="trim")
        box((-0.7, 0.05, 2.02), (0.7, 0.27, 2.05), "light_white", kind="raw")
        cbox((-1.6, 0.0, 0.0), (1.6, 0.8, 0.94), "prop")
    with on_wall((DECK_F0 + 0.12, -39.6, 0.0), (1, 0, 0)):
        tool_chest(1.2)
    with on_wall((DECK_F0 + 0.12, -32.2, 0.0), (1, 0, 0)):
        tool_chest(0.9)
    note_spot("mechanic", (DECK_F0 + 1.75, -36.0, 0.0), (-1, 0, 0), "stand", "at the work bench against the wing wall")
    with placed((55.5, -37.0, 0.0), forward=(0.15, 1, 0)):
        bowser()
    note_spot("mechanic", (57.6, -34.4, 0.0), (-0.7, -0.7, 0), "stand", "by the fuel bowser")
    crate_stack((DECK_F0 + 0.6, -47.6, 0.0), rng, cols=2, rows=2, levels=2, size=(1.3, 1.1, 1.0), slots=("hull_secondary", "hull_primary", "cargo_teal"))
    cargo_box((DECK_F0 + 0.6, -30.5, 0.0), (DECK_F0 + 3.0, -24.5 - 2.0, 2.6), "hull_secondary")
    for f, r in ((52.8, -44.5), (53.5, -44.9), (53.3, -44.0)):
        drum((f, r, 0.0), slot="hull_primary")
    # A wheel chock stack and a jack near the pad.
    for k in range(3):
        prism([V(59.2, -27.0 + k * 0.5, 0.0), V(59.8, -27.0 + k * 0.5, 0.0), V(59.5, -27.0 + k * 0.5, 0.3)], (0, 0.4, 0), "hazard", kind="trim")
    cbox((59.2, -27.0, 0.0), (59.8, -25.6, 0.3), "prop")
    # Ground power units on both sides of the apron, cabled to the wall, and fire points.
    for f, r, turn in ((58.6, 44.0, (0, -1, 0)), (58.6, -45.5, (0, 1, 0))):
        with placed((f, r, 0.0), forward=turn):
            box((-0.7, -0.45, 0.12), (0.7, 0.45, 1.05), "hull_secondary", kind="hard")
            box((-0.72, -0.47, 0.5), (0.72, 0.47, 0.62), "hazard", kind="trim")
            grille((-0.5, -0.46, 0.7), (0.5, -0.45, 0.98), 2, pitch=0.05)
            box((0.2, 0.45, 0.72), (0.6, 0.465, 0.98), "screen", kind="raw")
            for ff in (-0.5, 0.5):
                for rr in (-0.36, 0.36):
                    cyl((ff, rr - 0.04, 0.1), (ff, rr + 0.04, 0.1), 0.1, "rubber", n=10, kind="raw")
            revolve((-0.3, 0.0, 1.05), (0, 0, 1), [(0.0, 0.28), (0.12, 0.28), (0.12, 0.16), (0.0, 0.16)], "rubber", n=12, kind="raw", loop=True)
            cyl((0.4, 0.0, 1.05), (0.4, 0.0, 1.5), 0.02, "metal_dark", n=5, kind="raw")
            cyl((0.4, 0.0, 1.5), (0.4, 0.0, 1.58), 0.05, "light_amber", n=8, kind="raw")
            cbox((-0.7, -0.45, 0.0), (0.7, 0.45, 1.05), "prop")
    for r in (-27.6, 27.6, -47.0, 44.4):
        with on_wall((DECK_F0 + 0.08, r, 0.0), (1, 0, 0)):
            box((-0.3, 0.0, 0.7), (0.3, 0.2, 1.7), "hull_accent", kind="hard")
            box((-0.24, 0.2, 0.78), (0.24, 0.21, 1.62), "glass", kind="raw")
            cyl((0.0, 0.1, 0.82), (0.0, 0.1, 1.5), 0.08, "light_red", n=8, kind="raw")
            box((-0.3, 0.0, 1.78), (0.3, 0.03, 1.95), "pad_paint", kind="raw")
            cbox((-0.3, 0.0, 0.0), (0.3, 0.2, 1.7), "prop")
    # Guards outside the two doors.
    note_spot("guard", (DECK_F0 + 1.3, DOOR_R + 3.2, 0.0), (1, 0, 0), "stand", "outside the right-hand door, facing the pads")


def build_deck(rng):
    with section("deck_floor"):
        deck_floor(rng)
    with section("deck_marks"):
        pad_markings()
    with section("deck_edge"):
        deck_edge(rng)
    with section("flanks"):
        with mirrored(True):
            flank(random.Random(21))
            wing_wall(random.Random(22))
        # Lettering and nav lamps are not mirrored.
        for side in (-1.0, 1.0):
            sign("HIGHPORT", (75.0, side * FLANK_R, 1.2), (0, side, 0), 0.9, "pad_paint", depth=0.24)
            box((DECK_F1 + 6.7, side * 54.0 - 1.0, 2.0), (DECK_F1 + 6.95, side * 54.0 + 1.0, 4.0), "light_green" if side > 0 else "light_red", kind="raw")
            LIGHTS.append({"kind": "nav_green_starboard" if side > 0 else "nav_red_port", "point": [DECK_F1 + 7.2, side * 54.0, 3.0],
                           "colour": [0.1, 1.0, 0.25] if side > 0 else [1.0, 0.1, 0.05], "lumens_suggested": 60000, "radius_m": 60.0})
            sign(f"PAD {1 if side < 0 else 2}", (DECK_F0, side * 38.5, 1.75), (1, 0, 0), 0.4, "pad_paint", depth=0.09)
            for k, door_f in enumerate((63.0, 87.0)):
                sign(f"{'A' if side < 0 else 'B'}{k + 1}", (door_f, side * (DECK_R + 0.4), 5.6), (0, -side, 0), 0.22, "pad_paint", depth=0.03)
    with section("frame"):
        with mirrored(True):
            field_frame(random.Random(23))
    with section("deck_under"):
        underside(rng)
    with section("apron"):
        apron(rng)
    return {}
