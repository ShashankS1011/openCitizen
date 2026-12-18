"""The Citadel's lifts and her moving parts.

Static (part of ship.glb): each lift's shaft, and at every stop the landing's door frame, sill,
call panel and indicator. Moving (each a mesh of its own, part_<name>.glb, with a simple
collision mesh beside it): the three lift cars, the landing door at every stop, and the four
leaves of the two hangar doors.

The ramp's leaves and rams and the landing gear's legs, feet and doors are moving parts too:
citadel_landing.py builds them and says how they move (they turn; these here slide).

How a part moves is recorded as the Wyvern records hers (see make_ship_v3.part_motions): a part
is modelled where it is with its drive at 1; at drive d it is slid `slide` times
1 - smoothstep(d). For the Citadel that means:
  * hangar doors and landing doors are modelled OPEN (drive 1); drive 0 shuts them;
  * a lift car is modelled at its LOWEST stop (drive 1); `slide` takes it to its top stop
    (drive 0). A car must stop at every deck on the way, so the game should rather place it
    directly: the report's "elevators" list gives the car floor's u at each stop, and the car's
    offset from where it is modelled is simply (0, 0, u - u_lowest).
"""

from citadel_kit import *                                        # noqa: F401,F403
from citadel_plan import *                                       # noqa: F401,F403
from citadel_rooms import FRAME, FLOOR_T, lean_text

ELEVATORS = []      # for the report
PARTS = {}          # name: dict(build=function, motion={...}, note=...)
LEAF_T = 0.06       # a landing door's leaf
CAR_T = 0.05        # the car's walls


def lift_placed(name, u):
    (cf, cr), along, across, side = lift_frame(name)
    return placed((cf, cr, u), forward=LIFTS[name]["door"])


def point_of(name, x, y, u):
    """A point of a lift's own frame in ship space."""
    (cf, cr), along, across, side = lift_frame(name)
    df, dr, _ = LIFTS[name]["door"]
    return [round(cf + df * x + side[0] * y, 3), round(cr + dr * x + side[1] * y, 3), round(u, 3)]


def box_of(name, lo, hi):
    a, b = point_of(name, *lo), point_of(name, *hi)
    return {"f": sorted((a[0], b[0])), "r": sorted((a[1], b[1])), "u": sorted((a[2], b[2]))}


# ----------------------------------------------------------------------------------------------
# Static: shafts and landings.
# ----------------------------------------------------------------------------------------------

def build_shaft(name):
    lift = LIFTS[name]
    _, a, b, _ = lift_frame(name)
    stops = lift["stops"]
    bottom, top = stops[0][1], lift["top"]
    t = SHAFT_T
    off, w = lift_door_offset(name), LIFT_DOOR_W / 2
    d0, d1 = off - w - FRAME, off + w + FRAME
    pit = bottom - (0.0 if name == "lift_bridge" else 0.16)

    def solid(lo, hi, slot="interior_dark"):
        box(lo, hi, slot, kind="raw")
        cbox(lo, hi, "wall")

    with lift_placed(name, 0.0), mirrored(False):
        solid((-a - t, -b - t, pit), (-a, b + t, top))                                   # back
        solid((-a, b, pit), (a + t, b + t, top))                                         # sides
        solid((-a, -b - t, pit), (a + t, -b, top))
        solid((a, -b, pit), (a + t, d0, top))                                            # front, either side of the doorways
        solid((a, d1, pit), (a + t, b, top))
        heads = [u + LIFT_DOOR_H + FRAME for _, u in stops]
        sills = [u for _, u in stops[1:]] + [top]
        for head, sill in zip(heads, sills):                                             # front, over each doorway up to the next sill
            solid((a, d0, head), (a + t, d1, sill - (FLOOR_T if sill != top else 0.0)))
        if name != "lift_bridge":                                                        # a cap over the shaft, and a floor to the pit
            solid((-a - t, -b - t, top), (a + t, b + t, top + 0.12), "armor_dark")
            box((-a, -b, pit - 0.05), (a, b, pit), "metal_dark", kind="raw")
        # Guide rails up the back wall and both sides, and a buffer in the pit.
        for y in (-b * 0.55, b * 0.55):
            box((-a, y - 0.05, pit), (-a + 0.07, y + 0.05, top), "metal_bare", kind="raw")
        for y in (-b, b - 0.06):
            box((-0.06, y, pit), (0.06, y + 0.06, top), "metal_dark", kind="raw")
        for u in breaks(bottom + 1.2, top - 0.8, 2.4):                                   # shaft lights
            box((-a, -0.25, u), (-a + 0.03, 0.25, u + 0.08), "light_white", kind="raw")
        for (deck, u) in stops:
            build_landing(name, deck, u)
    note_light("lift_shaft", point_of(name, 0.0, 0.0, top - 0.5), both_sides=False)


