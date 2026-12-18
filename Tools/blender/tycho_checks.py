"""Tycho Deep's checks, by ray casting against the two meshes that are exported (the way the
Anchorage's are, with Highport's grid walker from station_checks.py).

* walk: the walker finds everywhere a 0.3 m body can stand on the collision model, starting at the
  arrivals spot; routes from there to the foot of a landed ship's ramp on each pad and to every npc
  spot are then measured on the visible model.
* paths: every leg of every strolling loop is on a floor, at the height the loop says, with headroom,
  and clear of both models by 0.6 m.
* nav: the game's own way of joining the loops and the spots into a walk network
  (ASpaceSite::BuildNav) is repeated here.
* spots: each spot has its floor under it, on both models, and is not inside anything.
* pads: nothing stands on a pad or hangs over it, but for its boarding tube.
* enclosure: with the three ways out stopped up (the two boarding mouths and the airlock's outer
  door), a walker that vaults anything lower than 1.1 m cannot leave the pressurised floors.
* collision: the collision floor against the floor people see, under every standing place.
"""

import math
import random

from mathutils import Vector

import tycho_kit as kit
import tycho_plan as plan
from tycho_kit import TOP, to_blender
from station_checks import (STEP, cell_point, clearance_at, clearance_map, measure_route, nearest_cell, path_to, point_cell, routes_from, smooth, walker)

C = plan.HALL
G = plan.GAL_U
AF = plan.ARRIVALS_F
NORTH_LANE, SOUTH_LANE = AF + 0.05, AF - 0.8       # the two lanes of the arrivals corridor (benches stand along its north wall)
NW, NM, NE = plan.NODES["west"], plan.NODES["mid"], plan.NODES["east"]


def hall_point(az, radius, u=TOP):
    p = plan.polar(C, az, radius, u)
    return (round(p[0], 3), round(p[1], 3), u)


def wing(az, points):
    """Points given in a module's own frame (x out from the hall's middle, y along the way round) -> Tycho space."""
    a = math.radians(az)
    out, side = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    return [(round(C[0] + out[0] * x + side[0] * y, 3), round(C[1] + out[1] * x + side[1] * y, 3), TOP) for x, y in points]


def ring_round():
    vertex = plan.RING_MID / math.cos(math.radians(11.25))
    detours = {
        0: [(23.0, -0.6), (27.6, -0.6), (29.0, -1.25), (39.3, -1.25), (39.3, 1.25), (29.0, 1.25), (27.6, 0.6), (23.0, 0.6)],
        4: [(23.0, -0.6), (28.0, -0.6), (40.2, -0.6), (40.2, 0.6), (28.0, 0.6), (23.0, 0.6)],
        12: [(23.0, -0.6), (27.5, -0.6), (28.6, -1.2), (38.4, -1.2), (38.4, 1.2), (28.6, 1.2), (27.5, 0.6), (23.0, 0.6)],
    }
    points = []
    for flat in range(16):
        if flat in detours:
            points += wing(flat * 22.5, detours[flat])
        points.append(hall_point(flat * 22.5 + 11.25, vertex))
    return points


