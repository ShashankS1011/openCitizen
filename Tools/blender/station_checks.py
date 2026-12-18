"""Walks the finished station and writes report.json's contents: can people get from the pads to
every spot, can anybody fall out, does the collision model match the floors they see?

All of it is done by ray casting against the two meshes that are exported:
* a grid walker on the collision model finds everywhere a person (a 0.3 m body) can stand, starting
  just inside the hall; routes from there to both pads and to every npc spot are then measured on
  the visible model (slope, steps, headroom, width);
* a second walker that vaults anything lower than 1.1 m tries to get off the floor, on both models;
* the visible floor under every standing place is compared with the collision floor.
"""

import heapq
import math
import random

from mathutils import Vector

import station_kit as kit
from station_plan import *

STEP = 0.25
F_MIN, R_MIN = 22.0, -62.0
BODY = 0.3

WALK_PATHS = [
    {"name": "well_promenade", "note": "a slow circuit of the Well's railing",
     "points": [(29.6, -4.3), (29.6, 4.3), (37.4, 4.3), (37.4, -4.3)]},
    {"name": "hall_circuit", "note": "round the hall: past the windows on to the pads, down one side, along the stalls and the bar",
     "points": [(41.25, -20.6), (41.25, 20.6), (29.75, 20.6), (29.75, -20.6)]},
    {"name": "apron_stroll", "note": "out on the landing deck, between the hall's front wall and the pads",
     "points": [(50.6, -11.0), (50.6, 11.0), (59.0, 11.0), (59.0, -11.0)]},
]
ARRIVALS = {"point": [41.6, DOOR_R, 0.0], "facing": [-1.0, 0.0, 0.0],
            "note": "just inside the right-hand door (the one from pad 2), looking into the hall toward the Well"}
APPROACH_POINT = (2100.0, 0.0, 380.0)


def cell_point(i, j):
    return F_MIN + (i + 0.5) * STEP, R_MIN + (j + 0.5) * STEP


def point_cell(f, r):
    return int(math.floor((f - F_MIN) / STEP)), int(math.floor((r - R_MIN) / STEP))


NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))


RING8 = [(math.cos(math.pi * k / 4), math.sin(math.pi * k / 4)) for k in range(8)]


def room_to_stand(probe, f, r, floor, heights):
    """Is there room for a 0.3 m body here: nothing within BODY, looking eight ways at each height?"""
    for z in heights:
        for df, dr in RING8:
            distance, _ = probe.cast((f, r, floor + z), (df, dr, 0), BODY)
            if distance is not None:
                return False
    return True


def walker(probe, start, heights, vault=False):
    """Floods outward from `start` over the floor on a 0.25 m grid.
    The plain walker is a 0.3 m body: it takes a step only if the way is clear at every height in
    `heights`, the floor carries on (no more than 15 degrees up or down) and there is room to stand
    at the far end. The vaulting walker is a point that ignores everything below its rays.
    Returns {cell: floor height}, the set of open steps (cell, cell), and the places where the
    walker could have stepped off the floor (a clear way ahead, nothing to stand on)."""
    i0, j0 = point_cell(start[0], start[1])
    floor0 = probe.floor(*cell_point(i0, j0), start[2], above=0.3, below=0.6)
    reached = {(i0, j0): floor0 if floor0 is not None else start[2]}
    refused = set()
    steps = set()
    frontier = [(i0, j0)]
    escapes = []
    reach = STEP + 0.05
    while frontier:
        following = []
        for i, j in frontier:
            f, r = cell_point(i, j)
            h = reached[(i, j)]
            for di, dj in NEIGHBOURS:
                key = (i + di, j + dj)
                if key in refused or (vault and key in reached):
                    continue
                blocked = False
                for z in heights:
                    distance, _ = probe.cast((f, r, h + z), (di, dj, 0), reach)
                    if distance is not None:
                        blocked = True
                        break
                if blocked:
                    continue
                if key in reached:
                    if abs(reached[key] - h) <= 0.12:
                        steps.add(((i, j), key))
                    continue
                nf, nr = cell_point(*key)
                floor = probe.floor(nf, nr, h, above=0.3, below=0.8 if vault else 0.3)
                if floor is None:
                    escapes.append([round(nf, 2), round(nr, 2), round(h, 2)])
                    continue
                if vault:
                    if floor > h + 0.12:
                        floor = h           # something low to step over (a kerb, a plinth): the walker stays at floor level
                elif abs(floor - h) > 0.12 or not room_to_stand(probe, nf, nr, floor, heights):
                    refused.add(key)
                    continue
                reached[key] = floor
                steps.add(((i, j), key))
                following.append(key)
        frontier = following
    return reached, steps, escapes


