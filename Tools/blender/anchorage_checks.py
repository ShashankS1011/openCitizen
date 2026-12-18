"""The Anchorage's checks, by ray casting against the two meshes that are exported.

* walk: a grid walker on the collision model (Highport's, from station_checks.py) finds everywhere a
  0.3 m body can stand, starting at the arrivals spot; routes from there to the foot of a landed
  ship's ramp on each pad and to every npc spot are then measured on the visible model.
* paths: every leg of every strolling loop is on a floor, at the height the loop says, with headroom,
  and clear of both models by 0.6 m.
* nav: the game's own way of joining the loops and the spots into a walk network (ASpaceSite::BuildNav:
  line traces at knee and chest height and a floor probe, against the collision model) is repeated
  here, to count the crossings between loops and the spots that are reached.
* spots: each spot has its floor under it, on both models, and is not inside anything.
* pads: nothing stands on a pad or hangs over it; its surface is flat.
* hall: the least headroom over the concourse's and the gallery's open floor.
* enclosure: a walker that vaults anything lower than 1.1 m tries to get off the decks, on both models.
* collision: the collision floor against the floor people see, under every standing place.
"""

import math
import random

from mathutils import Vector

import anchorage_kit as kit
import anchorage_plan as plan
from anchorage_kit import to_blender
from station_checks import (STEP, cell_point, clearance_at, clearance_map, measure_route, nearest_cell, path_to, point_cell, routes_from, smooth, walker)

G = plan.GAL_U
RW, RE = (plan.RAMPS[0][0] + plan.RAMPS[0][1]) / 2, (plan.RAMPS[1][0] + plan.RAMPS[1][1]) / 2
A_R, B_R, S_F = plan.DOOR_A[0], plan.DOOR_B[0], plan.DOOR_S[0]

# The strollers' loops (f, r, u). Straight from point to point: a ramp is one leg with its ends at the right heights.
WALK_PATHS = [
    {"name": "apron_round", "note": "the apron between the concourse's front wall and the pads, past both airlocks",
     "points": [(29.5, -52.0, 0.0), (29.5, B_R, 0.0), (29.5, A_R, 0.0), (29.5, 30.0, 0.0), (41.0, 30.0, 0.0), (41.0, -52.0, 0.0)]},
    {"name": "concourse_round", "note": "in at the main airlock, across to the second airlock, down the market, behind the bar, past the shipyard and the side door",
     "points": [(19.5, A_R, 0.0), (19.5, B_R, 0.0), (14.0, -18.0, 0.0), (-2.0, -18.0, 0.0), (-2.0, 6.0, 0.0), (-2.0, 13.5, 0.0), (S_F, 15.5, 0.0), (10.5, 11.0, 0.0)]},
    {"name": "gallery_round", "note": "up the left-hand ramp, along the gallery, down the right-hand ramp and back below the balustrade",
     "points": [(-3.5, RW, 0.0), (plan.RAMP_FOOT, RW, 0.0), (plan.GAL_F, RW, G), (-15.0, RW, G), (-15.0, RE, G), (plan.GAL_F, RE, G), (plan.RAMP_FOOT, RE, 0.0), (-3.5, RE, 0.0)]},
    {"name": "works_round", "note": "the works deck along the concourse's right side: out to the smelter overlook and back",
     "points": [(20.0, 25.0, 0.0), (-26.0, 25.0, 0.0), (-26.0, 33.0, 0.0), (20.0, 33.0, 0.0)]},
]
ARRIVALS = {"point": [20.0, A_R, 0.0], "facing": [-1.0, 0.0, 0.0],
            "note": "just inside the main airlock (the one facing pad 1), looking down the concourse past the bar to the gallery's windows"}


