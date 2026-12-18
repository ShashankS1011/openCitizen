"""Walks the finished Bastion and writes report.json.

* The walk graph: waypoints on the floor through every room and door, up the gangway from the
  ground and up both stairs, with a spur to every station, component, junction box, berth and
  fighter bay. Every edge is walked as a person-sized capsule against the collision model and
  against the visible mesh: there must be floor all the way, no step more than a stair, room for
  the body and for the head. (walk, check_graph, check_standing_room, check_view and check_glass
  are the Halcyon's, copied from halcyon_checks.py.)
* The hangar: every bay's clear box (the Shrike's bounds with 1.2 m all round and 1.5 m over it)
  and every launch path's swept box are tested against the visible mesh and the collision model.
* View from the pilot's eye, headroom, glass, enclosure (no ray from inside reaches the sky
  except through glass, the plugged hangar doorway or the plugged gangway door), door widths,
  standing room at every machine, and the size and triangle limits.
"""

import json
import math
import random

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import carrier_kit as kit
from carrier_kit import Probe, describe_display, eye_ray, spread, rounded, point_dict, to_blender
from carrier_plan import *                                       # noqa: F401,F403
import carrier_hull
from carrier_rooms import bay_box, stair_hole

BODY, TALL = 0.30, 1.80
RING = [Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0)) for a in range(0, 360, 30)]
A, B, C = DECK_A, DECK_B, DECK_C
GANG_MID = (GANG_R[0] + GANG_R[1]) / 2
FOOT = (GANG_FOOT_F - 0.45, GANG_MID, -GEAR)

# The spine of the walk graph: (name, point) and the pairs joined by a straight walk.
HUBS = [
    ("ground", (GANG_FOOT_F - 2.2, GANG_MID, -GEAR)), ("gangway_foot", FOOT), ("gangway_head", (GANG_PLAT[0][0] + 0.45, GANG_MID, A)),
    ("gangway_platform", (GANG_F, GANG_MID, A)), ("door_gangway", (GANG_F, -12.15, A)), ("lobby_port", (GANG_F, -10.7, A)),
    ("lobby_mid", (3.0, -8.0, A)), ("lobby_hangar_door", (4.0, -5.7, A)), ("door_lobby", (4.0, -4.65, A)), ("lobby_fwd", (7.6, -8.4, A)),
    ("lobby_armoury_door", (8.7, -6.5, A)), ("door_armoury", (9.65, -6.5, A)), ("armoury_aft", (10.4, -6.6, A)), ("armoury_gate", (12.2, -7.65, A)),
    ("armoury_cage", (14.3, -7.65, A)), ("armoury_racks", (15.6, -9.2, A)),
    ("stair1_foot", (S1["foot_f"] + 0.6, (S1["r0"] + S1["r1"]) / 2, A)), ("stair1_head", (S1["head_f"] - 0.45, (S1["r0"] + S1["r1"]) / 2, B)),
    ("gallery_aft", (0.5, -9.55, B)), ("stair2_foot", (S2["foot_f"] - 0.55, (S2["r0"] + S2["r1"]) / 2, B)),
    ("stair2_head", (S2["head_f"] + 0.62, (S2["r0"] + S2["r1"]) / 2, C)),
    ("gallery_mid", (4.4, -6.7, B)), ("gallery_fwd", (8.6, -6.6, B)), ("gallery_nook", (8.5, -10.9, B)), ("gallery_aft_door", (-0.7, -6.6, B)),
    ("door_quarters", (9.65, -6.5, B)), ("quarters_aft", (10.5, -6.1, B)), ("quarters_starboard", (15.2, -6.0, B)), ("quarters_fwd", (16.0, -8.0, B)),
    ("quarters_port_aft", (10.9, -9.75, B)), ("quarters_port_fwd", (15.9, -9.75, B)),
    ("door_flight_control", (-1.65, -6.5, B)), ("flight_control_fwd", (-2.7, -7.5, B)), ("flight_control_mid", (-7.2, -7.55, B)),
    ("flight_control_aft", (-13.2, -7.7, B)), ("flight_control_port", (-13.2, -10.2, B)), ("flight_control_racks", (-16.5, -8.4, B)),
    ("island_landing", (8.35, -7.0, C)), ("island_hall_aft", (1.7, -7.4, C)), ("door_bridge", (9.25, -7.0, C)), ("bridge_aft", (10.1, -7.0, C)),
    ("bridge_mid", (12.55, SEAT_R, C)), ("bridge_fwd", (SEAT_F - 0.90, SEAT_R, C)),
    ("hangar_lobby", (4.0, -3.5, A)), ("hangar_stores", (-5.35, -3.5, A)), ("door_cart_bay", (-5.35, -4.65, A)), ("cart_bay", (-5.35, -5.9, A)),
    ("cart_bay_aisle", (-2.5, -6.2, A)), ("cart_bay_back", (-2.85, -8.6, A)),
    ("hangar_ready", (-13.5, -3.5, A)), ("door_ready_room", (-13.5, -4.65, A)), ("ready_room_door", (-13.3, -5.7, A)), ("ready_room_mid", (-12.9, -8.3, A)),
    ("hangar_aft", (-16.9, -2.5, A)), ("door_engineering", (-18.35, -2.5, A)), ("engineering_door", (-19.25, -2.5, A)),
    ("hangar_fwd", (15.5, -3.5, A)),
    ("engineering_fwd", (-19.5, -0.9, A)), ("engineering_fwd_port", (-19.95, -4.6, A)), ("engineering_port", (-22.3, -6.4, A)),
    ("engineering_aft_port", (-24.85, -5.9, A)), ("engineering_aft", (-24.85, 1.6, A)), ("engineering_aft_starboard", (-24.85, 6.2, A)),
    ("engineering_starboard", (-22.3, 6.4, A)), ("engineering_fwd_starboard", (-19.95, 4.6, A)),
] + [(f"hangar_bay_{k}", (f, -3.5, A)) for k, f in enumerate(BAY_F, 1)] + [(f"bay_{k}", (f + 1.62, BAY_R + 0.62, A)) for k, f in enumerate(BAY_F, 1)] \
  + [(f"deck_edge_{k}", (f + 1.62, HANGAR_R1 - 1.2, A)) for k, f in enumerate(BAY_F, 1)]
