"""The Anchorage's landing deck: an L-shaped slab cantilevered out ahead of the concourse with
the big pad (64 m) on its right-hand part and the small pad (36 m) on its left, the apron between
the pads and the concourse's front wall, the kerbs and rails round its edges, the flood masts at
its corners, the structure under it and everything standing on the apron."""

from anchorage_kit import *
from anchorage_plan import *
import station_deck as sdeck
import station_props as props

PAD_PLATE = 5.34
APRON_PLATE = 3.5


def in_pad(f, r, grow=0.0):
    for pad in PADS:
        half = pad["size"] / 2 + grow
        if abs(f - pad["centre"][0]) < half and abs(r - pad["centre"][1]) < half:
            return True
    return False


def deck_floor(rng):
    for name, (f0, f1, r0, r1) in (("deck_right", DECK_RIGHT), ("deck_left", DECK_LEFT)):
        floor_slab(name, f0, f1, r0, r1, depth=DECK_SLAB)
    for pad in PADS:
        cf, cr = pad["centre"]
        half = pad["size"] / 2
        plates(cf - half, cf + half, cr - half, cr + half, PAD_PLATE, alt=("floor_grate", 0.0), rng=rng)
    # The apron and the strips round the pads: smaller plates, with a grating drain along the pads' back edge.
    drain = (PAD_F0 - 1.5, PAD_F0)
    for (f0, f1, r0, r1) in (DECK_RIGHT, DECK_LEFT):
        plates(f0, drain[0], r0, r1, APRON_PLATE, alt=("iron_plate", 0.07), rng=rng)
        count = int(round((r1 - r0) / 3.0))
        for k in range(count):
            a, b = lerp(r0, r1, k / count), lerp(r0, r1, (k + 1) / count)
            box((drain[0] + FLOOR_GAP, a + FLOOR_GAP, -0.05), (drain[1] - FLOOR_GAP, b - FLOOR_GAP, 0.0), "floor_grate", kind="floor")
    (f0, f1, r0, r1), p1, p2 = DECK_RIGHT, PADS[0], PADS[1]
    c, h = p1["centre"], p1["size"] / 2
    plates(c[0] + h, f1, r0, r1, 5.0, rng=rng)                              # ahead of the big pad
    plates(PAD_F0, c[0] + h, c[1] + h, r1, 5.0, rng=rng)                    # to its right
    plates(PAD_F0, c[0] + h, r0, c[1] - h, 3.0, rng=rng)                    # to its left
    (f0, f1, r0, r1) = DECK_LEFT
    c, h = p2["centre"], p2["size"] / 2
    plates(c[0] + h, f1, r0, r1, 5.0, rng=rng)
    plates(PAD_F0, c[0] + h, r0, c[1] - h, 3.0, rng=rng)
    plates(PAD_F0, c[0] + h, c[1] + h, r1, 4.0, rng=rng)
    # The works deck.
    f0, f1, r0, r1 = WORKS
    floor_slab("works_deck", f0, f1, r0, r1, depth=1.2)
    # Where two slabs meet their rounded edges would leave a groove under the plates' joint: a strip closes it.
    for a, b in (((FACADE_F, DECK_LEFT[2]), (FACADE_F, DECK_RIGHT[3])), ((FACADE_F, DECK_LEFT[3]), (DECK_LEFT[1], DECK_LEFT[3])), ((BACK_F, RIGHT_R), (FACADE_F, RIGHT_R))):
        bar(V(a[0], a[1], -0.1622), V(b[0], b[1], -0.1622), 0.5, 0.3, "iron_dark", kind="raw")
    plates(f0, f1, r0, r1, 2.2, alt=("floor_grate", 0.12), rng=rng)


