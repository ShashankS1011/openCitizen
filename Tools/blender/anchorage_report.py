"""Writes the Anchorage's report: the same keys and conventions as Highport's (the game reads pads,
approach, lights, npc_spots, walk_paths and player_spots from it at run time, and the importer
reads materials), with site_radius_m, new_slots and layout added as in Meridian's."""

import json
import math

from mathutils import Vector

import anchorage_checks as checks
import anchorage_kit as kit
import anchorage_plan as plan

NAME = "anchorage"
LAYOUT = {
    "rock": "the captured ring rock, some 300 m long, behind and to the left of everything (its middle is at f -185, r -35, u 5): quarried in four benches behind "
            "the yard and notched on its right flank for the smelter; two iron girdles round it, four thruster packs on it",
    "landing_deck": "u = 0, ahead of the concourse: the big pad (pad_1, 64 m) on the right-hand part, the small pad (pad_2, 36 m) on the left-hand part, which stops "
                    "28 m short of the big pad's front edge; the apron between the pads and the concourse's front wall; kerbs with rails round every open edge",
    "concourse": "the public hall, f -22..22, r -24..20, floor u = 0, ceiling 7.6 m (roof trusses' underside 6.3 m): two airlocks in the front wall (airlock 1 at r 4, "
                 "5 m wide; airlock 2 at r -16, 3.2 m wide), a door to the works deck in the right wall at f 6; the bar (the Slag Pot) is an island in the middle, the "
                 "market's three stalls are on the left wall, the port office is a glazed booth in the front right-hand corner, the shipyard's desk is on the right wall",
    "gallery": "the back third of the concourse (f -22..-12), raised to u = 0.9 and reached by two ramps (r -15..-11.5 and r 7.5..11, from f -4.8 up to f -12: 7.1 degrees); "
               "its back wall and the aft end of its right wall are glass from floor to head, looking over the yard at the quarried rock and the smelter",
    "works_deck": "u = 0, along the concourse's right side (f -30..23.5, r 21.2..36.5), open to the apron at its forward end; the hoppers stand outboard of its rail, "
                  "the smelter overlook is its aft end",
    "yard": "u = -10, behind the concourse between the gallery's windows and the quarry (not reachable on foot)",
    "smelter": "on a platform at u = -14 in the rock's notch, aft and right of the concourse: the blast furnace's axis is f -72, r 50; its stack's lip is u = 132",
    "docking_arm": "a lattice girder from the transfer house (f 0..16, r 38..58) out to r = 330 on the right, u -8..2, with two gantry cranes and a moored ore barge",
    "tank_farm": "on a frame at u = -12 off the body's left side, r -112..-30, f -46..18, with a flare boom raked out past its aft outboard corner",
}


def unit(v):
    length = math.sqrt(sum(c * c for c in v))
    return [round(c / length, 4) for c in v]


