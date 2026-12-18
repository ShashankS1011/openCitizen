"""Builds Fallow, a small trading and survey outpost on a green world, from code with headless Blender.
Nothing is hand-modelled; it is put together the way the ship is (make_ship_v3.py).

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_outpost.py -- out_dir [options]

    options:  --views street,top      render only these previews (default: all; "none" for none)
              --no-export             skip outpost.glb, outpost_collision.glb and report.json
              --no-wear               skip the slow part of the Wear colour bake
              --no-checks             skip the walk and collision checks
              --no-ship               leave the landed ship, the bike and the people out of the previews

Writes outpost.glb, outpost_collision.glb, report.json and preview_*.png into out_dir.

How the outpost is put together
-------------------------------
* Outpost space, metres: F forward (north), R right (east), U up. The game flattens the ground to the
  plane U = 0 and draws it; the model has no ground. Everything stands on U = 0, foundations go down
  to U = -0.6, and paved slabs have their tops at U = +0.06 with edges that fall away at about ten
  degrees. In Blender forward is -Y and up is +Z: outpost (f, r, u) is Blender (-r, -f, u), exactly
  as for the ship, and the glb is exported the same way.
* outpost_kit.py is the toolkit (solids, buckets, lettering, slabs, UVs, wear, ray probes);
  outpost_parts.py has the walls, roofs and props; outpost_site.py builds the ground and the landing
  field; outpost_town.py builds the buildings. This file runs them, checks the result by ray
  casting (can people walk where they are meant to, does the collision model agree with what is
  drawn), writes the report and renders the previews.
* The collision model is built alongside from the simple solids the builders record.
"""

import heapq
import json
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh                                                    # noqa: E402
import bpy                                                      # noqa: E402
from mathutils import Vector                                    # noqa: E402

import outpost_kit as kit                                       # noqa: E402
import outpost_site as site                                     # noqa: E402
import outpost_town as town                                     # noqa: E402
from outpost_kit import TOP, to_blender                         # noqa: E402

NAME = "outpost_fallow"
PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHIP_GLB = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v3", "ship.glb")
BIKE_GLB = os.path.join(PROJECT, "SourceAssets", "generated", "bike", "bike.glb")
SHIP_GEAR = 1.5
EYE = 1.7
GAME_LENS = 18.0 / math.tan(math.radians(84.0 / 2.0))           # the game's 84 degree view on Blender's 36 mm sensor
APPROACH = (-950.0, 0.0, 230.0)


def option(arguments, name, default=None):
    return arguments[arguments.index(name) + 1] if name in arguments else default


def build():
    site.build_ground(random.Random(11))
    site.build_pads(random.Random(12))
    site.build_blast_wall(random.Random(13))
    site.build_fuel_farm(random.Random(14))
    site.build_service_apron(random.Random(15))
    site.build_gateway(random.Random(16))
    site.build_kiosk(random.Random(17))
    site.build_cargo_yard(random.Random(18))
    site.build_west_plaza(random.Random(19))
    site.build_fence(random.Random(20))
    site.build_poles(random.Random(21))
    site.build_street_dressing(random.Random(22))
    town.build_cantina(random.Random(31))
    town.build_workshop(random.Random(32))
    town.build_habs(random.Random(33))
    town.build_greenhouse(random.Random(34))
    town.build_water_tower(random.Random(35))
    town.build_power(random.Random(36))
    town.build_tower(random.Random(37))
    town.build_survey(random.Random(38))


# ----------------------------------------------------------------------------------------------
# Where people walk. NODES are ground points (f, r); EDGES join them; each NPC spot hangs off a node
# through a last leg that ends at the place the person steps up to the spot from.
# ----------------------------------------------------------------------------------------------