def pad_markings(pad, number):
    cf, cr = pad["centre"]
    size = pad["size"]
    half = size / 2
    big = size > 50.0
    edge = half - 0.3
    for a, b in (((-edge, -half), (-edge, half)), ((edge, -half), (edge, half)), ((-half, -edge), (half, -edge)), ((-half, edge), (half, edge))):
        paint((cf + a[0], cr + a[1]), (cf + b[0], cr + b[1]), 0.6)
    # Corner brackets in the Guild's orange, inside the border.
    arm, inset = size * 0.14, 1.6
    for sf in (-1, 1):
        for sr in (-1, 1):
            x, y = cf + sf * (half - inset), cr + sr * (half - inset)
            paint((x, y + sr * 0.5), (x, y - sr * arm), 1.0, "guild_orange")
            paint((x + sf * 0.5, y), (x - sf * arm, y), 1.0, "guild_orange")
    ring = size * 0.33
    paint_ring((cf, cr), ring, 0.6, "pad_paint", n=72 if big else 56)
    paint_ring((cf, cr), size * 0.15, 0.35, "hazard", n=40)
    floor_text(str(number), (cf + size * 0.20, cr), (-1, 0), size * 0.03, "pad_paint")
    floor_text(f"{size:.0f}M", (cf - size * 0.26, cr), (-1, 0), size * 0.011, "guild_orange")
    # A cross through the middle, broken at the inner ring.
    for a, b in ((size * 0.17, ring - 0.6),):
        for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            paint((cf + sx * a, cr + sy * a), (cf + sx * b, cr + sy * b), 0.3)
    # Centre line out to the front edge with an arrow head, and a stop bar for the nose.
    for k in range(5 if big else 3):
        f = cf + ring + 1.4 + k * 1.6
        paint((f, cr), (f + 0.9, cr), 0.3)
    prism([V(cf + half - 0.9, cr, -0.01), V(cf + half - 2.6, cr - 1.3, -0.01), V(cf + half - 2.6, cr + 1.3, -0.01)], (0, 0, 0.013), "pad_paint", kind="raw")
    paint((cf + size * 0.27, cr - 3.0), (cf + size * 0.27, cr + 3.0), 0.3, "hazard")
    # Where a courier's tail ramp comes down: a striped keep-clear box, and the pad's name for people walking out.
    with placed((cf - 12.6, cr - 2.2, 0.0)):
        stripes(4.1, 4.4, pitch=0.6)
    for a, b in (((-12.7, -2.3), (-8.4, -2.3)), ((-12.7, 2.3), (-8.4, 2.3)), ((-12.7, -2.3), (-12.7, 2.3)), ((-8.4, -2.3), (-8.4, 2.3))):
        paint((cf + a[0], cr + a[1]), (cf + b[0], cr + b[1]), 0.12)
    floor_text(f"PAD {number}", (cf - half + 1.4, cr), (1, 0), 0.26, "pad_paint")
    # Lights: blue studs round the edge, green at the corners, amber round the ring.
    count = int(round(size / 4.0))
    for k in range(count + 1):
        t = -half + k * size / count
        for f, r in ((cf + t, cr - half - 0.45), (cf + t, cr + half + 0.45), (cf - half - 0.45, cr + t), (cf + half + 0.45, cr + t)):
            stud(f, r, "light_green" if k in (0, count) else "light_blue")
    amber = 16 if big else 12
    for k in range(amber):
        a = 2 * math.pi * (k + 0.5) / amber
        stud(cf + (ring + 0.7) * math.cos(a), cr + (ring + 0.7) * math.sin(a), "light_amber", 0.09)
    # Tie-down points let into the deck where plates meet.
    cells = int(round(size / PAD_PLATE))
    pitch = size / cells
    for a in range(1, cells, 2):
        for b in range(1, cells, 2):
            f, r = cf - half + a * pitch, cr - half + b * pitch
            box((f - 0.14, r - 0.14, -0.02), (f + 0.14, r + 0.14, 0.002), "metal_dark", kind="raw")
            box((f - 0.012, r - 0.1, -0.02), (f + 0.012, r + 0.1, 0.006), "metal_bare", kind="raw")