SPINE = [
    ("ground", "gangway_foot"), ("gangway_foot", "gangway_head"), ("gangway_head", "gangway_platform"), ("gangway_platform", "door_gangway"),
    ("door_gangway", "lobby_port"), ("lobby_port", "lobby_mid"), ("lobby_mid", "lobby_hangar_door"), ("lobby_hangar_door", "door_lobby"),
    ("door_lobby", "hangar_lobby"), ("lobby_mid", "lobby_fwd"), ("lobby_fwd", "lobby_armoury_door"), ("lobby_armoury_door", "door_armoury"),
    ("door_armoury", "armoury_aft"), ("armoury_aft", "armoury_gate"), ("armoury_gate", "armoury_cage"), ("armoury_cage", "armoury_racks"),
    ("lobby_fwd", "stair1_foot"), ("stair1_foot", "stair1_head"), ("stair1_head", "gallery_aft"), ("gallery_aft", "stair2_foot"),
    ("stair2_foot", "stair2_head"), ("stair2_head", "island_landing"), ("island_landing", "island_hall_aft"), ("island_landing", "door_bridge"),
    ("door_bridge", "bridge_aft"), ("bridge_aft", "bridge_mid"), ("bridge_mid", "bridge_fwd"),
    ("gallery_aft", "gallery_aft_door"), ("gallery_aft_door", "gallery_mid"), ("gallery_mid", "gallery_fwd"), ("gallery_fwd", "gallery_nook"),
    ("gallery_fwd", "door_quarters"), ("door_quarters", "quarters_aft"), ("quarters_aft", "quarters_starboard"), ("quarters_starboard", "quarters_fwd"),
    ("quarters_aft", "quarters_port_aft"), ("quarters_port_aft", "quarters_port_fwd"), ("quarters_port_fwd", "quarters_fwd"),
    ("gallery_aft_door", "door_flight_control"), ("door_flight_control", "flight_control_fwd"), ("flight_control_fwd", "flight_control_mid"),
    ("flight_control_mid", "flight_control_aft"), ("flight_control_aft", "flight_control_port"), ("flight_control_aft", "flight_control_racks"),
    ("hangar_lobby", "hangar_bay_2"), ("hangar_bay_2", "hangar_stores"), ("hangar_stores", "door_cart_bay"), ("door_cart_bay", "cart_bay"),
    ("cart_bay", "cart_bay_aisle"), ("cart_bay_aisle", "cart_bay_back"),
    ("hangar_stores", "hangar_bay_1"), ("hangar_bay_1", "hangar_ready"), ("hangar_ready", "door_ready_room"), ("door_ready_room", "ready_room_door"),
    ("ready_room_door", "ready_room_mid"), ("hangar_ready", "hangar_aft"), ("hangar_aft", "door_engineering"), ("door_engineering", "engineering_door"),
    ("hangar_lobby", "hangar_bay_3"), ("hangar_bay_3", "hangar_fwd"),
    ("engineering_door", "engineering_fwd"), ("engineering_door", "engineering_fwd_port"), ("engineering_fwd_port", "engineering_port"),
    ("engineering_port", "engineering_aft_port"), ("engineering_aft_port", "engineering_aft"), ("engineering_aft", "engineering_aft_starboard"),
    ("engineering_aft_starboard", "engineering_starboard"), ("engineering_starboard", "engineering_fwd_starboard"), ("engineering_fwd_starboard", "engineering_fwd"),
] + [(f"hangar_bay_{k}", f"bay_{k}") for k in (1, 2, 3)] + [(f"bay_{k}", f"deck_edge_{k}") for k in (1, 2, 3)]


