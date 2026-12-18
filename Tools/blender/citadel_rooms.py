"""Lines the Citadel's rooms: floors, ceilings, walls with their ribs and panels, the doors between
them, the stairs and the hangar itself (deck, colonnade, roof girders, markings, the two mouths).

Every room is a box inside the hull (citadel_plan.ROOMS gives the clear space). Each has a
sub-floor with floor plates on it, wall slabs with panelling between structural ribs, and a
ceiling slab with panels, beams and light fittings. Walls are built in their own frame: local F
runs along the wall, local R is the depth out into the room, local U is up. A wall may have
holes right through it: doorways, glazed windows, open (unglazed) gallery openings.
"""

from citadel_kit import *                                        # noqa: F401,F403
from citadel_plan import *                                       # noqa: F401,F403

FLOOR_T = 0.16              # the sub-floor reaches this far below the walking surface
FRAME = 0.14                # width of a door frame
# side: (which corner the wall starts from, the way it runs); the room is on the wall's local +R side.
SIDES = {"aft": ((0, 1), (0.0, -1.0, 0.0)), "fwd": ((1, 0), (0.0, 1.0, 0.0)), "port": ((0, 0), (1.0, 0.0, 0.0)), "stbd": ((1, 1), (-1.0, 0.0, 0.0))}



def rects_minus(f0, f1, r0, r1, holes):
    """A rectangle with rectangular holes cut out of it, as a list of rectangles."""
    rects = [(f0, f1, r0, r1)]
    for a0, a1, b0, b1 in holes:
        out = []
        for c0, c1, d0, d1 in rects:
            if a1 <= c0 or a0 >= c1 or b1 <= d0 or b0 >= d1:
                out.append((c0, c1, d0, d1))
                continue
            out += [(c0, min(a0, c1), d0, d1), (max(a1, c0), c1, d0, d1), (max(a0, c0), min(a1, c1), d0, min(b0, d1)), (max(a0, c0), min(a1, c1), max(b1, d0), d1)]
        rects = [r for r in out if r[1] - r[0] > 0.01 and r[3] - r[2] > 0.01]
    return rects