def deck_edges(rng):
    """Kerbs with rails round every open edge, a field emitter bar outside them, plated skirts below."""
    rf0, rf1, rr0, rr1 = DECK_RIGHT
    lf0, lf1, lr0, lr1 = DECK_LEFT
    wf0, wf1, wr0, wr1 = WORKS
    i = 0.2
    runs = [
        ((rf1 - i, rr0 + i), (rf1 - i, rr1 - i), (1, 0)),            # the front, ahead of the big pad
        ((rf1 - i, rr1 - i), (rf0 + 0.4, rr1 - i), (0, 1)),          # the right side
        ((rf0 + i, rr1 - i), (rf0 + i, wr1 - i), (-1, 0)),           # behind the apron, right of the works deck
        ((lf1 - i, rr0 + i), (rf1 - i, rr0 + i), (0, -1)),           # the notch: along the big pad's left
        ((lf1 - i, lr0 + i), (lf1 - i, rr0 + i), (1, 0)),            # the notch: ahead of the small pad
        ((lf0 + 0.4, lr0 + i), (lf1 - i, lr0 + i), (0, -1)),         # the left side
        ((lf0 + i, LEFT_R + 0.3), (lf0 + i, lr0 + i), (-1, 0)),      # behind the apron, left of the concourse
        ((wf1 + i, wr1 - i), (wf0 + i, wr1 - i), (0, 1)),            # the works deck's outer edge
        ((wf0 + i, wr1 - i), (wf0 + i, wr0 + 0.25), (-1, 0)),        # its back end: the smelter overlook
        ((BACK_F + 0.2, wr0 + i), (wf0 + i, wr0 + i), (0, -1)),      # its inner edge behind the concourse, over the yard
    ]
    for p0, p1, out in runs:
        kerb_rail(V(p0[0], p0[1], 0.0), V(p1[0], p1[1], 0.0), kerb=KERB_H, height=RAIL_H, field=out)
    # Where a rail ends against the concourse's wall, a return closes the slot between the rail and the wall.
    for lo, hi in (((FACADE_F - 0.05, LEFT_R + 0.26, KERB_H + RAIL_H - 0.06), (lf0 + i, LEFT_R + 0.34, KERB_H + RAIL_H)),
                   ((BACK_F + 0.16, RIGHT_R - 0.05, KERB_H + RAIL_H - 0.06), (BACK_F + 0.24, wr0 + i, KERB_H + RAIL_H))):
        box(lo, hi, "guild_orange", kind="raw")
        box((lo[0], lo[1], KERB_H + 0.5), (hi[0], hi[1], KERB_H + 0.56), "iron_dark", kind="raw")
    # Skirts: the slab's open faces, plated, with the Guild's band and the station's name.
    d = DECK_SLAB
    faces = [((rf1, rr0), (rf1, rr1), (1, 0)), ((rf0, rr1), (rf1, rr1), (0, 1)), ((lf1, rr0), (rf1, rr0), (0, -1)), ((lf1, lr0), (lf1, rr0), (1, 0)),
             ((lf0, lr0), (lf1, lr0), (0, -1)), ((lf0, lr0), (lf0, BODY_R0), (-1, 0)), ((rf0, BODY_R1), (rf0, rr1), (-1, 0))]
    for a, b, out in faces:
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        plate_face([V(a[0], a[1], -d), V(b[0], b[1], -d), V(b[0], b[1], -0.35), V(a[0], a[1], -0.35)], (out[0], out[1], 0), rng,
                   grid=(max(1, int(length / 6.0)), 1), height=0.10, gap=0.08, alt=(("iron_dark", 0.2), ("rust", 0.08)))
        o = Vector((out[0], out[1], 0.0)) * 0.16
        bar(V(a[0], a[1], -1.4) + o, V(b[0], b[1], -1.4) + o, 0.12, 0.9, "guild_orange", kind="raw")
    sign("THE ANCHORAGE", (rf1 + 0.14, (rr0 + rr1) / 2, -4.4), (1, 0, 0), 0.34, "pad_paint", depth=0.12)
    sign("RINGERS GUILD", ((rf0 + rf1) / 2 + 10.0, rr1 + 0.14, -4.3), (0, 1, 0), 0.32, "pad_paint", depth=0.12)
    sign("PAD 2", (lf1 + 0.14, (lr0 + rr0) / 2, -4.2), (1, 0, 0), 0.30, "pad_paint", depth=0.12)
    # Approach light bars reaching out ahead of each pad, on its centre line.
    for pad, front in ((PADS[0], rf1), (PADS[1], lf1)):
        r0 = pad["centre"][1]
        reach = 20.0 if pad["size"] > 50 else 13.0
        box((front, r0 - 0.4, -3.6), (front + reach, r0 + 0.4, -2.8), "iron_dark", kind="mass")
        bar(V(front + 0.2, r0, -4.8), V(front + reach * 0.6, r0, -3.2), 0.3, 0.3, "iron_dark", kind="raw")
        cbox((front, r0 - 0.4, -3.6), (front + reach, r0 + 0.4, -2.8), "exterior")
        for k in range(4 if pad["size"] > 50 else 3):
            f = front + 5.0 + k * (reach - 5.0) / (3 if pad["size"] > 50 else 2)
            half = 3.6 - k * 0.6
            box((f - 0.15, r0 - half, -3.0), (f + 0.15, r0 + half, -2.7), "iron_dark", kind="raw")
            for r in spread(r0 - half + 0.3, r0 + half - 0.3, 4):
                box((f - 0.22, r - 0.22, -2.72), (f + 0.22, r + 0.22, -2.55), "light_amber", kind="raw")
    # Nav lamps on the front corners.
    for (f, r, slot, kind_name, colour) in ((rf1 + 0.3, rr1 - 1.0, "light_green", "nav_green_starboard", [0.1, 1.0, 0.25]),
                                            (lf1 + 0.3, lr0 + 1.0, "light_red", "nav_red_port", [1.0, 0.1, 0.05])):
        box((f, r - 0.8, -3.0), (f + 0.3, r + 0.8, -1.4), slot, kind="raw")
        kit.LIGHTS.append({"kind": kind_name, "point": [round(f + 0.8, 2), r, -2.2], "colour": colour, "lumens_suggested": 60000, "radius_m": 60.0})


