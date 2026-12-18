"""Lines the Bastion's rooms: floors, ceilings, walls with their ribs and panels, the doors between
them, the two stairs and the hangar itself (deck, roof girders, markings, the doorway to space).

Every room is a box inside the hull (carrier_plan.ROOMS gives the clear space). Each has a
sub-floor with floor plates on it, wall slabs with panelling between structural ribs, and a
ceiling slab with panels, beams and light fittings. Walls are built in their own frame: local F
runs along the wall, local R is the depth out into the room, local U is up. A wall may have
holes right through it: doorways, glazed windows, open (unglazed) gallery openings.
"""

from carrier_kit import *                                        # noqa: F401,F403
from carrier_plan import *                                       # noqa: F401,F403

FLOOR_T = 0.16              # the sub-floor reaches this far below the walking surface
FRAME = 0.14                # width of a door frame
# side: (which corner the wall starts from, the way it runs); the room is on the wall's local +R side.
SIDES = {"aft": ((0, 1), (0.0, -1.0, 0.0)), "fwd": ((1, 0), (0.0, 1.0, 0.0)), "port": ((0, 0), (1.0, 0.0, 0.0)), "stbd": ((1, 1), (-1.0, 0.0, 0.0))}

# The windows of flight control and the openings of the gallery, in the wall between the spine and
# the hangar: (f0, f1). Heights are measured from deck B.
FC_WINDOWS = [(-17.25 + k * 2.45, -15.05 + k * 2.45) for k in range(6)]
FC_WINDOW_U = (0.95, 2.30)
GALLERY_OPENINGS = [(-0.9 + k * 2.45, 1.35 + k * 2.45) for k in range(4)]
GALLERY_OPENING_U = (1.05, 2.40)


def floor(name, holes=(), tile=1.25, margin=0.45, slot="floor_grate", edge="interior_dark", gap=0.005):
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
        spans = ((r0, r1),) if not any(h[0] < f < h[1] for h in holes) else [(b0, b1) for a0, a1, b0, b1 in rects_minus(f - 0.01, f + 0.01, r0, r1, [h for h in holes if h[0] < f < h[1]])]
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
    hull's outer skin, see carrier_hull.build_island). Ribs are positions along it. With quiet=True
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


