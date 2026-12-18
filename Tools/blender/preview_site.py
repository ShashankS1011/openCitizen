"""Pictures of a place put together from blocks (Tools/sites/sitegen.py), with headless Blender.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/preview_site.py -- site.json out_dir [--views aerial_sw,street]

Loads each block the place uses once (SourceAssets/generated/blocks/<id>.glb), stands a copy at every place the
site's file says, each in its palette's colours, with a figure wherever someone stands or sits, and renders the
views the site's file names (preview_<site>_<view>.png). For looking at, before any of it goes near the game.
"""

import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy                                                      # noqa: E402
import bmesh                                                    # noqa: E402
from mathutils import Vector                                    # noqa: E402

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BLOCKS = os.path.join(PROJECT, "SourceAssets", "generated", "blocks")
BOX_FACES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def to_blender(p):
    return Vector((-p[1], -p[0], p[2]))


def shown(colour):
    """A linear colour as the plain renderer should show it."""
    return tuple(max(0.0, min(1.0, c)) ** (1.0 / 2.2) for c in colour)


def material_for(palette_name, role, palette, roles):
    name = f"{palette_name}:{role}"
    found = bpy.data.materials.get(name)
    if found:
        return found
    found = bpy.data.materials.new(name)
    entry = dict(roles.get(role, {"base_color": [0.3, 0.3, 0.3], "metallic": 0.0, "roughness": 0.5, "glow_nits": None}))
    entry.update(palette.get(role, {}))
    glow = entry.get("glow_nits")
    if role == "glass":
        found.diffuse_color = (0.10, 0.22, 0.26, 0.3)
    elif glow:
        top = max(glow)
        found.diffuse_color = (*[min(1.0, 0.25 + 0.75 * c / top) for c in glow], 1.0)
    else:
        found.diffuse_color = (*shown(entry["base_color"]), 1.0)
    found.metallic = entry.get("metallic", 0.0)
    found.roughness = entry.get("roughness", 0.5)
    return found


def load_block(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(BLOCKS, name + ".glb"))
    made = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    mesh = made[0].data
    for obj in [o for o in bpy.data.objects if o not in before]:
        bpy.data.objects.remove(obj)
    return mesh