def underside(rng):
    rf0, rf1, rr0, rr1 = DECK_RIGHT
    lf0, lf1, lr0, lr1 = DECK_LEFT
    d = DECK_SLAB
    plate_face([V(rf0, rr0, -d), V(rf1, rr0, -d), V(rf1, rr1, -d), V(rf0, rr1, -d)], (0, 0, -1), rng, max_size=11.0, min_size=5.0, height=0.12)
    plate_face([V(lf0, lr0, -d), V(lf1, lr0, -d), V(lf1, lr1, -d), V(lf0, lr1, -d)], (0, 0, -1), rng, max_size=11.0, min_size=5.0, height=0.12)
    # Deep girders across and along, the big cantilever struts back to the body's keel, tanks slung between.
    for f in spread(34.0, 110.0, 6):
        box((f - 0.7, rr0 + 1.0, -d - 2.2), (f + 0.7, rr1 - 1.0, -d), "iron_plate", kind="mass")
    for f in spread(34.0, 82.0, 4):
        box((f - 0.7, lr0 + 1.0, -d - 2.2), (f + 0.7, lr1 - 0.5, -d), "iron_plate", kind="mass")
    for r, f1 in ((-58.0, lf1), (-34.0, lf1), (-10.0, rf1), (16.0, rf1), (42.0, rf1)):
        box((FACADE_F - 1.0, r - 1.1, -d - 4.0), (f1 - 2.0, r + 1.1, -d - 2.0), "iron_dark", kind="mass")
        start, end = V(f1 - 14.0, r, -d - 3.6), V(FACADE_F + 0.5, max(BODY_R0 + 2.0, min(BODY_R1 - 2.0, r)), BODY_U0 + 3.0)
        cyl(start, end, 1.3, "iron_plate", n=10, kind="raw")
        axis = (end - start).normalized()
        for t in (0.03, 0.5, 0.97):
            flange(start.lerp(end, t), axis, 1.3, "guild_orange" if t == 0.5 else "iron_dark", thick=0.8, lip=0.28, n=10)
        e1, e2 = perpendiculars(axis)
        ring = [e1 * 1.3 + e2 * 1.3, e1 * 1.3 - e2 * 1.3, -e1 * 1.3 - e2 * 1.3, -e1 * 1.3 + e2 * 1.3]
        chexa([start + o for o in ring] + [end + o for o in ring], "exterior")
    for f, r0, r1, slot in ((52.0, -6.0, 12.0, "iron_plate"), (60.0, -6.0, 12.0, "pipe_green"), (52.0, 20.0, 38.0, "rust"), (44.0, -54.0, -38.0, "iron_plate")):
        bullet_tank(V(f, r0, -d - 5.2), V(f, r1, -d - 5.2), 2.6, slot=slot, bands=3, n=14)
        for r in (r0 + 3.0, r1 - 3.0):
            box((f - 0.25, r - 0.3, -d - 3.0), (f + 0.25, r + 0.3, -d - 2.0), "iron_dark", kind="raw")
    pipe_run([V(FACADE_F + 2.0, 30.0, -d - 2.6), V(108.0, 30.0, -d - 2.6)], 0.5, "guild_orange", n=8, flanges=10.0)
    pipe_run([V(FACADE_F + 2.0, 31.4, -d - 2.5), V(108.0, 31.4, -d - 2.5)], 0.32, "pipe_green", n=8, flanges=10.0)


def masts(rng):
    rf0, rf1, rr0, rr1 = DECK_RIGHT
    lf0, lf1, lr0, lr1 = DECK_LEFT
    c1, c2 = PADS[0]["centre"], PADS[1]["centre"]
    spots = [((rf1 - 1.6, rr1 - 1.6), [c1]), ((rf1 - 1.6, rr0 + 1.6), [c1, (c2[0] + 10.0, c2[1])]), ((lf1 - 1.6, lr0 + 1.6), [c2]),
             ((lf0 + 2.0, lr0 + 1.6), [c2, (36.0, -40.0)]), ((rf0 + 2.0, rr1 - 1.6), [c1, (36.0, 36.0)])]
    for (f, r), targets in spots:
        base = V(f, r, 0.0)
        aims = [(V(t[0], t[1], 0.0) - V(f, r, 24.0)) for t in targets]
        flood_mast(base, 24.0, aims, note="deck_flood", lumens=600000, radius=85.0, bays=9)


def guard_booth():
    """A sentry box: local F is the way its window looks; origin at the middle of its floor."""
    box((-0.9, -0.9, 0.0), (0.9, 0.9, 0.12), "iron_dark", kind="hard")
    for f, r in ((-0.85, -0.85), (-0.85, 0.85), (0.85, -0.85), (0.85, 0.85)):
        box((f - 0.06, r - 0.06, 0.12), (f + 0.06, r + 0.06, 2.5), "iron_dark", kind="trim")
    box((-0.9, -0.9, 0.12), (-0.82, 0.9, 2.5), "iron_plate", kind="hard")
    for r in (-0.9, 0.82):
        box((-0.9, r, 0.12), (0.9, r + 0.08, 1.05), "iron_plate", kind="hard")
        box((-0.82, r + 0.03, 1.05), (0.82, r + 0.05, 2.3), "glass", kind="raw")
    box((0.82, -0.9, 0.12), (0.9, 0.9, 1.05), "guild_orange", kind="hard")
    box((0.84, -0.84, 1.05), (0.86, 0.84, 2.3), "glass", kind="raw")
    box((-1.05, -1.05, 2.5), (1.25, 1.05, 2.62), "guild_orange", kind="hard")
    box((0.3, -0.5, 2.44), (0.9, 0.5, 2.5), "light_sodium", kind="raw")
    cbox((-0.9, -0.9, 0.0), (0.9, 0.9, 2.62), "prop")


