"""Writes Tycho Deep's report: the same keys and conventions as Meridian's and the outpost's (the game
reads pads, approach, lights, npc_spots, walk_paths and player_spots from it at run time, and the
importer reads materials), with new_slots, site_radius_m, enterable and layout as in Meridian's."""

import json
import math

from mathutils import Vector

import tycho_checks as checks
import tycho_kit as kit
import tycho_plan as plan
from tycho_kit import TOP

NAME = plan.NAME
LAYOUT = {
    "landing_field": "south of the base, ships coming in from the south: pad_1 (64 m) to the west, centre f -70, r -37; pad_2 (36 m) to the east, centre f -56, r 37; "
                     "both of sintered regolith at u = 0.06 with their north edges on f = -38. Blast walls 2.4 m high stand north of each pad (f = -34.2), between the "
                     "pads (r = 3 and r = 7) and east of pad 2 (r = 58.5); the south and pad 1's west side are open. A service apron lies between the pads",
    "boarding_tubes": "a glazed tube 3.0 m wide inside runs north along each pad's centre line from an open docking collar 0.55 m north of the ramp foot (pad 1: f -61.15; "
                      "pad 2: f -47.15) through the blast wall to an octagonal node on the arrivals corridor (f = -22): west node at r = -37, east node at r = 37",
    "arrivals": "the arrivals corridor is a glazed tube along f = -22 from the west node to the east node through the middle node (r = 0), with benches along its north "
                "wall; the spine tube runs north from the middle node to the ring's south door (f -18.4 to -2.6)",
    "hall": "the central hall is a 24-sided drum 28 m across inside (middle f 22, r 0), its wall 3.4 m high, under a glazed dome whose crown is 11.4 m up. Four doors "
            "(north, east, south, west), four stalls on the diagonals: Concord Stores (north-west, trader), the Dust Bowl bar (north-east, bartender), Pad Control "
            "(south-east, dock master), the Shipyard (south-west, mechanic); a round planter under a magenta grow lamp in the middle with benches round it; a greens "
            "vendor's cart west of it; planters under grow bars, benches and the base's plan round the wall",
    "ring": "a 16-sided corridor 3.2 m wide round the hall (inside apothems 21.4 and 24.6 m from the hall's middle), buried under a regolith mound; four buried spokes "
            "3.2 m wide join it to the hall's doors",
    "modules": "radial barrel-vaulted modules off the ring, each through a short neck: the hydroponics bay to the north (f 49..65), the mess to the east (r 27..45), the "
               "rover bay overlook to the west (r -41..-27, a window in its end on to the rover garage); four shut hab modules on the diagonals (CREW A, MED BAY, STORES, CREW B)",
    "gallery": "the observation gallery is a hall west of the west node (f -30..-18, r -62..-41.4): an entry landing at u = 0.06, a ramp along the north wall rising "
               "west (r -44.6 to -56.6, 7.1 degrees) to a deck at u = 1.56 with a window wall along its south side looking over the blast wall at pad 1",
    "airlock": "east of the east node (f -23.5..-20.5, r 40.6..47): two door frames, both standing open, on to a sintered apron (r 47..56) joined to the east road",
    "works": "unpressurised scenery: the rover garage west of the overlook (f 12..32, r -66..-44.4) with a rover inside and one on its apron; the comms mast (40 m) at "
             "f 60, r 24; seven solar wings and their power house to the north-west; the tank farm (three spheres, four bullets) at f -10..16, r 67.5..104; the ice and ore "
             "processing shed at f 28..54, r 72..98 with a conveyor climbing to its north wall from a hopper at f 92, r 86; sintered roads west (r -82..-76) and east (r 61.5..67)",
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
                           "new_for_tycho": name in kit.TYCHO_SURFACES}
        if name in kit.TYCHO_SURFACES:
            new_slots.append({"name": name, "base_color": list(base), "metallic": metallic, "roughness": roughness, "glow_nits": list(glow) if glow else None,
                              "paint": paint, "used_for": kit.USED_FOR[name]})
    if "glass" in materials:
        materials["glass"]["note"] = "thin, closed, two-sided translucent glass, as on the ship: the dome, the tubes, the nodes' windows, the gallery's window wall"
    pads = []
    for pad in plan.PADS:
        cf, cr = pad["centre"]
        foot, mouth = plan.ramp_foot(pad), plan.tube_mouth(pad)
        north = cf + pad["size"] / 2
        pads.append({"name": pad["name"], "centre": [cf, cr, TOP], "nose": list(pad["nose"]), "size_m": pad["size"], "clear_height_m": 200.0,
                     "ramp_foot": [round(foot[0], 2), foot[1], TOP],
                     "boarding_tube": {"mouth": [round(mouth[0], 2), mouth[1], TOP], "f": [round(mouth[0] - 0.5, 2), north], "r": [cr - 1.95, cr + 1.95], "top_u": 3.55,
                                       "note": "the one thing on the pad: a glazed tube 3.9 m wide and 3.0 m high (3.55 m at the number board over its mouth) lying along the "
                                               "centre line from just north of the ramp foot to the north edge. The courier's tail booms (3.0 m and more above the pad, 2.2 m "
                                               "either side of the centre line) and its tail (6.1 m up) clear it; a ship whose hull reaches more than 8 m behind the pad's centre "
                                               "at less than 3.6 m above the ground would not"},
                     "note": "a %.0f m square of sintered regolith at u = 0.06; apart from the boarding tube nothing stands on it or hangs over it (open sky: the flood masts "
                             "stand off its corners outside the square, the blast walls 3 m outside its edges). Landed nose south, the courier's ramp comes down 8.3 m north "
                             "of the centre, at the tube's open docking collar" % pad["size"]})
    pads[0]["note"] += "; this is the large pad"
    main = plan.PADS[0]
    report = {
        "name": NAME,
        "triangles": triangles,
        "collision_triangles": collision_triangles,
        "files": {"mesh": "tycho.glb", "collision": "tycho_collision.glb"},
        "comment": "Tycho space, metres: f forward (north), r right (east), u up; the moon's levelled ground is the plane u = 0. The origin is on the ground between the "
                   "landing field and the base, 22 m south of the hall's middle. Exported exactly as the ship, the outpost and Meridian are (Blender (-r, -f, u), glb, Y up), "
                   "so the same importer turns it the same way.",
        "bounds": {"f": [round(-hi[1], 2), round(-lo[1], 2)], "r": [round(-hi[0], 2), round(-lo[0], 2)], "u": [round(lo[2], 2), round(hi[2], 2)]},
        "farthest_point_from_origin_m": round(farthest, 1),
        "site_radius_m": plan.SITE_RADIUS,
        "slab_top_u": TOP,
        "floor_heights_u": {"every pressurised floor, the pads, aprons and roads": TOP, "observation gallery deck": plan.GAL_U},
        "materials": materials,
        "new_slots": new_slots,
        "wear_layer": {"name": "Wear", "exported_as": "COLOR_0", "red": "exposed edges",
                       "green": "crevices, underside grime, and dust: outside, everything within 2.6 m of the ground carries extra green, most at the ground and on faces "
                                "that look up, half as much on the pads and roads (dust_mean_added is its mean over all vertices); nothing on glass, on lamps or on the "
                                "regolith itself does. Indoors the bake's wear is scaled down (green by 0.45, red by 0.75): the rooms are kept clean",
                       **wear},
        "uv": "box projection, 1 UV unit = 1 metre",
        "pads": pads,
        "approach": {"point": list(plan.APPROACH), "facing": unit([main["centre"][0] + 40.0 - plan.APPROACH[0], 0.0 - plan.APPROACH[1], TOP - plan.APPROACH[2]]),
                     "note": "from the south over the open plain: the two pads are nearest (the large one on the left), the boarding tubes run away from them to the "
                             "arrivals corridor, the dome stands behind in its ring of modules, the mast behind that; the pads' numbers read the right way up"},
        "lights": kit.LIGHTS,
        "npc_spots": kit.NPC_SPOTS,
        "walk_paths": [{"name": p["name"], "note": p["note"], "closed": True, "points": [[q[0], q[1], q[2]] for q in p["points"]]} for p in checks.WALK_PATHS],
        "player_spots": {"arrivals": checks.ARRIVALS, "surface": checks.SURFACE},
        "enterable": {
            "hall": {"centre": list(plan.HALL), "inside_apothem_m": plan.HALL_A, "floor_u": TOP, "wall_top_u": plan.DRUM_H, "dome_crown_u": plan.DRUM_H + plan.DOME_RISE,
                     "doors": ["north, east, south and west: each 3.1 m wide, 2.46 m high, open, through a buried spoke 7 m long to the ring corridor"],
                     "services": {"trader": "Concord Stores, the north-west stall (a second trader keeps the greens cart west of the planter)",
                                  "bartender": "the Dust Bowl, the north-east stall", "dock_master": "Pad Control, the south-east stall",
                                  "mechanic": "the Shipyard, the south-west stall (a second mechanic is at the rover bay overlook's console)"}},
            "ring_corridor": {"centre": list(plan.HALL), "inside_apothems_m": [plan.RING_IN, plan.RING_OUT], "floor_u": TOP, "ceiling_u": plan.RING_H},
            "mess": {"azimuth_deg": 90.0, "from_hall_centre_m": [plan.MOD_START, plan.MOD_START + plan.MESS["length"]], "half_width_m": plan.MESS["half"], "floor_u": TOP},
            "hydroponics": {"azimuth_deg": 0.0, "from_hall_centre_m": [plan.MOD_START, plan.MOD_START + plan.HYDRO["length"]], "half_width_m": plan.HYDRO["half"], "floor_u": TOP},
            "rover_bay_overlook": {"azimuth_deg": 270.0, "from_hall_centre_m": [plan.MOD_START, plan.MOD_START + plan.WEST["length"]], "half_width_m": plan.WEST["half"], "floor_u": TOP},
            "observation_gallery": {"f": list(plan.GAL["f"]), "r": list(plan.GAL["r"]), "floor_u": TOP, "deck_u": plan.GAL_U, "ceiling_u": plan.GAL_H,
                                    "ramp": {"f": list(plan.GAL_RAMP["f"]), "r": list(plan.GAL_RAMP["r"]), "rises_toward": "-r (west)", "slope_deg": 7.1}},
            "tubes": {"inside_width_m": 2 * plan.TUBE_HALF, "inside_height_m": plan.TUBE_H, "floor_u": TOP,
                      "runs": [floor for floor in kit.FLOORS if floor.get("kind") == "tube"]},
            "airlock": {"f": list(plan.LOCK["f"]), "r": list(plan.LOCK["r"]), "floor_u": TOP, "doors": "both open: 2.5 m wide, 2.3 m high; the outer one is at r = 46.7",
                        "leads_to": "the sintered apron east of it and the east road; from there the whole surface"},
        },
        "layout": LAYOUT,
        "floors": kit.FLOORS,
        "integration": [
            "No ground plane is included: the game should level a disc of site_radius_m (150 m) round the origin at u = 0 and draw the regolith itself. Paving (pads, roads, "
            "aprons) and every indoor floor have their tops at u = +0.06; paving edges are chamfered down to u = -0.02 over 0.43 m; berms, mounds and foundations go down to "
            "u = -0.3 at most (the pads' slabs to -0.6). The farthest thing from the origin is at farthest_point_from_origin_m.",
            "Pressure: everything a person is meant to walk in is roofed and walled (tubes, nodes, ring, spokes, hall, modules, gallery). The ways out are the two boarding "
            "mouths, which stand open at the foot of a landed ship's ramp behind a docking collar and a short bellows hood (they cannot seal against a ship that is not "
            "there), and the airlock on the east arrivals node, both of whose doors are modelled open so the player can walk out on to the surface. Every npc spot and every "
            "walk path is indoors; the strollers of west_round and east_round turn back 3 m inside the boarding mouths.",
            "pads follow Meridian's convention (centre, nose, ramp_foot = centre - 8.3 * nose, clear_height_m); size_m is a single number, as the station's is, so "
            "SpaceSite.cpp reads it directly. Each pad also has boarding_tube: the box of the one thing that stands on it. The tube suits the courier (see its note); a larger "
            "ship set down on pad_1 with its tail over the tube would stand in it, so either keep large ships' centres at least their tail length + 1 m south of the tube's "
            "mouth or send them to a pad without one.",
            "Every material slot on the mesh is listed in `materials`; the twelve that are new here are listed again in `new_slots` with what each is for. regolith should "
            "be matched to the moon's own ground (colour and roughness) where the berms meet it. Colours are authored on the outpost's and Meridian's scale: "
            "build_content.py's PLACE_DAYLIGHT wants an entry for tycho like theirs ((0.45, 0.0)), or the white modules will burn out in the sun.",
            "glass is thin closed panes for the ship's two-sided translucent glass. Glowing slots: screen, light_white, light_red, light_green, light_amber, light_blue, "
            "light_warm, sign_glow, window_lit (the outpost's values) and grow_light, strip_blue (new). None carries Wear.",
            "tycho_collision.glb is the simple collision, for complex-as-simple: floors, the tubes' walls and roofs (so nobody walks out through the glass), walls with their "
            "door openings, counters and furniture as boxes, rails and ledges as thin walls, the gallery's ramp as a wedge, the dome as a coarse copy of itself, berms as "
            "wedges that can be walked up from outside, buildings, tanks, vehicles and blast walls as boxes and prisms, masts as three-sided spikes. Stools, plants, bins, "
            "edge lights, pipes and stones have no collider on purpose.",
            "lights: one point light per entry (%d of them); the fixtures themselves glow through their slots. The hall's grow lamp and the hydroponics bay's lamps are magenta." % len(kit.LIGHTS),
            "npc_spots: point is on the floor under the person. For pose \"sit\" the point is under the seat (benches 0.47 m, bar stools 0.74 m); for \"lean\" the ledge, "
            "sill or desk is in front of the person (they face it). The keepers of the four stalls stand by the till at the open right-hand end of their counters, where a "
            "straight line reaches the hall's loop through the gap; see nav_check.",
            "walk_paths are closed loops of points with their own heights: west_round climbs the gallery's ramp and comes down it again, each as one straight leg. See "
            "nav_check for how the game's own walk network comes out of them (its `gate` is the loop point farthest from the origin: pad 1's boarding mouth).",
            "player_spots: arrivals is just inside the hall's south door; surface is outside the airlock on the apron.",
            "The four hab modules, the rover garage, the processing shed and the mast's cabin are not enterable (the garage is open-ended and can be walked into from the "
            "surface). The landed ships and the figures in the previews are not part of the model.",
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
    assert 20 <= len(kit.NPC_SPOTS) <= 26, f"{len(kit.NPC_SPOTS)} npc spots"
    assert roles.get("dock_master") == 1 and roles.get("bartender") == 1 and roles.get("trader") == 2 and roles.get("mechanic") == 2 and 2 <= roles.get("guard", 0) <= 3, roles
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
    walk = {k: v for k, v in report["walk_check"].items() if k not in ("routes", "how", "largest_step_note")}
    print("WALK_CHECK " + json.dumps(walk))
    for name, route in report["walk_check"]["routes"].items():
        if route["ends_m_from_spot"] > 0.8 or route["largest_step_m"] > 0.02 or (isinstance(route["min_headroom_m"], float) and route["min_headroom_m"] < 2.2):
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
