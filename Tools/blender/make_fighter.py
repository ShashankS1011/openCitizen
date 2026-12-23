"""Builds the Shrike, a single-seat space fighter, from code with headless Blender. Nothing is
hand-modelled. It follows the Wyvern dropship's conventions (make_ship_v3.py) and shares its
paint, materials and finish, but not its shape: a drooped nose that ends blunt, in a rounded sensor
fairing with a flat face (no spike, no probe on the tip), with a gun pack under the chin,
a teardrop canopy with nothing across the pilot's view, raked box intakes either side of the
cockpit feeding two engines side by side, cranked forward-swept wings that droop to their tips,
and two fins leaning outward.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_fighter.py -- out_dir [options]

    options:  --views front,rear      render only these previews (default: all of them; "none" for none)
              --size 1280x720         preview size (default 1600x900)
              --no-export             skip ship.glb and report.json (quick look while iterating)
              --no-wear               skip the slow part of the Wear colour bake (quick look while iterating)
              --floating              also list parts that touch nothing, and faces bent far out of plane
              --look name=f,r,u/f,r,u/lens   an extra close-up while iterating: camera position, look-at point, lens in mm
                                      (may be given several times; written as look_<name>.png into --look-dir, default out_dir)

Writes ship.glb, part_<name>.glb for every moving part (landing gear, bay doors, boarding ladder),
report.json and preview_*.png into out_dir.

How the ship is put together
----------------------------
* Ship space, in metres: F forward (toward the nose), R right, U up. The origin is on the
  centreline, on the cockpit floor (U = 0), under the front edge of the pilot's seat. The ground
  the landing gear stands on is U = -GEAR. In Blender the nose points along -Y and up is +Z: ship
  (f, r, u) is Blender (-r, -f, u).
* The fuselage is one real shell: an outer skin from the tail stinger to the tip of the nose, and
  the cockpit tub inside it, joined round the canopy opening. The canopy is modelled closed: a main
  pane from the hoop behind the pilot's head to the cowl, and a rear pane back to the aft arch. Its
  frames are hull plating with dark seal strips, as on the Wyvern. Everything else is closed solids
  laid on or in that shell: armour plates that stand proud of the skin with dark gaps between them,
  the engine nacelles, wings, fins, guns, a missile on a pylon under each wing, the landing gear
  (modelled down) and the boarding ladder (modelled out, on the left side).
* Almost everything is built for the right-hand side only and mirrored across R = 0.
* Parts are collected in "buckets" by how their edges should be finished, bevelled, given weighted
  normals and joined into the one mesh that is exported (see fighter_kit.py).
* Material slots are named for what they are (the Wyvern's list). The mesh carries a box-projected
  UV map (1 UV unit = 1 metre) and a vertex colour layer "Wear" (red = exposed edges where paint
  chips, green = crevices and underside grime).
* The three flight displays on the instrument binnacle are each one flat rectangle with a material
  slot of its own (display_left, display_centre, display_right), no Wear, and a UV map that runs
  0 to 1 across it. report.json says where each one is.

The modules: fighter_plan.py (measurements), fighter_kit.py (modelling kit), fighter_hull.py
(shell, canopy, plating), fighter_parts.py (engines, wings, fins, gear, guns, ladder, fittings),
fighter_cockpit.py (seat, consoles, binnacle), fighter_checks.py (checks and previews).
"""

import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"))

import bpy                                                      # noqa: E402
from mathutils import Matrix, Vector                            # noqa: E402

import strip_block_letters                                       # noqa: E402
import fighter_kit as kit                                       # noqa: E402
import fighter_checks as checks                                 # noqa: E402
import fighter_cockpit as cockpit                               # noqa: E402
import fighter_hull as hull                                     # noqa: E402
import fighter_parts as parts                                   # noqa: E402
from fighter_plan import BOARDING, EYE, GEAR, NAME, SEAT_F, SEAT_RISE          # noqa: E402


def build_ship():
    outer, tub = hull.build_shell()
    hull.build_canopy(outer)
    hull.build_plating(outer, tub)
    hull.build_floor(tub)
    parts.build_parts(outer)
    cockpit.build_cockpit(tub)
    return outer, tub


