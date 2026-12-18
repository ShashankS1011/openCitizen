"""Builds Meridian, the Combine's capital on the green world: a spaceport of three terraced pads, a
concourse, a plaza and a cluster of towers inside a ring wall, from code with headless Blender.
Nothing is hand-modelled; it is put together the way the outpost is (make_outpost.py).

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_meridian.py -- out_dir [options]

    options:  --views street,top      render only these previews (default: all; "none" for none)
              --res 1280x720          preview size (default 1600x900)
              --cam name:f,r,u:f,r,u:lens   one more preview from an eye point to a target (may be repeated)
              --only towers,port      build only these parts: port, concourse, towers, plaza, grounds, lobby (no report or export)
              --no-export             skip meridian.glb, meridian_collision.glb and report.json
              --no-wear               skip the slow part of the Wear colour bake
              --no-checks             skip the walk and collision checks
              --no-ship               leave the landed ships and the people out of the previews

Writes meridian.glb, meridian_collision.glb, report.json and preview_*.png into out_dir.
(A preview with "collision" in its name shows the collision model, one with "wear" the Wear colours;
the lobby's are preview_lobby_*.png, among them lobby_night and lobby_night_mezzanine by lamplight.)

How Meridian is put together
----------------------------
* Meridian space, metres: F forward (north), R right (east), U up. The game flattens the ground to
  the plane U = 0 over a disc (report: site_radius_m) and draws it; the model has no ground. Ground
  paving has its top at U = +0.06 as at the outpost; the pads stand on terraces 1.2, 2.4 and 3.6 m
  high, reached by ramps (1 in 10) and stairs. In Blender forward is -Y and up is +Z: (f, r, u) is
  Blender (-r, -f, u), exactly as for the ship and the outpost, and the glb is exported the same way.
* meridian_plan.py is the plan as data. meridian_kit.py is the toolkit; meridian_parts.py the street
  furniture; meridian_port.py the terraces, pads and port buildings; meridian_concourse.py the
  public hall; meridian_towers.py the towers and skywalks; meridian_lobby.py the lobby of the
  Combine's tower (the hole it stands in is cut out of the podium in meridian_towers.py; it is
  built last so its people come last in the report); meridian_plaza.py the plaza, streets,
  transit tube and ring wall; meridian_grounds.py the shop blocks, parks, solar field, antenna farm
  and approach lights; meridian_checks.py the ray-cast checks (can people walk where they are meant
  to, is every pad clear, does the collision model agree with what is drawn); meridian_report.py
  the report. This file runs them and renders the previews.
* The collision model is built alongside from the simple solids the builders record.
"""

import json
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh                                                    # noqa: E402
import bpy                                                      # noqa: E402
from mathutils import Vector                                    # noqa: E402

import meridian_kit as kit                                      # noqa: E402
import meridian_plan as plan                                    # noqa: E402
from meridian_kit import TOP, to_blender                        # noqa: E402

NAME = "meridian"
PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHIP_GLB = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v3", "ship.glb")
SHIP_GEAR = 1.5
EYE = 1.7
GAME_LENS = 18.0 / math.tan(math.radians(84.0 / 2.0))           # the game's 84 degree view on Blender's 36 mm sensor
APPROACH = (-950.0, 0.0, 230.0)


def option(arguments, name, default=None):
    return arguments[arguments.index(name) + 1] if name in arguments else default


def options(arguments, name):
    return [arguments[i + 1] for i, a in enumerate(arguments) if a == name]


def rng_of(seed):
    return random.Random(seed)


def build(only):
    def wanted(part):
        return only is None or part in only

    if wanted("port"):
        import meridian_port
        meridian_port.build_port(rng_of)
    if wanted("concourse"):
        import meridian_concourse
        meridian_concourse.build_concourse(rng_of)
    if wanted("towers"):
        import meridian_towers
        meridian_towers.build_towers(rng_of)
    if wanted("plaza"):
        import meridian_plaza
        meridian_plaza.build_plaza(rng_of)
    if wanted("grounds"):
        import meridian_grounds
        meridian_grounds.build_grounds(rng_of)
    if wanted("lobby"):                                         # last: its people must come after everybody else's in the report
        import meridian_lobby
        meridian_lobby.build_lobby(rng_of)


