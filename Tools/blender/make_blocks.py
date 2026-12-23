"""Builds the building blocks (blocks_kit.py, blocks_parts.py) with headless Blender.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_blocks.py -- out_dir [options]

    options:  --only tin_wall,pad_24   build only these blocks (the catalogue file is then not rewritten)
              --no-wear                skip the slow part of the Wear colour bake
              --no-export              skip the glb files and blocks.json (quick look while iterating)
              --views none             no pictures (default: the catalogue sheets, one per family)

Writes, into out_dir: <id>.glb and <id>_c.glb for every block (the model, and the plain solids that are stood on
and bumped into); blocks.json, the catalogue (each block's family, kind, size, triangles, lamps and places for
people, and the roles' stand-in surfaces); and sheet_<family>.png, every block of a family stood out in rows.
"""

import json
import math
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(str(Path(__file__).resolve().parents[1]/"assets"))

import bpy                                                      # noqa: E402
import bmesh                                                    # noqa: E402
from mathutils import Vector                                    # noqa: E402

import outpost_kit as kit                                       # noqa: E402
import blocks_kit as bk                                         # noqa: E402
import blocks_parts                                             # noqa: E402,F401
import calm_worn_faces                                          # noqa: E402

VERSION = 2


def option(arguments, name, default=None):
    return arguments[arguments.index(name) + 1] if name in arguments else default


def export(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_image_format="NONE",
                              export_yup=True, export_normals=True, export_texcoords=True, export_materials="EXPORT",
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)


def bounds_of(obj):
    """In block space (f, r, u)."""
    points = [kit.from_blender(v.co) for v in obj.data.vertices]
    return {axis: [round(min(p[i] for p in points), 3), round(max(p[i] for p in points), 3)] for i, axis in enumerate("fru")}