NODES = {
    "ramp_foot": (site.PAD["centre"][0] + site.SHIP_RAMP_FOOT, 0.0), "pad_north": (-9.5, 0.0), "street_mouth": (-4.6, 0.0),
    "street_shops": (9.2, 0.0), "crossroads": (17.0, 0.0), "street_stall": (26.4, 0.0), "street_habs": (40.0, 0.0), "tower_plaza": (45.8, 0.0),
    "cantina_porch": (9.4, -6.2), "cantina_door": (9.4, -8.9), "cantina_floor": (9.4, -12.6), "cantina_bar_end": (10.7, -9.75),
    "cantina_behind_bar": (13.2, -9.75), "cantina_south_in": (4.0, -12.6), "terrace": (1.4, -12.6), "terrace_gap": (-3.1, -11.6),
    "bike_bays": (-4.2, -11.6), "plaza_east": (-4.2, -4.4),
    "workshop_porch": (9.0, 6.0), "workshop_door": (9.0, 9.2), "workshop_north": (11.2, 9.9), "workshop_east": (11.2, 15.2),
    "yard_west": (-0.9, 3.6), "yard_mid": (-0.9, 9.6), "dock": (-5.85, 3.9),
    "lane_west": (17.0, -12.6), "lane_gate": (17.0, -26.5), "lane_east": (17.0, 11.5), "greenhouse_path": (20.4, 11.5), "greenhouse_door": (22.6, 11.5),
    "stall_north": (26.3, 7.35), "hab_walk": (40.0, -5.7), "pad_west": (-15.4, -17.5),
}
EDGES = [
    ("ramp_foot", "pad_north", "pad"), ("pad_north", "street_mouth", "street"), ("street_mouth", "street_shops", "street"),
    ("street_shops", "crossroads", "street"), ("crossroads", "street_stall", "street"), ("street_stall", "street_habs", "street"),
    ("street_habs", "tower_plaza", "street"),
    ("street_shops", "cantina_porch", "cantina"), ("cantina_porch", "cantina_door", "cantina"), ("cantina_door", "cantina_floor", "cantina"),
    ("cantina_door", "cantina_bar_end", "cantina"), ("cantina_bar_end", "cantina_behind_bar", "cantina"),
    ("cantina_floor", "cantina_south_in", "cantina"), ("cantina_south_in", "terrace", "cantina"), ("terrace", "terrace_gap", "plaza"),
    ("terrace_gap", "bike_bays", "plaza"), ("bike_bays", "plaza_east", "plaza"), ("plaza_east", "street_mouth", "plaza"),
    ("street_shops", "workshop_porch", "workshop"), ("workshop_porch", "workshop_door", "workshop"), ("workshop_door", "workshop_north", "workshop"),
    ("workshop_north", "workshop_east", "workshop"),
    ("street_mouth", "yard_west", "yard"), ("yard_west", "yard_mid", "yard"), ("street_mouth", "dock", "yard"),
    ("crossroads", "lane_west", "lane"), ("lane_west", "lane_gate", "lane"), ("crossroads", "lane_east", "lane"),
    ("lane_east", "greenhouse_path", "greenhouse"), ("greenhouse_path", "greenhouse_door", "greenhouse"),
    ("street_stall", "stall_north", "stall"), ("street_habs", "hab_walk", "habs"), ("ramp_foot", "pad_west", "pad"),
]
# For each spot, in the order the builders record them: (role, the node it hangs off, the point stepped up from or None for the spot itself).
SPOT_ROUTES = {
    "worker by the fuel bowser": ("pad_west", None), "dock_master": ("dock", None), "worker in the cargo yard": ("yard_mid", None),
    "traveller on the terrace": ("plaza_east", [(-2.0, -6.6), (0.2, -6.9), (0.2, -7.75)]), "guard at the gate": ("lane_gate", None),
    "traveller leaning": ("cantina_porch", [(11.0, -6.3), (11.0, -6.75)]), "bartender": ("cantina_behind_bar", None),
    "trader in the cantina": ("cantina_floor", [(9.65, -14.65)]), "traveller at the bar": ("cantina_floor", [(10.65, -13.5)]),
    "mechanic at the bench": ("workshop_east", None), "mechanic at the lift": ("workshop_north", [(10.45, 10.6)]),
    "worker on the bench": ("hab_walk", [(40.0, -6.75)]), "farmer in the garden": ("lane_west", None),
    "farmer in the greenhouse": ("greenhouse_door", None), "trader at the stall": ("stall_north", None), "guard at the tower": ("tower_plaza", [(46.2, 1.3)]),
}
SPOT_KEYS = [  # matched to the recorded spots by (role, a word of the note)
    ("worker", "bowser", "worker by the fuel bowser"), ("dock_master", "", "dock_master"), ("worker", "cargo", "worker in the cargo yard"),
    ("traveller", "terrace", "traveller on the terrace"), ("guard", "gate", "guard at the gate"), ("traveller", "leaning", "traveller leaning"),
    ("bartender", "", "bartender"), ("trader", "counter", "trader in the cantina"), ("traveller", "stool", "traveller at the bar"),
    ("mechanic", "workbench", "mechanic at the bench"), ("mechanic", "lift", "mechanic at the lift"), ("worker", "habitat", "worker on the bench"),
    ("farmer", "vegetable", "farmer in the garden"), ("farmer", "greenhouse", "farmer in the greenhouse"), ("trader", "farm stand", "trader at the stall"),
    ("guard", "tower", "guard at the tower"),
]
WALK_PATHS = [
    {"name": "main_street", "points": [(-9.5, -2.5), (40.0, -2.5), (45.6, -3.4), (45.6, 2.6), (40.0, 2.5), (-9.5, 2.5)]},
    {"name": "cantina_round", "points": [(-1.0, -12.0), (2.2, -12.6), (4.0, -12.6), (9.4, -12.6), (9.4, -6.2), (9.4, -3.6), (-4.2, -3.6), (-4.2, -11.6)]},
    {"name": "hab_walk", "points": [(20.0, -5.5), (42.5, -5.5), (42.5, -2.0), (20.0, -2.0)]},
]
INTERIORS = {   # the clear floor of each building people can go into: f range, r range
    "cantina": ((3.5, 14.5), (-15.5, -8.0)), "workshop": ((3.5, 14.5), (8.0, 18.0)), "greenhouse": ((21.75, 33.3), (10.7, 12.3)),
}