def ingot_stack(rng, rows=3, levels=3):
    """A pallet of cast alloy ingots: local origin at its low corner."""
    props.pallet((0.0, 0.0, 0.0), (1.5, 1.2, 0.14))
    for level in range(levels):
        along = level % 2 == 0
        for k in range(rows):
            if level == levels - 1 and rng.random() < 0.3:
                continue
            a = 0.08 + k * (1.34 if along else 1.04) / rows
            w = (1.34 if along else 1.04) / rows - 0.05
            u = 0.14 + level * 0.17
            if along:
                prism([V(a, 0.06, u), V(a + w, 0.06, u), V(a + w - 0.05, 0.06, u + 0.16), V(a + 0.05, 0.06, u + 0.16)], (0, 1.08, 0), "metal_bare", kind="trim")
            else:
                prism([V(0.06, a, u), V(0.06, a + w, u), V(0.06, a + w - 0.05, u + 0.16), V(0.06, a + 0.05, u + 0.16)], (1.38, 0, 0), "metal_bare", kind="trim")
    cbox((0.0, 0.0, 0.0), (1.5, 1.2, 0.14 + levels * 0.17), "prop")


def cell_rack(rng):
    """A rack of fuel cells (canisters with a lit gauge): local F along it from 0, it faces local +R."""
    for f in (0.0, 2.4):
        box((f - 0.04, 0.0, 0.0), (f + 0.04, 0.6, 1.9), "iron_dark", kind="trim")
    for u in (0.12, 0.72, 1.32):
        box((0.0, 0.0, u - 0.04), (2.4, 0.6, u), "iron_dark", kind="trim")
        for k in range(5):
            f = 0.26 + k * 0.47
            cyl((f, 0.3, u), (f, 0.3, u + 0.5), 0.19, "pipe_green" if (k + int(u * 10)) % 4 else "guild_orange", n=10, kind="raw")
            cyl((f, 0.3, u + 0.5), (f, 0.3, u + 0.54), 0.12, "metal_bare", n=8, kind="raw")
            box((f - 0.05, 0.47, u + 0.2), (f + 0.05, 0.5, u + 0.36), "field_glow", kind="raw")
    box((-0.06, -0.02, 1.9), (2.46, 0.62, 1.96), "guild_orange", kind="trim")
    cbox((0.0, 0.0, 0.0), (2.4, 0.6, 1.96), "prop")


def ore_skip(rng, slot="rust"):
    """A tipping skip full of ore on a low wheeled frame: local F along it, origin under its middle."""
    for f in (-0.9, 0.9):
        for r in (-0.75, 0.75):
            cyl((f, r - 0.09, 0.22), (f, r + 0.09, 0.22), 0.22, "rubber", n=10, kind="raw")
    box((-1.3, -0.7, 0.25), (1.3, 0.7, 0.42), "iron_dark", kind="hard")
    hexa([V(-1.0, -0.6, 0.42), V(1.0, -0.6, 0.42), V(1.0, 0.6, 0.42), V(-1.0, 0.6, 0.42),
          V(-1.4, -0.95, 1.45), V(1.4, -0.95, 1.45), V(1.4, 0.95, 1.45), V(-1.4, 0.95, 1.45)], slot, kind="hard")
    hexa([V(-1.28, -0.85, 1.40), V(1.28, -0.85, 1.40), V(1.28, 0.85, 1.40), V(-1.28, 0.85, 1.40),
          V(-0.7, -0.4, 1.75), V(0.6, -0.3, 1.82), V(0.7, 0.42, 1.7), V(-0.5, 0.4, 1.86)], "ore", kind="raw")
    box((-1.44, -0.99, 1.38), (1.44, 0.99, 1.47), "iron_dark", kind="trim")
    cbox((-1.4, -0.95, 0.0), (1.4, 0.95, 1.5), "prop")


def gas_bottles(count=4):
    """Gas bottles chained in a rack against a wall: local F along it, facing local +R."""
    box((-0.1, 0.0, 0.0), (count * 0.34 + 0.1, 0.42, 0.08), "iron_dark", kind="raw")
    box((-0.1, 0.0, 0.08), (count * 0.34 + 0.1, 0.05, 1.5), "iron_dark", kind="raw")
    for k in range(count):
        f = 0.17 + k * 0.34
        slot = ("pipe_green", "guild_orange", "metal_bare", "pipe_green")[k % 4]
        revolve((f, 0.24, 0.08), (0, 0, 1), [(0.0, 0.14), (1.15, 0.14), (1.3, 0.06), (1.42, 0.06), (1.42, 0.0)], slot, n=8, kind="raw")
    box((-0.1, 0.38, 0.95), (count * 0.34 + 0.1, 0.41, 1.0), "metal_dark", kind="raw")
    cbox((-0.1, 0.0, 0.0), (count * 0.34 + 0.1, 0.42, 1.5), "prop")


def cable_reel(radius=0.8, width=0.9):
    """A cable drum standing on its rims: local R is its axle, origin under its middle."""
    for r in (-width / 2, width / 2 - 0.06):
        cyl((0, r, radius), (0, r + 0.06, radius), radius, "rust", n=16, kind="raw")
    cyl((0, -width / 2, radius), (0, width / 2, radius), radius * 0.62, "rubber", n=14, kind="raw")
    cyl((0, -width / 2 - 0.03, radius), (0, width / 2 + 0.03, radius), radius * 0.14, "metal_dark", n=8, kind="raw")
    cbox((-radius, -width / 2, 0.0), (radius, width / 2, 2 * radius), "prop")


