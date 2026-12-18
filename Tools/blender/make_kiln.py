"""Builds the Kiln, the Miners' Guild's lumenite claim on Cinder, a scorched airless inner world: a landing
field of two pads behind blast walls, covered walks to a forecourt, one pressurised hall entered through
an open airlock, and the works north of it (drill derrick, conveyor, hopper, smelter, lumenite store,
tanks). Everything is built to survive heat: big tilted mirrored sun-shades on trussed masts, radiator
ranks glowing dull red, white ceramic tile burnt at its edges, gold foil, modules half buried in banked
dust. All from code with headless Blender; nothing is hand-modelled. It is put together the way Tycho
Deep is (make_tycho.py) and exported the same way, so the same importer works.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_kiln.py -- out_dir [options]

    options:  --views approach,top    render only these previews (default: all; "none" for none)
              --res 1280x720          preview size (default 1600x900)
              --cam name:f,r,u:f,r,u:lens   one more preview from an eye point to a target (may be repeated)
              --only hab,field        build only these parts: hab, fitout, field, works (no report or export)
              --no-export             skip kiln.glb, kiln_collision.glb and report.json
              --no-wear               skip the slow part of the Wear colour bake
              --no-checks             skip the walk, pad and collision checks
              --no-ship               leave the landed ships and the people out of the previews
              --no-night              skip the lit (Eevee) previews

Writes kiln.glb, kiln_collision.glb, report.json and preview_*.png into out_dir
(SourceAssets/generated/kiln).

How the Kiln is put together
----------------------------
* Kiln space, metres: F forward (north), R right (east), U up. The game levels Cinder's ground to the
  plane U = 0 over a disc (report: site_radius_m, 110 m) and draws the ground itself; the model has no
  ground. The hall's floor and every paved slab has its top at U = +0.06, as at Tycho Deep, Meridian and
  the outpost; there are no steps and no ramps. In Blender forward is -Y and up is +Z: (f, r, u) is
  Blender (-r, -f, u), exactly as for the ship, the outpost, Meridian and Tycho Deep.
* kiln_plan.py is the plan as data. kiln_kit.py is the toolkit (Tycho Deep's, with the Kiln's surfaces
  and helpers added); kiln_hab.py builds the hall block, the airlock, the buried modules, the banked
  dust, the radiators and the sun-shades; kiln_fitout.py what stands in the hall, with its people's
  spots; kiln_field.py the pads, blast walls, covered walks and street; kiln_works.py the works and the
  claim round them; kiln_checks.py walks the result by ray casting; kiln_report.py writes the report.
  This file runs them and renders the previews.
* The collision model is built alongside from the simple solids the builders record.
"""

import json
import math
import os
import random
import sys
import time

sys.dont_write_bytecode = True          # (leave Tools/blender/__pycache__ as it is)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh                                                    # noqa: E402
import bpy                                                      # noqa: E402
from mathutils import Vector                                    # noqa: E402

import kiln_kit as kit                                          # noqa: E402
import kiln_plan as plan                                        # noqa: E402
from kiln_kit import TOP, to_blender                            # noqa: E402

NAME = plan.NAME
PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHIP_GLB = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v3", "ship.glb")
SHIP_GEAR = 1.5
EYE = plan.EYE
GAME_LENS = 18.0 / math.tan(math.radians(84.0 / 2.0))           # the game's 84 degree view on Blender's 36 mm sensor
PARTS = ("hab", "fitout", "field", "works")
GROUND = (0.36, 0.21, 0.14)                                     # Cinder's dust, for the previews' ground only


def option(arguments, name, default=None):
    return arguments[arguments.index(name) + 1] if name in arguments else default


def options(arguments, name):
    return [arguments[i + 1] for i, a in enumerate(arguments) if a == name]


def rng_of(seed):
    return random.Random(seed)


def build(only):
    def wanted(part):
        return only is None or part in only

    if wanted("hab"):
        import kiln_hab
        kiln_hab.build_hab(rng_of)
    if wanted("fitout"):
        import kiln_fitout
        kiln_fitout.build_fitout(rng_of)
    if wanted("field"):
        import kiln_field
        kiln_field.build_field(rng_of)
    if wanted("works"):
        import kiln_works
        kiln_works.build_works(rng_of)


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