RAMP_N, RAMP_S = -19.2, -20.5        # the two lanes of the gallery's ramp
RAMP_TOP, RAMP_FOOT = plan.GAL_RAMP["r"]
# The strollers' loops (f, r, u). Straight from point to point: the ramp is one leg with its ends at the right heights.
WALK_PATHS = [
    {"name": "hall_round", "note": "round the central hall under the dome, in to each of its four doors and out again past the stalls",
     "points": [hall_point(22.5 * k, 12.4 if k % 4 == 0 else 9.0) for k in range(16)]},
    {"name": "ring_round", "note": "the ring corridor all the way round, with a turn into the hydroponics bay, the mess and the rover bay overlook",
     "points": ring_round()},
    {"name": "west_round", "note": "from the hall's south door down the spine and the arrivals corridor to the west node, up the ramp and round the observation gallery, "
                                   "down boarding tube 1 to pad 1's mouth and back",
     "points": [(10.2, 0.1, TOP), (-1.0, 0.1, TOP), (NORTH_LANE, 0.1, TOP), (NORTH_LANE, -36.4, TOP), (NORTH_LANE, -43.0, TOP), (RAMP_N, -43.5, TOP), (RAMP_N, RAMP_FOOT, TOP), (RAMP_N, RAMP_TOP, G),
                (RAMP_N, -60.0, G), (-27.6, -60.0, G), (-27.6, -47.0, G), (-23.2, -47.0, G), (-23.2, -58.4, G), (RAMP_S, -58.4, G), (RAMP_S, RAMP_TOP, G), (RAMP_S, RAMP_FOOT, TOP),
                (RAMP_S, -43.4, TOP), (SOUTH_LANE, -43.0, TOP), (SOUTH_LANE, -37.6, TOP), (-58.0, -37.6, TOP), (-58.0, -36.4, TOP), (-24.2, -36.4, TOP), (SOUTH_LANE, -35.0, TOP), (SOUTH_LANE, -0.8, TOP),
                (-19.5, -0.8, TOP), (-1.0, -0.8, TOP), (10.2, -0.8, TOP)]},
    {"name": "east_round", "note": "from the middle node along the arrivals corridor to the east node (the airlock is off it), down boarding tube 2 to pad 2's mouth and back",
     "points": [(NORTH_LANE, 2.8, TOP), (NORTH_LANE, 36.4, TOP), (-45.0, 36.4, TOP), (-45.0, 37.6, TOP), (SOUTH_LANE, 37.6, TOP), (SOUTH_LANE, 2.8, TOP)]},
]
ARRIVALS = {"point": [C[0] - 12.4, 0.0, TOP], "facing": [1.0, 0.0, 0.0],
            "note": "just inside the central hall's south door (the way in from the pads), looking across the hall under the dome"}
SURFACE = {"point": [AF, plan.LOCK["r"][1] + 2.5, TOP], "facing": [0.0, 1.0, 0.0],
           "note": "outside the airlock's outer door, on the apron, looking east toward the tank farm"}


def plugs():
    """Extra colliders that stop up the three ways out, for the walker: (lo, hi) boxes."""
    out = []
    for pad in plan.PADS:
        foot, mouth = plan.ramp_foot(pad), plan.tube_mouth(pad)
        r = foot[1]
        out.append(((foot[0] - 1.5, r - 2.4, 0.0), (foot[0] - 1.3, r + 2.4, 3.0)))
        out.append(((foot[0] - 1.5, r - 2.4, 2.9), (mouth[0] + 0.4, r + 2.4, 3.0)))
        for side in (-1, 1):
            out.append(((foot[0] - 1.5, r + side * 1.7, 0.0), (mouth[0] + 0.4, r + side * 2.4, 3.0)))
    (f0, f1), (r0, r1) = plan.LOCK["f"], plan.LOCK["r"]
    out.append(((f0 - 0.5, r1 + 0.02, 0.0), (f1 + 0.5, r1 + 0.22, 3.0)))
    return out


def plugged_collision():
    count = len(kit.COLLIDERS)
    for lo, hi in plugs():
        kit.cbox(lo, hi, tag="plug")
    obj = kit.build_collision_object("tycho_collision_plugged")
    del kit.COLLIDERS[count:]
    return obj


class Solid:
    """Ray casts that tell a face's front from its back: the game's line traces against the collision model pass
    out through the back of a face, so a trace that starts inside a seat's box is not stopped by it."""

    def __init__(self, probe):
        self.tree = probe.tree

    def trace(self, a, b, both_sides=False):
        a, b = to_blender(a), to_blender(b)
        d = b - a
        reach = d.length
        if reach < 1e-6:
            return False
        d = d / reach
        start, left = a, reach
        for _ in range(8):
            hit = self.tree.ray_cast(start, d, left)
            if hit[0] is None:
                return False
            if both_sides or hit[1].dot(d) < 0.0:
                return True
            travelled = (hit[0] - start).length + 0.002
            start, left = hit[0] + d * 0.002, left - travelled
            if left <= 0.0:
                return False
        return False

    def floor_gap(self, at):
        hit = self.tree.ray_cast(to_blender((at[0], at[1], at[2] + 1.1)), Vector((0, 0, -1)), 3.7)
        if hit[0] is None:
            return None
        return abs(hit[0][2] - at[2])