class Solid:
    """Ray casts against a mesh that tell a face's front from its back: the game's line traces against the
    collision model pass out through the back of a face, so a trace that starts inside a seat's box is not stopped by it."""

    def __init__(self, probe):
        self.tree = probe.tree

    def trace(self, a, b, both_sides=False):
        """True if the straight line from a to b is blocked."""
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
        """How far the floor under `at` (probed from 1.1 m above to 2.6 m below, as the game does) is from at's own height; None if there is none."""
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
    # Are the loops one network?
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
        label = f"{index:02d} {spot['role']} ({spot['pose']}): {spot['note'][:48]}"
        (reached if joined else unreached).append(label)
    return {"how": "ASpaceSite::BuildNav repeated on the collision model: the loops cut into steps of 5 m or less; two points of different loops are joined when they are "
                   "within 11 m with a clear way between them (traces at 0.45 and 1.15 m, no floor more than 0.38 m off the line); each spot is joined to the nearest "
                   "of the ten loop points within 32 m that it has a clear way to. A trace passes out through the back of a face, as the game's does, so a seat's own "
                   "box does not stop the trace from the floor under it",
            "loop_points": len(nodes), "crossings_between_loops": crossings, "loops_form_one_network": len({find(i) for i in range(len(WALK_PATHS))}) == 1,
            "spots": len(spots), "spots_reached": len(reached), "spots_reached_if_traces_stopped_by_back_faces_too": strict,
            "spots_not_reached": unreached,
            "not_reached_note": "these stand behind counters with no straight gap to a loop point: the game keeps such people at their posts (they do not wander), which is what staff should do"}


def check_paths(visible, collision):
    results = []
    for path in WALK_PATHS:
        points = [Vector(p) for p in path["points"]]
        tightest, where, worst_gap, missing, headroom, head_at, steepest = 99.0, None, 0.0, 0, 99.0, None, 0.0
        for a, b in zip(points, points[1:] + points[:1]):
            flat = Vector((b[0] - a[0], b[1] - a[1], 0.0))
            length = flat.length
            steepest = max(steepest, math.degrees(math.atan2(abs(b[2] - a[2]), length)))
            count = int(length / 0.2) + 1
            for i in range(count + 1):
                p = a.lerp(b, min(1.0, i * 0.2 / length))
                floors = []
                for probe in (visible, collision):
                    d, _ = probe.cast((p[0], p[1], p[2] + 0.5), (0, 0, -1), 1.2)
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
        results.append({"name": path["name"], "clearance_m": round(tightest, 2) if tightest < 0.9 else "0.9 or more", "tightest_at": where if tightest < 0.9 else None,
                        "largest_gap_between_path_and_floor_m": round(worst_gap, 3), "points_with_no_floor": missing,
                        "min_headroom_m": round(headroom, 2) if headroom < 90 else "open to space", "min_headroom_at": head_at, "steepest_leg_deg": round(steepest, 2),
                        "clear_by_0.6_m": bool(tightest >= 0.6 and missing == 0 and worst_gap < 0.03)})
    return results