def open_step(steps, a, b):
    return (a, b) in steps or (b, a) in steps


def clearance_map(cells, steps):
    """For every standing cell, how far (in metres, roughly) to the nearest place a 0.3 m body
    cannot stand (so add 0.3 for the distance to the obstacle itself)."""
    distance = {}
    frontier = []
    for (i, j) in cells:
        if any(not open_step(steps, (i, j), (i + di, j + dj)) for di, dj in NEIGHBOURS):
            distance[(i, j)] = 0.5 * STEP
            frontier.append((i, j))
    while frontier:
        following = []
        for i, j in frontier:
            for di, dj in NEIGHBOURS:
                key = (i + di, j + dj)
                if key in cells and key not in distance:
                    distance[key] = distance[(i, j)] + STEP
                    following.append(key)
        frontier = following
    return distance


def routes_from(cells, steps, clearance, start):
    """Dijkstra over the standing cells, preferring the middle of the way."""
    origin = point_cell(start[0], start[1])
    best = {origin: 0.0}
    back = {}
    heap = [(0.0, origin)]
    moves = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
    while heap:
        cost, cell = heapq.heappop(heap)
        if cost > best.get(cell, 1e18):
            continue
        i, j = cell
        for di, dj, length in moves:
            key = (i + di, j + dj)
            if key not in cells:
                continue
            if di and dj:
                if not (open_step(steps, cell, (i + di, j)) and open_step(steps, (i + di, j), key) and
                        open_step(steps, cell, (i, j + dj)) and open_step(steps, (i, j + dj), key)):
                    continue
            elif not open_step(steps, cell, key):
                continue
            narrow = max(0.0, (0.8 - clearance.get(key, 0.0)) / 0.8)
            new = cost + length * STEP * (1.0 + 6.0 * narrow * narrow)
            if new < best.get(key, 1e18):
                best[key] = new
                back[key] = cell
                heapq.heappush(heap, (new, key))
    return best, back


def nearest_cell(cells, point, within=1.3):
    i0, j0 = point_cell(point[0], point[1])
    span = int(within / STEP) + 1
    found, best = None, 1e9
    for di in range(-span, span + 1):
        for dj in range(-span, span + 1):
            key = (i0 + di, j0 + dj)
            if key in cells and abs(cells[key] - point[2]) < 0.25:
                f, r = cell_point(*key)
                d = math.hypot(f - point[0], r - point[1])
                if d < best:
                    found, best = key, d
    return found, best


def path_to(back, origin, target):
    cells = [target]
    while cells[-1] != origin:
        if cells[-1] not in back:
            return None
        cells.append(back[cells[-1]])
    return cells[::-1]


def smooth(points, rounds=3):
    """Rounds the corners off a path of cell centres (the ends stay put)."""
    for _ in range(rounds):
        points = [points[0]] + [((a[0] + 2 * b[0] + c[0]) / 4, (a[1] + 2 * b[1] + c[1]) / 4) for a, b, c in zip(points, points[1:], points[2:])] + [points[-1]]
    return points