def work_bench():
    """A mechanic's bench against a wall: local F along it (centred), it faces local +R."""
    box((-1.6, 0.0, 0.86), (1.6, 0.8, 0.94), "metal_bare", kind="hard")
    for f in (-1.5, 1.5):
        box((f - 0.05, 0.05, 0.0), (f + 0.05, 0.75, 0.86), "iron_dark", kind="trim")
    box((-1.5, 0.1, 0.2), (1.5, 0.7, 0.24), "iron_dark", kind="trim")
    box((-1.6, 0.0, 0.94), (1.6, 0.06, 2.0), "iron_dark", kind="trim")
    for k in range(7):
        box((-1.4 + k * 0.42, 0.06, 1.25 + (k % 3) * 0.12), (-1.3 + k * 0.42, 0.09, 1.75), "metal_bare", kind="raw")
    box((0.5, 0.2, 0.94), (1.1, 0.6, 1.2), "iron_plate", kind="trim")
    box((-1.2, 0.15, 0.94), (-0.5, 0.55, 1.06), "guild_orange", kind="trim")
    cyl((-0.1, 0.4, 0.94), (-0.1, 0.4, 1.3), 0.06, "metal_dark", n=8, kind="raw")
    box((-0.8, 0.02, 2.05), (0.8, 0.3, 2.12), "iron_dark", kind="trim")
    box((-0.7, 0.05, 2.02), (0.7, 0.27, 2.05), "light_sodium", kind="raw")
    cbox((-1.6, 0.0, 0.0), (1.6, 0.8, 0.94), "prop")