SHIP_TO_BLENDER = Matrix(((0.0, -1.0, 0.0, 0.0), (-1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))


def rounded(values, places=3):
    return [round(float(v), places) + 0.0 for v in values]


def smoothstep(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


def part_matrices(motions, drives):
    """Each moving part's ship-space 4x4 transform for the given drive values (0 stowed, 1 deployed),
    matching ASpaceShip::PartPoses in SpaceShipParts.cpp."""
    done = {}

    def about(pivot, axis, deg):
        pivot = Vector(pivot)
        return Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis).normalized()) @ Matrix.Translation(-pivot)

    def place(name):
        if name in done:
            return done[name]
        motion = motions[name]
        lo, hi = motion["window"]
        amount = 1.0 - smoothstep((drives.get(motion["drive"], 1.0) - lo) / max(hi - lo, 1e-3))
        parent = place(motion["parent"]) if motion.get("parent") else Matrix.Identity(4)
        if "aim" in motion:
            start, end = Vector(motion["aim"]["from"]), Vector(motion["aim"]["to"])
            before, after = end - start, parent @ end - start
            turn = before.normalized().rotation_difference(after.normalized()).to_matrix().to_4x4()
            stretch, way = Matrix.Identity(4), before.normalized()
            for i in range(3):
                for j in range(3):
                    stretch[i][j] += (after.length / max(before.length, 1e-3) - 1.0) * way[i] * way[j]
            matrix = Matrix.Translation(start) @ turn @ stretch @ Matrix.Translation(-start)
        elif motion.get("level"):
            pivot = Vector(motion["pivot"])
            matrix = Matrix.Translation(parent @ pivot - pivot)
        else:
            matrix = Matrix.Identity(4)
            for turn in motion.get("turns", []):
                matrix = about(turn["pivot"], turn["axis"], turn["deg"] * amount) @ matrix
            matrix = Matrix.Translation(Vector(motion.get("slide", (0.0, 0.0, 0.0))) * amount) @ matrix
            matrix = parent @ matrix
        done[name] = matrix
        return matrix

    return {name: place(name) for name in motions}


def build_moving_parts():
    """Builds every moving part (landing gear, bay doors, boarding ladder) as its own mesh object."""
    built, motions, frames, tris = {}, {}, {}, 0
    for name, spec in parts.moving_parts().items():
        spec["build"]()
        obj = kit.finish_buckets()
        obj.name = obj.data.name = f"part_{name}"
        kit.box_project_uvs(obj.data)
        kit.bake_wear(obj, rays=False)
        if "dash" in obj.data.attributes:
            obj.data.attributes.remove(obj.data.attributes["dash"])
        obj.data.calc_loop_triangles()
        tris += len(obj.data.loop_triangles)
        built[name] = obj
        motions[name] = dict(spec["motion"])
        frames[name] = spec.get("frame", Matrix.Identity(4))
    return built, motions, frames, tris


def joined_copy(name, ship, part_objects, frames):
    """Temporary joined copy of static ship + deployed moving parts, for ground & bounds checks."""
    whole = ship.copy()
    whole.data = ship.data.copy()
    whole.name = name
    bpy.context.scene.collection.objects.link(whole)
    extras = []
    for pname, obj in part_objects.items():
        copy = obj.copy()
        copy.data = obj.data.copy()
        copy.name = f"{name}_{pname}"
        frame = frames[pname]
        if frame != Matrix.Identity(4):
            copy.data.transform(SHIP_TO_BLENDER @ frame @ SHIP_TO_BLENDER)
        bpy.context.scene.collection.objects.link(copy)
        extras.append(copy)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [whole] + extras:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = whole
    bpy.ops.object.join()
    return whole