def person(point, facing, pose, material):
    bm = bmesh.new()
    f = Vector((facing[0], facing[1], 0.0))
    f = f.normalized() if f.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    side = Vector((-f[1], f[0], 0.0))
    lift = 0.0 if pose != "sit" else -0.35
    for lo, hi in (((-0.11, -0.19, 0.0), (0.11, -0.03, 0.86)), ((-0.11, 0.03, 0.0), (0.11, 0.19, 0.86)), ((-0.13, -0.22, 0.86), (0.13, 0.22, 1.50)),
                   ((-0.07, -0.30, 0.90), (0.07, -0.22, 1.46)), ((-0.07, 0.22, 0.90), (0.07, 0.30, 1.46)), ((-0.10, -0.10, 1.55), (0.12, 0.10, 1.80))):
        verts = []
        for x in (lo[0], hi[0]):
            for y in (lo[1], hi[1]):
                for z in (lo[2], hi[2]):
                    verts.append(bm.verts.new(to_blender(Vector(point) + f * x + side * y + Vector((0, 0, max(z + lift, 0.0) if z > 0 else 0.0)))))
        for face in BOX_FACES:
            bm.faces.new([verts[i] for i in face])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("person")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    obj = bpy.data.objects.new("person", mesh)
    bpy.context.scene.collection.objects.link(obj)


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    site_paths = [os.path.abspath(each) for each in arguments[0].split(",")]
    site_path, out_dir = site_paths[0], os.path.abspath(arguments[1])
    board = arguments[arguments.index("--board") + 1] if "--board" in arguments else None
    only = arguments[arguments.index("--views") + 1].split(",") if "--views" in arguments else None
    global BLOCKS
    if "--blocks" in arguments:
        BLOCKS = os.path.abspath(arguments[arguments.index("--blocks") + 1])
    os.makedirs(out_dir, exist_ok=True)
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with open(site_path) as handle:
        site = json.load(handle)
    with open(os.path.join(BLOCKS, "blocks.json")) as handle:
        roles = json.load(handle)["roles"]
    scene = bpy.context.scene
    meshes = {}
    variants = {}

    def lay_out(site, offset=(0.0, 0.0)):
        palette_names = site["palette_names"]
        for block_index, palette_index, f, r, u, yaw in site["instances"]:
            name = site["blocks"][block_index]
            palette_name = palette_names[palette_index]
            key = (name, palette_name)
            if key not in variants:
                if name not in meshes:
                    meshes[name] = load_block(name)
                mesh = meshes[name].copy()
                for slot in range(len(mesh.materials)):
                    role = mesh.materials[slot].name.split(".")[0]
                    mesh.materials[slot] = material_for(palette_name, role, site["palettes"][palette_name], roles)
                variants[key] = mesh
            obj = bpy.data.objects.new(name, variants[key])
            obj.location = to_blender((f + offset[0], r + offset[1], u))
            obj.rotation_euler = (0.0, 0.0, -math.radians(yaw))
            scene.collection.objects.link(obj)

    if board:
        # Several places stood out on one field, three to a row, to be looked over together.
        columns = 4
        spread = (250.0, 230.0)
        rows = (len(site_paths) + columns - 1) // columns
        for index, path in enumerate(site_paths):
            with open(path) as handle:
                each = json.load(handle)
            fs = [instance[2] for instance in each["instances"]]
            rs = [instance[3] for instance in each["instances"]]
            lay_out(each, ((index % columns - (columns - 1) / 2) * spread[0] - (min(fs) + max(fs)) / 2, (index // columns - (rows - 1) / 2) * spread[1] - (min(rs) + max(rs)) / 2))
            print(f"PLACE {index}: {each['name']}, {each.get('title', '')}, a {each.get('kind', '')} of wealth {each.get('wealth', '?')}")
        site = dict(site, name=board, npc_spots=[], views=[
            {"name": "board", "eye": [0.0, 30.0, 900.0], "target": [0.0, 0.0, 0.0], "lens": 50.0, "ortho": max(columns * spread[0], rows * spread[1] * 16 / 9) * 1.02},
            {"name": "board_low", "eye": [-columns * spread[0] * 0.2, rows * spread[1] * 0.5 + 420.0, 300.0], "target": [0.0, -40.0, 0.0], "lens": 36.0}])
        only = None
    else:
        lay_out(site)
    figure = bpy.data.materials.new("figure")
    figure.diffuse_color = (0.30, 0.36, 0.55, 1.0)
    for spot in site["npc_spots"]:
        person(spot["point"], spot["facing"], spot["pose"], figure)

    ground_mesh = bpy.data.meshes.new("ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=3000.0)
    bm.to_mesh(ground_mesh)
    bm.free()
    ground = bpy.data.materials.new("ground")
    ground.diffuse_color = (0.36, 0.33, 0.27, 1.0) if site.get("wealth", 1) < 2 else (0.24, 0.30, 0.18, 1.0)
    ground_mesh.materials.append(ground)
    scene.collection.objects.link(bpy.data.objects.new("ground", ground_mesh))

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
    shading.show_shadows = not board
    shading.shadow_intensity = 0.35
    shading.show_object_outline = False
    scene.display.shadow_focus = 0.6
    scene.display.render_aa = "8"
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.view_settings.view_transform = "Standard"
    print(f"SET UP {len(site['instances'])} blocks, {len(variants)} kinds in their colours, in {time.time() - started:.1f} s")
    for view in site["views"]:
        if only and view["name"] not in only:
            continue
        eye, target = to_blender(view["eye"]), to_blender(view["target"])
        camera.location = eye
        camera.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
        camera_data.lens = view.get("lens", 35.0)
        camera_data.type = "ORTHO" if view.get("ortho") else "PERSP"
        if view.get("ortho"):
            camera_data.ortho_scale = view["ortho"]
        camera_data.clip_start, camera_data.clip_end = 0.1, 5000.0
        scene.render.filepath = os.path.join(out_dir, f"preview_{site['name']}_{view['name']}.png")
        bpy.ops.render.render(write_still=True)
        print(f"VIEW {view['name']}")
    print(f"DONE in {time.time() - started:.1f} s")


main()