def person(point):
    """A 1.8 m figure for scale (pictures only)."""
    bm = bmesh.new()
    for lo, hi in (((-0.11, -0.19, 0.0), (0.11, -0.03, 0.86)), ((-0.11, 0.03, 0.0), (0.11, 0.19, 0.86)), ((-0.13, -0.22, 0.86), (0.13, 0.22, 1.50)),
                   ((-0.07, -0.30, 0.90), (0.07, -0.22, 1.46)), ((-0.07, 0.22, 0.90), (0.07, 0.30, 1.46)), ((-0.10, -0.10, 1.55), (0.12, 0.10, 1.80))):
        verts = [bm.verts.new(Vector(point) + Vector((x, y, z))) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        for face in kit.BOX_FACES:
            bm.faces.new([verts[i] for i in face])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("person")
    bm.to_mesh(mesh)
    bm.free()
    found = bpy.data.materials.get("person") or bpy.data.materials.new("person")
    found.diffuse_color = (0.30, 0.36, 0.55, 1.0)
    mesh.materials.append(found)
    obj = bpy.data.objects.new("person", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def setup_render():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("World")
    world.color = (0.55, 0.66, 0.80)
    scene.world = world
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
    shading.show_shadows = True
    shading.shadow_intensity = 0.35
    shading.show_object_outline = False
    scene.display.shadow_focus = 0.6
    scene.display.render_aa = "8"
    scene.render.resolution_x, scene.render.resolution_y = 2400, 1350
    scene.view_settings.view_transform = "Standard"
    return camera, camera_data


def look(camera, camera_data, eye, target, lens=50.0):
    camera.location = eye
    direction = Vector(target) - Vector(eye)
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera_data.lens = lens
    camera_data.clip_start, camera_data.clip_end = 0.1, 4000.0


def sheets(out_dir, built, catalogue):
    """Every block of a family stood out in rows on the ground, a figure beside each row for scale."""
    camera, camera_data = setup_render()
    ground_mesh = bpy.data.meshes.new("ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=2000.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -0.52))
    bm.to_mesh(ground_mesh)
    bm.free()
    found = bpy.data.materials.new("ground")
    found.diffuse_color = (0.33, 0.35, 0.33, 1.0)
    ground_mesh.materials.append(found)
    ground = bpy.data.objects.new("ground", ground_mesh)
    bpy.context.scene.collection.objects.link(ground)
    families = []
    for name in built:
        family = catalogue[name]["family"]
        if family not in families:
            families.append(family)
    for obj in built.values():
        obj.hide_render = True
    for family in families:
        names = [name for name in built if catalogue[name]["family"] == family]
        # Rows run along block F (Blender -Y), each some 46 m long; rows step back along block -R (Blender +X), so
        # every block's +R side, its front, faces the camera standing off toward Blender -X.
        cursor, row_at, row_depth = 0.0, 0.0, 0.0
        longest, tallest = 0.0, 0.0
        figures = []
        for name in names:
            b = catalogue[name]["bounds"]
            width = b["f"][1] - b["f"][0] + 1.6
            if cursor + width > 46.0 and cursor > 0.0:
                cursor = 0.0
                row_at += row_depth + 1.5
                row_depth = 0.0
            if cursor == 0.0:
                figures.append(person((row_at - 0.5, 1.2, -0.5)))
            obj = built[name]
            # (Its front edge, max r, on the row's line; its min f at the cursor.)
            obj.location = (row_at + b["r"][1], -(cursor - b["f"][0]), 0.0)
            obj.hide_render = False
            cursor += width
            row_depth = max(row_depth, b["r"][1] - b["r"][0])
            longest = max(longest, cursor)
            tallest = max(tallest, b["u"][1])
        deep = row_at + row_depth
        middle = Vector((deep / 2, -longest / 2, min(tallest, 16.0) * 0.35))
        reach = max(deep * 0.8, longest * 0.56, tallest * 0.8, 8.0)
        look(camera, camera_data, middle + Vector((-reach * 1.25 - 6.0, reach * 0.3, reach * 0.7 + 5.0)), middle, lens=36.0)
        bpy.context.scene.render.filepath = os.path.join(out_dir, f"sheet_{family}.png")
        bpy.ops.render.render(write_still=True)
        # And from the other side (a wall's inside, a prop's back).
        look(camera, camera_data, middle + Vector((reach * 1.25 + 6.0, -reach * 0.3, reach * 0.7 + 5.0)), middle, lens=36.0)
        bpy.context.scene.render.filepath = os.path.join(out_dir, f"sheet_{family}_back.png")
        bpy.ops.render.render(write_still=True)
        for obj in figures:
            bpy.data.objects.remove(obj)
        for name in names:
            built[name].hide_render = True
        print(f"SHEET {family}: {len(names)} blocks")


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(arguments[0])
    only = option(arguments, "--only")
    only = None if only is None else only.split(",")
    views = option(arguments, "--views")
    os.makedirs(out_dir, exist_ok=True)
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    catalogue = {}
    built = {}
    total = 0
    for name, entry in bk.BLOCKS.items():
        if only is not None and name not in only:
            continue
        began = time.time()
        bk.reset()
        entry["build"]()
        obj, _ = kit.finish_buckets(name)
        kit.box_project_uvs(obj.data)
        wear_stats = kit.bake_wear(obj, rays="--no-wear" not in arguments)
        obj.data.calc_loop_triangles()
        triangles = len(obj.data.loop_triangles)
        # Builder checks: non-empty mesh, UV map present, Wear vertex color layer present, valid bounds
        assert triangles > 0, f"BLOCK {name} has 0 triangles"
        assert obj.data.uv_layers and len(obj.data.uv_layers[0].data) == len(obj.data.loops), f"BLOCK {name} missing UVMap"
        assert "Wear" in obj.data.color_attributes, f"BLOCK {name} missing Wear vertex colors"
        collision = kit.build_collision_object(name + "_c")
        collision.data.calc_loop_triangles()
        bounds = bounds_of(obj)
        assert all(bounds[ax][1] >= bounds[ax][0] for ax in "fru"), f"BLOCK {name} has invalid bounds {bounds}"
        catalogue[name] = {
            "family": entry["family"], "kind": entry["kind"], "cells": entry["cells"], "tags": entry["tags"], "note": entry["note"],
            "triangles": triangles, "collision_triangles": len(collision.data.loop_triangles), "bounds": bounds,
            "slots": [slot.name for slot in obj.material_slots], "wear": wear_stats,
            "lights": [dict(light) for light in kit.LIGHTS], "spots": [dict(spot) for spot in kit.NPC_SPOTS], "walks": [list(walk) for walk in bk.WALKS],
        }
        if "--no-export" not in arguments:
            export(obj, os.path.join(out_dir, name + ".glb"))
            calm_worn_faces.calm(Path(out_dir)/(name + ".glb"), Path(out_dir)/(name + ".glb"))     # no chips all over flat faces
            export(collision, os.path.join(out_dir, name + "_c.glb"))
        bpy.data.objects.remove(collision)
        built[name] = obj
        total += triangles
        print(f"BLOCK {name}: {triangles} triangles, {catalogue[name]['collision_triangles']} to bump into, "
              f"{len(kit.LIGHTS)} lamps, {len(kit.NPC_SPOTS)} spots, {time.time() - began:.1f} s")
    print(f"BUILT {len(built)} blocks, {total} triangles in all, in {time.time() - started:.1f} s")

    if "--no-export" not in arguments and only is None:
        roles = {name: {"base_color": list(entry[1]), "metallic": entry[2], "roughness": entry[3], "glow_nits": list(entry[4]) if entry[4] else None, "paint": entry[5]}
                 for name, entry in bk.ROLES.items()}
        with open(os.path.join(out_dir, "blocks.json"), "w") as handle:
            json.dump({"version": VERSION, "grid_m": bk.M, "storey_m": bk.H, "wall_m": bk.T,
                       "comment": "Block space, metres: f, r, u. See Tools/blender/blocks_kit.py for how each kind of block lies on the grid.",
                       "roles": roles, "blocks": catalogue}, handle, indent=1)
        print("CATALOGUE written")
    if views != "none":
        sheets(out_dir, built, catalogue)
    print(f"DONE in {time.time() - started:.1f} s")


main()