def measure_route(visible, points, cells, staff_tail=0.0):
    """Walks a line of (f, r) points on the visible model. Returns its measurements."""
    samples = []
    total = 0.0
    for a, b in zip(points, points[1:]):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        count = max(1, int(length / 0.02))
        for k in range(count):
            t = k / count
            samples.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, total + length * t, (b[0] - a[0]) / max(length, 1e-9), (b[1] - a[1]) / max(length, 1e-9)))
        total += length
    h = cells[point_cell(points[0][0], points[0][1])]
    floors = []
    step = 0.0
    step_at = None
    headroom, headroom_at = 99.0, None
    width, width_at = 99.0, None
    staff_width = 99.0
    for index, (f, r, along, df, dr) in enumerate(samples):
        floor = visible.floor(f, r, h, above=0.3, below=0.5)
        if floor is None:
            floor = h
        if floors and abs(floor - floors[-1]) > step:
            step, step_at = abs(floor - floors[-1]), [round(f, 2), round(r, 2)]
        floors.append(floor)
        h = floor
        if index % 5 == 0:
            distance, _ = visible.cast((f, r, floor + 0.1), (0, 0, 1), 60.0)
            if distance is not None and distance + 0.1 < headroom:
                headroom, headroom_at = distance + 0.1, [round(f, 2), round(r, 2)]
        if index % 12 == 0:
            narrowest = 99.0
            for z in (0.4, 1.0, 1.6):
                left, _ = visible.cast((f, r, floor + z), (-dr, df, 0), 40.0)
                right, _ = visible.cast((f, r, floor + z), (dr, -df, 0), 40.0)
                narrowest = min(narrowest, (left if left is not None else 40.0) + (right if right is not None else 40.0))
            if along > total - staff_tail:
                staff_width = min(staff_width, narrowest)
            elif narrowest < width:
                width, width_at = narrowest, [round(f, 2), round(r, 2)]
    span = 25
    slope = 0.0
    for index in range(0, len(floors) - span, 5):
        slope = max(slope, math.degrees(math.atan2(abs(floors[index + span] - floors[index]), 0.5)))
    return {"length_m": round(total, 1), "steepest_slope_deg": round(slope, 2), "largest_step_m": round(step, 3), "largest_step_at": step_at,
            "min_headroom_m": round(headroom, 2) if headroom < 90 else "open to space", "min_headroom_at": headroom_at,
            "min_width_m": round(width, 2), "min_width_at": width_at,
            "min_width_behind_counter_m": round(staff_width, 2) if staff_width < 90 else None}


def clearance_at(probes, point, floor, reach=0.6):
    """The least distance from a standing point to anything, looking 16 ways at three heights."""
    least = reach
    for probe in probes:
        for k in range(16):
            a = 2 * math.pi * k / 16
            for z in (0.3, 1.0, 1.7):
                distance, _ = probe.cast((point[0], point[1], floor + z), (math.cos(a), math.sin(a), 0), reach)
                if distance is not None:
                    least = min(least, distance)
    return least


