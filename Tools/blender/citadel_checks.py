"""Walks the finished Citadel and writes report.json.

* The walk graph: waypoints on the floor from the GROUND at the ramp's foot, up the lowered ramp,
  through the vehicle hall into the hangar, and on through every room and door and up all four
  flights of stairs (the lifts are not used: every room must be reached without them), with a
  spur to every station, component, junction box, berth, fighter bay and lift landing. Every
  edge is walked as a person-sized capsule against the collision model and against the visible
  mesh (each with the ramp's lowered leaves and the ground added, as the game has them): there
  must be floor all the way, no step more than a stair, room for the body and for the head.
  (walk, check_graph, check_standing_room, check_view and check_glass are the Bastion's.)
* The ramp and the gear: a box the roadway's width and 4.2 m high is swept from the ground up the
  ramp and through the hall into the nave; the ramp's and the hall's floor are sampled for slope
  and steps; the gear down must put only its feet on the ground, and gear and ramp stowed (placed
  by the game's own arithmetic, citadel_parts.part_matrices) must lie within the hull.
* The hangar: every bay's clear box (the Shrike's bounds with 1.2 m all round and 1.5 m over it)
  and every launch and recovery path's swept boxes are tested against the visible mesh and the
  collision model.
* View from the pilot's eye, headroom, glass, enclosure (no ray from inside reaches the sky
  except through glass or the two plugged hangar mouths; the vehicle hall's mouth is not plugged
  but shut by the folded ramp), door widths, standing room at every machine, and the size and
  triangle limits.
"""

import json
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import citadel_kit as kit
from citadel_kit import Probe, describe_display, eye_ray, spread, rounded, point_dict, to_blender
from citadel_plan import *                                       # noqa: F401,F403
import citadel_hull
import citadel_landing
import citadel_parts
from citadel_rooms import bay_box, stair_hole

BODY, TALL = 0.30, 1.80
RING = [Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0)) for a in range(0, 360, 30)]
A, M, B, C, D = DECK_A, DECK_M, DECK_B, DECK_C, DECK_D

# The way in from the ground: up the middle of the lowered ramp, then down the middle of the hall's roadway.
_ramp = lambda name, along: (name, RAMP_F, round(ramp_point(along)[1], 3), round(ramp_point(along)[2], 3))
_hall = lambda name, r: (name, RAMP_F, r, round(hall_floor_u(r), 3))
# The spine of the walk graph. Each entry is a room (or a place), a deck height and a chain of
# waypoints (name, f, r), or (name, f, r, u) where the floor is not at the deck's height:
# consecutive waypoints are joined by a straight walk. The FIRST waypoint is on the ground at the
# ramp's foot: everything must be reached from it.
CHAINS = [
    ("ramp", GROUND_U, [("foot", RAMP_F, round(RAMP_TOE_R + 0.8, 3)), _ramp("toe", RAMP_LEN - 0.55), _ramp("outer", 2.5 * RAMP_LEAF), _ramp("outer_joint", 2 * RAMP_LEAF),
                        _ramp("middle", 1.5 * RAMP_LEAF), _ramp("inner_joint", RAMP_LEAF), _ramp("inner", 0.5 * RAMP_LEAF), _ramp("sill", 0.45)]),
    ("ramp_hall", A, [_hall("seat", SILL_R - 0.5), _hall("slope_foot", LANDING_R - 0.3), _hall("slope_low", 16.6), _hall("slope_high", 14.6), _hall("slope_head", VHALL_LEVEL_R + 0.3),
                      ("level", RAMP_F, 11.5), ("arch", RAMP_F, NAVE + 0.1)]),
    ("ramp_hall", A, [("aft_side", ROAD_F[0] + 0.7, 11.5), ("level", RAMP_F, 11.5), ("fwd_side", ROAD_F[1] - 0.7, 11.5)]),
    ("hangar", A, [("approach", -66.0, 0.0), ("stern_mouth", -56.6, 0.0), ("aft", -50.0, 0.0), ("n1", -43.5, 0.0), ("n2", -28.0, 0.0), ("n3", -12.3, 0.0), ("n4", 3.4, 0.0),
                   ("n5", 15.0, 0.0), ("f1", 26.0, 0.0), ("f2", 36.0, 0.0), ("f3", 45.0, 0.0), ("f4", 54.0, 0.0), ("bow_mouth", 61.5, 0.0), ("apron", 69.5, 0.0)]),
    ("bay_port", A, [("b1", -43.5, -14.0), ("b2", -28.0, -14.0), ("b3", -12.3, -14.0), ("b4", 3.4, -14.0), ("b5", 15.0, -14.0)]),
    ("bay_stbd", A, [("b1", -43.5, 14.0), ("b2", -28.0, 14.0), ("b3", -12.3, 14.0), ("b4", 3.4, 14.0), ("b5", 15.0, 14.0)]),
    ("hall_port", A, [("a", 18.6, -11.5), ("b", 27.0, -11.5), ("c", 36.0, -11.5), ("d", 45.7, -11.5), ("e", 55.5, -11.5)]),
    ("hall_stbd", A, [("a", 32.4, 11.5), ("c", 36.0, 11.5), ("d", 45.7, 11.5), ("e", 55.5, 11.5)]),
    ("hall_aft", A, [("a", -53.5, 11.5), ("b", -47.2, 11.5)]),
    ("ready_room", A, [("aft", 18.6, -15.5), ("corner", 18.6, -13.45), ("aisle", 21.3, -13.45), ("mid", 24.0, -13.45), ("fwd", 25.2, -15.0)]),
    ("stair_a", A, [("door", 31.0, -13.8), ("s1_foot", S1["foot_f"] - 0.55, -13.8)]),
    ("armoury", A, [("door", 52.0, -13.9), ("aisle", 49.9, -13.9), ("back", 49.9, -16.4)]),
    ("workshop", A, [("aft", 32.0, 13.9), ("door", 36.0, 13.8), ("fwd", 41.0, 13.9)]),
    ("sick_bay", A, [("aft", 46.8, 13.8), ("door", 50.0, 13.8), ("fwd", 55.0, 13.8)]),
    ("flight_control", M, [("fwd", 28.2, -12.6), ("mid", 24.2, -13.0), ("aft", 19.4, -13.0), ("port", 19.4, -16.4)]),
    ("gallery", M, [("aft", 30.2, -11.5), ("stair", 40.6, -11.5), ("lift", 45.7, -11.5)]),
    ("stair_m", M, [("s1_head", S1["head_f"] + 0.5, -13.8), ("landing", 40.6, -14.7), ("s2_foot", S2["foot_f"] + 0.6, -15.6)]),
    ("stair_b", B, [("s2_head", S2["head_f"] - 0.5, -15.6), ("door", 31.0, -13.9)]),
    ("corridor_port", B, [("a", -55.0, -11.5), ("b", -53.5, -11.5), ("c", -36.0, -11.5), ("d", -21.0, -11.5), ("e", 2.0, -11.5), ("f", 21.0, -11.5), ("g", 31.0, -11.5), ("h", 45.7, -11.5)]),
    ("corridor_stbd", B, [("a", -55.0, 11.5), ("b", -51.2, 11.5), ("c", -36.0, 11.5), ("d", -17.0, 11.5), ("e", 2.0, 11.5), ("f", 13.0, 11.5)]),
    ("quarters_port", B, [("door", -36.0, -9.0), ("aisle", -36.0, -6.6), ("aft", -44.0, -6.6)]),
    ("quarters_port", B, [("aisle", -36.0, -6.6), ("fwd", -31.5, -6.3)]),
    ("quarters_stbd", B, [("door", -36.0, 9.0), ("aisle", -36.0, 6.6), ("aft", -44.0, 6.6)]),
    ("quarters_stbd", B, [("aisle", -36.0, 6.6), ("fwd", -31.5, 6.3)]),
    ("mess", B, [("aft", -6.8, -8.7), ("door", 2.0, -9.2), ("fwd", 9.6, -8.7)]),
    ("mess", B, [("door", 2.0, -9.2), ("aisle", 3.0, -6.0)]),
    ("briefing", B, [("aft", 14.8, -9.45), ("door", 21.0, -9.45), ("fwd", 26.2, -9.45), ("front", 26.2, -6.6)]),
    ("cic", B, [("aft", -4.8, 6.8), ("west", -2.0, 8.6), ("door", 2.0, 9.2), ("east", 5.0, 8.6), ("fwd", 8.8, 6.8)]),
    ("cross_port", B, [("mid", -21.0, -7.3)]),
    ("cross_stbd", B, [("mid", -17.0, 7.3)]),
    ("lobby_b", B, [("port", -21.0, -3.4), ("aft", -19.6, -0.5), ("lift", -19.45, 2.1), ("stbd", -17.0, 3.4), ("fwd", -12.2, 0.0), ("t1_foot", T1["foot_f"] + 0.6, -3.2)]),
    ("lobby_b", B, [("aft", -19.6, -0.5), ("fwd", -12.2, 0.0)]),
    ("engineering", B, [("port", -53.5, -9.2), ("fp", -53.0, -4.0), ("fs", -53.0, 4.0), ("stbd", -53.5, 9.2), ("ms", -59.5, 7.0), ("as", -63.6, 6.5), ("am", -63.6, 0.0),
                        ("ap", -63.6, -6.5), ("mp", -59.5, -7.0), ("port", -53.5, -9.2)]),
    ("tower_hall", C, [("t1_head", T1["head_f"] - 0.5, -3.2), ("aft", -20.3, -3.2), ("t2_foot", T2["foot_f"] - 0.7, -1.6), ("aft_mid", -20.2, 0.5), ("lift", -19.45, 2.1), ("mid", -14.0, 2.0)]),
    ("tower_landing", D, [("t2_head", T2["head_f"] + 0.9, -1.6), ("fwd", -13.15, 0.6), ("lift", -19.45, 2.1)]),
    ("bridge", D, [("mid_p", -9.0, -1.62), ("aft_p", -11.78, -1.62), ("aft", -11.78, 0.0), ("aft_s", -11.78, 1.62), ("mid_s", -9.0, 1.62), ("fwd_s", -7.9, 1.75)]),
]
# Walks between rooms that no doorway makes: across the colonnade, and up the stairs.
LINKS = [("ramp_sill", "ramp_hall_seat"), ("ramp_hall_arch", "hangar_f1")] + [(f"hangar_n{k}", f"bay_port_b{k}") for k in range(1, 6)] + [(f"hangar_n{k}", f"bay_stbd_b{k}") for k in range(1, 6)] + [
    ("stair_a_s1_foot", "stair_m_s1_head"), ("stair_m_s2_foot", "stair_b_s2_head"), ("lobby_b_t1_foot", "tower_hall_t1_head"), ("tower_hall_t2_foot", "tower_landing_t2_head")]