def apron(rng):
    """Everything standing on the strip of deck between the concourse and the pads."""
    front = FACADE_F
    a_r, a_half, _ = DOOR_A
    b_r, b_half, _ = DOOR_B
    # Painted lanes from the two airlocks out to the pads, with chevrons, and the safety line along the drain.
    for r, half in ((a_r, a_half - 0.4), (b_r, b_half + 0.2)):
        for dr in (-half, half):
            paint((front + 0.6, r + dr), (PAD_F0 - 2.2, r + dr), 0.14, "guild_orange")
        for f in spread(front + 4.0, PAD_F0 - 5.0, 5):
            prism([V(f + 0.6, r, -0.01), V(f, r - 0.7, -0.01), V(f + 0.2, r - 0.7, -0.01), V(f + 0.8, r, -0.01), V(f + 0.2, r + 0.7, -0.01), V(f, r + 0.7, -0.01)],
                  (0, 0, 0.013), "pad_paint", kind="raw")
    floor_text("PAD 1", (front + 3.2, a_r), (1, 0), 0.12, "pad_paint")
    floor_text("PAD 2", (front + 3.2, b_r), (1, 0), 0.12, "pad_paint")
    for a, b in ((DECK_LEFT[2] + 1.0, b_r - b_half - 0.6), (b_r + b_half + 0.6, a_r - a_half), (a_r + a_half, DECK_RIGHT[3] - 1.0)):
        with placed((PAD_F0 - 2.2, a, 0.0), forward=(0, 1, 0)):
            stripes(b - a, 0.45, pitch=0.6)
    # Barriers along the pads' back edges, leaving the lanes and the pads' centre lines open.
    for r0 in (-61.0, -52.5, -37.0, -29.5, -12.0, 9.5, 23.0, 30.5, 38.0):
        with placed((PAD_F0 - 0.9, r0, 0.0), forward=(0, 1, 0)):
            props.barrier(2.0)
            with placed((2.3, 0, 0)):
                props.barrier(2.0)
    for r, half in ((a_r, a_half), (b_r, b_half)):
        for f in (front + 3.0, front + 9.0, front + 15.0):
            for dr in (-half - 0.5, half + 0.5):
                props.bollard_light((f, r + dr, 0.0), slot="light_sodium")

    # The sentry box outside the main airlock, and the deck marshal's podium between the pads.
    with placed((front + 2.0, a_r + a_half + 3.2, 0.0), forward=(1, 0, 0)):
        guard_booth()
    note_spot("guard", (front + 2.2, a_r + a_half + 1.3, 0.0), (1, 0, 0), "stand", "outside the main airlock, beside the sentry box, facing the pads")
    with placed((PAD_F0 - 3.6, -21.0, 0.0)):
        sdeck.podium()
    note_spot("worker", (PAD_F0 - 4.35, -21.0, 0.0), (1, 0, 0), "stand", "the deck marshal, behind the podium between the two pads")
    note_light("apron_podium", (PAD_F0 - 3.6, -21.0, 2.6), (1.0, 0.8, 0.5), 30000, 14.0)

    # Benches against the concourse's front wall between the airlocks.
    for r in (-9.6, -5.2):
        with placed((front + 0.42, r + 2.6, 0.0), forward=(0, -1, 0)):
            props.bench(2.6, slot="seat_fabric")
    note_spot("traveller", (front + 0.42, -8.3, 0.0), (1, 0, 0), "sit", "on a bench against the concourse's front wall, watching the pads (seat top 0.47 above the deck)")

    # Left: servicing, by the small pad. A bench and tool chests on the front wall, a bowser, fuel cells, bottles.
    with on_wall((front + 0.05, -21.6, 0.0), (1, 0, 0)):
        work_bench()
    with placed((front + 3.4, -24.4, 0.0), forward=(0, 1, 0)):      # (a roll-about chest, stood clear of the rail)
        sdeck.tool_chest(1.2)
    note_spot("mechanic", (front + 1.75, -21.6, 0.0), (-1, 0, 0), "stand", "at the work bench on the concourse's front wall, left of the second airlock")
    with placed((36.0, -46.0, 0.0), forward=(0.2, 1, 0)):
        sdeck.bowser()
    for k, r in enumerate((-66.9, -66.9, -66.9)):
        with on_wall((front + 7.0 + k * 2.9, r, 0.0), (0, 1, 0)):
            cell_rack(rng)
    with placed((31.0, -60.5, 0.0), forward=(1, 0.3, 0)):
        cable_reel()
    props.crate_stack((front + 1.0, -41.0, 0.0), rng, cols=2, rows=2, levels=2, size=(1.3, 1.1, 1.0), slots=("iron_plate", "guild_orange", "rust", "pipe_green"))
    for f, r in ((24.6, -36.0), (25.3, -36.5), (24.9, -35.2)):
        props.drum((f, r, 0.0), slot="pipe_green")
    note_spot("worker", (33.8, -43.6, 0.0), (0.5, -0.86, 0), "stand", "a fueller by the bowser, near the small pad")

    # Right: cargo, by the big pad. Containers against the back rail, ingots, crates, skips, a tug with a trolley.
    sdeck.cargo_box((front + 0.9, 37.4, 0.0), (front + 3.3, 43.4, 2.6), "guild_orange")
    sdeck.cargo_box((front + 0.9, 43.9, 0.0), (front + 3.3, 49.9, 2.6), "rust")
    sdeck.cargo_box((front + 1.0, 40.5, 2.6), (front + 3.2, 46.5, 5.0), "iron_plate")
    sdeck.cargo_box((front + 6.0, 49.4, 0.0), (front + 12.0, 51.8, 2.6), "pipe_green", long_axis=0)
    for (f, r) in ((front + 5.0, 38.5), (front + 5.0, 40.3), (front + 7.2, 38.5)):
        with placed((f, r, 0.0)):
            ingot_stack(rng, levels=rng.randint(2, 4))
    props.crate_stack((front + 13.5, 46.5, 0.0), rng, cols=3, rows=2, levels=2, size=(1.0, 1.0, 1.0), slots=("iron_plate", "guild_orange", "rust", "hull_secondary"))
    for f, r in ((33.5, 44.5), (34.2, 44.9), (33.9, 44.0)):
        props.drum((f, r, 0.0), slot="guild_orange")
    with placed((40.5, 41.0, 0.0), forward=(0.3, -1, 0)):
        sdeck.tug()
        with placed((-3.4, 0.0, 0.0)):
            sdeck.trailer(rng)
    for (f, r, turn) in ((33.6, 22.5, (1, 0.15, 0)), (34.0, 25.6, (1, -0.1, 0))):
        with placed((f, r, 0.0), forward=turn):
            ore_skip(rng, slot=rng.choice(("rust", "guild_orange")))
    note_spot("worker", (31.2, 41.4, 0.0), (-0.9, -0.4, 0), "stand", "tallying the ingots stacked by the cargo containers")
    # Fire points on the front wall and lamps over the apron.
    for r in (-27.0, 12.5):
        with on_wall((front + 0.03, r, 0.0), (1, 0, 0)):
            box((-0.3, 0.0, 0.7), (0.3, 0.2, 1.7), "guild_orange", kind="hard")
            box((-0.24, 0.2, 0.78), (0.24, 0.21, 1.62), "glass", kind="raw")
            cyl((0.0, 0.1, 0.82), (0.0, 0.1, 1.5), 0.08, "light_red", n=8, kind="raw")
            cbox((-0.3, 0.0, 0.0), (0.3, 0.2, 1.7), "prop")