def export_glb(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True,
                              export_apply=True, export_image_format="NONE", export_yup=True, export_normals=True,
                              export_texcoords=True, export_materials="EXPORT", export_vertex_color="ACTIVE",
                              export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
    strip_block_letters.finish(path)


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(arguments[0])
    views = arguments[arguments.index("--views") + 1].split(",") if "--views" in arguments else None
    size = tuple(int(v) for v in arguments[arguments.index("--size") + 1].split("x")) if "--size" in arguments else (1600, 900)
    os.makedirs(out_dir, exist_ok=True)
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit.configure(NAME, EYE)
    build_ship()
    ship = kit.finish_buckets()
    kit.box_project_uvs(ship.data)
    kit.display_uvs(ship)
    wear = kit.bake_wear(ship, rays="--no-wear" not in arguments)
    ship.data.calc_loop_triangles()
    triangles = len(ship.data.loop_triangles)
    part_objects, motions, frames, part_triangles = build_moving_parts()
    total_triangles = triangles + part_triangles
    print(f"BUILT {triangles} static + {part_triangles} moving = {total_triangles} triangles, {len(ship.data.vertices)} vertices "
          f"in {time.time() - started:.1f} s; wear per face corner {wear}")

    view = checks.check_view(kit.Probe(ship), kit.Probe(ship, without_dash=True))
    headroom = checks.check_headroom(kit.Probe(ship))
    glass = kit.check_glass(ship, inside=[(0.3, 0.3, 0.9), (-0.6, -0.3, 1.3), (0.9, 0.0, 0.6), (-1.3, 0.0, 1.1)], middle=(-0.3, 0.0, 0.5))
    enclosed = checks.check_enclosed(ship)
    ship.data.attributes.remove(ship.data.attributes["dash"])        # only the checks needed it
    landed = joined_copy("check_landed", ship, part_objects, frames)
    ground = checks.check_ground(landed, parts.GEAR_FEET)
    displays = [kit.describe_display(display) for display in kit.DISPLAYS]
    corners = [Vector(c) for c in landed.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    bpy.data.objects.remove(landed, do_unlink=True)
    length, width, height = round(hi[1] - lo[1], 2), round(hi[0] - lo[0], 2), round(hi[2] - lo[2], 2)
    limits = checks.check_limits(length, width, height, total_triangles)
    print("VIEW " + json.dumps(view))
    print("HEADROOM " + json.dumps(headroom))
    print("GLASS " + json.dumps(glass))
    print("ENCLOSED " + json.dumps(enclosed))
    print("GROUND " + json.dumps(ground))
    print("LIMITS " + json.dumps(limits))
    print("DISPLAYS " + json.dumps(displays))
    if "--floating" in arguments:
        print("FLOATING " + json.dumps(checks.check_floating(ship)))
        print("WARPED " + json.dumps(checks.check_warped(ship)))

    # Lowest point with gear up and ladder stowed.
    stowed = part_matrices(motions, {"ramp": 0.0, "gear": 0.0})
    lowest = min(v.co.z for v in ship.data.vertices)
    for name, obj in part_objects.items():
        mat = stowed[name] @ frames[name]
        lowest = min([lowest] + [(mat @ (SHIP_TO_BLENDER @ v.co)).z for v in obj.data.vertices])

    if "--no-export" not in arguments:
        export_glb(ship, os.path.join(out_dir, "ship.glb"))
        for name, obj in part_objects.items():
            export_glb(obj, os.path.join(out_dir, f"part_{name}.glb"))
        hull_lo_u = -GEAR + 0.3           # the hull box leaves out the lowest 0.3 m of the landing gear
        report = {
            "name": NAME,
            "class": "fighter",
            "seats": 1,
            "triangles": total_triangles,
            "static_triangles": triangles,
            "materials": [slot.name for slot in ship.material_slots],
            "comment": "Ship space, metres: f forward, r right, u up. The origin is on the centreline, on the cockpit floor (u = 0), "
                       "under the front edge of the pilot's seat. Landed, the feet stand on u = -gear_m.",
            "gear_m": GEAR,
            "belly_m": round(-lowest, 3),
            "belly_note": "how far the origin stands above flat ground on her belly with the gear up and ladder stowed",
            "length": length, "width": width, "height": height,
            "bounds": {"f": [round(-hi[1], 2), round(-lo[1], 2)], "r": [round(-hi[0], 2), round(-lo[0], 2)], "u": [round(lo[2], 2), round(hi[2], 2)]},
            "hull_box": {"middle": rounded([(-hi[1] - lo[1]) / 2, (-hi[0] - lo[0]) / 2, (hull_lo_u + hi[2]) / 2]),
                         "half": rounded([(hi[1] - lo[1]) / 2, (hi[0] - lo[0]) / 2, (hi[2] - hull_lo_u) / 2]),
                         "note": "encloses the whole ship but for the lowest 0.3 m of the landing gear"},
            "seat": {"f": SEAT_F, "r": 0.0, "u": 0.0},
            "seat_note": "seat is the floor point under the middle of the pilot's seat (centreline); the seat stands on a %.2f m plinth, "
                         "its cushion top is at u = %.2f and its front edge at f = 0" % (SEAT_RISE, SEAT_RISE + 0.49),
            "pilot_eye": {"f": EYE[0], "r": EYE[1], "u": EYE[2]},
            "cockpit": cockpit.DESCRIPTION,
            "canopy": hull_canopy_notes(),
            "boarding_point": {"f": BOARDING[0], "r": BOARDING[1], "u": -GEAR},
            "boarding_faces": [0.0, 1.0, 0.0],
            "boarding_note": "stand at boarding_point (on the ground, left side) facing boarding_faces; the ladder's rungs are straight "
                             "ahead and the cockpit sill is at u = %.2f" % parts.LADDER["sill_u"],
            "ladder": parts.LADDER,
            "gear_feet": parts.GEAR_FEET,
            "parts": [{"name": name, "file": f"part_{name}.glb", **motions[name]} for name in part_objects],
            "parts_note": "Retractable landing gear, bay doors (drive 'gear') and two-section port boarding ladder (drive 'ramp'), "
                          "modelled DEPLOYED as separate part_<name>.glb meshes in ship space (except aim parts in their own frame).",
            "guns": parts.GUNS,
            "stores": parts.STORES,
            "engine_nozzles": kit.NOZZLES,
            "lights": kit.LIGHTS,
            "wear_layer": {"name": "Wear", "exported_as": "COLOR_0", "red": "exposed edges", "green": "crevices and underside grime", **wear},
            "uv": "box projection, 1 UV unit = 1 metre",
            "displays": displays,
            "displays_note": "The three flight displays on the instrument binnacle, each one flat rectangle with its own material slot. "
                             "centre, normal (out of the screen, toward the reader) and up (toward the picture's top) are in ship space [f, r, u]; "
                             "the picture's right is normal x up taken in Unreal's axes (x = f, y = r, z = u). On these faces alone the UV map is not "
                             "the box projection: it runs 0 to 1 across the rectangle, and in the glb (0, 0) is the top-left corner as the pilot "
                             "sees it and (1, 1) the bottom-right. seen_from_eye is measured at the middle of each edge (negative = left of "
                             "straight ahead); in_game_picture gives the corners in a %g degree wide 16:9 picture looking straight ahead from "
                             "pilot_eye, as fractions of its width and height from the top-left." % kit.GAME_FOV,
            "view_check": view, "headroom_check": headroom, "glass_check": glass, "enclosure_check": enclosed,
            "ground_check": ground, "limits_check": limits,
        }
        with open(os.path.join(out_dir, "report.json"), "w") as handle:
            json.dump(report, handle, indent=2)
        print("REPORT written")
    for name, obj in part_objects.items():
        obj.matrix_world = SHIP_TO_BLENDER @ frames[name] @ SHIP_TO_BLENDER
    looks = {}
    for index, argument in enumerate(arguments):
        if argument == "--look":
            name, spec = arguments[index + 1].split("=")
            eye, target, lens = spec.split("/")
            looks[name] = (tuple(float(v) for v in eye.split(",")), tuple(float(v) for v in target.split(",")), float(lens), False)
    if views != ["none"] or looks:
        look_dir = os.path.abspath(arguments[arguments.index("--look-dir") + 1]) if "--look-dir" in arguments else out_dir
        checks.render_previews(out_dir, views, size, looks, look_dir)
    print(f"DONE in {time.time() - started:.1f} s")


def hull_canopy_notes():
    from fighter_plan import OUTER, S_AFT, S_BASE, S_HOOP
    return {"panes": 2, "frame_members_across_the_glass": 1, "hoop_frame_f": OUTER[S_HOOP][0], "aft_arch_f": OUTER[S_AFT][0],
            "main_pane_f": [OUTER[S_HOOP][0], OUTER[S_BASE][0]], "rear_pane_f": [OUTER[S_AFT][0], OUTER[S_HOOP][0]],
            "note": "modelled closed; the hoop frame is 0.53 m behind the pilot's eye",
            "sill_u": {str(OUTER[i][0]): OUTER[i][1][4][1] for i in range(S_AFT, S_BASE + 1)},
            "roof_u": {str(OUTER[i][0]): OUTER[i][1][7][1] for i in range(S_AFT, S_BASE + 1)}}


main()
