"""Walks the finished Halcyon and writes report.json.

* The walk graph: waypoints on the floor through every room and door, up the ramp from the ground
  and up the stairs, with a spur to every station, component, junction box and bunk. Every edge is
  walked as a person-sized capsule against the collision model and against the visible mesh:
  there must be floor all the way, no step more than a stair, room for the body and for the head.
* View from the pilot's eye, headroom, glass, enclosure (no ray from inside reaches the sky
  except through glass or the plugged ramp well), door and aisle widths, standing room at every
  machine, and whether each room's lining fits inside the hull.
"""

import json
import math
import random

from mathutils import Vector

import halcyon_kit as kit
from halcyon_kit import Probe, describe_display, eye_ray, spread
from halcyon_plan import *                                       # noqa: F401,F403
import halcyon_hull
import halcyon_outside
import halcyon_turret
from halcyon_rooms import sweep_u, LABELS
from halcyon_props import rounded, point_dict

BODY, TALL = 0.30, 1.80
L = DECK_LOWER
RING = [Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0)) for a in range(0, 360, 30)]
FOOT = RAMP_HINGE_F - RAMP_RUN

# The spine of the walk graph: (name, point) and the pairs joined by a straight walk.
HUBS = [
    ("ground", (FOOT - 2.0, 0.0, -GEAR)), ("ramp_foot", (FOOT + 0.3, 0.0, -GEAR + 0.1)), ("ramp_head", (RAMP_HINGE_F + 0.5, 0.0, L)),
    ("cargo_aft", (-9.9, -0.1, L)), ("cargo_mid", (-7.4, -0.1, L)), ("cargo_fwd", (-2.6, 0.0, L)),
    ("stair_foot", (STAIR_F0 - 0.5, (STAIR_R0 + STAIR_R1) / 2, L)), ("stair_head", (STAIR_F1 + 0.6, (STAIR_R0 + STAIR_R1) / 2, 0.0)),
    ("door_gunnery", (DOORS["gunnery"]["f"], 0.0, L)), ("gunnery_mid", (0.6, 0.0, L)),
    ("hall_fwd", (-0.9, -0.1, 0.0)), ("hall_mid", (-4.5, -0.1, 0.0)), ("hall_aft", (-8.0, 0.0, 0.0)),
    ("door_quarters", (DOORS["quarters"]["f"], 0.0, 0.0)), ("quarters_aft", (2.2, 0.0, 0.0)), ("quarters_mid", (4.8, -0.3, 0.0)), ("quarters_fwd", (7.5, 0.0, 0.0)),
    ("door_avionics", (DOORS["avionics"]["f"], 0.0, 0.0)), ("avionics_mid", (10.65, 0.0, 0.0)),
    ("door_bridge", (DOORS["bridge"]["f"], 0.0, 0.0)), ("bridge_aft", (13.7, 0.0, 0.0)), ("bridge_mid", (15.15, 0.0, 0.0)), ("bridge_fwd", (16.6, 0.0, 0.0)),
    ("door_engineering", (DOORS["engineering"]["f"], 0.0, 0.0)), ("engineering_door", (-9.95, 0.0, 0.0)),
    ("engineering_fwd_port", (-10.75, -3.3, 0.0)), ("engineering_fwd_starboard", (-10.75, 3.3, 0.0)),
    ("engineering_aft_port", (-14.72, -3.4, 0.0)), ("engineering_aft_starboard", (-14.72, 3.4, 0.0)), ("engineering_aft", (-14.88, 0.0, 0.0)),
    ("engineering_port", (-12.7, -3.6, 0.0)), ("engineering_starboard", (-12.7, 3.6, 0.0)),
]
SPINE = [
    ("ground", "ramp_foot"), ("ramp_foot", "ramp_head"), ("ramp_head", "cargo_aft"), ("cargo_aft", "cargo_mid"), ("cargo_mid", "cargo_fwd"),
    ("cargo_mid", "stair_foot"), ("stair_foot", "stair_head"), ("stair_head", "hall_fwd"), ("cargo_fwd", "door_gunnery"), ("door_gunnery", "gunnery_mid"),
    ("hall_fwd", "hall_mid"), ("hall_mid", "hall_aft"), ("hall_fwd", "door_quarters"), ("door_quarters", "quarters_aft"), ("quarters_aft", "quarters_mid"),
    ("quarters_mid", "quarters_fwd"), ("quarters_fwd", "door_avionics"), ("door_avionics", "avionics_mid"), ("avionics_mid", "door_bridge"),
    ("door_bridge", "bridge_aft"), ("bridge_aft", "bridge_mid"), ("bridge_mid", "bridge_fwd"),
    ("hall_aft", "door_engineering"), ("door_engineering", "engineering_door"),
    ("engineering_door", "engineering_fwd_port"), ("engineering_door", "engineering_fwd_starboard"),
    ("engineering_fwd_port", "engineering_port"), ("engineering_port", "engineering_aft_port"),
    ("engineering_fwd_starboard", "engineering_starboard"), ("engineering_starboard", "engineering_aft_starboard"),
    ("engineering_aft_port", "engineering_aft"), ("engineering_aft_starboard", "engineering_aft"),
]


