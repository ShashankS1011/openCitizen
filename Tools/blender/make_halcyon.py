"""Builds the Halcyon, a corvette-sized multi-crew ship with a full walkable interior, from code
with headless Blender. Nothing is hand-modelled; it is put together the way the Wyvern is
(make_ship_v3.py) and its rooms the way the station's hall is (station_hall.py).

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_halcyon.py -- out_dir [options]

    options:  --views front,bridge    render only these previews (default: all; "none" for none)
              --no-export             skip the glb files and report.json (quick look while iterating)
              --no-wear               skip the slow part of the Wear colour bake
              --no-checks             skip the walk / view / enclosure checks
              --parts hull,outside,rooms,fitout   build only some of the ship (quick look while iterating;
                                      checks, export and the report need all of it)

Writes ship.glb, ship_collision.glb, part_<name>.glb, turret_base.glb, turret_guns.glb, report.json
and preview_*.png into out_dir.

The ship
--------
The Halcyon is named for the kingfisher and built like one: the bridge is a glazed head carried
forward of the breast on a neck, with no nose at all: the wrap-round windscreen is the front of the
ship, over a plain rounded chin that the plating and the cheek stripe run round; the body is a deep
keeled hull two decks high, like a flying boat's; the engine house is a broad block across the top
of the stern with four engines in a row; under it the keel sweeps up, and the cargo ramp comes
down out of that upswept underside. Stub sponsons low on the keel carry the main landing gear.
One turret ring on the spine, one under the keel; two fixed guns on the flanks of the breast.

* Ship space, metres: F forward, R right, U up. The origin is on the centreline on the MAIN DECK
  (the upper deck: bridge, avionics passage, crew quarters, midships hall, engine room), whose
  floor is U = 0. The lower deck (gunnery, cargo bay) is U = -3.1. Landed, the feet stand on
  U = -gear_m. In Blender the nose points along -Y and up is +Z: ship (f, r, u) is Blender
  (-r, -f, u), exactly as for the Wyvern, and the glb is exported the same way.
* halcyon_plan.py holds the deck plan; halcyon_kit.py is the toolkit (the station's kit with the
  ship's slots, and the Wyvern's lofts, plates, displays and seats borrowed by name);
  halcyon_hull.py builds the shell, plating, glazing and markings; halcyon_outside.py the engines,
  sponsons, gear, ramp, spine, turret rings and guns; halcyon_rooms.py lines the rooms (floors,
  walls, doors, stairs); halcyon_fitout.py fits them out (halcyon_bridge.py, halcyon_engineering.py,
  halcyon_living.py, with halcyon_props.py for what they share); halcyon_turret.py builds the two
  turret models; halcyon_checks.py walks the result and writes the report.
* The hull is one shell with thickness (outer skin, inner skin, joined round the bridge glazing
  and the ramp well). Every room but the bridge is a lined box inside it; the bridge is the inside
  of the head itself. Doors are open doorways in bulkheads square to F, their leaves slid away.
* Material slots, the box-projected UV map (1 UV unit = 1 m), the "Wear" vertex colours and the
  three flight displays (display_left / display_centre / display_right, each one flat rectangle
  with 0..1 UVs) follow the Wyvern exactly.
* The collision model (ship_collision.glb) is built alongside from the simple solids the builders
  record: the outer skin thinned out, and the floors, walls, stairs, ramp and big machinery.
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
import halcyon_kit as kit                                       # noqa: E402
from halcyon_kit import to_blender                              # noqa: E402
from halcyon_plan import *                                      # noqa: E402,F403
import halcyon_hull                                             # noqa: E402

ALL_PARTS = ["hull", "outside", "rooms", "fitout"]
SHIP_TO_BLENDER = Matrix(((0.0, -1.0, 0.0, 0.0), (-1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def part_matrices(motions, drives):
    """Ship-space transform for each moving part at `drives` (0 = stowed, 1 = deployed).
    Matches SpaceShipParts.cpp and make_ship_v3.py."""
    done = {}

    def solve(name):
        if name in done:
            return done[name]
        spec = motions[name]
        parent = solve(spec["parent"]) if "parent" in spec else Matrix.Identity(4)
        drive = drives.get(spec["drive"], 1.0)
        lo, hi = spec["window"]
        amount = 1.0 - smoothstep((drive - lo) / max(hi - lo, 1e-6))
        if "aim" in spec:
            start = Vector(spec["aim"]["from"])
            end = parent @ Vector(spec["aim"]["to"])
            delta = end - start
            length = delta.length
            x = delta / max(length, 1e-6)
            y = Vector((0.0, 0.0, 1.0)).cross(x)
            y = y.normalized() if y.length > 1e-6 else Vector((0.0, 1.0, 0.0))
            z = x.cross(y)
            deployed_len = (Vector(spec["aim"]["to"]) - start).length
            scale = length / max(deployed_len, 1e-6)
            done[name] = Matrix(((x[0] * scale, y[0], z[0], start[0]),
                                 (x[1] * scale, y[1], z[1], start[1]),
                                 (x[2] * scale, y[2], z[2], start[2]),
                                 (0.0, 0.0, 0.0, 1.0)))
            return done[name]
        if spec.get("level"):
            pivot = Vector(spec["pivot"])
            done[name] = Matrix.Translation((parent @ pivot) - pivot)
            return done[name]
        local = Matrix.Identity(4)
        for turn in spec.get("turns", ()):
            pivot = Vector(turn["pivot"])
            rot = Matrix.Rotation(math.radians(turn["deg"] * amount), 4, Vector(turn["axis"]).normalized())
            local = Matrix.Translation(pivot) @ rot @ Matrix.Translation(-pivot) @ local
        if "slide" in spec:
            local = Matrix.Translation(Vector(spec["slide"]) * amount) @ local
        done[name] = parent @ local
        return done[name]

    for name in motions:
        solve(name)
    return done


def build_moving_parts(outside, shell):
    """Builds every moving part (retractable gear legs, feet, bay doors, and folding aft ramp)
    into its own mesh object, deployed. Colliders are suppressed so static ship_collision.glb
    never contains moving gear or ramp geometry."""
    objects, motions, frames, total_tris = {}, {}, {}, 0
    saved_colliders = list(kit.COLLIDERS)
    try:
        for name, spec in outside.moving_parts(shell).items():
            kit.COLLIDERS.clear()
            with kit.section("part_" + name):
                spec["build"]()
            obj, _ = kit.finish_buckets("part_" + name)
            kit.box_project_uvs(obj.data)
            kit.bake_wear(obj, rays=False)
            obj.data.calc_loop_triangles()
            total_tris += len(obj.data.loop_triangles)
            objects[name] = obj
            motions[name] = spec["motion"]
            frames[name] = spec.get("frame", Matrix.Identity(4))
    finally:
        kit.COLLIDERS[:] = saved_colliders
    return objects, motions, frames, total_tris


def joined_copy(name, base, extras, frames):
    """Temporary copy of `base` joined with `extras` (each baked into deployed ship space) so
    checks see the whole landed ship and deployed ramp."""
    copies = []
    for obj, xform in [(base, Matrix.Identity(4))] + [(extras[k], SHIP_TO_BLENDER @ frames[k] @ SHIP_TO_BLENDER) for k in extras]:
        copy = obj.copy()
        copy.data = obj.data.copy()
        if xform != Matrix.Identity(4):
            copy.data.transform(xform)
        copy.matrix_world = Matrix.Identity(4)
        bpy.context.scene.collection.objects.link(copy)
        copies.append(copy)
    bpy.ops.object.select_all(action="DESELECT")
    for copy in copies:
        copy.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    if len(copies) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    joined.data.name = name
    return joined


def export_glb(obj, path, colours=True):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True,
                              export_apply=True, export_image_format="NONE", export_yup=True, export_normals=True,
                              export_texcoords=True, export_materials="EXPORT",
                              export_vertex_color="ACTIVE" if colours else "NONE",
                              export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
    if colours:
        strip_block_letters.finish(path)


def option(arguments, name, default=None):
    return arguments[arguments.index(name) + 1] if name in arguments else default


def optional(module_name):
    """Imports a builder module if it exists yet."""
    try:
        return __import__(module_name)
    except ModuleNotFoundError as error:
        if error.name != module_name:
            raise
        return None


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


def render_previews(out_dir, views, ship, collision, extras):
    scene = bpy.context.scene
    helpers = []
    for slot, letter in (("display_left", "L"), ("display_centre", "C"), ("display_right", "R")):
        if slot in bpy.data.materials:
            kit.test_card(bpy.data.materials[slot], letter)
    ground_mesh = bpy.data.meshes.new("preview_ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=220.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -GEAR - 0.004))
    bm.to_mesh(ground_mesh)
    bm.free()
    ground_mesh.materials.append(preview_material("preview_ground", (0.36, 0.37, 0.39)))
    ground = bpy.data.objects.new("preview_ground", ground_mesh)
    scene.collection.objects.link(ground)
    helpers.append(ground)
    person = preview_material("preview_person", (0.95, 0.45, 0.10))
    people = [add_person(point, facing, person) for point, facing in extras.get("people", [])]
    helpers += people
    turrets = extras.get("turrets", [])
    moving = list(extras.get("parts", {}).values())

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
    down = lambda deg: (eye[0] + 5.0 * math.cos(math.radians(deg)), 0.0, eye[2] - 5.0 * math.sin(math.radians(deg)))
    lower = DECK_LOWER
    all_views = {
        # name: (camera position, look-at point, lens in mm, shadows)
        "front": ((44.0, 27.0, 9.0), (1.5, 0.0, -1.2), 42, True),
        "front_low": ((40.0, -19.0, -3.6), (3.0, 0.0, -0.6), 36, True),
        "front_on": ((75.0, 0.0, 1.0), (0.0, 0.0, -0.6), 70, True),
        "side": ((1.5, 95.0, -0.5), (1.5, 0.0, -0.5), 62, True),
        "top": ((1.5, 0.0, 95.0), (1.5, 0.0, 0.0), 58, True),
        "rear": ((-46.0, 15.0, 2.0), (-4.0, 0.0, -0.8), 36, True),
        "rear_high": ((-42.0, 27.0, 15.0), (-3.0, 0.0, -0.5), 42, True),
        "rear_low": ((-36.0, -9.0, -3.9), (-8.0, 0.0, -1.0), 30, True),
        "rear_on": ((-75.0, 0.0, 0.5), (0.0, 0.0, -0.6), 70, True),
        "under": ((22.0, 15.0, -4.6), (0.0, 1.0, -2.6), 24, False),
        "head": ((30.0, 9.5, 5.0), (17.5, 0.0, 0.9), 45, True),
        "head_side": ((18.0, 16.0, 2.2), (17.0, 0.0, 0.9), 40, True),
        "nose": ((25.4, 3.6, 1.3), (20.3, 0.0, 0.1), 45, False),         # (the chin: the ship has no nose)
        "breast": ((19.0, 12.0, -3.2), (7.5, 0.0, -1.6), 35, True),
        "engines": ((-33.0, 9.0, 5.5), (-19.0, 0.0, 1.0), 38, True),
        "house": ((-10.0, 22.0, 9.0), (-12.0, 2.0, 1.5), 38, True),
        "ramp": ((-29.0, 7.5, -3.0), (-13.0, 0.0, -2.6), 30, True),
        "gear": ((3.0, 15.5, -3.9), (-7.5, 5.2, -4.0), 38, True),
        "nose_gear": ((13.5, 6.0, -4.2), (6.2, 0.0, -3.9), 38, True),
        "spine": ((6.0, 9.0, 8.5), (-4.5, 0.0, 3.4), 40, True),
        "wear": ((44.0, 27.0, 9.0), (1.5, 0.0, -1.2), 42, False),
        "wear_close": ((27.0, 9.0, 4.5), (17.0, 0.5, 0.8), 50, False),
        "wear_engine": ((-33.0, 9.0, 5.5), (-19.0, 0.0, 1.0), 38, False),
        # What the game's camera shows from the pilot's eye: 84 degrees across a 16:9 picture.
        "pilot_eye": (eye, down(0.0), kit.GAME_LENS, False),
        "pilot_eye_down": (eye, down(20.0), kit.GAME_LENS, False),
        "bridge": ((13.5, 0.0, 1.7), (20.0, 0.0, 0.9), 14, False),
        "bridge_back": ((19.0, 0.6, 1.75), (13.0, -0.4, 1.0), 14, False),
        "bridge_dash": ((17.3, 0.0, 1.95), (19.9, 0.0, 0.70), 22, False),
        "bridge_stations": ((17.0, 0.0, 1.75), (14.5, 1.2, 0.9), 15, False),
        "avionics": ((8.9, 0.3, 1.7), (12.7, 0.0, 1.2), 14, False),
        "avionics_back": ((12.4, -0.3, 1.7), (8.6, 0.2, 1.2), 14, False),
        "quarters": ((1.7, 0.0, 1.7), (8.3, 0.0, 1.1), 13, False),
        "quarters_back": ((7.9, 0.5, 1.7), (1.3, -0.6, 1.0), 13, False),
        "quarters_bunks": ((5.0, 1.6, 1.7), (4.8, -3.0, 1.0), 14, False),
        "hall": ((-8.5, 0.6, 1.7), (1.0, 0.0, 1.1), 13, False),
        "hall_back": ((0.6, 0.6, 1.7), (-8.9, -0.6, 1.0), 13, False),
        "hall_gunner": ((-4.5, -1.0, 1.7), (-4.5, 3.0, 1.1), 14, False),
        "stairs_down": ((-1.2, -1.2, 1.7), (-6.0, -2.1, -1.6), 14, False),
        "engineering": ((-9.6, 0.0, 1.7), (-16.2, 0.0, 1.2), 12, False),
        "engineering_port": ((-9.7, 6.2, 1.75), (-15.5, -6.0, 1.0), 13, False),
        "engineering_starboard": ((-9.7, -6.2, 1.75), (-15.5, 6.0, 1.0), 13, False),
        "engineering_back": ((-15.6, 1.2, 1.75), (-9.2, -1.5, 1.1), 12, False),
        "reactor": ((-10.2, 2.4, 1.7), (-12.7, 0.0, 1.2), 18, False),
        "shield": ((-11.6, -2.6, 1.6), (-12.8, -6.6, 1.1), 18, False),
        "jump": ((-11.2, 2.6, 1.6), (-12.9, 6.6, 1.0), 18, False),
        "couplings": ((-13.0, 5.0, 1.6), (-16.2, 1.8, 1.2), 16, False),
        "cooler": ((-12.2, -2.6, 1.6), (-9.3, -4.8, 1.1), 18, False),
        "life_support": ((-12.2, 2.6, 1.6), (-9.3, 4.8, 1.0), 18, False),
        "fuel": ((-14.3, 1.9, 1.6), (-16.2, 0.0, 1.1), 17, False),
        "cargo": ((-11.6, 0.0, lower + 1.7), (-1.5, 0.0, lower + 1.1), 13, False),
        "cargo_back": ((-1.9, 0.8, lower + 1.7), (-17.0, -0.5, lower + 0.6), 13, False),
        "cargo_stairs": ((-10.2, 0.6, lower + 1.7), (-4.0, -2.4, lower + 1.4), 15, False),
        "gunnery": ((-0.9, -0.5, lower + 1.7), (4.5, 0.3, lower + 1.1), 13, False),
        "gunnery_back": ((4.2, -0.8, lower + 1.7), (-1.2, 0.8, lower + 1.0), 13, False),
        "ramp_up": ((-20.0, 0.4, -GEAR + 1.7), (-9.0, 0.0, lower + 1.2), 16, False),
        "turret": ((-0.5, 5.0, 6.0), (-4.5, 0.0, 4.6), 45, True),
        "turret_ventral": ((7.0, 5.0, -4.5), (1.4, 0.0, -4.4), 40, True),
        "collision": ((44.0, 27.0, 9.0), (1.5, 0.0, -1.2), 42, False),
        "collision_cut": ((1.5, 40.0, 60.0), (1.5, 0.0, -1.5), 50, False),
        "collision_under": ((-34.0, -12.0, -4.2), (-8.0, 0.0, -1.5), 28, False),
    }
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
        camera_data.clip_end = 600.0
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
            cut = kit.build_collision_object("preview_cut", skip_tags=("exterior", "ceiling") if name == "collision_cut" else ())
            shading.color_type = "MATERIAL"
        ship.hide_render = show_collision
        if collision is not None:
            collision.hide_render = True
        for obj in people + turrets + moving:
            obj.hide_render = show_collision
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
        if cut is not None:
            bpy.data.objects.remove(cut)
    ship.hide_render = False
    for obj in moving:
        obj.hide_render = False
    for obj in helpers:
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

    outside = optional("halcyon_outside")
    rooms = optional("halcyon_rooms")
    fitout = optional("halcyon_fitout")
    turret = optional("halcyon_turret")
    checks = optional("halcyon_checks")

    # The two turret models first: each is its own little mesh.
    turret_objects, turret_info = [], {}
    if turret and "outside" in parts:
        turret_objects, turret_info = turret.build_models(out_dir, export="--no-export" not in arguments, wear="--no-wear" not in arguments)
        kit.reset()

    shell = halcyon_hull.build_hull(build="hull" in parts)
    if outside and "outside" in parts:
        outside.build_outside(shell)
    if rooms and "rooms" in parts:
        rooms.build_rooms(shell)
    if fitout and "fitout" in parts:
        fitout.build_fitout(shell)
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

    part_objects, motions, frames, part_triangles = {}, {}, {}, 0
    if outside and "outside" in parts:
        part_objects, motions, frames, part_triangles = build_moving_parts(outside, shell)
    total_triangles = triangles + part_triangles
    print(f"BUILT {total_triangles} triangles ({triangles} static + {part_triangles} moving in {len(part_objects)} parts), "
          f"{len(ship.data.vertices)} static vertices, collision {collision_triangles} triangles, "
          f"in {time.time() - started:.1f} s; wear per face corner {wear}")
    print("BUCKETS " + json.dumps(counts))

    report = None
    if checks and whole:
        check_ship = joined_copy("check_ship", ship, part_objects, frames) if part_objects else ship
        ramp_parts = {k: v for k, v in part_objects.items() if k in ("ramp_inner", "ramp_outer")}
        check_collision = joined_copy("check_collision", collision, ramp_parts, frames) if (collision and ramp_parts) else collision
        try:
            report = checks.make_report(check_ship, check_collision, shell, total_triangles, collision_triangles, wear, turret_info,
                                        run_checks="--no-checks" not in arguments)
        finally:
            if check_ship is not ship:
                mesh = check_ship.data
                bpy.data.objects.remove(check_ship, do_unlink=True)
                bpy.data.meshes.remove(mesh)
            if check_collision is not collision and check_collision is not None:
                mesh = check_collision.data
                bpy.data.objects.remove(check_collision, do_unlink=True)
                bpy.data.meshes.remove(mesh)

    if report and part_objects:
        stowed_mats = part_matrices(motions, {"gear": 0.0, "ramp": 0.0})
        lowest = min(v.co.z for v in ship.data.vertices)
        for name, obj in part_objects.items():
            m = SHIP_TO_BLENDER @ stowed_mats[name] @ SHIP_TO_BLENDER
            lowest = min(lowest, min((m @ v.co).z for v in obj.data.vertices))
        report["static_triangles"] = triangles
        report["belly_m"] = round(-lowest, 3)
        report["belly_note"] = "lowest point of the hull (and stowed parts) below the origin with gear and ramp retracted"
        report["parts"] = [{"name": n, "file": f"part_{n}.glb", **motions[n]} for n in part_objects]
        report["parts_note"] = ("moving parts modelled DEPLOYED; each part_<name>.glb is moved by its motion entry "
                                "as its drive runs from 1 (deployed) to 0 (stowed); ramp parts receive complex collision "
                                "at runtime from SpaceShipParts.cpp and are omitted from static ship_collision.glb")

    for obj in [ship] + list(part_objects.values()):
        if "group" in obj.data.attributes:
            obj.data.attributes.remove(obj.data.attributes["group"])
    if "--no-export" not in arguments and whole:
        export_glb(ship, os.path.join(out_dir, "ship.glb"), colours=True)
        if collision is not None:
            export_glb(collision, os.path.join(out_dir, "ship_collision.glb"), colours=False)
        for name, obj in part_objects.items():
            obj.matrix_world = Matrix.Identity(4)
            export_glb(obj, os.path.join(out_dir, f"part_{name}.glb"), colours=True)
        if report:
            with open(os.path.join(out_dir, "report.json"), "w") as handle:
                json.dump(report, handle, indent=2)
            print("REPORT written")

    for name, obj in part_objects.items():
        obj.matrix_world = SHIP_TO_BLENDER @ frames[name] @ SHIP_TO_BLENDER
    extras = {"people": [], "turrets": [], "parts": part_objects}
    if turret and turret_objects:
        extras["turrets"] = turret.place_for_preview(turret_objects)
    if rooms and "rooms" in parts:
        extras["people"] = [((RAMP_HINGE_F - RAMP_RUN - 1.2, 1.2, -GEAR), (1, 0, 0)), ((-3.0, 0.9, DECK_LOWER), (-1, 0, 0))]
    else:
        extras["people"] = [((RAMP_HINGE_F - RAMP_RUN - 1.2, 1.2, -GEAR), (1, 0, 0)), ((20.0, 6.0, -GEAR), (1, 0, 0))]
    if views != ["none"]:
        render_previews(out_dir, views, ship, collision, extras)
    print(f"DONE in {time.time() - started:.1f} s")


main()
