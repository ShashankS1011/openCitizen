"""Writes the Kiln's report: the same keys and conventions as Tycho Deep's (the game reads pads, approach,
lights, npc_spots, walk_paths and player_spots from it at run time, and the importer reads materials),
with new_slots, site_radius_m, enterable and layout."""

import json
import math

from mathutils import Vector

import kiln_checks as checks
import kiln_kit as kit
import kiln_plan as plan
from kiln_kit import TOP

NAME = plan.NAME
LAYOUT = {
    "landing_field": "south of the hall, ships coming in from the south: pad_1 (44 m) to the west, centre f -52, r -30; pad_2 (30 m) to the east, centre f -45, r 34; "
                     "both of fused basalt at u = 0.06 with their north edges on f = -30. Nothing stands on a pad. Blast walls 2.4 m high stand 6 m north of the pads "
                     "(f = -24, broken where each walk passes) and between them (r = 5.5); flood masts stand 6.5 m outside the pads' corners. Nothing taller than 1 m is "
                     "nearer than 5 m to a pad's square",
    "walks": "a paved walk 5 m wide leaves the middle of each pad's north edge (pad 1: r -32.5..-27.5; pad 2: r 31.5..36.5) and runs north through the blast wall to "
             "the street (f -11..-5, r -32.5..36.5); from f -22.4 to -11.4 it is roofed by a mirrored covered way on posts (underside 3.0 m and more), which ends "
             "7.6 m short of the pad. The forecourt (f -5..0.9, r -5..5) runs from the street's middle to the airlock; the field apron (f -19..-11, r 7..21) "
             "holds cargo pods and a rover",
    "hall": "the hall block is f 5.5..18.5, r -13..13 outside, flat-roofed (roof top u 3.9), half buried in banked dust on its west, north and east sides. The one room "
            "people use is f 6..18, r -8..8 (12 m by 16 m, ceiling 3.4 m): the Crucible canteen bar along the west wall (bartender), the repair bench west of the door "
            "(mechanic), the dock desk east of the door (dock master), the assay and store counter in the north-east corner with a case of cut lumenite (trader), a mess "
            "table with two benches in the middle, a window 6.8 m wide in the north wall on to the works with a ledge to lean on, and a glazed partition in the east "
            "wall (f 9..13.2) on to the bunk room. The galley (west) and the bunk room (east) are not enterable",
    "airlock": "in the middle of the south wall: a chamber f 1.4..5.5, r -1.7..1.7 with pressure suits racked on both walls; its outer door opening is at f 0.9..1.4 "
               "and its inner one at f 5.5..6.0, both 2.5 m wide and 2.5 m high, with no leaves and no step (thresholds 4 mm)",
    "sun_shades": "the signature: a mirrored canopy 30 m by 23 m tilted 14 degrees (low edge u 7.0 over the airlock, high edge u 12.6 behind the hall) hung by stays from two "
                  "trussed masts 17 m high that stand either side of the forecourt at f -0.15, r -9 and r 9, and propped at the back; a second, 15 m by 17 m, on one mast "
                  "at f 0.9, r 23.3 over the two buried modules east of the hall (LIFE SUPPORT at r 19.5, POWER at r 27.5); a third on one mast over the tanks. Their "
                  "undersides are gold foil",
    "radiators": "a rank of five panels standing edge-on to the south at f 6..15, r -24.5..-18.5 (6.2 m high, glowing dull red), between the hall and the west road; a "
                 "second rank of four east of the smelter at f 35..43, r 37.6..43",
    "works": "north of the hall, along the works road (f 26..32, r -40..42), which the west road (r -32.5..-27.5, f -5..26) joins to the street: the drill derrick "
             "(27 m, a red beacon on top) over the shaft head at f 50, r 0 on the drill floor (f 43..57, r -8..8), its winch house to the west; the conveyor climbing "
             "east from the shaft to the ore hopper at f 50, r 30; the smelter at f 35..43, r 26..35 with its crucible mouth open to the west on to the smelter apron; "
             "the lumenite store at f 34..41, r -22..-13, its grille facing the road; the tanks at f 36.5..46, r -40..-26.5; the rover park at f 32..39.5, r 8..18; "
             "spoil heaps north of the derrick; survey marks and claim stakes round the claim at about 101 m",
}


def unit(v):
    length = math.sqrt(sum(c * c for c in v))
    return [round(c / length, 4) for c in v]