class Walker:
    """Measures the ground people walk on by ray casting against the finished mesh."""

    def __init__(self, obj):
        self.probe = kit.Probe(obj)

    def floor(self, f, r, start=1.4):
        distance, _ = self.probe.cast((f, r, start), (0, 0, -1), start + 0.7)
        return max(0.0, start - distance) if distance is not None else 0.0

    def leg(self, a, b, stats, zone):
        a, b = Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))
        length = (b - a).length
        if length < 1e-6:
            return
        along = (b - a) / length
        side = Vector((-along[1], along[0], 0.0))
        steps = max(1, int(math.ceil(length / 0.05)))
        heights = []
        for i in range(steps + 1):
            p = a + along * (length * i / steps)
            h = self.floor(p[0], p[1])
            heights.append(h)
            up, _ = self.probe.cast((p[0], p[1], h + 0.1), (0, 0, 1), 60.0)
            head = up + 0.1 if up is not None else 99.0
            width = 99.0
            near = 99.0
            for rise in (0.3, 1.0, 1.6):
                left, _ = self.probe.cast((p[0], p[1], h + rise), tuple(side), 12.0)
                right, _ = self.probe.cast((p[0], p[1], h + rise), tuple(-side), 12.0)
                left, right = (12.0 if left is None else left), (12.0 if right is None else right)
                width, near = min(width, left + right), min(near, left, right)
            record = stats.setdefault(zone, {"steepest_slope_deg": 0.0, "largest_step_m": 0.0, "min_headroom_m": 99.0, "min_width_m": 99.0, "min_side_clearance_m": 99.0})
            where = [round(p[0], 2), round(p[1], 2)]
            if head < record["min_headroom_m"]:
                record["min_headroom_m"], record["headroom_at"] = round(head, 3), where
            if width < record["min_width_m"]:
                record["min_width_m"], record["width_at"] = round(width, 3), where
            if near < record["min_side_clearance_m"]:
                record["min_side_clearance_m"] = round(near, 3)
            if i and abs(heights[i] - heights[i - 1]) > record["largest_step_m"]:
                record["largest_step_m"], record["step_at"] = round(abs(heights[i] - heights[i - 1]), 4), where
        span = 10
        for i in range(len(heights) - span):
            slope = math.degrees(math.atan2(abs(heights[i + span] - heights[i]), length * span / steps))
            record = stats[zone]
            if slope > record["steepest_slope_deg"]:
                record["steepest_slope_deg"] = round(slope, 2)


def shortest(start, goal):
    graph = {}
    for a, b, _ in EDGES:
        d = math.dist(NODES[a], NODES[b])
        graph.setdefault(a, []).append((b, d))
        graph.setdefault(b, []).append((a, d))
    queue, seen = [(0.0, start, [start])], set()
    while queue:
        cost, node, path = heapq.heappop(queue)
        if node == goal:
            return path, cost
        if node in seen:
            continue
        seen.add(node)
        for other, d in graph.get(node, []):
            if other not in seen:
                heapq.heappush(queue, (cost + d, other, path + [other]))
    return None, None


def check_walk(obj, spots):
    walker = Walker(obj)
    stats = {}
    for a, b, zone in EDGES:
        walker.leg(NODES[a], NODES[b], stats, zone)
    routes = []
    for spot in spots:
        key = next((name for role, word, name in SPOT_KEYS if role == spot["role"] and word in spot["note"]), None)
        if key is None:
            routes.append({"spot": spot["role"], "note": spot["note"], "error": "no route defined"})
            continue
        node, last = SPOT_ROUTES[key]
        points = [NODES[node]] + [tuple(p) for p in (last or [])]
        if last is None:
            points.append((spot["point"][0], spot["point"][1]))
        own = {}
        for a, b in zip(points, points[1:]):
            walker.leg(a, b, own, "leg")
        path, cost = shortest("ramp_foot", node)
        leg_stats = own.get("leg", {})
        at = spot["point"] if spot["pose"] != "sit" else [points[-1][0], points[-1][1], spot["point"][2]]     # a seat hides the floor under itself
        floor = walker.floor(at[0], at[1], start=at[2] + 0.3)
        up, _ = walker.probe.cast((at[0], at[1], at[2] + 0.3), (0, 0, 1), 60.0)
        routes.append({"spot": key, "role": spot["role"], "from_ramp_foot_via": path, "walk_m": round((cost or 0.0) + sum(math.dist(a, b) for a, b in zip(points, points[1:])), 1),
                       "last_leg": {k: v for k, v in leg_stats.items() if not k.endswith("_at")},
                       "floor_under_spot_u": round(floor, 3), "floor_matches_point": abs(floor - spot["point"][2]) < 0.012,
                       "clear_above_floor_m": round(up + 0.3, 2) if up is not None else "open sky"})
        stats["to_spots"] = merge(stats.get("to_spots"), leg_stats)
    # Headroom over the open floor of each building people go into.
    interiors = {}
    for name, ((fa, fb), (ra, rb)) in INTERIORS.items():
        lowest, where, clear, total = 99.0, None, 0, 0
        f = fa
        while f <= fb:
            r = ra
            while r <= rb:
                total += 1
                h = walker.floor(f, r, start=2.45)
                if h < TOP + 0.03:
                    clear += 1
                    up, _ = walker.probe.cast((f, r, h + 0.1), (0, 0, 1), 60.0)
                    head = up + 0.1 if up is not None else 99.0
                    if head < lowest:
                        lowest, where = head, [round(f, 2), round(r, 2)]
                r += 0.2
            f += 0.2
        interiors[name] = {"min_headroom_over_open_floor_m": round(lowest, 2), "at": where, "open_floor_share": round(clear / max(total, 1), 2)}
    whole = None
    for zone, record in stats.items():
        whole = merge(whole, record)
    doors = {
        "cantina_street_door": door_size(walker, (9.4, -7.62), (1, 0, 0)), "cantina_terrace_door": door_size(walker, (3.12, -12.6), (0, 1, 0)),
        "workshop_door": door_size(walker, (9.0, 7.62), (1, 0, 0)), "greenhouse_door": door_size(walker, (21.58, 11.5), (0, 1, 0)),
    }
    return {"steepest_slope_deg": whole["steepest_slope_deg"], "largest_step_m": whole["largest_step_m"],
            "min_headroom_m": whole["min_headroom_m"] if whole["min_headroom_m"] < 90 else "open sky", "min_width_m": whole["min_width_m"],
            "min_side_clearance_m": whole["min_side_clearance_m"],
            "by_zone": {zone: {k: (v if v != 99.0 else "open sky") for k, v in record.items()} for zone, record in stats.items()},
            "doorways": doors, "interiors": interiors, "spot_routes": routes,
            "method": "rays cast against the visible mesh every 5 cm along each leg of the route graph: down for the floor (natural ground "
                      "counts as u = 0), up for headroom, sideways at 0.3, 1.0 and 1.6 m for the clear width; slope is over half-metre stretches"}


