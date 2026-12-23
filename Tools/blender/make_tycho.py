"""Builds Tycho Deep, the Concord's base on the airless moon Pale: a landing field of two pads behind
blast walls, glazed boarding tubes to an arrivals corridor, and a half-buried base of pressure modules
round a domed central hall. All from code with headless Blender; nothing is hand-modelled. It is put
together the way Meridian is (make_meridian.py) and exported the same way, so the same importer works.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_tycho.py -- out_dir [options]

    options:  --views approach,top    render only these previews (default: all; "none" for none)
              --res 1280x720          preview size (default 1600x900)
              --cam name:f,r,u:f,r,u:lens   one more preview from an eye point to a target (may be repeated)
              --only base,field       build only these parts: base, fitout, field, works (no report or export)
              --no-export             skip tycho.glb, tycho_collision.glb and report.json
              --no-wear               skip the slow part of the Wear colour bake
              --no-checks             skip the walk, pad and collision checks
              --no-ship               leave the landed ships and the people out of the previews
              --no-night              skip the lit (Eevee) previews

Writes tycho.glb, tycho_collision.glb, report.json and preview_*.png into out_dir
(SourceAssets/generated/tycho).

How Tycho Deep is put together
------------------------------
* Tycho space, metres: F forward (north), R right (east), U up. The game levels the moon's ground to
  the plane U = 0 over a disc (report: site_radius_m) and draws the regolith itself; the model has no
  ground. Every indoor floor and every paved slab has its top at U = +0.06, as at Meridian and the
  outpost; the observation gallery's deck is U = 1.56, up one ramp. In Blender forward is -Y and up is
  +Z: (f, r, u) is Blender (-r, -f, u), exactly as for the ship, the outpost and Meridian.
* tycho_plan.py is the plan as data. tycho_kit.py is the toolkit (Meridian's, with the base's surfaces
  and helpers added); tycho_base.py builds everything pressurised (hall, dome, ring, spokes, tubes,
  nodes, modules, gallery, airlock); tycho_fitout.py what stands in the rooms, with the people's
  spots; tycho_field.py the pads, blast walls and field equipment; tycho_works.py the unpressurised
  works (rover garage, mast, solar wings, tank farm, processing shed and conveyor, roads);
  tycho_checks.py walks the result by ray casting; tycho_report.py writes the report. This file runs
  them and renders the previews.
* The collision model is built alongside from the simple solids the builders record.
"""

import json
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"))

import bmesh                                                    # noqa: E402
import bpy                                                      # noqa: E402
from mathutils import Vector                                    # noqa: E402

import strip_block_letters                                      # noqa: E402
import tycho_kit as kit                                         # noqa: E402
import tycho_plan as plan                                       # noqa: E402
from tycho_kit import TOP, to_blender                           # noqa: E402

NAME = plan.NAME
PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHIP_GLB = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v3", "ship.glb")
SHIP_GEAR = 1.5
EYE = plan.EYE
GAME_LENS = 18.0 / math.tan(math.radians(84.0 / 2.0))           # the game's 84 degree view on Blender's 36 mm sensor
PARTS = ("base", "fitout", "field", "works")


def option(arguments, name, default=None):
    return arguments[arguments.index(name) + 1] if name in arguments else default


def options(arguments, name):
    return [arguments[i + 1] for i, a in enumerate(arguments) if a == name]


def rng_of(seed):
    return random.Random(seed)