# ----------------------------------------------------------------------------------------------
# Previews.
# ----------------------------------------------------------------------------------------------

def preview_material(name, colour):
    found = bpy.data.materials.new(name)
    found.diffuse_color = (*colour, 1.0)
    return found


def add_person(point, facing, material, pose="stand"):
    """A 1.8 m figure for scale (previews only)."""
    bm = bmesh.new()
    f = Vector((facing[0], facing[1], 0.0)).normalized()
    side = Vector((-f[1], f[0], 0.0))
    lift = 0.0 if pose != "sit" else -0.35
    for lo, hi in (((-0.11, -0.19, 0.0), (0.11, -0.03, 0.86)), ((-0.11, 0.03, 0.0), (0.11, 0.19, 0.86)), ((-0.13, -0.22, 0.86), (0.13, 0.22, 1.50)),
                   ((-0.07, -0.30, 0.90), (0.07, -0.22, 1.46)), ((-0.07, 0.22, 0.90), (0.07, 0.30, 1.46)), ((-0.10, -0.10, 1.55), (0.12, 0.10, 1.80))):
        verts = []
        for x in (lo[0], hi[0]):
            for y in (lo[1], hi[1]):
                for z in (lo[2], hi[2]):
                    verts.append(bm.verts.new(to_blender(Vector(point) + f * x + side * y + Vector((0, 0, max(z + lift, 0.0) if z > 0 else 0.0)))))
        for face in kit.BOX_FACES:
            bm.faces.new([verts[i] for i in face])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("preview_person")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    obj = bpy.data.objects.new("preview_person", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def add_model(path, point, facing, scale=1.0):
    """A glb made by the ship's method, set down at `point` with its nose along `facing` (previews only)."""
    if not os.path.exists(path):
        return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    made = [o for o in bpy.data.objects if o not in before]
    for obj in made:
        if obj.parent is None:
            obj.rotation_mode = "XYZ"
            obj.rotation_euler = (0.0, 0.0, math.atan2(-facing[1], facing[0]))
            obj.location = to_blender(point)
            obj.scale = (scale, scale, scale)
    return made


def pad_top(pad):
    return plan.TERRACES[pad["terrace"]]["top"]


def views_table():
    con = plan.CONCOURSE
    p1, p2, p3 = plan.PADS
    t1, t2, t3 = (pad_top(p) for p in plan.PADS)
    hall_u = TOP + 1.65
    mezz_u = plan.LOBBY["mezzanine_u"] + EYE
    return {
        # name: (camera position, look-at point, lens in mm, shadows)
        "aerial_s": ((-330.0, 0.0, 150.0), (20.0, 0.0, 40.0), 30, True),
        "aerial_se": ((-250.0, 250.0, 170.0), (10.0, 0.0, 35.0), 32, True),
        "aerial_nw": ((270.0, -240.0, 150.0), (20.0, 0.0, 40.0), 32, True),
        "aerial_ne": ((250.0, 230.0, 120.0), (20.0, 0.0, 45.0), 30, True),
        "aerial_w": ((0.0, -340.0, 110.0), (20.0, 0.0, 50.0), 30, True),
        "far": ((-1500.0, 500.0, 300.0), (0.0, 0.0, 70.0), 110, False),
        "top": ((0.0, 0.0, 600.0), (0.0, 0.0, 0.0), 0, False),
        "approach": (APPROACH, (p1["centre"][0] + 60.0, 0.0, 30.0), 135, False),
        "approach_pad_1": ((-300.0, 0.0, 70.0), (-60.0, 0.0, 15.0), 30, True),
        "approach_pad_2": ((-230.0, -150.0, 60.0), (-70.0, -60.0, 12.0), 30, True),
        "approach_pad_3": ((-230.0, 150.0, 60.0), (-70.0, 60.0, 12.0), 30, True),
        "port_high": ((-150.0, -40.0, 60.0), (-60.0, 20.0, 6.0), 26, True),
        "pad_1_eye": ((-70.0, 2.0, t1 + EYE), (-30.0, 0.0, 16.0), GAME_LENS, True),
        "pad_1_ship": ((-64.0, -22.0, t1 + EYE), (-100.0, 6.0, 9.0), GAME_LENS, True),
        "solar": ((-30.0, 108.0, TOP + EYE), (-70.0, 150.0, 2.0), GAME_LENS, True),
        "antenna_farm": ((-34.0, -112.0, TOP + EYE), (-70.0, -150.0, 12.0), GAME_LENS, True),
        "shops": ((55.0, -100.0, TOP + EYE), (70.0, -150.0, 6.0), GAME_LENS, True),
        "park_east": ((128.0, 98.0, TOP + EYE), (120.0, 126.0, 2.0), GAME_LENS, True),
        "park_west": ((122.0, -106.0, TOP + EYE), (122.0, -128.0, 2.5), GAME_LENS, True),
        "pad_1_edge": ((-60.0, -6.0, t1 + EYE), (-20.0, 4.0, 14.0), GAME_LENS, True),
        "pad_1_back": ((-62.0, 14.0, t1 + EYE), (-110.0, -10.0, 4.0), GAME_LENS, True),
        "pad_2_eye": ((p2["centre"][0] + plan.SHIP_RAMP_FOOT + 1.5, p2["centre"][1] + 1.0, t2 + EYE), (-30.0, -40.0, 20.0), GAME_LENS, True),
        "pad_3_eye": ((p3["centre"][0] + plan.SHIP_RAMP_FOOT + 1.5, p3["centre"][1] - 1.0, t3 + EYE), (-30.0, 40.0, 20.0), GAME_LENS, True),
        "pad_3_gear": ((-62.0, 62.0, t3 + EYE), (-80.0, 96.0, 4.0), GAME_LENS, True),
        "promenade": ((-45.0, -60.0, TOP + EYE), (-42.0, 10.0, 6.0), GAME_LENS, True),
        "promenade_stairs": ((-42.0, 3.0, TOP + EYE), (-70.0, -4.0, 3.0), GAME_LENS, True),
        "concourse_front": ((-48.0, -16.0, TOP + EYE), (-30.0, 6.0, 6.0), GAME_LENS, True),
        "hall_south": ((con["f"][1] - 2.0, 0.5, hall_u), (con["f"][0], -1.0, 3.2), 13, False),
        "hall_north": ((con["f"][0] + 2.0, -0.5, hall_u), (con["f"][1], 1.0, 3.2), 13, False),
        "hall_market": ((-27.0, 2.0, hall_u), (-30.0, -18.0, 2.0), 14, False),
        "hall_port_desk": ((-28.0, -2.0, hall_u), (-31.0, 18.0, 2.0), 14, False),
        "hall_bar": ((-22.0, 1.0, hall_u), (-17.0, -17.0, 1.6), 14, False),
        "hall_shipyard": ((-24.0, 3.0, hall_u), (-18.0, 18.0, 1.8), 14, False),
        "hall_ceiling": ((-34.0, -14.0, hall_u), (-18.0, 8.0, 9.5), 12, False),
        "hall_window": ((-30.0, 0.0, hall_u), (-60.0, 0.0, 3.0), 14, False),
        "plaza_south": ((-10.0, 2.0, TOP + EYE), (60.0, 0.0, 50.0), GAME_LENS, True),
        "plaza_pool": ((6.0, -12.0, TOP + EYE), (24.0, 2.0, 2.5), GAME_LENS, True),
        "plaza_back": ((48.0, 6.0, TOP + EYE), (-10.0, -2.0, 5.0), GAME_LENS, True),
        "plaza_high": ((-20.0, -50.0, 34.0), (30.0, 5.0, 2.0), 24, True),
        "hq_base": ((50.0, -10.0, TOP + EYE), (72.0, 2.0, 7.0), GAME_LENS, True),
        "hq_lobby": ((57.0, 4.0, TOP + EYE), (72.0, -3.0, 4.5), 16, True),
        "hq_up": ((40.0, 8.0, TOP + EYE), (90.0, 0.0, 130.0), 14, True),
        "hq_crown": ((40.0, -70.0, 190.0), (96.0, -4.0, 180.0), 30, True),
        "hq_flyby": ((60.0, -60.0, 110.0), (92.0, -8.0, 105.0), 22, True),
        "hq_mid": ((130.0, 60.0, 80.0), (96.0, 8.0, 84.0), 24, True),
        "avenue": ((57.0, -44.0, TOP + EYE), (57.0, 60.0, 14.0), GAME_LENS, True),
        "west_street": ((-8.0, -45.0, TOP + EYE), (80.0, -58.0, 22.0), GAME_LENS, True),
        "east_street": ((0.0, 44.0, TOP + EYE), (70.0, 70.0, 26.0), GAME_LENS, True),
        "exchange": ((34.0, -44.0, TOP + EYE), (22.0, -84.0, 34.0), 16, True),
        "exchange_flyby": ((60.0, -40.0, 70.0), (20.0, -84.0, 70.0), 24, True),
        "spindle": ((34.0, 44.0, TOP + EYE), (20.0, 84.0, 40.0), 16, True),
        "spindle_crown": ((-20.0, 40.0, 100.0), (20.0, 84.0, 86.0), 30, True),
        "north_towers": ((225.0, 95.0, 70.0), (160.0, 2.0, 22.0), 26, True),
        "slab_twins": ((150.0, 0.0, 70.0), (96.0, 0.0, 40.0), 16, True),
        "gate": ((57.0, 170.0, TOP + EYE), (57.0, 200.0, 3.0), GAME_LENS, True),
        "gate_out": ((54.0, 228.0, 6.0), (57.0, 190.0, 6.0), 22, True),
        "tube": ((30.0, -40.0, TOP + EYE), (70.0, -54.0, 14.0), 16, True),
        "station": ((-45.0, -30.0, TOP + EYE), (-25.0, -52.0, 9.0), 16, True),
        "control_tower": ((-46.0, 20.0, TOP + EYE), (-25.0, 52.0, 30.0), 16, True),
        "wear": ((-48.0, -16.0, TOP + EYE), (-30.0, 6.0, 6.0), GAME_LENS, False),
        "wear_hall": ((con["f"][1] - 2.0, 0.5, hall_u), (con["f"][0], -1.0, 3.2), 13, False),
        "wear_port": ((-150.0, -40.0, 60.0), (-60.0, 20.0, 6.0), 26, False),
        "collision": ((-250.0, 250.0, 170.0), (10.0, 0.0, 35.0), 32, True),
        "collision_port": ((-150.0, -40.0, 60.0), (-60.0, 20.0, 6.0), 26, True),
        "collision_hall": ((con["f"][1] - 2.0, 0.5, hall_u), (con["f"][0], -1.0, 3.2), 13, True),
        # The Combine's lobby (a name with "collision" in it shows the collision model).
        "lobby_door": ((51.0, 4.0, TOP + EYE), (66.0, 0.0, 4.2), 15, True),
        "lobby_inside": ((65.3, 0.6, TOP + EYE), (83.0, 0.0, 3.7), 12, False),
        "lobby_mezzanine": ((85.4, -3.0, mezz_u), (64.0, 1.0, 1.4), 12, False),
        "lobby_reception": ((74.4, 4.8, TOP + EYE), (80.6, -0.6, 1.3), 14, False),
        "lobby_brokerage": ((75.2, -6.0, TOP + EYE), (77.7, -13.0, 1.9), 14, False),
        "lobby_stair": ((71.4, 7.4, TOP + EYE), (80.0, 12.6, 3.0), 13, False),
        "lobby_lounge": ((70.6, -5.6, TOP + EYE), (66.6, -11.4, 0.8), 14, False),
        "lobby_gallery": ((90.2, 12.2, mezz_u), (84.0, -9.0, 4.9), 12, False),
        "lobby_lifts": ((85.2, 9.6, TOP + EYE), (92.0, -5.0, 1.6), 13, False),
        "lobby_out": ((77.4, 4.2, TOP + EYE), (62.0, -1.6, 3.0), 13, False),
        "lobby_under_gallery": ((84.0, -5.0, TOP + EYE), (92.0, 9.0, 1.5), 12, False),
        "lobby_wear": ((65.3, 0.6, TOP + EYE), (83.0, 0.0, 3.7), 12, False),
        "lobby_collision": ((65.3, 3.0, 3.2), (86.0, -1.0, 2.6), 11, False),
        "lobby_collision_high": ((66.0, -11.0, 9.6), (84.0, 6.0, 1.0), 11, False),
        "lobby_collision_door": ((54.0, 5.0, 2.6), (66.0, 0.0, 3.0), 15, False),
    }


NIGHT_VIEWS = {
    "night": ((-250.0, 250.0, 170.0), (10.0, 0.0, 35.0), 32),
    "night_approach": ((-300.0, 0.0, 70.0), (-60.0, 0.0, 15.0), 30),
    "night_plaza": ((-10.0, 2.0, TOP + EYE), (60.0, 0.0, 50.0), GAME_LENS),
    "night_promenade": ((-48.0, -16.0, TOP + EYE), (-30.0, 6.0, 6.0), GAME_LENS),
    "night_hall": ((plan.CONCOURSE["f"][1] - 2.0, 0.5, TOP + 1.65), (plan.CONCOURSE["f"][0], -1.0, 3.2), 13),
    "lobby_night": ((65.3, 0.6, TOP + EYE), (83.0, 0.0, 3.7), 12),
    "lobby_night_mezzanine": ((85.4, -3.0, plan.LOBBY["mezzanine_u"] + EYE), (64.0, 1.0, 1.4), 12),
}


def render_previews(out_dir, views, extra_views, size, model, collision, extras):
    scene = bpy.context.scene
    helpers = []
    ground_mesh = bpy.data.meshes.new("preview_ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=6000.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -0.001))
    bm.to_mesh(ground_mesh)
    bm.free()
    ground_mesh.materials.append(preview_material("preview_ground", (0.20, 0.27, 0.12)))
    ground = bpy.data.objects.new("preview_ground", ground_mesh)
    scene.collection.objects.link(ground)
    helpers.append(ground)
    people = []
    if extras:
        person = preview_material("preview_person", (0.30, 0.36, 0.55))
        for spot in kit.NPC_SPOTS:
            people.append(add_person(spot["point"], spot["facing"], person, spot["pose"]))
        helpers += people
        p1, p2, p3 = plan.PADS
        helpers += add_model(SHIP_GLB, (p2["centre"][0], p2["centre"][1], pad_top(p2) + SHIP_GEAR), p2["nose"])
        helpers += add_model(SHIP_GLB, (p1["centre"][0], p1["centre"][1], pad_top(p1) + SHIP_GEAR * 2.6), p1["nose"], scale=2.6)

    world_data = bpy.data.worlds.new("World")
    world_data.color = (0.55, 0.66, 0.80)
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
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.view_settings.view_transform = "Standard"

    table = views_table()
    table.update(extra_views)
    for name, (eye, target, lens, shadows) in table.items():
        if views is not None and name not in views and name not in extra_views:
            continue
        show_collision = "collision" in name
        collision.hide_render = not show_collision
        model.hide_render = show_collision
        for helper in helpers:
            helper.hide_render = show_collision and helper is not ground
        for person in people:
            person.hide_render = show_collision or "wear" in name
        camera.location = to_blender(eye)
        if name == "top":
            camera_data.type = "ORTHO"
            camera_data.ortho_scale = 2.0 * plan.SITE_RADIUS * 16.0 / 9.0 + 20.0
            camera.rotation_euler = (0.0, 0.0, math.pi)        # straight down, north at the top, east to the right
        else:
            camera_data.type = "PERSP"
            camera.rotation_euler = (to_blender(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
            camera_data.lens = lens
        camera_data.clip_start = 0.05 if eye[2] < 20.0 else 1.0
        camera_data.clip_end = 9000.0
        shading.show_shadows = shadows
        shading.shadow_intensity = 0.35
        scene.display.light_direction = (-0.35, 0.50, 0.80) if eye[0] < 20.0 else (0.35, -0.45, 0.82)
        shading.color_type = "VERTEX" if "wear" in name else "MATERIAL"
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    collision.hide_render = True
    model.hide_render = False
    if views is None or any(name in views for name in NIGHT_VIEWS):
        try:
            render_night(out_dir, views, camera, camera_data, people)
        except Exception as error:                      # the night view is a bonus: never fail the build for it
            print(f"NIGHT VIEW SKIPPED: {error!r}")
    for helper in helpers:
        bpy.data.objects.remove(helper)


def render_night(out_dir, views, camera, camera_data, people):
    """A look at the lights: the glowing slots emit, and one point lamp stands at each entry of `lights`."""
    scene = bpy.context.scene
    engines = [item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    for material in bpy.data.materials:
        surface = kit.SURFACES.get(material.name)
        colour = material.diffuse_color[:3]
        material.use_nodes = True
        tree = material.node_tree
        tree.nodes.clear()
        out = tree.nodes.new("ShaderNodeOutputMaterial")
        shader = tree.nodes.new("ShaderNodeBsdfPrincipled")
        shader.inputs["Base Color"].default_value = (*colour, 1.0)
        shader.inputs["Roughness"].default_value = surface[3] if surface else 0.8
        shader.inputs["Metallic"].default_value = surface[2] if surface else 0.0
        if material.name == "glass":
            shader.inputs["Alpha"].default_value = 0.25
            try:
                material.surface_render_method = "BLENDED"
            except Exception:
                pass
        if surface and surface[4]:
            glow = surface[4]
            peak = max(glow)
            shader.inputs["Emission Color"].default_value = (glow[0] / peak, glow[1] / peak, glow[2] / peak, 1.0)
            shader.inputs["Emission Strength"].default_value = 1.5 + peak / 9000.0
        tree.links.new(shader.outputs["BSDF"], out.inputs["Surface"])
    scene.world.color = (0.012, 0.018, 0.035)
    lamps = []
    for light in kit.LIGHTS:
        data = bpy.data.lights.new(light["kind"], "POINT")
        data.energy = light["lumens_suggested"] / 54.0
        data.color = light["colour"]
        data.shadow_soft_size = 0.15
        data.use_shadow = False
        lamp = bpy.data.objects.new(light["kind"], data)
        lamp.location = to_blender(light["point"])
        scene.collection.objects.link(lamp)
        lamps.append(lamp)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.0
    try:
        scene.eevee.taa_render_samples = 16
    except Exception:
        pass
    for person in people:
        person.hide_render = True
    for name, (eye, target, lens) in NIGHT_VIEWS.items():
        if views is not None and name not in views:
            continue
        camera.location = to_blender(eye)
        camera_data.type = "PERSP"
        camera.rotation_euler = (to_blender(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera_data.lens = lens
        camera_data.clip_start = 0.05 if eye[2] < 20.0 else 1.0
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    for lamp in lamps:
        bpy.data.objects.remove(lamp)


# ----------------------------------------------------------------------------------------------
# Main.
# ----------------------------------------------------------------------------------------------

def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(arguments[0])
    views = option(arguments, "--views")
    views = None if views is None else ([] if views == "none" else views.split(","))
    size = tuple(int(v) for v in option(arguments, "--res", "1600x900").split("x"))
    only = option(arguments, "--only")
    only = None if only is None else only.split(",")
    extra_views = {}
    for spec in options(arguments, "--cam"):
        name, eye, target, lens = spec.split(":")
        extra_views[name] = (tuple(float(v) for v in eye.split(",")), tuple(float(v) for v in target.split(",")), float(lens), True)
    os.makedirs(out_dir, exist_ok=True)
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    build(only)
    tally = {k: int(v) for k, v in sorted(kit.TALLY.items(), key=lambda item: -item[1])}
    print("TALLY (rough triangles per part) " + json.dumps(tally))
    model, counts = kit.finish_buckets(NAME)
    print("BUCKETS " + json.dumps(counts))
    kit.box_project_uvs(model.data)
    wear = kit.bake_wear(model, rays="--no-wear" not in arguments, strength=0.65)     # Meridian is kept cleaner than Fallow
    model.data.calc_loop_triangles()
    triangles = len(model.data.loop_triangles)
    collision = kit.build_collision_object("meridian_collision")
    collision.data.calc_loop_triangles()
    collision_triangles = len(collision.data.loop_triangles)
    print(f"BUILT {triangles} triangles, {len(model.data.vertices)} vertices, collision {collision_triangles} triangles "
          f"in {time.time() - started:.1f} s; wear per face corner {wear}")
    tags = {}
    for points, faces, tag in kit.COLLIDERS:
        tags[tag] = tags.get(tag, 0) + sum(len(face) - 2 for face in faces)
    print("COLLISION BY TAG " + json.dumps(tags))

    if only is None:
        import meridian_checks
        import meridian_report
        report = meridian_report.make_report(model, collision, triangles, collision_triangles, wear, APPROACH, run_checks="--no-checks" not in arguments)
        for key in ("walk_check", "walk_paths_check", "walk_net_check", "pad_check", "collision_check"):
            if key in report:
                shown = {k: v for k, v in report[key].items() if k not in ("spot_routes", "method", "pads_to_concourse")} if isinstance(report[key], dict) else report[key]
                print(key.upper() + " " + json.dumps(shown))
        for route in report.get("walk_check", {}).get("spot_routes", []):
            leg = route.get("last_leg", {})
            if "error" in route or not route.get("floor_matches_point") or leg.get("largest_step_m", 0) > 0.2 or leg.get("no_floor_points", 0) or leg.get("min_side_clearance_m", 9) < 0.1:
                print("SPOT? " + json.dumps({k: v for k, v in route.items() if k != "via"}))
        print(f"LIGHTS {len(kit.LIGHTS)}  NPC SPOTS {len(kit.NPC_SPOTS)}  BOUNDS {json.dumps(report['bounds'])}  FARTHEST {report['farthest_point_from_origin_m']}")
        if "--no-export" not in arguments:
            for obj, filename in ((model, "meridian.glb"), (collision, "meridian_collision.glb")):
                bpy.ops.object.select_all(action="DESELECT")
                obj.select_set(True)
                bpy.context.view_layer.objects.active = obj
                bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, filename), export_format="GLB", use_selection=True,
                                          export_apply=True, export_image_format="NONE", export_yup=True, export_normals=True,
                                          export_texcoords=True, export_materials="EXPORT", export_vertex_color="ACTIVE",
                                          export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
            with open(os.path.join(out_dir, "report.json"), "w") as handle:
                json.dump(report, handle, indent=2)
            print("REPORT written")
    render_previews(out_dir, views, extra_views, size, model, collision, "--no-ship" not in arguments and views != [])
    print(f"DONE in {time.time() - started:.1f} s")


main()