def make_report(obj, collision, triangles, collision_triangles, wear, run_checks=True):
    corners = [Vector(c) for c in obj.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    farthest = 0.0
    for vertex in obj.data.vertices:
        d = vertex.co[0] * vertex.co[0] + vertex.co[1] * vertex.co[1]
        if d > farthest:
            farthest = d
    farthest = math.sqrt(farthest)
    slots = [slot.name for slot in obj.material_slots]
    materials, new_slots = {}, []
    for name in slots:
        _, base, metallic, roughness, glow, paint, new = kit.SURFACES[name]
        materials[name] = {"base_color": list(base), "metallic": metallic, "roughness": roughness, "glow_nits": list(glow) if glow else None, "paint": paint, "new": new,
                           "new_for_kiln": name in kit.KILN_SURFACES}
        if name in kit.tycho.TYCHO_SURFACES:
            materials[name]["first_used_at"] = "tycho"
        if name in kit.KILN_SURFACES:
            new_slots.append({"name": name, "base_color": list(base), "metallic": metallic, "roughness": roughness, "glow_nits": list(glow) if glow else None,
                              "paint": paint, "used_for": kit.USED_FOR[name]})
    if "glass" in materials:
        materials["glass"]["note"] = "thin, closed, two-sided translucent glass, as on the ship: the window on to the works, the bunk room's partition, the lumenite case"
    pads = []
    for pad in plan.PADS:
        cf, cr = pad["centre"]
        foot = plan.ramp_foot(pad)
        north = cf + pad["size"] / 2
        pads.append({"name": pad["name"], "centre": [cf, cr, TOP], "nose": list(pad["nose"]), "size_m": pad["size"], "clear_height_m": 200.0,
                     "ramp_foot": [round(foot[0], 2), foot[1], TOP],
                     "walk": {"from": [north, cr, TOP], "to": [plan.STREET["f"][0], cr, TOP], "half_width_m": plan.WALK_HALF,
                              "covered_from_f": plan.WAY[0], "covered_to_f": plan.WAY[1],
                              "note": "the paved walk to the hall starts at the middle of the pad's north edge, %.1f m north of the ramp foot along a lane painted on "
                                      "the pad; nothing stands on the pad, and the covered way's roof begins %.1f m north of its edge" % (north - foot[0], plan.WAY[0] - north)},
                     "note": "a %.0f m square of fused basalt at u = 0.06 with nothing on it and open sky over it; nothing taller than 1 m within 5 m of it (blast walls "
                             "6 m north, flood masts 6.5 m off the corners). Landed nose south, the courier's ramp comes down 8.3 m north of the centre" % pad["size"]})
    pads[0]["note"] += "; this is the large pad"
    main = plan.PADS[0]
    report = {
        "name": NAME,
        "triangles": triangles,
        "collision_triangles": collision_triangles,
        "files": {"mesh": "kiln.glb", "collision": "kiln_collision.glb"},
        "comment": "Kiln space, metres: f forward (north), r right (east), u up; Cinder's levelled ground is the plane u = 0. The origin is on the ground on the "
                   "forecourt's centre line, 0.9 m south of the airlock's outer door. Exported exactly as the ship, the outpost, Meridian and Tycho Deep are (Blender "
                   "(-r, -f, u), glb, Y up), so the same importer turns it the same way.",
        "bounds": {"f": [round(-hi[1], 2), round(-lo[1], 2)], "r": [round(-hi[0], 2), round(-lo[0], 2)], "u": [round(lo[2], 2), round(hi[2], 2)]},
        "farthest_point_from_origin_m": round(farthest, 1),
        "site_radius_m": plan.SITE_RADIUS,
        "slab_top_u": TOP,
        "floor_heights_u": {"the hall's floor, the airlock's, the pads, walks, street, roads and aprons": TOP},
        "materials": materials,
        "new_slots": new_slots,
        "wear_layer": {"name": "Wear", "exported_as": "COLOR_0", "red": "exposed edges",
                       "green": "crevices, underside grime, and dust: outside, everything within 2.6 m of the ground carries extra green, most at the ground and on faces "
                                "that look up, half as much on the pads and roads (dust_mean_added is its mean over all vertices); nothing on glass, on lamps or on the "
                                "banked dust itself does. Indoors the bake's wear is scaled down (green by 0.45, red by 0.75)",
                       **wear},
        "uv": "box projection, 1 UV unit = 1 metre",
        "pads": pads,
        "approach": {"point": list(plan.APPROACH), "facing": unit([main["centre"][0] + 40.0 - plan.APPROACH[0], 0.0 - plan.APPROACH[1], TOP - plan.APPROACH[2]]),
                     "note": "from the south over the open ground: the two pads are nearest (the large one on the left), the big mirrored sun-shade stands behind them over "
                             "the hall with its two masts, the derrick rises behind that; the pads' numbers read the right way up"},
        "lights": kit.LIGHTS,
        "npc_spots": kit.NPC_SPOTS,
        "walk_paths": [{"name": p["name"], "note": p["note"], "closed": True, "points": [[q[0], q[1], q[2]] for q in p["points"]]} for p in checks.WALK_PATHS],
        "player_spots": {"arrivals": checks.ARRIVALS, "surface": checks.SURFACE},
        "enterable": {
            "hall": {"f": list(plan.HALL["f"]), "r": list(plan.HALL["r"]), "floor_u": TOP, "ceiling_u": plan.HALL_H,
                     "doors": ["south, in the middle (r -1.25..1.25): the airlock's inner opening, 2.5 m wide and 2.5 m high, no leaf, no step"],
                     "services": {"trader": "the assay and store counter in the north-east corner (the Guild buys ore and sells stores)",
                                  "bartender": "the Crucible, the canteen bar along the west wall", "dock_master": "the dock desk east of the door",
                                  "mechanic": "the repair bench west of the door"}},
            "airlock": {"f": [plan.LOCK_OUT, plan.HALL["f"][0]], "r": list(plan.LOCK["r"]), "floor_u": TOP, "ceiling_u": plan.LOCK_H,
                        "doors": "both open: 2.5 m wide, 2.5 m high; the outer one is at f 0.9..1.4, the inner one at f 5.5..6.0",
                        "leads_to": "the forecourt and the street, and from them the field and (by the west road) the works"},
        },
        "layout": LAYOUT,
        "floors": kit.FLOORS,
        "integration": [
            "No ground plane is included: the game should level a disc of site_radius_m (110 m) round the origin at u = 0 and draw Cinder's ground itself. Paving (pads, "
            "walks, street, roads, aprons) and the hall's floor have their tops at u = +0.06; paving edges are chamfered down to u = -0.02 over 0.43 m; banks, footings and "
            "foundations go down to u = -0.3, the pads' slabs to -0.6 and the skirts of the heaps a fifth of their height (the biggest spoil heap to -1.04), so nothing "
            "shows a gap at the ground. The farthest thing from the origin is at farthest_point_from_origin_m.",
            "pads follow Tycho Deep's convention (centre, nose, ramp_foot = centre - 8.3 * nose, size_m a single number, clear_height_m). There is no boarding_tube: "
            "nothing stands on either pad. Each pad has `walk` instead: the paved way from the middle of its north edge to the street.",
            "This is an airless world and the hall is the only pressurised room; the airlock's two door openings are modelled open (no leaves) so the player walks "
            "straight in from the forecourt. Everyone outdoors (guards, workers, the strollers of field_round and works_round) is out on the surface, so they want "
            "suited figures if the game has them.",
            "Every material slot on the mesh is listed in `materials`; the nine that are new here are listed again in `new_slots` with what each is for. regolith_cinder "
            "should be matched to Cinder's own ground (colour and roughness) where the banks meet it. shade_mirror is a true mirror (metallic 1, roughness 0.08): with "
            "a hard sun it will glare, which is the point, but it wants a sky or a reflection capture to look right. Slots first made for Tycho Deep and reused here "
            "(sintered, hab_white, hab_grey, deck_pale, foil_gold) carry Tycho's values. Colours are authored on the outpost's and Meridian's scale: "
            "build_content.py's PLACE_DAYLIGHT wants an entry for kiln like theirs, or the white ceramic will burn out in the sun.",
            "glass is thin closed panes for the ship's two-sided translucent glass. Glowing slots: screen, light_white, light_red, light_green, light_amber, light_warm, "
            "sign_glow (the outpost's values) and radiator_glow, lumenite_glow, molten_glow (new). None carries Wear.",
            "kiln_collision.glb is the simple collision, for complex-as-simple: the paving, the hall's floor, walls (window and partition solid), roof and both door "
            "openings left open, counters and furniture as boxes, the window's ledge and the tank rail as thin walls, buildings, tanks, vehicles, blast walls and "
            "radiator ranks as boxes and prisms, the derrick as four leg boxes and its collar, banks as wedges or low boxes, masts as boxes or three-sided spikes, each "
            "sun-shade as one thin slab. Stools, crystals, hoses, cables, survey marks, stakes, stones and edge lights have no collider on purpose.",
            "lights: one point light per entry (%d of them); the fixtures themselves glow through their slots. The radiators' lights are dull red, the smelter mouth's "
            "orange, the lumenite store's and the assay counter's teal." % len(kit.LIGHTS),
            "npc_spots: point is on the floor under the person. For pose \"sit\" the point is under the seat (mess benches 0.47 m, bar stools 0.74 m); for \"lean\" the "
            "counter, ledge or rail is in front of the person (they face it). The four keepers stand behind the open ends of their counters, where a straight line "
            "reaches the hall's loop; see nav_check.",
            "walk_paths are three closed loops on the one level (u = 0.06): field_round, hall_round, works_round. field_round and hall_round meet through the airlock; "
            "field_round and works_round meet where the west road leaves the street. See nav_check for how the game's own walk network comes out of them.",
            "player_spots: arrivals is just inside the hall's door, facing in; surface is outside on the works road, facing the derrick.",
            "The galley, the bunk room, the two buried modules, the winch house, the smelter and the lumenite store are not enterable. The landed ships and the figures "
            "in the previews are not part of the model.",
        ],
    }
    roles = {}
    for spot in kit.NPC_SPOTS:
        roles[spot["role"]] = roles.get(spot["role"], 0) + 1
    report["npc_roles"] = roles
    poses = {}
    for spot in kit.NPC_SPOTS:
        poses[spot["pose"]] = poses.get(spot["pose"], 0) + 1
    report["npc_poses"] = poses
    assert len(kit.LIGHTS) <= 32, f"{len(kit.LIGHTS)} lights"
    assert 16 <= len(kit.NPC_SPOTS) <= 18, f"{len(kit.NPC_SPOTS)} npc spots"
    assert all(roles.get(role) == 1 for role in ("dock_master", "bartender", "trader", "mechanic")) and roles.get("guard") == 3, roles
    assert all(name in materials for name in slots)
    assert farthest <= plan.SITE_RADIUS, farthest
    if run_checks:
        report.update(checks.run_checks(obj, collision, kit.NPC_SPOTS))
        for pad in pads:
            pad["checked_clear"] = report["pad_check"][pad["name"]]["clear"]
    return report


def print_checks(report):
    print(f"LIGHTS {len(report['lights'])}  NPC SPOTS {len(report['npc_spots'])} {json.dumps(report['npc_roles'])} {json.dumps(report['npc_poses'])}  "
          f"BOUNDS {json.dumps(report['bounds'])}  FARTHEST {report['farthest_point_from_origin_m']}  NEW SLOTS {[s['name'] for s in report['new_slots']]}")
    if "walk_check" not in report:
        return
    walk = {k: v for k, v in report["walk_check"].items() if k not in ("routes", "how", "largest_step_note", "slope_note")}
    print("WALK_CHECK " + json.dumps(walk))
    for name, route in report["walk_check"]["routes"].items():
        if route["ends_m_from_spot"] > 0.8 or route["largest_step_m"] > 0.02 or (isinstance(route["min_headroom_m"], float) and route["min_headroom_m"] < 2.2) \
                or route["min_width_m"] < 1.6 or route["steepest_slope_deg"] > 8.5:
            print("ROUTE? " + name + " " + json.dumps(route))
    print("WALKABLE " + json.dumps(report["walkable_area"]))
    for entry in report["walk_paths_check"]:
        print("PATH " + json.dumps(entry))
    print("NAV_CHECK " + json.dumps({k: v for k, v in report["nav_check"].items() if k != "how"}))
    spots = report["spot_check"]
    print(f"SPOT_CHECK all_ok {spots['all_ok']} not_ok {json.dumps(spots['not_ok'])}")
    for entry in spots["spots"]:
        if not entry["ok"]:
            print("SPOT? " + json.dumps(entry))
    print("PAD_CHECK " + json.dumps(report["pad_check"]))
    print("ENCLOSURE_CHECK " + json.dumps({k: v for k, v in report["enclosure_check"].items() if k != "how"}))
    print("COLLISION_CHECK " + json.dumps({k: v for k, v in report["collision_check"].items() if k not in ("how", "note")}))