def merge(a, b):
    if not b:
        return a
    if not a:
        return dict(b)
    out = dict(a)
    for key in ("steepest_slope_deg", "largest_step_m"):
        out[key] = max(a.get(key, 0.0), b.get(key, 0.0))
    for key in ("min_headroom_m", "min_width_m", "min_side_clearance_m"):
        out[key] = min(a.get(key, 99.0), b.get(key, 99.0))
    return out


def door_size(walker, point, across):
    """Clear width and height of a doorway: `point` is in the middle of it, `across` runs along the wall."""
    h = walker.floor(point[0], point[1])
    width = 99.0
    for rise in (0.3, 1.0, 1.9, 2.15):
        left, _ = walker.probe.cast((point[0], point[1], h + rise), across, 12.0)
        right, _ = walker.probe.cast((point[0], point[1], h + rise), tuple(-c for c in across), 12.0)
        width = min(width, (left or 12.0) + (right or 12.0))
    height = 99.0
    for offset in (-0.45, 0.0, 0.45):
        up, _ = walker.probe.cast((point[0] + across[0] * offset, point[1] + across[1] * offset, h + 0.1), (0, 0, 1), 30.0)
        height = min(height, (up + 0.1) if up is not None else 99.0)
    return {"clear_width_m": round(width, 2), "clear_height_m": round(height, 2)}


def check_paths(collision):
    """Each leg of each strolling loop against the collision model: is it clear by 0.6 m either side?"""
    probe = kit.Probe(collision)
    results = []
    for path in WALK_PATHS:
        points = path["points"]
        tightest, where, worst_step = 99.0, None, 0.0
        last = None
        for a, b in zip(points, points[1:] + points[:1]):
            a3, b3 = Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))
            length = (b3 - a3).length
            along = (b3 - a3) / length
            side = Vector((-along[1], along[0], 0.0))
            for i in range(int(length / 0.1) + 1):
                p = a3 + along * (i * 0.1)
                d, _ = probe.cast((p[0], p[1], 1.4), (0, 0, -1), 2.1)
                h = max(0.0, 1.4 - d) if d is not None else 0.0
                if last is not None:
                    worst_step = max(worst_step, abs(h - last))
                last = h
                for rise in (0.25, 1.0, 1.7):
                    for direction in (side, -side, along, -along, (side + along).normalized(), (side - along).normalized(), (-side + along).normalized(), (-side - along).normalized()):
                        hit, _ = probe.cast((p[0], p[1], h + rise), tuple(direction), 3.0)
                        if hit is not None and hit < tightest:
                            tightest, where = hit, [round(p[0], 2), round(p[1], 2)]
        results.append({"name": path["name"], "clearance_m": round(tightest, 2) if tightest < 90 else "more than 3", "tightest_at": where,
                        "largest_step_m": round(worst_step, 3), "clear_by_0.6_m": tightest >= 0.6})
    return results


def check_collision(obj, collision):
    """Does the collision model's walkable top agree with what is drawn? Points on every slab and
    floor, a ray down onto each mesh."""
    visible, solid = kit.Probe(obj), kit.Probe(collision)
    rng = random.Random(5)
    worst, worst_at, samples, compared, disagree = 0.0, None, 0, 0, 0
    blocked_only_in_collision = 0
    missing = 0
    for s in kit.SLABS:
        (fa, fb), (ra, rb), top = s["f"], s["r"], s["top"]
        count = max(30, int((fb - fa) * (rb - ra) * 2.0))
        for _ in range(count):
            f, r = rng.uniform(fa + 0.02, fb - 0.02), rng.uniform(ra + 0.02, rb - 0.02)
            samples += 1
            dv, _ = visible.cast((f, r, top + 1.0), (0, 0, -1), 1.3)
            if dv is None or abs((top + 1.0 - dv) - top) > 0.012:
                continue                               # something stands here: not open floor
            dc, _ = solid.cast((f, r, top + 1.0), (0, 0, -1), 1.3)
            if dc is None:
                missing += 1
                continue
            hv, hc = top + 1.0 - dv, top + 1.0 - dc
            if hc > top + 0.03:
                blocked_only_in_collision += 1         # under the box that stands in for a prop
                continue
            compared += 1
            if abs(hv - hc) > worst:
                worst, worst_at = abs(hv - hc), [round(f, 2), round(r, 2)]
            if abs(hv - hc) > 0.005:
                disagree += 1
    # The chamfered edges: along lines that leave each slab, the two models should fall away together.
    edge_worst, edge_at = 0.0, None
    for s in kit.SLABS:
        (fa, fb), (ra, rb) = s["f"], s["r"]
        for start, direction in (((fa, (ra + rb) / 2), (-1, 0)), ((fb, (ra + rb) / 2), (1, 0)), (((fa + fb) / 2, ra), (0, -1)), (((fa + fb) / 2, rb), (0, 1))):
            for k in range(1, 9):
                f, r = start[0] + direction[0] * k * 0.05, start[1] + direction[1] * k * 0.05
                dv, _ = visible.cast((f, r, 0.5), (0, 0, -1), 0.6)
                dc, _ = solid.cast((f, r, 0.5), (0, 0, -1), 0.6)
                if dv is not None and dc is not None and dv > 0.43 and abs(dv - dc) < 0.03 and abs(dv - dc) > edge_worst:
                    edge_worst, edge_at = abs(dv - dc), [round(f, 2), round(r, 2), round(0.5 - dv, 3), round(0.5 - dc, 3)]
    return {"points_sampled": samples, "open_floor_points_compared": compared, "largest_difference_m": round(worst, 4), "largest_difference_at": worst_at,
            "points_over_5_mm": disagree, "open_floor_with_no_collision_under_it": missing,
            "open_floor_under_a_prop_collider": blocked_only_in_collision, "largest_difference_on_chamfers_m": round(edge_worst, 4), "chamfer_difference_at": edge_at,
            "method": "random points over every slab and floor; where the visible mesh shows open floor (within 12 mm of the slab top) a ray is "
                      "cast down onto the collision mesh from the same point and the two heights compared"}