def build(only):
    def wanted(part):
        return only is None or part in only

    if wanted("base"):
        import tycho_base
        tycho_base.build_base(rng_of)
    if wanted("fitout"):
        import tycho_fitout
        tycho_fitout.build_fitout(rng_of)
    if wanted("field"):
        import tycho_field
        tycho_field.build_field(rng_of)
    if wanted("works"):
        import tycho_works
        tycho_works.build_works(rng_of)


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
    hf, hr = plan.HALL
    e = TOP + EYE
    gal = plan.GAL_U + EYE
    nw, nm, ne = plan.NODES["west"], plan.NODES["mid"], plan.NODES["east"]
    return {
        # name: (camera position, look-at point, lens in mm, shadows)
        "approach": (plan.APPROACH, (-20.0, 0.0, 5.0), 120, False),
        "approach_near": ((-250.0, 0.0, 75.0), (-10.0, 0.0, 4.0), 30, True),
        "aerial_se": ((-170.0, 190.0, 110.0), (5.0, 5.0, 3.0), 32, True),
        "aerial_sw": ((-150.0, -200.0, 100.0), (0.0, -10.0, 3.0), 32, True),
        "aerial_ne": ((190.0, 170.0, 100.0), (20.0, 10.0, 3.0), 32, True),
        "aerial_nw": ((170.0, -190.0, 90.0), (20.0, -10.0, 3.0), 32, True),
        "base_high": ((-40.0, 30.0, 42.0), (22.0, 0.0, 3.0), 24, True),
        "top": ((0.0, 0.0, 600.0), (0.0, 0.0, 0.0), 0, False),
        "pad_1": ((c1[0] - 10.0, c1[1] + 22.0, e), (c1[0] + 30.0, c1[1] - 4.0, 5.0), GAME_LENS, True),
        "pad_1_ramp": ((c1[0] + 3.0, c1[1] + 3.2, e), (c1[0] + 30.0, c1[1] - 1.5, 2.0), GAME_LENS, True),
        "pad_1_edge": ((c1[0] - 28.0, c1[1] - 28.0, e), (c1[0] + 30.0, c1[1] + 20.0, 6.0), GAME_LENS, True),
        "pad_2": ((c2[0] - 6.0, c2[1] - 12.0, e), (c2[0] + 30.0, c2[1] + 2.0, 4.0), GAME_LENS, True),
        "pad_2_ramp": ((c2[0] + 4.0, c2[1] - 3.0, e), (c2[0] + 30.0, c2[1] + 1.0, 2.0), GAME_LENS, True),
        "tunnel_boarding": ((c1[0] + 14.0, c1[1] + 0.4, e), (nw[0], nw[1], 1.6), 15, True),
        "tunnel_arrivals": ((nw[0], nw[1] + 6.0, e), (nm[0], nm[1], 1.5), 15, True),
        "tunnel_spine": ((nm[0] + 1.0, 0.3, e), (hf, 0.0, 4.0), 15, True),
        "node_mid": ((nm[0] - 2.2, nm[1] - 1.6, e), (nm[0] + 6.0, nm[1] + 3.0, 1.6), 13, True),
        "ring": ((hf - plan.RING_MID, 1.0, e), (hf - 21.5, 14.0, 1.5), 13, False),
        "hall_entry": ((hf - 13.0, 0.4, e), (hf + 6.0, -0.5, 3.4), 13, False),
        "hall_dome": ((hf - 9.0, 3.0, 1.3), (hf + 3.0, -1.0, 9.5), 12, False),
        "hall_market": ((hf + 0.5, -4.0, e), (hf + 9.0, -10.0, 1.6), 14, False),
        "hall_bar": ((hf + 0.5, 4.0, e), (hf + 9.0, 10.0, 1.6), 14, False),
        "hall_port_desk": ((hf - 0.5, 4.0, e), (hf - 9.0, 10.0, 1.6), 14, False),
        "hall_shipyard": ((hf - 0.5, -4.0, e), (hf - 9.0, -10.0, 1.6), 14, False),
        "hall_back": ((hf + 12.5, -0.5, e), (hf - 8.0, 0.5, 3.0), 13, False),
        "mess": ((hf + 0.4, hr + 28.0, e), (hf - 0.4, hr + 45.0, 1.4), 14, False),
        "hydroponics": ((hf + 28.0, 0.4, e), (hf + 45.0, -0.4, 1.5), 14, False),
        "overlook": ((hf - 0.4, hr - 29.0, e), (hf + 0.6, hr - 60.0, 1.8), 14, True),
        "gallery": ((-19.6, -43.2, e), (-28.0, -60.0, 2.6), 13, True),
        "gallery_view": ((-24.5, -50.0, gal), (-70.0, -40.0, 3.0), 15, True),
        "gallery_deck": ((-23.0, -60.5, gal), (-29.0, -45.0, 2.4), 13, True),
        "airlock": ((ne[0], ne[1] + 0.5, e), (ne[0], ne[1] + 14.0, 1.4), 14, True),
        "airlock_out": ((-14.0, 62.0, e), (-22.0, 44.0, 1.8), GAME_LENS, True),
        "garage": ((2.0, -84.0, e), (22.0, -56.0, 3.0), GAME_LENS, True),
        "works": ((14.0, 63.5, e), (44.0, 88.0, 7.0), GAME_LENS, True),
        "conveyor": ((70.0, 62.0, 4.0), (72.0, 88.0, 5.0), 20, True),
        "tanks": ((-4.0, 63.0, e), (6.0, 86.0, 3.5), GAME_LENS, True),
        "solar": ((40.0, -30.0, e), (84.0, -62.0, 6.0), GAME_LENS, True),
        "mast": ((40.0, 44.0, e), (62.0, 34.0, 24.0), 16, True),
        "dome_outside": ((-8.0, -22.0, 5.0), (22.0, 0.0, 7.0), 20, True),
        "blast_walls": ((-30.0, 8.0, 6.0), (-60.0, -30.0, 1.0), 20, True),
        "wear": ((-250.0, 0.0, 75.0), (-10.0, 0.0, 4.0), 30, False),
        "wear_hall": ((hf - 13.0, 0.4, e), (hf + 6.0, -0.5, 3.4), 13, False),
        "collision": ((-170.0, 190.0, 110.0), (5.0, 5.0, 3.0), 32, True),
        "collision_base": ((-40.0, 30.0, 42.0), (22.0, 0.0, 3.0), 24, True),
        "collision_inside": ((-60.0, 40.0, 70.0), (5.0, 0.0, 0.0), 28, True),
    }


