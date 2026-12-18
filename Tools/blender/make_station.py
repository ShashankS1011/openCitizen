"""Builds Highport, a civilian orbital trading station, from code with headless Blender.
Nothing is hand-modelled; it is put together the way the ship is (make_ship_v3.py).

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_station.py -- out_dir [options]

    options:  --views far,deck_pad    render only these previews (default: all; "none" for none)
              --no-export             skip station.glb, station_collision.glb and report.json
              --no-wear               skip the slow part of the Wear colour bake
              --no-checks             skip the walk / enclosure / collision checks
              --parts exterior,deck,hall   build only some of the station (quick look while iterating;
                                      checks, export and report need all three)
              --no-ship               leave the landed ship and the people out of the previews

A full build takes about half a minute. The previews show the real ship (SourceAssets/generated/
ship_v3/ship.glb) landed on pad 1 and a 1.8 m figure at every npc spot, for scale; neither is exported.

Writes station.glb, station_collision.glb, report.json and preview_*.png into out_dir.

How the station is put together
-------------------------------
* Station space, metres: F forward, R right, U up; "down" (-U) points at the planet and every
  walkable floor is a plane of constant U (the hall and the landing deck are U = 0). The core
  spindle stands on F = 0, R = 0. In Blender forward is -Y and up is +Z: station (f, r, u) is
  Blender (-r, -f, u), exactly as for the ship, and the glb is exported the same way.
* station_kit.py is the toolkit (solids, buckets, plating, lettering, UVs, wear, ray probes);
  station_plan.py holds the shared measurements; station_exterior.py, station_deck.py and
  station_hall.py build the three parts; station_checks.py walks the result.
* The collision model is built alongside from the simple solids the builders record.
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy                                                      # noqa: E402
import bmesh                                                    # noqa: E402
from mathutils import Vector                                    # noqa: E402

import station_kit as kit                                       # noqa: E402
from station_kit import to_blender                              # noqa: E402
from station_plan import *                                      # noqa: E402,F403

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHIP_GLB = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v3", "ship.glb")
SHIP_GEAR = 1.5


def option(arguments, name, default=None):
    return arguments[arguments.index(name) + 1] if name in arguments else default


# ----------------------------------------------------------------------------------------------
# Previews.
# ----------------------------------------------------------------------------------------------

def preview_material(name, colour):
    found = bpy.data.materials.new(name)
    found.diffuse_color = (*colour, 1.0)
    return found


def add_person(point, facing, material):
    """A 1.8 m figure for scale (previews only)."""
    bm = bmesh.new()
    f = Vector(facing).normalized()
    side = Vector((-f[1], f[0], 0.0))
    for lo, hi in (((-0.11, -0.19, 0.0), (0.11, -0.03, 0.86)), ((-0.11, 0.03, 0.0), (0.11, 0.19, 0.86)), ((-0.13, -0.22, 0.86), (0.13, 0.22, 1.50)),
                   ((-0.07, -0.30, 0.90), (0.07, -0.22, 1.46)), ((-0.07, 0.22, 0.90), (0.07, 0.30, 1.46)), ((-0.10, -0.10, 1.55), (0.12, 0.10, 1.80))):
        verts = []
        for x in (lo[0], hi[0]):
            for y in (lo[1], hi[1]):
                for z in (lo[2], hi[2]):
                    verts.append(bm.verts.new(to_blender(Vector(point) + f * x + side * y + Vector((0, 0, z)))))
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


def add_ship(pad):
    """The real ship, landed on a pad with its nose out to space (previews only)."""
    if not os.path.exists(SHIP_GLB):
        return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=SHIP_GLB)
    made = [o for o in bpy.data.objects if o not in before]
    for obj in made:
        if obj.parent is None:
            obj.location = obj.location + to_blender((pad[0], pad[1], SHIP_GEAR))
    return made


def render_previews(out_dir, views, station, collision, extras, spots):
    scene = bpy.context.scene
    helpers = []
    # A stand-in for the planet far below: a huge green-blue floor.
    planet_mesh = bpy.data.meshes.new("preview_planet")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=150000.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -9000.0))
    bm.to_mesh(planet_mesh)
    bm.free()
    planet_mesh.materials.append(preview_material("preview_planet", (0.10, 0.30, 0.34)))
    planet = bpy.data.objects.new("preview_planet", planet_mesh)
    scene.collection.objects.link(planet)
    helpers.append(planet)
    if extras:
        person = preview_material("preview_person", (0.95, 0.45, 0.10))
        for point, facing in spots:
            helpers.append(add_person(point, facing, person))
        helpers += add_ship(PADS[0])

    cutaway = kit.build_collision_object("preview_collision_cutaway", skip_tags=("ceiling", "exterior"))
    helpers.append(cutaway)
    world_data = bpy.data.worlds.new("World")
    world_data.color = (0.012, 0.014, 0.022)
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
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    scene.view_settings.view_transform = "Standard"

    pad = PADS[1]
    all_views = {
        # name: (camera position, look-at point, lens in mm, shadows, near clip)
        "far_50km": ((32000.0, 30000.0, 22000.0), (0.0, 0.0, 20.0), 2400, False, 100.0),
        "far_10km": ((7500.0, -5200.0, 3600.0), (-20.0, 0.0, 20.0), 600, False, 50.0),
        "far_side": ((300.0, 2400.0, 150.0), (-20.0, 0.0, 25.0), 150, False, 20.0),
        "approach": ((1900.0, 0.0, 420.0), (30.0, 0.0, 10.0), 135, False, 20.0),
        "three_quarter": ((520.0, 380.0, 260.0), (-10.0, 0.0, 15.0), 36, True, 5.0),
        "top": ((-20.0, 0.0, 900.0), (-20.0, 0.0, 0.0), 45, False, 5.0),
        "below": ((260.0, -200.0, -330.0), (0.0, 0.0, 0.0), 30, False, 5.0),
        "aft": ((-560.0, -260.0, 150.0), (-40.0, 0.0, 15.0), 36, True, 5.0),
        "flyby_core": ((96.0, 96.0, 58.0), (20.0, 0.0, 14.0), 26, True, 1.0),
        "flyby_ring": ((150.0, 118.0, 34.0), (60.0, 150.0, 12.0), 28, True, 1.0),
        "flyby_deck": ((150.0, -62.0, 22.0), (72.0, 0.0, 4.0), 24, True, 1.0),
        "flyby_flank": ((128.0, 84.0, 12.0), (84.0, 58.0, 2.0), 30, True, 0.5),
        "deck_approach": ((230.0, 14.0, 46.0), (60.0, 0.0, 4.0), 28, True, 1.0),
        "deck_high": ((124.0, 0.0, 70.0), (66.0, 0.0, 0.0), 20, True, 1.0),
        "deck_pad": ((pad[0] + 4.0, pad[1] + 9.0, EYE), (DECK_F0, 4.0, 4.5), 18, True, 0.05),
        "deck_pad_out": ((DECK_F0 + 8.0, 3.0, EYE), (DECK_F1, -14.0, 6.0), 18, True, 0.05),
        "deck_ship": ((62.0, -3.0, EYE), (80.0, -23.0, 2.6), 22, True, 0.05),
        "deck_apron": ((DECK_F0 + 9.0, 34.0, EYE), (DECK_F0 + 2.0, 12.0, 2.4), 18, True, 0.05),
        "deck_edge": ((DECK_F1 - 3.5, 6.0, EYE), (DECK_F1 + 20.0, 30.0, -6.0), 18, True, 0.05),
        "hall_entry": ((HALL_F1 - 1.2, DOOR_R - 0.5, EYE), (HALL_F0 + 3.0, -4.0, 2.0), 15, False, 0.05),
        "hall_nave": ((33.5, 22.5, EYE), (33.5, -20.0, 2.2), 15, False, 0.05),
        "hall_well": ((WELL_F + 4.6, 6.4, EYE), (WELL_F - 0.6, -0.4, -1.0), 15, False, 0.05),
        "hall_well_down": ((WELL_F + 2.2, 0.6, EYE + 0.2), (WELL_F - 0.6, -0.2, -4.0), 14, False, 0.05),
        "hall_market": ((34.0, -6.0, EYE), (26.0, -19.0, 1.5), 16, False, 0.05),
        "hall_bar": ((34.5, 6.5, EYE), (26.0, 17.0, 1.4), 16, False, 0.05),
        "hall_desk": ((35.0, 0.5, EYE), (24.0, -0.5, 2.4), 16, False, 0.05),
        "hall_front": ((29.5, -9.0, EYE), (43.0, 6.0, 2.2), 15, False, 0.05),
        "window_lounge": ((33.5, -24.2, EYE), (33.5, -34.0, 0.6), 15, False, 0.05),
        "window_lounge_in": ((37.0, -27.6, EYE + LOUNGE_U), (30.0, -33.5, -0.2), 15, False, 0.05),
        "window_bar": ((30.5, 22.5, EYE), (35.0, 34.0, 0.9), 15, False, 0.05),
        "window_down": ((36.2, 30.3, EYE), (35.6, 36.0, -3.6), 16, False, 0.05),
        "hall_ceiling": ((38.0, -12.0, 1.2), (30.0, 6.0, 6.0), 14, False, 0.05),
        "wear": ((150.0, -62.0, 22.0), (72.0, 0.0, 4.0), 24, False, 1.0),
        "wear_hall": ((34.5, 6.5, EYE), (26.0, 17.0, 1.4), 16, False, 0.05),
        "wear_deck": ((pad[0] + 4.0, pad[1] + 9.0, EYE), (DECK_F0, 4.0, 4.5), 18, False, 0.05),
        "collision": ((150.0, -62.0, 40.0), (60.0, 0.0, 2.0), 24, True, 1.0),
        "collision_hall": ((62.0, 0.0, 34.0), (40.0, 0.0, 0.0), 20, True, 1.0),
    }
    for name, (eye, target, lens, shadows, near) in all_views.items():
        if views is not None and name not in views:
            continue
        show_collision = name.startswith("collision")
        collision.hide_render = name != "collision"
        cutaway.hide_render = name != "collision_hall"
        station.hide_render = show_collision
        for helper in helpers:
            if helper is not cutaway:
                helper.hide_render = show_collision
        camera.location = to_blender(eye)
        if name == "top":
            camera.rotation_euler = (0.0, 0.0, 1.5707963)      # straight down, forward to the left
        else:
            camera.rotation_euler = (to_blender(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera_data.lens = lens
        camera_data.clip_start = near
        camera_data.clip_end = 400000.0
        shading.show_shadows = shadows
        shading.shadow_intensity = 0.35
        scene.display.light_direction = (0.35, 0.45, 0.82) if eye[0] > -100.0 else (-0.45, 0.70, 0.45)
        shading.color_type = "VERTEX" if name.startswith("wear") else "MATERIAL"
        shading.show_cavity = not name.startswith("far")
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    for helper in helpers:
        bpy.data.objects.remove(helper)
    station.hide_render = False
    collision.hide_render = False


# ----------------------------------------------------------------------------------------------
# Main.
# ----------------------------------------------------------------------------------------------

def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(arguments[0])
    views = option(arguments, "--views")
    views = None if views is None else ([] if views == "none" else views.split(","))
    parts = option(arguments, "--parts", "exterior,deck,hall").split(",")
    os.makedirs(out_dir, exist_ok=True)
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    import random
    info = {}
    if "exterior" in parts:
        import station_exterior
        station_exterior.build_exterior(random.Random(3))
    if "deck" in parts:
        import station_deck
        info["deck"] = station_deck.build_deck(random.Random(4))
    if "hall" in parts:
        import station_hall
        info["hall"] = station_hall.build_hall(random.Random(5))
    tally = {k: int(v) for k, v in sorted(kit.TALLY.items(), key=lambda item: -item[1])}
    print("TALLY (rough triangles per part) " + json.dumps(tally))
    station, counts = kit.finish_buckets(NAME)
    print("BUCKETS " + json.dumps(counts))
    kit.box_project_uvs(station.data)
    wear = kit.bake_wear(station, rays="--no-wear" not in arguments)
    station.data.calc_loop_triangles()
    triangles = len(station.data.loop_triangles)
    collision = kit.build_collision_object()
    collision.data.calc_loop_triangles()
    collision_triangles = len(collision.data.loop_triangles)
    print(f"BUILT {triangles} triangles, {len(station.data.vertices)} vertices, collision {collision_triangles} triangles "
          f"in {time.time() - started:.1f} s; wear per face corner {wear}")

    full = all(part in parts for part in ("exterior", "deck", "hall"))
    report = None
    spots = []
    if full:
        import station_checks
        report = station_checks.make_report(station, collision, info, triangles, collision_triangles, wear,
                                            run_checks="--no-checks" not in arguments)
        spots = [(spot["point"], spot["facing"]) for spot in report["npc_spots"]]
        spots += [((PADS[1][0] - 9.5, PADS[1][1] + 2.0, 0.0), (1, 0, 0)), ((PADS[0][0] - 10.5, PADS[0][1] + 1.2, 0.0), (-1, 0.3, 0))]
        for key in ("walk_check", "enclosure_check", "collision_check"):
            if key in report:
                print(key.upper() + " " + json.dumps(report[key]))

    if "--no-export" not in arguments and full:
        # The collision solids go out smooth-shaded so the exporter keeps their corners welded:
        # every solid is then still closed in the glb (flat shading would split each face off).
        collision.data.shade_smooth()
        for obj, filename in ((station, "station.glb"), (collision, "station_collision.glb")):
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
    render_previews(out_dir, views, station, collision, "--no-ship" not in arguments and full, spots)
    print(f"DONE in {time.time() - started:.1f} s")


main()
