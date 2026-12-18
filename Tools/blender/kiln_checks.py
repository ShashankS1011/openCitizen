"""The Kiln's checks, by ray casting against the two meshes that are exported (Tycho Deep's checks,
adapted: tycho_checks.py, with Highport's grid walker from station_checks.py).

* walk: the walker finds everywhere a 0.3 m body can stand on the collision model's floors and paving,
  starting at the arrivals spot; routes from there to the foot of a landed ship's ramp on each pad, to
  the surface spot and to every npc spot are then measured on the visible model.
* paths: every leg of every strolling loop is on a floor, at the height the loop says, with headroom,
  and clear of both models by 0.6 m.
* nav: the game's own way of joining the loops and the spots into a walk network
  (ASpaceSite::BuildNav) is repeated here.
* spots: each spot has its floor under it, on both models, and is not inside anything.
* pads: nothing stands on a pad or hangs over it, and nothing taller than a metre stands within five
  metres of one.
* enclosure: with the airlock's outer door stopped up, a walker that vaults anything lower than 1.1 m
  cannot leave the hall (the walls, the window and the glazed partition all hold).
* collision: the collision floor against the floor people see, under every standing place.
"""

import math
import random

from mathutils import Vector

import kiln_kit as kit
import kiln_plan as plan
from kiln_kit import TOP
from station_checks import (STEP, cell_point, clearance_at, clearance_map, measure_route, nearest_cell, path_to, point_cell, routes_from, smooth, walker)
from tycho_checks import Solid, clear_way

C1, C2 = plan.walk_mid(plan.PADS[0]), plan.walk_mid(plan.PADS[1])
LANE = 1.1
STREET_N, STREET_S = plan.STREET["f"][1] - 1.6, plan.STREET["f"][0] + 1.6
PAD_TURN = plan.PAD_NORTH + 1.4
ROAD_S, ROAD_N = plan.WORKS_ROAD["f"][0] + 1.6, plan.WORKS_ROAD["f"][1] - 1.6
WEST = (plan.WEST_ROAD["r"][0] + plan.WEST_ROAD["r"][1]) / 2


def pts(points):
    return [(round(f, 3), round(r, 3), TOP) for f, r in points]


# The strollers' loops (f, r, u), all on the one level. Straight from point to point.
WALK_PATHS = [
    {"name": "field_round", "note": "from the airlock's outer door across the forecourt, west along the street and down pad 1's walk to the pad's edge and back, "
                                    "east along the street and down pad 2's walk to its edge and back (it turns 1.4 m short of each pad and never steps on one)",
     "points": pts([(-0.4, -1.0), (STREET_N, -1.0), (STREET_N, C1 - LANE), (PAD_TURN, C1 - LANE), (PAD_TURN, C1 + LANE), (STREET_S, C1 + LANE), (STREET_S, C2 - LANE),
                    (PAD_TURN, C2 - LANE), (PAD_TURN, C2 + LANE), (STREET_N, C2 + LANE), (STREET_N, 1.0), (-0.4, 1.0)])},
    {"name": "hall_round", "note": "round the hall: in at the door, past the dock desk, the bunks' partition and the assay counter to the window, back past the bar and the repair bench",
     "points": pts([(7.6, 0.0), (9.5, 2.7), (12.5, 2.75), (15.7, 2.7), (16.7, 0.0), (16.6, -3.6), (12.5, -2.75), (9.5, -2.7)])},
    {"name": "works_round", "note": "up the west road from the street to the works road, east along it past the rover park to the smelter, back along its north side with a turn "
                                    "up to the drill floor under the derrick, past the lumenite store and down the west road again",
     "points": pts([(-2.0, WEST + LANE), (ROAD_S, WEST + LANE), (ROAD_S, 31.0), (ROAD_N, 31.0), (ROAD_N, 1.2), (43.6, 1.2), (43.6, -1.2), (ROAD_N, -1.2),
                    (ROAD_N, WEST - LANE), (-2.0, WEST - LANE)])},
]
ARRIVALS = {"point": [plan.HALL["f"][0] + 0.9, 0.0, TOP], "facing": [1.0, 0.0, 0.0],
            "note": "just inside the hall's door (the inner door of the airlock, the way in from the field), looking across the hall to the window on to the works"}