def views_table():
    p1, p2 = plan.PADS
    c1, c2 = p1["centre"], p2["centre"]
    e = TOP + EYE
    aerial_se = ((-112.0, 126.0, 76.0), (0.0, 2.0, 3.0), 32, True)
    hab_high = ((-36.0, 30.0, 34.0), (12.0, 2.0, 3.0), 24, True)
    entry = ((plan.HALL["f"][0] + 0.9, 0.0, e), (17.0, 0.0, 1.75), 13, False)
    return {
        # name: (camera position, look-at point, lens in mm, shadows)
        "approach": (plan.APPROACH, (-14.0, 0.0, 4.0), 185, False),
        "approach_near": ((-200.0, 0.0, 62.0), (-6.0, 0.0, 5.0), 30, True),
        "aerial_se": aerial_se,
        "aerial_sw": ((-110.0, -126.0, 72.0), (0.0, -4.0, 3.0), 32, True),
        "aerial_ne": ((128.0, 116.0, 70.0), (6.0, 2.0, 3.0), 32, True),
        "aerial_nw": ((124.0, -122.0, 68.0), (6.0, -4.0, 3.0), 32, True),
        "hab_high": hab_high,
        "top": ((0.0, 0.0, 600.0), (0.0, 0.0, 0.0), 0, False),
        "pad_1": ((c1[0] - 9.0, c1[1] + 13.0, e), (c1[0] + 44.0, c1[1] + 16.0, 6.0), GAME_LENS, True),
        "pad_1_walk": ((c1[0] + 9.4, c1[1] + 0.3, e), (-6.0, c1[1] + 3.0, 3.0), GAME_LENS, True),
        "pad_2": ((c2[0] - 7.0, c2[1] - 10.0, e), (c2[0] + 44.0, c2[1] - 16.0, 6.0), GAME_LENS, True),
        "pad_2_walk": ((c2[0] + 9.4, c2[1] - 0.3, e), (-6.0, c2[1] - 6.0, 3.0), GAME_LENS, True),
        "covered_way": ((-21.0, c1[1] + 0.8, e), (-4.0, -12.0, 3.4), GAME_LENS, True),
        "street": ((-8.2, -25.0, e), (6.0, 1.0, 5.5), GAME_LENS, True),
        "blast_walls": ((-17.0, -8.0, 6.0), (-40.0, -30.0, 1.0), 20, True),
        "airlock_out": ((-10.0, 0.8, e), (4.0, 0.0, 3.6), GAME_LENS, True),
        "airlock_door": ((-3.2, 1.2, e), (4.0, 0.0, 1.7), 20, True),
        "shades": ((-30.0, 36.0, 24.0), (10.0, 6.0, 7.0), 28, True),
        "shades_under": ((-6.5, -8.5, e), (9.0, 3.0, 9.0), 14, True),
        "shades_back": ((46.0, -36.0, 24.0), (10.0, 0.0, 6.0), 28, True),
        "radiators": ((-1.5, -30.5, e), (11.0, -21.0, 3.4), GAME_LENS, True),
        "modules": ((-3.5, 31.0, e), (10.0, 22.5, 3.0), GAME_LENS, True),
        "airlock": ((2.0, 0.35, e), (10.0, 0.0, 1.6), 13, False),
        "hall_entry": entry,
        "hall_bar": ((12.3, 0.6, e), (12.6, -8.0, 1.5), 13, False),
        "hall_assay": ((12.6, 0.8, e), (16.6, 7.6, 1.45), 13, False),
        "hall_dock": ((11.6, 2.4, e), (6.4, 6.0, 1.45), 13, False),
        "hall_mechanic": ((11.6, -2.2, e), (6.4, -6.0, 1.35), 13, False),
        "hall_window": ((13.6, 0.4, e), (18.0, 0.0, 1.9), 15, False),
        "hall_bunks": ((11.0, 3.2, e), (11.2, 12.0, 1.4), 14, False),
        "hall_back": ((17.0, -7.2, e), (8.0, 3.0, 1.4), 13, False),
        "window_out": ((16.9, 0.0, e), (50.0, 0.0, 7.5), 18, True),
        "works": ((29.0, -6.0, e), (50.0, 0.0, 9.5), GAME_LENS, True),
        "works_wide": ((27.6, -30.5, e), (44.0, 8.0, 8.0), 15, True),
        "works_high": ((8.0, -30.0, 30.0), (42.0, 4.0, 5.0), 24, True),
        "derrick": ((40.5, -1.6, e), (50.0, 0.0, 11.0), 13, True),
        "conveyor": ((58.5, 9.5, 2.6), (50.0, 22.0, 8.6), 18, True),
        "smelter": ((37.6, 18.9, e), (39.2, 27.0, 2.0), GAME_LENS, True),
        "store": ((29.2, -14.0, e), (36.0, -17.6, 1.7), GAME_LENS, True),
        "tanks": ((28.6, -27.0, e), (41.0, -34.0, 4.0), GAME_LENS, True),
        "rover_park": ((30.5, 4.5, e), (37.0, 14.0, 1.6), GAME_LENS, True),
        "wear": ((-200.0, 0.0, 62.0), (-6.0, 0.0, 5.0), 30, False),
        "wear_hall": entry,
        "collision": aerial_se,
        "collision_hab": hab_high,
        "collision_inside": ((-14.0, 13.0, 26.0), (12.0, 0.0, 0.0), 26, True),
    }