def floor(name, holes=(), tile=2.0, margin=0.0, slot="floor_grate", edge="interior_dark", gap=0.005):
    (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
    for a0, a1, b0, b1 in rects_minus(f0 - SLAB, f1 + SLAB, r0 - SLAB, r1 + SLAB, holes):
        box((a0, b0, u0 - FLOOR_T), (a1, b1, u0 - 0.012), "armor_dark", kind="raw")
        cbox((a0, b0, u0 - 0.30), (a1, b1, u0), "floor")
    f_marks = breaks(f0, f1, tile, [h[0] for h in holes] + [h[1] for h in holes])
    r_marks = breaks(r0, r1, tile, ([r0 + margin, r1 - margin] if margin else []) + [h[2] for h in holes] + [h[3] for h in holes])
    for a0, a1 in zip(f_marks, f_marks[1:]):
        for b0, b1 in zip(r_marks, r_marks[1:]):
            fm, rm = (a0 + a1) / 2, (b0 + b1) / 2
            if in_hole(fm, rm, holes):
                continue
            border = margin and (rm < r0 + margin or rm > r1 - margin)
            box((a0 + gap, b0 + gap, u0 - 0.035), (a1 - gap, b1 - gap, u0), edge if border else slot, kind="floor")


def ceiling(name, holes=(), beams=(), lights=(), panel=2.0, slot="interior_panel", kind="cabin"):
    """`lights` are (f, r, length, along) fittings: along is "f" or "r"."""
    (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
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
        spans = [(b0, b1) for a0, a1, b0, b1 in rects_minus(f - 0.01, f + 0.01, r0, r1, [h for h in holes if h[0] < f < h[1]])]
        for b0, b1 in spans:
            box((f - 0.06, b0, u1 - 0.09), (f + 0.06, b1, u1 + 0.02), "metal_dark", kind="trim")
    for f, r, length, along in lights:
        if in_hole(f, r, [(h[0] - 0.3, h[1] + 0.3, h[2] - 0.3, h[3] + 0.3) for h in holes]):
            continue
        half_f, half_r = (length / 2, 0.11) if along == "f" else (0.11, length / 2)
        box((f - half_f - 0.04, r - half_r - 0.04, u1 - 0.045), (f + half_f + 0.04, r + half_r + 0.04, u1 + 0.01), "metal_dark", kind="trim")
        lamp(kind, "light_white", (f - half_f, r - half_r, u1 - 0.052), (f + half_f, r + half_r, u1 - 0.045))


# ----------------------------------------------------------------------------------------------
# Walls.
# ----------------------------------------------------------------------------------------------

def room_bands(height, panel="interior_panel", dado=0.95):
    """The panelling of an ordinary wall, floor to ceiling: (u0, u1, slot, depth, kind)."""
    upper = min(2.02, height - 0.35)
    return [(0.0, 0.13, "metal_dark", 0.036, "trim"), (0.145, dado - 0.008, "interior_dark", 0.024, "trim"),
            (dado + 0.008, upper - 0.008, panel, 0.026, "hard"), (upper + 0.008, height - 0.015, "interior_dark", 0.022, "trim")], upper


def cut(pieces, lo, hi):
    out = []
    for a, b in pieces:
        if hi <= a or lo >= b:
            out.append((a, b))
            continue
        if lo > a:
            out.append((a, lo))
        if hi < b:
            out.append((hi, b))
    return out


def wall(origin, along, length, height, rng, openings=(), ribs=(), services=True, quiet=False, panel="interior_panel",
         bands=None, rail_u=None, rib=(0.055, 0.075), detail=True):
    """One wall. `origin` is the floor point where it starts, `along` the way it runs. `openings`
    are holes right through it, (s0, s1, u0, u1, kind): kind "door" (the door builder frames it),
    "glass" (a framed pane), "frame" (framed, left open: the far face of a pane, or an open gallery
    arch), "open" (framed, no pane of its own but shut in the collision model: the glass is in the
    hull's outer skin, see citadel_hull.build_island). Ribs are positions along it. With quiet=True
    it gets no fittings."""
    if bands is None:
        bands, rail_u = room_bands(height, panel)
    ribs = [s for s in ribs if 0.2 < s < length - 0.2 and not any(o[0] - 0.05 < s < o[1] + 0.05 for o in openings)]
    with placed(origin, forward=along):
        # The slab, in pieces round the holes.
        marks = sorted({-SLAB, length + SLAB} | {s for o in openings for s in o[:2]})
        for a, b in zip(marks, marks[1:]):
            if b - a < 0.01:
                continue
            u = -FLOOR_T
            for o in sorted((o for o in openings if o[0] - 1e-6 <= a and b <= o[1] + 1e-6), key=lambda o: o[2]):
                if o[2] - u > 0.01:
                    box((a, -SLAB, u), (b, 0.0, o[2]), "armor_dark", kind="raw")
                    cbox((a, -SLAB, u), (b, 0.0, o[2]), "wall")
                u = max(u, o[3])
            if height + 0.13 - u > 0.01:
                box((a, -SLAB, u), (b, 0.0, height + 0.13), "armor_dark", kind="raw")
                cbox((a, -SLAB, u), (b, 0.0, height + 0.13), "wall")
        # Panelling in bays between ribs and holes.
        edges = sorted({0.0, length} | set(ribs) | {s for o in openings for s in o[:2] if 0.0 < s < length})
        g = 0.012
        for a, b in zip(edges, edges[1:]):
            holes = [o for o in openings if o[0] - 1e-6 <= a and b <= o[1] + 1e-6]
            a2, b2 = a + (rib[0] if a in ribs else 0.0) + g, b - (rib[0] if b in ribs else 0.0) - g
            if b2 - a2 < 0.06:
                continue
            for u0, u1, slot, depth, kind in bands:
                pieces = [(u0, u1)]
                for o in holes:
                    pieces = cut(pieces, o[2] - 0.03, o[3] + 0.03)
                for p0, p1 in pieces:
                    if p1 - p0 > 0.05:
                        box((a2, -0.01, p0), (b2, depth, p1), slot, kind=kind)
            if not holes and detail:
                bay_detail(rng, a2, b2, height, quiet)
        for s in ribs:
            box((s - rib[0], -0.01, 0.0), (s + rib[0], rib[1], height), "metal_dark", kind="trim")
            fastener((s, rib[1], min(2.0, height - 0.4) - 0.5), (0, 1, 0), radius=0.013, slot="metal_bare")
        # Frames round windows and gallery arches; the pane itself in the middle of the bulkhead.
        for o in openings:
            if o[4] not in ("glass", "frame", "open"):
                continue
            s0, s1, u0, u1 = o[:4]
            t = 0.05
            for lo, hi in (((s0 - t, -SLAB, u0 - t), (s1 + t, 0.035, u0)), ((s0 - t, -SLAB, u1), (s1 + t, 0.035, u1 + t)),
                           ((s0 - t, -SLAB, u0), (s0, 0.035, u1)), ((s1, -SLAB, u0), (s1 + t, 0.035, u1))):
                box(lo, hi, "metal_dark", kind="trim")
            if o[4] == "glass":
                box((s0 - 0.02, -SLAB - 0.012, u0 - 0.02), (s1 + 0.02, -SLAB + 0.012, u1 + 0.02), "glass", kind="raw")
            if o[4] in ("glass", "open"):
                cbox((s0, -SLAB - 0.03, u0), (s1, -SLAB + 0.03, u1), "wall")
        # A services rail under the frieze: two conduits in clips, broken at holes.
        if services and rail_u is not None:
            blocked = sorted((o[0] - 0.05, o[1] + 0.05) for o in openings if o[2] < rail_u + 0.22 and o[3] > rail_u + 0.05)
            runs, last = [], 0.0
            for s0, s1 in blocked:
                runs.append((last, s0))
                last = max(last, s1)
            runs.append((last, length))
            for a, b in runs:
                if b - a < 0.5:
                    continue
                pipe([V(a + 0.02, 0.085, rail_u + 0.10), V(b - 0.02, 0.085, rail_u + 0.10)], 0.024, "metal_bare", n=6, kind="raw")
                pipe([V(a + 0.02, 0.070, rail_u + 0.17), V(b - 0.02, 0.070, rail_u + 0.17)], 0.016, "hull_accent", n=6, kind="raw")
                for s in [x for x in ribs if a + 0.1 < x < b - 0.1]:
                    box((s - 0.03, 0.07, rail_u + 0.05), (s + 0.03, 0.12, rail_u + 0.21), "metal_dark", kind="raw")


def door_side(name, door):
    """Which wall of room `name` a door is in, and where along that wall's own coordinate."""
    (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
    f, r, u = door["at"]
    if abs(door["through"][1]) > 0.5:
        return ("stbd" if r > (r0 + r1) / 2 else "port"), f
    return ("fwd" if f > (f0 + f1) / 2 else "aft"), r


def side_wall(name, side, rng, extra=(), ribs=(), span=None, **more):
    """One wall of a box room, with the doorways the plan gives it. `extra` adds holes
    (c0, c1, u0, u1, kind) with c along F (port and starboard walls) or R (the others) in ship
    space and u measured from the room's floor; `span` = (c0, c1) builds only that length of it."""
    (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
    (fi, ri), along = SIDES[side]
    lo, hi = (f0, f1) if side in ("port", "stbd") else (r0, r1)
    c0, c1 = span or (lo, hi)
    holes = list(extra)
    for door in DOORS.values():
        if name in door["rooms"] and door_side(name, door)[0] == side and abs(door["at"][2] - u0) < 0.01:
            c = door_side(name, door)[1]
            half = door["width"] / 2 + FRAME
            holes.append((c - half, c + half, 0.0, door.get("height", DOOR_H) + FRAME, "door"))
    holes = [h for h in holes if h[1] > c0 and h[0] < c1]
    # The wall's own coordinate s runs from its start corner.
    if side == "port":
        origin, to_s = (c0, r0, u0), (lambda c: c - c0)
    elif side == "stbd":
        origin, to_s = (c1, r1, u0), (lambda c: c1 - c)
    elif side == "aft":
        origin, to_s = (f0, c1, u0), (lambda c: c1 - c)
    else:
        origin, to_s = (f1, c0, u0), (lambda c: c - c0)
    openings = [(min(to_s(a), to_s(b)), max(to_s(a), to_s(b)), ua, ub, kind) for a, b, ua, ub, kind in holes]
    wall(origin, along, c1 - c0, u1 - u0, rng, openings, sorted(to_s(c) for c in ribs if c0 < c < c1), **more)


def room_walls(name, rng, extra=None, ribs_f=(), ribs_r=(), quiet=(), skip=(), **more):
    extra = extra or {}
    for side in SIDES:
        if side in skip:
            continue
        side_wall(name, side, rng, extra.get(side, ()), ribs_f if side in ("port", "stbd") else ribs_r, quiet=side in quiet, **more)


# ----------------------------------------------------------------------------------------------
# Doors.
# ----------------------------------------------------------------------------------------------

SIGN = {"COMBAT INFORMATION": "CIC", "STARBOARD CORRIDOR": "DECK B", "PORT CORRIDOR": "DECK B", "STARBOARD HALL": "HALL", "PORT HALL": "HALL", "AFT HALL": "LIFT",
        "STARBOARD BAYS": "BAYS", "PORT BAYS": "BAYS", "TOWER LOBBY": "TOWER", "BRIDGE DECK": "TOWER"}


def lean_text(string, origin, right, up, pixel, slot, depth=0.006):
    """Lettering as `text` draws it, but each run of pixels is a flat pyramid (6 triangles, not 12)."""
    right, up = Vector(right).normalized(), Vector(up).normalized()
    start = Vector(origin) - right * (text_width(string, pixel) / 2)
    with placed(start, forward=right, up=up):
        for index, char in enumerate(string.upper()):
            for row_number, row in enumerate(FONT.get(char, FONT[" "]).split()):
                y1 = (7 - row_number) * pixel
                column = 0
                while column < 5:
                    if row[column] != "1":
                        column += 1
                        continue
                    end = column
                    while end < 5 and row[end] == "1":
                        end += 1
                    x0, x1 = (index * 6 + column) * pixel, (index * 6 + end) * pixel
                    emit("raw", [(x0, depth, y1 - pixel), (x1, depth, y1 - pixel), (x1, depth, y1), (x0, depth, y1), ((x0 + x1) / 2, -0.01, y1 - pixel / 2)],
                         [(0, 1, 2, 3), (1, 0, 4), (2, 1, 4), (3, 2, 4), (0, 3, 4)], slot)
                    column = end


def lean_sign(string, centre, facing, pixel, slot, depth=0.006):
    lean_text(string, centre, (facing[1], -facing[0], 0.0), (0.0, 0.0, 1.0), pixel, slot, depth)


def build_door(name):
    """A doorway through a bulkhead: frame, sill, the leaf slid into its pocket, a control panel
    and a light, and the name of the room beyond on each face."""
    door = DOORS[name]
    w, h, half = door["width"] / 2, door.get("height", DOOR_H), door.get("depth", SLAB)
    wide = door["width"] > 2.5
    with placed(door["at"], forward=door["through"]), mirrored(False):
        inside = [(w, 0.0), (w, h - 0.14), (w - 0.14, h), (-w + 0.14, h), (-w, h - 0.14), (-w, 0.0)]
        outside = [(w + FRAME, 0.0), (w + FRAME, h - 0.06), (w - 0.06, h + FRAME), (-w + 0.06, h + FRAME), (-w - FRAME, h - 0.06), (-w - FRAME, 0.0)]
        depth = half + 0.045
        ring_frame([V(-depth, y, z) for y, z in outside], [V(-depth, y, z) for y, z in inside], (2 * depth, 0, 0), "metal_dark", closed=False)
        box((-half - 0.02, -w - FRAME, -FLOOR_T), (half + 0.02, w + FRAME, -0.004), "metal_dark", kind="raw")
        cbox((-half - 0.02, -w - FRAME, -0.30), (half + 0.02, w + FRAME, 0.0), "floor")
        for y0 in (-w + 0.05, w - 0.35):
            box((-half + 0.02, y0, -0.03), (half - 0.02, y0 + 0.30, 0.0), "hazard", kind="raw")
        if not wide:
            box((-0.035, w - 0.02, 0.0), (0.035, w + 0.10, h - 0.10), "metal_bare", kind="trim")
        cbox((-half, w, 0.0), (half, w + FRAME + 0.02, h + FRAME), "wall")
        cbox((-half, -w - FRAME - 0.02, 0.0), (half, -w, h + FRAME), "wall")
        cbox((-half, -w - FRAME, h), (half, w + FRAME, h + FRAME + 0.02), "wall")
        for way, beyond in ((-1, door["rooms"][1]), (1, door["rooms"][0])):
            face = way * depth
            py = -way * (w + FRAME + 0.20)                                      # the panel is on the reader's right
            box((way * half, py - 0.11, 1.12), (way * (half + 0.05), py + 0.11, 1.52), "metal_dark", kind="trim")
            box((way * (half + 0.05), py - 0.08, 1.30), (way * (half + 0.054), py + 0.08, 1.48), "screen", kind="raw")
            box((way * (half + 0.05), py - 0.07, 1.16), (way * (half + 0.056), py - 0.01, 1.22), "light_green", kind="raw")
            label = SIGN.get(LABELS[beyond], LABELS[beyond])
            lean_sign(label, (face, 0.0, h + 0.022), (way, 0, 0), 0.0145 if len(label) < 12 else 0.012, "hazard")
        lamp("cabin", "light_white", (-0.07, -min(w - 0.19, 0.38), h - 0.028), (0.07, min(w - 0.19, 0.38), h - 0.022))


# ----------------------------------------------------------------------------------------------
# Stairs.
# ----------------------------------------------------------------------------------------------

HOLE_START = 0.75           # the opening in the deck above starts this far up the flight (headroom)


def stair_hole(s):
    """The opening in the deck above a flight: (f0, f1, r0, r1)."""
    a, b = s["foot_f"] + s["way"] * HOLE_START, s["head_f"]
    return (min(a, b), max(a, b), s["r0"] - 0.03, s["r1"] + 0.03)


def build_stair(s, name, well_top, closed_side):
    """A straight flight (see citadel_plan.STAIRS): stringers, treads, handrails, the lined well
    through the deck above (from `well_top`, the ceiling of the room it starts in), and panelling that closes in the space under it on
    `closed_side` (+1 = starboard, -1 = port, 0 = neither)."""
    risers, rise, going = s["risers"], s["rise"], STAIR_GOING
    run, total = (risers - 1) * going, s["u1"] - s["u0"]
    width = s["r1"] - s["r0"]
    mid = (s["r0"] + s["r1"]) / 2
    stbd = s["way"]                                          # local R points to starboard when the flight climbs forward
    with placed((s["foot_f"], mid, s["u0"]), forward=(s["way"], 0, 0)), mirrored(False):
        h = width / 2
        for y in (-h + 0.035, h - 0.035):
            bar(V(-0.10, y, 0.02), V(run, y, total - 0.12), 0.05, 0.30, "metal_dark", kind="trim")
        for k in range(risers - 1):
            x, u = k * going, (k + 1) * rise
            box((x - 0.012, -h + 0.06, u - 0.035), (x + going + 0.02, h - 0.06, u), "floor_grate", kind="floor")
            box((x - 0.014, -h + 0.06, u - 0.012), (x + 0.03, h - 0.06, u + 0.004), "hazard", kind="raw")
            box((x + going - 0.01, -h + 0.06, u - 0.035), (x + going + 0.005, h - 0.06, u + rise - 0.035), "metal_dark", kind="raw")
        for y in (-h + 0.035, h - 0.035):
            foot, head = V(0.0, y, 0.95), V(run, y, total + 0.95)
            pipe([V(-0.05, y, 0.05), V(-0.05, y, 0.93), head + Vector((0.30, 0, 0)), head + Vector((0.30, 0, -0.95))], 0.022, "metal_bare", n=8)
            for t in (0.25, 0.5, 0.75):
                p = mix(foot, head, t)
                pipe([p, p - Vector((0, 0, 0.93))], 0.016, "metal_dark", n=6, kind="raw")
        # Collision: a ramp, and a guard along each side.
        chexa([V(0.0, -h, -0.25), V(0.0, h, -0.25), V(0.0, h, 0.0), V(0.0, -h, 0.0),
               V(run, -h, total - 0.25), V(run, h, total - 0.25), V(run, h, total), V(run, -h, total)], "floor")
        for y in (-h - 0.03, h - 0.02):
            chexa([V(0.0, y, 0.0), V(0.0, y + 0.05, 0.0), V(0.0, y + 0.05, 1.0), V(0.0, y, 1.0),
                   V(run + 0.3, y, total), V(run + 0.3, y + 0.05, total), V(run + 0.3, y + 0.05, total + 1.0), V(run + 0.3, y, total + 1.0)], "wall")
        # The space under the flight, closed in.
        if closed_side:
            y = closed_side * stbd * (h - 0.01)
            y0, y1 = sorted((y, y + closed_side * stbd * 0.04))
            prism([V(0.35, y0, 0.0), V(run, y0, 0.0), V(run, y0, total - 0.42), V(0.35, y0, 0.35 * total / run - 0.30 + 0.2)], (0, y1 - y0, 0), "interior_dark", kind="trim")
            cprism([V(0.6, -h, 0.0), V(run, -h, 0.0), V(run, -h, total - 0.3)], (0, width, 0), "prop")
        # The well through the deck above: lining round the opening.
        x0 = HOLE_START
        z0, z1 = (well_top - s["u0"], total - 0.03)
        for lo, hi in (((x0 - 0.05, -h - 0.08, z0), (x0, h + 0.08, z1)), ((x0, -h - 0.08, z0), (run, -h - 0.03, z1)), ((x0, h + 0.03, z0), (run, h + 0.08, z1)),
                       ((run + 0.03, -h - 0.08, z0), (run + 0.09, h + 0.08, total - 0.15))):
            box(lo, hi, "metal_dark", kind="trim")
            cbox(lo, hi, "wall")
    NOTES.setdefault("stairs", []).append({
        "name": name, "foot": [s["foot_f"], round(mid, 3), s["u0"]], "head": [round(s["head_f"], 3), round(mid, 3), s["u1"]], "width": round(width, 2),
        "risers": risers, "rise_m": round(rise, 3), "going_m": going, "slope_deg": round(math.degrees(math.atan2(total, run)), 1),
        "note": "modelled as steps; a ramp in the collision model"})


def rail(points, posts=1.2, height=1.02, slot="metal_bare", collide=True, mid=True):
    """A guard rail along a line of floor points: top rail, mid rail and posts."""
    pts = [Vector(p) for p in points]
    up = Vector((0, 0, height))
    pipe([pts[0]] + [p + up for p in pts] + [pts[-1]], 0.024, slot, n=8)
    if mid:
        pipe([p + up * 0.54 for p in pts], 0.016, slot, n=6, kind="raw")
    for a, b in zip(pts, pts[1:]):
        count = max(1, int(round((b - a).length / posts)))
        for i in range(1, count):
            p = a.lerp(b, i / count)
            pipe([p, p + up], 0.02, "metal_dark", n=6, kind="raw")
            box((p[0] - 0.05, p[1] - 0.05, p[2]), (p[0] + 0.05, p[1] + 0.05, p[2] + 0.02), "metal_dark", kind="raw")
        if collide:
            d = (b - a).normalized()
            side = Vector((-d[1], d[0], 0.0)) * 0.04
            chexa([a - side, a + side, a + side + up, a - side + up, b - side, b + side, b + side + up, b - side + up], "wall")


# ----------------------------------------------------------------------------------------------
# The hangar.
# ----------------------------------------------------------------------------------------------

GIRDER_F = tuple(round(HALL_F0 + 7.85 * k, 3) for k in range(-1, 14))
COLUMN_F = tuple(round(HALL_F0 + BAY_PITCH * k, 3) for k in range(0, 5))
GIRDER_LOW = HANGAR_CLEAR + 0.10


def hangar_bands():
    return [(0.0, 0.35, "metal_dark", 0.05, "trim"), (0.37, 1.30, "interior_dark", 0.03, "trim"), (1.32, 1.44, "hazard", 0.04, "trim"),
            (1.46, 4.30, "interior_panel", 0.035, "hard"), (4.32, 4.50, "metal_dark", 0.05, "trim"),
            (4.52, 7.90, "interior_panel", 0.03, "hard"), (7.92, HANGAR_SLAB_U - 0.02, "interior_dark", 0.025, "trim")]


def paint(lo, hi, slot="pad_paint", thick=0.003):
    box((lo[0], lo[1], -0.008), (hi[0], hi[1], thick), slot, kind="raw")


def deck_number(string, centre, top, size, slot="pad_paint"):
    floor_text(string, centre, top, size / 7.0, slot, depth=0.003, sink=0.008)


def bay_box(f, r):
    """The clear box of a bay: the fighter's bounds (nose forward) with BAY_CLEAR all round, as (f0, f1, r0, r1)."""
    return (f + FIGHTER["f"][0] - BAY_CLEAR, f + FIGHTER["f"][1] + BAY_CLEAR, r + FIGHTER["r"][0] - BAY_CLEAR, r + FIGHTER["r"][1] + BAY_CLEAR)


def frames(panes, u, base=0.0):
    return [(a, b, base + u[0], base + u[1], "frame") for a, b in panes]


def build_hangar(rng):
    (f0, f1), _, (u0, u1) = ROOMS["hangar"]
    deck_f0, deck_f1 = F_STERN, APRON_F
    with mirrored(False):
        # The nave's deck from the stern face to the lip of the launch apron, and its sub-floor.
        box((deck_f0, -10.65, -FLOOR_T), (F_BOW - 0.1, 10.65, -0.012), "armor_dark", kind="raw")
        cbox((deck_f0, -10.65, -0.30), (deck_f1 + 1.1, 10.65, 0.0), "floor")
        f_marks, r_marks = breaks(deck_f0, deck_f1, 2.4), breaks(-NAVE, NAVE, 2.5)
        for a0, a1 in zip(f_marks, f_marks[1:]):
            for b0, b1 in zip(r_marks, r_marks[1:]):
                box((a0 + 0.008, b0 + 0.008, -0.035), (a1 - 0.008, b1 - 0.008, 0.0), "deck_plate", kind="floor")
        # The roof slab over the nave and both bay aisles, and dark panels between the girders.
        box((f0 - SLAB, -NAVE - 0.4, u1 + 0.014), (f1 + SLAB, NAVE + 0.4, u1 + 0.16), "armor_dark", kind="raw")
        cbox((f0 - SLAB, -NAVE - 0.4, u1), (f1 + SLAB, NAVE + 0.4, u1 + 0.30), "ceiling")
        bays = [f0] + list(GIRDER_F) + [f1]
        for a0, a1 in zip(bays, bays[1:]):
            for b0, b1 in ((-9.7, -3.3), (-3.2, 3.2), (3.3, 9.7)):
                box((a0 + 0.22, b0, u1), (a1 - 0.22, b1, u1 + 0.03), "interior_dark", kind="trim")
        # Girders across the nave.
        for f in GIRDER_F:
            box((f - 0.08, -NAVE, GIRDER_LOW + 0.07), (f + 0.08, NAVE, u1 + 0.02), "metal_dark", kind="trim")
            box((f - 0.22, -NAVE, GIRDER_LOW), (f + 0.22, NAVE, GIRDER_LOW + 0.07), "metal_dark", kind="hard")
            for r in (-7.5, -2.5, 2.5, 7.5):
                box((f - 0.10, r - 0.05, GIRDER_LOW + 0.07), (f + 0.10, r + 0.05, u1), "metal_dark", kind="raw")
        # Lights: two rows of long fittings between the girders, the length of the nave.
        for a0, a1 in zip(bays, bays[1:]):
            fm, length = (a0 + a1) / 2, min(a1 - a0 - 1.6, 4.4)
            if length < 1.0:
                continue
            for r in (-5.6, 5.6):
                box((fm - length / 2 - 0.08, r - 0.30, u1 - 0.16), (fm + length / 2 + 0.08, r + 0.30, u1 + 0.01), "metal_dark", kind="trim")
                lamp("hangar", "light_white", (fm - length / 2, r - 0.22, u1 - 0.17), (fm + length / 2, r + 0.22, u1 - 0.16))
        # Services under the roof along the centreline: a duct and two pipe runs.
        box((f0 + 1.0, -0.55, u1 - 0.62), (f1 - 1.0, 0.55, u1 - 0.22), "interior_dark", kind="hard")
        pipe([V(f0 + 0.6, 0.85, u1 - 0.38), V(f1 - 0.6, 0.85, u1 - 0.38)], 0.09, "metal_bare", n=8)
        pipe([V(f0 + 0.6, -0.85, u1 - 0.38), V(f1 - 0.6, -0.85, u1 - 0.38)], 0.07, "hull_accent", n=8)
        for f in GIRDER_F:
            box((f + 0.30, -1.0, u1 - 0.68), (f + 0.40, 1.0, u1), "metal_dark", kind="raw")
    with mirrored(True):
        # The bay aisle (starboard; mirrored): deck, roof, the colonnade and its beam, girders, lights.
        a_f0, a_f1 = HALL_F0, HALL_F1
        box((a_f0 - SLAB, NAVE, -FLOOR_T), (a_f1 + SLAB, HALL_R + SLAB, -0.012), "armor_dark", kind="raw")
        cbox((a_f0 - SLAB, NAVE, -0.30), (a_f1 + SLAB, HALL_R + SLAB, 0.0), "floor")
        f_marks, r_marks = breaks(a_f0, a_f1, 2.4), breaks(NAVE, HALL_R, 2.5)
        for a0, a1 in zip(f_marks, f_marks[1:]):
            for b0, b1 in zip(r_marks, r_marks[1:]):
                box((a0 + 0.008, b0 + 0.008, -0.035), (a1 - 0.008, b1 - 0.008, 0.0), "deck_plate", kind="floor")
        box((a_f0 - SLAB, NAVE + 0.4, u1 + 0.014), (a_f1 + SLAB, HALL_R + SLAB, u1 + 0.16), "armor_dark", kind="raw")
        cbox((a_f0 - SLAB, NAVE + 0.4, u1), (a_f1 + SLAB, HALL_R + SLAB, u1 + 0.30), "ceiling")
        box((a_f0, NAVE, GIRDER_LOW), (a_f1, NAVE + COLUMN, u1 + 0.02), "metal_dark", kind="hard")             # the colonnade's beam
        box((a_f0, NAVE - 0.01, GIRDER_LOW + 0.1), (a_f1, NAVE, GIRDER_LOW + 0.3), "hazard", kind="raw")
        cbox((a_f0, NAVE, GIRDER_LOW), (a_f1, NAVE + COLUMN, u1), "ceiling")
        for k, f in enumerate(COLUMN_F):
            a, b = f - COLUMN / 2, f + COLUMN / 2
            if k in (0, len(COLUMN_F) - 1):
                a, b = (f, f + COLUMN / 2) if k == 0 else (f - COLUMN / 2, f)
            box((a, NAVE, 0.0), (b, NAVE + COLUMN, GIRDER_LOW), "interior_panel", kind="hard")
            box((a - 0.06, NAVE - 0.06, 0.0), (b + 0.06, NAVE + COLUMN + 0.06, 0.45), "metal_dark", kind="hard")
            box((a - 0.03, NAVE - 0.03, 1.32), (b + 0.03, NAVE + COLUMN + 0.03, 1.44), "hazard", kind="trim")
            box((a - 0.05, NAVE - 0.05, GIRDER_LOW - 0.35), (b + 0.05, NAVE + COLUMN + 0.05, GIRDER_LOW), "metal_dark", kind="hard")
            cbox((a - 0.06, NAVE - 0.06, 0.0), (b + 0.06, NAVE + COLUMN + 0.06, GIRDER_LOW), "wall")
        for f in GIRDER_F:
            if a_f0 + 0.5 < f < a_f1 - 0.5:
                box((f - 0.08, NAVE + COLUMN, GIRDER_LOW + 0.07), (f + 0.08, HALL_R, u1 + 0.02), "metal_dark", kind="trim")
                box((f - 0.22, NAVE + COLUMN, GIRDER_LOW), (f + 0.22, HALL_R, GIRDER_LOW + 0.07), "metal_dark", kind="hard")
        cells = [g for g in GIRDER_F if a_f0 - 0.1 < g < a_f1 + 0.1]
        for a0, a1 in zip(cells, cells[1:]):
            fm = (a0 + a1) / 2
            box((a0 + 0.22, NAVE + COLUMN + 0.1, u1), (a1 - 0.22, HALL_R - 0.1, u1 + 0.03), "interior_dark", kind="trim")
            box((fm - 2.1, 13.5, u1 - 0.16), (fm + 2.1, 14.1, u1 + 0.01), "metal_dark", kind="trim")
            lamp("hangar", "light_white", (fm - 2.0, 13.58, u1 - 0.17), (fm + 2.0, 14.02, u1 - 0.16))
    # Walls. The nave has walls only forward and aft of the bay aisles; each aisle has three.
    ribs = sorted({round(f, 3) for f in breaks(f0, f1, 3.925)[1:-1]} | set(GIRDER_F))
    common = dict(bands=hangar_bands(), rail_u=None, services=False, detail=False, rib=(0.12, 0.16))
    side_f = HALL_WINDOWS
    side_wall("hangar", "port", rng, frames(side_f, HALL_WINDOW_U) + frames(FC_SIDE_WINDOWS, FC_WINDOW_U, DECK_M) + frames(GALLERY_WINDOWS, FC_WINDOW_U, DECK_M),
              ribs, span=(HALL_F1, f1), **common)
    # (The starboard wall has the archway into the vehicle hall in it: the roadway's width and 5 cm each side, the hall's height.)
    side_wall("hangar", "stbd", rng, frames(HALL_WINDOWS_STBD, HALL_WINDOW_U) + [(ROAD_F[0] - 0.05, ROAD_F[1] + 0.05, 0.0, VHALL_U, "door")], ribs, span=(HALL_F1, f1), **common)
    side_wall("hangar", "port", rng, (), ribs, span=(f0, HALL_F0), **common)
    side_wall("hangar", "stbd", rng, (), ribs, span=(f0, HALL_F0), **common)
    r_ribs = [NAVE + 3.7]
    for name, s in (("bay_port", -1), ("bay_stbd", 1)):
        outer, inner = ("port", "stbd") if s < 0 else ("stbd", "port")
        side_wall(name, outer, rng, (), ribs, **common)
        side_wall(name, "aft", rng, (), [s * r for r in r_ribs], **common)
        side_wall(name, "fwd", rng, frames(FC_AFT_WINDOWS, FC_WINDOW_U, DECK_M) if s < 0 else (), [s * r for r in r_ribs], **common)
    with mirrored(False):
        for name in MOUTH:
            build_mouth(name)
        build_approach(rng)
        hangar_markings()
        hangar_fittings(rng)


def build_mouth(name):
    """One of the hangar's two mouths: the frame's liner, the door's track, the glowing rim of the
    atmosphere field with its emitters, the threshold, and the signal lights inside."""
    m = MOUTH[name]
    way = m["way"]
    top = HANGAR_CLEAR
    xd = abs(m["door_f"] - m["f_in"])                       # the door's middle, measured out from the hangar's end
    xf = abs(m["field_f"] - m["f_in"])
    depth = abs(m["f_out"] - m["f_in"])
    d0, d1 = xd - DOOR_LEAF_T / 2 - 0.05, xd + DOOR_LEAF_T / 2 + 0.05
    with placed((m["f_in"], 0.0, 0.0), forward=(way, 0, 0)), mirrored(True):
        side = 1.0 if way > 0 else -1.0                      # local +R is ship starboard only when the frame faces forward
        for x0, x1 in ((0.0, d0), (d1, depth)):
            box((x0, side * (NAVE - 0.05), 0.0), (x1, side * (NAVE + 0.02), top), "hull_secondary", kind="plate")          # jamb liner
            box((x0, 0.0, top - 0.05), (x1, side * NAVE, top + 0.02), "hull_secondary", kind="plate")                      # lintel liner
            box((x0, 0.0, -0.035), (x1, side * NAVE, 0.0), "metal_dark", kind="floor")                                     # threshold
        box((d0, side * NAVE, 0.0), (d1, side * (NAVE + 0.10), top), "armor_dark", kind="raw")                             # the door's slot
        box((d0, 0.0, top), (d1, side * NAVE, top + 0.10), "armor_dark", kind="raw")
        box((d0, 0.0, -0.05), (d1, side * NAVE, -0.012), "armor_dark", kind="raw")                                         # the track in the deck
        for x in (d0 + 0.08, d1 - 0.12):
            box((x, 0.0, -0.03), (x + 0.04, side * NAVE, 0.0), "metal_bare", kind="raw")
        for k in range(8):                                                                                                   # hazard blocks up the jamb
            box((0.02, side * (NAVE - 0.056), 0.3 + k * 0.9), (d0 - 0.02, side * (NAVE - 0.05), 0.75 + k * 0.9), "hazard", kind="raw")
        # The field's rim: glowing strips up the jamb, along the lintel and across the threshold, between emitters.
        lamp("field_rim", "field_glow", (xf - 0.09, side * (NAVE - 0.07), 0.3), (xf + 0.09, side * (NAVE - 0.05), top - 0.3))
        marks = breaks(0.0, NAVE, 2.5)
        for a, b in zip(marks, marks[1:]):
            lamp("field_rim", "field_glow", (xf - 0.09, side * (a + 0.3), top - 0.07), (xf + 0.09, side * (b - 0.3), top - 0.05))
            box((xf - 0.09, side * (a + 0.3), -0.02), (xf + 0.09, side * (b - 0.3), 0.004), "field_glow", kind="raw")
        for r in marks[1:]:
            box((xf - 0.26, side * (r - 0.3), top - 0.16), (xf + 0.26, side * min(r + 0.3, NAVE), top - 0.05), "metal_dark", kind="hard")
            box((xf - 0.24, side * (r - 0.3), -0.02), (xf + 0.24, side * min(r + 0.3, NAVE), 0.006), "metal_dark", kind="raw")
        for u in breaks(1.0, top - 1.0, 2.0):
            box((xf - 0.26, side * (NAVE - 0.16), u - 0.3), (xf + 0.26, side * (NAVE - 0.05), u + 0.3), "metal_dark", kind="hard")
        # Signals inside, over the mouth: red, amber, green, facing down the hangar.
        box((-0.30, side * 3.2, top + 0.15), (-0.02, side * 5.6, top + 0.85), "metal_dark", kind="hard")
        for k, slot in enumerate(("light_red", "hazard", "light_green")):
            c = 3.7 + k * 0.7
            cyl((-0.30, side * c, top + 0.5), (-0.32, side * c, top + 0.5), 0.24, slot, n=12, kind="raw")
        note_light("launch_signal" if name == "bow" else "recovery_signal", (-0.32, side * 4.4, top + 0.5))
    centre = [round((m["f_in"] + m["f_out"]) / 2, 3), 0.0, round(top / 2, 3)]
    NOTES.setdefault("deck_openings", []).append({
        "name": name, "use": "launch" if name == "bow" else "recovery", "centre": centre, "at": centre, "normal": [float(way), 0.0, 0.0], "out": [float(way), 0.0, 0.0],
        "width": 2 * NAVE, "height": top, "field_f": m["field_f"], "door_f": m["door_f"], "door_drive": "hangar_" + name,
        "note": "a mouth %.0f m wide from the deck (u = 0) to the lintel; the rim of the atmosphere field glows (slot field_glow) at f = field_f; "
                "its armoured door is two leaves that part sideways (moving parts, modelled open: drive %s)" % (2 * NAVE, "hangar_" + name)})


def build_approach(rng):
    """The roofed approach astern of the recovery mouth, and the launch apron ahead of the bow mouth."""
    import citadel_hull as hull
    a0, a1 = F_STERN, MOUTH["stern"]["f_out"]
    how = dict(hull.MID)
    with mirrored(True):
        hull.skin([V(a0, APPROACH_HALF, 0.0), V(a1, APPROACH_HALF, 0.0), V(a1, APPROACH_HALF, APPROACH_U), V(a0, APPROACH_HALF, APPROACH_U)], (0, -1, 0), rng, "hull_secondary", **how)
        hull.skin([V(a0, 0.0, APPROACH_U), V(a1, 0.0, APPROACH_U), V(a1, APPROACH_HALF, APPROACH_U), V(a0, APPROACH_HALF, APPROACH_U)], (0, 0, -1), rng, "armor_dark", **how)
        for f in breaks(a0 + 1.5, a1 - 1.5, 3.0):                       # approach lights down both walls, and a hazard band at the stern face
            box((f - 0.5, APPROACH_HALF - 0.14, 4.0), (f + 0.5, APPROACH_HALF - 0.05, 4.3), "metal_dark", kind="hard")
            lamp("approach", "light_green", (f - 0.4, APPROACH_HALF - 0.16, 4.06), (f + 0.4, APPROACH_HALF - 0.14, 4.24))
        box((a0 + 0.02, APPROACH_HALF - 0.12, 0.0), (a0 + 0.6, APPROACH_HALF - 0.05, APPROACH_U), "hazard", kind="plate")
        for a, b in ((a0, a1), (F_BOW, APRON_F)):                       # edge strips where the deck is wider than the nave
            box((a, NAVE, -0.035), (b, 10.56, 0.0), "metal_dark", kind="floor")
    with mirrored(False):
        with placed((APRON_F - 0.6, -10.5, 0.0)):
            stripes(0.6, 21.0, thick=0.003, pitch=0.7, sink=0.008)
        with placed((a0 + 0.1, -10.5, 0.0)):
            stripes(0.6, 21.0, thick=0.003, pitch=0.7, sink=0.008)


def hangar_markings():
    """Paint on the deck: the runway, the bays, the taxi lines, the foul lines at both mouths."""
    f0, f1 = F_STERN + 1.0, APRON_F - 1.0
    for f in breaks(f0, f1, 6.0)[:-1]:                                  # the runway's centre line
        paint((f + 1.5, -0.12), (f + 4.5, 0.12))
    for s in (-1, 1):
        r = s * RUNWAY_HALF
        paint((HANGAR_F0 + 0.5, r - 0.09), (HANGAR_F1 - 0.5, r + 0.09))
        for k in range(4):                                              # threshold bars inside each mouth
            c = s * (1.0 + k * 1.15)
            paint((HANGAR_F1 - 5.0, c - 0.35), (HANGAR_F1 - 1.6, c + 0.35))
            paint((HANGAR_F0 + 1.6, c - 0.35), (HANGAR_F0 + 5.0, c + 0.35))
    for f in (HANGAR_F1 - 1.2, HANGAR_F0 + 0.7):                        # the foul lines
        with placed((f, -NAVE + 0.1, 0.0)):
            stripes(0.5, 2 * NAVE - 0.2, thick=0.003, pitch=0.6, sink=0.008)
    deck_number("01", (HANGAR_F1 - 9.0, 0.0, 0.0), (1, 0, 0), 2.2)
    for arrow_f in (-50.0, -30.0, -10.0, 10.0, 30.0, 50.0):             # arrows down the runway: the way the traffic flows
        prism([V(arrow_f, -1.5, -0.008), V(arrow_f + 1.4, 0.0, -0.008), V(arrow_f, 1.5, -0.008), V(arrow_f, 1.05, -0.008), V(arrow_f + 0.9, 0.0, -0.008), V(arrow_f, -1.05, -0.008)],
              (0, 0, 0.011), "hazard", kind="raw")
    w = 0.14
    for name, f, r in bay_list():
        s = 1 if r > 0 else -1
        a0, a1, b0, b1 = bay_box(f, r)
        a0, a1 = a0 + 0.15, a1 - 0.15
        b0, b1 = (b0 + 0.05, b1 - 0.25) if s > 0 else (b0 + 0.25, b1 - 0.05)
        for c0, c1 in ((a0, a0 + 2.6), (a1 - 2.6, a1)):                 # the bay's outline, broken at the corners into brackets
            paint((c0, b0), (c1, b0 + w))
            paint((c0, b1 - w), (c1, b1))
        for c0, c1 in ((b0, b0 + 2.6), (b1 - 2.6, b1)):
            paint((a0, c0), (a0 + w, c1))
            paint((a1 - w, c0), (a1, c1))
        for along, across in ((1.05, 0.0), (-3.55, -1.34), (-3.55, 1.34)):   # where the wheels go
            cf, cr = f + along, r + across
            paint((cf - 0.55, cr - 0.55), (cf + 0.55, cr - 0.47), "hazard")
            paint((cf - 0.55, cr + 0.47), (cf + 0.55, cr + 0.55), "hazard")
            paint((cf - 0.55, cr - 0.47), (cf - 0.47, cr + 0.47), "hazard")
            paint((cf + 0.47, cr - 0.47), (cf + 0.55, cr + 0.47), "hazard")
        # The taxi line: from the bay's middle straight inboard to the runway, with chevrons pointing in.
        inner = s * (RUNWAY_HALF + 0.3)
        paint((f - 0.08, min(r, inner)), (f + 0.08, max(r, inner)))
        for k in range(2):
            c = s * (RUNWAY_HALF + 1.2 + k * 0.7)
            prism([V(f - 0.8, c, -0.008), V(f, c - s * 0.5, -0.008), V(f + 0.8, c, -0.008), V(f + 0.8, c + s * 0.18, -0.008), V(f, c - s * 0.32, -0.008), V(f - 0.8, c + s * 0.18, -0.008)],
                  (0, 0, 0.011), "hazard", kind="raw")
        number = name.split("_")[1]
        deck_number(number, (f + 6.3, s * (RUNWAY_HALF + 1.6), 0.0), (0, -s, 0), 1.3)
        lean_text(number, (f + 6.4, s * (HALL_R - 0.04), 5.0), (-s, 0, 0), (0, 0, 1), 0.2, "pad_paint")
        for along in (-5.4, -1.6, 2.2, 5.2):                            # tie-downs
            for across in (-3.9, 3.9):
                c = Vector((f + along, r + across, 0.0))
                cyl(c + Vector((0, 0, -0.03)), c + Vector((0, 0, 0.002)), 0.16, "metal_dark", n=8, kind="raw")
                bar(c - Vector((0.13, 0, -0.003)), c + Vector((0.13, 0, 0.003)), 0.03, 0.006, "metal_bare", kind="raw")
    for s in (-1, 1):                                                   # walkways along the aisles' outer walls
        r = s * (HALL_R - 0.9)
        paint((HALL_F0 + 0.3, r - 0.05), (HALL_F1 - 0.3, r + 0.05), "hazard")


def hangar_fittings(rng):
    """What hangs on the hangar's walls: floodlights, status boards, fire points, lettering."""
    for s in (-1, 1):
        for f in (HALL_F0 + 7.85 + k * BAY_PITCH for k in range(4)):
            with placed((f, s * (HALL_R - 0.04), 0.0), forward=(-s, 0, 0)):
                box((-0.6, 0.0, 1.5), (0.6, 0.07, 2.3), "metal_dark", kind="hard")
                box((-0.54, 0.07, 1.68), (0.54, 0.075, 2.24), "screen", kind="raw")
                box((0.2, 0.07, 1.54), (0.54, 0.076, 1.64), "hazard", kind="raw")
        for f in (HALL_F0 + k * BAY_PITCH for k in (1, 2, 3)):
            with placed((f, s * (HALL_R - 0.04), 0.0), forward=(-s, 0, 0)):
                box((-0.32, 0.0, 0.55), (0.32, 0.18, 1.75), "hull_accent", kind="hard")
                cyl((0.0, 0.18, 0.9), (0.0, 0.23, 0.9), 0.17, "metal_dark", n=12)
                box((-0.36, 0.0, 1.85), (0.36, 0.03, 2.05), "hazard", kind="raw")
        # Floodlights high on the aisles' outer walls, angled down at the bays.
        for f in BAY_F:
            with placed((f, s * (HALL_R - 0.05), 7.2), forward=(0, -s, -0.5)):
                box((0.0, -0.5, -0.2), (0.2, 0.5, 0.2), "metal_dark", kind="hard")
                box((0.2, -0.44, -0.15), (0.21, 0.44, 0.15), "light_white", kind="raw")
            note_light("hangar_flood", (f, s * (HALL_R - 0.3), 7.1), both_sides=False)
    lean_text("FLIGHT CONTROL", (HALL_F1 - 0.04, -14.0, DECK_M + 0.42), (0, 1, 0), (0, 0, 1), 0.06, "pad_paint")
    lean_text("CITADEL", (HALL_F1 - 0.04, 13.7, 5.6), (0, 1, 0), (0, 0, 1), 0.16, "hull_accent")
    lean_text("READY ROOM", (HALL_F1 - 0.04, -15.5, 2.7), (0, 1, 0), (0, 0, 1), 0.04, "pad_paint")
    lean_text("VEHICLE DECK", (HALL_F1 - 0.04, 11.5, 2.7), (0, 1, 0), (0, 0, 1), 0.04, "pad_paint")
    NOTES["carts"] = []


# ----------------------------------------------------------------------------------------------
# The rooms.
# ----------------------------------------------------------------------------------------------

def line_room(name, rng, tile=2.0, margin=0.0, panel="interior_panel", ceil_slot="interior_panel", floor_holes=(), ceil_holes=(), extra=None,
              quiet=(), rows=(0.5,), rib_step=3.0, services=False, light=1.2, slot="floor_grate", skip=(), detail=True, every=1):
    """Floor, ceiling with beams and lights, and the walls of a box room."""
    (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
    ribs_f, ribs_r = breaks(f0, f1, rib_step)[1:-1], breaks(r0, r1, rib_step)[1:-1]
    floor(name, holes=floor_holes, tile=tile, margin=margin, slot=slot)
    marks = [f0] + ribs_f + [f1]
    lights = [((a + b) / 2, r0 + (r1 - r0) * t, min(light, b - a - 0.4), "f") for i, (a, b) in enumerate(zip(marks, marks[1:])) if i % every == 0 for t in rows]
    ceiling(name, holes=ceil_holes, beams=ribs_f, lights=lights, slot=ceil_slot, panel=3.0)
    room_walls(name, rng, extra=extra, ribs_f=ribs_f, ribs_r=ribs_r, quiet=quiet, panel=panel, services=services, skip=skip, detail=detail)


def lift_hole(name, pad=0.0):
    (a0, a1), (b0, b1) = LIFTS[name]["shaft"]
    return (a0 - pad, a1 + pad, b0 - pad, b1 + pad)


def lift_opening(name):
    """The hole a lift's landing door makes in the wall of the room outside it: (c0, c1, u0, u1, kind)."""
    f, r = lift_door_centre(name)
    c = f if abs(LIFTS[name]["door"][1]) > 0.5 else r
    half = LIFT_DOOR_W / 2 + FRAME
    return [(c - half, c + half, 0.0, LIFT_DOOR_H + FRAME, "door")]


def build_nose():
    """The floor and ceiling of the bridge's faceted nose, forward of the bridge's box."""
    import citadel_hull as hull
    d = DECK_D
    f_box = ROOMS["bridge"][0][1]
    low = [V(f_box - 0.02, 4.7, 0), V(NOSE_F + 0.5, NOSE_HALF + 0.35, 0), V(NOSE_F + 0.5, -NOSE_HALF - 0.35, 0), V(f_box - 0.02, -4.7, 0)]
    lift = lambda pts, u: [Vector((p[0], p[1], u)) for p in pts]
    prism(lift(low, d - FLOOR_T), (0, 0, FLOOR_T - 0.012), "armor_dark", kind="raw")
    cprism(lift(low, d - 0.30), (0, 0, 0.30), "floor")
    tile = [V(f_box + 0.01, 4.42, 0), V(NOSE_F - 0.08, NOSE_HALF - 0.06, 0), V(NOSE_F - 0.08, -NOSE_HALF + 0.06, 0), V(f_box + 0.01, -4.42, 0)]
    prism(lift(tile, d - 0.035), (0, 0, 0.035), "floor_grate", kind="floor")
    high = [V(f_box - 0.02, 4.7, 0), V(NOSE_F + 0.3, NOSE_HALF + 0.3, 0), V(NOSE_F + 0.3, -NOSE_HALF - 0.3, 0), V(f_box - 0.02, -4.7, 0)]
    prism(lift(high, d + ROOM_H + 0.014), (0, 0, 0.12), "armor_dark", kind="raw")
    cprism(lift(high, d + ROOM_H), (0, 0, 0.25), "ceiling")
    top = hull.nose_line(ROOM_H, -0.04)
    panel_pts = [V(f_box + 0.01, 4.4, 0), V(top[1][0], top[1][1], 0), V(top[2][0], top[2][1], 0), V(f_box + 0.01, -4.4, 0)]
    prism(lift(panel_pts, d + ROOM_H), (0, 0, 0.03), "interior_dark", kind="trim")


def build_rooms():
    rng = random.Random(21)
    with section("hangar"):
        build_hangar(rng)
    glass = lambda panes, u: [(a, b, u[0], u[1], "glass") for a, b in panes]
    hole = {name: stair_hole(s) for name, s in STAIRS.items()}
    dark = dict(panel="interior_dark", ceil_slot="interior_dark")
    with mirrored(False):
        with section("deck_a"):
            line_room("hall_port", rng, extra={"stbd": glass(HALL_WINDOWS, HALL_WINDOW_U), "port": lift_opening("lift_fwd")}, every=2)
            line_room("hall_stbd", rng, extra={"port": glass(HALL_WINDOWS_STBD, HALL_WINDOW_U)}, every=2)
            line_room("hall_aft", rng, extra={"stbd": lift_opening("lift_aft")})
            line_room("ready_room", rng, rows=(0.3, 0.7))
            line_room("stair_a", rng, ceil_holes=[hole["main_lower"]], **dark)
            line_room("armoury", rng, **dark)
            line_room("workshop", rng, slot="deck_plate", **dark)
            line_room("sick_bay", rng, rows=(0.3, 0.7))
        with section("deck_m"):
            line_room("flight_control", rng, extra={"stbd": glass(FC_SIDE_WINDOWS, FC_WINDOW_U), "aft": glass(FC_AFT_WINDOWS, FC_WINDOW_U)}, ceil_slot="interior_dark", rows=(0.35, 0.75))
            line_room("gallery", rng, extra={"stbd": glass(GALLERY_WINDOWS, FC_WINDOW_U), "port": lift_opening("lift_fwd")}, every=2)
            line_room("stair_m", rng, floor_holes=[hole["main_lower"]], ceil_holes=[hole["main_upper"]], **dark)
        with section("deck_b"):
            line_room("corridor_port", rng, extra={"port": lift_opening("lift_fwd")}, every=2)
            line_room("corridor_stbd", rng, extra={"stbd": lift_opening("lift_aft")}, every=2)
            line_room("stair_b", rng, floor_holes=[hole["main_upper"]], **dark)
            for name in ("quarters_port", "quarters_stbd", "mess", "briefing"):
                line_room(name, rng, rows=(0.3, 0.7), every=2)
            line_room("cic", rng, rows=(0.3, 0.7), every=2, **dark)
            line_room("cross_port", rng)
            line_room("cross_stbd", rng)
            line_room("lobby_b", rng, ceil_holes=[hole["tower_lower"], lift_hole("lift_bridge")], rows=(0.75,))
        with section("engineering_shell"):
            line_room("engineering", rng, tile=2.0, rows=(0.15, 0.5, 0.85), rib_step=2.6, light=1.0, **dark)
        with section("tower_rooms"):
            line_room("tower_hall", rng, floor_holes=[hole["tower_lower"], lift_hole("lift_bridge")], ceil_holes=[hole["tower_upper"], lift_hole("lift_bridge")], rows=(0.75,))
            line_room("tower_landing", rng, floor_holes=[hole["tower_upper"], lift_hole("lift_bridge")], rows=(0.75,), **dark)
            line_room("bridge", rng, extra={"port": glass(BRIDGE_SIDE, BRIDGE_WIN_U), "stbd": glass(BRIDGE_SIDE, BRIDGE_WIN_U)}, skip=("fwd",), rows=(0.2, 0.8), rib_step=2.45, **dark)
            build_nose()
        with section("vehicle_hall"):
            import citadel_landing
            citadel_landing.build_hall(rng)
        with section("doors"):
            for name in DOORS:
                build_door(name)
        with section("stairs"):
            build_stair(S1, "main_lower", ROOMS["stair_a"][2][1], -1)
            build_stair(S2, "main_upper", ROOMS["stair_m"][2][1], -1)
            build_stair(T1, "tower_lower", ROOMS["lobby_b"][2][1], 1)
            build_stair(T2, "tower_upper", ROOMS["tower_hall"][2][1], 1)
            m, b, c, d = DECK_M, DECK_B, DECK_C, DECK_D
            # Deck M: a partition between the lower flight's well and the upper flight, and a rail across the well's low end.
            lo, hi = (S1["foot_f"] - 0.2, S2["r1"] + 0.04, m), (S1["head_f"], S1["r0"] - 0.04, m + ROOM_H)
            box(lo, hi, "interior_panel", kind="hard")
            cbox(lo, hi, "wall")
            h1, h2, h3, h4 = hole["main_lower"], hole["main_upper"], hole["tower_lower"], hole["tower_upper"]
            rail([V(h1[0] - 0.06, S1["r0"], m), V(h1[0] - 0.06, S1["r1"] + 0.05, m)])
            # Deck B: a rail round the upper flight's well.
            rail([V(h2[1] + 0.07, h2[2], b), V(h2[1] + 0.07, h2[3] + 0.07, b), V(h2[0] + 0.1, h2[3] + 0.07, b)])
            # Deck C and deck D: rails round the tower's two wells.
            rail([V(h3[0] + 0.1, h3[3] + 0.07, c), V(h3[1] + 0.07, h3[3] + 0.07, c), V(h3[1] + 0.07, h3[2], c)])
            rail([V(h4[1] - 0.1, h4[3] + 0.07, d), V(h4[0] - 0.07, h4[3] + 0.07, d), V(h4[0] - 0.07, h4[2] - 0.07, d), V(h4[1] - 0.1, h4[2] - 0.07, d)])
