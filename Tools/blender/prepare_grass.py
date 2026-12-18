"""Turns Poly Haven's scanned grass (grass_medium_01) into the three rings of grass the planet draws.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/prepare_grass.py -- \
        SourceAssets/polyhaven/grass_medium_01 out_dir

  near  the scan's own clumps of modelled blades, for the ground at your feet
  mid   crossed cards carrying the scan's pictures of whole clumps
  far   the same pictures on wider cards, read as texture, not as plants

Every mesh uses the scan's one texture sheet, so one material draws all three rings.

What the engine's grass material reads from each vertex:
  colour R   0 at the root to 1 at the tip (shading, and how far wind moves it)
  normal     tilted most of the way to straight up, so a field of grass is lit as one soft
             surface, the same as the ground under it, and does not sparkle blade by blade

report.json lists the meshes and the sheet's average blade colour (linear), which the material
divides out so that grass takes its colour from the same function as the ground.
"""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ASSET = "grass_medium_01"
SHEET = 1024.0

# The scan's clumps are lawn-sized; this makes them meadow-sized.
NEAR_SCALE = 1.7
NEAR_VARIANTS = ["tall_a", "tall_b", "tall_c", "small_a", "small_b", "mid_b", "mid_c"]

# Where the pictures of whole clumps sit on the texture sheet: x0, x1, y0, y1 in pixels, y up
# from the bottom edge.
PICTURES = {
    "a": (30, 208, 3, 134),
    "b": (242, 511, 3, 110),
    "c": (587, 810, 3, 138),
    "d": (206, 560, 100, 266),
    "e": (599, 842, 142, 250),
}
# ring: cards per clump, metres per pixel across, metres per pixel up
CARD_RINGS = {
    "mid": (3, 0.0032, 0.0032),
    "far": (2, 0.0065, 0.0040),
}
UP = Vector((0.0, 0.0, 1.0))
UP_SHARE = 0.7  # how far normals are tilted toward straight up


def finish_mesh(obj):
    """Root-to-tip vertex colour, normals bent upward, one plain material."""
    mesh = obj.data
    top = max(v.co.z for v in mesh.vertices) or 1.0
    while mesh.color_attributes:
        mesh.color_attributes.remove(mesh.color_attributes[0])
    layer = mesh.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    for vertex in mesh.vertices:
        layer.data[vertex.index].color = (max(0.0, min(1.0, vertex.co.z / top)), 0.5, 0.0, 1.0)
    mesh.color_attributes.active_color = layer
    normals = []
    for vertex in mesh.vertices:
        normal = vertex.normal.copy()
        if normal.z < 0.0:
            normal = -normal
        normals.append((normal * (1.0 - UP_SHARE) + UP * UP_SHARE).normalized())
    mesh.normals_split_custom_set_from_vertices(normals)
    mesh.materials.clear()
    mesh.materials.append(bpy.data.materials.get("grass") or bpy.data.materials.new("grass"))


def export(obj, out_dir, name):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, name + ".glb"), export_format="GLB",
                              use_selection=True, export_apply=True, export_vertex_color="ACTIVE",
                              export_all_vertex_colors=True, export_image_format="NONE")
    obj.data.calc_loop_triangles()
    low = [min(v.co[i] for v in obj.data.vertices) for i in range(3)]
    high = [max(v.co[i] for v in obj.data.vertices) for i in range(3)]
    return {"name": name, "file": name + ".glb", "triangles": len(obj.data.loop_triangles),
            "size_m": [round(high[i] - low[i], 3) for i in range(3)]}


def near_clump(source, name):
    obj = source
    placement = obj.matrix_world.copy()
    obj.parent = None
    obj.matrix_world = Matrix.Scale(NEAR_SCALE, 4) @ placement
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    base = Vector(((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, min(v.co.z for v in obj.data.vertices)))
    obj.data.transform(Matrix.Translation(-base))
    obj.data.update()
    obj.name = name
    finish_mesh(obj)
    return obj


def card_clump(name, rect, cards, metres_across, metres_up):
    x0, x1, y0, y1 = rect
    half = (x1 - x0) * metres_across * 0.5
    height = (y1 - y0) * metres_up
    vertices, faces, uvs = [], [], []
    for card in range(cards):
        angle = math.pi * card / cards + 0.3
        side = Vector((math.cos(angle), math.sin(angle), 0.0))
        first = len(vertices)
        vertices += [side * -half, side * half, side * half + UP * height, side * -half + UP * height]
        uvs += [(x0 / SHEET, y0 / SHEET), (x1 / SHEET, y0 / SHEET), (x1 / SHEET, y1 / SHEET), (x0 / SHEET, y1 / SHEET)]
        faces.append((first, first + 1, first + 2, first + 3))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    layer = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        layer.data[loop.index].uv = uvs[loop.vertex_index]
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    finish_mesh(obj)
    # A flat card has a sideways normal; for these the light should see only "up".
    mesh.normals_split_custom_set_from_vertices([UP] * len(mesh.vertices))
    return obj


def srgb_to_linear(values):
    return np.where(values <= 0.04045, values / 12.92, ((values + 0.055) / 1.055) ** 2.4)


def average_blade_colour(folder):
    """The sheet's mean colour over the pixels that are blade, in linear light."""
    def pixels(suffix):
        image = bpy.data.images.load(os.path.join(folder, "textures", f"{ASSET}_{suffix}_1k.jpg"))
        width, height = image.size
        return np.array(image.pixels[:], dtype=np.float32).reshape(height, width, 4)
    alpha = pixels("alpha")[:, :, 0]
    colour = srgb_to_linear(pixels("diff")[:, :, :3])
    weight = (alpha > 0.5).astype(np.float32)
    return [float((colour[:, :, i] * weight).sum() / weight.sum()) for i in range(3)]


def main():
    folder, out_dir = sys.argv[sys.argv.index("--") + 1:][:2]
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(folder, f"{ASSET}_1k.gltf"))
    sources = {obj.name.replace("_LOD0", "").replace(ASSET + "_", ""): obj
               for obj in bpy.context.scene.objects if obj.type == "MESH"}

    meshes = []
    for variant in NEAR_VARIANTS:
        if variant not in sources:
            raise SystemExit(f"{ASSET} has no variant {variant}")
        name = f"grass_near_{variant}"
        meshes.append(export(near_clump(sources[variant], name), out_dir, name))
    for ring, (cards, across, up) in CARD_RINGS.items():
        for letter, rect in PICTURES.items():
            name = f"grass_{ring}_{letter}"
            meshes.append(export(card_clump(name, rect, cards, across, up), out_dir, name))

    report = {"source": folder, "mean_linear": [round(c, 5) for c in average_blade_colour(folder)], "variants": meshes}
    with open(os.path.join(out_dir, "report.json"), "w") as handle:
        json.dump(report, handle, indent=2)
    print("REPORT " + json.dumps(report))


main()
