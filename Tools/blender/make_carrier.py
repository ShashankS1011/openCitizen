"""Builds the Bastion, a light carrier with an interior flight deck for three Shrike fighters and a
full walkable interior, from code with headless Blender. Nothing is hand-modelled; it is put
together the way the Wyvern (make_ship_v3.py) and the Halcyon (make_halcyon.py) are.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_carrier.py -- out_dir [options]

    options:  --views front,hangar_aft   render only these previews (default: all; "none" for none)
              --no-export                skip the glb files and report.json (quick look while iterating)
              --no-wear                  skip the slow part of the Wear colour bake
              --no-checks                skip the walk / view / enclosure / fighter checks
              --parts hull,rooms,fitout  build only some of the ship (quick look while iterating;
                                         checks, export and the report need all of it)

Writes ship.glb, ship_collision.glb, report.json and preview_*.png into out_dir.

The ship
--------
The Bastion is a broadside carrier: a ship built round a hangar that lies along her starboard
side and opens to space through one doorway 36 m wide in her flank. Three fighters stand abreast
in it, noses outboard, each on its own marked bay, and fly straight out through the glowing rim
of the atmosphere field. Her port side is an armoured spine two decks high (ready room, deck
stores, lobby and armoury on the hangar deck; flight control, a gallery open to the hangar, and
the crew's quarters above), engineering lies across the stern behind three main engines, and the
bridge is in a house that grows out of the spine: its port flank is the hull's own tumblehome
carried up, its windscreen rakes back under a brow and runs down into a hood on the forecastle,
and a fairing runs aft from it down the spine. She is a container hauler in flats and chamfers,
but not a brick: slab sides to the sheer, shoulders in two facets, a blunt prow raked back from a
low stem, a quarterdeck that slopes down to a boat-tail round the engines, the hangar roof's
girders showing on top as strongbacks.

* Ship space, metres: F forward, R right, U up. The origin is on the HANGAR DECK (deck A, U = 0),
  amidships, on the hull's centreline. Deck B is U = 3.3, the island's deck U = 7.6. Landed, the
  feet stand on U = -gear_m (3.6). In Blender the nose points along -Y and up is +Z: ship
  (f, r, u) is Blender (-r, -f, u), exactly as for the Wyvern, and the glb is exported the same way.
* carrier_plan.py holds the deck plan; carrier_kit.py is the toolkit (the Halcyon's, copied);
  carrier_hull.py builds the hull, its plating, the engines, gear, bridge house, turret rings,
  guns and gangway; carrier_rooms.py lines the rooms and builds the hangar (deck, girders, markings, the
  doorway), the doors and the stairs; carrier_fitout.py and carrier_engineering.py fit them out
  (carrier_machines.py holds the machines shared with the Halcyon); carrier_checks.py walks the
  result, tests the bays and launch paths, and writes the report.
* Material slots, the box-projected UV map (1 UV unit = 1 m), the "Wear" vertex colours and the
  three flight displays follow the Wyvern exactly; three slots are added (deck_plate, pad_paint,
  field_glow: the station's own, see "new_slots" in the report).
* The collision model (ship_collision.glb) is built alongside from the simple solids the builders
  record. The hangar doorway and the gangway door are open in it.
* The previews show three Shrikes parked in the bays (the fighter's own ship.glb, loaded for the
  pictures only: they are not part of the carrier's mesh).
"""

import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"))

import bpy                                                      # noqa: E402
import bmesh                                                    # noqa: E402
from mathutils import Vector                                    # noqa: E402

import strip_block_letters                                       # noqa: E402
import carrier_kit as kit                                       # noqa: E402
from carrier_kit import to_blender                              # noqa: E402
from carrier_plan import *                                      # noqa: E402,F403

ALL_PARTS = ["hull", "rooms", "fitout"]


def option(arguments, name, default=None):
    return arguments[arguments.index(name) + 1] if name in arguments else default


# ----------------------------------------------------------------------------------------------
# Previews.
# ----------------------------------------------------------------------------------------------

def preview_material(name, colour):
    found = bpy.data.materials.new(name)
    found.diffuse_color = (*colour, 1.0)
    return found


