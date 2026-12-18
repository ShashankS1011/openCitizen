"""Turns a film-resolution scanned model into game-resolution meshes, with headless Blender.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/prepare_model.py -- \
        in.gltf out_dir --triangles 40000 [--only REGEX] [--scale 1.0] [--inspect]

Poly Haven's trees are millions of triangles each. Without Nanite (an M1 Mac, or any low-end
target) a forest of those cannot be drawn, so this makes the base meshes that Unreal then builds
its levels of detail from. The full-resolution source stays untouched for a later Nanite build.

A Poly Haven model file usually holds several variants side by side (three trees, six rocks).
Each becomes its own .glb: at most --triangles triangles, origin on the ground under its centre,
+Z up, real-world scale, textures embedded. A JSON report lists what was written.
"""

import argparse
import json
import os
import re
import sys

import bpy
from mathutils import Matrix, Vector


def triangle_count(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def world_bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    low = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    high = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return low, high


def clean_name(name):
    for suffix in ("_LOD0", "_lod0"):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
    return name


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("output_dir")
    parser.add_argument("--triangles", type=int, default=40000, help="limit per variant")
    parser.add_argument("--only", default="", help="regular expression: keep only the variants whose name matches")
    parser.add_argument("--scale", type=float, default=1.0, help="resize every variant by this factor")
    parser.add_argument("--inspect", action="store_true", help="report on the source and stop")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=args.source)
    meshes = sorted((obj for obj in bpy.context.scene.objects if obj.type == "MESH"), key=lambda o: o.name)
    if args.only:
        meshes = [obj for obj in meshes if re.search(args.only, clean_name(obj.name))]
    if not meshes:
        raise SystemExit("no meshes in " + args.source)

    variants = []
    for obj in meshes:
        low, high = world_bounds(obj)
        variants.append({
            "name": clean_name(obj.name),
            "source_triangles": triangle_count(obj),
            "size_m": [round(high[i] - low[i], 3) for i in range(3)],
        })
    if args.inspect:
        print("REPORT " + json.dumps({"source": args.source, "variants": variants}))
        return

    os.makedirs(args.output_dir, exist_ok=True)
    for obj, variant in zip(meshes, variants):
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        # Detach from any parent but keep the world placement, then bake it into the vertices.
        placement = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = Matrix.Scale(args.scale, 4) @ placement
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

        if variant["source_triangles"] > args.triangles:
            modifier = obj.modifiers.new("Decimate", "DECIMATE")
            modifier.ratio = args.triangles / variant["source_triangles"]
            bpy.ops.object.modifier_apply(modifier=modifier.name)

        # Origin on the ground, under the middle of the variant.
        low, high = world_bounds(obj)
        base = Vector(((low.x + high.x) * 0.5, (low.y + high.y) * 0.5, low.z))
        obj.data.transform(Matrix.Translation(-base))
        obj.data.update()

        low, high = world_bounds(obj)
        variant["triangles"] = triangle_count(obj)
        variant["size_m"] = [round(high[i] - low[i], 3) for i in range(3)]
        variant["file"] = variant["name"] + ".glb"
        bpy.ops.export_scene.gltf(
            filepath=os.path.join(args.output_dir, variant["file"]),
            export_format="GLB",
            use_selection=True,
            export_apply=True,
        )

    report = {"source": args.source, "variants": variants}
    with open(os.path.join(args.output_dir, "report.json"), "w") as handle:
        json.dump(report, handle, indent=2)
    print("REPORT " + json.dumps(report))


main()