def ground_plug():
    return [(-90.0, -60.0, -GEAR), (90.0, -60.0, -GEAR), (90.0, 60.0, -GEAR), (-90.0, 60.0, -GEAR)]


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


def build_graph(collision_probe):
    """The spine, and a spur from every point of interest to the nearest waypoint it can be
    walked to in a straight line (tried against the collision model)."""
    nodes = [{"name": name, "at": rounded(point)} for name, point in HUBS]
    index = {node["name"]: i for i, node in enumerate(nodes)}
    edges = [[index[a], index[b]] for a, b in SPINE]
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
    unreached = []
    for name, point in spots:
        p = Vector(point)
        near = sorted(range(len(HUBS)), key=lambda i: (Vector(HUBS[i][1]) - p).length)
        chosen = None
        for i in near[:10]:
            hub = Vector(HUBS[i][1])
            if abs(hub[2] - p[2]) > 0.5 or (hub - p).length > 8.0:
                continue
            if (hub - p).length < 0.05 or walk(collision_probe, hub, p)["ok"]:
                chosen = i
                break
        nodes.append({"name": name, "at": rounded(point)})
        if chosen is None:
            unreached.append(name)
        else:
            edges.append([chosen, len(nodes) - 1])
    return {"nodes": nodes, "edges": edges}, unreached


def check_widths(probe):
    """Clear width and height of every doorway, measured across it at several heights."""
    doors = {}
    for name, door in DOORS.items():
        at, through = Vector(door["at"]), Vector(door["through"])
        across = Vector((-through[1], through[0], 0.0))
        width, height = 99.0, 99.0
        for h in (0.15, 0.6, 1.1, 1.6, 2.0):
            left, _ = probe.cast(at + Vector((0, 0, h)), across, 8.0)
            right, _ = probe.cast(at + Vector((0, 0, h)), -across, 8.0)
            width = min(width, (left or 8.0) + (right or 8.0))
        for along in (-0.12, 0.0, 0.12):
            for side in (-0.4, 0.0, 0.4):
                up, _ = probe.cast(at + through * along + across * side + Vector((0, 0, 0.3)), (0, 0, 1), 5.0)
                height = min(height, (up or 5.0) + 0.3)
        doors[name] = {"clear_width_m": round(width, 2), "clear_height_m": round(height, 2)}
    return {"doors": doors}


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


def plugs():
    """The hangar doorway and the gangway door, stopped up for the enclosure check."""
    r = FRAME_R1 + 0.2
    door = DOORS["gangway"]
    f0, f1 = door["at"][0] - 0.9, door["at"][0] + 0.9
    return [[(-HANGAR_F - 0.6, r, -0.5), (HANGAR_F + 0.6, r, -0.5), (HANGAR_F + 0.6, r, ROOF_U - 0.3), (-HANGAR_F - 0.6, r, ROOF_U - 0.3)],
            [(f0, -HALF - 0.02, -0.3), (f1, -HALF - 0.02, -0.3), (f1, -HALF - 0.02, 2.6), (f0, -HALF - 0.02, 2.6)]]