def make_report(obj, collision, info, triangles, collision_triangles, wear, run_checks=True):
    corners = [Vector(c) for c in obj.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    farthest = 0.0
    for vertex in obj.data.vertices:
        d = vertex.co.length_squared
        if d > farthest:
            farthest = d
    farthest = math.sqrt(farthest)
    slots = [slot.name for slot in obj.material_slots]
    materials, new_slots = {}, []
    for name in slots:
        _, base, metallic, roughness, glow, paint, new = kit.SURFACES[name]
        materials[name] = {"base_color": list(base), "metallic": metallic, "roughness": roughness, "glow_nits": list(glow) if glow else None, "paint": paint,
                           "new_for_station": new, "new_for_anchorage": name in kit.ANCHORAGE_SURFACES}
        if name in kit.ANCHORAGE_SURFACES:
            new_slots.append({"name": name, "base_color": list(base), "metallic": metallic, "roughness": roughness, "glow_nits": list(glow) if glow else None,
                              "paint": paint, "used_for": kit.USED_FOR[name]})
    if "glass" in materials:
        materials["glass"]["note"] = "thin, closed, two-sided translucent glass, as on the ship (opacity about 0.14)"
    pads = []
    for pad in plan.PADS:
        cf, cr = pad["centre"]
        pads.append({"name": pad["name"], "centre": [cf, cr, 0.0], "nose": list(plan.PAD_NOSE), "size_m": pad["size"], "clear_height_m": 200.0,
                     "ramp_foot_lands_at": [round(cf + plan.SHIP_RAMP_FOOT, 2), cr, 0.0],
                     "note": "painted square %.0f m on a side on the open deck; nothing stands on it and nothing hangs over it (open to space; the flood masts stand at the "
                             "deck's corners outside the square, the kerb and rail run along the deck's edge 5 m beyond it)" % pad["size"]})
    pads[0]["note"] += "; the large pad, for ships up to about 55 m"
    target = (60.0, 0.0, 0.0)
    report = {
        "name": NAME,
        "triangles": triangles,
        "collision_triangles": collision_triangles,
        "files": {"model": "anchorage.glb", "collision": "anchorage_collision.glb"},
        "comment": "Anchorage space, metres: f forward (out to space: ships come in from +f; the giant is behind, at -f), r right, u up. There is no ground: down is the "
                   "station's own -u. The origin is the middle of the concourse's floor. The landing deck, the apron, the works deck and the concourse are u = 0; the "
                   "viewing gallery is u = %.1f. Exported exactly as the ship and Highport are (Blender (-r, -f, u), glb, Y up)." % plan.GAL_U,
        "bounds": {"f": [round(-hi[1], 2), round(-lo[1], 2)], "r": [round(-hi[0], 2), round(-lo[0], 2)], "u": [round(lo[2], 2), round(hi[2], 2)]},
        "size_m": {"length": round(hi[1] - lo[1], 1), "width": round(hi[0] - lo[0], 1), "height": round(hi[2] - lo[2], 1)},
        "farthest_point_from_origin_m": round(farthest, 1),
        "site_radius_m": plan.SITE_RADIUS,
        "materials": materials,
        "new_slots": new_slots,
        "wear_layer": {"name": "Wear", "exported_as": "COLOR_0", "red": "exposed edges", "green": "crevices and underside grime",
                       "note": "the far plating, the steelwork and the rock (faces metres across, no bevel) carry a low, patchy red rather than edge wear", **wear},
        "uv": "box projection, 1 UV unit = 1 metre",
        "pads": pads,
        "approach": {"point": list(plan.APPROACH), "facing": unit([target[i] - plan.APPROACH[i] for i in range(3)]),
                     "note": "ahead of the deck, a little to the right and above: both pads are in front, the concourse and its name behind them, the smelter's stack "
                             "and the rock behind that, the docking arm running out to the left of the view (+r) and the tank farm to the right (-r)"},
        "lights": kit.LIGHTS,
        "npc_spots": kit.NPC_SPOTS,
        "walk_paths": [{"name": p["name"], "note": p["note"], "closed": True, "points": [[q[0], q[1], q[2]] for q in p["points"]]} for p in checks.WALK_PATHS],
        "player_spots": {"arrivals": checks.ARRIVALS},
        "enterable": {"concourse": {"f": [plan.HALL_F0, plan.HALL_F1], "r": [plan.HALL_R0, plan.HALL_R1], "floor_u": 0.0, "gallery_floor_u": plan.GAL_U, "ceiling_u": plan.CEIL,
                                    "doors": ["airlock 1, front wall at r 4: 5.0 m wide, 3.6 m high, open", "airlock 2, front wall at r -16: 3.2 m wide, 3.0 m high, open",
                                              "works door, right wall at f 6: 3.2 m wide, 3.0 m high, open"],
                                    "services": {"trader": "the market's three stalls on the left wall (Guild Stores, Assay - Ore, Provisions)",
                                                 "bartender": "the Slag Pot, the island bar in the middle", "dock_master": "the port office, front right-hand corner",
                                                 "mechanic": "the shipyard's desk on the right wall (a second mechanic has a bench outside on the apron)"}}},
        "layout": LAYOUT,
        "slabs": kit.SLABS,
        "integration": [
            "anchorage.glb and anchorage_collision.glb are exported exactly as Highport's are (Blender -Y forward, +Z up, glTF +Y up), so build_place() imports them unchanged: "
            "add \"anchorage\" to the tuple in build_places() and an entry to PLACE_DAYLIGHT (suggested: \"anchorage\": (0.45, 0.5), Highport's own). Both files share one "
            "origin: the middle of the concourse's floor. The game should then build the site with Build(TEXT(\"anchorage\"), ...) instead of TEXT(\"station\").",
            "The station's +f is the way ships arrive from (FSpaceSystem::AnchorageForward, away from the giant): the pads, the name on the roof and the front wall all face +f. "
            "The rock and the smelter are behind, toward the giant. Nothing reaches lower than the rock's underside or farther than `farthest_point_from_origin_m`.",
            "anchorage_collision.glb is one mesh of simple closed solids (floors, walls, kerbs and rails as thin boxes, furniture as boxes, the ramps as wedges, coarse boxes "
            "round the works and the arm, and the rock as a coarse copy of itself: 1,280 triangles). Use it as the complex collision ('use complex as simple').",
            "Gravity is along -u everywhere aboard. Walkable floors: u = 0 (landing deck, apron, works deck, concourse) and u = 0.9 (gallery), joined by two 7.1 degree ramps. "
            "Every open edge has a kerb and rail; the pads are open deck (no field frame overhead: only a field emitter bar outside the kerbs, slot field_glow).",
            "Materials: one tiling material per slot from `materials` (base_color linear, metallic, roughness, glow_nits, paint = share that chips to bare metal by the Wear "
            "layer's red). `new_slots` lists the twelve that are new here with what each is for; the rest carry the ship's or Highport's values. slag_glow and furnace_glow "
            "are the smelter's light: they want to bloom. 'glass' is the ship's translucent two-sided glass (the gallery's windows, the port office, the sentry box).",
            "Pads: as Highport's. Land with the ship's origin over `centre`, feet on u = 0, nose along `nose` (+f, out to space): the tail ramp then comes down toward the "
            "concourse, 8.3 m behind the centre. pad_1 is the 64 m pad (first in the list), pad_2 the 36 m one.",
            "lights: one point light each, sized as Highport's are. Kinds beginning nav_ and beacon_ are coloured marker lights; stack_glow, stack_vents, slag_runner, "
            "cast_house and flare are the orange light of the works.",
            "npc_spots: `point` is on the floor; for pose 'sit' it is the floor under the seat (bench seats are 0.47 m above it, bar stools 0.74 m); for 'lean' the rail or "
            "counter is in front of the person (they face it).",
            "walk_paths are closed loops of points with their own heights: gallery_round climbs one ramp and comes down the other, each as one straight leg. See nav_check for "
            "how the game's own walk network comes out of them.",
            "The landed ships and the figures in the previews are not part of the model; the ore barge moored at the docking arm is.",
        ],
    }
    assert len(kit.LIGHTS) <= 40, f"{len(kit.LIGHTS)} lights"
    assert 16 <= len(kit.NPC_SPOTS) <= 30, f"{len(kit.NPC_SPOTS)} npc spots"
    roles = {}
    for spot in kit.NPC_SPOTS:
        roles[spot["role"]] = roles.get(spot["role"], 0) + 1
    report["npc_roles"] = roles
    assert roles.get("dock_master") == 1 and roles.get("bartender") == 1, roles
    if run_checks:
        report.update(checks.run_checks(obj, collision, kit.NPC_SPOTS))
        for pad in pads:
            pad["checked_clear"] = report["pad_check"][pad["name"]]["clear"]
    return report


def print_checks(report):
    print(f"LIGHTS {len(report['lights'])}  NPC SPOTS {len(report['npc_spots'])} {json.dumps(report['npc_roles'])}  BOUNDS {json.dumps(report['bounds'])}  "
          f"FARTHEST {report['farthest_point_from_origin_m']}")
    if "walk_check" not in report:
        return
    walk = {k: v for k, v in report["walk_check"].items() if k not in ("routes", "how", "largest_step_note")}
    print("WALK_CHECK " + json.dumps(walk))
    for name, route in report["walk_check"]["routes"].items():
        if route["ends_m_from_spot"] > 0.75 or route["largest_step_m"] > 0.02 or (isinstance(route["min_headroom_m"], float) and route["min_headroom_m"] < 2.5):
            print("ROUTE? " + name + " " + json.dumps(route))
    print("WALKABLE " + json.dumps(report["walkable_area"]))
    for entry in report["walk_paths_check"]:
        print("PATH " + json.dumps(entry))
    print("NAV_CHECK " + json.dumps({k: v for k, v in report["nav_check"].items() if k not in ("how", "not_reached_note")}))
    spots = report["spot_check"]
    print(f"SPOT_CHECK all_ok {spots['all_ok']} not_ok {json.dumps(spots['not_ok'])}")
    for entry in spots["spots"]:
        if not entry["ok"]:
            print("SPOT? " + json.dumps(entry))
    print("PAD_CHECK " + json.dumps(report["pad_check"]))
    print("HALL_CHECK " + json.dumps({k: v for k, v in report["hall_check"].items() if k not in ("how", "note")}))
    print("ENCLOSURE_CHECK " + json.dumps({k: v for k, v in report["enclosure_check"].items() if k != "how"}))
    print("COLLISION_CHECK " + json.dumps({k: v for k, v in report["collision_check"].items() if k not in ("how", "joint_note")}))