# ----------------------------------------------------------------------------------------------
# Report.
# ----------------------------------------------------------------------------------------------

def unit(v):
    length = math.sqrt(sum(c * c for c in v))
    return [round(c / length, 4) for c in v]


def make_report(obj, collision, triangles, collision_triangles, wear, run_checks):
    corners = [Vector(c) for c in obj.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    slots = [slot.name for slot in obj.material_slots]
    materials = {}
    for name in slots:
        _, base, metallic, roughness, glow, paint, new = kit.SURFACES[name]
        materials[name] = {"base_color": list(base), "metallic": metallic, "roughness": roughness, "glow_nits": list(glow) if glow else None, "paint": paint, "new": new}
    pads = []
    for pad in (site.PAD, site.PAD_B):
        pads.append({"name": pad["name"], "centre": [pad["centre"][0], pad["centre"][1], TOP], "nose": list(pad["nose"]), "size_m": [pad["half"] * 2, pad["half"] * 2],
                     "clear_height_m": 200.0,
                     "note": "nothing stands on or hangs over the slab; clear_height_m is open sky (the tallest thing nearby is the 10 m flood masts off the corners)"})
    pads[0]["ramp_foot"] = [site.PAD["centre"][0] + site.SHIP_RAMP_FOOT, 0.0, TOP]
    pads[0]["note"] += "; landed nose south, the courier's ramp comes down 8.3 m north of the centre, facing the street"
    spots = kit.NPC_SPOTS
    report = {
        "name": NAME,
        "triangles": triangles,
        "collision_triangles": collision_triangles,
        "files": {"mesh": "outpost.glb", "collision": "outpost_collision.glb"},
        "comment": "Outpost space, metres: f forward (north), r right (east), u up; the ground is the plane u = 0. Exported exactly as the ship is "
                   "(Blender (-r, -f, u), glb, Y up), so the ship's importer turns it the same way.",
        "bounds": {"f": [round(-hi[1], 2), round(-lo[1], 2)], "r": [round(-hi[0], 2), round(-lo[0], 2)], "u": [round(lo[2], 2), round(hi[2], 2)]},
        "farthest_point_from_origin_m": round(max(math.hypot(c[0], c[1]) for c in corners), 1),
        "slab_top_u": TOP,
        "materials": materials,
        "wear_layer": {"name": "Wear", "exported_as": "COLOR_0", "red": "exposed edges", "green": "crevices, underside grime and splash at the foot of walls", **wear},
        "uv": "box projection, 1 UV unit = 1 metre",
        "pads": pads,
        "approach": {"point": list(APPROACH), "facing": unit([site.PAD["centre"][0] - APPROACH[0], site.PAD["centre"][1] - APPROACH[1], TOP - APPROACH[2]]),
                     "note": "from the south, over open grassland: the pad is nearest, the street and the tower run away behind it; the pad's lettering reads the right way up"},
        "lights": kit.LIGHTS,
        "npc_spots": spots,
        "walk_paths": [{"name": p["name"], "closed": True, "points": [[q[0], q[1], TOP] for q in p["points"]]} for p in WALK_PATHS],
        "player_spots": {"bike_parking": {"point": list(site.BIKE_PARK["point"]), "facing": list(site.BIKE_PARK["facing"]),
                                          "note": "the southern of two painted bays on the plaza at the pad's north edge, west of the street; the bike's origin goes here"}},
        "footprints": site.FOOTPRINTS,
        "enterable": {"cantina": {"f": list(site.CANTINA["f"]), "r": list(site.CANTINA["r"]), "floor_u": TOP, "ceiling_u": site.CANTINA["h"],
                                  "doors": ["street front (east), 4.0 m wide roller door, open", "terrace (south), 1.6 m wide, open"]},
                      "workshop": {"f": list(site.WORKSHOP["f"]), "r": list(site.WORKSHOP["r"]), "floor_u": TOP, "eave_u": site.WORKSHOP["eave"],
                                   "crown_u": site.WORKSHOP["eave"] + site.WORKSHOP["rise"], "doors": ["street front (west), 5.0 m wide roller door, open: the bike fits"]},
                      "greenhouse": {"f": list(site.GREENHOUSE["f"]), "r": list(site.GREENHOUSE["r"]), "floor_u": TOP, "doors": ["south end, 1.3 m wide, open"]}},
        "integration": [
            "No ground plane is included: the natural ground shows wherever `footprints` leaves it uncovered. Slabs (every footprint that is also in `slabs`) have "
            "their tops at u = +0.06 and chamfered edges that reach u = -0.02 at 0.43 m out; foundations go down to u = -0.6.",
            "Every material slot on the mesh is listed in `materials` with the ship's values for the ship's slots (\"new\": false) and proposed values for the new ones.",
            "glass is thin, closed panes, meant for the ship's two-sided translucent glass material (the cantina, workshop and greenhouse windows are see-through; "
            "the habitats', kiosk's and tower base's windows have a pane over a dark or lit backing, because those buildings are shut).",
            "Glowing slots: screen, light_white, light_red, light_green (ship's values), sign_glow (the lettering), window_lit, light_warm (string lamps, gate lamps), "
            "light_amber and light_blue (pad edge lights, beacons). None of them carries Wear.",
            "outpost_collision.glb is the simple collision: slabs with their chamfers, walls with their door openings, roofs, counters and furniture as boxes, "
            "fences and awnings as thin boxes, posts as thin boxes. Use it as complex-as-simple collision for the whole outpost; its walkable tops are the visible ones.",
            "Small things have no collider on purpose: cones, sacks, hoses and cables on the ground, bottles, edge lights, bushes.",
            "lights: one point light per entry is enough; the fixtures themselves glow through their slots. kind names say what each is.",
            "npc_spots: point is on the floor or ground under the person. For pose \"sit\" the point is under the seat and the note gives the seat height; for \"lean\" the wall is behind the person.",
            "walk_paths are closed loops on the slabs, checked clear of the collision model by 0.6 m.",
            "The landed courier (nose south on pad_main) puts its ramp foot at pads[0].ramp_foot; from there walk_check follows the painted lane north to the street.",
            "Habitat doors are reached by three steps (risers 0.15 m); those doors are shut. Everything else walkable is level with the slabs.",
        ],
        "slabs": kit.SLABS,
    }
    assert len(kit.LIGHTS) <= 40, f"{len(kit.LIGHTS)} lights"
    assert all(name in materials for name in slots)
    if run_checks:
        report["walk_check"] = check_walk(obj, spots)
        report["walk_paths_check"] = check_paths(collision)
        report["collision_check"] = check_collision(obj, collision)
    return report


# ----------------------------------------------------------------------------------------------
# Previews.
# ----------------------------------------------------------------------------------------------

def preview_material(name, colour):
    found = bpy.data.materials.new(name)
    found.diffuse_color = (*colour, 1.0)
    return found


def add_person(point, facing, material, pose="stand"):
    """A 1.8 m figure for scale (previews only)."""
    bm = bmesh.new()
    f = Vector((facing[0], facing[1], 0.0)).normalized()
    side = Vector((-f[1], f[0], 0.0))
    lift = 0.0 if pose != "sit" else -0.35
    for lo, hi in (((-0.11, -0.19, 0.0), (0.11, -0.03, 0.86)), ((-0.11, 0.03, 0.0), (0.11, 0.19, 0.86)), ((-0.13, -0.22, 0.86), (0.13, 0.22, 1.50)),
                   ((-0.07, -0.30, 0.90), (0.07, -0.22, 1.46)), ((-0.07, 0.22, 0.90), (0.07, 0.30, 1.46)), ((-0.10, -0.10, 1.55), (0.12, 0.10, 1.80))):
        verts = []
        for x in (lo[0], hi[0]):
            for y in (lo[1], hi[1]):
                for z in (lo[2], hi[2]):
                    verts.append(bm.verts.new(to_blender(Vector(point) + f * x + side * y + Vector((0, 0, max(z + lift, 0.0) if z > 0 else 0.0)))))
        for face in kit.BOX_FACES:
            bm.faces.new([verts[i] for i in face])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("preview_person")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    obj = bpy.data.objects.new("preview_person", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def add_model(path, point, facing):
    """A glb made by the ship's method, set down at `point` with its nose along `facing` (previews only)."""
    if not os.path.exists(path):
        return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    made = [o for o in bpy.data.objects if o not in before]
    for obj in made:
        if obj.parent is None:
            obj.rotation_mode = "XYZ"
            obj.rotation_euler = (0.0, 0.0, math.atan2(-facing[1], facing[0]))
            obj.location = to_blender(point)
    return made


def render_previews(out_dir, views, outpost, collision, extras, report):
    scene = bpy.context.scene
    helpers = []
    ground_mesh = bpy.data.meshes.new("preview_ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=2500.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -0.001))
    bm.to_mesh(ground_mesh)
    bm.free()
    ground_mesh.materials.append(preview_material("preview_ground", (0.20, 0.27, 0.12)))
    ground = bpy.data.objects.new("preview_ground", ground_mesh)
    scene.collection.objects.link(ground)
    helpers.append(ground)
    people = []
    if extras:
        person = preview_material("preview_person", (0.30, 0.36, 0.55))
        for spot in kit.NPC_SPOTS:
            people.append(add_person(spot["point"], spot["facing"], person, spot["pose"]))
        people.append(add_person((site.PAD["centre"][0] + site.SHIP_RAMP_FOOT + 2.0, 1.2, TOP), (1, 0, 0), person))
        people.append(add_person((12.0, 1.5, TOP), (-1, 0.2, 0), person))
        helpers += people
        helpers += add_model(SHIP_GLB, (site.PAD["centre"][0], site.PAD["centre"][1], TOP + SHIP_GEAR), site.PAD["nose"])
        helpers += add_model(BIKE_GLB, site.BIKE_PARK["point"], site.BIKE_PARK["facing"])

    world_data = bpy.data.worlds.new("World")
    world_data.color = (0.55, 0.66, 0.80)
    scene.world = world_data
    camera_data = bpy.data.cameras.new("Camera")
    camera = bpy.data.objects.new("Camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.cavity_ridge_factor = 1.2
    shading.cavity_valley_factor = 1.4
    shading.curvature_ridge_factor = 1.2
    shading.curvature_valley_factor = 1.2
    shading.show_specular_highlight = True
    shading.show_object_outline = False
    scene.display.shadow_focus = 0.6
    scene.display.render_aa = "8"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    scene.view_settings.view_transform = "Standard"

    ramp = site.PAD["centre"][0] + site.SHIP_RAMP_FOOT
    all_views = {
        # name: (camera position, look-at point, lens in mm, shadows)
        "aerial_sw": ((-78.0, -62.0, 50.0), (2.0, 2.0, 0.0), 30, True),
        "aerial_ne": ((84.0, 66.0, 46.0), (6.0, 0.0, 0.0), 30, True),
        "aerial_town": ((-14.0, -44.0, 30.0), (20.0, 0.0, 2.0), 28, True),
        "top": ((3.0, 8.0, 300.0), (3.0, 8.0, 0.0), 0, False),
        "approach": (APPROACH, (site.PAD["centre"][0] + 22.0, 4.0, 0.0), 400, False),
        "approach_near": ((-190.0, 14.0, 62.0), (-6.0, 0.0, 2.0), 40, True),
        "pad_eye": ((ramp + 1.5, 0.6, TOP + EYE), (30.0, 0.0, 3.6), GAME_LENS, True),
        "pad_edge": ((-10.5, -1.0, TOP + EYE), (30.0, 0.5, 4.2), GAME_LENS, True),
        "street": ((-2.5, 1.6, TOP + EYE), (40.0, -1.0, 4.4), GAME_LENS, True),
        "street_mid": ((18.0, -2.4, TOP + EYE), (48.0, 1.5, 6.0), GAME_LENS, True),
        "street_back": ((41.5, 1.2, TOP + EYE), (0.0, -1.0, 2.6), GAME_LENS, True),
        "crossroads": ((17.2, -23.0, TOP + EYE), (17.0, 6.0, 2.8), GAME_LENS, True),
        "cantina_front": ((9.6, 3.6, TOP + EYE), (8.6, -9.0, 1.9), 18, True),
        "cantina_in": ((4.0, -8.5, TOP + 1.65), (12.6, -13.6, 1.25), 13, False),
        "cantina_bar": ((9.0, -9.6, TOP + 1.65), (13.4, -13.4, 1.3), 15, False),
        "cantina_trade": ((10.4, -10.6, TOP + 1.65), (5.0, -14.6, 1.0), 14, False),
        "terrace": ((-6.4, -14.6, TOP + EYE), (1.5, -10.6, 1.7), 16, True),
        "workshop_front": ((9.0, -3.4, TOP + EYE), (9.0, 12.0, 2.5), 18, True),
        "workshop_in": ((9.0, 8.2, TOP + 1.65), (9.2, 16.5, 1.5), 12, False),
        "workshop_back": ((13.9, 17.4, TOP + 1.65), (6.0, 10.0, 1.3), 13, False),
        "greenhouse": ((19.0, 5.0, TOP + EYE), (28.0, 11.0, 1.6), 18, True),
        "greenhouse_in": ((22.3, 11.5, TOP + 1.65), (32.0, 11.6, 1.3), 14, False),
        "habs": ((31.0, 3.4, TOP + EYE), (30.0, -10.0, 1.8), 18, True),
        "tower": ((35.0, -3.6, TOP + EYE), (50.0, 2.0, 9.5), 17, True),
        "pad_gear": ((-12.0, -15.0, TOP + EYE), (-15.5, -25.0, 0.9), GAME_LENS, True),
        "pad_from_tower": ((46.0, 0.0, 8.6), (-22.0, 0.0, 0.0), 24, True),
        "yard": ((2.0, 7.6, TOP + EYE), (-5.0, 19.0, 1.4), 18, True),
        "power": ((16.6, 15.5, TOP + EYE), (29.0, 31.0, 1.8), 18, True),
        "gate": ((17.0, -22.0, TOP + EYE), (17.0, -31.0, 1.5), 20, True),
        "wear": ((-14.0, -44.0, 30.0), (20.0, 0.0, 2.0), 28, False),
        "wear_street": ((-2.5, 1.6, TOP + EYE), (40.0, -1.0, 4.4), GAME_LENS, False),
        "wear_cantina": ((4.0, -8.5, TOP + 1.65), (12.6, -13.6, 1.25), 13, False),
        "collision": ((-14.0, -44.0, 30.0), (20.0, 0.0, 2.0), 28, True),
        "collision_street": ((-2.5, 1.6, TOP + EYE), (40.0, -1.0, 4.4), GAME_LENS, True),
    }
    for name, (eye, target, lens, shadows) in all_views.items():
        if views is not None and name not in views:
            continue
        show_collision = name.startswith("collision")
        collision.hide_render = not show_collision
        outpost.hide_render = show_collision
        for helper in helpers:
            helper.hide_render = show_collision and helper is not ground
        for person in people:
            person.hide_render = show_collision or name.startswith("wear")
        camera.location = to_blender(eye)
        if name == "top":
            camera_data.type = "ORTHO"
            camera_data.ortho_scale = 215.0
            camera.rotation_euler = (0.0, 0.0, math.pi)        # straight down, north at the top, east to the right
        else:
            camera_data.type = "PERSP"
            camera.rotation_euler = (to_blender(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
            camera_data.lens = lens
        camera_data.clip_start = 0.05 if eye[2] < 20.0 else 1.0
        camera_data.clip_end = 6000.0
        shading.show_shadows = shadows
        shading.shadow_intensity = 0.35
        scene.display.light_direction = (-0.35, 0.50, 0.80) if eye[0] < 20.0 else (0.35, -0.45, 0.82)
        shading.color_type = "VERTEX" if name.startswith("wear") else "MATERIAL"
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    collision.hide_render = True
    outpost.hide_render = False
    if views is None or "night" in views or "night_street" in views:
        try:
            render_night(out_dir, views, camera, camera_data, people)
        except Exception as error:                      # the night view is a bonus: never fail the build for it
            print(f"NIGHT VIEW SKIPPED: {error!r}")
    for helper in helpers:
        bpy.data.objects.remove(helper)


def render_night(out_dir, views, camera, camera_data, people):
    """A look at the lights: the glowing slots emit, and one point lamp stands at each entry of `lights`."""
    scene = bpy.context.scene
    engines = [item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    for material in bpy.data.materials:
        surface = kit.SURFACES.get(material.name)
        colour = material.diffuse_color[:3]
        material.use_nodes = True
        tree = material.node_tree
        tree.nodes.clear()
        out = tree.nodes.new("ShaderNodeOutputMaterial")
        shader = tree.nodes.new("ShaderNodeBsdfPrincipled")
        shader.inputs["Base Color"].default_value = (*colour, 1.0)
        shader.inputs["Roughness"].default_value = surface[3] if surface else 0.8
        shader.inputs["Metallic"].default_value = surface[2] if surface else 0.0
        if surface and surface[4]:
            glow = surface[4]
            peak = max(glow)
            shader.inputs["Emission Color"].default_value = (glow[0] / peak, glow[1] / peak, glow[2] / peak, 1.0)
            shader.inputs["Emission Strength"].default_value = 1.5 + peak / 9000.0
        tree.links.new(shader.outputs["BSDF"], out.inputs["Surface"])
    scene.world.color = (0.012, 0.018, 0.035)
    lamps = []
    for light in kit.LIGHTS:
        data = bpy.data.lights.new(light["kind"], "POINT")
        data.energy = light["lumens_suggested"] / 54.0
        data.color = light["colour"]
        data.shadow_soft_size = 0.15
        lamp = bpy.data.objects.new(light["kind"], data)
        lamp.location = to_blender(light["point"])
        scene.collection.objects.link(lamp)
        lamps.append(lamp)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.0
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    try:
        scene.eevee.taa_render_samples = 24
    except Exception:
        pass
    for person in people:
        person.hide_render = True
    shots = {"night": ((-58.0, -48.0, 34.0), (6.0, 0.0, 0.0), 30), "night_street": ((-2.5, 1.6, TOP + EYE), (40.0, -1.0, 4.4), GAME_LENS)}
    for name, (eye, target, lens) in shots.items():
        if views is not None and name not in views:
            continue
        camera.location = to_blender(eye)
        camera_data.type = "PERSP"
        camera.rotation_euler = (to_blender(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera_data.lens = lens
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    for lamp in lamps:
        bpy.data.objects.remove(lamp)


# ----------------------------------------------------------------------------------------------
# Main.
# ----------------------------------------------------------------------------------------------

def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(arguments[0])
    views = option(arguments, "--views")
    views = None if views is None else ([] if views == "none" else views.split(","))
    os.makedirs(out_dir, exist_ok=True)
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    build()
    tally = {k: int(v) for k, v in sorted(kit.TALLY.items(), key=lambda item: -item[1])}
    print("TALLY (rough triangles per part) " + json.dumps(tally))
    outpost, counts = kit.finish_buckets(NAME)
    print("BUCKETS " + json.dumps(counts))
    kit.box_project_uvs(outpost.data)
    wear = kit.bake_wear(outpost, rays="--no-wear" not in arguments)
    outpost.data.calc_loop_triangles()
    triangles = len(outpost.data.loop_triangles)
    collision = kit.build_collision_object("outpost_collision")
    collision.data.calc_loop_triangles()
    collision_triangles = len(collision.data.loop_triangles)
    print(f"BUILT {triangles} triangles, {len(outpost.data.vertices)} vertices, collision {collision_triangles} triangles "
          f"in {time.time() - started:.1f} s; wear per face corner {wear}")

    report = make_report(outpost, collision, triangles, collision_triangles, wear, run_checks="--no-checks" not in arguments)
    for key in ("walk_check", "walk_paths_check", "collision_check"):
        if key in report:
            shown = {k: v for k, v in report[key].items() if k != "spot_routes"} if isinstance(report[key], dict) else report[key]
            print(key.upper() + " " + json.dumps(shown))
    for route in report.get("walk_check", {}).get("spot_routes", []):
        print("SPOT " + json.dumps(route))
    print(f"LIGHTS {len(kit.LIGHTS)}  NPC SPOTS {len(kit.NPC_SPOTS)}  BOUNDS {json.dumps(report['bounds'])}  FARTHEST {report['farthest_point_from_origin_m']}")

    if "--no-export" not in arguments:
        for obj, filename in ((outpost, "outpost.glb"), (collision, "outpost_collision.glb")):
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, filename), export_format="GLB", use_selection=True,
                                      export_apply=True, export_image_format="NONE", export_yup=True, export_normals=True,
                                      export_texcoords=True, export_materials="EXPORT", export_vertex_color="ACTIVE",
                                      export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
        with open(os.path.join(out_dir, "report.json"), "w") as handle:
            json.dump(report, handle, indent=2)
        print("REPORT written")
    render_previews(out_dir, views, outpost, collision, "--no-ship" not in arguments and views != [], report)
    print(f"DONE in {time.time() - started:.1f} s")


main()