def build_landing(name, deck, u):
    """One stop's landing, in the lift's frame (already placed): the doorway's frame through the
    wall, the sill, the call panel, the indicator over the door."""
    lift = LIFTS[name]
    _, a, b, _ = lift_frame(name)
    off, w, h = lift_door_offset(name), LIFT_DOOR_W / 2, LIFT_DOOR_H
    face = a + lift["wall"]                                                              # the landing's wall face
    with placed((0.0, off, u)):
        inside = [(w, 0.0), (w, h - 0.10), (w - 0.10, h), (-w + 0.10, h), (-w, h - 0.10), (-w, 0.0)]
        outside = [(w + FRAME, 0.0), (w + FRAME, h - 0.05), (w - 0.05, h + FRAME), (-w + 0.05, h + FRAME), (-w - FRAME, h - 0.05), (-w - FRAME, 0.0)]
        x0 = a + 0.10                                                                    # the frame starts behind the leaf's plane
        ring_frame([V(x0, y, z) for y, z in outside], [V(x0, y, z) for y, z in inside], (face + 0.05 - x0, 0, 0), "metal_dark", closed=False)
        box((a - 0.02, -w - FRAME, -FLOOR_T), (face + 0.02, w + FRAME, -0.004), "metal_dark", kind="raw")          # sill
        cbox((a - 0.02, -w - FRAME, -0.30), (face + 0.02, w + FRAME, 0.0), "floor")
        for y0 in (-w + 0.04, w - 0.34):
            box((x0, y0, -0.03), (face, y0 + 0.30, 0.0), "hazard", kind="raw")
        cbox((x0, w, 0.0), (face, w + FRAME + 0.02, h + FRAME), "wall")
        cbox((x0, -w - FRAME - 0.02, 0.0), (face, -w, h + FRAME), "wall")
        cbox((x0, -w - FRAME, h), (face, w + FRAME, h + FRAME + 0.02), "wall")
        # Hazard strips on the frame, the call panel beside the door (over the leaf's pocket), the indicator over the door.
        for y in (-1, 1):
            box((face + 0.045, y * (w + 0.02), 0.0), (face + 0.049, y * (w + FRAME - 0.02), 0.5), "hazard", kind="raw")
        py = w + FRAME + 0.24
        box((face, py - 0.13, 1.05), (face + 0.06, py + 0.13, 1.55), "metal_dark", kind="hard")
        box((face + 0.06, py - 0.09, 1.32), (face + 0.064, py + 0.09, 1.50), "screen", kind="raw")
        box((face + 0.06, py - 0.05, 1.20), (face + 0.07, py + 0.05, 1.28), "light_green", kind="raw")
        box((face + 0.06, py - 0.05, 1.09), (face + 0.07, py + 0.05, 1.17), "hazard", kind="raw")
        box((face, -0.42, h + FRAME + 0.05), (face + 0.05, 0.42, h + FRAME + 0.27), "metal_dark", kind="hard")
        box((face + 0.05, -0.36, h + FRAME + 0.09), (face + 0.054, 0.10, h + FRAME + 0.23), "screen", kind="raw")
        for k, slot in enumerate(("light_green", "light_red")):
            box((face + 0.05, 0.16 + k * 0.12, h + FRAME + 0.11), (face + 0.058, 0.25 + k * 0.12, h + FRAME + 0.21), slot, kind="raw")
        lean_text("LIFT", (face + 0.046, 0.0, h + 0.03), (0, -1, 0), (0, 0, 1), 0.016, "hazard")
        lamp("cabin", "light_white", (face - 0.2, -0.3, h - 0.03), (face - 0.06, 0.3, h - 0.022))


