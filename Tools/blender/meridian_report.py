"""Writes Meridian's report: the same keys and conventions as the outpost's (the game reads pads,
approach, lights, npc_spots, walk_paths and player_spots from it at run time, and the importer
reads materials), with what is particular to Meridian added (site_radius_m, new_slots, layout)."""

import math

from mathutils import Vector

import meridian_checks as checks
import meridian_concourse
import meridian_grounds
import meridian_kit as kit
import meridian_lobby
import meridian_plan as plan
import meridian_plaza
import meridian_port
from meridian_kit import TOP

NAME = "meridian"
USED_FOR = {
    "glass_tower": "tower glazing: opaque, dark blue and mirror-bright (nothing is modelled behind it); it wants the sky reflected in it",
    "glass_tower_pale": "the paler tower glazing: skywalks, crowns, cut corners, the sky lounge, skylights",
    "facade_white": "white cladding: fins, floor bands, megaframes, the concourse's fins and roof, the ring wall",
    "facade_grey": "mid-grey cladding: roofs, louvres, deflector plates, secondary frames",
    "facade_dark": "dark cladding: spandrels, slot faces, plant floors, door surrounds, lamp bases",
    "brass": "brushed brass: door frames, floor inlays, the Meridian rings, counters' trim",
    "paving_light": "pale plaza stone: the plaza, promenade, walks and tower aprons",
    "paving_dark": "dark plaza stone: bands, rings and joints in the paving",
    "asphalt": "the landing surface of the pads, the streets and the service lanes",
    "floor_polished": "the polished dark stone floor of the concourse and of the Combine's lobby (and table tops)",
    "floor_inlay": "pale inlay lines and rings in those floors; the treads of the lobby's stair",
    "fabric_teal": "teal cloth: sofas, stools, banners, the vendor's canopy, container bands",
    "water": "the plaza pool and its jets; could be made translucent and rippled by the importer",
    "bloom": "flower beds (lilac)",
    "light_cyan": "small bright cyan lamps: pool lights, wall-top markers",
    "strip_cyan": "architectural light: the long cyan lines on towers, crowns, terraces, counters, lettering. Softer than a lamp because the areas are large",
    "window_cool": "lit office windows (cool white), luminous ceiling panels in the skylights",
}
LAYOUT = {
    "spaceport": "south: pad 1 (64 m) on the middle terrace 1.2 m up, pad 2 (36 m) on the west terrace 3.6 m up, pad 3 (36 m) on the east terrace 2.4 m up; "
                 "service lanes between the terraces; the shipworks hangar south of pad 2, the fuel store south of pad 3; a promenade along the terraces' north faces",
    "concourse": "the public hall north of the promenade behind pad 1, f -38..-13, r -20..20: market (west, south end), lounge bar (west, north end), Port Authority "
                 "(east, south end), Shipyard (east, north end); the transit terminal stands west of it and the control tower east",
    "plaza": "north of the concourse to the avenue (f -13..50, r -36..36), the pool and the Meridian rings in the middle",
    "towers": "the Combine's split tower closes the plaza on the north (two shards 206 m and 174 m on a podium, lobby facing the plaza: see combine_lobby); the Exchange (118 m) and the "
              "Slab (76 m) west of the west street, the Spindle (96 m) and the Twins (64 m) east of the east street, the Terraces (52 m) and the Vault (44 m) north "
              "of the north street; skywalks join Exchange-Slab-Combine-Twins-Spindle",
    "combine_lobby": "the way into the Combine's tower, f 64..92, r -14..14: a glass pavilion under the floating roof (f 64..72) and an atrium cut out of the podium "
                     "behind it (f 72..92), one room 10.9 m high with its floor at the paving level. The doorway (7 m wide, 3.8 m high, open) is in the middle of the glass "
                     "front at f 64, facing the plaza across the avenue. Lounges either side of the door; the hanging shards over a ringed planter at (76, 0); the reception "
                     "desk at f 79.7..81.6 facing the door; the Combine's exchange counter along the west wall (f 73.5..81.5); lifts (shut) and the directory on the back wall. "
                     "A mezzanine 4.0 m up crosses the back (f 83..92) and runs along the west wall (r -14..-10, f 72..83), reached by one straight stair 3.6 m wide up "
                     "the east wall (foot at f 73.88, head at f 83, r 10.4..14)",
    "transit": "a glass tube on pylons runs up the west street from the terminal to a portal in the ring wall, with a halt at the Exchange",
    "perimeter": "a ring wall 3 m high at 205 m from the origin with a planted berm outside it; the east gate on the avenue (open), a service gate on the west (shut)",
}