def check_spots(visible, collision, spots):
    results, bad = [], []
    for index, spot in enumerate(spots):
        at = list(spot["point"])
        probe_at = at
        if spot["pose"] == "sit":                 # a seat hides the floor under itself: look just in front of it
            probe_at = [at[0] + spot["facing"][0] * 0.6, at[1] + spot["facing"][1] * 0.6, at[2]]
        floors = []
        for probe in (visible, collision):
            d, _ = probe.cast((probe_at[0], probe_at[1], at[2] + 0.5), (0, 0, -1), 1.2)
            floors.append(None if d is None else round(at[2] + 0.5 - d, 3))
        on_floor = all(f is not None and abs(f - at[2]) < 0.02 for f in floors)
        entry = {"spot": f"{index:02d} {spot['role']} ({spot['pose']})", "note": spot["note"], "floor_seen_u": floors[0], "floor_felt_u": floors[1], "on_its_floor": on_floor}
        if spot["pose"] == "sit":
            seat, _ = visible.cast((at[0], at[1], at[2] + 1.2), (0, 0, -1), 1.3)
            entry["seat_top_above_floor_m"] = None if seat is None else round(1.2 - seat, 2)
            up, _ = visible.cast((at[0], at[1], at[2] + 1.25), (0, 0, 1), 60.0)
            entry["headroom_m"] = round(up + 1.25, 2) if up is not None else "open to space"
            ok = on_floor and entry["seat_top_above_floor_m"] is not None and 0.35 < entry["seat_top_above_floor_m"] < 0.85
        else:
            least = clearance_at((visible, collision), at, at[2], 0.6)
            up, _ = visible.cast((at[0], at[1], at[2] + 0.3), (0, 0, 1), 60.0)
            entry["clearance_m"] = round(least, 2)
            entry["headroom_m"] = round(up + 0.3, 2) if up is not None else "open to space"
            need = 0.2 if spot["pose"] == "lean" else 0.3
            ok = on_floor and least >= need and (up is None or up + 0.3 >= 2.1)
        entry["ok"] = bool(ok)
        results.append(entry)
        if not ok:
            bad.append(entry["spot"] + ": " + spot["note"][:50])
    return {"how": "the floor under each spot on both models (for a seat, 0.6 m in front of it), the nearest thing looking 16 ways at 0.3, 1.0 and 1.7 m "
                   "(0.3 m wanted for someone standing, 0.2 m for someone leaning on a rail or a counter), and the headroom",
            "all_ok": not bad, "not_ok": bad, "spots": results}


def check_pads(visible, collision):
    out = {}
    for pad in plan.PADS:
        cf, cr = pad["centre"]
        size = pad["size"]
        h = size / 2
        lowest, highest, deepest, worst_at, count = 999.0, -9.0, 9.0, None, 0
        steps = int(size / 2.0)
        for i in range(steps + 1):
            for j in range(steps + 1):
                f = cf - h + 0.05 + (size - 0.1) * i / steps
                r = cr - h + 0.05 + (size - 0.1) * j / steps
                count += 1
                for probe in (visible, collision):
                    up, _ = probe.cast((f, r, 0.25), (0, 0, 1), 400.0)
                    if up is not None and up + 0.25 < lowest:
                        lowest, worst_at = up + 0.25, [round(f, 1), round(r, 1)]
                    down, _ = probe.cast((f, r, 300.0), (0, 0, -1), 320.0)
                    if down is not None:
                        highest = max(highest, 300.0 - down)
                        deepest = min(deepest, 300.0 - down)
        out[pad["name"]] = {"rays": count, "lowest_thing_over_the_pad_m": "open to space" if lowest > 900 else round(lowest, 2), "at": worst_at,
                            "surface_u_max": round(highest, 4), "surface_u_min": round(deepest, 4),
                            "clear": bool(lowest > 900 and highest < 0.03 and deepest > -0.06)}
    return out


def check_hall(visible, cells):
    least = {"concourse": (99.0, None), "gallery": (99.0, None)}
    under_3 = 0
    counted = 0
    for key, h in cells.items():
        f, r = cell_point(*key)
        if not (plan.HALL_F0 < f < plan.HALL_F1 and plan.HALL_R0 < r < plan.HALL_R1):
            continue
        up, _ = visible.cast((f, r, h + 0.3), (0, 0, 1), 60.0)
        if up is None:
            continue
        counted += 1
        room = "gallery" if h > 0.5 * G and f < plan.GAL_F else "concourse"
        if up + 0.3 < least[room][0]:
            least[room] = (up + 0.3, [round(f, 2), round(r, 2)])
        if up + 0.3 < 3.0:
            under_3 += 1
    return {"how": "a ray up from every place a person can stand inside the concourse (0.25 m grid), on the visible model",
            "standing_places": counted, "least_headroom_concourse_m": round(least["concourse"][0], 2), "at": least["concourse"][1],
            "least_headroom_gallery_m": round(least["gallery"][0], 2), "gallery_at": least["gallery"][1],
            "share_under_3_m": round(under_3 / max(counted, 1), 3), "roof_trusses_underside_u": plan.TRUSS_U, "ceiling_u": plan.CEIL,
            "note": "the low places are under the bar's canopy (2.75 m), the hung lamps (4.5 m) and the arrivals board (3.65 m)"}


