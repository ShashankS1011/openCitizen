"""Builds the Anchorage, the Ringers' Guild refinery station at Brannoch: a landing deck, a
concourse, a smelter, ore hoppers, a tank farm and a long docking arm, built into and around a
captured ring rock. All from code with headless Blender; nothing is hand-modelled.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_anchorage.py -- out_dir [options]

    options:  --views approach,top    render only these previews (default: all; "none" for none)
              --res 1280x720          preview size (default 1600x900)
              --cam name:f,r,u:f,r,u:lens   one more preview from an eye point to a target (may be repeated)
              --only rock,deck        build only these parts: rock, body, deck, hall, works, arm (no report or export)
              --no-export             skip anchorage.glb, anchorage_collision.glb and report.json
              --no-wear               skip the slow part of the Wear colour bake
              --no-checks             skip the walk, pad and collision checks
              --no-ship               leave the landed ships and the people out of the previews
              --no-night              skip the lit (Eevee) previews

Writes anchorage.glb, anchorage_collision.glb, report.json and preview_*.png into out_dir
(SourceAssets/generated/anchorage).

How the Anchorage is put together
---------------------------------
* Anchorage space, metres: F forward (out to space: ships come in from +F, the giant is behind at
  -F), R right, U up. There is no ground: "down" is the station's own -U, and everything people
  walk on is a deck with a collider. The landing deck, the apron, the works deck and the concourse
  are U = 0; the viewing gallery at the back of the concourse is U = 0.9, up two ramps. In Blender
  forward is -Y and up is +Z: (f, r, u) is Blender (-r, -f, u), exactly as for the ship and
  Highport, and the glb is exported the same way, so the same importer turns it the same way.
* station_kit.py is the toolkit (Highport's, used unchanged); anchorage_kit.py adds the Guild's
  surfaces and the steelwork helpers. anchorage_plan.py holds the shared measurements;
  anchorage_rock.py builds the rock, anchorage_body.py the body under the concourse and the yard,
  anchorage_deck.py the landing deck and what stands on it, anchorage_hall.py the concourse,
  anchorage_works.py the smelter, the hoppers and the conveyors, anchorage_arm.py the docking arm
  and the tank farm. anchorage_checks.py walks the result by ray casting; anchorage_report.py
  writes the report. This file runs them and renders the previews.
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

import anchorage_kit as kit                                     # noqa: E402
import anchorage_plan as plan                                   # noqa: E402
from anchorage_kit import to_blender                            # noqa: E402

NAME = "anchorage"
PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHIP_GLB = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v3", "ship.glb")
SHIP_GEAR = 1.5
EYE = plan.EYE
GAME_LENS = 18.0 / math.tan(math.radians(84.0 / 2.0))           # the game's 84 degree view on Blender's 36 mm sensor
PARTS = ("rock", "body", "deck", "hall", "works", "arm")


def option(arguments, name, default=None):
    return arguments[arguments.index(name) + 1] if name in arguments else default


def options(arguments, name):
    return [arguments[i + 1] for i, a in enumerate(arguments) if a == name]


def rng_of(seed):
    return random.Random(seed)


def build(only):
    def wanted(part):
        return only is None or part in only

    info = {}
    if wanted("rock"):
        import anchorage_rock
        info["rock"] = anchorage_rock.build_rock(rng_of)
    if wanted("body"):
        import anchorage_body
        info["body"] = anchorage_body.build_body(rng_of)
    if wanted("deck"):
        import anchorage_deck
        info["deck"] = anchorage_deck.build_deck(rng_of)
    if wanted("hall"):
        import anchorage_hall
        info["hall"] = anchorage_hall.build_hall(rng_of)
    if wanted("works"):
        import anchorage_works
        info["works"] = anchorage_works.build_works(rng_of)
    if wanted("arm"):
        import anchorage_arm
        info["arm"] = anchorage_arm.build_arm(rng_of)
    return info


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
    gal = plan.GAL_U + EYE
    return {
        # name: (camera position, look-at point, lens in mm, shadows)
        "approach": (plan.APPROACH, (0.0, 20.0, 10.0), 110, False),
        "approach_near": ((520.0, 120.0, 150.0), (10.0, 20.0, 5.0), 34, True),
        "far": ((1500.0, -1300.0, 500.0), (-80.0, 20.0, 10.0), 110, False),
        "three_quarter": ((330.0, 330.0, 170.0), (-30.0, 30.0, 5.0), 30, True),
        "left": ((260.0, -330.0, 120.0), (-40.0, -20.0, 0.0), 30, True),
        "aft": ((-420.0, 330.0, 210.0), (-80.0, 20.0, 10.0), 30, True),
        "below": ((300.0, 160.0, -230.0), (-20.0, 20.0, -10.0), 30, False),
        "top": ((-109.0, 81.0, 900.0), (-109.0, 81.0, 0.0), 0, False),
        "deck_high": ((150.0, -70.0, 60.0), (55.0, 0.0, 0.0), 24, True),
        "pad_1": ((c1[0] - 6.0, c1[1] - 26.0, EYE), (8.0, 14.0, 16.0), GAME_LENS, True),
        "pad_1_ship": ((plan.PAD_F0 + 5.0, c1[1] - 26.0, EYE), (c1[0] + 10.0, c1[1] + 8.0, 7.0), GAME_LENS, True),
        "pad_1_back": ((c1[0] - 14.0, c1[1] + 27.0, EYE), (10.0, -4.0, 9.0), GAME_LENS, True),
        "pad_1_out": ((plan.PAD_F0 - 6.0, c1[1] - 12.0, EYE), (c1[0] + 30.0, c1[1] + 10.0, 5.0), GAME_LENS, True),
        "pad_2": ((c2[0] + plan.SHIP_RAMP_FOOT - 3.0, c2[1] - 2.0, EYE), (10.0, -8.0, 12.0), GAME_LENS, True),
        "pad_2_out": ((plan.PAD_F0 - 8.0, c2[1] + 14.0, EYE), (c2[0] + 12.0, c2[1] - 6.0, 3.0), GAME_LENS, True),
        "apron": ((40.0, -30.0, EYE), (24.0, 10.0, 4.0), GAME_LENS, True),
        "doors": ((33.0, 7.0, EYE), (22.0, 2.0, 2.6), GAME_LENS, True),
        "hall_entry": ((20.6, 4.0, EYE), (-22.0, -3.0, 2.6), 14, False),
        "hall_bar": ((13.5, -10.0, EYE), (4.0, -1.5, 1.7), 15, False),
        "hall_market": ((8.0, -9.0, EYE), (5.0, -24.0, 1.8), 14, False),
        "hall_port_office": ((10.0, 5.0, EYE), (18.0, 15.0, 1.7), 15, False),
        "hall_yard": ((-3.0, 6.0, EYE), (-6.0, 20.0, 1.8), 14, False),
        "hall_back": ((-9.0, -2.0, EYE), (22.0, 2.0, 3.0), 13, False),
        "hall_ceiling": ((15.0, -18.0, 1.3), (-8.0, 6.0, 7.0), 13, False),
        "gallery": ((-17.0, -14.0, gal), (-23.0, 18.0, 2.4), 14, False),
        "gallery_view": ((-20.6, 8.0, gal), (-70.0, 46.0, 22.0), 16, True),
        "gallery_rock": ((-20.6, -4.0, gal), (-60.0, -24.0, 16.0), 14, True),
        "works_deck": ((16.0, 25.0, EYE), (-28.0, 40.0, 6.0), GAME_LENS, True),
        "smelter_overlook": ((-28.9, 26.0, EYE), (-72.0, 50.0, 14.0), 14, True),
        "smelter_overlook_down": ((-29.0, 33.5, EYE), (-52.0, 44.0, -14.0), 16, True),
        "smelter": ((-10.0, 150.0, 60.0), (-70.0, 48.0, 36.0), 28, True),
        "smelter_low": ((-32.0, 90.0, 0.0), (-70.0, 46.0, 14.0), 20, True),
        "quarry": ((-10.0, -60.0, 40.0), (-60.0, -20.0, 12.0), 22, True),
        "arm": ((120.0, 200.0, 50.0), (-18.0, 170.0, 0.0), 24, True),
        "tanks": ((60.0, -150.0, 30.0), (-15.0, -70.0, -6.0), 26, True),
        "wear": ((150.0, -70.0, 60.0), (55.0, 0.0, 0.0), 24, False),
        "wear_hall": ((20.6, 4.0, EYE), (-22.0, -3.0, 2.6), 14, False),
        "collision": ((330.0, 330.0, 170.0), (-30.0, 30.0, 5.0), 30, True),
        "collision_deck": ((150.0, -70.0, 60.0), (55.0, 0.0, 0.0), 24, True),
        "collision_hall": ((60.0, 0.0, 44.0), (0.0, 0.0, 0.0), 22, True),
    }


NIGHT_VIEWS = {
    "night_approach": ((520.0, 120.0, 150.0), (10.0, 20.0, 5.0), 34),
    "night_smelter": ((-10.0, 150.0, 60.0), (-70.0, 48.0, 36.0), 28),
    "night_gallery": ((-20.6, 8.0, plan.GAL_U + EYE), (-70.0, 46.0, 22.0), 16),
    "night_hall": ((20.6, 4.0, EYE), (-22.0, -3.0, 2.6), 14),
    "night_deck": ((plan.PADS[0]["centre"][0] + plan.SHIP_RAMP_FOOT - 4.0, plan.PADS[0]["centre"][1] + 3.0, EYE), (10.0, 0.0, 14.0), GAME_LENS),
}


def render_previews(out_dir, views, extra_views, size, model, collision, extras, night):
    scene = bpy.context.scene
    helpers = []
    people = []
    if extras:
        person = preview_material("preview_person", (0.30, 0.50, 0.75))
        for spot in kit.NPC_SPOTS:
            people.append(add_person(spot["point"], spot["facing"], person, spot["pose"]))
        helpers += people
        p1, p2 = plan.PADS
        helpers += add_model(SHIP_GLB, (p2["centre"][0], p2["centre"][1], SHIP_GEAR), plan.PAD_NOSE)
        helpers += add_model(SHIP_GLB, (p1["centre"][0], p1["centre"][1], SHIP_GEAR * 2.6), plan.PAD_NOSE, scale=2.6)
    cutaway = kit.build_collision_object("preview_collision_cutaway", skip_tags=("ceiling", "exterior", "rock"))
    helpers.append(cutaway)

    world_data = bpy.data.worlds.new("World")
    world_data.color = (0.035, 0.040, 0.055)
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
        collision.hide_render = name not in ("collision", "collision_deck")
        cutaway.hide_render = name != "collision_hall"
        model.hide_render = show_collision
        for helper in helpers:
            if helper is not cutaway:
                helper.hide_render = show_collision
        for person in people:
            person.hide_render = show_collision or name.startswith("wear")
        camera.location = to_blender(eye)
        if name == "top":
            camera_data.type = "ORTHO"
            camera_data.ortho_scale = 900.0
            camera.rotation_euler = (0.0, 0.0, 1.5707963)      # straight down, forward to the left
        else:
            camera_data.type = "PERSP"
            camera.rotation_euler = (to_blender(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
            camera_data.lens = lens
        camera_data.clip_start = 0.05 if abs(eye[2]) < 12.0 and abs(eye[0]) < 130.0 else 2.0
        camera_data.clip_end = 200000.0
        shading.show_shadows = shadows
        shading.shadow_intensity = 0.35
        scene.display.light_direction = (0.35, 0.45, 0.82) if eye[0] > -100.0 else (-0.45, 0.70, 0.45)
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
            shader.inputs["Emission Strength"].default_value = 1.5 + peak / 6000.0
        tree.links.new(shader.outputs["BSDF"], out.inputs["Surface"])
    scene.world.color = (0.02, 0.022, 0.03)
    lamps = []
    sun_data = bpy.data.lights.new("preview_sun", "SUN")
    sun_data.energy = 2.2
    sun = bpy.data.objects.new("preview_sun", sun_data)
    sun.rotation_euler = (math.radians(58.0), 0.0, math.radians(200.0))
    scene.collection.objects.link(sun)
    lamps.append(sun)
    for light in kit.LIGHTS:
        data = bpy.data.lights.new(light["kind"], "POINT")
        data.energy = light["lumens_suggested"] / 30.0
        data.color = light["colour"]
        data.shadow_soft_size = 0.15
        data.use_shadow = False
        lamp = bpy.data.objects.new(light["kind"], data)
        lamp.location = to_blender(light["point"])
        scene.collection.objects.link(lamp)
        lamps.append(lamp)
    scene.view_settings.view_transform = "Filmic" if "Filmic" in [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items] else "Standard"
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
        camera_data.clip_start = 0.05 if abs(eye[2]) < 12.0 and abs(eye[0]) < 130.0 else 2.0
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

    info = build(only)
    tally = {k: int(v) for k, v in sorted(kit.TALLY.items(), key=lambda item: -item[1])}
    print("TALLY (rough triangles per part) " + json.dumps(tally))
    model, counts = kit.finish_buckets(NAME)
    print("BUCKETS " + json.dumps(counts))
    kit.box_project_uvs(model.data)
    wear = kit.bake_wear(model, rays="--no-wear" not in arguments)
    model.data.calc_loop_triangles()
    triangles = len(model.data.loop_triangles)
    collision = kit.build_collision_object("anchorage_collision")
    collision.data.calc_loop_triangles()
    collision_triangles = len(collision.data.loop_triangles)
    print(f"BUILT {triangles} triangles, {len(model.data.vertices)} vertices, collision {collision_triangles} triangles "
          f"in {time.time() - started:.1f} s; wear per face corner {wear}")
    tags = {}
    for points, faces, tag in kit.COLLIDERS:
        tags[tag] = tags.get(tag, 0) + sum(len(face) - 2 for face in faces)
    print("COLLISION BY TAG " + json.dumps(tags))

    if only is None:
        import anchorage_report
        report = anchorage_report.make_report(model, collision, info, triangles, collision_triangles, wear, run_checks="--no-checks" not in arguments)
        anchorage_report.print_checks(report)
        if "--no-export" not in arguments:
            # The collision solids go out smooth-shaded so the exporter keeps their corners welded:
            # every solid is then still closed in the glb (flat shading would split each face off).
            collision.data.shade_smooth()
            for obj, filename in ((model, "anchorage.glb"), (collision, "anchorage_collision.glb")):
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