def ground_plug():
    return [(-80.0, -40.0, -GEAR), (80.0, -40.0, -GEAR), (80.0, 40.0, -GEAR), (-80.0, 40.0, -GEAR)]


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
            spots.append(("bunks_" + bunk["name"].rsplit("_", 1)[0].split("_", 1)[1], (s["f"], s["r"], s["u"])))
    unreached = []
    for name, point in spots:
        p = Vector(point)
        near = sorted(range(len(HUBS)), key=lambda i: (Vector(HUBS[i][1]) - p).length)
        chosen = None
        for i in near[:8]:
            hub = Vector(HUBS[i][1])
            if abs(hub[2] - p[2]) > 0.5 or (hub - p).length > 7.0:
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


def check_widths(probe):
    """Clear widths: every doorway (and its height), and the aisle through each room along the spine."""
    doors = {}
    for name, door in DOORS.items():
        width, height = 99.0, 99.0
        for h in (0.15, 0.6, 1.1, 1.6, 2.0):
            left, _ = probe.cast((door["f"], door["r"], door["u"] + h), (0, -1, 0), 5.0)
            right, _ = probe.cast((door["f"], door["r"], door["u"] + h), (0, 1, 0), 5.0)
            width = min(width, (left or 5.0) + (right or 5.0))
        for df in (-0.12, 0.0, 0.12):
            for dr in (-0.4, 0.0, 0.4):
                up, _ = probe.cast((door["f"] + df, door["r"] + dr, door["u"] + 0.3), (0, 0, 1), 5.0)
                height = min(height, (up or 5.0) + 0.3)
        doors[name] = {"clear_width_m": round(width, 2), "clear_height_m": round(height, 2)}
    points = dict(HUBS)
    aisles = {}
    for room, a, b in (("ramp", "ramp_foot", "ramp_head"), ("cargo", "ramp_head", "cargo_fwd"), ("gunnery", (-0.8, 0.0, L), (2.4, 0.0, L)),
                       ("hall", "hall_fwd", "hall_aft"), ("quarters", "quarters_aft", "quarters_fwd"), ("avionics", (9.0, 0.0, 0.0), (12.3, 0.0, 0.0)),
                       ("bridge", "bridge_aft", "bridge_fwd"), ("engineering_entry", (-9.6, 0.0, 0.0), (-10.5, 0.0, 0.0)), ("stairs", "stair_foot", "stair_head")):
        pa, pb = Vector(points.get(a, a)), Vector(points.get(b, b))
        along = Vector((pb[0] - pa[0], pb[1] - pa[1], 0.0)).normalized()
        side = Vector((-along[1], along[0], 0.0))
        width = 99.0
        u = pa[2]
        steps = max(1, int((pb - pa).length / 0.15))
        for i in range(steps + 1):
            p = pa.lerp(pb, i / steps)
            floor = probe.floor(p[0], p[1], u, above=0.5, below=0.75)
            u = floor if floor is not None else u
            for h in (0.5, 1.0, 1.5):
                left, _ = probe.cast((p[0], p[1], u + h), side, 9.0)
                right, _ = probe.cast((p[0], p[1], u + h), -side, 9.0)
                width = min(width, (left or 9.0) + (right or 9.0))
        aisles[room] = round(width, 2)
    return {"doors": doors, "aisle_clear_width_m": aisles}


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


def check_headroom(probe):
    """Clear height over the seated pilot's head, and whether a standing person fits at the spot
    behind the pilot's seat, and the least ceiling height over each room's floor."""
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
            ceiling, _ = probe.cast((stand["f"] + df, stand["r"] + dr, 1.60), (0, 0, 1), 6.0)
            if ceiling is not None:
                margin = min(margin, 1.60 + ceiling - top)
    return {"above_pilot_eye_m": round(above_eye, 2) if above_eye is not None else "open sky", "standing_capsule_margin_m": round(margin, 2)}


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


