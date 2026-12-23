"""Builds the Citadel, a capital-ship carrier with a through-deck hangar for eight Shrike fighters
and a full walkable interior, from code with headless Blender. Nothing is hand-modelled; she is
put together the way the Bastion (make_carrier.py) is, and started from her scripts.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_citadel.py -- out_dir [options]

    options:  --views front,hangar_bow_in  render only these previews (default: all; "none" for none)
              --no-export                skip the glb files and report.json (quick look while iterating)
              --no-wear                  skip the slow part of the Wear colour bake
              --no-checks                skip the walk / view / enclosure / fighter checks
              --parts hull,rooms,fitout  build only some of the ship (quick look while iterating;
                                         checks, export and the report need all of it)

Writes ship.glb, ship_collision.glb, turret_base.glb, turret_guns.glb, part_<name>.glb and
part_<name>_collision.glb for every moving part, report.json and preview_*.png into out_dir.

The ship
--------
The Citadel is a through-deck carrier, 166 m long. Her hangar is a nave on the centreline, open
to space through a mouth in the BOW (launch) and a mouth in the STERN (recovery), each with the
glowing rim of an atmosphere field and an armoured door in two leaves. Amidships the nave widens
into a hall with four fighter bays each side behind a colonnade. Hallways and rooms flank the
nave forward of the bays (deck A); flight control looks over the bays from a half deck (M); a
full deck over the hangar (B) holds the corridors, quarters, mess, briefing room, CIC and
engineering; a deckhouse on the roof carries the bridge tower (decks C and D). Three lifts and
four flights of stairs join the decks. Outside she is a faceted wedge: a V keel, a vertical belt,
tumblehome, two blunt prow cheeks framing the launch mouth, two engine sponsons with three
rectangular nozzles each framing the recovery mouth, and a dorsal pair of engines.

She lands. Six legs fold out of wells in the keel's V flanks and set her down with the ground
8.6 m under the hangar deck; on the starboard side, forward of the bays, a vehicle hall 12 m wide
runs square to the hangar from the nave out through the hull's side, and a ramp 10 m wide in
three leaves folds down from its mouth to the ground (raised, the folded leaves are the mouth's door).

* Ship space, metres: F forward, R right, U up. The origin is on the HANGAR DECK (deck A, U = 0),
  amidships, on the hull's centreline. Decks: M 4.8, B 9.6, C 13.2, D (bridge) 16.8. Landed, the
  ground is at U = -8.6 (gear_m). In Blender the nose points along -Y and up is +Z: ship
  (f, r, u) is Blender (-r, -f, u), as for the Wyvern, and the glb is exported the same way.
* citadel_plan.py holds the deck plan; citadel_kit.py is the toolkit (the Bastion's, copied);
  citadel_hull.py builds the hull, its plating, the cheeks, engines, deckhouse, tower and turret
  rings; citadel_rooms.py lines the rooms and builds the hangar, the doors and the stairs;
  citadel_parts.py builds the lift shafts and landings and the moving parts (lift cars, landing
  doors, the hangar doors' leaves); citadel_landing.py builds the vehicle hall, the mouth in the
  starboard side, the ramp's leaves and the landing gear; citadel_fitout.py and
  citadel_engineering.py fit the rooms out (citadel_machines.py holds the machines);
  citadel_checks.py walks the result (from the ground, up the ramp), tests the bays, the launch
  and recovery paths, the ramp and the gear, and writes the report.
* Material slots, the box-projected UV map (1 UV unit = 1 m), the "Wear" vertex colours and the
  three flight displays follow the Wyvern and the Bastion exactly.
* The collision model (ship_collision.glb) is built alongside from the simple solids the builders
  record. Both hangar mouths and every doorway are open in it; the lift shafts are empty.
* Moving parts are modelled OPEN (doors), at the LOWEST stop (lift cars) or DEPLOYED (the ramp
  lowered, the gear down) and are not part of ship.glb or of the collision model: see
  citadel_parts.py, citadel_landing.py and "parts" / "elevators" in the report. The previews of
  her in flight show the ramp folded and the gear up; the landed ones stand her on a ground plane.
* The previews show eight Shrikes parked in the bays (the fighter's own ship.glb, loaded for the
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
from mathutils import Matrix, Vector                            # noqa: E402

import strip_block_letters                                       # noqa: E402
import citadel_kit as kit                                       # noqa: E402
from citadel_kit import to_blender                              # noqa: E402
from citadel_plan import *                                      # noqa: E402,F403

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
    """A Shrike in every bay and one more on the runway by the bow mouth (previews only)."""
    path = os.path.join(os.path.dirname(os.path.abspath(out_dir)), "fighter", "ship.glb")
    if not os.path.exists(path):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "SourceAssets", "generated", "fighter", "ship.glb")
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
    spots = [(f, r) for _, f, r in bay_list()] + [(48.0, 0.0)]
    fighters = [first]
    for _ in range(len(spots) - 1):
        copy = first.copy()
        bpy.context.scene.collection.objects.link(copy)
        fighters.append(copy)
    for obj, (f, r) in zip(fighters, spots):
        obj.rotation_mode = "XYZ"
        obj.rotation_euler = (0.0, 0.0, 0.0)                     # nose forward
        obj.location = to_blender((f, r, FIGHTER["gear"]))
    return fighters[:-1], fighters[-1]


def render_previews(out_dir, views, ship, collision, part_objects, turret_objects=None):
    import citadel_parts
    import citadel_turret
    scene = bpy.context.scene
    helpers = []
    for slot, letter in (("display_left", "L"), ("display_centre", "C"), ("display_right", "R")):
        if slot in bpy.data.materials:
            kit.test_card(bpy.data.materials[slot], letter)
    person = preview_material("preview_person", (0.95, 0.45, 0.10))
    a, m, b, c, d = DECK_A, DECK_M, DECK_B, DECK_C, DECK_D
    import citadel_landing
    # Landed views only: the ground, a figure at the ramp's foot and one by the forward starboard leg.
    ground_mesh = bpy.data.meshes.new("preview_ground")
    ground_mesh.from_pydata([to_blender((f, r, GROUND_U)) for f, r in ((-260.0, -200.0), (260.0, -200.0), (260.0, 260.0), (-260.0, 260.0))], [], [(0, 1, 2, 3)])
    ground_mesh.materials.append(preview_material("preview_ground", (0.36, 0.34, 0.31)))
    ground = bpy.data.objects.new("preview_ground", ground_mesh)
    scene.collection.objects.link(ground)
    on_ground = [add_person(point, facing, person) for point, facing in (
        ((RAMP_F + 1.0, RAMP_TOE_R + 0.8, GROUND_U), (0, -1, 0)), ((46.8, 18.6, GROUND_U), (-1, -1, 0)), (ramp_point(10.5, 0.0, RAMP_F - 2.0), (0, -1, 0)))]
    helpers += [ground] + on_ground
    people = [add_person(point, facing, person) for point, facing in (
        ((30.0, 3.0, a), (1, 0, 0)), ((-30.0, 8.0, a), (0, 1, 0)), ((68.0, -4.0, a), (1, 0, 0)), ((-64.0, 3.0, a), (-1, 0, 0)), ((40.0, -11.3, a), (1, 0, 0)),
        ((45.7, -11.2, a), (0, -1, 0)), ((-10.5, 1.6, d), (1, 0, 0)), ((20.0, -11.4, b), (1, 0, 0)), ((-17.0, 1.5, b), (-1, 0, 0)), ((24.0, -11.6, m), (0, 1, 0)),
        ((0.0, 12.0, ROOF_U), (1, 0, 0)))]
    helpers += people
    turrets = citadel_turret.place_for_preview(turret_objects) if turret_objects else []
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
    all_views = {
        # name: (camera position, look-at point, lens in mm, shadows)
        "front": ((150.0, 105.0, 55.0), (0.0, 0.0, 3.0), 40, True),
        "front_port": ((150.0, -105.0, 50.0), (0.0, 0.0, 3.0), 40, True),
        "front_low": ((135.0, 70.0, -9.0), (10.0, 0.0, 4.0), 34, True),
        "front_on": ((300.0, 0.0, 6.0), (0.0, 0.0, 6.0), 100, True),
        "side": ((0.0, 320.0, 6.0), (0.0, 0.0, 6.0), 62, True),
        "side_port": ((0.0, -320.0, 6.0), (0.0, 0.0, 6.0), 62, True),
        "top": ((0.0, 0.0, 340.0), (0.0, 0.0, 0.0), 58, True),
        "rear": ((-165.0, 95.0, 45.0), (-10.0, 0.0, 3.0), 40, True),
        "rear_port": ((-160.0, -100.0, 50.0), (-10.0, 0.0, 3.0), 40, True),
        "rear_low": ((-140.0, 60.0, -8.0), (-20.0, 0.0, 4.0), 34, True),
        "rear_on": ((-300.0, 0.0, 6.0), (0.0, 0.0, 6.0), 100, True),
        "under": ((120.0, 95.0, -75.0), (0.0, 0.0, -3.0), 36, False),
        "bow": ((122.0, 34.0, 14.0), (68.0, 0.0, 3.0), 35, True),
        "bow_shut": ((122.0, 34.0, 14.0), (68.0, 0.0, 3.0), 35, True),
        "bow_mouth": ((98.0, 7.0, 5.0), (60.0, 0.0, 4.0), 26, True),
        "stern": ((-125.0, 36.0, 16.0), (-72.0, 0.0, 4.0), 35, True),
        "stern_shut": ((-125.0, 36.0, 16.0), (-72.0, 0.0, 4.0), 35, True),
        "stern_mouth": ((-100.0, -6.0, 5.0), (-58.0, 0.0, 4.0), 26, True),
        "engines": ((-112.0, 44.0, 9.0), (-80.0, 15.0, 4.0), 35, True),
        "tower": ((24.0, 27.0, 27.0), (-12.0, 0.0, 18.5), 42, True),
        "tower_port": ((12.0, -36.0, 25.0), (-14.0, 0.0, 18.0), 42, True),
        "tower_aft": ((-56.0, 24.0, 31.0), (-17.0, 0.0, 18.0), 42, True),
        "waist": ((16.0, 74.0, 16.0), (0.0, 18.0, 4.0), 40, True),
        "roof": ((-115.0, 62.0, 72.0), (-20.0, 0.0, 12.0), 40, True),
        "turret_flank": ((20.0, 36.0, 9.0), (8.0, 20.5, 3.6), 40, True),
        "wear": ((150.0, 105.0, 55.0), (0.0, 0.0, 3.0), 40, False),
        "wear_tower": ((24.0, 27.0, 27.0), (-12.0, 0.0, 18.5), 42, False),
        "wear_stern": ((-125.0, 36.0, 16.0), (-72.0, 0.0, 4.0), 35, False),
        # The hangar, from eye height.
        "hangar_bow_in": ((70.5, 1.5, 1.7), (0.0, 0.0, 3.2), 15, False),
        "hangar_stern_in": ((-68.0, -1.5, 1.7), (0.0, 0.0, 3.2), 15, False),
        "hangar_fwd": ((-12.0, -2.0, 1.7), (50.0, 1.0, 3.4), 14, False),
        "hangar_aft": ((14.0, 2.0, 1.7), (-50.0, -1.0, 3.4), 14, False),
        "hangar_bays": ((-44.0, 7.0, 1.7), (0.0, 13.0, 2.6), 14, False),
        "hangar_high": ((-44.5, -16.0, 7.6), (6.0, 6.0, 0.0), 14, False),
        "hangar_empty": ((-44.5, -16.0, 7.6), (6.0, 6.0, 0.0), 14, False),
        "hangar_shut": ((20.0, 2.0, 1.7), (60.0, 0.0, 3.6), 14, False),
        "bay_close": ((-13.5, 4.5, 1.7), (-5.0, 12.5, 1.9), 15, False),
        "launch": ((75.0, 9.0, 3.0), (48.0, 0.0, 2.0), 20, True),
        "from_flight_control": ((19.0, -13.9, m + 1.7), (-14.0, -6.0, 0.5), 15, False),
        # What the game's camera shows from the pilot's eye: 84 degrees across a 16:9 picture.
        "pilot_eye": (eye, down(0.0), kit.GAME_LENS, False),
        "pilot_eye_down": (eye, down(20.0), kit.GAME_LENS, False),
        "bridge": ((-12.0, 1.2, d + 1.75), (-5.0, 0.0, d + 1.0), 13, False),
        "bridge_back": ((-5.6, 1.3, d + 1.75), (-12.0, -0.6, d + 1.0), 13, False),
        "bridge_dash": ((SEAT_F - 0.9, SEAT_R, d + 1.95), (SEAT_F + 1.7, SEAT_R, d + 0.70), 22, False),
        "tower_landing": ((-13.2, 3.4, d + 1.7), (-21.0, 0.5, d + 1.0), 13, False),
        "tower_hall": ((-11.6, 3.4, c + 1.7), (-21.0, 0.0, c + 1.1), 13, False),
        "lobby_b": ((-11.6, 3.6, b + 1.7), (-21.0, 0.3, b + 1.1), 13, False),
        "lift_bridge": ((-17.4, 2.3, b + 1.6), (-22.0, 2.4, b + 1.2), 18, False),
        "lift_fwd": ((43.9, -10.6, 1.65), (46.2, -14.5, 1.2), 15, False),
        "lift_fwd_shut": ((43.9, -10.6, 1.65), (46.2, -14.5, 1.2), 15, False),
        "lift_car": ((45.7, -11.3, 1.6), (45.0, -15.5, 1.3), 13, False),
        "hall_port": ((18.0, -11.2, 1.7), (50.0, -11.6, 1.3), 14, False),
        "hall_stbd": ((56.0, 11.2, 1.7), (20.0, 11.6, 1.3), 14, False),
        "stairs": ((30.5, -17.3, 1.7), (37.0, -13.9, 2.7), 14, False),
        "stairs_m": ((41.4, -17.4, m + 1.7), (34.0, -14.5, m + 1.6), 13, False),
        "ready_room": ((28.4, -13.5, 1.7), (18.0, -17.0, 1.0), 13, False),
        "armoury": ((48.5, -13.5, 1.7), (56.5, -17.5, 1.1), 13, False),
        "workshop": ((31.0, 13.6, 1.7), (42.5, 17.5, 1.0), 13, False),
        "sick_bay": ((45.0, 13.6, 1.7), (56.5, 17.5, 1.0), 13, False),
        "flight_control": ((28.4, -17.4, m + 1.7), (18.5, -11.5, m + 1.0), 13, False),
        "gallery": ((29.9, -11.4, m + 1.7), (46.0, -11.6, m + 1.2), 14, False),
        "corridor_port": ((-55.0, -11.3, b + 1.7), (0.0, -11.6, b + 1.3), 14, False),
        "corridor_stbd": ((13.4, 11.3, b + 1.7), (-40.0, 11.6, b + 1.3), 14, False),
        "quarters": ((-26.6, -9.4, b + 1.7), (-45.0, -5.0, b + 1.0), 13, False),
        "pilots": ((-26.6, 9.4, b + 1.7), (-45.0, 5.0, b + 1.0), 13, False),
        "mess": ((11.4, -9.4, b + 1.7), (-7.0, -5.0, b + 1.0), 13, False),
        "cic": ((11.4, 9.4, b + 1.7), (-7.0, 5.0, b + 1.0), 13, False),
        "briefing": ((27.4, -9.4, b + 1.7), (15.0, -5.0, b + 1.0), 13, False),
        "engineering": ((-50.9, -9.0, b + 1.7), (-64.0, 5.0, b + 1.2), 12, False),
        "engineering_back": ((-65.4, 9.0, b + 1.75), (-52.0, -5.0, b + 1.2), 12, False),
        "collision": ((150.0, 105.0, 55.0), (0.0, 0.0, 3.0), 40, False),
        "collision_cut": ((0.0, 0.0, 200.0), (0.0, 0.0, 0.0), 40, False),
        "collision_cut_b": ((0.0, 0.0, 200.0), (0.0, 0.0, 0.0), 40, False),
        "collision_hangar": ((-66.0, 1.0, 6.0), (0.0, 0.0, 3.0), 16, False),
        "collision_ramp_hall": ((RAMP_F + 0.5, 4.0, 2.4), (RAMP_F, 19.0, -0.5), 14, False),
        # Landed: the gear down, the ramp lowered, the ground under her.
        "landed_starboard": ((132.0, 112.0, 24.0), (6.0, 6.0, 0.0), 40, True),
        "ramp_stowed": ((132.0, 112.0, 24.0), (6.0, 6.0, 0.0), 40, True),
        "ramp": ((52.0, 53.0, -6.4), (RAMP_F, 23.0, -2.6), 24, True),
        "ramp_shut_close": ((52.0, 53.0, -6.4), (RAMP_F, 23.0, -2.6), 24, True),
        "ramp_folding": ((62.0, 40.0, -4.0), (RAMP_F, 27.0, -1.5), 24, True),
        "ramp_folding_b": ((62.0, 40.0, -4.0), (RAMP_F, 27.0, -1.5), 24, True),
        "ramp_top": ((RAMP_F - 3.0, 26.0, 9.0), (RAMP_F, 32.0, -6.0), 20, True),
        "ramp_hall": ((RAMP_F + 1.2, 6.5, 1.7), (RAMP_F, 19.5, -0.6), 14, False),
        "ramp_hall_shut": ((RAMP_F + 1.2, 6.5, 1.7), (RAMP_F, 19.5, -0.6), 14, False),
        "ramp_hall_in": ((RAMP_F - 3.0, 18.2, 0.2), (RAMP_F, 9.0, 1.6), 14, False),
        "hall_from_nave": ((36.0, -3.5, 1.7), (RAMP_F - 0.5, 10.0, 2.3), 16, False),
        "gear": ((33.5, 29.0, -6.9), (43.5, 15.5, -5.6), 26, True),
        "gear_under": ((56.0, 2.0, -8.0), (44.0, 15.5, -5.0), 22, False),
        "gear_stowed": ((33.5, 29.0, -6.9), (43.5, 15.5, -5.6), 26, False),
        "under_landed": ((100.0, 70.0, -8.2), (0.0, 0.0, -5.0), 30, False),
    }
    shut = {"bow_shut": ("hangar_bow", "hangar_stern"), "stern_shut": ("hangar_bow", "hangar_stern"), "hangar_shut": ("hangar_bow", "hangar_stern"),
            "lift_fwd_shut": ("lift_fwd_door_a",)}
    # What the ramp and the gear are at in each view (1 down, 0 stowed): in flight unless named here.
    down = {"ramp": 1.0, "gear": 1.0}
    landed = {"landed_starboard": down, "ramp": down, "ramp_top": down, "ramp_hall": down, "ramp_hall_in": down, "hall_from_nave": down, "gear": down, "gear_under": down,
              "under_landed": down, "ramp_shut_close": {"ramp": 0.0, "gear": 1.0}, "ramp_folding": {"ramp": 0.42, "gear": 1.0}, "ramp_folding_b": {"ramp": 0.7, "gear": 1.0},
              "collision_ramp_hall": down}
    to_blender_space = Matrix(((0.0, -1.0, 0.0, 0.0), (-1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    cut_at = {"collision_cut": 2.9, "collision_cut_b": 12.3}
    unknown = [name for name in (views or []) if name not in all_views]
    if unknown:
        print("NOTE unknown views: " + ", ".join(unknown))
    for name, (cam, target, lens, shadows) in all_views.items():
        if views is not None and name not in views:
            continue
        camera.location = to_blender(cam)
        if name in ("top", "collision_cut", "collision_cut_b"):
            camera.rotation_euler = (0.0, 0.0, math.radians(90.0))      # straight down, nose to the left
        else:
            camera.rotation_euler = (to_blender(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera_data.lens = lens
        distance = (Vector(cam) - Vector(target)).length
        camera_data.clip_start = 0.05 if distance < 45.0 else distance / 60.0      # far views: keep the depth buffer sharp enough to tell plates from hull
        camera_data.clip_end = 1500.0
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
            cut = kit.build_collision_object("preview_cut", skip_tags=("ceiling",) if name in cut_at else ())
            if name in cut_at:                                           # lift the lid: nothing above this height
                bm = bmesh.new()
                bm.from_mesh(cut.data)
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > cut_at[name]], context="FACES")
                bm.to_mesh(cut.data)
                bm.free()
            shading.color_type = "MATERIAL"
        ship.hide_render = show_collision
        if collision is not None:
            collision.hide_render = True
        drives = {"ramp": 0.0, "gear": 0.0, **landed.get(name, {}), **{drive: 0.0 for drive in shut.get(name, ())}}
        placed_at = citadel_parts.part_matrices(drives)
        for part, (obj, part_collision) in part_objects.items():
            # (The collision pictures show what the game collides with: the hull's collision model, and of the parts the ramp's own leaves.)
            obj.hide_render = show_collision and not (part.startswith("ramp") and name in landed)
            part_collision.hide_render = True
            obj.matrix_world = to_blender_space @ placed_at[part] @ to_blender_space
        ground.hide_render = name not in landed or show_collision
        for obj in on_ground:
            obj.hide_render = landed.get(name) is not down or show_collision
        for obj in people + turrets:
            obj.hide_render = show_collision
        for k, obj in enumerate(parked):
            obj.hide_render = show_collision or name.startswith("wear") or name == "hangar_empty"
        if launching:
            launching.hide_render = name != "launch"
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
        if cut is not None:
            bpy.data.objects.remove(cut)
    ship.hide_render = False
    for part, (obj, part_collision) in part_objects.items():
        obj.matrix_world = Matrix.Identity(4)
    for obj in helpers + parked + turrets + ([launching] if launching else []):
        bpy.data.objects.remove(obj)


# ----------------------------------------------------------------------------------------------
# Main.
# ----------------------------------------------------------------------------------------------

def export_glb(obj, path, colours):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True,
                              export_apply=True, export_image_format="NONE", export_yup=True, export_normals=True,
                              export_texcoords=True, export_materials="EXPORT", export_vertex_color="ACTIVE" if colours else "NONE",
                              export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
    if colours:
        strip_block_letters.finish(path)


def build_parts():
    """Every moving part as a mesh of its own (and its collision mesh), built after the ship."""
    import citadel_parts
    built, info = {}, {}
    saved_colliders = list(kit.COLLIDERS)
    for name, part in citadel_parts.PARTS.items():
        kit.COLLIDERS.clear()
        lights = len(kit.LIGHTS)
        with kit.section("part_" + name):
            part["build"]()
        del kit.LIGHTS[lights:]
        obj, _ = kit.finish_buckets("part_" + name)
        kit.box_project_uvs(obj.data)
        kit.bake_wear(obj, rays=False)
        if "group" in obj.data.attributes:
            obj.data.attributes.remove(obj.data.attributes["group"])
        obj.data.calc_loop_triangles()
        part_collision = kit.build_collision_object("part_" + name + "_collision")
        built[name] = (obj, part_collision)
        info[name] = {"triangles": len(obj.data.loop_triangles)}
    kit.COLLIDERS[:] = saved_colliders
    return built, info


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

    import citadel_hull
    import citadel_rooms
    import citadel_parts
    import citadel_fitout
    import citadel_turret
    import citadel_checks

    # Build the capital-class naval turret first (two standalone meshes: turret_base.glb and turret_guns.glb).
    turret_objects, turret_info = [], {}
    if "hull" in parts:
        turret_objects, turret_info = citadel_turret.build_models(out_dir, export="--no-export" not in arguments, wear="--no-wear" not in arguments)
        kit.reset()

    if "hull" in parts:
        citadel_hull.build_hull()
    if "rooms" in parts:
        citadel_rooms.build_rooms()
        citadel_parts.build_lifts()
    if "fitout" in parts:
        citadel_fitout.build_fitout()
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
    part_objects, part_info = build_parts() if "rooms" in parts else ({}, {})
    print("PARTS " + json.dumps(part_info))

    report = None
    if whole:
        report = citadel_checks.make_report(ship, collision, triangles, collision_triangles, wear, part_info, part_objects, run_checks="--no-checks" not in arguments)
        if report and turret_info:
            report.setdefault("files", {})["turret_base"] = "turret_base.glb"
            report["files"]["turret_guns"] = "turret_guns.glb"
            report["turret_model"] = turret_info
    if "group" in ship.data.attributes:
        ship.data.attributes.remove(ship.data.attributes["group"])
    if "--no-export" not in arguments and whole:
        export_glb(ship, os.path.join(out_dir, "ship.glb"), True)
        if collision:
            export_glb(collision, os.path.join(out_dir, "ship_collision.glb"), False)
        for name, (obj, part_collision) in part_objects.items():
            export_glb(obj, os.path.join(out_dir, f"part_{name}.glb"), True)
            export_glb(part_collision, os.path.join(out_dir, f"part_{name}_collision.glb"), False)
        if report:
            with open(os.path.join(out_dir, "report.json"), "w") as handle:
                json.dump(report, handle, indent=2)
            print("REPORT written")
    if views != ["none"]:
        render_previews(out_dir, views, ship, collision, part_objects, turret_objects=turret_objects)
    print(f"DONE in {time.time() - started:.1f} s")


main()