def make_report(station, collision, info, triangles, collision_triangles, wear, run_checks=True):
    corners = [Vector(c) for c in station.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    materials = {}
    for slot in station.material_slots:
        preview, base, metallic, roughness, glow, paint_share, new = kit.SURFACES[slot.name]
        materials[slot.name] = {"base_color": list(base), "metallic": metallic, "roughness": roughness, "glow_nits": list(glow) if glow else None,
                                "paint": paint_share, "new_for_station": new}
    materials["glass"]["note"] = "thin, closed, two-sided translucent glass, as on the ship (opacity about 0.14)"
    toward = Vector((75.0 - APPROACH_POINT[0], 0.0 - APPROACH_POINT[1], 6.0 - APPROACH_POINT[2])).normalized()
    report = {
        "name": NAME,
        "triangles": triangles,
        "collision_triangles": collision_triangles,
        "files": {"model": "station.glb", "collision": "station_collision.glb"},
        "comment": "Station space, metres: f forward, r right, u up; down (-u) points at the planet. The core spindle stands on f = 0, r = 0. "
                   "The landing deck and the hall floor are u = 0; the sunken lounge is u = %.1f." % LOUNGE_U,
        "bounds": {"f": [round(-hi[1], 2), round(-lo[1], 2)], "r": [round(-hi[0], 2), round(-lo[0], 2)], "u": [round(lo[2], 2), round(hi[2], 2)]},
        "size_m": {"length": round(hi[1] - lo[1], 1), "width": round(hi[0] - lo[0], 1), "height": round(hi[2] - lo[2], 1)},
        "materials": materials,
        "wear_layer": {"name": "Wear", "exported_as": "COLOR_0", "red": "exposed edges", "green": "crevices and underside grime",
                       "note": "the far exterior plating (single faces metres across) carries a low, patchy red rather than edge wear", **wear},
        "uv": "box projection, 1 UV unit = 1 metre",
        "pads": [{"name": f"pad_{n}", "centre": [pad[0], pad[1], 0.0], "nose": list(PAD_NOSE), "size_m": PAD_SIZE, "clear_height_m": FRAME_TOP - 0.9,
                  "ramp_foot_lands_at": [round(pad[0] - 8.3, 2), pad[1], 0.0],
                  "note": "painted square %.0f m on a side, nothing over it up to the field frame's beams (which run round the deck's edge, not over the pads); "
                          "above the frame it is open to space" % PAD_SIZE} for n, pad in enumerate(PADS, start=1)],
        "approach": {"point": list(APPROACH_POINT), "facing": [round(v, 4) for v in toward],
                     "note": "dead ahead of the deck, inside the gap in the ring; from here the deck's open front and both pads are in view"},
        "lights": kit.LIGHTS,
        "npc_spots": kit.NPC_SPOTS,
        "walk_paths": [{"name": path["name"], "note": path["note"], "closed": True, "points": [[p[0], p[1], 0.0] for p in path["points"]]} for path in WALK_PATHS],
        "player_spots": {"arrivals": ARRIVALS},
        "layout": {
            "hall": {"f": [HALL_F0, HALL_F1], "r": [-HALL_R, HALL_R], "ceiling_u": {"aisles": AISLE_H, "nave": NAVE_H}},
            "doorways": [{"centre": [(HALL_F1 + FACADE_F) / 2, side * DOOR_R, 0.0], "width_m": 2 * DOOR_HALF - 0.14, "height_m": DOOR_H - 0.07, "through_wall_f": [HALL_F1, FACADE_F]}
                         for side in (-1, 1)],
            "well": {"centre": [WELL_F, 0.0, 0.0], "railing_apothem_m": WELL_A, "glass_u": -WELL_DEPTH},
            "sunken_lounge": {"f": [BAY_F0, BAY_F1], "r": [-BAY_R, -RAMP_R0], "u": LOUNGE_U, "ramps_deg": round(math.degrees(math.atan2(-LOUNGE_U, RAMP_R1 - RAMP_R0)), 1)},
            "bar_lounge": {"f": [BAY_F0, BAY_F1], "r": [HALL_R, BAY_R], "u": 0.0},
            "deck": {"f": [DECK_F0, DECK_F1], "r": [-DECK_R, DECK_R], "u": 0.0, "kerb_and_railing_along_f": DECK_F1, "railing_top_u": KERB_H + DECK_RAIL},
            "field_frame_top_u": FRAME_TOP,
        },
    }
    assert len(kit.LIGHTS) <= 40, f"{len(kit.LIGHTS)} lights: the game wants 40 at most"
    assert 10 <= len(kit.NPC_SPOTS) <= 16, f"{len(kit.NPC_SPOTS)} npc spots"
    report["integration"] = [
        "station.glb and station_collision.glb are exported exactly as the ship is (Blender -Y forward, +Z up, glTF +Y up): the ship's import code turns them the same way. "
        "Both share one origin: the station's axis at deck level.",
        "station_collision.glb is one mesh of simple closed solids (floors, walls, railings as thin boxes, furniture as boxes, coarse hulls outside). "
        "Use it as the complex collision ('use complex as simple'); do not build convex hulls from it. station.glb needs no collision of its own.",
        "Gravity is along -u everywhere aboard. Walkable floors: u = 0 (deck, hall, right-hand bay), u = %.1f (sunken lounge), joined by two 10-degree ramps." % LOUNGE_U,
        "Materials: one tiling material per slot from `materials` (base_color linear, metallic, roughness, glow_nits, paint = share that chips to bare metal by the Wear layer's red). "
        "'glass' is the ship's translucent two-sided glass. field_glow is meant to stay faint.",
        "Pads: land with the ship's origin over `centre`, its feet on u = 0 (origin at u = gear height), nose along `nose` (+f, out to space): the tail ramp then comes down "
        "toward the hall, its foot 8.3 m behind the centre, 14 m from the pad's back edge and about 27 m from the hall's doors.",
        "lights: one point light each. lumens_suggested are sized for the game's daylight exposure; kinds beginning nav_ and beacon_ are coloured marker lights.",
        "npc_spots: `point` is on the floor; for pose 'sit' it is the floor under the seat (seat tops are 0.47 m above it, bar stools 0.74 m).",
        "The stand-in planet in the previews is not part of the model.",
    ]
    if not run_checks:
        return report

    visible = kit.Probe(station)
    solid = kit.Probe(collision)
    start = ARRIVALS["point"]

    # 1. Everywhere a person can stand, on the collision model.
    cells, steps, _ = walker(solid, start, (0.12, 0.35, 1.0, 1.7))
    clearance = clearance_map(cells, steps)
    inside = [key for key in cells if cell_point(*key)[0] < FACADE_F]
    area = {"interior_m2": round(len(inside) * STEP * STEP, 0), "deck_m2": round((len(cells) - len(inside)) * STEP * STEP, 0),
            "note": "floor where a 0.3 m body can stand, so it stops 0.3 m short of every wall, counter and chair; the bare floor is about a fifth more"}
    report["walkable_area"] = area

    # 2. Routes: pads -> hall -> every npc spot, measured on the visible model.
    best, back = routes_from(cells, steps, clearance, start)
    origin = point_cell(start[0], start[1])
    routes = {}
    worst = {"steepest_slope_deg": 0.0, "largest_step_m": 0.0, "min_headroom_m": 99.0, "min_width_m": 99.0, "min_width_behind_counter_m": 99.0}
    targets = [(f"pad_{n}", [pad[0] - 8.3, pad[1], 0.0], False) for n, pad in enumerate(PADS, start=1)]
    targets += [(f"npc_{n:02d}_{spot['role']}", spot["point"], spot["role"] in ("trader", "bartender", "dock_master")) for n, spot in enumerate(kit.NPC_SPOTS)]
    unreachable = []
    for name, point, staff in targets:
        target, off = nearest_cell(cells, point)
        if target is None or target not in best:
            unreachable.append(name)
            continue
        path = path_to(back, origin, target)
        points = smooth([cell_point(*cell) for cell in path])
        if name.startswith("pad"):
            points = points[::-1]
        result = measure_route(visible, points, cells, staff_tail=9.0 if staff else 0.0)
        result["ends_m_from_spot"] = round(off, 2)
        result["clearance_at_spot_m"] = round(clearance_at((visible, solid), kit.Vector(point), point[2], 0.6), 2) if off < 0.2 else None
        routes[name] = result
        worst["steepest_slope_deg"] = max(worst["steepest_slope_deg"], result["steepest_slope_deg"])
        worst["largest_step_m"] = max(worst["largest_step_m"], result["largest_step_m"])
        if isinstance(result["min_headroom_m"], float):
            worst["min_headroom_m"] = min(worst["min_headroom_m"], result["min_headroom_m"])
        worst["min_width_m"] = min(worst["min_width_m"], result["min_width_m"])
        if result["min_width_behind_counter_m"] is not None:
            worst["min_width_behind_counter_m"] = min(worst["min_width_behind_counter_m"], result["min_width_behind_counter_m"])
    doors = []
    for side in (-1, 1):
        c = side * DOOR_R
        f = (HALL_F1 + FACADE_F) / 2
        widths, heights = [], []
        for ff in (HALL_F1 - 0.05, f, FACADE_F + 0.05):
            for z in (0.3, 1.2, 2.2):
                left, _ = visible.cast((ff, c, z), (0, -1, 0), 20.0)
                right, _ = visible.cast((ff, c, z), (0, 1, 0), 20.0)
                widths.append((left or 20.0) + (right or 20.0))
            for dr in (-1.5, 0.0, 1.5):
                up, _ = visible.cast((ff, c + dr, 0.1), (0, 0, 1), 20.0)
                heights.append((up or 20.0) + 0.1)
        doors.append({"at_r": c, "clear_width_m": round(min(widths), 2), "clear_height_m": round(min(heights), 2)})
    report["walk_check"] = {
        "how": "routes found on the collision model for a 0.3 m body, from the arrivals spot to the foot of a landed ship's ramp on each pad and to every npc spot "
               "(for seated spots, to the nearest standing place), then walked on the visible model in 2 cm steps",
        **{k: (round(v, 3) if v < 90 else None) for k, v in worst.items()},
        "largest_step_note": "the joints between floor plates are 12 mm wide and 12 mm deep; painted markings stand 3 mm proud; nothing else steps",
        "min_width_note": "min_width_m is the clear width across the route outside the staff side of counters; behind a counter (the last 9 m of a route to a trader, "
                          "the bartender or the dock master) the least width is min_width_behind_counter_m",
        "doorways": doors,
        "unreachable": unreachable,
        "routes": routes,
    }

    # 3. Strolling loops: every leg clear of obstacles by 0.6 m, on both models.
    loops = []
    for path in WALK_PATHS:
        points = path["points"] + [path["points"][0]]
        least, least_at, off_floor = 0.6, None, 0
        for a, b in zip(points, points[1:]):
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            for k in range(int(length / 0.2) + 1):
                p = (a[0] + (b[0] - a[0]) * k * 0.2 / length, a[1] + (b[1] - a[1]) * k * 0.2 / length)
                if point_cell(*p) not in cells:
                    off_floor += 1
                    continue
                here = clearance_at((visible, solid), p, cells[point_cell(*p)], 0.6)
                if here < least:
                    least, least_at = here, [round(p[0], 2), round(p[1], 2)]
        loops.append({"name": path["name"], "least_clearance_m": round(least, 2), "least_clearance_at": least_at,
                      "clear_by_0.6_m": bool(least >= 0.6 and off_floor == 0), "samples_off_the_floor": off_floor})
    report["walk_paths_check"] = loops

    # 4. Can anybody leave the floor? A walker that climbs over anything lower than 1.1 m.
    vault_cells, _, vault_escapes = walker(solid, start, (1.08, 1.6), vault=True)
    seen_cells, _, seen_escapes = walker(visible, start, (1.11, 1.14, 1.37, 1.39), vault=True)
    fs = [cell_point(*key)[0] for key in vault_cells]
    rs = [cell_point(*key)[1] for key in vault_cells]
    report["enclosure_check"] = {
        "how": "a walker that steps over anything lower than 1.1 m (counters, benches, kerbs) floods out from the arrivals spot on a 0.25 m grid; an escape is a clear "
               "step on to a place with no floor within 0.8 m below. Run on the collision model (rays 1.08 and 1.6 m above the floor) and on the visible model "
               "(rays at the height of the top rails: 1.11 and 1.14 m, and 1.37 and 1.39 m for the taller rail on the deck's kerb)",
        "collision_model": {"cells_reached": len(vault_cells), "escapes": len(vault_escapes), "examples": vault_escapes[:6]},
        "visible_model": {"cells_reached": len(seen_cells), "escapes": len(seen_escapes), "examples": seen_escapes[:6]},
        "reached_bounds": {"f": [round(min(fs), 2), round(max(fs), 2)], "r": [round(min(rs), 2), round(max(rs), 2)]},
        "enclosed": bool(not vault_escapes and not seen_escapes),
    }

    # 5. Collision floors against the floors people see.
    rng = random.Random(9)
    on_top, in_joint, worst_top, worst_any, missing, total_gap = 0, 0, 0.0, 0.0, 0, 0.0
    worst_at = None
    for key, h in cells.items():
        f, r = cell_point(*key)
        f += rng.uniform(-0.12, 0.12)
        r += rng.uniform(-0.12, 0.12)
        seen = visible.floor(f, r, h, above=0.25, below=0.4)
        felt = solid.floor(f, r, h, above=0.25, below=0.4)
        if seen is None or felt is None:
            missing += 1
            continue
        gap = abs(seen - felt)
        worst_any = max(worst_any, gap)
        if gap > 0.005 and seen < felt and gap <= 0.0125:
            in_joint += 1            # the sample fell into a joint between two floor plates
            continue
        on_top += 1
        total_gap += gap
        if gap > worst_top:
            worst_top, worst_at = gap, [round(f, 2), round(r, 2), round(seen, 4), round(felt, 4)]
    pads = []
    for n, pad in enumerate(PADS, start=1):
        lowest, highest, overhead = 9.0, -9.0, None
        for a in range(-34, 35, 2):
            for b in range(-34, 35, 2):
                f, r = pad[0] + a * 0.5, pad[1] + b * 0.5
                top = visible.floor(f, r, 0.0, above=3.0, below=1.0)
                lowest, highest = min(lowest, top), max(highest, top)
                up, _ = visible.cast((f, r, 0.05), (0, 0, 1), 400.0)
                if up is not None:
                    overhead = min(overhead or 999.0, up)
        pads.append({"name": f"pad_{n}", "surface_u_min": round(lowest, 4), "surface_u_max": round(highest, 4), "area_checked_m": 34.0,
                     "anything_overhead_within_400_m": overhead is not None, "lowest_overhead_m": overhead})
    report["collision_check"] = {
        "how": "under every standing place (one random point in each 0.25 m cell) the visible floor and the collision floor are found by casting down",
        "samples": on_top + in_joint, "samples_on_plate_tops": on_top, "samples_in_plate_joints": in_joint,
        "largest_difference_on_plate_tops_m": round(worst_top, 4), "largest_difference_at": worst_at,
        "mean_difference_m": round(total_gap / max(on_top, 1), 5), "largest_difference_anywhere_m": round(worst_any, 4),
        "within_5_mm": bool(worst_top <= 0.005), "samples_with_no_floor": missing,
        "joint_note": "joints between floor plates are 12 mm wide and 12 mm deep; the collision floor bridges them",
        "pads": pads,
    }
    return report