def hubs():
    nodes, edges = [], []
    index = {}
    for room, u, chain in CHAINS:
        last = None
        for name, f, r, *own in chain:
            key = f"{room}_{name}"
            if key not in index:
                index[key] = len(nodes)
                nodes.append({"name": key, "at": rounded((f, r, own[0] if own else u)), "room": room})
            if last is not None:
                edges.append([index[last], index[key]])
            last = key
    for a, b in LINKS:
        edges.append([index[a], index[b]])
    return nodes, edges, index


def walk(probe, a, b, step=0.08):
    """Walks a straight line between two floor points as a capsule. Returns what it found."""
    a, b = Vector(a), Vector(b)
    count = max(1, int(math.ceil((Vector((b[0] - a[0], b[1] - a[1], 0.0))).length / step)))
    u = a[2]
    result = {"ok": True, "largest_step": 0.0, "headroom": 99.0, "clear": 99.0}
    for i in range(count + 1):
        p = a.lerp(b, i / count)
        floor = probe.floor(p[0], p[1], u, above=0.50, below=0.75)
        if floor is None:
            return {**result, "ok": False, "why": "no floor at " + str(rounded((p[0], p[1], u)))}
        if i > 0:
            result["largest_step"] = max(result["largest_step"], abs(floor - u))
        u = floor
        up, _ = probe.cast((p[0], p[1], u + 0.30), (0, 0, 1), 30.0)
        if up is not None:
            result["headroom"] = min(result["headroom"], up + 0.30)
        for h in (0.42, 0.95, 1.55):
            for d in RING:
                reach, _ = probe.cast((p[0], p[1], u + h), d, 1.6)
                if reach is not None and reach < result["clear"]:
                    result["clear"] = reach
                    result["tightest_at"] = rounded((p[0], p[1], u + h))
    if result["largest_step"] > 0.26:
        result.update(ok=False, why="a step of %.2f m" % result["largest_step"])
    elif result["clear"] < BODY:
        result.update(ok=False, why="only %.2f m of room for the body at %s" % (result["clear"], result.get("tightest_at")))
    elif result["headroom"] < TALL + 0.1:
        result.update(ok=False, why="headroom %.2f m" % result["headroom"])
    return result


def check_graph(probe, graph):
    worst = {"largest_step": 0.0, "headroom": 99.0, "clear": 99.0}
    failures = []
    lowest = None
    for a, b in graph["edges"]:
        found = walk(probe, graph["nodes"][a]["at"], graph["nodes"][b]["at"])
        if not found["ok"]:
            failures.append({"from": graph["nodes"][a]["name"], "to": graph["nodes"][b]["name"], "why": found.get("why")})
        worst["largest_step"] = max(worst["largest_step"], found["largest_step"])
        if found["headroom"] < worst["headroom"]:
            worst["headroom"] = found["headroom"]
            lowest = graph["nodes"][a]["name"] + " to " + graph["nodes"][b]["name"]
        if found["clear"] < worst["clear"]:
            worst["clear"] = found["clear"]
            worst["tightest_edge"] = graph["nodes"][a]["name"] + " to " + graph["nodes"][b]["name"]
    # Is everything joined up?
    reached, frontier = {0}, [0]
    while frontier:
        i = frontier.pop()
        for a, b in graph["edges"]:
            for x, y in ((a, b), (b, a)):
                if x == i and y not in reached:
                    reached.add(y)
                    frontier.append(y)
    return {"edges_walked": len(graph["edges"]), "edges_blocked": failures, "nodes": len(graph["nodes"]),
            "nodes_reached_from_the_ground": len(reached), "largest_step_m": round(worst["largest_step"], 3),
            "least_headroom_m": round(worst["headroom"], 2), "least_headroom_on": lowest,
            "least_room_for_the_body_m": round(worst["clear"], 2), "tightest_edge": worst.get("tightest_edge"),
            "body": {"radius_m": BODY, "height_m": TALL}}


def check_standing_room(probe):
    """In front of every machine: how much room there is to stand, fore and aft of the stand
    point along the way the person faces, and sideways."""
    result = {}
    for component in kit.COMPONENTS:
        s, faces = component["stand"], Vector(component["faces"])
        side = Vector((-faces[1], faces[0], 0.0))
        depth, width, reach = 99.0, 99.0, 99.0
        for h in (0.25, 1.0, 1.6):
            origin = (s["f"], s["r"], s["u"] + h)
            ahead, _ = probe.cast(origin, faces, 6.0)
            behind, _ = probe.cast(origin, -faces, 6.0)
            left, _ = probe.cast(origin, side, 6.0)
            right, _ = probe.cast(origin, -side, 6.0)
            depth = min(depth, (ahead or 6.0) + (behind or 6.0))
            width = min(width, (left or 6.0) + (right or 6.0))
            reach = min(reach, ahead or 6.0)
        result[component["name"]] = {"standing_depth_m": round(depth, 2), "standing_width_m": round(width, 2), "reach_to_machine_m": round(reach, 2)}
    return result