SURFACE = {"point": [29.0, -6.0, TOP], "facing": [0.9615, 0.2747, 0.0],
           "note": "outside on the works road, north of the hall, looking at the derrick over the shaft head"}


def plugged_collision():
    """The collision model with the airlock's outer door stopped up."""
    count = len(kit.COLLIDERS)
    out = plan.LOCK_OUT
    kit.cbox((out - 0.24, -2.6, 0.0), (out - 0.04, 2.6, 3.2), tag="plug")
    obj = kit.build_collision_object("kiln_collision_plugged")
    del kit.COLLIDERS[count:]
    return obj


def check_nav(collision_probe, spots):
    solid = Solid(collision_probe)
    nodes, path_of = [], []
    for which, path in enumerate(WALK_PATHS):
        points = [Vector(p) for p in path["points"]]
        for i, a in enumerate(points):
            b = points[(i + 1) % len(points)]
            steps = max(int(math.ceil((b - a).length / 5.0)), 1)
            for step in range(steps):
                nodes.append(a.lerp(b, step / steps))
                path_of.append(which)
    crossings, nearest = {}, {}
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            if path_of[i] == path_of[j]:
                continue
            key = f"{WALK_PATHS[path_of[i]]['name']} - {WALK_PATHS[path_of[j]]['name']}"
            d = (nodes[i] - nodes[j]).length
            if d < 11.0 and clear_way(solid, nodes[i], nodes[j]):
                crossings[key] = crossings.get(key, 0) + 1
                nearest[key] = round(min(nearest.get(key, 99.0), d), 2)
    group = list(range(len(WALK_PATHS)))

    def find(x):
        while group[x] != x:
            x = group[x]
        return x

    names = [p["name"] for p in WALK_PATHS]
    for key in crossings:
        a, b = key.split(" - ")
        group[find(names.index(a))] = find(names.index(b))
    reached, unreached, strict, farthest_join = [], [], 0, 0.0
    for index, spot in enumerate(spots):
        at = Vector(spot["point"])
        near = sorted((n for n in nodes if (n - at).length < 32.0), key=lambda n: (n - at).length)[:10]
        joined = [n for n in near if clear_way(solid, at, n)]
        if any(clear_way(solid, at, n, both_sides=True) for n in near):
            strict += 1
        label = f"{index:02d} {spot['role']} ({spot['pose']}): {spot['note'][:56]}"
        (reached if joined else unreached).append(label)
        if joined:
            farthest_join = max(farthest_join, (joined[0] - at).length)
    farthest = max(nodes, key=lambda n: n[0] * n[0] + n[1] * n[1])
    return {"how": "ASpaceSite::BuildNav repeated on the collision model: the loops cut into steps of 5 m or less; two points of different loops are joined when they are "
                   "within 11 m with a clear way between them (traces at 0.45 and 1.15 m, no floor more than 0.38 m off the line); each spot is joined to the nearest "
                   "of the ten loop points within 32 m that it has a clear way to. A trace passes out through the back of a face, as the game's does, so a seat's own "
                   "box does not stop the trace from the floor under it",
            "loop_points": len(nodes), "crossings_between_loops": crossings, "nearest_joined_points_m": nearest,
            "loops_form_one_network": len({find(i) for i in range(len(WALK_PATHS))}) == 1,
            "spots": len(spots), "spots_reached": len(reached), "spots_reached_if_traces_stopped_by_back_faces_too": strict, "spots_not_reached": unreached,
            "farthest_spot_from_its_loop_point_m": round(farthest_join, 2),
            "gate": {"point": [round(farthest[0], 2), round(farthest[1], 2), round(farthest[2], 2)],
                     "note": "the loop point farthest from the origin, which the game takes as the way in and out of the place: it is the end of field_round's "
                             "turn on pad 2's walk, 1.4 m north of the pad's edge" if farthest[0] < -20.0 and farthest[1] > 0.0 else "the loop point farthest from the origin"}}