def unit(v):
    length = math.sqrt(sum(c * c for c in v))
    return [round(c / length, 4) for c in v]


def make_report(obj, collision, triangles, collision_triangles, wear, approach, run_checks=True):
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
        materials[name] = {"base_color": list(base), "metallic": metallic, "roughness": roughness, "glow_nits": list(glow) if glow else None, "paint": paint, "new": new}
        if name in kit.MERIDIAN_NEW:
            new_slots.append({"name": name, "base_color": list(base), "metallic": metallic, "roughness": roughness, "glow_nits": list(glow) if glow else None,
                              "paint": paint, "used_for": USED_FOR[name]})
    pads = []
    for pad in plan.PADS:
        top = plan.TERRACES[pad["terrace"]]["top"]
        cf, cr = pad["centre"]
        pads.append({"name": pad["name"], "centre": [cf, cr, top], "nose": list(pad["nose"]), "size_m": [pad["size"], pad["size"]], "clear_height_m": 200.0,
                     "ramp_foot": [cf + plan.SHIP_RAMP_FOOT, cr, top], "terrace_top_u": top,
                     "note": f"a {pad['size']:.0f} m square on a terrace {top} m above the ground; nothing stands on it or hangs over it (clear_height_m is open sky: the gantry "
                             "arms are parked along the edge outside the square, the flood masts stand at the terrace's corners); landed nose south, the courier's "
                             "ramp comes down 8.3 m north of the centre, facing the way down to the concourse"})
    pads[0]["note"] += "; this is the large pad, for ships up to 55 m"
    main = plan.PADS[0]
    lob = plan.LOBBY
    stair_foot = round(lob["mezzanine_f"] - (lob["stair_risers"] - 1) * lob["stair_tread"], 3)
    report = {
        "name": NAME,
        "triangles": triangles,
        "collision_triangles": collision_triangles,
        "files": {"mesh": "meridian.glb", "collision": "meridian_collision.glb"},
        "comment": "Meridian space, metres: f forward (north), r right (east), u up; the ground is the plane u = 0. Exported exactly as the ship and the outpost are "
                   "(Blender (-r, -f, u), glb, Y up), so the same importer turns it the same way.",
        "bounds": {"f": [round(-hi[1], 2), round(-lo[1], 2)], "r": [round(-hi[0], 2), round(-lo[0], 2)], "u": [round(lo[2], 2), round(hi[2], 2)]},
        "farthest_point_from_origin_m": round(farthest, 1),
        "site_radius_m": plan.SITE_RADIUS,
        "slab_top_u": TOP,
        "materials": materials,
        "new_slots": new_slots,
        "wear_layer": {"name": "Wear", "exported_as": "COLOR_0", "red": "exposed edges", "green": "crevices, underside grime and splash at the foot of walls",
                       "strength": "worked out as at the outpost, then scaled by 0.65: the Combine keeps its capital cleaner than Fallow", **wear},
        "uv": "box projection, 1 UV unit = 1 metre",
        "pads": pads,
        "approach": {"point": list(approach), "facing": unit([main["centre"][0] - approach[0], main["centre"][1] - approach[1], plan.TERRACES["t1"]["top"] - approach[2]]),
                     "note": "from the south, over open country and the ring wall: the three pads are nearest, the concourse behind pad 1, the towers standing behind it; "
                             "the pads' numbers read the right way up"},
        "lights": kit.LIGHTS,
        "npc_spots": kit.NPC_SPOTS,
        "walk_paths": [{"name": p["name"], "closed": True, "points": [[q[0], q[1], q[2]] for q in p["points"]]} for p in checks.WALK_PATHS],
        "player_spots": {"bike_parking": {"point": [-44.2, 37.75, TOP], "facing": [0.0, 1.0, 0.0],
                                          "note": "a painted bay on the promenade east of the main stairs, beside the walk; the bike's origin goes here"},
                         "arrivals": {"point": [-36.5, 7.5, TOP], "facing": [1.0, 0.0, 0.0],
                                      "note": "just inside the concourse's south-east door (the nearer to pad 3), looking up the hall"},
                         "combine_lobby": {"point": [lob["f"][0] + 2.0, 0.0, TOP], "facing": [1.0, 0.0, 0.0],
                                           "note": "just inside the doorway of the Combine's lobby, looking up the atrium at the shards and the reception desk"}},
        "footprints": meridian_port.FOOTPRINTS + meridian_concourse.FOOTPRINTS + meridian_plaza.FOOTPRINTS + meridian_grounds.FOOTPRINTS + meridian_lobby.FOOTPRINTS,
        "enterable": {"concourse": {"f": list(plan.CONCOURSE["f"]), "r": list(plan.CONCOURSE["r"]), "floor_u": TOP, "ceiling_u": plan.CONCOURSE["h"],
                                    "doors": ["south-west, on to the promenade: 3.0 m wide, 2.9 m high, open", "south-east, on to the promenade: 3.0 m wide, 2.9 m high, open",
                                              "north portal, on to the plaza: 6.0 m wide, 3.8 m high, open"],
                                    "services": {"trader": "Exchange market counter, west side south end", "bartender": "lounge bar, west side north end",
                                                 "dock_master": "Port Authority desk, east side south end", "mechanic": "Shipyard desk, east side north end"}},
                      "combine_lobby": {"f": list(lob["f"]), "r": list(lob["r"]), "floor_u": TOP, "ceiling_u": lob["h"],
                                        "doors": [f"south doorway, on to the forecourt and the plaza: {lob['door'][1] - lob['door'][0]:.1f} m wide, {lob['door_h']:.1f} m high, open (no leaf); "
                                                  f"at f {lob['f'][0]:.0f}, r {lob['door'][0]:.1f}..{lob['door'][1]:.1f}"],
                                        "mezzanine": {"floor_u": lob["mezzanine_u"], "clear_height_under_m": round(lob["mezzanine_u"] - 0.35 - TOP, 2),
                                                      "areas": [{"name": "gallery across the back", "f": [lob["mezzanine_f"], lob["f"][1]], "r": list(lob["r"])},
                                                                {"name": "side gallery along the west wall", "f": [lob["podium_face"], lob["mezzanine_f"]], "r": [lob["r"][0], lob["gallery_r"]]}],
                                                      "balustrade_m": 1.1},
                                        "stair": {"foot": [stair_foot, sum(lob["stair_r"]) / 2, TOP], "head": [lob["mezzanine_f"], sum(lob["stair_r"]) / 2, lob["mezzanine_u"]],
                                                  "r": list(lob["stair_r"]), "width_m": round(lob["stair_r"][1] - lob["stair_r"][0], 2), "risers": lob["stair_risers"],
                                                  "riser_m": round((lob["mezzanine_u"] - TOP) / lob["stair_risers"], 4), "tread_m": lob["stair_tread"],
                                                  "slope": f"1 in {(lob['mezzanine_f'] - stair_foot) / (lob['mezzanine_u'] - TOP):.2f}",
                                                  "collides_as": "a ramp laid over the nosings, from the floor at the foot to the deck at the head"},
                                        "where": {"lounges": "either side of the doorway in the glass pavilion, f 65.7..69.9, r -12.2..-7.6 and 7.6..12.2",
                                                  "hanging shards": "over the ringed planter in the middle of the atrium, (76, 0); the lowest rod of light is 4.6 m above the floor",
                                                  "reception desk": "f 79.7..81.6, r -3.65..3.65, facing the doorway, open behind",
                                                  "exchange counter": "along the west wall under the side gallery, f 73.5..81.5; the broker stands behind it at (77.5, -12.4) and gets there round its north end",
                                                  "lifts": "four on the back wall (f 92) on each floor, at r -9, -6, 6 and 9: shut, not usable",
                                                  "directory board": "on the back wall between the lifts, ground floor",
                                                  "price boards": "behind the exchange counter, and high on the west wall over the side gallery",
                                                  "mezzanine seating": "four sofas at f 87.6 (r -9.4, -4.2, 4.2 and 9.4) looking south over the atrium to the plaza; two benches under the Combine's mark on the "
                                                                       "back wall; a bench at (74.2, -12) at the end of the side gallery, looking out through the pavilion's glass",
                                                  "ground seating": "benches under the directory and against the west wall under the gallery"},
                                        "services": {"trader": "the Combine's exchange counter, west wall", "worker": "the reception desk (the clerk)", "guard": "the doorway and the reception desk"},
                                        "walk": "combine_lobby", "player_spot": "combine_lobby"}},
        "layout": LAYOUT,
        "integration": [
            "No ground plane is included: the natural ground shows wherever nothing is paved (the lawns between the streets and out to the ring wall). The game should "
            "level a disc of site_radius_m round the origin. Ground paving has its top at u = +0.06 with chamfered edges that reach u = -0.02 at 0.43 m out; foundations go "
            "down to u = -0.6. The pads are on terraces: pads[i].centre[2] is the terrace top (1.2, 3.6 and 2.4 m).",
            "pads follow the outpost's convention exactly (centre, nose, size_m as [width, depth], clear_height_m). Note that SpaceSite.cpp reads size_m with "
            "TryGetNumberField, which does not read an array (the outpost's is one too), so the game falls back to 30 m for every pad; the station writes a single number.",
            "Every material slot on the mesh is listed in `materials` with the ship's values for the ship's slots, the outpost's for the outpost's, and proposed values for "
            "the ones new here, which are listed again in `new_slots` with what each is for. Colours are authored on the outpost's scale: build_content.py's PLACE_DAYLIGHT "
            "should get an entry for meridian like the outpost's, or the white cladding will burn out in daylight.",
            "glass is thin closed panes for the ship's two-sided translucent glass (the concourse's walls, the Combine's lobby, balustrades, the transit tube); glass_tower and "
            "glass_tower_pale are opaque.",
            "Glowing slots: screen, light_white, light_red, light_green, light_amber, light_blue, sign_glow, window_lit (the outpost's values) and light_cyan, strip_cyan, "
            "window_cool (new). None of them carries Wear.",
            "meridian_collision.glb is the simple collision, for complex-as-simple: terraces, ramps (the stairs collide as ramps laid over their nosings), paving, the "
            "concourse's walls with its door openings, counters and furniture as boxes, balustrades and parapets as thin walls, towers as prisms, lamp posts and trees as "
            "three-sided spikes. Bollards, bins, cones, stools, edge lights and plants have no collider on purpose.",
            "lights: one point light per entry; the fixtures themselves glow through their slots. Most street lamps are listed only every second or third one to keep the "
            "count down; all of them glow.",
            "npc_spots: point is on the floor under the person. For pose \"sit\" the point is under the seat and the note gives the seat height; for \"lean\" the wall is behind "
            "the person. Roles are the outpost's: trader, dock_master, mechanic and bartender keep the port's services in the concourse (one of each stands behind a counter "
            "there; a second trader has a cart in the plaza and two more mechanics are out on the port).",
            "walk_paths are closed loops of points with their own heights: port_round climbs the main terrace by its ramp and comes down its stairs, each as one straight leg. "
            "All are checked clear of the collision model by 0.6 m.",
            "The lesser towers, the transit terminal and the control tower are not enterable; their doors are modelled shut. The concourse is, and so is the Combine's "
            "lobby (enterable.combine_lobby): the shards above it are solid. The lobby's people are the last entries of npc_spots (everybody who was there before keeps "
            "their number); its lamps are the last entries of lights (kinds hq_lobby, as before, and combine_*); its loop is the last of walk_paths (combine_lobby), "
            "which climbs the stair by the wall and comes down it by the balustrade, each as one straight leg, and reaches out to the middle of the avenue 8 m from "
            "plaza_round so the game joins the two (walk_net_check works ASpaceSite::BuildNav through against the collision model).",
            "In the lobby, seats collide only as a block 0.36 m high with the back apart, so that a straight line at knee height from a seated person's spot to the "
            "walk is clear; the exchange counter is open at its north end and the reception desk behind, so the people at them have a clear way out too.",
        ],
        "slabs": kit.SLABS,
    }
    assert 50 <= len(kit.LIGHTS) <= 100, f"{len(kit.LIGHTS)} lights"
    assert all(name in materials for name in slots)
    if run_checks:
        report["walk_check"] = checks.check_walk(obj, kit.NPC_SPOTS)
        report["walk_paths_check"] = checks.check_paths(collision)
        report["walk_net_check"] = checks.check_net(collision, kit.NPC_SPOTS)
        report["pad_check"] = checks.check_pads(obj, collision)
        report["collision_check"] = checks.check_collision(obj, collision)
        for pad in pads:
            pad["checked_clear"] = report["pad_check"][pad["name"]]["clear"]
    return report