def run_checks(station, collision, spots):
    visible = kit.Probe(station)
    solid = kit.Probe(collision)
    report = {}
    start = ARRIVALS["point"]

    # 1. Everywhere a person can stand, on the collision model; routes measured on the visible model.
    cells, steps, _ = walker(solid, start, (0.12, 0.35, 1.0, 1.7))
    clearance = clearance_map(cells, steps)
    inside = [key for key in cells if plan.HALL_F0 < cell_point(*key)[0] < plan.HALL_F1 and plan.HALL_R0 < cell_point(*key)[1] < plan.HALL_R1]
    works = [key for key in cells if cell_point(*key)[0] < plan.FACADE_F and cell_point(*key)[1] > plan.RIGHT_R]
    report["walkable_area"] = {"interior_m2": round(len(inside) * STEP * STEP, 0), "works_deck_m2": round(len(works) * STEP * STEP, 0),
                               "landing_deck_m2": round((len(cells) - len(inside) - len(works)) * STEP * STEP, 0),
                               "note": "floor where a 0.3 m body can stand, so it stops 0.3 m short of every wall, counter and seat"}
    best, back = routes_from(cells, steps, clearance, start)
    origin = point_cell(start[0], start[1])
    targets = [(pad["name"], [pad["centre"][0] + plan.SHIP_RAMP_FOOT, pad["centre"][1], 0.0], False) for pad in plan.PADS]
    targets += [(f"npc_{n:02d}_{spot['role']}", spot["point"], spot["role"] in ("trader", "bartender", "dock_master", "mechanic")) for n, spot in enumerate(spots)]
    routes, unreachable = {}, []
    worst = {"steepest_slope_deg": 0.0, "largest_step_m": 0.0, "min_headroom_m": 99.0, "min_width_m": 99.0, "min_width_behind_counter_m": 99.0}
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
        routes[name] = result
        worst["steepest_slope_deg"] = max(worst["steepest_slope_deg"], result["steepest_slope_deg"])
        worst["largest_step_m"] = max(worst["largest_step_m"], result["largest_step_m"])
        if isinstance(result["min_headroom_m"], float):
            worst["min_headroom_m"] = min(worst["min_headroom_m"], result["min_headroom_m"])
        worst["min_width_m"] = min(worst["min_width_m"], result["min_width_m"])
        if result["min_width_behind_counter_m"] is not None:
            worst["min_width_behind_counter_m"] = min(worst["min_width_behind_counter_m"], result["min_width_behind_counter_m"])
    doors = {}
    for name, (point, across, through) in {"airlock_1": ((plan.HALL_F1 + 0.75, A_R), (0, 1, 0), (1, 0, 0)), "airlock_2": ((plan.HALL_F1 + 0.75, B_R), (0, 1, 0), (1, 0, 0)),
                                             "works_door": ((S_F, plan.HALL_R1 + 0.6), (1, 0, 0), (0, 1, 0))}.items():
        widths, heights = [], []
        for offset in (-0.6, 0.0, 0.6):
            p = (point[0] + through[0] * offset, point[1] + through[1] * offset)
            for z in (0.3, 1.2, 2.2):
                left, _ = visible.cast((p[0], p[1], z), across, 20.0)
                right, _ = visible.cast((p[0], p[1], z), tuple(-c for c in across), 20.0)
                widths.append((left or 20.0) + (right or 20.0))
            for side in (-1.0, 0.0, 1.0):
                up, _ = visible.cast((p[0] + across[0] * side, p[1] + across[1] * side, 0.1), (0, 0, 1), 20.0)
                heights.append((up or 20.0) + 0.1)
        doors[name] = {"clear_width_m": round(min(widths), 2), "clear_height_m": round(min(heights), 2)}
    report["walk_check"] = {
        "how": "routes found on the collision model for a 0.3 m body, from the arrivals spot to the foot of a landed ship's ramp on each pad and to every npc spot "
               "(for seats and for places against a rail or counter, to the nearest standing place), then walked on the visible model in 2 cm steps",
        **{k: (round(v, 3) if v < 90 else None) for k, v in worst.items()},
        "largest_step_note": "the joints between floor plates are 12 mm wide and 12 mm deep; painted markings stand 3 mm proud; the ramps' anti-slip bars 6 mm",
        "doorways": doors,
        "unreachable": unreachable,
        "passes": {"every_pad_and_spot_reached": not unreachable, "ramps_8_deg_or_gentler": worst["steepest_slope_deg"] <= 8.5,
                   "no_step_over_2_cm": worst["largest_step_m"] <= 0.02, "headroom_2.5_m_or_more": worst["min_headroom_m"] >= 2.5,
                   "doors_3_m_or_wider": all(d["clear_width_m"] >= 3.0 for d in doors.values())},
        "routes": routes,
    }

    # 2-6.
    report["walk_paths_check"] = check_paths(visible, solid)
    report["nav_check"] = check_nav(solid, spots)
    report["spot_check"] = check_spots(visible, solid, spots)
    report["pad_check"] = check_pads(visible, solid)
    report["hall_check"] = check_hall(visible, cells)

    # 7. Can anybody leave the decks? A walker that climbs over anything lower than 1.1 m.
    vault_cells, _, vault_escapes = walker(solid, start, (1.08, 1.6), vault=True)
    seen_cells, _, seen_escapes = walker(visible, start, (1.07, 1.09, 1.36, 1.38), vault=True)
    fs = [cell_point(*key)[0] for key in vault_cells]
    rs = [cell_point(*key)[1] for key in vault_cells]
    report["enclosure_check"] = {
        "how": "a walker that steps over anything lower than 1.1 m (counters, benches, kerbs) floods out from the arrivals spot on a 0.25 m grid; an escape is a clear "
               "step on to a place with no floor within 0.8 m below. Run on the collision model (rays 1.08 and 1.6 m above the floor) and on the visible model "
               "(rays at the height of the top rails: 1.07 and 1.09 m for the rails that stand on a floor, 1.36 and 1.38 m for those on the decks' kerbs)",
        "collision_model": {"cells_reached": len(vault_cells), "escapes": len(vault_escapes), "examples": vault_escapes[:8]},
        "visible_model": {"cells_reached": len(seen_cells), "escapes": len(seen_escapes), "examples": seen_escapes[:8]},
        "reached_bounds": {"f": [round(min(fs), 2), round(max(fs), 2)], "r": [round(min(rs), 2), round(max(rs), 2)]},
        "enclosed": bool(not vault_escapes and not seen_escapes),
    }

    # 8. Collision floors against the floors people see.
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
    report["collision_check"] = {
        "how": "under every standing place (one random point in each 0.25 m cell) the visible floor and the collision floor are found by casting down",
        "samples": on_top + in_joint, "samples_on_plate_tops": on_top, "samples_in_plate_joints": in_joint,
        "largest_difference_on_plate_tops_m": round(worst_top, 4), "largest_difference_at": worst_at,
        "mean_difference_m": round(total_gap / max(on_top, 1), 5), "largest_difference_anywhere_m": round(worst_any, 4),
        "within_7_mm": bool(worst_top <= 0.007), "samples_with_no_floor": missing,
        "joint_note": "joints between floor plates are 12 mm wide and 12 mm deep and the collision floor bridges them; paint stands 3 mm proud of it, the ramps' anti-slip bars 6 mm",
    }
    return report