def check_paths(visible, collision):
    results = []
    for path in WALK_PATHS:
        points = [Vector(p) for p in path["points"]]
        tightest, where, worst_gap, missing, headroom, head_at, steepest, total = 99.0, None, 0.0, 0, 99.0, None, 0.0, 0.0
        for a, b in zip(points, points[1:] + points[:1]):
            flat = Vector((b[0] - a[0], b[1] - a[1], 0.0))
            length = flat.length
            total += (b - a).length
            steepest = max(steepest, math.degrees(math.atan2(abs(b[2] - a[2]), length)))
            count = int(length / 0.2) + 1
            for i in range(count + 1):
                p = a.lerp(b, min(1.0, i * 0.2 / length))
                floors = []
                for probe in (visible, collision):
                    d, _ = probe.cast((p[0], p[1], p[2] + 0.5), (0, 0, -1), 1.2)
                    if d is None:                       # (a ray can slip down the seam where two slabs abut: look a hair to one side)
                        d, _ = probe.cast((p[0] + 0.004, p[1] + 0.004, p[2] + 0.5), (0, 0, -1), 1.2)
                    floors.append(None if d is None else p[2] + 0.5 - d)
                if floors[1] is None or floors[0] is None:
                    missing += 1
                    continue
                worst_gap = max(worst_gap, abs(floors[1] - p[2]), abs(floors[0] - p[2]))
                up, _ = visible.cast((p[0], p[1], p[2] + 0.3), (0, 0, 1), 60.0)
                if up is not None and up + 0.3 < headroom:
                    headroom, head_at = up + 0.3, [round(p[0], 2), round(p[1], 2)]
                here = clearance_at((visible, collision), p, max(floors[1], p[2]), 0.9)
                if here < tightest:
                    tightest, where = here, [round(p[0], 2), round(p[1], 2)]
        results.append({"name": path["name"], "length_m": round(total, 1), "clearance_m": round(tightest, 2) if tightest < 0.9 else "0.9 or more", "tightest_at": where if tightest < 0.9 else None,
                        "largest_gap_between_path_and_floor_m": round(worst_gap, 3), "points_with_no_floor": missing,
                        "min_headroom_m": round(headroom, 2) if headroom < 90 else "open", "min_headroom_at": head_at, "steepest_leg_deg": round(steepest, 2),
                        "clear_by_0.6_m": bool(tightest >= 0.6 and missing == 0 and worst_gap < 0.03)})
    return results


def check_spots(visible, collision, spots):
    results, bad = [], []
    for index, spot in enumerate(spots):
        at = list(spot["point"])
        fx, fy = spot["facing"][0], spot["facing"][1]
        tries = [(0.0, 0.0)]
        if spot["pose"] == "sit":                 # a seat hides the floor under itself: look behind it, beside it and in front of it
            tries = [(-fx * 0.75, -fy * 0.75), (fy * 0.6, -fx * 0.6), (-fy * 0.6, fx * 0.6), (fx * 0.6, fy * 0.6)]
        floors = [None, None]
        on_floor = False
        for dx, dy in tries:
            floors = []
            for probe in (visible, collision):
                d, _ = probe.cast((at[0] + dx, at[1] + dy, at[2] + 0.5), (0, 0, -1), 1.2)
                floors.append(None if d is None else round(at[2] + 0.5 - d, 3))
            on_floor = all(f is not None and abs(f - at[2]) < 0.02 for f in floors)
            if on_floor:
                break
        entry = {"spot": f"{index:02d} {spot['role']} ({spot['pose']})", "note": spot["note"], "floor_seen_u": floors[0], "floor_felt_u": floors[1], "on_its_floor": on_floor,
                 "indoors": plan.indoors(at[0], at[1])}
        if spot["pose"] == "sit":
            seat, _ = visible.cast((at[0], at[1], at[2] + 1.2), (0, 0, -1), 1.3)
            entry["seat_top_above_floor_m"] = None if seat is None else round(1.2 - seat, 2)
            up, _ = visible.cast((at[0], at[1], at[2] + 1.25), (0, 0, 1), 60.0)
            entry["headroom_m"] = round(up + 1.25, 2) if up is not None else "open"
            ok = on_floor and entry["seat_top_above_floor_m"] is not None and 0.35 < entry["seat_top_above_floor_m"] < 0.85
        else:
            least = clearance_at((visible, collision), at, at[2], 0.6)
            up, _ = visible.cast((at[0], at[1], at[2] + 0.3), (0, 0, 1), 60.0)
            entry["clearance_m"] = round(least, 2)
            entry["headroom_m"] = round(up + 0.3, 2) if up is not None else "open"
            need = 0.2 if spot["pose"] == "lean" else 0.3
            ok = on_floor and least >= need and (up is None or up + 0.3 >= 2.1)
            if spot["pose"] == "lean":                # something real to lean on, within arm's reach in front
                hits = [probe.cast((at[0], at[1], at[2] + z), (fx, fy, 0), 1.0)[0] for probe in (visible, collision) for z in (0.5, 0.8, 1.0)]
                hits = [d for d in hits if d is not None]
                entry["ledge_ahead_m"] = round(min(hits), 2) if hits else None
                ok = ok and bool(hits) and min(hits) <= 0.75
        entry["ok"] = bool(ok)
        results.append(entry)
        if not ok:
            bad.append(entry["spot"] + ": " + spot["note"][:50])
    return {"how": "the floor under each spot on both models (for a seat: just behind it, beside it or in front of it), the nearest thing looking 16 ways at 0.3, 1.0 and "
                   "1.7 m (0.3 m wanted for someone standing, 0.2 m for someone leaning), the headroom; for a seat, its top 0.35 to 0.85 m above the floor; for someone "
                   "leaning, something solid within 0.75 m in front of them between 0.5 and 1.0 m up. Spots outdoors stand on paving (indoors says which are under the hall's roof)",
            "all_ok": not bad, "not_ok": bad, "spots": results}