def room_walls(name, rng, extra=None, ribs_f=(), ribs_r=(), quiet=(), services=True, skip=(), panel="interior_panel", **more):
    """The four walls of a box room, with the doorways the plan gives it. `extra` adds holes per
    side: {side: [(c0, c1, u0, u1, kind)]} with c along F (port and starboard walls) or R (the
    others) in ship space and u measured from the room's floor."""
    (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
    height = u1 - u0
    extra = extra or {}
    for side, ((fi, ri), along) in SIDES.items():
        if side in skip:
            continue
        origin = ((f0, f1)[fi], (r0, r1)[ri], u0)
        holes = list(extra.get(side, ()))
        for door in DOORS.values():
            if name in door["rooms"] and door_side(name, door)[0] == side and abs(door["at"][2] - u0) < 0.01:
                c = door_side(name, door)[1]
                half = door["width"] / 2 + FRAME
                holes.append((c - half, c + half, 0.0, door.get("height", DOOR_H) + FRAME, "door"))
        to_s = {"port": lambda c: c - f0, "stbd": lambda c: f1 - c, "aft": lambda c: r1 - c, "fwd": lambda c: c - r0}[side]
        openings = [(min(to_s(c0), to_s(c1)), max(to_s(c0), to_s(c1)), a, b, kind) for c0, c1, a, b, kind in holes]
        if side in ("port", "stbd"):
            length, ribs = f1 - f0, [to_s(f) for f in ribs_f]
        else:
            length, ribs = r1 - r0, [to_s(r) for r in ribs_r]
        wall(origin, along, length, height, rng, openings, sorted(ribs), services=services, quiet=side in quiet, panel=panel, **more)


# ----------------------------------------------------------------------------------------------
# Doors.
# ----------------------------------------------------------------------------------------------

def build_door(name):
    """A doorway through a bulkhead: frame, sill, the leaf slid into its pocket, controls, a light
    and the name of the room beyond on each face."""
    door = DOORS[name]
    w, h, half = door["width"] / 2, door.get("height", DOOR_H), door.get("depth", SLAB)
    wide = door["width"] > 2.5
    with placed(door["at"], forward=door["through"]), mirrored(False):
        inside = [(w, 0.0), (w, h - 0.14), (w - 0.14, h), (-w + 0.14, h), (-w, h - 0.14), (-w, 0.0)]
        outside = [(w + FRAME, 0.0), (w + FRAME, h - 0.06), (w - 0.06, h + FRAME), (-w + 0.06, h + FRAME), (-w - FRAME, h - 0.06), (-w - FRAME, 0.0)]
        depth = half + 0.045
        ring_frame([V(-depth, y, z) for y, z in outside], [V(-depth, y, z) for y, z in inside], (2 * depth, 0, 0), "metal_dark", closed=False)
        # Sill: flush with both floors, hazard-striped.
        box((-half - 0.02, -w - FRAME, -FLOOR_T), (half + 0.02, w + FRAME, -0.004), "metal_dark", kind="raw")
        cbox((-half - 0.02, -w - FRAME, -0.30), (half + 0.02, w + FRAME, 0.0), "floor")
        count = max(8, int(round(2 * w / 0.15 / 2)) * 2)
        for i in range(count):
            y0 = -w + i * 2 * w / count
            box((-half + 0.02, y0 + 0.004, -0.03), (half - 0.02, y0 + 2 * w / count - 0.004, 0.0), "hazard" if i % 2 == 0 else "metal_dark", kind="raw")
        if not wide:
            # The leaf, slid open into the wall on one side: its edge shows in the jamb.
            box((-0.035, w - 0.02, 0.0), (0.035, w + 0.10, h - 0.10), "metal_bare", kind="trim")
            box((-0.05, -w - 0.02, 0.0), (0.05, -w + 0.015, h - 0.10), "rubber", kind="raw")
        cbox((-half, w, 0.0), (half, w + FRAME + 0.02, h + FRAME), "wall")
        cbox((-half, -w - FRAME - 0.02, 0.0), (half, -w, h + FRAME), "wall")
        cbox((-half, -w - FRAME, h), (half, w + FRAME, h + FRAME + 0.02), "wall")
        for way, beyond in ((-1, door["rooms"][1]), (1, door["rooms"][0])):
            face = way * depth
            py = -way * (w + FRAME + 0.20)                                      # the panel is on the reader's right
            if not wide and not (name == "gangway" and way < 0):
                box((way * half, py - 0.11, 1.12), (way * (half + 0.05), py + 0.11, 1.52), "metal_dark", kind="trim")
                box((way * (half + 0.05), py - 0.08, 1.30), (way * (half + 0.054), py + 0.08, 1.48), "screen", kind="raw")
                box((way * (half + 0.05), py - 0.07, 1.16), (way * (half + 0.056), py - 0.01, 1.22), "light_green", kind="raw")
                box((way * (half + 0.05), py + 0.01, 1.16), (way * (half + 0.056), py + 0.07, 1.22), "metal_bare", kind="raw")
            for y in (-1, 1):
                box((face, y * (w + 0.02), 0.0), (face + way * 0.004, y * (w + FRAME - 0.02), 0.30), "hazard", kind="raw")
            sign(LABELS[beyond], (face, 0.0, h + 0.024), (way, 0, 0), 0.0135, "hazard", depth=0.005, sink=0.004)
        box((-0.10, -min(w - 0.15, 0.42), h - 0.022), (0.10, min(w - 0.15, 0.42), h + 0.01), "metal_dark", kind="raw")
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
    """A straight flight (see carrier_plan.S1): stringers, treads, handrails, the lined well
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
        for lo, hi in (((x0 - 0.05, -h - 0.08, z0), (x0, h + 0.08, z1)), ((x0, -h - 0.08, z0), (run, -h - 0.03, z1)), ((x0, h + 0.03, z0), (run, h + 0.08, z1))):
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

GIRDER_F = (-15.0, -9.0, -3.0, 3.0, 9.0, 15.0)


def hangar_bands():
    return [(0.0, 0.30, "metal_dark", 0.05, "trim"), (0.32, 1.25, "interior_dark", 0.03, "trim"), (1.27, 1.37, "hazard", 0.04, "trim"),
            (1.39, 3.05, "interior_panel", 0.035, "hard"), (3.07, 3.25, "metal_dark", 0.05, "trim"),
            (3.27, 6.0, "interior_panel", 0.03, "hard"), (6.02, HANGAR_SLAB_U - 0.02, "interior_dark", 0.025, "trim")]


def spine_wall_openings():
    """The holes in the wall between the hangar and the spine, as (f0, f1, u0, u1, kind) in ship
    space (u from deck A)."""
    holes = []
    for name, door in DOORS.items():
        if "hangar" in door["rooms"] and abs(door["through"][1]) > 0.5:
            half = door["width"] / 2 + FRAME
            holes.append((door["at"][0] - half, door["at"][0] + half, 0.0, door.get("height", DOOR_H) + FRAME, "door"))
    holes += [(a, b, DECK_B + FC_WINDOW_U[0], DECK_B + FC_WINDOW_U[1], "glass") for a, b in FC_WINDOWS]
    holes += [(a, b, DECK_B + GALLERY_OPENING_U[0], DECK_B + GALLERY_OPENING_U[1], "frame") for a, b in GALLERY_OPENINGS]
    return holes


def deck_number(string, centre, top, size, slot="pad_paint"):
    floor_text(string, centre, top, size / 7.0, slot, depth=0.003, sink=0.008)


def build_hangar(rng):
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["hangar"]
    with mirrored(False):
        # Deck: big plates. The sub-floor runs out under the door frame to the apron.
        box((f0 - SLAB, r0 - SLAB, -FLOOR_T), (f1 + SLAB, FRAME_R1, -0.012), "armor_dark", kind="raw")
        cbox((f0 - SLAB, r0 - SLAB, -0.30), (f1 + SLAB, FRAME_R1, 0.0), "floor")
        f_marks, r_marks = breaks(f0, f1, 1.82), breaks(r0, r1, 1.9)
        for a0, a1 in zip(f_marks, f_marks[1:]):
            for b0, b1 in zip(r_marks, r_marks[1:]):
                box((a0 + 0.006, b0 + 0.006, -0.035), (a1 - 0.006, b1 - 0.006, 0.0), "deck_plate", kind="floor")
        # Roof slab, panels between the girders, the girders themselves and two purlins.
        box((f0 - SLAB, r0 - SLAB, u1 + 0.014), (f1 + SLAB, FRAME_R1, u1 + 0.16), "armor_dark", kind="raw")
        cbox((f0 - SLAB, r0 - SLAB, u1), (f1 + SLAB, FRAME_R1, u1 + 0.30), "ceiling")
        bays = [f0] + list(GIRDER_F) + [f1]
        for a0, a1 in zip(bays, bays[1:]):
            for b0, b1 in zip(*(lambda m: (m, m[1:]))(breaks(r0, r1, 2.6))):
                box((a0 + 0.20, b0 + 0.02, u1), (a1 - 0.20, b1 - 0.02, u1 + 0.03), "interior_dark", kind="trim")
        low = HANGAR_CLEAR + 0.02
        for f in GIRDER_F:
            box((f - 0.07, r0, low + 0.06), (f + 0.07, r1, u1 + 0.02), "metal_dark", kind="trim")              # web
            box((f - 0.19, r0, low), (f + 0.19, r1, low + 0.06), "metal_dark", kind="hard")                    # bottom flange
            box((f - 0.19, r0, u1 - 0.05), (f + 0.19, r1, u1 + 0.01), "metal_dark", kind="trim")
            for r in breaks(r0 + 0.6, r1 - 0.6, 1.5):
                box((f - 0.085, r - 0.04, low + 0.06), (f + 0.085, r + 0.04, u1 - 0.05), "metal_dark", kind="raw")   # stiffeners
            box((f - 0.20, r0, low - 0.004), (f + 0.20, r0 + 0.9, low), "hazard", kind="raw")
            box((f - 0.20, r1 - 0.9, low - 0.004), (f + 0.20, r1, low), "hazard", kind="raw")
        for r in (0.6, 6.4):
            for a0, a1 in zip(bays, bays[1:]):
                box((a0 + (0.07 if a0 != f0 else 0.0), r - 0.06, u1 - 0.28), (a1 - (0.07 if a1 != f1 else 0.0), r + 0.06, u1 + 0.01), "metal_dark", kind="trim")
        # Lights: long fittings between the girders, three rows.
        for a0, a1 in zip(bays, bays[1:]):
            fm, length = (a0 + a1) / 2, min(a1 - a0 - 1.4, 3.6)
            for r in (-2.4, 3.5, 8.6):
                box((fm - length / 2 - 0.06, r - 0.22, u1 - 0.14), (fm + length / 2 + 0.06, r + 0.22, u1 + 0.01), "metal_dark", kind="trim")
                lamp("hangar", "light_white", (fm - length / 2, r - 0.16, u1 - 0.15), (fm + length / 2, r + 0.16, u1 - 0.14))
        # Services under the roof along the spine wall: a duct and two pipe runs on brackets.
        box((f0 + 0.4, r0 + 0.32, u1 - 0.62), (f1 - 0.4, r0 + 0.92, u1 - 0.30), "interior_dark", kind="hard")
        for f in breaks(f0 + 1.0, f1 - 1.0, 3.0):
            box((f - 0.04, r0 + 0.28, u1 - 0.66), (f + 0.04, r0 + 0.96, u1), "metal_dark", kind="raw")
        pipe([V(f0 + 0.3, r0 + 1.12, u1 - 0.40), V(f1 - 0.3, r0 + 1.12, u1 - 0.40)], 0.07, "metal_bare", n=8)
        pipe([V(f0 + 0.3, r0 + 1.30, u1 - 0.46), V(f1 - 0.3, r0 + 1.30, u1 - 0.46)], 0.05, "hull_accent", n=8)

    # Walls: the spine wall with its doors, flight control's windows and the gallery's arches; the two ends.
    height = u1 - u0
    ribs = [f for f in breaks(f0, f1, 3.03)[1:-1]]
    holes = spine_wall_openings()
    openings = [(a - f0, b - f0, c, d, kind if kind != "glass" else "frame") for a, b, c, d, kind in holes]
    common = dict(bands=hangar_bands(), rail_u=None, services=False, detail=False)
    wall((f0, r0, u0), SIDES["port"][1], f1 - f0, height, rng, openings, [f - f0 for f in ribs], rib=(0.14, 0.20), **common)
    door = DOORS["engineering"]
    half = door["width"] / 2 + FRAME
    r_ribs = [r for r in breaks(r0, r1, 3.02)[1:-1]]
    wall((f0, r1, u0), SIDES["aft"][1], r1 - r0, height, rng, [(r1 - door["at"][1] - half, r1 - door["at"][1] + half, 0.0, DOOR_H + FRAME, "door")],
         [r1 - r for r in r_ribs], rib=(0.14, 0.20), **common)
    wall((f1, r0, u0), SIDES["fwd"][1], r1 - r0, height, rng, [], [r - r0 for r in r_ribs], rib=(0.14, 0.20), **common)
    with mirrored(False):
        hangar_wall_fittings(rng)
        hangar_overhead()
        hangar_markings()
        build_doorway()


def hangar_wall_fittings(rng):
    """What hangs on the hangar's walls: bay numbers, floodlights, hose reels, fire points, cable trays."""
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["hangar"]
    face = r0 + 0.036
    # Big bay numbers on the spine wall, high up between the windows' heads and the roof would be
    # hidden by the duct: they go on the lower panel, each side of the bay's middle.
    for number, f in enumerate(BAY_F, 1):
        text(str(number), (f + 2.3, face, 1.62), (1, 0, 0), (0, 0, 1), 0.17, "pad_paint", depth=0.006, sink=0.004)
        box((f + 1.2, face - 0.004, 1.50), (f + 3.4, face + 0.004, 1.54), "pad_paint", kind="raw")
        text("BAY", (f + 2.3, face, 2.92), (1, 0, 0), (0, 0, 1), 0.035, "pad_paint", depth=0.006, sink=0.004)
    # A cable tray and a pipe along the belt at deck B's level, on the spine wall.
    for f_a, f_b in zip([f0 + 0.2] + [f + 0.14 for f in breaks(f0, f1, 3.03)[1:-1]], [f - 0.14 for f in breaks(f0, f1, 3.03)[1:-1]] + [f1 - 0.2]):
        box((f_a + 0.05, r0 + 0.05, 3.10), (f_b - 0.05, r0 + 0.19, 3.13), "metal_dark", kind="raw")
        for k, slot in enumerate(("rubber", "hull_accent", "rubber")):
            pipe([V(f_a + 0.06, r0 + 0.08 + k * 0.04, 3.15), V(f_b - 0.06, r0 + 0.08 + k * 0.04, 3.15)], 0.014, slot, n=5, kind="raw")
    # Floodlights on the end walls, and a fire point and a hose reel on each.
    for f, way in ((f0, 1), (f1, -1)):
        for r in (1.5, 7.5):
            with placed((f + way * 0.03, r, 5.25), forward=(way, 0, -0.35)):
                box((0.0, -0.36, -0.16), (0.16, 0.36, 0.16), "metal_dark", kind="hard")
                box((0.16, -0.31, -0.12), (0.168, 0.31, 0.12), "light_white", kind="raw")
            note_light("hangar_flood", (f + way * 0.2, r, 5.2), both_sides=False)
        with placed((f + way * 0.03, 9.3, 0.0), forward=(way, 0, 0)):
            box((0.0, -0.32, 0.55), (0.16, 0.32, 1.75), "hull_accent", kind="hard")
            box((0.16, -0.26, 1.20), (0.166, 0.26, 1.34), "pad_paint", kind="raw")
            cyl((0.16, 0.0, 0.86), (0.20, 0.0, 0.86), 0.16, "metal_dark", n=14)
            torus((0.20, 0.0, 0.86), (1, 0, 0), 0.13, 0.03, "rubber", n=14, m=6)
            box((0.0, -0.36, 1.85), (0.03, 0.36, 2.05), "hazard", kind="raw")
        sign("FLIGHT DECK", (f + way * 0.04, 4.6, 3.55), (way, 0, 0), 0.07, "pad_paint", depth=0.006, sink=0.004)
        sign("NO STEP BEYOND FOUL LINE", (f + way * 0.04, 8.0, 1.62), (way, 0, 0), 0.022, "hazard", depth=0.005, sink=0.004)
    sign("BASTION", (f1 - 0.04, 4.6, 4.2), (-1, 0, 0), 0.10, "hull_accent", depth=0.008, sink=0.004)
    # Status boards on the spine wall between the doors: a screen, a key pad, a phone.
    for f in (-10.6, -1.0, 7.2, 14.6):
        with on_wall((f, face, 0.0), (0, 1, 0)):
            box((-0.45, -0.01, 1.45), (0.45, 0.05, 2.15), "metal_dark", kind="hard")
            box((-0.40, 0.05, 1.62), (0.40, 0.054, 2.10), "screen", kind="raw")
            box((0.18, 0.05, 1.49), (0.40, 0.056, 1.58), "hazard", kind="raw")


def hangar_overhead():
    """Under the roof: an underslung crane on two rails, parked over the lane between bays 1 and 2,
    and a launch signal on the lintel over each bay. Nothing hangs lower than CRANE_U."""
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["hangar"]
    low = HANGAR_CLEAR + 0.02
    rails = (1.3, 6.9)
    for r in rails:
        box((f0 + 0.5, r - 0.05, low - 0.16), (f1 - 0.5, r + 0.05, low), "metal_dark", kind="trim")
        box((f0 + 0.5, r - 0.12, low - 0.19), (f1 - 0.5, r + 0.12, low - 0.16), "metal_dark", kind="trim")
        for f in (f0 + 0.5, f1 - 0.62):
            box((f, r - 0.16, low - 0.24), (f + 0.12, r + 0.16, low), "hazard", kind="hard")
    f = -6.0
    for r in rails:                                                   # the crane's end trucks
        box((f - 0.55, r - 0.24, low - 0.16), (f + 0.55, r - 0.13, low - 0.02), "hull_accent", kind="hard")
        box((f - 0.55, r + 0.13, low - 0.16), (f + 0.55, r + 0.24, low - 0.02), "hull_accent", kind="hard")
    box((f - 0.16, rails[0] - 0.30, CRANE_U + 0.02), (f + 0.16, rails[1] + 0.30, low - 0.15), "hull_accent", kind="hard")      # the bridge beam
    for r in breaks(rails[0] + 0.3, rails[1] - 0.3, 0.9):
        box((f - 0.165, r - 0.03, CRANE_U + 0.03), (f + 0.165, r + 0.03, low - 0.16), "hazard" if int(r * 10) % 2 else "decal_dark", kind="raw")
    box((f - 0.34, 3.7, CRANE_U), (f + 0.34, 4.5, low - 0.10), "metal_dark", kind="hard")                                      # the hoist
    cyl((f, 4.1, CRANE_U - 0.0), (f, 4.1, CRANE_U + 0.05), 0.11, "metal_bare", n=10, kind="raw")
    cbox((f - 0.55, rails[0] - 0.3, CRANE_U), (f + 0.55, rails[1] + 0.3, low), "ceiling")
    # Launch signals: red, amber, green, facing the pilot in each bay.
    for bay_f in BAY_F:
        box((bay_f - 0.62, r1 - 0.20, 6.02), (bay_f + 0.62, r1 + 0.02, 6.40), "metal_dark", kind="hard")
        for k, slot in enumerate(("light_red", "hazard", "light_green")):
            c = bay_f + 0.38 - k * 0.38
            cyl((c, r1 - 0.20, 6.21), (c, r1 - 0.215, 6.21), 0.13, slot, n=12, kind="raw")
        note_light("launch_signal", (bay_f, r1 - 0.22, 6.21), both_sides=False)
    # Lettering under flight control's windows.
    text("FLIGHT CONTROL", (-10.1, r0 + 0.04, DECK_B + 0.36), (1, 0, 0), (0, 0, 1), 0.045, "pad_paint", depth=0.006, sink=0.004)
    text("GALLERY", (3.95, r0 + 0.04, DECK_B + 0.40), (1, 0, 0), (0, 0, 1), 0.04, "pad_paint", depth=0.006, sink=0.004)


def bay_box(f):
    """The clear box of a bay: the fighter's bounds with BAY_CLEAR all round, as (f0, f1, r0, r1)."""
    return (f + FIGHTER["r"][0] - BAY_CLEAR, f + FIGHTER["r"][1] + BAY_CLEAR, BAY_R + FIGHTER["f"][0] - BAY_CLEAR, BAY_R + FIGHTER["f"][1] + BAY_CLEAR)


def paint(lo, hi, slot="pad_paint", thick=0.003):
    box((lo[0], lo[1], -0.008), (hi[0], hi[1], thick), slot, kind="raw")


def hangar_markings():
    """Paint on the deck: bay outlines and numbers, a launch line from each bay out through the
    doorway, the foul line and hazard edge along the doorway, walkways along the spine wall, and
    the tie-down points."""
    (f0, f1), (r0, r1), _ = ROOMS["hangar"]
    w = 0.12
    for number, f in enumerate(BAY_F, 1):
        a0, a1, b0, b1 = bay_box(f)
        b0, b1 = b0 + 0.05, b1 - 0.35
        # Outline: broken at the corners into brackets, with a T at the nose end for the launch line.
        for (c0, c1) in ((a0, a0 + 2.2), (a1 - 2.2, a1)):
            paint((c0, b0), (c1, b0 + w))
            paint((c0, b1 - w), (c1, b1))
        for (c0, c1) in ((b0, b0 + 2.2), (b1 - 2.2, b1)):
            paint((a0, c0), (a0 + w, c1))
            paint((a1 - w, c0), (a1, c1))
        for c in breaks(b0 + 3.0, b1 - 3.0, 1.6)[:-1]:
            paint((a0, c + 0.3), (a0 + w * 0.7, c + 1.1))
            paint((a1 - w * 0.7, c + 0.3), (a1, c + 1.1))
        # Where the wheels go: the nose leg's spot and the two mains', and a stop bar ahead of the nose leg.
        feet = ((1.05, 0.0), (-3.55, -1.34), (-3.55, 1.34))
        for along, across in feet:
            paint((f + across - 0.55, BAY_R + along - 0.55), (f + across + 0.55, BAY_R + along - 0.47), "hazard")
            paint((f + across - 0.55, BAY_R + along + 0.47), (f + across + 0.55, BAY_R + along + 0.55), "hazard")
            paint((f + across - 0.55, BAY_R + along - 0.47), (f + across - 0.47, BAY_R + along + 0.47), "hazard")
            paint((f + across + 0.47, BAY_R + along - 0.47), (f + across + 0.55, BAY_R + along + 0.47), "hazard")
        # The launch line: solid from the bay's middle to the nose end, then dashes out to the foul line.
        paint((f - 0.07, BAY_R - 5.2), (f + 0.07, b1))
        for c in breaks(b1 + 0.4, r1 - 0.9, 1.0)[:-1]:
            paint((f - 0.07, c), (f + 0.07, c + 0.55))
        for k in range(3):                                           # chevrons pointing out
            c = BAY_R + 6.6 + k * 0.5
            prism([V(f - 0.7, c, -0.008), V(f, c + 0.45, -0.008), V(f + 0.7, c, -0.008), V(f + 0.7, c + 0.16, -0.008), V(f, c + 0.61, -0.008), V(f - 0.7, c + 0.16, -0.008)],
                  (0, 0, 0.011), "hazard", kind="raw")
        deck_number(str(number), (f - 3.2, BAY_R - 6.3, 0.0), (0, 1, 0), 1.5)
        deck_number(str(number), (f + 3.9, r1 - 2.5, 0.0), (0, -1, 0), 0.9, "hazard")
        # Tie-downs: recessed stars round the bay (flush with the deck).
        for along in (-5.6, -2.2, 1.2, 4.6):
            for across in (-3.9, 3.9):
                c = Vector((f + across, BAY_R + along, 0.0))
                cyl(c + Vector((0, 0, -0.03)), c + Vector((0, 0, 0.002)), 0.16, "metal_dark", n=10, kind="raw")
                for a in (0.0, math.pi / 3, 2 * math.pi / 3):
                    d = Vector((math.cos(a), math.sin(a), 0.0)) * 0.13
                    bar(c - d + Vector((0, 0, 0.003)), c + d + Vector((0, 0, 0.003)), 0.03, 0.006, "metal_bare", kind="raw")
    # Between the bays: a hatched no-parking lane.
    for f in (-6.0, 6.0):
        for c in breaks(r0 + 1.4, r1 - 2.6, 1.2)[:-1]:
            prism([V(f - 0.42, c, -0.008), V(f + 0.42, c + 0.5, -0.008), V(f + 0.42, c + 0.72, -0.008), V(f - 0.42, c + 0.22, -0.008)], (0, 0, 0.011), "hazard", kind="raw")
    # The foul line (hazard stripes) inside the doorway, a white line inboard of it, and the walkway along the spine wall.
    with placed((f0 + 0.1, r1 - 0.62, 0.0)):
        stripes(f1 - f0 - 0.2, 0.5, thick=0.003, pitch=0.5, sink=0.008)
    paint((f0 + 0.1, r1 - 0.80), (f1 - 0.1, r1 - 0.70))
    paint((f0 + 0.1, r0 + 0.95), (f1 - 0.1, r0 + 1.03), "pad_paint")
    for f in breaks(f0 + 0.6, f1 - 0.6, 2.4)[:-1]:
        paint((f + 0.2, r0 + 0.40), (f + 1.4, r0 + 0.48), "hazard")
    sign_f = DOORS["lobby"]["at"][0]
    floor_text("CREW", (sign_f, r0 + 1.45, 0.0), (0, -1, 0), 0.045, "pad_paint", depth=0.003, sink=0.008)
    floor_text("STORES", (DOORS["cart_bay"]["at"][0], r0 + 1.45, 0.0), (0, -1, 0), 0.045, "pad_paint", depth=0.003, sink=0.008)
    floor_text("PILOTS", (DOORS["ready_room"]["at"][0], r0 + 1.45, 0.0), (0, -1, 0), 0.045, "pad_paint", depth=0.003, sink=0.008)


def build_doorway():
    """The doorway to space in the starboard side: jambs, lintel and threshold with the glowing
    rim of the atmosphere field, its emitters, and the deck apron outside."""
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["hangar"]
    top = HANGAR_CLEAR
    # Jambs (the ends of the hull's side) and lintel: structure, with a liner round the opening.
    for f, way in ((f0, -1), (f1, 1)):
        a, b = sorted((f, f + way * 0.15))
        out, sheer, high = HALF - (0.53 if way < 0 else 0.0), SHOULDER[1], ROOF_U - 0.8          # the jamb follows the shoulder's tumblehome
        lean = HALF - LEAN * (high - sheer)
        prism([V(a, r1, -FLOOR_T), V(a, out, -FLOOR_T), V(a, out, sheer), V(a, min(out, lean), high), V(a, r1, high)], (b - a, 0, 0), "armor_dark", kind="raw")
        cprism([V(a, r1, -0.3), V(a, HALF, -0.3), V(a, HALF, sheer), V(a, lean, high), V(a, r1, high)], (b - a, 0, 0), "wall")
        box((f - way * 0.02, r1 - 0.04, 0.0), (f + way * 0.10, FRAME_R1 + 0.02, top), "metal_dark", kind="hard")       # liner
        lamp("field_rim", "field_glow", (f - way * 0.035, r1 + 0.42, 0.25), (f - way * 0.02, r1 + 0.58, top - 0.25))
        for u in breaks(0.6, top - 0.6, 1.2):
            box((f - way * 0.06, r1 + 0.30, u - 0.14), (f - way * 0.02, r1 + 0.70, u + 0.14), "metal_dark", kind="hard")
            box((f - way * 0.066, r1 + 0.44, u - 0.08), (f - way * 0.06, r1 + 0.56, u + 0.08), "field_glow", kind="raw")
        for k in range(8):                                                # hazard chevrons up the jamb's inboard face
            box((f - way * 0.004, r1 - 0.04 - 0.28, 0.2 + k * 0.5), (f + way * 0.004, r1 - 0.06, 0.45 + k * 0.5), "hazard", kind="raw")
    box((f0, r1, top + 0.02), (f1, FRAME_R1, u1 + 0.16), "armor_dark", kind="raw")
    cprism([V(f0 - 0.5, r1, top), V(f0 - 0.5, HALF, top), V(f0 - 0.5, HALF, SHOULDER[1]), V(f0 - 0.5, KNUCKLE[0], KNUCKLE[1]),     # the brow follows the shoulder's two facets
            V(f0 - 0.5, FRAME_R1, ROOF_U - 0.4), V(f0 - 0.5, SHOULDER[0], ROOF_U - 0.2), V(f0 - 0.5, r1, ROOF_U - 0.2)], (f1 - f0 + 1.0, 0, 0), "wall")
    box((f0, r1 - 0.04, top), (f1, FRAME_R1 + 0.02, top + 0.10), "metal_dark", kind="hard")
    # The rim along the lintel and the threshold, in lengths between emitters.
    marks = breaks(f0, f1, 3.03)
    for a, b in zip(marks, marks[1:]):
        lamp("field_rim", "field_glow", (a + 0.32, r1 + 0.42, top - 0.012), (b - 0.32, r1 + 0.58, top))
        box((a + 0.32, r1 + 0.42, -0.02), (b - 0.32, r1 + 0.58, 0.004), "field_glow", kind="raw")
    for f in marks:
        a, b = max(f - 0.3, f0), min(f + 0.3, f1)
        box((a, r1 + 0.28, top - 0.07), (b, r1 + 0.72, top), "metal_dark", kind="hard")
        box((a + 0.06, r1 + 0.44, top - 0.076), (b - 0.06, r1 + 0.56, top - 0.07), "field_glow", kind="raw")
        box((a, r1 + 0.30, -0.02), (b, r1 + 0.70, 0.006), "metal_dark", kind="raw")
    # Threshold plates either side of the rim.
    box((f0, r1 + 0.004, -0.035), (f1, r1 + 0.40, 0.0), "metal_dark", kind="floor")
    box((f0, r1 + 0.60, -0.035), (f1, FRAME_R1, 0.0), "metal_dark", kind="floor")
    NOTES["deck_opening"] = {"centre": [0.0, OPEN_R, round(top / 2, 3)], "normal": [0.0, 1.0, 0.0], "width": round(f1 - f0, 2), "height": top,
                             "note": "one doorway in the starboard side, from the deck (u = 0) to the lintel; the rim of the atmosphere field glows (slot field_glow); no door leaf"}


# ----------------------------------------------------------------------------------------------
# The rooms.
# ----------------------------------------------------------------------------------------------

def line_room(name, rng, tile=1.25, margin=0.45, panel="interior_panel", ceil_slot="interior_panel", floor_holes=(), ceil_holes=(), extra=None,
              quiet=(), rows=(0.27, 0.73), rib_step=1.5, services=True, light=1.0, slot="floor_grate"):
    """Floor, ceiling with beams and lights, and the four walls of a box room."""
    (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
    ribs_f, ribs_r = breaks(f0, f1, rib_step)[1:-1], breaks(r0, r1, 1.75)[1:-1]
    floor(name, holes=floor_holes, tile=tile, margin=margin, slot=slot)
    marks = [f0] + ribs_f + [f1]
    lights = [((a + b) / 2, r0 + (r1 - r0) * t, min(light, b - a - 0.4), "f") for i, (a, b) in enumerate(zip(marks, marks[1:])) if i % 2 == 0 for t in rows]
    ceiling(name, holes=ceil_holes, beams=ribs_f, lights=lights, slot=ceil_slot)
    room_walls(name, rng, extra=extra, ribs_f=ribs_f, ribs_r=ribs_r, quiet=quiet, panel=panel, services=services)


def build_rooms():
    rng = random.Random(21)
    with section("hangar"):
        build_hangar(rng)
    h1, h2 = stair_hole(S1), stair_hole(S2)
    glass = lambda panes, u: [(a, b, u[0], u[1], "glass") for a, b in panes]
    opening = lambda panes, u: [(a, b, u[0], u[1], "open") for a, b in panes]       # the house's glass is in its outer skin
    with mirrored(False):
        with section("deck_a"):
            line_room("ready_room", rng)
            line_room("cart_bay", rng, tile=1.2, margin=0.0, panel="interior_dark", ceil_slot="interior_dark", slot="deck_plate", services=False)
            line_room("lobby", rng, ceil_holes=[h1])
            line_room("armoury", rng, panel="interior_dark")
        with section("engineering_shell"):
            line_room("engineering", rng, tile=1.35, margin=0.55, panel="interior_dark", ceil_slot="interior_dark", rows=(0.12, 0.31, 0.5, 0.69, 0.88), rib_step=1.35, light=0.9)
        with section("deck_b"):
            line_room("flight_control", rng, extra={"stbd": glass(FC_WINDOWS, FC_WINDOW_U)}, ceil_slot="interior_dark")
            line_room("gallery", rng, floor_holes=[h1], ceil_holes=[h2], extra={"stbd": [(a, b, GALLERY_OPENING_U[0], GALLERY_OPENING_U[1], "frame") for a, b in GALLERY_OPENINGS]})
            line_room("quarters", rng)
        with section("deck_c"):
            line_room("island_hall", rng, floor_holes=[h2], extra={"stbd": opening(HALL_SIDE, BRIDGE_WIN_U)}, rows=(0.72,))
            line_room("bridge", rng, extra={"fwd": opening(BRIDGE_FRONT, BRIDGE_WIN_U), "port": opening(BRIDGE_SIDE, BRIDGE_WIN_U), "stbd": opening(BRIDGE_SIDE, BRIDGE_WIN_U)},
                      ceil_slot="interior_dark", services=False, rows=(0.2, 0.8))
        with section("doors"):
            for name in DOORS:
                build_door(name)
        with section("stairs"):
            build_stair(S1, "lobby_to_gallery", ROOMS["lobby"][2][1], 1)
            build_stair(S2, "gallery_to_island", ROOMS["gallery"][2][1], 1)
            # The lower stair's well on the gallery: a partition between it and the upper stair, and one across its end.
            top = ROOMS["gallery"][2][1]
            for lo, hi in (((S1["head_f"], S1["r1"], DECK_B), (h1[1] + 0.15, S2["r0"], top)), ((h1[1], S1["r0"], DECK_B), (h1[1] + 0.15, S1["r1"], top))):
                box(lo, hi, "interior_panel", kind="hard")
                cbox(lo, hi, "wall")
            box((S1["head_f"] - 0.03, S1["r1"] - 0.02, DECK_B), (S1["head_f"] + 0.05, S2["r0"] + 0.02, top), "metal_dark", kind="trim")
            # The upper stair's well on the island: a rail round three sides.
            rail([V(h2[1] + 0.3, h2[3] + 0.09, DECK_C), V(h2[0] - 0.09, h2[3] + 0.09, DECK_C), V(h2[0] - 0.09, h2[2] - 0.09, DECK_C), V(h2[1] + 0.3, h2[2] - 0.09, DECK_C)])
            for lo, hi in (((h2[0] - 0.12, h2[2] - 0.12, DECK_C - 0.02), (h2[1], h2[2] - 0.03, DECK_C + 0.10)), ((h2[0] - 0.12, h2[3] + 0.03, DECK_C - 0.02), (h2[1], h2[3] + 0.12, DECK_C + 0.10)),
                           ((h2[0] - 0.12, h2[2] - 0.12, DECK_C - 0.02), (h2[0] - 0.03, h2[3] + 0.12, DECK_C + 0.10))):
                box(lo, hi, "hazard", kind="trim")
