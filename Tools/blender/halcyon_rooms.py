"""Lines the Halcyon's rooms: floors, ceilings, walls with their ribs and panels, the doors between
them, the stairs between the decks, and the bridge's floor and bulkhead inside the head.

Every room but the bridge is a box inside the hull (halcyon_plan.ROOMS gives the clear space).
Each has a sub-floor with floor plates on it, wall slabs with panelling between structural ribs,
and a ceiling slab with panels, beams and light fittings. Walls are built in their own frame:
local F runs along the wall, local R is the depth out into the room, local U is up.
"""

from halcyon_kit import *                                        # noqa: F401,F403
from halcyon_plan import *                                       # noqa: F401,F403

FLOOR_T = 0.16              # the sub-floor reaches this far below the walking surface
FRAME = 0.14                # width of a door frame
LABELS = {"bridge": "BRIDGE", "avionics": "AVIONICS", "quarters": "CREW", "hall": "MIDSHIPS", "engineering": "ENGINEERING",
          "gunnery": "GUNNERY", "cargo": "CARGO"}
# side: (which corner the wall starts from, the way it runs); the room is on the wall's local +R side.
SIDES = {"aft": ((0, 1), (0.0, -1.0, 0.0)), "fwd": ((1, 0), (0.0, 1.0, 0.0)), "port": ((0, 0), (1.0, 0.0, 0.0)), "stbd": ((1, 1), (-1.0, 0.0, 0.0))}


def breaks(lo, hi, step, forced=()):
    """Division points from lo to hi about `step` apart, passing through every forced point."""
    marks = sorted({lo, hi} | {x for x in forced if lo + 0.05 < x < hi - 0.05})
    out = []
    for a, b in zip(marks, marks[1:]):
        count = max(1, int(round((b - a) / step)))
        out += [a + (b - a) * i / count for i in range(count)]
    return out + [hi]


def rects_minus(f0, f1, r0, r1, holes):
    """A rectangle with (at most one) rectangular hole cut out of it, as up to four rectangles."""
    if not holes:
        return [(f0, f1, r0, r1)]
    a0, a1, b0, b1 = holes[0]
    out = [(f0, a0, r0, r1), (a1, f1, r0, r1), (max(a0, f0), min(a1, f1), r0, b0), (max(a0, f0), min(a1, f1), b1, r1)]
    return [rect for rect in out if rect[1] - rect[0] > 0.01 and rect[3] - rect[2] > 0.01]


def in_hole(fm, rm, holes):
    return any(a0 < fm < a1 and b0 < rm < b1 for a0, a1, b0, b1 in holes)