def check_view(probe, bare):
    """From the pilot's eye: what share of each part of the view is seen through glass, how far
    down over the nose the pilot sees, and whether each display is in plain sight."""
    sectors = {"forward": (-30, 30, -8, 25), "left": (-100, -35, -5, 30), "right": (35, 100, -5, 30), "up": (-60, 60, 30, 75), "down_forward": (-25, 25, -25, -10)}
    result = {}
    for name, (az0, az1, el0, el1) in sectors.items():
        glass = total = 0
        for az in range(az0, az1 + 1, 3):
            for el in range(el0, el1 + 1, 3):
                a, e = math.radians(az), math.radians(el)
                _, through = probe.see(EYE, (math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
                glass += through
                total += 1
        result[name] = round(glass / total, 2)
    over_nose = {}
    for az in (-90, -60, -40, -20, 0, 20, 40, 60, 90):
        lowest = 0.0
        for tenth in range(0, 450):
            end, through = probe.see(EYE, eye_ray(az, tenth / 10.0))
            if end != "sky" or not through:
                break
            lowest = tenth / 10.0
        over_nose[str(az)] = lowest
    result["down_over_nose_deg"] = over_nose
    # The binnacle may not hide any sky the hull does not hide anyway.
    compared = hidden = 0
    hidden_at = []
    for half in range(-140, 141, 2):
        for quarter in range(0, 180, 2):
            azimuth, down = half / 2.0, quarter / 4.0
            end, through = bare.see(EYE, eye_ray(azimuth, down))
            if end == "sky" and through:
                compared += 1
                end, through = probe.see(EYE, eye_ray(azimuth, down))
                if not (end == "sky" and through):
                    hidden += 1
                    hidden_at.append([azimuth, down])
    plain = {}
    for display in kit.DISPLAYS:
        seen = total = 0
        for i in range(9):
            for j in range(9):
                point = display["centre"] + display["right"] * display["width"] * (i - 4) / 8.2 + display["up"] * display["height"] * (j - 4) / 8.2
                _, slot = probe.cast(EYE, point - Vector(EYE))
                seen += slot == display["slot"]
                total += 1
        plain[display["slot"]] = round(seen / total, 2)
    result["binnacle"] = {"sight_lines_to_the_outside_compared": compared, "of_those_hidden_by_binnacle": hidden, "hidden_at_azimuth_down_deg": hidden_at[:6] + hidden_at[-6:] if hidden_at else [],
                          "share_of_each_display_in_plain_sight": plain}
    return result


def check_glass(ship):
    """Every pane of glass must be a closed solid that faces outward (positive volume)."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ship.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    names = [slot.name for slot in ship.material_slots]
    glass_index = names.index("glass")
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != glass_index], context="FACES")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.faces.ensure_lookup_table()
    seen, panes, inside_out, not_closed, big = set(), 0, 0, 0, 0
    for start in bm.faces:
        if start.index in seen:
            continue
        stack, volume, closed, area = [start], 0.0, True, 0.0
        seen.add(start.index)
        while stack:
            face = stack.pop()
            a, b, c = (v.co for v in face.verts)
            volume += a.dot(b.cross(c)) / 6.0
            area += face.calc_area()
            for edge in face.edges:
                closed = closed and len(edge.link_faces) == 2
                for other in edge.link_faces:
                    if other.index not in seen:
                        seen.add(other.index)
                        stack.append(other)
        panes += 1
        big += area > 2.0
        inside_out += volume < 0.0
        not_closed += not closed
    count = len(bm.faces)
    bm.free()
    return {"glass_triangles": count, "panes": panes, "bridge_panes": int(big), "panes_inside_out": int(inside_out), "panes_not_closed": int(not_closed)}


def check_headroom(probe):
    """Clear height over the seated pilot's head, and whether a standing person fits at the spot
    behind the pilot's seat."""
    above_eye, _ = probe.cast(EYE, (0, 0, 1), 6.0)
    stand, radius, tall = kit.NOTES["stand_by_seat"], 0.34, 1.84
    margin = 99.0
    for i in range(-4, 5):
        for j in range(-4, 5):
            df, dr = i * radius / 4, j * radius / 4
            d2 = df * df + dr * dr
            if d2 > radius * radius:
                continue
            top = tall - radius + math.sqrt(radius * radius - d2)
            ceiling, _ = probe.cast((stand["f"] + df, stand["r"] + dr, stand["u"] + 1.60), (0, 0, 1), 6.0)
            if ceiling is not None:
                margin = min(margin, 1.60 + ceiling - top)
    return {"above_pilot_eye_m": round(above_eye, 2) if above_eye is not None else "open sky", "standing_capsule_margin_m": round(margin, 2)}


def tree_of(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def box_tree(lo, hi):
    """A BVH of a solid box, in ship space (lo, hi are (f, r, u))."""
    corners = [to_blender((f, r, u)) for f in (lo[0], hi[0]) for r in (lo[1], hi[1]) for u in (lo[2], hi[2])]
    return BVHTree.FromPolygons(corners, [list(face) for face in kit.BOX_FACES])


def build_graph(collision_probe):
    """The spine; a waypoint in every doorway, joined to the nearest waypoint it can be walked to
    in each of the two rooms it joins; and a spur from every point of interest to the nearest
    waypoint it can be walked to in a straight line (all tried against the collision model)."""
    nodes, edges, index = hubs()
    hub_count = len(nodes)
    unreached = []

    def join(name, point, room=None, limit=14.0):
        p = Vector(point)
        near = sorted((i for i in range(hub_count) if (room is None or nodes[i]["room"] == room) and abs(nodes[i]["at"][2] - p[2]) < 0.5),
                      key=lambda i: (Vector(nodes[i]["at"]) - p).length)
        for i in near[:8]:
            hub = Vector(nodes[i]["at"])
            if (hub - p).length > limit:
                continue
            if (hub - p).length < 0.05 or walk(collision_probe, hub, p)["ok"]:
                return i
        return None

    for name, door in DOORS.items():
        at, through = Vector(door["at"]), Vector(door["through"])
        nodes.append({"name": "door_" + name, "at": rounded(at), "room": None})
        middle = len(nodes) - 1
        for way, room in ((-1, door["rooms"][0]), (1, door["rooms"][1])):
            side = at + through * way * (0.7 + door.get("depth", SLAB))             # clear of the bulkhead, however thick
            nodes.append({"name": f"door_{name}_{room}", "at": rounded(side), "room": room})
            edges.append([middle, len(nodes) - 1])
            chosen = join(nodes[-1]["name"], side, room)
            if chosen is None:
                unreached.append(nodes[-1]["name"])
            else:
                edges.append([chosen, len(nodes) - 1])
    spots = []
    for station in kit.STATIONS:
        s = station["stand"]
        spots.append(("station_" + station["name"], (s["f"], s["r"], s["u"])))
    for component in kit.COMPONENTS:
        s = component["stand"]
        spots.append(("component_" + component["name"], (s["f"], s["r"], s["u"])))
    for conduit in kit.CONDUITS:
        s = conduit["junction"]["stand"]
        spots.append(("junction_%s_to_%s" % (conduit["from"], conduit["to"]), (s["f"], s["r"], s["u"])))
    seen = set()
    for bunk in kit.BUNKS:
        s = bunk["point"]
        key = (round(s["f"], 2), round(s["r"], 2))
        if key not in seen:
            seen.add(key)
            spots.append(("berths_" + bunk["name"].rsplit("_", 1)[0].split("_", 1)[1], (s["f"], s["r"], s["u"])))
    for bay in fighter_bays():
        spots.append(("boarding_" + bay["name"], tuple(bay["boarding"])))
    for lift in citadel_parts.ELEVATORS:
        for stop in lift["stops"]:
            spots.append(("%s_landing_%s" % (lift["name"], stop["deck"].lower()), tuple(stop["call_point"])))
    for name, point in spots:
        chosen = join(name, point)
        nodes.append({"name": name, "at": rounded(point), "room": None})
        if chosen is None:
            unreached.append(name)
        else:
            edges.append([chosen, len(nodes) - 1])
    for node in nodes:
        node.pop("room", None)
    return {"nodes": nodes, "edges": edges}, unreached


def check_widths(probe):
    """Clear width and height of every doorway (the lifts' landings too), measured across it at several heights."""
    doors = {}
    entries = [(name, Vector(door["at"]), Vector(door["through"])) for name, door in list(DOORS.items()) + list(OPENINGS.items())]
    for lift in citadel_parts.ELEVATORS:
        for stop in lift["stops"]:
            box = stop["doorway"]
            entries.append(("%s_landing_%s" % (lift["name"], stop["deck"].lower()), Vector((sum(box["f"]) / 2, sum(box["r"]) / 2, stop["u"])), Vector(stop["door_faces"])))
    for name, at, through in entries:
        across = Vector((-through[1], through[0], 0.0))
        width, height = 99.0, 99.0
        big = name in OPENINGS
        for h in (0.15, 0.6, 1.1, 1.6, 2.0) + ((3.0, 4.0) if big else ()):
            left, _ = probe.cast(at + Vector((0, 0, h)), across, 8.0)
            right, _ = probe.cast(at + Vector((0, 0, h)), -across, 8.0)
            width = min(width, (left or 8.0) + (right or 8.0))
        for along in (-0.10, 0.0, 0.10):
            for side in (-0.4, 0.0, 0.4) + ((-4.6, 4.6) if big else ()):
                up, _ = probe.cast(at + through * along + across * side + Vector((0, 0, 0.3)), (0, 0, 1), 9.0)
                height = min(height, (up or 9.0) + 0.3)
        doors[name] = {"clear_width_m": round(width, 2), "clear_height_m": round(height, 2)}
    return {"doors": doors}


def plugs():
    """The two hangar mouths, stopped up for the enclosure check (inside each frame)."""
    out = []
    for m in MOUTH.values():
        f = m["f_out"] - m["way"] * 0.4
        out.append([(f, -NAVE - 0.6, -0.5), (f, NAVE + 0.6, -0.5), (f, NAVE + 0.6, HANGAR_CLEAR + 0.6), (f, -NAVE - 0.6, HANGAR_CLEAR + 0.6)])
    return out


def check_enclosed(ship):
    """Stops up the two hangar mouths, then casts rays every way from inside every room, stair
    well and lift shaft. A ray that reaches open sky without passing through glass has found a hole.
    (`ship` here has the folded ramp in it: the vehicle hall's mouth is not plugged, the ramp must shut it.)"""
    probe = Probe(ship, plugs=plugs())
    rng = random.Random(5)
    origins = {}
    for name in ROOM_ORDER:
        (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
        origins[name] = [(f0 + (f1 - f0) * a, r0 + (r1 - r0) * b, u0 + (u1 - u0) * c) for a, b, c in ((0.5, 0.45, 0.55), (0.12, 0.2, 0.25), (0.9, 0.82, 0.8))]
    origins["bridge"].append((NOSE_F - 0.9, 0.0, DECK_D + 1.6))
    origins["stairs"] = [(s["foot_f"] + s["way"] * 3.5, (s["r0"] + s["r1"]) / 2, s["u0"] + 3.6) for s in STAIRS.values()]
    origins["lift_shafts"] = [((f0 + f1) / 2, (r0 + r1) / 2, lift["stops"][0][1] + h) for lift in LIFTS.values() for (f0, f1), (r0, r1) in (lift["shaft"],) for h in (1.5, 4.2)]
    result, total, holes, examples = {}, 0, 0, []
    for room, points in origins.items():
        escaped = 0
        for origin in points:
            for _ in range(2500):
                d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
                end, through = probe.see(origin, d)
                total += 1
                if end == "sky" and not through:
                    escaped += 1
                    if len(examples) < 12:
                        examples.append({"room": room, "from": rounded(origin), "direction": rounded(d)})
        result[room] = escaped
        holes += escaped
    return {"rays_cast": total, "rays_escaping_through_hull": holes, "by_room": result, "examples": examples,
            "note": "the two hangar mouths are plugged for this check; glass counts as hull; the vehicle hall's mouth is shut only by the ramp's three "
                    "leaves, stowed (placed by the game's arithmetic at drive 0)"}


FAR = 60.0                      # how far beyond each mouth a path is drawn (and checked)


def launch_path(f, r):
    """Deck-level points from a bay sideways to the runway and out through the bow mouth."""
    return [[f, r, 0.0], [f, 0.0, 0.0], [HANGAR_F1, 0.0, 0.0], [MOUTH["bow"]["field_f"], 0.0, 0.0], [APRON_F, 0.0, 0.0], [F_BOW + FAR, 0.0, 0.0]]


def recovery_path(f, r):
    """Deck-level points from astern in through the stern mouth, up the runway and sideways into a bay."""
    return [[F_STERN - FAR, 0.0, 0.0], [F_STERN, 0.0, 0.0], [MOUTH["stern"]["field_f"], 0.0, 0.0], [HANGAR_F0, 0.0, 0.0], [f, 0.0, 0.0], [f, r, 0.0]]


def fighter_bays():
    bays = []
    top = round(FIGHTER["u"][1] + FIGHTER["gear"] + BAY_OVER, 2)
    for name, f, r in bay_list():
        a0, a1, b0, b1 = bay_box(f, r)
        bays.append({"name": name, "point": [f, r, 0.0], "at": [f, r, 0.0], "nose": [1.0, 0.0, 0.0], "side": "starboard" if r > 0 else "port",
                     "fighter_origin": [f, r, FIGHTER["gear"]],
                     "clear_box": {"f": [round(a0, 2), round(a1, 2)], "r": [round(b0, 2), round(b1, 2)], "u": [0.0, top]},
                     "boarding": [round(f + 0.62, 2), round(r - 1.62, 2), 0.0],
                     "launch_path": launch_path(f, r), "path": launch_path(f, r), "recovery_path": recovery_path(f, r),
                     "note": "the Shrike stands with its origin on fighter_origin (%.2f m above the deck point), nose along `nose` (forward); its ladder is on its "
                             "left (the ship's port side): `boarding` is the deck point at its foot. To launch it slides sideways (nose still forward) to the "
                             "runway on the centreline, then flies forward out of the bow mouth; recovery is the reverse, in through the stern mouth" % FIGHTER["gear"]})
    return bays


def swept_boxes(f, r):
    """The boxes a fighter sweeps on its way from a bay to the runway, out of the bow, and in from the stern
    (its span and length with 0.6 m to spare each side and 1.0 m over it)."""
    top = FIGHTER["u"][1] + FIGHTER["gear"] + 1.0
    half = FIGHTER["r"][1] + 0.6
    side = ((f + FIGHTER["f"][0] - 0.6, min(0.0, r) - half, 0.03), (f + FIGHTER["f"][1] + 0.6, max(0.0, r) + half, top))
    out = ((f + FIGHTER["f"][0], -half, 0.03), (F_BOW + FAR, half, top))
    back = ((F_STERN - FAR, -half, 0.03), (f + FIGHTER["f"][1], half, top))
    return side, out, back


def check_fighters(ship, collision):
    """Is each bay's clear box empty, and the boxes its fighter sweeps launching and recovering?"""
    trees = {"visible_mesh": tree_of(ship), "collision_model": tree_of(collision)}
    top = FIGHTER["u"][1] + FIGHTER["gear"]
    result = {"bay_clear_m": {"all_round": BAY_CLEAR, "overhead": BAY_OVER}, "bays": {}, "launch_paths": {}, "recovery_paths": {}}
    for name, f, r in bay_list():
        a0, a1, b0, b1 = bay_box(f, r)
        bay = box_tree((a0, b0, 0.03), (a1, b1, top + BAY_OVER))
        side, out, back = (box_tree(*b) for b in swept_boxes(f, r))
        result["bays"][name] = {key: len(bay.overlap(tree)) for key, tree in trees.items()}
        result["launch_paths"][name] = {key: len(side.overlap(tree)) + len(out.overlap(tree)) for key, tree in trees.items()}
        result["recovery_paths"][name] = {key: len(side.overlap(tree)) + len(back.overlap(tree)) for key, tree in trees.items()}
    probe = Probe(ship)
    heights = []
    for f in [F_STERN + 1.0, MOUTH["stern"]["door_f"], MOUTH["stern"]["field_f"], MOUTH["bow"]["door_f"], MOUTH["bow"]["field_f"]] + [g + 0.01 for g in range(-54, 60, 3)]:
        for r in (-RUNWAY_HALF, 0.0, RUNWAY_HALF):
            up, _ = probe.cast((f, r, 0.3), (0, 0, 1), 30.0)
            heights.append((up or 30.0) + 0.3)
    for name, f, r in bay_list():
        up, _ = probe.cast((f, r, 0.3), (0, 0, 1), 30.0)
        heights.append((up or 30.0) + 0.3)
    result["least_clear_height_over_runway_bays_and_mouths_m"] = round(min(heights), 2)
    result["note"] = "numbers are triangles of the ship that intrude into each box: all must be 0"
    result["ok"] = all(v == 0 for group in ("bays", "launch_paths", "recovery_paths") for entry in result[group].values() for v in entry.values()) and min(heights) >= 7.5
    return result


# ----------------------------------------------------------------------------------------------
# The ramp and the gear.
# ----------------------------------------------------------------------------------------------

SHIP_TO_BLENDER = Matrix(((0.0, -1.0, 0.0, 0.0), (-1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
STOWED, DOWN = {"ramp": 0.0, "gear": 0.0}, {"ramp": 1.0, "gear": 1.0}


def moved_copy(obj, matrix, name):
    """A copy of a moving part's mesh, moved by a ship-space matrix (see citadel_parts.part_matrices)."""
    copy = obj.copy()
    copy.data = obj.data.copy()
    copy.name = name
    copy.data.transform(SHIP_TO_BLENDER @ matrix @ SHIP_TO_BLENDER)
    bpy.context.scene.collection.objects.link(copy)
    return copy


def ground_object():
    """The ground about the ramp's foot, landed (a slab, for the walk)."""
    r0, r1 = RAMP_TOE_R - 3.0, RAMP_TOE_R + 6.0
    corners = [(RAMP_F - 12.0, r0), (RAMP_F + 12.0, r0), (RAMP_F + 12.0, r1), (RAMP_F - 12.0, r1)]
    mesh = bpy.data.meshes.new("check_ground")
    mesh.from_pydata([to_blender((f, r, u)) for u in (GROUND_U, GROUND_U - 0.5) for f, r in corners], [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    mesh.materials.append(bpy.data.materials.get("ground") or bpy.data.materials.new("ground"))
    obj = bpy.data.objects.new("check_ground", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def joined(name, base, extras):
    """A copy of `base` with other objects joined into it (they are used up)."""
    whole = base.copy()
    whole.data = base.data.copy()
    whole.name = name
    bpy.context.scene.collection.objects.link(whole)
    if extras:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in [whole] + list(extras):
            obj.select_set(True)
        bpy.context.view_layer.objects.active = whole
        bpy.ops.object.join()
    return whole


def with_parts(name, base, part_objects, drives, wanted, ground=False):
    """`base` with the moving parts `wanted(part name)` picks, placed as the game places them for `drives`."""
    at = citadel_parts.part_matrices(drives)
    extras = [moved_copy(obj, at[part], "check_" + part) for part, (obj, _) in part_objects.items() if wanted(part)]
    return joined(name, base, extras + ([ground_object()] if ground else []))


def ship_points(obj, matrix=None):
    """An object's vertices in ship space (N x 3), moved by a ship-space matrix."""
    co = np.empty(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    points = np.stack([-co[:, 1], -co[:, 0], co[:, 2]], axis=1)
    if matrix is not None:
        m = np.array(matrix)
        points = points @ m[:3, :3].T + m[:3, 3]
    return points


def outside_hull(points):
    """How far outside the hull's envelope each point (ship space, N x 3) is, in metres (negative:
    inside). The envelope is the main hull's own section at the point's F (the flat of the keel,
    the V flank, the turn of the bilge, the belt, the tumblehome, the roof) and, on the starboard
    side, the box of the frame built out round the vehicle hall's mouth. It is the largest of the
    distances beyond each face, which is exact wherever one face is nearest."""
    f, r, u = points[:, 0], np.abs(points[:, 1]), points[:, 2]
    w = np.interp(f, [k[0] for k in BEAM_KEYS], [k[1] for k in BEAM_KEYS])
    out = w - FLANK_IN_BY
    top = np.where(f <= F_GLACIS, ROOF_U, ROOF_U + (BOW_ROOF_U - ROOF_U) * np.clip((f - F_GLACIS) / (F_BOW - F_GLACIS), 0.0, 1.0))
    chine = w - CHINE[0]
    edge = chine - (ROOF_IN_BY - CHINE[0]) * (top - CHINE[1]) / (ROOF_U - CHINE[1])

    def beyond(r0, u0, r1, u1):
        dr, du = r1 - r0, u1 - u0
        return ((r - r0) * du - (u - u0) * dr) / np.hypot(dr, du)

    far = np.maximum.reduce([KEEL_U - u, beyond(KEEL_HALF, KEEL_U, out, FLANK_U), beyond(out, FLANK_U, w, BELT[0]), r - w, beyond(w, BELT[1], chine, CHINE[1]),
                             beyond(chine, CHINE[1], edge, top), u - top, F_STERN - f, f - F_BOW])
    frame = np.maximum.reduce([FRAME_F[0] - f, f - FRAME_F[1], points[:, 1] - FRAME_R, WALL_IN - points[:, 1], FRAME_U[0] - u, u - FRAME_U[1]])
    return np.minimum(far, frame)


def swept_boxes_in(clear=0.08, height=4.2, to_r=0.0):
    """The box a vehicle sweeps on its way in: the roadway's width, from `clear` over the floor to
    `height` over that, from 3 m out on the ground beyond the ramp's toe, up the ramp, through the
    hall and across the nave to the centreline; one length for each stretch of even slope."""
    marks = [(RAMP_TOE_R + 3.0, GROUND_U), (RAMP_TOE_R, GROUND_U), (SILL_R, SILL_U), (LANDING_R, SILL_U), (VHALL_LEVEL_R, 0.0), (to_r, 0.0)]
    boxes = []
    for (r0, u0), (r1, u1) in zip(marks, marks[1:]):
        corners = [to_blender((f, r, u + lift)) for f in ROAD_F for r, u in ((r0, u0), (r1, u1)) for lift in (clear, clear + height)]
        boxes.append(BVHTree.FromPolygons(corners, [list(face) for face in kit.BOX_FACES]))
    return boxes


def check_ramp_clear(ship, collision, part_objects):
    """Does the swept box touch anything: the visible mesh, the collision model, or any moving part as modelled (ramp lowered, gear down)?"""
    def tree_and_middles(obj):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.faces.ensure_lookup_table()
        middles = [kit.from_blender(face.calc_center_median()) for face in bm.faces]
        tree = BVHTree.FromBMesh(bm)
        bm.free()
        return tree, middles

    at = citadel_parts.part_matrices({})
    parts = [moved_copy(obj, at[part], "check_" + part) for part, (obj, _) in part_objects.items()]
    trees = {"visible_mesh": [tree_and_middles(ship)], "collision_model": [tree_and_middles(collision)], "moving_parts": [tree_and_middles(obj) for obj in parts]}
    result, where, touching = {name: 0 for name in trees}, {name: [] for name in trees}, []
    for box in swept_boxes_in():
        for name, group in trees.items():
            for k, (tree, middles) in enumerate(group):
                hits = sorted({pair[1] for pair in box.overlap(tree)})
                result[name] += len(hits)
                where[name] += [rounded(middles[i]) for i in hits[:3] if i < len(middles)]
                if hits and name == "moving_parts":
                    touching.append(parts[k].name[6:])
    # (Triangles that cross the box's faces are found above; anything wholly inside it is found by sight lines down the
    # length of each stretch: 34 across the roadway by 22 up its height.)
    blocked, cast = {name: 0 for name in trees}, 0
    marks = [(RAMP_TOE_R + 3.0, GROUND_U), (RAMP_TOE_R, GROUND_U), (SILL_R, SILL_U), (LANDING_R, SILL_U), (VHALL_LEVEL_R, 0.0), (0.0, 0.0)]
    for (r0, u0), (r1, u1) in zip(marks, marks[1:]):
        way = Vector((0.0, r1 - r0, u1 - u0))
        reach, way = way.length, to_blender(way.normalized())
        for i in range(34):
            f = ROAD_F[0] + 0.05 + (RAMP_W - 0.1) * i / 33
            for j in range(22):
                origin = to_blender((f, r0, u0 + 0.09 + 4.18 * j / 21))
                cast += 1
                for name, group in trees.items():
                    for k, (tree, middles) in enumerate(group):
                        hit = tree.ray_cast(origin, way, reach)
                        if hit[0] is not None:
                            blocked[name] += 1
                            where[name].append(rounded(kit.from_blender(hit[0])))
                            if name == "moving_parts":
                                touching.append(parts[k].name[6:])
    for obj in parts:
        bpy.data.objects.remove(obj)
    return {"box": {"width_m": RAMP_W, "height_m": 4.2, "floor_clearance_m": 0.08, "f": list(ROAD_F), "from_r": round(RAMP_TOE_R + 3.0, 2), "to_r": 0.0},
            "triangles_inside": result, "sight_lines_cast": cast, "sight_lines_blocked": blocked, "parts_touching": sorted(set(touching)),
            "first_found_at": {name: found[:8] for name, found in where.items() if found},
            "ok": not any(result.values()) and not any(blocked.values()),
            "note": "the box is swept from the ground beyond the ramp's toe, up the lowered ramp, through the hall and the archway and across the nave to the "
                    "centreline; numbers are triangles that intrude into it: all must be 0"}


def check_ramp_walkable(probe, graph):
    """The slope of every walked edge on the ramp and the hall's floor, and the largest step
    anywhere along the way in: the floor is sampled every centimetre along three lines (the
    roadway's middle and near each kerb), from the ground beyond the toe to the nave's deck."""
    names = [node["name"] for node in graph["nodes"]]
    steepest, steepest_on = 0.0, None
    for a, b in graph["edges"]:
        if not (names[a].startswith("ramp_") and names[b].startswith("ramp_")):
            continue
        p, q = Vector(graph["nodes"][a]["at"]), Vector(graph["nodes"][b]["at"])
        run = math.hypot(q[0] - p[0], q[1] - p[1])
        slope = math.degrees(math.atan2(abs(q[2] - p[2]), run)) if run > 1e-6 else 0.0
        if slope > steepest:
            steepest, steepest_on = slope, names[a] + " to " + names[b]
    lines = {}
    worst_step, missing, off_line = 0.0, 0, 0.0
    for f in (ROAD_F[0] + 0.4, RAMP_F, ROAD_F[1] - 0.4):
        last, step_here, step_at = None, 0.0, None
        r = RAMP_TOE_R + 0.8
        while r > NAVE - 0.5:
            want = path_floor_u(r)
            found = probe.floor(f, r, want, above=0.4, below=0.6)
            if found is None:
                missing += 1
            else:
                off_line = max(off_line, abs(found - want))
                if last is not None and abs(found - last) > step_here:
                    step_here, step_at = abs(found - last), round(r, 2)
                last = found
            r -= 0.01
        lines[str(round(f, 2))] = {"largest_step_m": round(step_here, 3), "at_r": step_at}
        worst_step = max(worst_step, step_here)
    return {"steepest_walked_edge_deg": round(steepest, 2), "steepest_edge": steepest_on, "ramp_slope_deg": RAMP_SLOPE, "hall_slope_deg": round(HALL_SLOPE, 2),
            "largest_step_m": round(worst_step, 3), "lines_at_f": lines, "samples_with_no_floor": missing, "furthest_from_designed_floor_m": round(off_line, 3),
            "ok": steepest <= 21.0 and worst_step <= 0.05 and missing == 0,
            "note": "the limit is 21 degrees and a 5 cm step; a sample 1 cm on along a 20 degree slope is 0.4 cm lower, so largest_step_m is the lip or gap at a joint, the sill or the toe"}


def check_gear(ship, part_objects):
    """Gear down: only the feet may reach the ground, and nothing else of her may be below BELLY_U.
    Gear and ramp stowed: nothing of them may stand more than 0.3 m outside the hull's envelope.
    And while they move, nothing of them may go under the ground she stands on."""
    down, stowed = citadel_parts.part_matrices(DOWN), citadel_parts.part_matrices(STOWED)
    lowest = {part: float(ship_points(obj, down[part])[:, 2].min()) for part, (obj, _) in part_objects.items()}
    hull_lowest = float(ship_points(ship)[:, 2].min())
    feet = {part: round(u, 4) for part, u in lowest.items() if part.endswith("_foot")}
    rest = {part: u for part, u in lowest.items() if not part.endswith("_foot") and not part.startswith("ramp")}
    low_part = min(rest, key=rest.get)
    feet_ok = all(GROUND_U - 0.002 <= u <= GROUND_U + 0.02 for u in feet.values())
    clear_ok = hull_lowest >= BELLY_U and rest[low_part] >= BELLY_U
    ours = [part for part in part_objects if part.startswith(("ramp", "gear"))]
    beyond = {part: float(outside_hull(ship_points(part_objects[part][0], stowed[part])).max()) for part in ours}
    far_part = max(beyond, key=beyond.get)
    # The whole of each drive's travel, in fortieths: how low anything goes.
    moving = {}
    for drive in ("ramp", "gear"):
        low, low_at = 99.0, None
        for k in range(41):
            at = citadel_parts.part_matrices({**DOWN, drive: k / 40.0})
            for part in ours:
                if part.startswith(drive):
                    u = float(ship_points(part_objects[part][0], at[part])[:, 2].min())
                    if u < low:
                        low, low_at = u, [part, k / 40.0]
        moving[drive] = {"lowest_u": round(low, 3), "part_and_drive": low_at}
    moving_ok = all(entry["lowest_u"] >= GROUND_U - 0.002 for entry in moving.values())
    # Stowed, each leg and its foot must lie inside its own well: how much room there is round them (metres; negative: through a wall).
    wells = {}
    for name, side, s, leg in gear_legs():
        key = f"gear_{name}_{side}"
        cloud = np.concatenate([ship_points(part_objects[part][0], stowed[part]) for part in (key, key + "_foot")])
        f, r, u = cloud[:, 0], cloud[:, 1] * s, cloud[:, 2]
        wells[key] = {"fore_and_aft": round(float(min(f.min() - leg["well_f"][0], leg["well_f"][1] - f.max())), 3),
                      "across": round(float(min(r.min() - leg["well_r"][0], leg["well_r"][1] - r.max())), 3),
                      "under_the_roof": round(float(leg["well_top"] - u.max()), 3), "inside_the_flank": round(float(-outside_hull(cloud).max()), 3)}
    wells_ok = all(min(room.values()) >= 0.0 for room in wells.values())
    return {"ground_u": GROUND_U, "feet_lowest_u": feet, "hull_lowest_u": round(hull_lowest, 3), "lowest_other_part": [low_part, round(rest[low_part], 3)],
            "nothing_but_gear_below_u": BELLY_U, "ramp_toe_lowest_u": round(min(u for part, u in lowest.items() if part.startswith("ramp")), 4),
            "stowed_furthest_outside_hull_m": {"part": far_part, "m": round(beyond[far_part], 3)},
            "stowed_outside_hull_by_part_m": {part: round(v, 3) for part, v in beyond.items() if v > 0.0},
            "lowest_while_moving": moving, "stowed_room_in_wells_m": wells, "feet_on_the_ground": feet_ok, "nothing_else_low": clear_ok,
            "stowed_within_hull": beyond[far_part] <= 0.3, "stowed_legs_inside_their_wells": wells_ok, "never_under_the_ground": moving_ok,
            "ok": feet_ok and clear_ok and beyond[far_part] <= 0.3 and moving_ok and wells_ok,
            "note": "stowed poses are worked out with the game's arithmetic (citadel_parts.part_matrices at drive 0); the hull's envelope is her own section "
                    "and, to starboard, the frame built out round the vehicle hall's mouth; the ramp's toe lies on the ground and is not counted with the gear"}


def make_report(ship, collision, triangles, collision_triangles, wear, part_info, part_objects, run_checks=True):
    # Her size: the hull as she flies (the ramp folded in its mouth), standing on her gear (the feet reach down to the ground).
    stowed, down = citadel_parts.part_matrices(STOWED), citadel_parts.part_matrices(DOWN)
    clouds = [ship_points(ship)] + [ship_points(obj, (down if part.startswith("gear") else stowed)[part]) for part, (obj, _) in part_objects.items() if part.startswith(("ramp", "gear"))]
    low, high = np.min([c.min(axis=0) for c in clouds], axis=0), np.max([c.max(axis=0) for c in clouds], axis=0)
    bounds = {"f": [round(float(low[0]), 2), round(float(high[0]), 2)], "r": [round(float(low[1]), 2), round(float(high[1]), 2)], "u": [round(float(low[2]), 2), round(float(high[2]), 2)]}
    box_lo, box_hi = [bounds["f"][0], bounds["r"][0], bounds["u"][0]], [bounds["f"][1], bounds["r"][1], bounds["u"][1]]
    length, width, height = (round(float(high[i] - low[i]), 2) for i in range(3))
    # What is walked on, landed: the collision model and the visible mesh, each with the lowered ramp (the leaves' own meshes
    # are what the game collides with) and the ground at its foot.
    is_ramp = lambda part: part.startswith("ramp")
    landed_collision = with_parts("check_collision_landed", collision, part_objects, DOWN, is_ramp, ground=True)
    landed_ship = with_parts("check_ship_landed", ship, part_objects, DOWN, is_ramp, ground=True)
    shut_ship = with_parts("check_ship_shut", ship, part_objects, STOWED, is_ramp)
    collision_probe = Probe(landed_collision)
    graph, unreached = build_graph(collision_probe)
    checks = {"walk_graph_unreached": unreached}
    limits = {"length_m": [length, [160.0, 172.0]], "beam_m": [width, 46.0], "height_m": [height, 46.0], "triangles": [triangles, 1300000],
              "collision_triangles": [collision_triangles, 20000]}
    limits["ok"] = 160.0 <= length <= 172.0 and width <= 46.0 and height <= 46.0 and triangles <= 1300000 and collision_triangles <= 20000
    checks["limits_check"] = limits
    print("CHECK limits " + json.dumps(limits) + " unreached " + json.dumps(unreached))
    if run_checks:
        visible = Probe(landed_ship)
        checks["walk_graph_on_collision"] = check_graph(collision_probe, graph)
        checks["walk_graph_on_visible_mesh"] = check_graph(visible, graph)
        checks["widths_on_visible_mesh"] = check_widths(visible)
        checks["widths_on_collision"] = check_widths(collision_probe)
        checks["standing_room_at_components"] = check_standing_room(visible)
        checks["fighter_check"] = check_fighters(ship, collision)
        checks["view_check"] = check_view(Probe(ship), Probe(ship, without_group="dash"))
        checks["headroom_check"] = check_headroom(Probe(ship))
        checks["glass_check"] = check_glass(ship)
        checks["enclosure_check"] = check_enclosed(shut_ship)
        checks["ramp_clear_check"] = check_ramp_clear(ship, collision, part_objects)
        checks["ramp_walkable_check"] = {"on_visible_mesh": check_ramp_walkable(visible, graph), "on_collision": check_ramp_walkable(collision_probe, graph)}
        checks["gear_check"] = check_gear(ship, part_objects)
        for name in ("walk_graph_on_collision", "walk_graph_on_visible_mesh", "widths_on_visible_mesh", "widths_on_collision", "standing_room_at_components",
                     "fighter_check", "headroom_check", "glass_check", "enclosure_check", "ramp_clear_check", "ramp_walkable_check", "gear_check"):
            print("CHECK " + name + " " + json.dumps(checks[name]))
        print("CHECK view " + json.dumps(checks["view_check"]))
        seen, widths = checks["walk_graph_on_visible_mesh"], checks["widths_on_visible_mesh"]
        checks = {"summary": {
            "walk_graph_clear_on_collision_model": not checks["walk_graph_on_collision"]["edges_blocked"] and not unreached,
            "walk_graph_clear_on_visible_mesh": not seen["edges_blocked"],
            "whole_graph_reached_from_the_ground": seen["nodes_reached_from_the_ground"] == seen["nodes"],
            "headroom_at_least_2_1_m": seen["least_headroom_m"] >= 2.1 and all(d["clear_height_m"] >= 2.1 for d in widths["doors"].values()),
            "doors_at_least_1_0_m_wide": all(d["clear_width_m"] >= 1.0 for d in widths["doors"].values()),
            "standing_room_at_components_at_least_0_9_m": all(c["standing_depth_m"] >= 0.9 for c in checks["standing_room_at_components"].values()),
            "fighter_bays_and_launch_paths_clear": checks["fighter_check"]["ok"],
            "hull_enclosed": checks["enclosure_check"]["rays_escaping_through_hull"] == 0,
            "ramp_stowed_closes_the_mouth": checks["enclosure_check"]["by_room"]["ramp_hall"] == 0,
            "ramp_clear": checks["ramp_clear_check"]["ok"],
            "ramp_walkable": all(found["ok"] for found in checks["ramp_walkable_check"].values()),
            "gear_clear_of_ground": checks["gear_check"]["ok"] and checks["enclosure_check"]["by_room"]["ramp_hall"] == 0,
            "glass_panes_closed": checks["glass_check"]["panes_not_closed"] == 0 and checks["glass_check"]["panes_inside_out"] == 0,
            "displays_in_plain_sight": all(v >= 0.99 for v in checks["view_check"]["binnacle"]["share_of_each_display_in_plain_sight"].values()),
            "binnacle_hides_no_sky": checks["view_check"]["binnacle"]["of_those_hidden_by_binnacle"] == 0,
            "size_and_triangle_limits": limits["ok"],
        }, "summary_note": "she lands: 'reached_from_the_ground' means reached from the first waypoint, which is on the ground (u = -gear_m) at the foot of "
                           "the lowered ramp, by the ramp, the vehicle hall, doors and stairs alone (no lift is used). The walks are made against the "
                           "collision model and the visible mesh with the ramp's lowered leaves and the ground added to each; the enclosure check is made "
                           "with the ramp folded (it is what shuts the vehicle hall's mouth); gear_clear_of_ground takes in the gear down, the gear and "
                           "the ramp stowed within the hull, and the folded ramp shutting the mouth", **checks}
        print("CHECK summary " + json.dumps(checks["summary"]))
    for obj in (landed_collision, landed_ship, shut_ship):
        bpy.data.objects.remove(obj)
    groups = {"dorsal_fwd": "gunner_a", "dorsal_centre": "gunner_a", "dorsal_mid": "gunner_b", "dorsal_deckhouse": "gunner_b", "ventral": "gunner_c", "flank": "gunner_d"}
    turrets = []
    for mount in TURRETS:
        station = next(v for k, v in groups.items() if mount["name"].startswith(k))
        turrets.append({"name": mount["name"], "mount": [mount["f"], mount["r"], mount["u"]], "up": list(mount["up"]), "forward": [1.0, 0.0, 0.0],
                        "ring_radius_m": 1.32, "gunner_station": station,
                        "note": "a fixed mounting ring; the game's turret model (the Halcyon's turret_base.glb fits: its foot is 1.26 m in radius) "
                                "goes on mount with its U along up and its F along forward"
                                + ("; this one stands on the keel's V flank, facing out and down square to it (she lands: nothing hangs under the flat of the keel)"
                                   if "at" in mount else "")})
    surfaces = kit.SURFACES
    new_slots = [{"name": name, "base_color": list(surfaces[name][1]), "metallic": surfaces[name][2], "roughness": surfaces[name][3],
                  "glow_nits": list(surfaces[name][4]) if surfaces[name][4] else None, "paint": surfaces[name][5],
                  "note": {"deck_plate": "the hangar deck and the apron (the station's slot of this name)", "pad_paint": "painted deck markings (the station's slot)",
                           "field_glow": "the glowing rim of the atmosphere field round each hangar mouth (the station's slot)"}[name]}
                 for name in kit.NEW_SLOTS if name in [slot.name for slot in ship.material_slots]]
    openings = kit.NOTES.get("deck_openings", [])
    clear = checks.get("fighter_check", {}).get("least_clear_height_over_runway_bays_and_mouths_m", HANGAR_CLEAR - 0.16)   # the field's emitters hang lowest
    opening = dict(next((o for o in openings if o["name"] == "bow"), {}))
    parts = [{"name": name, "file": f"part_{name}.glb", "collision_file": f"part_{name}_collision.glb", "triangles": part_info.get(name, {}).get("triangles"),
              **part["motion"], "note": part["note"]} for name, part in citadel_parts.PARTS.items()]
    report = {
        "name": NAME,
        "class": "carrier",
        "triangles": triangles,
        "collision_triangles": collision_triangles,
        "materials": [slot.name for slot in ship.material_slots],
        "new_slots": new_slots,
        "comment": "Ship space, metres: f forward, r right (starboard), u up. The origin is on the HANGAR DECK (deck A, u = 0), amidships, on the hull's "
                   "centreline. Deck M (flight control, port side forward) is u = %.1f, deck B (over the hangar) u = %.1f, deck C (the tower's hall) u = %.1f "
                   "and deck D (the bridge) u = %.1f. She LANDS: on six legs that fold out of wells in the keel's V flanks, with the ground at u = -gear_m "
                   "(%.1f m under the hangar deck, %.1f m under the flat of the keel). Ground vehicles come aboard on the starboard side: a ramp %.0f m wide "
                   "in three leaves folds down from a mouth in the hull's side to the ground, and a vehicle hall runs from that mouth square to the hangar "
                   "into its nave (rooms: ramp_hall; see ramp, ramp_foot, vehicle_hall). The hangar runs through her from the stern mouth (recovery) to the "
                   "bow mouth (launch); the bridge is in the tower on the centreline, so the pilot's seat is on the centreline (r = %.1f)."
                   % (DECK_M, DECK_B, DECK_C, DECK_D, GEAR, KEEL_U + GEAR, RAMP_W, SEAT_R),
        "files": {"ship": "ship.glb", "collision": "ship_collision.glb"},
        "gear_m": GEAR,
        "gear_note": "landed, the ground is %.1f m under the hangar deck (u = %.1f), %.1f m under the flat of the keel. Six legs (three pairs: gear_feet) "
                     "stand on it, each on a four-pad foot of about 12 m2; they are moving parts on the drive \"gear\" (1 down, 0 up) and fold into wells "
                     "in the keel's V flanks behind doors. Gear down, nothing of her but the gear reaches below u = %.1f; gear up, her lowest point is "
                     "the ventral gondola at about that height. The legs have no collision of their own (the game gives the gear none)."
                     % (GEAR, GROUND_U, KEEL_U + GEAR, BELLY_U),
        "length": length, "width": width, "height": height,
        "bounds": bounds,
        "bounds_note": "the hull as she flies with the ramp folded in its mouth, and the gear down (so u reaches down to the ground at -gear_m); the "
                       "lowered ramp is not in it (it reaches out to r = %.2f)" % (RAMP_TOE_R),
        "hull_box": {"middle": [round((a + b) / 2, 3) for a, b in zip(box_lo, box_hi)], "half": [round((b - a) / 2, 3) for a, b in zip(box_lo, box_hi)],
                     "note": "encloses the ship (mast, guns and nozzles included; the gear down, the ramp folded)"},
        "decks": {"A_hangar": DECK_A, "M_flight_control": DECK_M, "B_main": DECK_B, "C_tower_hall": DECK_C, "D_bridge": DECK_D},
        "seat": {"f": SEAT_F, "r": SEAT_R, "u": DECK_D},
        "seat_note": "seat is the floor point under the pilot's seat at the helm (on the centreline); the seat stands on a %.2f m plinth "
                     "and its cushion top is %.2f m above the bridge floor" % (SEAT_RISE, SEAT_RISE + 0.49),
        "pilot_eye": {"f": round(EYE[0], 3), "r": round(EYE[1], 3), "u": round(EYE[2], 3)},
        "stand_by_seat": kit.NOTES.get("stand_by_seat", {}),
        "rooms": [{"name": name, "label": LABELS[name], "box": room_box(name)} for name in ROOM_ORDER],
        "doors": [{"name": name, "at": list(door["at"]), "through": list(door["through"]), "between": list(door["rooms"]), "clear_width_m": door["width"],
                   "clear_height_m": door.get("height", DOOR_H), "note": door.get("note", "an open doorway; the leaf is modelled slid into the wall")}
                  for name, door in list(OPENINGS.items()) + list(DOORS.items())],
        "doors_note": "ramp_hall_mouth is the way in from outside (its first room is \"outside\"): the mouth at the head of the ramp. `through` is the way one "
                      "walks from the first room named to the second",
        "stairs": kit.NOTES.get("stairs"),
        "ramp_foot": {"f": RAMP_F, "r": round(RAMP_TOE_R + 0.8, 3), "u": GROUND_U},
        "ramp": {"side": "starboard", "hinge_f": RAMP_F, "hinge_r": SILL_R, "hinge_u": SILL_U, "out": [0.0, 1.0, 0.0], "width": RAMP_W,
                 "half_width": RAMP_W / 2, "run_m": round(RAMP_RUN, 3), "slope_deg": RAMP_SLOPE, "leaves": 3, "leaf_m": round(RAMP_LEAF, 3),
                 "length_m": round(RAMP_LEN, 3), "toe_r": round(RAMP_TOE_R, 3), "toe_u": GROUND_U, "down": [round(v, 5) for v in RAMP_OUT],
                 "overall_width": round(2 * citadel_landing.LEAF_HALF, 2), "kerb_height_m": RAMP_KERB_H, "stowed_top_u": round(SILL_U + RAMP_LEAF + citadel_landing.SLAB_REACH, 2),
                 "note": "modelled lowered, in three leaves of one length (parts ramp_inner, ramp_middle, ramp_outer on the drive \"ramp\": 1 lowered, 0 "
                         "folded). It runs straight out to starboard (`out`) from its hinge on the sill, down to the ground at toe_r; `width` is the clear "
                         "roadway between the kerbs. Folded, the leaves stand in the mouth as its door: the inner leaf outermost, its armour slab in the "
                         "recess in the hull's side. The leaves' own meshes are what is walked on"},
        "ramp_note": "ramp_foot is a point on the ground on the ramp's centreline, 0.8 m beyond its toe. The inner leaf swings down first (the first 45% of "
                     "the drive); the middle leaf then folds out over the top, with the outer leaf (same window) held at the ramp's own slope all the "
                     "way, so nothing ever goes below where it ends: she can lower and raise the ramp standing on the ground. Two hydraulic rams "
                     "(ramp_ram_aft, ramp_ram_fwd) reach from the mouth's frame to the inner leaf",
        "vehicle_hall": {"room": "ramp_hall", "box": room_box("ramp_hall"), "roadway_f": list(ROAD_F), "clear_width_m": RAMP_W, "clear_height_m": VHALL_U,
                         "floor": [{"r": NAVE, "u": 0.0}, {"r": VHALL_LEVEL_R, "u": 0.0}, {"r": LANDING_R, "u": SILL_U}, {"r": SILL_R, "u": SILL_U}],
                         "slope_deg": round(HALL_SLOPE, 2), "sill": {"f": RAMP_F, "r": SILL_R, "u": SILL_U}, "mouth_f": list(MOUTH_F), "mouth_head_u": MOUTH_HEAD,
                         "archway": {"f": list(ROAD_F), "r": NAVE, "u": [0.0, VHALL_U]}, "ramp_control": kit.NOTES.get("ramp_control"),
                         "note": "square to the hangar on the starboard side: from the nave's wall (r = %.0f) out through the hull's side. Its floor is "
                                 "level with the hangar deck out to r = %.1f, slopes evenly down (%.1f degrees) to r = %.1f, and is level again (u = %.1f) "
                                 "on the seat inside the sill, where the folded ramp stands. The roadway is %.0f m wide between kerbs, with a walkway down "
                                 "the forward side; the clear height is %.1f m under the beams and the light fittings (more over the slope: the ceiling is "
                                 "level). Doors: ramp_hall_aft to the starboard bays, ramp_hall_fwd to the starboard hallway"
                                 % (NAVE, VHALL_LEVEL_R, HALL_SLOPE, LANDING_R, SILL_U, RAMP_W, VHALL_U)},
        "fighter_bays": fighter_bays(),
        "deck_opening": opening,
        "deck_openings": openings,
        "deck_opening_note": "deck_opening is the BOW mouth (launch), as the Bastion's one doorway was; deck_openings lists both mouths",
        "hangar": {"clear_height_m": clear, "clear_height_under_girders_and_lintel_m": clear, "floor_u": 0.0, "fighter": "ship_shrike",
                   "carts": kit.NOTES.get("carts"), "runway": {"from": [HANGAR_F0, 0.0, 0.0], "to": [HANGAR_F1, 0.0, 0.0], "half_width_m": RUNWAY_HALF},
                   "nave": room_box("hangar"), "bay_aisles": [room_box("bay_port"), room_box("bay_stbd")],
                   "note": "a nave 20 m wide on the centreline from the stern mouth to the bow mouth with the runway down its middle; amidships a bay aisle each "
                           "side behind a colonnade holds four fighters, noses forward. Fighters come in through the stern and leave through the bow"},
        "elevators": citadel_parts.ELEVATORS,
        "parts": parts,
        "parts_note": "The ship's moving parts. They are NOT in ship.glb or ship_collision.glb: each is a mesh of its own in ship space (file) with a simple "
                      "collision mesh (collision_file), modelled where it is with its drive at 1. They move as the Wyvern's parts do: over its `window` of "
                      "its drive a part goes from stowed to as built; at drive d it is turned by its `turns` (each a pivot, an axis and degrees by the "
                      "right-hand rule, applied in order) and slid by its `slide`, all times 1 - smoothstep((d - lo) / (hi - lo)); a part with a `parent` "
                      "then moves with that part as well; a part with `aim` is a telescopic ram that turns about `from` to keep reaching its parent's `to` "
                      "and is stretched to fit (its mesh is in its own `frame`, x along it). Doors (hangar_bow, hangar_stern, the lifts' landing doors) "
                      "are modelled OPEN: drive 1 open, 0 shut. A lift's car is modelled at its LOWEST stop: its slide is the whole rise to its top stop; "
                      "to stop at a deck between, place it by the stop's car_offset_u in `elevators` instead. The ramp (drive \"ramp\": ramp_inner, "
                      "ramp_middle, ramp_outer, two rams) is modelled LOWERED and the landing gear (drive \"gear\": for each of six legs the leg, its foot "
                      "and two well doors) DOWN with its doors open: drive 1 down, 0 stowed.",
        "stations": kit.STATIONS,
        "components": kit.COMPONENTS,
        "conduits": kit.CONDUITS,
        "bunks": kit.BUNKS,
        "quarters": kit.NOTES.get("quarters"),
        "walk_graph": graph,
        "walk_graph_note": "nodes are floor points; every edge is a straight walk that was checked against ship_collision.glb (with the ramp's lowered "
                           "leaves and the ground added) with a body %.2f m in radius and %.2f m tall. The first node (ramp_foot) is on the ground at the "
                           "ramp's foot: the graph climbs the ramp (nodes ramp_...), runs down the vehicle hall (ramp_hall_...) and through the archway into "
                           "the hangar. No edge uses a lift: the landings are spurs" % (BODY, TALL),
        "turrets": turrets,
        "guns": citadel_hull.GUNS,
        "gear_feet": citadel_hull.GEAR_FEET,
        "engine_nozzles": kit.NOZZLES,
        "engine_nozzles_note": "rectangular nozzles: radius is that of a circle of the same area; half_width and half_height give the mouth itself",
        "lights": kit.LIGHTS,
        "wear_layer": {"name": "Wear", "exported_as": "COLOR_0", "red": "exposed edges", "green": "crevices and underside grime", **wear},
        "uv": "box projection, 1 UV unit = 1 metre",
        "displays": [describe_display(display) for display in kit.DISPLAYS],
        "displays_note": "The three flight displays on the helm's binnacle, each one flat rectangle with its own material slot. centre, normal (out "
                         "of the screen, toward the reader) and up (toward the picture's top) are in ship space [f, r, u]; the picture's right is "
                         "normal x up taken in Unreal's axes (x = f, y = r, z = u). On these faces alone the UV map is not the box projection: it "
                         "runs 0 to 1 across the rectangle, and in the glb (0, 0) is the top-left corner as the pilot sees it and (1, 1) the "
                         "bottom-right. in_game_picture gives the corners in a %g degree wide 16:9 picture looking straight ahead from pilot_eye." % kit.GAME_FOV,
        "display_specs": kit.NOTES.get("display_specs"),
        "windscreen": kit.NOTES.get("windscreen"),
        "checks": checks,
    }
    return report