def works_deck(rng):
    """The works deck along the concourse's right side: a manifold on the wall, the hoppers' console, the smelter overlook."""
    f0, f1, r0, r1 = WORKS
    s_f, s_half, _ = DOOR_S
    # The valve manifold on the concourse's wall, aft of the side door.
    for u, radius, slot in ((0.55, 0.26, "iron_plate"), (1.25, 0.2, "guild_orange"), (1.85, 0.16, "pipe_green"), (2.45, 0.22, "foil_gold")):
        pipe_run([V(-22.5, r0 + 0.45, u), V(s_f - s_half - 1.6, r0 + 0.45, u)], radius, slot, n=8, flanges=4.0)
        pipe_run([V(-22.5, r0 + 0.45, u), V(-22.5, r0 + 0.45, -0.4)], radius, slot, n=8, flanges=0)
    for f in spread(-20.0, s_f - s_half - 3.0, 5):
        box((f - 0.06, r0, 0.0), (f + 0.06, r0 + 0.8, 2.8), "iron_dark", kind="trim")
        valve(V(f + 1.2, r0 + 0.72, 1.25), (0, 1, 0), 0.22, "guild_orange")
        valve(V(f + 2.0, r0 + 0.62, 1.85), (0, 1, 0), 0.18, "pipe_green")
    for f in (-16.0, -6.0):
        with on_wall((f, r0 + 0.02, 1.3), (0, 1, 0)):
            box((-0.5, 0.0, 1.4), (0.5, 0.12, 2.3), "iron_dark", kind="hard")
            for k in range(3):
                cyl((-0.3 + k * 0.3, 0.12, 1.85), (-0.3 + k * 0.3, 0.15, 1.85), 0.11, "pad_paint", n=10, kind="raw")
                box((-0.31 + k * 0.3, 0.15, 1.85), (-0.29 + k * 0.3, 0.16, 1.94), "light_red", kind="raw")
    cbox((-22.8, r0, 0.0), (s_f - s_half - 1.4, r0 + 0.8, 2.8), "prop")
    note_spot("worker", (-9.5, r0 + 1.75, 0.0), (0, -1, 0), "stand", "at the valve manifold on the works deck, reading the gauges")
    # The hoppers' console at the outer rail.
    with placed((-13.0, r1 - 1.6, 0.0), forward=(0, 1, 0)):
        sdeck.podium()
    note_spot("worker", (-13.0, r1 - 2.35, 0.0), (0, 1, 0), "stand", "at the hoppers' console on the works deck, watching the ore come in")
    # The smelter overlook at the aft rail: a leaning spot, a telescope-less plain rail, a lamp.
    note_spot("worker", (f0 + 0.85, 30.0, 0.0), (-1, 0, 0), "lean", "leaning on the rail at the aft end of the works deck, looking down on the cast house and up at the furnace")
    # The watch outside the side door.
    note_spot("guard", (s_f + s_half + 1.3, r0 + 1.2, 0.0), (0, 1, 0), "stand", "outside the concourse's side door, on the works deck")
    # Clutter along the wall forward of the side door, and by the outer rail.
    with on_wall((14.0, r0 + 0.02, 0.0), (0, 1, 0)):
        sdeck.tool_chest(1.2)
    with on_wall((17.0, r0 + 0.02, 0.0), (0, 1, 0)):
        gas_bottles(4)
    with placed((19.5, r1 - 1.6, 0.0), forward=(0, 1, 0)):
        cable_reel(0.7, 0.8)
    with placed((3.0, r1 - 1.7, 0.0), forward=(1, 0, 0)):
        ore_skip(rng)
    for f, r in ((-27.0, r1 - 1.0), (-27.7, r1 - 1.4), (9.5, r1 - 0.9)):
        props.drum((f, r, 0.0), slot="rust")
    props.crate_stack((-4.0, r1 - 2.2, 0.0), rng, cols=2, rows=1, levels=2, size=(1.1, 1.0, 0.8), slots=("iron_plate", "rust", "guild_orange"))
    # Lamp posts along the outer rail.
    for f in (-24.0, -8.0, 8.0, 21.0):
        cyl((f, r1 - 0.55, 0.0), (f, r1 - 0.55, 4.4), 0.07, "iron_dark", n=6, kind="raw")
        box((f - 0.1, r1 - 1.5, 4.36), (f + 0.1, r1 - 0.5, 4.44), "iron_dark", kind="raw")
        box((f - 0.14, r1 - 1.55, 4.26), (f + 0.14, r1 - 1.05, 4.36), "light_sodium", kind="raw")
        cbox((f - 0.08, r1 - 0.63, 0.0), (f + 0.08, r1 - 0.47, 4.4), "prop")
    note_light("works_lamp", (-16.0, r1 - 1.3, 4.0), (1.0, 0.72, 0.40), 60000, 22.0)
    note_light("works_lamp", (8.0, r1 - 1.3, 4.0), (1.0, 0.72, 0.40), 60000, 22.0)
    # Painted walkway and the door's threshold.
    for r in (r0 + 2.6, r1 - 2.4):
        paint((f0 + 1.5, r), (f1 - 0.5, r), 0.12, "guild_orange")
    with placed((s_f - s_half, r0 + 0.1, 0.0)):
        stripes(2 * s_half, 0.4, pitch=0.4)
    with placed((f0 + 0.45, r0 + 0.5, 0.0), forward=(0, 1, 0)):
        stripes(r1 - r0 - 1.0, 0.5, pitch=0.6)
    floor_text("SMELTER OVERLOOK", (f0 + 2.2, (r0 + r1) / 2), (-1, 0), 0.09, "pad_paint")


def build_deck(rng_of):
    with section("deck_floor"):
        deck_floor(rng_of(61))
    with section("deck_marks"):
        for number, pad in enumerate(PADS, start=1):
            pad_markings(pad, number)
    with section("deck_edge"):
        deck_edges(rng_of(62))
    with section("deck_under"):
        underside(rng_of(63))
    with section("masts"):
        masts(rng_of(64))
    with section("apron"):
        apron(rng_of(65))
    with section("works_deck"):
        works_deck(rng_of(66))
    return {}