def floor(name, f_lo=None, holes=(), tile=0.95, margin=0.45, slot="floor_grate", edge="interior_dark"):
    (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
    f0 = f0 if f_lo is None else f_lo
    for a0, a1, b0, b1 in rects_minus(f0 - (SLAB if f_lo is None else 0.0), f1 + SLAB, r0 - SLAB, r1 + SLAB, holes):
        box((a0, b0, u0 - FLOOR_T), (a1, b1, u0 - 0.012), "armor_dark", kind="raw")
        cbox((a0, b0, u0 - 0.30), (a1, b1, u0), "floor")
    f_marks = breaks(f0, f1, tile, [h[0] for h in holes] + [h[1] for h in holes])
    r_marks = breaks(r0, r1, tile, [r0 + margin, r1 - margin] + [h[2] for h in holes] + [h[3] for h in holes])
    gap = 0.005
    for a0, a1 in zip(f_marks, f_marks[1:]):
        for b0, b1 in zip(r_marks, r_marks[1:]):
            fm, rm = (a0 + a1) / 2, (b0 + b1) / 2
            if in_hole(fm, rm, holes):
                continue
            border = rm < r0 + margin or rm > r1 - margin
            box((a0 + gap, b0 + gap, u0 - 0.035), (a1 - gap, b1 - gap, u0), edge if border else slot, kind="floor")


def ceiling(name, holes=(), beams=(), lights=(), panel=1.5, f_lo=None, slot="interior_panel"):
    """`lights` are (f, r, length, along) fittings: along is "f" or "r"."""
    (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
    f0 = f0 if f_lo is None else f_lo
    for a0, a1, b0, b1 in rects_minus(f0 - SLAB, f1 + SLAB, r0 - SLAB, r1 + SLAB, holes):
        box((a0, b0, u1 + 0.014), (a1, b1, u1 + 0.13), "armor_dark", kind="raw")
        cbox((a0, b0, u1), (a1, b1, u1 + 0.25), "ceiling")
    f_marks = breaks(f0, f1, panel, list(beams) + [h[0] for h in holes] + [h[1] for h in holes])
    r_marks = breaks(r0, r1, panel * 0.8, [h[2] for h in holes] + [h[3] for h in holes])
    gap = 0.009
    for a0, a1 in zip(f_marks, f_marks[1:]):
        for b0, b1 in zip(r_marks, r_marks[1:]):
            if in_hole((a0 + a1) / 2, (b0 + b1) / 2, holes):
                continue
            box((a0 + gap, b0 + gap, u1), (a1 - gap, b1 - gap, u1 + 0.03), slot, kind="trim")
    for f in beams:
        for b0, b1 in ((r0, r1),) if not holes else [(b0, b1) for a0, a1, b0, b1 in rects_minus(f - 0.01, f + 0.01, r0, r1, [h for h in holes if h[0] < f < h[1]])]:
            box((f - 0.06, b0, u1 - 0.09), (f + 0.06, b1, u1 + 0.02), "metal_dark", kind="trim")
    for f, r, length, along in lights:
        if in_hole(f, r, [(h[0] - 0.3, h[1] + 0.3, h[2] - 0.3, h[3] + 0.3) for h in holes]):
            continue
        half_f, half_r = (length / 2, 0.11) if along == "f" else (0.11, length / 2)
        box((f - half_f - 0.04, r - half_r - 0.04, u1 - 0.045), (f + half_f + 0.04, r + half_r + 0.04, u1 + 0.01), "metal_dark", kind="trim")
        lamp("cabin", "light_white", (f - half_f, r - half_r, u1 - 0.052), (f + half_f, r + half_r, u1 - 0.045))


# ----------------------------------------------------------------------------------------------
# Walls.
# ----------------------------------------------------------------------------------------------

def bay_detail(rng, s0, s1, height, quiet=False):
    """Something on a wall bay (local frame: s along the wall, depth out of it, height)."""
    width = s1 - s0
    roll = rng.random()
    mid = (s0 + s1) / 2
    if width < 0.7 or quiet:
        return
    if roll < 0.22:
        grille((mid - 0.30, 0.026, 0.30), (mid + 0.30, 0.040, 0.62), 2, pitch=0.055)
        box((mid - 0.34, 0.024, 0.26), (mid + 0.34, 0.034, 0.66), "metal_dark", kind="raw")
    elif roll < 0.42:
        box((mid - 0.26, 0.026, 1.18), (mid + 0.26, 0.046, 1.72), "interior_dark", kind="trim")
        for ds in (-0.21, 0.21):
            for t in (1.23, 1.67):
                fastener((mid + ds, 0.046, t), (0, 1, 0), radius=0.011, slot="metal_bare")
        box((mid - 0.16, 0.046, 1.50), (mid + 0.10, 0.048, 1.56), "hazard", kind="raw")
        box((mid - 0.16, 0.046, 1.38), (mid + 0.02, 0.048, 1.42), "decal_dark", kind="raw")
    elif roll < 0.56:
        for k, length in enumerate((0.34, 0.22, 0.28)):
            box((s0 + 0.14, 0.026, 1.64 - k * 0.07), (s0 + 0.14 + length, 0.028, 1.68 - k * 0.07), "decal_dark", kind="raw")
    elif roll < 0.70:
        handhold((mid, 0.02, 0.98), (mid, 0.02, 1.52), (0, 1, 0), stand=0.07)
    elif roll < 0.82:
        box((mid - 0.12, 0.026, 1.30), (mid + 0.12, 0.060, 1.62), "metal_dark", kind="trim")
        box((mid - 0.09, 0.060, 1.44), (mid + 0.09, 0.063, 1.59), "screen", kind="raw")
        box((mid - 0.08, 0.060, 1.34), (mid - 0.03, 0.064, 1.39), "light_green", kind="raw")
        box((mid + 0.03, 0.060, 1.34), (mid + 0.08, 0.064, 1.39), "light_red", kind="raw")


def wall(origin, along, length, height, rng, openings=(), ribs=(), services=True, quiet=False, dado=0.95, upper=None, panel="interior_panel"):
    """One wall. `origin` is the floor point where it starts, `along` the way it runs; openings are
    (s0, s1, top) doorways; ribs are positions along it. With quiet=True it gets no fittings (they
    would be hidden behind furniture or machinery)."""
    upper = min(2.02, height - 0.35) if upper is None else upper
    with placed(origin, forward=along):
        # The slab, in pieces round the doorways.
        marks = [-SLAB]
        for s0, s1, top in sorted(openings):
            marks += [s0, s1]
        marks.append(length + SLAB)
        for a, b in zip(marks[0::2], marks[1::2]):
            if b - a > 0.01:
                box((a, -SLAB, -FLOOR_T), (b, 0.0, height + 0.13), "armor_dark", kind="raw")
                cbox((a, -SLAB, -FLOOR_T), (b, 0.0, height + 0.13), "wall")
        for s0, s1, top in openings:
            box((s0, -SLAB, top), (s1, 0.0, height + 0.13), "armor_dark", kind="raw")
            cbox((s0, -SLAB, top), (s1, 0.0, height + 0.13), "wall")
        # Bays between ribs (and doorways).
        edges = sorted({0.0, length} | {s for s in ribs if 0.2 < s < length - 0.2} | {s for o in openings for s in o[:2]})
        g = 0.012
        for a, b in zip(edges, edges[1:]):
            doorway = next((o for o in openings if o[0] - 1e-6 <= a and b <= o[1] + 1e-6), None)
            if doorway:
                if height - doorway[2] > 0.12:
                    box((a + g, -0.01, doorway[2] + 0.02), (b - g, 0.022, height - 0.02), "interior_dark", kind="trim")
                continue
            left_rib, right_rib = a in ribs, b in ribs
            a2, b2 = a + (0.055 if left_rib else 0.0) + g, b - (0.055 if right_rib else 0.0) - g
            if b2 - a2 < 0.06:
                continue
            box((a2, -0.01, 0.0), (b2, 0.036, 0.13), "metal_dark", kind="trim")                       # kick strip
            box((a2, -0.01, 0.145), (b2, 0.024, dado - 0.008), "interior_dark", kind="trim")          # dado
            box((a2, -0.01, dado + 0.008), (b2, 0.026, upper - 0.008), panel, kind="hard")            # main panel
            box((a2, -0.01, upper + 0.008), (b2, 0.022, height - 0.015), "interior_dark", kind="trim")  # frieze
            bay_detail(rng, a2, b2, height, quiet)
        for s in ribs:
            if 0.05 < s < length - 0.05 and not any(o[0] - 0.02 < s < o[1] + 0.02 for o in openings):
                box((s - 0.055, -0.01, 0.0), (s + 0.055, 0.075, height), "metal_dark", kind="trim")
                for t in (0.45, dado, upper):
                    fastener((s, 0.075, t), (0, 1, 0), radius=0.013, slot="metal_bare")
        # A services rail under the frieze: two conduits in clips, broken at doorways.
        if services:
            runs = [(-0.0, length)] if not openings else []
            if openings:
                last = 0.0
                for s0, s1, top in sorted(openings):
                    runs.append((last, s0 - 0.05))
                    last = s1 + 0.05
                runs.append((last, length))
            for a, b in runs:
                if b - a < 0.5:
                    continue
                pipe([V(a + 0.02, 0.085, upper + 0.10), V(b - 0.02, 0.085, upper + 0.10)], 0.024, "metal_bare", n=6, kind="raw")
                pipe([V(a + 0.02, 0.070, upper + 0.17), V(b - 0.02, 0.070, upper + 0.17)], 0.016, "hull_accent", n=6, kind="raw")
                for s in [x for x in ribs if a + 0.1 < x < b - 0.1]:
                    box((s - 0.03, 0.07, upper + 0.05), (s + 0.03, 0.12, upper + 0.21), "metal_dark", kind="raw")


def room_walls(name, rng, ribs_f=(), ribs_r=(), quiet=(), services=True, skip=(), f_lo=None, panel="interior_panel"):
    """The four walls of a box room, with the doorways the plan gives it."""
    (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
    f0 = f0 if f_lo is None else f_lo
    height = u1 - u0
    half = DOOR_W / 2 + FRAME
    for side, ((fi, ri), along) in SIDES.items():
        if side in skip:
            continue
        origin = ((f0, f1)[fi], (r0, r1)[ri], u0)
        openings = []
        for door in DOORS.values():
            if (side == "fwd" and door["rooms"][0] == name) or (side == "aft" and door["rooms"][1] == name):
                s = (r1 - door["r"]) if side == "aft" else (door["r"] - r0)
                openings.append((s - half, s + half, DOOR_H + FRAME))
        if side in ("port", "stbd"):
            length = f1 - f0
            ribs = [(f - f0) if side == "port" else (f1 - f) for f in ribs_f]
        else:
            length = r1 - r0
            ribs = [(r1 - r) if side == "aft" else (r - r0) for r in ribs_r]
        wall(origin, along, length, height, rng, openings, sorted(ribs), services=services, quiet=side in quiet, panel=panel)


# ----------------------------------------------------------------------------------------------
# Doors.
# ----------------------------------------------------------------------------------------------

def build_door(name):
    """A doorway through a bulkhead: frame, sill, the leaf slid into its pocket, controls, a light
    and the name of the room beyond on each face."""
    door = DOORS[name]
    f, r, u = door["f"], door["r"], door["u"]
    w, h = DOOR_W / 2, DOOR_H
    with placed((f, r, u)), mirrored(False):
        inside = [(w, 0.0), (w, h - 0.14), (w - 0.14, h), (-w + 0.14, h), (-w, h - 0.14), (-w, 0.0)]
        outside = [(w + FRAME, 0.0), (w + FRAME, h - 0.06), (w - 0.06, h + FRAME), (-w + 0.06, h + FRAME), (-w - FRAME, h - 0.06), (-w - FRAME, 0.0)]
        depth = SLAB + 0.045
        ring_frame([V(-depth, y, z) for y, z in outside], [V(-depth, y, z) for y, z in inside], (2 * depth, 0, 0), "metal_dark", closed=False)
        # Sill: flush with both floors, hazard-striped.
        box((-SLAB - 0.02, -w - FRAME, -FLOOR_T), (SLAB + 0.02, w + FRAME, -0.004), "metal_dark", kind="raw")
        cbox((-SLAB - 0.02, -w - FRAME, -0.30), (SLAB + 0.02, w + FRAME, 0.0), "floor")
        count = 8
        for i in range(count):
            y0 = -w + i * 2 * w / count
            box((-SLAB + 0.02, y0 + 0.004, -0.03), (SLAB - 0.02, y0 + 2 * w / count - 0.004, 0.0), "hazard" if i % 2 == 0 else "metal_dark", kind="floor")
        # The leaf, slid open into the wall on one side: its edge shows in the jamb.
        box((-0.035, w - 0.02, 0.0), (0.035, w + 0.10, h - 0.10), "metal_bare", kind="trim")
        box((-0.05, -w - 0.02, 0.0), (0.05, -w + 0.015, h - 0.10), "rubber", kind="raw")
        cbox((-SLAB, w, 0.0), (SLAB, w + FRAME + 0.02, h + FRAME), "wall")
        cbox((-SLAB, -w - FRAME - 0.02, 0.0), (SLAB, -w, h + FRAME), "wall")
        for way, beyond in ((-1, door["rooms"][1]), (1, door["rooms"][0])):
            face = way * depth
            # The control panel beside the door, corner chevrons, and a light in the soffit.
            side = way                                                          # the panel is on the reader's right
            py = -side * (w + FRAME + 0.20)
            box((way * SLAB, py - 0.11, 1.12), (way * (SLAB + 0.05), py + 0.11, 1.52), "metal_dark", kind="trim")
            box((way * (SLAB + 0.05), py - 0.08, 1.30), (way * (SLAB + 0.054), py + 0.08, 1.48), "screen", kind="raw")
            box((way * (SLAB + 0.05), py - 0.07, 1.16), (way * (SLAB + 0.056), py - 0.01, 1.22), "light_green", kind="raw")
            box((way * (SLAB + 0.05), py + 0.01, 1.16), (way * (SLAB + 0.056), py + 0.07, 1.22), "metal_bare", kind="raw")
            for y in (-1, 1):
                box((face, y * (w + 0.02), 0.0), (face + way * 0.004, y * (w + FRAME - 0.02), 0.30), "hazard", kind="raw")
            # The name of the room this door leads to, lettered on the frame's header.
            sign(LABELS[beyond], (face, 0.0, h + 0.024), (way, 0, 0), 0.0135, "hazard", depth=0.005, sink=0.004)
        box((-0.10, -0.42, h - 0.022), (0.10, 0.42, h + 0.01), "metal_dark", kind="raw")
        lamp("cabin", "light_white", (-0.07, -0.38, h - 0.028), (0.07, 0.38, h - 0.022))


# ----------------------------------------------------------------------------------------------
# The stairs between the decks, and the opening in the main deck over them.
# ----------------------------------------------------------------------------------------------

def stair_hole():
    return (STAIR_HOLE_F0, STAIR_F1, STAIR_R0 - 0.03, STAIR_R1 + 0.03)


def build_stairs():
    rise_total = -DECK_LOWER
    risers = 17
    rise = rise_total / risers
    going = (STAIR_F1 - STAIR_F0) / risers
    r0, r1 = STAIR_R0, STAIR_R1
    slope = Vector((STAIR_F1 - STAIR_F0, 0.0, rise_total)).normalized()
    with mirrored(False):
        # Stringers, treads (the top one is the main deck's own edge), and a kick plate behind each tread.
        for r in (r0 + 0.035, r1 - 0.035):
            bar(V(STAIR_F0 - 0.05, r, DECK_LOWER + 0.02), V(STAIR_F1, r, -0.12), 0.05, 0.30, "metal_dark", kind="trim")
        for i in range(risers - 1):
            f = STAIR_F0 + (i + 1) * going
            u = DECK_LOWER + (i + 1) * rise
            box((f - 0.03, r0 + 0.06, u - 0.035), (f + going + 0.012, r1 - 0.06, u), "floor_grate", kind="floor")
            box((f - 0.035, r0 + 0.06, u - 0.012), (f - 0.005, r1 - 0.06, u + 0.004), "hazard", kind="raw")
        # Handrails on both sides, on posts.
        for r in (r0 + 0.035, r1 - 0.035):
            foot, head = V(STAIR_F0 + 0.1, r, DECK_LOWER + 0.95), V(STAIR_F1 - 0.05, r, 0.95)
            pipe([V(STAIR_F0 + 0.1, r, DECK_LOWER + 0.05), foot, head, V(STAIR_F1 + 0.25, r, 0.95), V(STAIR_F1 + 0.25, r, 0.0)], 0.022, "metal_bare", n=8)
            for t in (0.25, 0.5, 0.75):
                p = mix(foot, head, t)
                pipe([p, p - Vector((0, 0, 0.93))], 0.016, "metal_dark", n=6, kind="raw")
        # Collision: a ramp, and a guard along each side.
        chexa([V(STAIR_F0, r0, DECK_LOWER - 0.25), V(STAIR_F0, r1, DECK_LOWER - 0.25), V(STAIR_F0, r1, DECK_LOWER), V(STAIR_F0, r0, DECK_LOWER),
               V(STAIR_F1, r0, -0.25), V(STAIR_F1, r1, -0.25), V(STAIR_F1, r1, 0.0), V(STAIR_F1, r0, 0.0)], "floor")
        for r in (r0 - 0.03, r1 - 0.02):
            chexa([V(STAIR_F0, r, DECK_LOWER), V(STAIR_F0, r + 0.05, DECK_LOWER), V(STAIR_F0, r + 0.05, DECK_LOWER + 1.0), V(STAIR_F0, r, DECK_LOWER + 1.0),
                   V(STAIR_F1, r, 0.0), V(STAIR_F1, r + 0.05, 0.0), V(STAIR_F1, r + 0.05, 1.0), V(STAIR_F1, r, 1.0)], "wall")
        # The well through the main deck: a lining round the opening, a rail along its open sides
        # and a low locker along the wall side.
        h0, h1, w0, w1 = stair_hole()
        for lo, hi in (((h0 - 0.05, w0 - 0.05, LOWER_CEIL - 0.02), (h0, w1 + 0.05, 0.0)), ((h0, w0 - 0.05, LOWER_CEIL - 0.02), (h1, w0, 0.0)),
                       ((h0, w1, LOWER_CEIL - 0.02), (h1, w1 + 0.05, 0.0)), ((h1, w0 - 0.05, LOWER_CEIL - 0.02), (h1 + 0.05, w1 + 0.05, -0.04))):
            box(lo, hi, "metal_dark", kind="trim")
        # Hazard edging on the hall floor round the well.
        box((h0 - 0.20, w1 + 0.05, -0.006), (h1, w1 + 0.17, 0.001), "hazard", kind="raw")
        box((h0 - 0.20, w0 - 0.05, -0.006), (h0 - 0.05, w1 + 0.17, 0.001), "hazard", kind="raw")
        rail_r, rail_f = w1 + 0.09, h0 - 0.09
        pipe([V(h1 + 0.25, rail_r, 0.0), V(h1 + 0.25, rail_r, 1.02), V(rail_f, rail_r, 1.02), V(rail_f, w0 - 0.25, 1.02)], 0.024, "metal_bare", n=8)
        pipe([V(h1 + 0.25, rail_r, 0.55), V(rail_f, rail_r, 0.55), V(rail_f, w0 - 0.25, 0.55)], 0.016, "metal_bare", n=6, kind="raw")
        for f in (h1 - 0.9, h1 - 1.9, h1 - 2.9, rail_f):
            pipe([V(f, rail_r, 0.0), V(f, rail_r, 1.02)], 0.02, "metal_dark", n=6, kind="raw")
            box((f - 0.06, rail_r - 0.06, 0.0), (f + 0.06, rail_r + 0.06, 0.02), "metal_dark", kind="raw")
        pipe([V(rail_f, (w0 + w1) / 2, 0.0), V(rail_f, (w0 + w1) / 2, 1.02)], 0.02, "metal_dark", n=6, kind="raw")
        cbox((h0 - 0.13, rail_r - 0.04, 0.0), (h1 + 0.27, rail_r + 0.04, 1.05), "wall")
        cbox((h0 - 0.13, w0 - 0.3, 0.0), (h0 - 0.05, rail_r + 0.04, 1.05), "wall")
        wall_r = ROOMS["hall"][1][0]
        box((h0 - 0.13, wall_r, 0.0), (h1 + 0.25, w0 - 0.05, 0.92), "interior_dark", kind="hard")
        box((h0 - 0.10, wall_r, 0.92), (h1 + 0.22, w0 - 0.02, 0.95), "metal_dark", kind="trim")
        cbox((h0 - 0.13, wall_r, 0.0), (h1 + 0.25, w0 - 0.02, 0.95), "wall")
    NOTES["stairs"] = {"foot": [STAIR_F0, (r0 + r1) / 2, DECK_LOWER], "head": [STAIR_F1, (r0 + r1) / 2, 0.0], "width": round(r1 - r0, 2),
                       "risers": risers, "rise_m": round(rise, 3), "going_m": round(going, 3),
                       "slope_deg": round(math.degrees(math.atan2(rise_total, STAIR_F1 - STAIR_F0)), 1),
                       "note": "modelled as steps; a ramp in the collision model"}


# ----------------------------------------------------------------------------------------------
# The rooms.
# ----------------------------------------------------------------------------------------------

def sweep_u(f):
    """The underside of the tail (where the ramp lies when closed) at F."""
    return lerp(-3.75, TAIL_UNDER, (RAMP_HINGE_F - f) / (RAMP_HINGE_F - TAIL_END))


def build_cargo_shell(rng):
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["cargo"]
    height = u1 - u0
    hole = stair_hole()
    ribs = [f for f in breaks(RAMP_HINGE_F, f1, 1.6)[1:-1]]
    floor("cargo", f_lo=RAMP_HINGE_F, tile=1.2, margin=0.5)
    ceiling("cargo", holes=[hole], beams=ribs + breaks(f0, RAMP_HINGE_F, 1.6)[1:],
            lights=[(f, r, 1.5, "f") for f in (-15.6, -12.4, -9.0, -3.6) for r in (-1.25, 1.25)] + [(-6.0, 1.25, 1.5, "f")], panel=1.6, slot="interior_dark")
    half = DOOR_W / 2 + FRAME
    door = DOORS["gunnery"]
    # Forward wall (with the door to the gunnery) and the two side walls forward of the hinge.
    wall((f1, r0, u0), SIDES["fwd"][1], r1 - r0, height, rng, [(door["r"] - r0 - half, door["r"] - r0 + half, DOOR_H + FRAME)], [1.35, 4.05], panel="interior_dark")
    wall((RAMP_HINGE_F, r0, u0), SIDES["port"][1], f1 - RAMP_HINGE_F, height, rng, (), [f - RAMP_HINGE_F for f in ribs], panel="interior_dark")
    wall((f1, r1, u0), SIDES["stbd"][1], f1 - RAMP_HINGE_F, height, rng, (), [f1 - f for f in ribs], panel="interior_dark")
    # The ramp well: side walls whose foot follows the upswept underside, and a header at its end.
    with mirrored(True):
        end = f0
        low = lambda f: sweep_u(f) + 0.03
        outline = [V(RAMP_HINGE_F + SLAB, r1, low(RAMP_HINGE_F)), V(RAMP_HINGE_F + SLAB, r1, u1 + 0.13), V(end - SLAB, r1, u1 + 0.13), V(end - SLAB, r1, low(end - SLAB))]
        prism(outline, (0, SLAB, 0), "armor_dark", kind="raw")
        cprism(outline, (0, SLAB, 0), "wall")
        marks = breaks(end, RAMP_HINGE_F, 1.6)
        for a, b in zip(marks, marks[1:]):
            a2, b2 = a + 0.07, b - 0.07
            panel_outline = [V(a2, r1 + 0.01, low(a2) + 0.30), V(b2, r1 + 0.01, low(b2) + 0.30), V(b2, r1 + 0.01, u1 - 0.02), V(a2, r1 + 0.01, u1 - 0.02)]
            if low(a2) + 0.30 < u1 - 0.1:
                prism(panel_outline, (0, -0.034, 0), "interior_dark", kind="trim")
            prism([V(a2, r1 + 0.01, low(a2) + 0.02), V(b2, r1 + 0.01, low(b2) + 0.02), V(b2, r1 + 0.01, low(b2) + 0.28), V(a2, r1 + 0.01, low(a2) + 0.28)],
                  (0, -0.042, 0), "hazard" if int(round((a - end) / 1.6)) % 2 == 0 else "metal_dark", kind="trim")
        for f in marks[1:]:
            if low(f) < u1 - 0.15:
                box((f - 0.055, r1 - 0.075, low(f)), (f + 0.055, r1 + 0.01, u1), "metal_dark", kind="trim")
    with mirrored(False):
        low_end = sweep_u(f0) + 0.03
        box((f0 - SLAB, r0 - SLAB, low_end), (f0, r1 + SLAB, u1 + 0.13), "armor_dark", kind="raw")
        cbox((f0 - SLAB, r0 - SLAB, low_end), (f0, r1 + SLAB, u1 + 0.13), "wall")
        box((f0 - 0.01, r0 + 0.05, low_end + 0.04), (f0 + 0.03, r1 - 0.05, u1 - 0.03), "interior_dark", kind="trim")
        # The hinge sill: hazard chevrons across the back edge of the cargo floor.
        count = 18
        for i in range(count):
            b0 = r0 + 0.1 + i * (r1 - r0 - 0.2) / count
            box((RAMP_HINGE_F + 0.02, b0, u0 - 0.004), (RAMP_HINGE_F + 0.26, b0 + (r1 - r0 - 0.2) / count, u0 + 0.001), "hazard" if i % 2 == 0 else "decal_dark", kind="raw")


def build_bridge_shell(shell, rng):
    """The bridge is the inside of the head: its walls and ceiling are the hull's inner skin with
    panels on it. This lays its floor and builds the bulkhead behind it."""
    (f0, f1), _, (u0, u1) = ROOMS["bridge"]
    S, inner = shell.S, shell.inner
    width = lambda f: shell.half_width(f, 0.02, inner=True) + 0.06
    marks = breaks(f0 - SLAB, f1 + 0.25, 0.9)
    with mirrored(False):
        for a, b in zip(marks, marks[1:]):
            wa, wb = width(a), width(b)
            hexa([V(a, -wa, -FLOOR_T), V(a, wa, -FLOOR_T), V(a, wa, -0.012), V(a, -wa, -0.012),
                  V(b, -wb, -FLOOR_T), V(b, wb, -FLOOR_T), V(b, wb, -0.012), V(b, -wb, -0.012)], "armor_dark", kind="raw")
            chexa([V(a, -wa, -0.30), V(a, wa, -0.30), V(a, wa, 0.0), V(a, -wa, 0.0),
                   V(b, -wb, -0.30), V(b, wb, -0.30), V(b, wb, 0.0), V(b, -wb, 0.0)], "floor")
            if a < f0 - 0.01:
                continue
            g = 0.005
            box((a + g, -0.6 + g, -0.035), (b - g, 0.6 - g, 0.0), "floor_grate", kind="floor")
            for side in (-1, 1):
                ea, eb = wa - 0.05, wb - 0.05
                if min(ea, eb) > 0.75:
                    hexa([V(a + g, side * (0.6 + g), -0.035), V(a + g, side * ea, -0.035), V(a + g, side * ea, 0.0), V(a + g, side * (0.6 + g), 0.0),
                          V(b - g, side * (0.6 + g), -0.035), V(b - g, side * eb, -0.035), V(b - g, side * eb, 0.0), V(b - g, side * (0.6 + g), 0.0)],
                         "interior_dark", kind="floor")
        # The bulkhead between the avionics passage and the bridge fills the hull's section there.
        door = DOORS["bridge"]
        fb = door["f"]
        outline = shell.outline(fb, inner=True, inset=-0.06, u_min=-0.30)
        half = DOOR_W / 2 + FRAME
        pieces = [clip_polygon(outline, 1, -half, True), clip_polygon(outline, 1, half, False),
                  clip_polygon(clip_polygon(clip_polygon(outline, 1, -half, False), 1, half, True), 2, DOOR_H + FRAME, False)]
        for piece in pieces:
            if len(piece) >= 3:
                prism([Vector((fb - 0.02, p[1], p[2])) for p in piece], (SLAB + 0.02, 0, 0), "armor_dark", kind="raw")
                cprism([Vector((fb - 0.02, p[1], p[2])) for p in piece], (SLAB + 0.02, 0, 0), "wall")
        # Panels on the bridge's face of it.
        top = shell.top(fb, 0.0, inner=True)
        face = fb + SLAB
        for side in (-1, 1):
            edge = shell.half_width(face, 1.0, inner=True)
            lo, hi = sorted((side * (half + 0.012), side * (edge - 0.05)))
            box((face - 0.01, lo, 0.0), (face + 0.036, hi, 0.13), "metal_dark", kind="trim")
            box((face - 0.01, lo, 0.145), (face + 0.024, hi, 0.94), "interior_dark", kind="trim")
            box((face - 0.01, lo, 0.96), (face + 0.026, hi, 2.0), "interior_panel", kind="hard")
        box((face - 0.01, -half + 0.012, DOOR_H + FRAME + 0.02), (face + 0.022, half - 0.012, top - 0.25), "interior_dark", kind="trim")
    # Panels on the inner skin: the walls below the sills, and the roof back from the bow frame.
    lining = dict(kind="curve", max_size=1.7, min_size=0.6, heights=(0.014, 0.018, 0.022), gap=0.008, bolts=0.35, chamfers=0.0, details=0.0)
    sa = lambda a, b, metres: step_a(inner, a, b, metres)
    a_back = shell.station(fb + SLAB + 0.02)
    with mirrored(True):
        armor(inner, (a_back, S["cowl"], 5.3, 6.93), rng, "interior_panel", **lining)
        armor(inner, (a_back, sa(S["win_aft"], 8, -0.10), 7.0, 9.0), rng, "interior_panel", **lining)
        armor(inner, (a_back, sa(S["bow"], 11, -0.12), 9.25, 13), rng, "interior_panel", **lining)


def build_rooms(shell):
    rng = random.Random(21)
    hole = stair_hole()
    with section("bridge_shell"):
        build_bridge_shell(shell, rng)
    with section("avionics_shell"):
        floor("avionics", tile=0.9, margin=0.55)
        ceiling("avionics", beams=(9.6, 10.65, 11.7), lights=[(9.1, 0.0, 0.7, "r"), (10.12, 0.0, 0.7, "r"), (11.17, 0.0, 0.7, "r"), (12.2, 0.0, 0.7, "r")], panel=1.05)
        room_walls("avionics", rng, ribs_f=(9.6, 10.65, 11.7), ribs_r=(), quiet=("port", "stbd"), services=False)
    with section("quarters_shell"):
        ribs = (2.7, 4.1, 5.5, 6.9)
        floor("quarters")
        ceiling("quarters", beams=ribs, lights=[(f, r, 1.0, "f") for f in (2.0, 4.8, 7.6) for r in (-0.75, 0.75)], panel=1.4)
        room_walls("quarters", rng, ribs_f=ribs, ribs_r=(-1.9, 1.9), quiet=("port",))
    with section("hall_shell"):
        ribs = (-7.4, -5.9, -4.4, -2.9, -1.4, 0.0)
        floor("hall", holes=[hole])
        ceiling("hall", beams=ribs, lights=[(f, r, 1.0, "f") for f in (-8.15, -5.15, -2.15, -0.7) for r in (-0.5, 1.8)], panel=1.5)
        room_walls("hall", rng, ribs_f=ribs, ribs_r=(-1.9, 1.9), quiet=("stbd",))
    with section("engineering_shell"):
        ribs = (-14.8, -13.4, -12.0, -10.6)
        floor("engineering", tile=1.1, margin=0.55)
        ceiling("engineering", beams=ribs, lights=[(f, r, 1.4, "r") for f in (-15.5, -14.1, -11.3, -9.9) for r in (-5.3, -3.2, 3.2, 5.3)]
                + [(f, 0.0, 1.4, "r") for f in (-15.5, -9.9)], panel=1.4, slot="interior_dark")
        room_walls("engineering", rng, ribs_f=ribs, ribs_r=(-5.4, -4.2, -3.0, -1.8, 1.8, 3.0, 4.2, 5.4), quiet=("aft",), panel="interior_dark")
    with section("gunnery_shell"):
        ribs = (0.2, 1.6, 3.0)
        floor("gunnery")
        ceiling("gunnery", beams=ribs, lights=[(f, r, 1.0, "f") for f in (-0.5, 2.3, 3.8) for r in (-1.2, 1.2)], panel=1.4, slot="interior_dark")
        room_walls("gunnery", rng, ribs_f=ribs, ribs_r=(-1.6, 1.6), panel="interior_dark")
    with section("cargo_shell"):
        build_cargo_shell(rng)
    with section("doors"):
        for name in DOORS:
            build_door(name)
    with section("stairs"):
        build_stairs()