NIGHT_VIEWS = {
    "night_approach": ((-250.0, 0.0, 75.0), (-10.0, 0.0, 4.0), 30),
    "night_base": ((-40.0, 30.0, 42.0), (22.0, 0.0, 3.0), 24),
    "night_hall": ((plan.HALL[0] - 13.0, 0.4, TOP + EYE), (plan.HALL[0] + 6.0, -0.5, 3.4), 13),
    "night_hydroponics": ((plan.HALL[0] + 28.0, 0.4, TOP + EYE), (plan.HALL[0] + 45.0, -0.4, 1.5), 14),
    "night_tunnel": ((plan.NODES["west"][0], plan.NODES["west"][1] + 6.0, TOP + EYE), (plan.NODES["mid"][0], 0.0, 1.5), 15),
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
    ground_mesh.materials.append(preview_material("preview_ground", (0.40, 0.40, 0.39)))
    ground = bpy.data.objects.new("preview_ground", ground_mesh)
    scene.collection.objects.link(ground)
    helpers.append(ground)
    people = []
    if extras:
        person = preview_material("preview_person", (0.30, 0.45, 0.70))
        for spot in kit.NPC_SPOTS:
            people.append(add_person(spot["point"], spot["facing"], person, spot["pose"]))
        helpers += people
        p1, p2 = plan.PADS
        for pad in (p1, p2):
            helpers += add_model(SHIP_GLB, (pad["centre"][0], pad["centre"][1], TOP + SHIP_GEAR), pad["nose"])
    cutaway = kit.build_collision_object("preview_collision_cutaway", skip_tags=("ceiling", "berm", "exterior"))
    helpers.append(cutaway)

    world_data = bpy.data.worlds.new("World")
    world_data.color = (0.015, 0.016, 0.02)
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
        collision.hide_render = name not in ("collision", "collision_base")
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
    sun_data.energy = 1.2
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
    wear = kit.bake_wear(model, rays="--no-wear" not in arguments, strength=0.8)
    wear["dust_mean_added"] = kit.dust_pass(model, plan.indoors)
    model.data.calc_loop_triangles()
    triangles = len(model.data.loop_triangles)
    collision = kit.build_collision_object("tycho_collision")
    collision.data.calc_loop_triangles()
    collision_triangles = len(collision.data.loop_triangles)
    print(f"BUILT {triangles} triangles, {len(model.data.vertices)} vertices, collision {collision_triangles} triangles "
          f"in {time.time() - started:.1f} s; wear per face corner {wear}")
    tags = {}
    for points, faces, tag in kit.COLLIDERS:
        tags[tag] = tags.get(tag, 0) + sum(len(face) - 2 for face in faces)
    print("COLLISION BY TAG " + json.dumps(tags))

    if only is None:
        import tycho_report
        report = tycho_report.make_report(model, collision, triangles, collision_triangles, wear, run_checks="--no-checks" not in arguments)
        tycho_report.print_checks(report)
        if "--no-export" not in arguments:
            # The collision solids go out smooth-shaded so the exporter keeps their corners welded (as the Anchorage's do).
            collision.data.shade_smooth()
            for obj, filename in ((model, "tycho.glb"), (collision, "tycho_collision.glb")):
                bpy.ops.object.select_all(action="DESELECT")
                obj.select_set(True)
                bpy.context.view_layer.objects.active = obj
                bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, filename), export_format="GLB", use_selection=True,
                                          export_apply=True, export_image_format="NONE", export_yup=True, export_normals=True,
                                          export_texcoords=True, export_materials="EXPORT", export_vertex_color="ACTIVE",
                                          export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
            strip_block_letters.finish_place(os.path.join(out_dir, "tycho.glb"))
            collision.data.shade_flat()
            with open(os.path.join(out_dir, "report.json"), "w") as handle:
                json.dump(report, handle, indent=2)
            print("REPORT written")
    render_previews(out_dir, views, extra_views, size, model, collision, "--no-ship" not in arguments and views != [], "--no-night" not in arguments)
    print(f"DONE in {time.time() - started:.1f} s")


main()