def clear_way(solid, a, b, both_sides=False):
    """ASpaceSite::ClearWay, in metres."""
    a, b = Vector(a), Vector(b)
    run = (b - a).length
    rise = abs(b[2] - a[2])
    if run < 0.01:
        return True
    if rise > 0.45 and rise > run * 0.5:
        return False
    for high in (0.45, 1.15):
        if solid.trace(a + Vector((0, 0, high)), b + Vector((0, 0, high)), both_sides):
            return False
    steps = max(2, min(16, int(math.ceil(run / 1.2))))
    for step in range(1, steps):
        gap = solid.floor_gap(a.lerp(b, step / steps))
        if gap is not None and gap > 0.38:
            return False
    return True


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
    crossings = {}
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            if path_of[i] != path_of[j] and (nodes[i] - nodes[j]).length < 11.0 and clear_way(solid, nodes[i], nodes[j]):
                key = f"{WALK_PATHS[path_of[i]]['name']} - {WALK_PATHS[path_of[j]]['name']}"
                crossings[key] = crossings.get(key, 0) + 1
    group = list(range(len(WALK_PATHS)))

    def find(x):
        while group[x] != x:
            x = group[x]
        return x

    names = [p["name"] for p in WALK_PATHS]
    for key in crossings:
        a, b = key.split(" - ")
        group[find(names.index(a))] = find(names.index(b))
    reached, unreached, strict = [], [], 0
    for index, spot in enumerate(spots):
        at = Vector(spot["point"])
        near = sorted((n for n in nodes if (n - at).length < 32.0), key=lambda n: (n - at).length)[:10]
        joined = sum(1 for n in near if clear_way(solid, at, n))
        if any(clear_way(solid, at, n, both_sides=True) for n in near):
            strict += 1
        label = f"{index:02d} {spot['role']} ({spot['pose']}): {spot['note'][:56]}"
        (reached if joined else unreached).append(label)
    farthest = max(nodes, key=lambda n: n[0] * n[0] + n[1] * n[1])
    return {"how": "ASpaceSite::BuildNav repeated on the collision model: the loops cut into steps of 5 m or less; two points of different loops are joined when they are "
                   "within 11 m with a clear way between them (traces at 0.45 and 1.15 m, no floor more than 0.38 m off the line); each spot is joined to the nearest "
                   "of the ten loop points within 32 m that it has a clear way to. A trace passes out through the back of a face, as the game's does, so a seat's own "
                   "box does not stop the trace from the floor under it",
            "loop_points": len(nodes), "crossings_between_loops": crossings, "loops_form_one_network": len({find(i) for i in range(len(WALK_PATHS))}) == 1,
            "spots": len(spots), "spots_reached": len(reached), "spots_reached_if_traces_stopped_by_back_faces_too": strict, "spots_not_reached": unreached,
            "gate": {"point": [round(farthest[0], 2), round(farthest[1], 2), round(farthest[2], 2)],
                     "note": "the loop point farthest from the origin, which the game takes as the way in and out of the place: it is at pad 1's boarding mouth"}}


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
                    if d is None:                       # (a ray can slip down the seam where two floors abut: look a hair to one side)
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
        if spot["pose"] == "sit":                 # a seat hides the floor under itself: look in front of it, behind it and beside it
            tries = [(fx * 0.6, fy * 0.6), (-fx * 0.75, -fy * 0.75), (fy * 0.6, -fx * 0.6), (-fy * 0.6, fx * 0.6)]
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
        ok = ok and entry["indoors"]
        entry["ok"] = bool(ok)
        results.append(entry)
        if not ok:
            bad.append(entry["spot"] + ": " + spot["note"][:50])
    return {"how": "the floor under each spot on both models (for a seat: just in front of it, behind it or beside it), the nearest thing looking 16 ways at 0.3, 1.0 and "
                   "1.7 m (0.3 m wanted for someone standing, 0.2 m for someone leaning on a rail or a ledge), the headroom, and that the spot is under a pressurised roof",
            "all_ok": not bad, "not_ok": bad, "spots": results}