def check_pads(visible, collision):
    """Nothing stands on a pad or hangs over it; nothing taller than a metre stands within PAD_KEEP_CLEAR of its square."""
    out = {}
    keep = plan.PAD_KEEP_CLEAR
    for pad in plan.PADS:
        cf, cr = pad["centre"]
        size = pad["size"]
        h = size / 2
        lowest, highest, deepest, worst_at, count = 999.0, -9.0, 9.0, None, 0
        steps = int(size / 1.0)
        for i in range(steps + 1):
            for j in range(steps + 1):
                f = cf - h + 0.05 + (size - 0.1) * i / steps
                r = cr - h + 0.05 + (size - 0.1) * j / steps
                for probe in (visible, collision):
                    count += 1
                    down, _ = probe.cast((f, r, 300.0), (0, 0, -1), 320.0)
                    up, _ = probe.cast((f, r, TOP + 0.25), (0, 0, 1), 400.0)
                    if up is not None and up + 0.25 < lowest:
                        lowest, worst_at = up + 0.25, [round(f, 1), round(r, 1)]
                    if down is not None:
                        highest = max(highest, 300.0 - down)
                        deepest = min(deepest, 300.0 - down)
        # the band round the pad
        tallest, tall_at, band_rays = 0.0, None, 0
        reach = h + keep
        n = int(2 * reach / 0.5)
        for i in range(n + 1):
            for j in range(n + 1):
                f, r = cf - reach + 2 * reach * i / n, cr - reach + 2 * reach * j / n
                if abs(f - cf) < h and abs(r - cr) < h:
                    continue
                band_rays += 1
                for probe in (visible, collision):
                    down, _ = probe.cast((f, r, 300.0), (0, 0, -1), 320.0)
                    if down is not None and 300.0 - down > tallest:
                        tallest, tall_at = 300.0 - down, [round(f, 1), round(r, 1)]
        nearest_tall = None
        for ring in range(0, 40):
            d = h + keep + ring * 0.5
            found = False
            m = int(8 * d / 0.5)
            for k in range(m):
                t = k / m * 8.0
                side, e = int(t // 2), (t % 2 - 1.0) * d
                f, r = ((cf + e, cr - d), (cf + d, cr + e), (cf + e, cr + d), (cf - d, cr + e))[side]
                down, _ = visible.cast((f, r, 300.0), (0, 0, -1), 320.0)
                if down is not None and 300.0 - down > 1.0:
                    found = True
                    break
            if found:
                nearest_tall = round(d - h, 1)
                break
        out[pad["name"]] = {"rays": count, "lowest_thing_over_the_pad_m": "open sky" if lowest > 900 else round(lowest, 2), "at": worst_at,
                            "surface_u_max": round(highest, 4), "surface_u_min": round(deepest, 4),
                            "tallest_thing_within_%.0f_m_of_the_square_m" % keep: round(tallest, 2), "tallest_at": tall_at, "band_rays": band_rays,
                            "nearest_thing_over_1_m_is_this_far_from_the_square_m": nearest_tall,
                            "clear": bool(lowest > 900 and highest < TOP + 0.07 and deepest > -0.05 and tallest <= 1.0)}
    return out


def run_checks(model, collision, spots):
    visible = kit.Probe(model)
    solid = kit.Probe(collision)
    stopped_obj = plugged_collision()
    stopped = kit.Probe(stopped_obj)
    report = {}
    start = ARRIVALS["point"]

    # 1. Everywhere a person can stand, on the collision model: the hall, the airlock, and all the paving outside.
    cells, steps, _ = walker(solid, start, (0.12, 0.35, 1.0, 1.7))
    clearance = clearance_map(cells, steps)
    indoor = [key for key in cells if plan.indoors(*cell_point(*key))]
    report["walkable_area"] = {"pressurised_m2": round(len(indoor) * STEP * STEP, 0), "paved_outdoors_m2": round((len(cells) - len(indoor)) * STEP * STEP, 0),
                               "note": "floor where a 0.3 m body can stand, so it stops 0.3 m short of every wall, counter and seat. Outdoors only the paving is counted "
                                       "(the game's own ground carries on beyond it at u = 0, 6 cm lower, down a chamfer)"}
    best, back = routes_from(cells, steps, clearance, start)
    origin = point_cell(start[0], start[1])
    targets = [(pad["name"], [plan.ramp_foot(pad)[0], plan.ramp_foot(pad)[1], TOP], False) for pad in plan.PADS]
    targets.append(("surface_spot", SURFACE["point"], False))
    targets += [(f"npc_{n:02d}_{spot['role']}", spot["point"], spot["role"] in ("trader", "bartender", "dock_master", "mechanic")) for n, spot in enumerate(spots)]
    routes, unreachable = {}, []
    worst = {"steepest_slope_deg": 0.0, "largest_step_m": 0.0, "min_headroom_m": 99.0, "min_width_m": 99.0, "min_width_behind_counter_m": 99.0}
    seats = {f"npc_{n:02d}_{spot['role']}": spot for n, spot in enumerate(spots) if spot["pose"] == "sit"}
    for name, point, staff in targets:
        if name in seats:                           # walk to where someone would stand to sit down: behind the seat
            point = [point[0] - seats[name]["facing"][0] * 0.75, point[1] - seats[name]["facing"][1] * 0.75, point[2]]
        target, off = nearest_cell(cells, point)
        if target is None or target not in best:
            unreachable.append(name)
            continue
        path = path_to(back, origin, target)
        points = smooth([cell_point(*cell) for cell in path])
        if name.startswith("pad"):
            points = points[::-1]
        result = measure_route(visible, points, cells, staff_tail=6.0 if staff else (2.5 if name in seats else 0.0))
        result["ends_m_from_spot"] = round(off, 2)
        routes[name] = result
        worst["steepest_slope_deg"] = max(worst["steepest_slope_deg"], result["steepest_slope_deg"])
        worst["largest_step_m"] = max(worst["largest_step_m"], result["largest_step_m"])
        if isinstance(result["min_headroom_m"], float):
            worst["min_headroom_m"] = min(worst["min_headroom_m"], result["min_headroom_m"])
        worst["min_width_m"] = min(worst["min_width_m"], result["min_width_m"])
        if result["min_width_behind_counter_m"] is not None:
            worst["min_width_behind_counter_m"] = min(worst["min_width_behind_counter_m"], result["min_width_behind_counter_m"])
    report["walk_check"] = {
        "how": "routes found on the collision model for a 0.3 m body, from the arrivals spot to the foot of a landed ship's ramp on each pad, to the surface spot and "
               "to every npc spot (for seats, to the standing place behind them), then walked on the visible model in 2 cm steps",
        **{k: (round(v, 3) if v < 90 else None) for k, v in worst.items()},
        "largest_step_note": "floor joints and painted lines stand 2 to 4 mm proud, door thresholds 4 mm, engine scorches on the pads 8 mm",
        "pad_walks_m": {name: routes[name]["length_m"] for name in routes if name.startswith("pad")},
        "unreachable": unreachable,
        "slope_note": "there are no ramps or steps anywhere; the steepest half metre measured is where a route cuts the corner of a slab over its chamfered edge (2 cm)",
        "passes": {"every_pad_and_spot_reached": not unreachable, "ramps_8_deg_or_gentler": worst["steepest_slope_deg"] <= 8.5,
                   "no_step_over_2_cm": worst["largest_step_m"] <= 0.02, "headroom_2.2_m_or_more": worst["min_headroom_m"] >= 2.2,
                   "ways_1.6_m_or_wider": worst["min_width_m"] >= 1.6},
        "routes": routes,
    }

    # 2-5.
    report["walk_paths_check"] = check_paths(visible, solid)
    report["nav_check"] = check_nav(solid, spots)
    report["spot_check"] = check_spots(visible, solid, spots)
    report["pad_check"] = check_pads(visible, solid)

    # 6. Can anybody leave the hall other than by the airlock? A walker that climbs over anything lower than 1.1 m, the outer door stopped up.
    vault_cells, _, vault_escapes = walker(stopped, start, (1.08, 1.6), vault=True)
    beyond = [cell_point(*key) for key in vault_cells if not plan.in_hall(*cell_point(*key))]
    fs = [cell_point(*key)[0] for key in vault_cells]
    rs = [cell_point(*key)[1] for key in vault_cells]
    report["enclosure_check"] = {
        "how": "the airlock is stopped up just outside its outer door; a walker that steps over anything lower than 1.1 m (counters, benches, the window's ledge) then "
               "floods out from the arrivals spot on a 0.25 m grid over the collision model (rays 1.08 and 1.6 m above the floor). An escape is a clear step on to a "
               "place with no floor within 0.8 m below; a stray is a cell reached outside the hall's room and the airlock's chamber",
        "cells_reached": len(vault_cells), "escapes": len(vault_escapes), "examples": vault_escapes[:8], "strays": len(beyond), "stray_examples": [[round(a, 2), round(b, 2)] for a, b in beyond[:8]],
        "reached_bounds": {"f": [round(min(fs), 2), round(max(fs), 2)], "r": [round(min(rs), 2), round(max(rs), 2)]},
        "ways_out": ["the airlock in the south wall (both its door openings stand open, 2.5 m wide and 2.5 m high)"],
        "enclosed": bool(not vault_escapes and not beyond),
    }

    # 7. Collision floors against the floors people see.
    rng = random.Random(9)
    compared, worst_gap, worst_at, missing, total_gap, over = 0, 0.0, None, 0, 0.0, 0
    for key, h in cells.items():
        if clearance.get(key, 0.0) < 0.6:           # (not on the slabs' chamfered edges, where the next sample may be off the paving)
            continue
        f, r = cell_point(*key)
        f += rng.uniform(-0.12, 0.12)
        r += rng.uniform(-0.12, 0.12)
        seen = visible.floor(f, r, h, above=0.25, below=0.4)
        felt = solid.floor(f, r, h, above=0.25, below=0.4)
        if seen is None or felt is None:
            missing += 1
            continue
        gap = abs(seen - felt)
        compared += 1
        total_gap += gap
        if gap > 0.01:
            over += 1
        if gap > worst_gap:
            worst_gap, worst_at = gap, [round(f, 2), round(r, 2), round(seen, 4), round(felt, 4)]
    report["collision_check"] = {
        "how": "under every standing place more than 0.6 m from a wall, a counter or a slab's edge (one random point in each 0.25 m cell) the visible floor and the "
               "collision floor are found by casting down",
        "samples": compared, "largest_difference_m": round(worst_gap, 4), "largest_difference_at": worst_at, "mean_difference_m": round(total_gap / max(compared, 1), 5),
        "samples_over_1_cm": over, "samples_with_no_floor": missing, "within_1_cm": bool(worst_gap <= 0.01 and missing == 0),
        "note": "painted lines, floor joints, flush pad lights and scorches stand 2 to 8 mm proud of the collision floor. The bar stools' foot plates (3 cm, no collider "
                "on purpose) are within 0.6 m of the bar and so are not sampled",
    }
    import bpy
    bpy.data.objects.remove(stopped_obj)
    return report