def check_enclosed(ship):
    """Stops up the ramp well, then casts rays every way from inside every room. A ray that
    reaches open sky without passing through glass has found a hole in the hull."""
    w = 2.9
    plug = [(RAMP_HINGE_F + 0.3, -w, sweep_u(RAMP_HINGE_F + 0.3) + 0.05), (RAMP_HINGE_F + 0.3, w, sweep_u(RAMP_HINGE_F + 0.3) + 0.05),
            (RAMP_WELL_END - 0.3, w, sweep_u(RAMP_WELL_END - 0.3) + 0.05), (RAMP_WELL_END - 0.3, -w, sweep_u(RAMP_WELL_END - 0.3) + 0.05)]
    probe = Probe(ship, plugs=[plug])
    rng = random.Random(5)
    origins = {"bridge": [(15.0, 0.3, 1.5), (18.0, 0.0, 1.3), (19.2, 0.9, 0.5)], "avionics": [(10.6, 0.1, 1.2)], "quarters": [(4.8, 0.0, 1.3), (2.0, -1.5, 0.6)],
               "hall": [(-4.0, 0.2, 1.4), (-7.5, -1.0, 0.5)], "engineering": [(-11.0, 2.5, 1.2), (-14.8, -4.0, 0.6), (-10.2, -6.2, 2.2)],
               "gunnery": [(1.5, 0.5, L + 1.2)], "cargo": [(-6.0, 0.0, L + 1.3), (-10.5, 1.0, L + 0.5), (-14.0, 0.0, -1.2)], "stairs": [(-4.5, -2.0, -1.0)]}
    result, total, holes, examples = {}, 0, 0, []
    for room, points in origins.items():
        escaped = 0
        for origin in points:
            for _ in range(4000):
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
            "note": "the ramp well is plugged for this check; glass counts as hull"}