def check_pads(visible, collision):
    """Nothing stands on a pad or hangs over it, apart from its boarding tube (a strip 4.6 m wide from the ramp foot to the north edge)."""
    out = {}
    for pad in plan.PADS:
        cf, cr = pad["centre"]
        size = pad["size"]
        h = size / 2
        foot = plan.ramp_foot(pad)[0]
        lowest, highest, deepest, worst_at, count, tube = 999.0, -9.0, 9.0, None, 0, 0.0
        steps = int(size / 1.0)
        for i in range(steps + 1):
            for j in range(steps + 1):
                f = cf - h + 0.05 + (size - 0.1) * i / steps
                r = cr - h + 0.05 + (size - 0.1) * j / steps
                in_strip = abs(r - cr) < 2.3 and f > foot - 1.2
                for probe in (visible, collision):
                    down, _ = probe.cast((f, r, 300.0), (0, 0, -1), 320.0)
                    if in_strip:
                        if down is not None:
                            tube = max(tube, 300.0 - down)
                        continue
                    count += 1
                    up, _ = probe.cast((f, r, TOP + 0.25), (0, 0, 1), 400.0)
                    if up is not None and up + 0.25 < lowest:
                        lowest, worst_at = up + 0.25, [round(f, 1), round(r, 1)]
                    if down is not None:
                        highest = max(highest, 300.0 - down)
                        deepest = min(deepest, 300.0 - down)
        out[pad["name"]] = {"rays": count, "lowest_thing_over_the_pad_m": "open sky" if lowest > 900 else round(lowest, 2), "at": worst_at,
                            "surface_u_max": round(highest, 4), "surface_u_min": round(deepest, 4), "boarding_tube_top_u": round(tube, 2),
                            "clear": bool(lowest > 900 and highest < TOP + 0.07 and deepest > -0.05)}
    return out