def note_elevator(name):
    lift = LIFTS[name]
    _, a, b, _ = lift_frame(name)
    g = LIFT_WALL + CAR_T
    off, w = lift_door_offset(name), LIFT_DOOR_W / 2
    bottom = lift["stops"][0][1]
    stops = []
    for deck, u in lift["stops"]:
        stand = lift_stand(name, u)
        stops.append({"deck": deck, "u": u, "car_floor_u": u, "call_point": list(stand), "stand": {"f": stand[0], "r": stand[1], "u": u}, "door_faces": [float(v) for v in lift["door"]],
                      "doorway": box_of(name, (a, off - w, u), (a + lift["wall"], off + w, u + LIFT_DOOR_H)),
                      "door_part": f"{name}_door_{deck.lower()}", "door_drive": f"{name}_door_{deck.lower()}", "car_offset_u": round(u - bottom, 3)})
    ELEVATORS.append({
        "name": name, "drive": name, "car_part": f"{name}_car", "note": lift["note"],
        "shaft_box": box_of(name, (-a, -b, bottom), (a, b, lift["top"])),
        "car_floor_box": box_of(name, (-a + g, -b + g, bottom), (a - 0.02, b - g, bottom + LIFT_CAR_H)),
        "car_inside_height_m": LIFT_CAR_H, "doorway_width_m": LIFT_DOOR_W, "doorway_height_m": LIFT_DOOR_H,
        "stops": stops,
        "how": "the car (part %s_car) is modelled at its lowest stop; to put it at a stop move it up by that stop's car_offset_u. Each stop's landing door "
               "(one leaf, modelled open, slid into the wall) is its own part with its own drive: 1 open, 0 shut. The shaft is open in ship_collision.glb "
               "(no floor above the lowest stop): keep a landing's door shut unless the car is there." % name})


# ----------------------------------------------------------------------------------------------
# Moving parts.
# ----------------------------------------------------------------------------------------------

def build_car(name):
    lift = LIFTS[name]
    _, a, b, _ = lift_frame(name)
    g, t, h = LIFT_WALL, CAR_T, LIFT_CAR_H
    off, w = lift_door_offset(name), LIFT_DOOR_W / 2
    x0, x1, y0, y1 = -a + g, a - 0.02, -b + g, b - g
    rng = random.Random(77)

    def solid(lo, hi, slot, kind="hard"):
        box(lo, hi, slot, kind=kind)
        cbox(lo, hi, "wall")

    with lift_placed(name, lift["stops"][0][1]), mirrored(False):
        box((x0, y0, -0.10), (x1, y1, -0.03), "metal_dark", kind="hard")                       # platform
        cbox((x0, y0, -0.10), (x1, y1, 0.0), "floor")
        for fa, fb in zip(breaks(x0 + t, x1, 1.3), breaks(x0 + t, x1, 1.3)[1:]):
            box((fa + 0.006, y0 + t + 0.006, -0.03), (fb - 0.006, y1 - t - 0.006, 0.0), "floor_grate", kind="floor")
        box((x1 - 0.12, off - w, -0.03), (x1, off + w, 0.002), "hazard", kind="raw")           # the sill's edge
        solid((x0, y0, 0.0), (x0 + t, y1, h), "interior_panel")                                # back
        solid((x0, y0, 0.0), (x1, y0 + t, h), "interior_panel")                                # sides
        solid((x0, y1 - t, 0.0), (x1, y1, h), "interior_panel")
        solid((x1 - t, y0, 0.0), (x1, off - w, h), "interior_dark")                            # front returns
        solid((x1 - t, off + w, 0.0), (x1, y1, h), "interior_dark")
        solid((x1 - t, off - w, LIFT_DOOR_H), (x1, off + w, h), "interior_dark")
        solid((x0, y0, h), (x1, y1, h + 0.08), "metal_dark")                                   # roof
        box((x0 + 0.5, -0.5, h - 0.03), (x1 - 0.5, 0.5, h), "light_white", kind="raw")
        # A dado, a handrail round three sides, the car's own panel beside the door, an indicator over it.
        for lo, hi in (((x0 + t, y0 + t, 0.0), (x0 + t + 0.012, y1 - t, 0.9)), ((x0 + t, y0 + t, 0.0), (x1 - t, y0 + t + 0.012, 0.9)), ((x0 + t, y1 - t - 0.012, 0.0), (x1 - t, y1 - t, 0.9))):
            box(lo, hi, "interior_dark", kind="trim")
        pipe([V(x1 - 0.4, y0 + t + 0.07, 0.95), V(x0 + t + 0.07, y0 + t + 0.07, 0.95), V(x0 + t + 0.07, y1 - t - 0.07, 0.95), V(x1 - 0.4, y1 - t - 0.07, 0.95)], 0.02, "metal_bare", n=8)
        py = off + w + 0.28
        box((x1 - t - 0.04, py - 0.14, 1.0), (x1 - t, py + 0.14, 1.6), "metal_dark", kind="hard")
        box((x1 - t - 0.044, py - 0.10, 1.36), (x1 - t - 0.04, py + 0.10, 1.56), "screen", kind="raw")
        for k in range(len(lift["stops"])):
            box((x1 - t - 0.05, py - 0.05, 1.06 + k * 0.09), (x1 - t - 0.04, py + 0.05, 1.12 + k * 0.09), "light_green" if k == 0 else "metal_bare", kind="raw")
        box((x1 - t - 0.03, off - 0.3, LIFT_DOOR_H + 0.06), (x1 - t, off + 0.3, LIFT_DOOR_H + 0.24), "screen", kind="raw")