def check_enclosed(ship):
    """Stops up the hangar doorway and the gangway door, then casts rays every way from inside
    every room. A ray that reaches open sky without passing through glass has found a hole."""
    probe = Probe(ship, plugs=plugs())
    rng = random.Random(5)
    origins = {}
    for name in ROOM_ORDER:
        (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
        origins[name] = [(f0 + (f1 - f0) * a, r0 + (r1 - r0) * b, u0 + (u1 - u0) * c) for a, b, c in ((0.5, 0.45, 0.55), (0.12, 0.2, 0.25), (0.9, 0.82, 0.8))]
    origins["stairs"] = [(S1["foot_f"] - 2.0, (S1["r0"] + S1["r1"]) / 2, 2.6), (S2["foot_f"] + 4.0, (S2["r0"] + S2["r1"]) / 2, 7.2)]
    result, total, holes, examples = {}, 0, 0, []
    for room, points in origins.items():
        escaped = 0
        for origin in points:
            for _ in range(3000):
                d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
                end, through = probe.see(origin, d)
                total += 1
                if end == "sky" and not through:
                    escaped += 1
                    if len(examples) < 8:
                        examples.append({"room": room, "from": rounded(origin), "direction": rounded(d)})
        result[room] = escaped
        holes += escaped
    return {"rays_cast": total, "rays_escaping_through_hull": holes, "by_room": result, "examples": examples,
            "note": "the hangar doorway and the gangway door are plugged for this check; glass counts as hull"}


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


def launch_path(f):
    """Deck-level points from a bay out through the doorway and 60 m beyond its outer face."""
    return [[f, BAY_R, 0.0], [f, HANGAR_R1, 0.0], [f, OPEN_R, 0.0], [f, APRON_R, 0.0], [f, FRAME_R1 + 60.0, 0.0]]


def fighter_bays():
    bays = []
    for k, f in enumerate(BAY_F, 1):
        a0, a1, b0, b1 = bay_box(f)
        bays.append({"name": f"bay_{k}", "point": [f, BAY_R, 0.0], "at": [f, BAY_R, 0.0], "nose": [0.0, 1.0, 0.0],
                     "fighter_origin": [f, BAY_R, FIGHTER["gear"]],
                     "clear_box": {"f": [round(a0, 2), round(a1, 2)], "r": [round(b0, 2), round(b1, 2)], "u": [0.0, round(FIGHTER["u"][1] + FIGHTER["gear"] + BAY_OVER, 2)]},
                     "boarding": [round(f + 1.62, 2), round(BAY_R + 0.62, 2), 0.0],
                     "launch_path": launch_path(f), "path": launch_path(f),
                     "note": "the Shrike stands with its origin on fighter_origin (%.2f m above the deck point), nose along `nose` (to starboard); "
                             "its ladder is on its left, which is the ship's forward side: `boarding` is the deck point at its foot" % FIGHTER["gear"]})
    return bays


def check_fighters(ship, collision):
    """Is each bay's clear box empty, and each launch path's swept box (the fighter's span and
    height with 0.6 m to spare each side and 1.0 m over it, from the bay out through the doorway)?"""
    trees = {"visible_mesh": tree_of(ship), "collision_model": tree_of(collision)}
    top = FIGHTER["u"][1] + FIGHTER["gear"]
    result = {"bay_clear_m": {"all_round": BAY_CLEAR, "overhead": BAY_OVER}, "bays": {}, "launch_paths": {}}
    for k, f in enumerate(BAY_F, 1):
        a0, a1, b0, b1 = bay_box(f)
        bay = box_tree((a0, b0, 0.03), (a1, b1, top + BAY_OVER))
        swept = box_tree((f + FIGHTER["r"][0] - 0.6, BAY_R + FIGHTER["f"][0], 0.03), (f + FIGHTER["r"][1] + 0.6, FRAME_R1 + 60.0, top + 1.0))
        result["bays"][f"bay_{k}"] = {name: len(bay.overlap(tree)) for name, tree in trees.items()}
        result["launch_paths"][f"bay_{k}"] = {name: len(swept.overlap(tree)) for name, tree in trees.items()}
    probe = Probe(ship)
    heights = []
    for f in BAY_F:
        for r in (BAY_R - 6.0, BAY_R, BAY_R + 5.0, HANGAR_R1 + 0.5):
            up, _ = probe.cast((f, r, 0.3), (0, 0, 1), 20.0)
            heights.append((up or 20.0) + 0.3)
    result["least_clear_height_over_bays_and_doorway_m"] = round(min(heights), 2)
    result["note"] = "numbers are triangles of the ship that intrude into each box: all must be 0"
    result["ok"] = all(v == 0 for group in ("bays", "launch_paths") for entry in result[group].values() for v in entry.values()) and min(heights) >= 5.6
    return result


def make_report(ship, collision, triangles, collision_triangles, wear, run_checks=True):
    corners = [Vector(c) for c in ship.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    bounds = {"f": [round(-hi[1], 2), round(-lo[1], 2)], "r": [round(-hi[0], 2), round(-lo[0], 2)], "u": [round(lo[2], 2), round(hi[2], 2)]}
    box_lo, box_hi = [bounds["f"][0], bounds["r"][0], -GEAR + 0.3], [bounds["f"][1], bounds["r"][1], bounds["u"][1]]
    length, width, height = round(hi[1] - lo[1], 2), round(hi[0] - lo[0], 2), round(hi[2] - lo[2], 2)
    ground = ground_plug()
    collision_probe = Probe(collision, plugs=[ground])
    graph, unreached = build_graph(collision_probe)
    checks = {"walk_graph_unreached": unreached}
    limits = {"length_m": [length, [56.0, 64.0]], "beam_m": [width, 44.0], "height_on_gear_m": [height, 20.0], "triangles": [triangles, 600000],
              "collision_triangles": [collision_triangles, 8000]}
    limits["ok"] = 56.0 <= length <= 64.0 and width <= 44.0 and height <= 20.0 and triangles <= 600000 and collision_triangles <= 8000
    checks["limits_check"] = limits
    print("CHECK limits " + json.dumps(limits) + " unreached " + json.dumps(unreached))
    if run_checks:
        visible = Probe(ship, plugs=[ground])
        checks["walk_graph_on_collision"] = check_graph(collision_probe, graph)
        checks["walk_graph_on_visible_mesh"] = check_graph(visible, graph)
        checks["widths_on_visible_mesh"] = check_widths(visible)
        checks["widths_on_collision"] = check_widths(collision_probe)
        checks["standing_room_at_components"] = check_standing_room(visible)
        checks["fighter_check"] = check_fighters(ship, collision)
        checks["view_check"] = check_view(Probe(ship), Probe(ship, without_group="dash"))
        checks["headroom_check"] = check_headroom(Probe(ship))
        checks["glass_check"] = check_glass(ship)
        checks["enclosure_check"] = check_enclosed(ship)
        for name in ("walk_graph_on_collision", "walk_graph_on_visible_mesh", "widths_on_visible_mesh", "widths_on_collision", "standing_room_at_components",
                     "fighter_check", "headroom_check", "glass_check", "enclosure_check"):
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
            "glass_panes_closed": checks["glass_check"]["panes_not_closed"] == 0 and checks["glass_check"]["panes_inside_out"] == 0,
            "displays_in_plain_sight": all(v >= 0.99 for v in checks["view_check"]["binnacle"]["share_of_each_display_in_plain_sight"].values()),
            "binnacle_hides_no_sky": checks["view_check"]["binnacle"]["of_those_hidden_by_binnacle"] == 0,
            "size_and_triangle_limits": limits["ok"],
        }, **checks}
        print("CHECK summary " + json.dumps(checks["summary"]))
    turrets = []
    for mount, station in ((TURRET_DORSAL, "gunner_a"), (TURRET_VENTRAL, "gunner_b")):
        turrets.append({"name": mount["name"], "mount": [mount["f"], mount["r"], mount["u"]], "up": list(mount["up"]), "forward": [1.0, 0.0, 0.0],
                        "ring_radius_m": 1.32, "gunner_station": station,
                        "note": "a fixed mounting ring; the game's turret model (the Halcyon's turret_base.glb fits: its foot is 1.26 m in radius) "
                                "goes on mount with its U along up and its F along forward"})
    surfaces = kit.SURFACES
    new_slots = [{"name": name, "base_color": list(surfaces[name][1]), "metallic": surfaces[name][2], "roughness": surfaces[name][3],
                  "glow_nits": list(surfaces[name][4]) if surfaces[name][4] else None, "paint": surfaces[name][5],
                  "note": {"deck_plate": "the hangar deck and the apron (the station's slot of this name)", "pad_paint": "painted deck markings (the station's slot)",
                           "field_glow": "the glowing rim of the atmosphere field round the hangar doorway (the station's slot)"}[name]}
                 for name in kit.NEW_SLOTS if name in [slot.name for slot in ship.material_slots]]
    opening = dict(kit.NOTES.get("deck_opening", {}))
    opening.update({"at": opening.get("centre"), "out": opening.get("normal")})
    report = {
        "name": NAME,
        "class": "carrier",
        "triangles": triangles,
        "collision_triangles": collision_triangles,
        "materials": [slot.name for slot in ship.material_slots],
        "new_slots": new_slots,
        "comment": "Ship space, metres: f forward, r right (starboard), u up. The origin is on the HANGAR DECK (deck A, u = 0), amidships, on the hull's "
                   "centreline. Deck B (flight control, gallery, quarters) is u = %.1f and the island's deck (bridge) u = %.1f. Landed, the feet stand "
                   "on u = -gear_m. The hangar fills the starboard side and opens to starboard; the bridge is in the island on the port side, so the "
                   "pilot's seat is NOT on the centreline (r = %.3f)." % (DECK_B, DECK_C, SEAT_R),
        "files": {"ship": "ship.glb", "collision": "ship_collision.glb"},
        "gear_m": GEAR,
        "length": length, "width": width, "height": height,
        "bounds": bounds,
        "hull_box": {"middle": [round((a + b) / 2, 3) for a, b in zip(box_lo, box_hi)], "half": [round((b - a) / 2, 3) for a, b in zip(box_lo, box_hi)],
                     "note": "encloses the ship (gangway, apron nets, mast and guns included) without the lowest 0.3 m of its gear"},
        "decks": {"A_hangar": DECK_A, "B_gallery": DECK_B, "C_island": DECK_C},
        "seat": {"f": SEAT_F, "r": SEAT_R, "u": DECK_C},
        "seat_note": "seat is the floor point under the pilot's seat (on the bridge's own centreline, r = %.3f); the seat stands on a %.2f m plinth "
                     "and its cushion top is %.2f m above the bridge floor" % (SEAT_R, SEAT_RISE, SEAT_RISE + 0.49),
        "pilot_eye": {"f": round(EYE[0], 3), "r": round(EYE[1], 3), "u": round(EYE[2], 3)},
        "stand_by_seat": kit.NOTES.get("stand_by_seat", {}),
        "rooms": [{"name": name, "label": LABELS[name], "box": room_box(name)} for name in ROOM_ORDER],
        "doors": [{"name": name, "at": list(door["at"]), "through": list(door["through"]), "between": list(door["rooms"]), "clear_width_m": door["width"],
                   "clear_height_m": door.get("height", DOOR_H), "note": "an open doorway; the leaf is modelled slid into the wall"} for name, door in DOORS.items()],
        "stairs": kit.NOTES.get("stairs"),
        "ramp_foot": {"f": round(FOOT[0], 3), "r": round(FOOT[1], 3), "u": -GEAR},
        "ramp": kit.NOTES.get("ramp"),
        "fighter_bays": fighter_bays(),
        "deck_opening": opening,
        "hangar": {"clear_height_m": CRANE_U, "clear_height_under_girders_and_lintel_m": HANGAR_CLEAR, "floor_u": 0.0, "fighter": "ship_shrike", "carts": kit.NOTES.get("carts"),
                   "note": "three bays abreast along the ship's length, noses to starboard; each fighter flies straight out through the one doorway"},
        "stations": kit.STATIONS,
        "components": kit.COMPONENTS,
        "conduits": kit.CONDUITS,
        "bunks": kit.BUNKS,
        "quarters": kit.NOTES.get("quarters"),
        "walk_graph": graph,
        "walk_graph_note": "nodes are floor points; every edge is a straight walk that was checked against ship_collision.glb with a body "
                           "%.2f m in radius and %.2f m tall" % (BODY, TALL),
        "turrets": turrets,
        "guns": carrier_hull.GUNS,
        "gear_feet": carrier_hull.GEAR_FEET,
        "engine_nozzles": kit.NOZZLES,
        "lights": kit.LIGHTS,
        "wear_layer": {"name": "Wear", "exported_as": "COLOR_0", "red": "exposed edges", "green": "crevices and underside grime", **wear},
        "uv": "box projection, 1 UV unit = 1 metre",
        "displays": [describe_display(display) for display in kit.DISPLAYS],
        "displays_note": "The three flight displays on the pilot's binnacle, each one flat rectangle with its own material slot. centre, normal (out "
                         "of the screen, toward the reader) and up (toward the picture's top) are in ship space [f, r, u]; the picture's right is "
                         "normal x up taken in Unreal's axes (x = f, y = r, z = u). On these faces alone the UV map is not the box projection: it "
                         "runs 0 to 1 across the rectangle, and in the glb (0, 0) is the top-left corner as the pilot sees it and (1, 1) the "
                         "bottom-right. in_game_picture gives the corners in a %g degree wide 16:9 picture looking straight ahead from pilot_eye." % kit.GAME_FOV,
        "display_specs": kit.NOTES.get("display_specs"),
        "checks": checks,
    }
    return report