def add_person(point, facing, material, height=1.8):
    """A 1.8 m figure for scale (previews only)."""
    mesh = bpy.data.meshes.new("preview_person")
    bm = bmesh.new()
    s = height / 1.8
    blocks = [((-0.11, -0.19, 0.0), (0.11, -0.03, 0.86)), ((-0.11, 0.03, 0.0), (0.11, 0.19, 0.86)), ((-0.13, -0.22, 0.86), (0.13, 0.22, 1.48)),
              ((-0.08, -0.31, 0.90), (0.08, -0.23, 1.46)), ((-0.08, 0.23, 0.90), (0.08, 0.31, 1.46)), ((-0.11, -0.10, 1.54), (0.11, 0.10, 1.80))]
    forward = Vector((facing[0], facing[1], 0.0)).normalized()
    right = Vector((-forward[1], forward[0], 0.0))
    for lo, hi in blocks:
        corners = [Vector(point) + forward * f * s + right * r * s + Vector((0, 0, u * s)) for f in (lo[0], hi[0]) for r in (lo[1], hi[1]) for u in (lo[2], hi[2])]
        verts = [bm.verts.new(to_blender(c)) for c in corners]
        for face in kit.BOX_FACES:
            bm.faces.new([verts[i] for i in face])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    obj = bpy.data.objects.new("preview_person", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def load_fighters(out_dir):
    """Three Shrikes in the bays and a fourth half way out of the doorway (previews only)."""
    path = os.path.join(os.path.dirname(os.path.abspath(out_dir)), "fighter", "ship.glb")
    if not os.path.exists(path):
        print("NOTE no fighter at " + path)
        return [], None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [obj for obj in bpy.data.objects if obj not in before and obj.type == "MESH"]
    if not meshes:
        return [], None
    first = meshes[0]
    for slot in first.material_slots:                            # the carrier's own preview materials, by name
        base = slot.material.name.split(".")[0]
        if base in bpy.data.materials:
            slot.material = bpy.data.materials[base]
    first.parent = None
    fighters = [first]
    for _ in range(3):
        copy = first.copy()
        bpy.context.scene.collection.objects.link(copy)
        fighters.append(copy)
    spots = [(f, BAY_R) for f in BAY_F] + [(BAY_F[2], OPEN_R + 0.6)]
    for obj, (f, r) in zip(fighters, spots):
        obj.rotation_mode = "XYZ"
        obj.rotation_euler = (0.0, 0.0, math.radians(-90.0))     # nose to starboard
        obj.location = to_blender((f, r, FIGHTER["gear"]))
    return fighters[:3], fighters[3]


def render_previews(out_dir, views, ship, collision):
    scene = bpy.context.scene
    helpers = []
    for slot, letter in (("display_left", "L"), ("display_centre", "C"), ("display_right", "R")):
        if slot in bpy.data.materials:
            kit.test_card(bpy.data.materials[slot], letter)
    ground_mesh = bpy.data.meshes.new("preview_ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=320.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -GEAR - 0.004))
    bm.to_mesh(ground_mesh)
    bm.free()
    ground_mesh.materials.append(preview_material("preview_ground", (0.36, 0.37, 0.39)))
    ground = bpy.data.objects.new("preview_ground", ground_mesh)
    scene.collection.objects.link(ground)
    helpers.append(ground)
    person = preview_material("preview_person", (0.95, 0.45, 0.10))
    people = [add_person(point, facing, person) for point, facing in (
        ((GANG_FOOT_F - 1.6, -13.3, -GEAR), (1, 0, 0)), ((6.0, 6.0, 0.0), (0, 1, 0)), ((-6.0, -2.6, 0.0), (1, 0, 0)), ((3.0, -5.3, DECK_B), (0, 1, 0)))]
    helpers += people
    parked, launching = load_fighters(out_dir)

    world_data = bpy.data.worlds.new("World")
    world_data.color = (0.55, 0.62, 0.72)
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
    scene.render.resolution_x, scene.render.resolution_y = 1440, 810
    scene.view_settings.view_transform = "Standard"

    eye = EYE
    down = lambda deg: (eye[0] + 5.0 * math.cos(math.radians(deg)), eye[1], eye[2] - 5.0 * math.sin(math.radians(deg)))
    b, c = DECK_B, DECK_C
    all_views = {
        # name: (camera position, look-at point, lens in mm, shadows)
        "front": ((60.0, 44.0, 17.0), (2.0, 2.0, 2.0), 40, True),
        "front_port": ((58.0, -44.0, 15.0), (2.0, -1.0, 3.0), 40, True),
        "front_low": ((52.0, 30.0, -1.2), (4.0, 2.0, 2.5), 34, True),
        "front_on": ((110.0, 0.0, 4.0), (0.0, 0.0, 3.0), 70, True),
        "side": ((0.0, 115.0, 3.0), (0.0, 0.0, 3.0), 62, True),
        "side_port": ((0.0, -115.0, 3.0), (0.0, 0.0, 3.0), 62, True),
        "top": ((0.0, 0.0, 125.0), (0.0, 0.0, 0.0), 58, True),
        "rear": ((-64.0, 34.0, 12.0), (-5.0, 1.0, 2.5), 38, True),
        "rear_port": ((-60.0, -38.0, 15.0), (-4.0, -1.0, 3.0), 40, True),
        "rear_on": ((-110.0, 0.0, 4.0), (0.0, 0.0, 3.0), 70, True),
        "under": ((34.0, 26.0, -2.4), (0.0, 2.0, -0.8), 24, False),
        "hangar_outside": ((5.0, 40.0, 5.0), (0.0, 6.0, 2.6), 30, True),
        "hangar_close": ((-19.0, 27.0, 3.2), (1.0, 5.0, 2.2), 24, True),
        "launch": ((24.0, 22.0, 4.5), (12.0, 9.0, 2.0), 28, True),
        "island": ((36.0, 6.0, 14.5), (10.0, -8.0, 8.4), 40, True),
        "island_port": ((30.0, -32.0, 12.5), (8.0, -9.0, 8.0), 40, True),
        "bridge_front": ((31.0, -8.2, 11.0), (17.0, -8.3, 8.8), 40, True),
        "bridge_low": ((29.0, -19.0, 8.6), (14.0, -9.0, 8.6), 38, True),
        "spine": ((-34.0, -30.0, 16.0), (-2.0, -8.0, 7.5), 40, True),
        "spine_starboard": ((-26.0, 14.0, 16.0), (0.0, -7.0, 8.0), 40, True),
        "bow": ((46.0, 12.0, 5.0), (26.0, 0.0, 2.5), 35, True),
        "engines": ((-48.0, 13.0, 6.5), (-28.0, 0.0, 3.0), 38, True),
        "gear": ((19.0, 25.0, -1.4), (9.5, 8.6, -2.3), 35, True),
        "gangway": ((-10.0, -25.0, -0.6), (-1.5, -13.0, -0.4), 35, True),
        "turret_dorsal": ((1.0, 11.0, 12.5), (-6.0, 3.0, 7.8), 45, True),
        "turret_ventral": ((13.0, 9.0, -2.5), (4.0, 0.0, -1.6), 40, False),
        "roof": ((-30.0, 20.0, 22.0), (-4.0, 0.0, 7.5), 40, True),
        "wear": ((60.0, 44.0, 17.0), (2.0, 2.0, 2.0), 40, False),
        "wear_close": ((-19.0, 27.0, 3.2), (1.0, 5.0, 2.2), 24, False),
        "wear_island": ((36.0, 6.0, 14.5), (10.0, -8.0, 8.4), 40, False),
        # The hangar, from eye height.
        "hangar_aft": ((-17.3, -3.4, 1.7), (8.0, 6.0, 1.6), 13, False),
        "hangar_fwd": ((17.3, -3.4, 1.7), (-8.0, 6.0, 1.6), 13, False),
        "hangar_out": ((6.0, -3.9, 1.7), (5.0, 30.0, 1.4), 14, False),
        "hangar_between": ((6.0, 9.4, 1.7), (-6.0, -4.5, 2.8), 13, False),
        "hangar_edge": ((-17.0, 9.6, 1.7), (10.0, 2.0, 1.8), 13, False),
        "hangar_empty": ((-17.3, -3.4, 4.6), (4.0, 5.0, 0.0), 13, False),
        "hangar_roof": ((6.0, -2.5, 0.8), (-2.0, 6.5, 6.4), 13, False),
        # What the game's camera shows from the pilot's eye: 84 degrees across a 16:9 picture.
        "pilot_eye": (eye, down(0.0), kit.GAME_LENS, False),
        "pilot_eye_down": (eye, down(20.0), kit.GAME_LENS, False),
        "bridge": ((9.9, SEAT_R + 0.4, c + 1.75), (17.0, SEAT_R, c + 0.9), 13, False),
        "bridge_back": ((16.3, SEAT_R + 1.5, c + 1.75), (9.8, SEAT_R - 0.6, c + 1.0), 13, False),
        "bridge_dash": ((SEAT_F - 0.9, SEAT_R, c + 1.95), (SEAT_F + 1.7, SEAT_R, c + 0.70), 22, False),
        "island_hall": ((1.1, -6.3, c + 1.7), (9.0, -8.8, c + 0.9), 13, False),
        "flight_control": ((-2.4, -8.6, b + 1.7), (-14.0, -6.8, b + 0.9), 13, False),
        "flight_control_view": ((-10.0, -7.3, b + 1.7), (-9.0, 6.0, 0.8), 14, False),
        "flight_control_back": ((-16.9, -6.6, b + 1.7), (-5.0, -9.5, b + 0.9), 13, False),
        "gallery": ((-1.0, -8.6, b + 1.7), (8.5, -5.6, b + 1.0), 13, False),
        "gallery_down": ((4.0, -5.4, b + 1.75), (1.0, 6.0, 0.0), 14, False),
        "quarters": ((10.2, -5.6, b + 1.7), (17.6, -10.2, b + 0.9), 13, False),
        "quarters_back": ((17.2, -6.2, b + 1.7), (10.2, -10.0, b + 0.9), 13, False),
        "lobby": ((-1.1, -5.4, 1.7), (8.5, -10.6, 1.1), 13, False),
        "lobby_back": ((9.0, -9.0, 1.7), (-1.0, -8.0, 1.1), 13, False),
        "stairs": ((8.3, -9.4, 1.7), (2.5, -11.2, 2.3), 15, False),
        "ready_room": ((-9.6, -5.4, 1.7), (-17.5, -9.3, 1.1), 13, False),
        "armoury": ((10.2, -5.5, 1.7), (17.5, -10.0, 1.1), 13, False),
        "cart_bay": ((-5.0, -1.2, 1.7), (-5.6, -11.0, 0.9), 15, False),
        "engineering": ((-18.9, -2.5, 1.7), (-25.5, 2.0, 1.2), 12, False),
        "engineering_port": ((-20.1, -10.9, 1.75), (-25.5, 2.0, 1.1), 13, False),
        "engineering_starboard": ((-20.3, 10.9, 1.75), (-25.5, -2.0, 1.1), 13, False),
        "engineering_back": ((-26.0, 2.0, 1.75), (-19.0, -3.5, 1.2), 12, False),
        "reactor": ((-19.1, 2.4, 1.7), (-22.3, 0.0, 1.5), 18, False),
        "collision": ((60.0, 44.0, 17.0), (2.0, 2.0, 2.0), 40, False),
        "collision_cut": ((0.0, 48.0, 78.0), (0.0, 0.0, 0.0), 50, False),
        "collision_hangar": ((-4.0, 36.0, 6.0), (0.0, 4.0, 2.5), 28, False),
    }
    unknown = [name for name in (views or []) if name not in all_views]
    if unknown:
        print("NOTE unknown views: " + ", ".join(unknown))
    for name, (cam, target, lens, shadows) in all_views.items():
        if views is not None and name not in views:
            continue
        camera.location = to_blender(cam)
        if name == "top":
            camera.rotation_euler = (0.0, 0.0, math.radians(90.0))      # straight down, nose to the left
        else:
            camera.rotation_euler = (to_blender(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera_data.lens = lens
        camera_data.clip_start = 0.05
        camera_data.clip_end = 900.0
        shading.show_shadows = shadows
        shading.shadow_intensity = 0.4
        behind = cam[0] < -20.0
        scene.display.light_direction = (-0.32, 0.45, 0.83) if behind else (0.35, 0.45, 0.82)
        shading.color_type = "VERTEX" if name.startswith("wear") else "TEXTURE"
        show_collision = name.startswith("collision")
        if collision is None and show_collision:
            continue
        cut = None
        if show_collision:
            cut = kit.build_collision_object("preview_cut", skip_tags=("ceiling",) if name == "collision_cut" else ())
            if name == "collision_cut":                                  # lift the lid: nothing above deck B's ceiling
                bm = bmesh.new()
                bm.from_mesh(cut.data)
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > 6.0], context="FACES")
                bm.to_mesh(cut.data)
                bm.free()
            shading.color_type = "MATERIAL"
        ship.hide_render = show_collision
        if collision is not None:
            collision.hide_render = True
        for obj in people:
            obj.hide_render = show_collision
        for k, obj in enumerate(parked):
            obj.hide_render = show_collision or name.startswith("wear") or name == "hangar_empty" or (name == "launch" and k == 2)
        if launching:
            launching.hide_render = name != "launch"
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
        if cut is not None:
            bpy.data.objects.remove(cut)
    ship.hide_render = False
    for obj in helpers + parked + ([launching] if launching else []):
        bpy.data.objects.remove(obj)


# ----------------------------------------------------------------------------------------------
# Main.
# ----------------------------------------------------------------------------------------------

def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(arguments[0])
    views = option(arguments, "--views")
    views = None if views is None else views.split(",")
    parts = (option(arguments, "--parts") or ",".join(ALL_PARTS)).split(",")
    whole = all(part in parts for part in ALL_PARTS)
    os.makedirs(out_dir, exist_ok=True)
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    import carrier_hull
    import carrier_rooms
    import carrier_fitout
    import carrier_checks

    if "hull" in parts:
        carrier_hull.build_hull()
    if "rooms" in parts:
        carrier_rooms.build_rooms()
    if "fitout" in parts:
        carrier_fitout.build_fitout()
    print("TALLY " + json.dumps({k: int(v) for k, v in sorted(kit.TALLY.items(), key=lambda item: -item[1])}))
    ship, counts = kit.finish_buckets(NAME)
    kit.box_project_uvs(ship.data)
    if kit.DISPLAYS:
        kit.display_uvs(ship)
    wear = kit.bake_wear(ship, rays="--no-wear" not in arguments)
    ship.data.calc_loop_triangles()
    triangles = len(ship.data.loop_triangles)
    collision = kit.build_collision_object("ship_collision") if kit.COLLIDERS else None
    collision_triangles = 0
    if collision:
        bm = bmesh.new()
        bm.from_mesh(collision.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        collision_triangles = len(bm.faces)
        bm.to_mesh(collision.data)
        bm.free()
    print(f"BUILT {triangles} triangles, {len(ship.data.vertices)} vertices, collision {collision_triangles} triangles, "
          f"in {time.time() - started:.1f} s; wear per face corner {wear}")
    print("BUCKETS " + json.dumps(counts))

    report = None
    if whole:
        report = carrier_checks.make_report(ship, collision, triangles, collision_triangles, wear, run_checks="--no-checks" not in arguments)
    if "group" in ship.data.attributes:
        ship.data.attributes.remove(ship.data.attributes["group"])
    if "--no-export" not in arguments and whole:
        for obj, name in ((ship, "ship.glb"), (collision, "ship_collision.glb")):
            if obj is None:
                continue
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, name), export_format="GLB", use_selection=True,
                                      export_apply=True, export_image_format="NONE", export_yup=True, export_normals=True,
                                      export_texcoords=True, export_materials="EXPORT", export_vertex_color="ACTIVE" if obj is ship else "NONE",
                                      export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
            if obj is ship:
                strip_block_letters.finish(os.path.join(out_dir, name))
        if report:
            with open(os.path.join(out_dir, "report.json"), "w") as handle:
                json.dump(report, handle, indent=2)
            print("REPORT written")
    if views != ["none"]:
        render_previews(out_dir, views, ship, collision)
    print(f"DONE in {time.time() - started:.1f} s")


main()