def build_landing_door(name, deck, u):
    """One landing's door: a single leaf, modelled open (slid along local +R into the wall)."""
    _, a, b, _ = lift_frame(name)
    off, w, h = lift_door_offset(name), LIFT_DOOR_W / 2, LIFT_DOOR_H
    travel = LIFT_DOOR_W + 0.06
    with lift_placed(name, u), placed((a + 0.03, off + travel, 0.0)), mirrored(False):
        box((0.0, -w - 0.03, 0.0), (LEAF_T, w + 0.03, h + 0.04), "metal_bare", kind="hard")
        cbox((0.0, -w - 0.03, 0.0), (LEAF_T, w + 0.03, h + 0.04), "wall")
        for side, x in ((1, LEAF_T), (-1, 0.0)):                                               # both faces: panels, a hazard band, a window slit
            for y0, y1 in ((-w + 0.04, -0.02), (0.02, w - 0.04)):
                box((x - 0.002 * side, y0, 0.12), (x + 0.006 * side, y1, h - 0.1), "interior_panel", kind="raw")
            box((x, -w + 0.04, 0.95), (x + 0.008 * side, w - 0.04, 1.07), "hazard", kind="raw")
            box((x, -0.10, 1.35), (x + 0.008 * side, 0.10, 1.75), "glass", kind="raw")
    return [0.0, 0.0, 0.0]


def door_slide(name):
    """The ship-space slide that shuts a landing door (from open, as modelled)."""
    _, _, _, side = lift_frame(name)
    travel = LIFT_DOOR_W + 0.06
    return [round(-side[0] * travel, 4), round(-side[1] * travel, 4), 0.0]


def build_hangar_leaf(mouth, s):
    """One leaf of a hangar door (s = +1 starboard, -1 port), modelled open: slid outboard into the
    jamb. Armour plates on both faces, hazard chevrons at the meeting edge, interlocking teeth."""
    import citadel_hull as hull
    m = MOUTH[mouth]
    f0, f1 = m["door_f"] - DOOR_LEAF_T / 2, m["door_f"] + DOOR_LEAF_T / 2
    top = HANGAR_CLEAR
    travel = NAVE + 0.02
    rng = random.Random(90 + (1 if s > 0 else 0))
    edge = s * travel                                                                          # the meeting edge, as modelled (open)
    far = s * (travel + NAVE)
    with mirrored(False):
        lo, hi = (f0, min(edge, far), 0.0), (f1, max(edge, far), top)
        box(lo, hi, "armor_dark", kind="raw")
        cbox(lo, hi, "wall")
        for f, out in ((f1, 1), (f0, -1)):
            hull.skin([V(f, edge, 0.0), V(f, far, 0.0), V(f, far, top), V(f, edge, top)], (out, 0, 0), rng, hull.navy, **{**hull.MID, "details": 0.0})
            for k in range(5):                                                                 # chevrons pointing at the seam
                u = 0.9 + k * 1.5
                prism([V(f, edge + s * 0.25, u + 0.15), V(f, edge + s * 1.25, u - 0.55), V(f, edge + s * 1.25, u - 0.20), V(f, edge + s * 0.6, u + 0.15),
                       V(f, edge + s * 1.25, u + 0.50), V(f, edge + s * 1.25, u + 0.85)], (out * 0.11, 0, 0), "hazard", kind="raw")
        # Teeth along the meeting edge: this leaf's stand in the even gaps, the other's in the odd.
        for k in range(8):
            if (k % 2 == 0) == (s > 0):
                box((f0 + 0.06, edge - s * 0.40, k * 1.0 + 0.06), (f1 - 0.06, edge, k * 1.0 + 0.94), "metal_dark", kind="hard")
        box((f0 - 0.03, edge, 0.0), (f1 + 0.03, edge + s * 0.22, top), "metal_dark", kind="hard")   # the edge's frame
    return [0.0, round(-s * travel, 4), 0.0]