def make_report(ship, collision, shell, triangles, collision_triangles, wear, turret_info, run_checks=True):
    corners = [Vector(c) for c in ship.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    bounds = {"f": [round(-hi[1], 2), round(-lo[1], 2)], "r": [round(-hi[0], 2), round(-lo[0], 2)], "u": [round(lo[2], 2), round(hi[2], 2)]}
    box_lo, box_hi = [bounds["f"][0], bounds["r"][0], -GEAR + 0.3], [bounds["f"][1], bounds["r"][1], bounds["u"][1]]
    ground = ground_plug()
    collision_probe = Probe(collision, plugs=[ground])
    graph, unreached = build_graph(collision_probe)
    checks = {"rooms_fit_inside_hull_m": halcyon_hull.check_fit(shell), "walk_graph_unreached": unreached}
    if run_checks:
        visible = Probe(ship, plugs=[ground])
        checks["walk_graph_on_collision"] = check_graph(collision_probe, graph)
        checks["walk_graph_on_visible_mesh"] = check_graph(visible, graph)
        checks["widths_on_visible_mesh"] = check_widths(visible)
        checks["widths_on_collision"] = check_widths(collision_probe)
        checks["standing_room_at_components"] = check_standing_room(visible)
        checks["view_check"] = check_view(Probe(ship), Probe(ship, without_group="dash"))
        checks["headroom_check"] = check_headroom(Probe(ship))
        checks["glass_check"] = check_glass(ship)
        checks["enclosure_check"] = check_enclosed(ship)
        for name in ("walk_graph_on_collision", "walk_graph_on_visible_mesh", "widths_on_visible_mesh", "standing_room_at_components", "headroom_check", "glass_check", "enclosure_check"):
            print("CHECK " + name + " " + json.dumps(checks[name]))
        print("CHECK view " + json.dumps({k: v for k, v in checks["view_check"].items()}))
    print("CHECK fit " + json.dumps(checks["rooms_fit_inside_hull_m"]) + " unreached " + json.dumps(unreached))
    if run_checks:
        seen, widths = checks["walk_graph_on_visible_mesh"], checks["widths_on_visible_mesh"]
        checks = {"summary": {
            "walk_graph_clear_on_collision_model": not checks["walk_graph_on_collision"]["edges_blocked"] and not unreached,
            "walk_graph_clear_on_visible_mesh": not seen["edges_blocked"],
            "whole_graph_reached_from_the_ground": seen["nodes_reached_from_the_ground"] == seen["nodes"],
            "headroom_at_least_2_1_m": seen["least_headroom_m"] >= 2.1 and all(d["clear_height_m"] >= 2.1 for d in widths["doors"].values()),
            "doors_at_least_1_0_m_wide": all(d["clear_width_m"] >= 1.0 for d in widths["doors"].values()),
            "aisles_at_least_1_4_m_wide": all(w >= 1.4 for w in widths["aisle_clear_width_m"].values()),
            "standing_room_at_components_at_least_0_9_m": all(c["standing_depth_m"] >= 0.9 for c in checks["standing_room_at_components"].values()),
            "hull_enclosed": checks["enclosure_check"]["rays_escaping_through_hull"] == 0,
            "glass_panes_closed": checks["glass_check"]["panes_not_closed"] == 0 and checks["glass_check"]["panes_inside_out"] == 0,
            "displays_in_plain_sight": all(v >= 0.99 for v in checks["view_check"]["binnacle"]["share_of_each_display_in_plain_sight"].values()),
            "binnacle_hides_no_sky": checks["view_check"]["binnacle"]["of_those_hidden_by_binnacle"] == 0,
            "rooms_fit_inside_hull": all(v > 0.0 for v in checks["rooms_fit_inside_hull_m"].values()),
            "triangles_in_budget_380k_to_550k": 380000 <= triangles <= 550000,
            "collision_triangles_at_most_6000": collision_triangles <= 6000,
        }, **checks}
        print("CHECK summary " + json.dumps(checks["summary"]))
    stand = kit.NOTES.get("stand_by_seat", {})
    turrets = []
    for mount, station in ((TURRET_DORSAL, "gunner_dorsal"), (TURRET_VENTRAL, "gunner_ventral")):
        turrets.append({"name": mount["name"], "mount": [mount["f"], mount["r"], mount["u"]], "up": list(mount["up"]), "forward": [1.0, 0.0, 0.0],
                        "yaw_limits": list(halcyon_turret.YAW_LIMITS), "pitch_limits": list(halcyon_turret.PITCH_LIMITS), "gunner_station": station,
                        "note": "turret_base's origin goes on mount with its U along up and its F along forward (at zero yaw)"})
    report = {
        "name": NAME,
        "class": "multicrew",
        "triangles": triangles,
        "collision_triangles": collision_triangles,
        "materials": [slot.name for slot in ship.material_slots],
        "comment": "Ship space, metres: f forward, r right, u up. The origin is on the centreline on the MAIN DECK (the upper deck: bridge, "
                   "avionics passage, crew quarters, midships hall, engine room), whose floor is u = 0. The lower deck (gunnery, cargo bay) "
                   "is u = %.2f. Landed, the feet stand on u = -gear_m." % DECK_LOWER,
        "files": {"ship": "ship.glb", "collision": "ship_collision.glb", "turret_base": "turret_base.glb", "turret_guns": "turret_guns.glb"},
        "gear_m": GEAR,
        "length": round(hi[1] - lo[1], 2), "width": round(hi[0] - lo[0], 2), "height": round(hi[2] - lo[2], 2),
        "bounds": bounds,
        "hull_box": {"middle": [round((a + b) / 2, 3) for a, b in zip(box_lo, box_hi)], "half": [round((b - a) / 2, 3) for a, b in zip(box_lo, box_hi)],
                     "note": "encloses the ship (ramp included) without the lowest 0.3 m of its gear"},
        "decks": {"main": 0.0, "lower": DECK_LOWER},
        "seat": {"f": SEAT_F, "r": 0.0, "u": 0.0},
        "seat_note": "seat is the floor point under the pilot's seat (centreline); the seat stands on a %.2f m plinth and its cushion top is at u = %.2f" % (SEAT_RISE, SEAT_RISE + 0.49),
        "pilot_eye": {"f": EYE[0], "r": EYE[1], "u": EYE[2]},
        "stand_by_seat": stand,
        "rooms": [{"name": name, "label": LABELS[name], "box": room_box(name),
                   **({"note": "the inside of the head: the floor narrows forward and the ceiling is the hull's own roof"} if name == "bridge" else {})} for name in ROOM_ORDER],
        "doors": [{"name": name, "at": [door["f"], door["r"], door["u"]], "between": list(door["rooms"]), "clear_width_m": DOOR_W, "clear_height_m": DOOR_H,
                   "note": "open doorway through a bulkhead square to F; the leaf is modelled slid into the wall"} for name, door in DOORS.items()],
        "stairs": kit.NOTES.get("stairs"),
        "ramp_foot": {"f": FOOT, "r": 0.0, "u": -GEAR},
        "ramp": kit.NOTES.get("ramp"),
        "cargo_floor": kit.NOTES.get("cargo_floor"),
        "stations": kit.STATIONS,
        "components": kit.COMPONENTS,
        "conduits": kit.CONDUITS,
        "bunks": kit.BUNKS,
        "walk_graph": graph,
        "walk_graph_note": "nodes are floor points; every edge is a straight walk that was checked against ship_collision.glb with a body "
                           "%.2f m in radius and %.2f m tall" % (BODY, TALL),
        "turrets": turrets,
        "turret_model": turret_info,
        "guns": halcyon_outside.GUNS,
        "gear_feet": halcyon_outside.GEAR_FEET,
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
        "quarters": kit.NOTES.get("quarters"),
        "checks": checks,
    }
    return report