NIGHT_VIEWS = {
    "night_approach": ((-200.0, 0.0, 62.0), (-6.0, 0.0, 5.0), 30),
    "night_hab": ((-34.0, 28.0, 22.0), (10.0, 0.0, 4.0), 24),
    "night_forecourt": ((-10.0, 0.8, TOP + EYE), (4.0, 0.0, 3.6), GAME_LENS),
    "night_hall": ((plan.HALL["f"][0] + 0.9, 0.0, TOP + EYE), (17.0, 0.0, 1.75), 13),
    "night_hall_back": ((17.0, -7.2, TOP + EYE), (8.0, 3.0, 1.4), 13),
    "night_works": ((26.0, -22.0, 10.0), (44.0, 6.0, 6.0), 20),
    "night_smelter": ((37.6, 18.9, TOP + EYE), (39.2, 27.0, 2.0), GAME_LENS),
    "night_store": ((29.2, -14.0, TOP + EYE), (36.0, -17.6, 1.7), GAME_LENS),
}


def render_previews(out_dir, views, extra_views, size, model, collision, extras, night):
    scene = bpy.context.scene
    helpers = []
    ground_mesh = bpy.data.meshes.new("preview_ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=6000.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -0.001))
    bm.to_mesh(ground_mesh)
    bm.free()
    ground_mesh.materials.append(preview_material("preview_ground", GROUND))
    ground = bpy.data.objects.new("preview_ground", ground_mesh)
    scene.collection.objects.link(ground)
    helpers.append(ground)
    people = []
    if extras:
        person = preview_material("preview_person", (0.30, 0.45, 0.70))
        for spot in kit.NPC_SPOTS:
            people.append(add_person(spot["point"], spot["facing"], person, spot["pose"]))
        helpers += people
        for pad in plan.PADS:
            helpers += add_model(SHIP_GLB, (pad["centre"][0], pad["centre"][1], TOP + SHIP_GEAR), pad["nose"])
    cutaway = kit.build_collision_object("preview_collision_cutaway", skip_tags=("ceiling", "berm", "shade"))
    helpers.append(cutaway)
    for name, metallic, roughness in (("shade_mirror", 0.3, 0.25), ("foil_gold", 0.45, 0.35), ("brass", 0.6, 0.3)):
        found = bpy.data.materials.get(name)
        if found:
            found.metallic, found.roughness = metallic, roughness

    world_data = bpy.data.worlds.new("World")
    world_data.color = (0.012, 0.012, 0.016)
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
        show_collision = name.startswith("collision")
        collision.hide_render = name not in ("collision", "collision_hab")
        cutaway.hide_render = name != "collision_inside"
        model.hide_render = show_collision
        for helper in helpers:
            if helper is not cutaway:
                helper.hide_render = show_collision and helper is not ground
        for person in people:
            person.hide_render = show_collision or name.startswith("wear")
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
        shading.shadow_intensity = 0.45
        scene.display.light_direction = (-0.35, 0.50, 0.80) if eye[0] < 20.0 else (0.35, -0.45, 0.82)
        shading.color_type = "VERTEX" if name.startswith("wear") else "MATERIAL"
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    collision.hide_render = True
    cutaway.hide_render = True
    model.hide_render = False
    for helper in helpers:
        if helper is not cutaway:
            helper.hide_render = False
    if night and (views is None or any(name in views for name in NIGHT_VIEWS)):
        try:
            render_night(out_dir, views, camera, camera_data, people)
        except Exception as error:                      # the lit views are a bonus: never fail the build for them
            print(f"NIGHT VIEW SKIPPED: {error!r}")
    for helper in helpers:
        bpy.data.objects.remove(helper)
    collision.hide_render = False


def render_night(out_dir, views, camera, camera_data, people):
    """A look at the lights: the glowing slots emit, one point lamp stands at each entry of `lights`, and a low sun rakes the ground."""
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
        shader.inputs["Base Color"].default_value = (*(surface[1] if surface and not surface[4] else colour), 1.0)
        shader.inputs["Roughness"].default_value = surface[3] if surface else 0.8
        shader.inputs["Metallic"].default_value = surface[2] if surface else 0.0
        if material.name == "glass":
            shader.inputs["Alpha"].default_value = 0.2
            try:
                material.surface_render_method = "BLENDED"
            except Exception:
                pass
        if surface and surface[4]:
            glow = surface[4]
            peak = max(glow)
            shader.inputs["Emission Color"].default_value = (glow[0] / peak, glow[1] / peak, glow[2] / peak, 1.0)
            shader.inputs["Emission Strength"].default_value = 1.5 + peak / 7000.0
        tree.links.new(shader.outputs["BSDF"], out.inputs["Surface"])
    scene.world.color = (0.004, 0.004, 0.006)
    lamps = []
    sun_data = bpy.data.lights.new("preview_sun", "SUN")
    sun_data.energy = 0.6
    sun = bpy.data.objects.new("preview_sun", sun_data)
    sun.rotation_euler = (math.radians(74.0), 0.0, math.radians(215.0))
    scene.collection.objects.link(sun)
    lamps.append(sun)
    for light in kit.LIGHTS:
        data = bpy.data.lights.new(light["kind"], "POINT")
        data.energy = light["lumens_suggested"] / 40.0
        data.color = light["colour"]
        data.shadow_soft_size = 0.15
        data.use_shadow = False
        lamp = bpy.data.objects.new(light["kind"], data)
        lamp.location = to_blender(light["point"])
        scene.collection.objects.link(lamp)
        lamps.append(lamp)
    transforms = [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "Filmic" if "Filmic" in transforms else "Standard"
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
    wear = kit.bake_wear(model, rays="--no-wear" not in arguments, strength=1.0)
    wear["dust_mean_added"] = kit.dust_pass(model, plan.indoors)
    model.data.calc_loop_triangles()
    triangles = len(model.data.loop_triangles)
    collision = kit.build_collision_object("kiln_collision")
    collision.data.calc_loop_triangles()
    collision_triangles = len(collision.data.loop_triangles)
    print(f"BUILT {triangles} triangles, {len(model.data.vertices)} vertices, collision {collision_triangles} triangles "
          f"in {time.time() - started:.1f} s; wear per face corner {wear}")
    tags = {}
    for points, faces, tag in kit.COLLIDERS:
        tags[tag] = tags.get(tag, 0) + sum(len(face) - 2 for face in faces)
    print("COLLISION BY TAG " + json.dumps(tags))

    if only is None:
        import kiln_report
        report = kiln_report.make_report(model, collision, triangles, collision_triangles, wear, run_checks="--no-checks" not in arguments)
        kiln_report.print_checks(report)
        if "--no-export" not in arguments:
            # The collision solids go out smooth-shaded so the exporter keeps their corners welded (as Tycho Deep's do).
            collision.data.shade_smooth()
            for obj, filename in ((model, "kiln.glb"), (collision, "kiln_collision.glb")):
                bpy.ops.object.select_all(action="DESELECT")
                obj.select_set(True)
                bpy.context.view_layer.objects.active = obj
                bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, filename), export_format="GLB", use_selection=True,
                                          export_apply=True, export_image_format="NONE", export_yup=True, export_normals=True,
                                          export_texcoords=True, export_materials="EXPORT", export_vertex_color="ACTIVE",
                                          export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
            collision.data.shade_flat()
            with open(os.path.join(out_dir, "report.json"), "w") as handle:
                json.dump(report, handle, indent=2)
            print("REPORT written")
    render_previews(out_dir, views, extra_views, size, model, collision, "--no-ship" not in arguments and views != [], "--no-night" not in arguments)
    print(f"DONE in {time.time() - started:.1f} s")


main()