def register():
    """Fills PARTS: every moving part, how to build it and how it moves."""
    PARTS.clear()
    for mouth in ("bow", "stern"):
        for s, side in ((-1, "port"), (1, "starboard")):
            slide = [0.0, round(-s * (NAVE + 0.02), 4), 0.0]
            PARTS[f"door_{mouth}_{side}"] = dict(build=(lambda mouth=mouth, s=s: build_hangar_leaf(mouth, s)),
                                                 motion={"drive": f"hangar_{mouth}", "window": [0.0, 1.0], "slide": slide},
                                                 note="a leaf of the %s mouth's door, modelled open (inside the jamb); drive 0 shuts it" % mouth)
    for name, lift in LIFTS.items():
        rise = lift["stops"][-1][1] - lift["stops"][0][1]
        PARTS[f"{name}_car"] = dict(build=(lambda name=name: build_car(name)),
                                    motion={"drive": name, "window": [0.0, 1.0], "slide": [0.0, 0.0, round(rise, 3)], "stops_u": [u for _, u in lift["stops"]]},
                                    note="the car, modelled at its lowest stop; see the report's elevators for its stops")
        for deck, u in lift["stops"]:
            PARTS[f"{name}_door_{deck.lower()}"] = dict(build=(lambda name=name, deck=deck, u=u: build_landing_door(name, deck, u)),
                                                        motion={"drive": f"{name}_door_{deck.lower()}", "window": [0.0, 1.0], "slide": door_slide(name)},
                                                        note="the landing door at deck %s, modelled open; drive 0 shuts it" % deck)
    import citadel_landing
    citadel_landing.register(PARTS)


def smoothstep(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


def part_matrices(drives, default=1.0):
    """Where every moving part is for the given drive values ({"ramp": 0..1, "gear": 0..1, ...}; a
    drive not named is at `default`): for each part a 4x4 in ship space that takes its mesh from
    where it was built to where it then is. This is the game's own arithmetic (PlaceParts in
    SpaceShipParts.cpp, as make_ship_v3.part_matrices has it): the part's turns in order, then its
    slide, all scaled by how far stowed it is within its window; then its parent's move. A part
    with `aim` turns about its foot to keep reaching its parent's point and is stretched to fit;
    its mesh is in a frame of its own, which is put in front of its matrix here."""
    motions = {name: part["motion"] for name, part in PARTS.items()}
    done = {}

    def place(name):
        if name in done:
            return done[name]
        motion = motions[name]
        lo, hi = motion["window"]
        amount = 1.0 - smoothstep((drives.get(motion["drive"], default) - lo) / max(hi - lo, 1e-3))
        parent = place(motion["parent"]) if motion.get("parent") else Matrix.Identity(4)
        if "aim" in motion:
            start, end = Vector(motion["aim"]["from"]), Vector(motion["aim"]["to"])
            before, after = end - start, parent @ end - start
            turn = before.normalized().rotation_difference(after.normalized()).to_matrix().to_4x4()
            stretch, way = Matrix.Identity(4), before.normalized()
            for i in range(3):
                for j in range(3):
                    stretch[i][j] += (after.length / before.length - 1.0) * way[i] * way[j]
            matrix = Matrix.Translation(start) @ turn @ stretch @ Matrix.Translation(-start)
        else:
            matrix = Matrix.Identity(4)
            for turn in motion.get("turns", []):
                matrix = about(turn["pivot"], turn["axis"], turn["deg"] * amount) @ matrix
            matrix = Matrix.Translation(Vector(motion.get("slide", (0.0, 0.0, 0.0))) * amount) @ matrix
            matrix = parent @ matrix
        done[name] = matrix
        return matrix

    return {name: place(name) @ PARTS[name].get("frame", Matrix.Identity(4)) for name in motions}


def build_lifts():
    """The static part of the lifts (shafts and landings), and their entries for the report."""
    ELEVATORS.clear()
    with section("lifts"):
        for name in LIFTS:
            build_shaft(name)
            note_elevator(name)
    register()