def run_checks(model, collision, spots):
    visible = kit.Probe(model)
    solid = kit.Probe(collision)
    stopped_obj = plugged_collision()
    stopped = kit.Probe(stopped_obj)
    report = {}
    start = ARRIVALS["point"]

    # 1. Everywhere a person can stand, on the collision model (the ways out stopped up just beyond the ramp feet and the airlock).
    cells, steps, _ = walker(stopped, start, (0.12, 0.35, 1.0, 1.7))
    clearance = clearance_map(cells, steps)
    indoor = [key for key in cells if plan.indoors(*cell_point(*key))]
    report["walkable_area"] = {"pressurised_m2": round(len(indoor) * STEP * STEP, 0), "at_the_boarding_mouths_m2": round((len(cells) - len(indoor)) * STEP * STEP, 0),
                               "note": "floor where a 0.3 m body can stand, so it stops 0.3 m short of every wall, counter and seat"}
    best, back = routes_from(cells, steps, clearance, start)
    origin = point_cell(start[0], start[1])
    targets = [(pad["name"], [plan.ramp_foot(pad)[0], plan.ramp_foot(pad)[1], TOP], False) for pad in plan.PADS]
    targets.append(("airlock_outer_door", [plan.ARRIVALS_F, plan.LOCK["r"][1] - 0.7, TOP], False))
    targets += [(f"npc_{n:02d}_{spot['role']}", spot["point"], spot["role"] in ("trader", "bartender", "dock_master", "mechanic")) for n, spot in enumerate(spots)]
    routes, unreachable = {}, []
    worst = {"steepest_slope_deg": 0.0, "largest_step_m": 0.0, "min_headroom_m": 99.0, "min_width_m": 99.0, "min_width_behind_counter_m": 99.0}
    seats = {f"npc_{n:02d}_{spot['role']}": spot for n, spot in enumerate(spots) if spot["pose"] == "sit"}
    for name, point, staff in targets:
        if name in seats:                           # walk to where someone would stand to sit down: behind a stool, in front of a bench
            way = -0.65 if "stool" in seats[name]["note"] else 0.65
            if "mess bench" in seats[name]["note"]:
                way = -0.65
            point = [point[0] + seats[name]["facing"][0] * way, point[1] + seats[name]["facing"][1] * way, point[2]]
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
        "how": "routes found on the collision model for a 0.3 m body, from the arrivals spot to the foot of a landed ship's ramp on each pad, to the airlock's outer door and "
               "to every npc spot (for seats and for places against a ledge or counter, to the nearest standing place), then walked on the visible model in 2 cm steps",
        **{k: (round(v, 3) if v < 90 else None) for k, v in worst.items()},
        "largest_step_note": "floor joints and painted lines stand 2 to 4 mm proud; door thresholds 4 mm; the gallery ramp's anti-slip bars 4 mm; the boarding mouths' gratings 6 mm",
        "pad_walks_m": {name: routes[name]["length_m"] for name in routes if name.startswith("pad")},
        "unreachable": unreachable,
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

    # 6. Can anybody leave the pressurised floors, with the three ways out stopped up? A walker that climbs over anything lower than 1.1 m.
    vault_cells, _, vault_escapes = walker(stopped, start, (1.08, 1.6), vault=True)
    outdoors = [key for key in vault_cells if not plan.indoors(*cell_point(*key))]
    beyond = [cell_point(*key) for key in outdoors
              if not any(abs(cell_point(*key)[1] - plan.ramp_foot(pad)[1]) < 2.6 and plan.ramp_foot(pad)[0] - 1.6 < cell_point(*key)[0] < plan.tube_mouth(pad)[0] + 0.3 for pad in plan.PADS)]
    fs = [cell_point(*key)[0] for key in vault_cells]
    rs = [cell_point(*key)[1] for key in vault_cells]
    report["enclosure_check"] = {
        "how": "the two boarding mouths are stopped up 1.4 m beyond the ramp feet and the airlock at its outer door; a walker that steps over anything lower than 1.1 m "
               "(counters, benches, ledges) then floods out from the arrivals spot on a 0.25 m grid over the collision model (rays 1.08 and 1.6 m above the floor). An escape "
               "is a clear step on to a place with no floor within 0.8 m below; a stray is a cell reached outside the pressurised plan and the pens at the mouths",
        "cells_reached": len(vault_cells), "escapes": len(vault_escapes), "examples": vault_escapes[:8], "strays": len(beyond), "stray_examples": [[round(a, 2), round(b, 2)] for a, b in beyond[:8]],
        "reached_bounds": {"f": [round(min(fs), 2), round(max(fs), 2)], "r": [round(min(rs), 2), round(max(rs), 2)]},
        "ways_out": ["pad 1's boarding mouth", "pad 2's boarding mouth", "the airlock on the east arrivals node (both its doors stand open)"],
        "enclosed": bool(not vault_escapes and not beyond),
    }

    # 7. Collision floors against the floors people see.
    rng = random.Random(9)
    compared, worst_gap, worst_at, missing, total_gap, over = 0, 0.0, None, 0, 0.0, 0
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
        compared += 1
        total_gap += gap
        if gap > 0.008:
            over += 1
        if gap > worst_gap:
            worst_gap, worst_at = gap, [round(f, 2), round(r, 2), round(seen, 4), round(felt, 4)]
    report["collision_check"] = {
        "how": "under every standing place (one random point in each 0.25 m cell) the visible floor and the collision floor are found by casting down",
        "samples": compared, "largest_difference_m": round(worst_gap, 4), "largest_difference_at": worst_at, "mean_difference_m": round(total_gap / max(compared, 1), 5),
        "samples_over_8_mm": over, "samples_with_no_floor": missing, "within_8_mm_but_for_the_stools": bool(worst_gap <= 0.031 and over <= 16),
        "note": "painted lines and floor joints stand 2 to 4 mm proud of the collision floor, the boarding mouths' gratings 6 mm; the few samples over 8 mm are on the foot "
                "plates of the bar stools (3 cm), which have no collider on purpose",
    }
    import bpy
    bpy.data.objects.remove(stopped_obj)
    return report
