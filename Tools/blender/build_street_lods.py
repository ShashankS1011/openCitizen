"""Compact, one-section versions of the project's painted background figures.

blender -b -P Tools/blender/build_street_lods.py -- --roles all
The original skeleton, painted vertex variation, outfit palette and heights
are retained. Production portraits continue to use the full MetaHuman rig.
"""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
PEOPLE = ROOT / "SourceAssets/generated/people"
OUTPUT = ROOT / "SourceAssets/generated/street_lods"


def read(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = .01
    scene.render.fps = 30
    bpy.ops.import_scene.fbx(filepath=str(path), use_anim=False,
                             automatic_bone_orientation=False, ignore_leaf_bones=False,
                             colors_type="SRGB")
    arm, = [o for o in scene.objects if o.type == "ARMATURE"]
    obj, = [o for o in scene.objects if o.type == "MESH"]
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    return arm, obj


def positions(arm):
    return {bone.name: arm.matrix_world @ bone.head_local for bone in arm.data.bones}


def bounds(obj):
    coords = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return [min(c[i] for c in coords) for i in range(3)] + [max(c[i] for c in coords) for i in range(3)]


def bake_colours(obj, looks):
    mesh = obj.data
    brush = mesh.color_attributes[0]
    if brush.domain != "CORNER":
        raise RuntimeError("Expected the character's per-corner layer")
    baked = []
    for slot in obj.material_slots:
        surface = looks[slot.name.split(".")[0]]
        base = [float(c) * .56 for c in surface["base_color"]]
        dye = surface.get("kind", "cloth") in ("cloth", "leather")
        baked.append((base, 1. if dye else 0.))
    for face in mesh.polygons:
        base, mask = baked[face.material_index]
        for i in face.loop_indices:
            sample = brush.data[i]
            red, green, blue, _ = sample.color
            sample.color = (red*base[0], green*base[1], blue*base[2], mask)
        face.material_index = 0
    mesh.materials.clear()
    mesh.materials.append(bpy.data.materials.new("StreetFabric"))


def simplify(obj, goal):
    mesh = obj.data
    mesh.calc_loop_triangles()
    initial = len(mesh.loop_triangles)
    # Preserve silhouette and joints through a quadric decimation of the whole
    # assembled actor. Group weights and baked colour follow each collapse.
    mod = obj.modifiers.new("Street reduction", "DECIMATE")
    mod.ratio = min(1., goal / initial)
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(lock_active=False)
    mesh = obj.data
    mesh.calc_loop_triangles()
    if not all(v.groups for v in mesh.vertices):
        raise RuntimeError("Unweighted vertices after decimation")
    if len(mesh.loop_triangles) > goal * 1.1 or len(mesh.loop_triangles) < goal * .80:
        raise RuntimeError(f"Unexpected mesh size {len(mesh.loop_triangles)}")
    return initial, len(mesh.loop_triangles)


def build(role, report, goal):
    arm, obj = read(PEOPLE / role / f"{role}.fbx")
    reference = positions(arm)
    extent = bounds(obj)
    print(f"[Street] {role} arm={arm.name} bones={len(reference)} z={extent[2]:.2f}..{extent[5]:.2f}", flush=True)
    if not 135 < extent[5] - extent[2] < 219:
        raise RuntimeError("Invalid source figure height")
    bake_colours(obj, report[role]["materials"])
    before, after = simplify(obj, goal)
    arm.select_set(True)
    obj.name = "SK_Street_" + role
    arm.name = "root"
    path = OUTPUT / f"{obj.name}.fbx"
    bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types={"ARMATURE","MESH"},
                             add_leaf_bones=False, use_armature_deform_only=False, bake_anim=False,
                             apply_unit_scale=True, colors_type="SRGB", mesh_smooth_type="FACE")
    verify, imported = read(path)
    check = positions(verify)
    if set(reference) != set(check):
        raise RuntimeError(f"Changed skeleton {set(reference) ^ set(check)}")
    joint_error = max((check[k]-p).length for k,p in reference.items())
    extent_error = max(abs(a-b) for a,b in zip(extent, bounds(imported)))
    if joint_error > .08 or extent_error > 2.25:
        raise RuntimeError(f"After round trip joint error {joint_error} cm, extent error {extent_error} cm")
    if len(imported.data.materials) != 1 or len(imported.data.color_attributes) != 1:
        raise RuntimeError("Expected one material and one vertex colour layer")
    result = dict(original=before, triangles=after, vertices=len(imported.data.vertices),
                  bones=len(check), sections=1, max_bone_error_cm=round(joint_error, 5),
                  max_bounds_error_cm=round(extent_error, 3))
    print(f"[Street] {role} {result}", flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--roles", default="all")
    parser.add_argument("--triangles", type=int, default=5600)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    report = json.loads((PEOPLE/"report.json").read_text())
    roles = [key for key, data in report.items() if isinstance(data, dict) and "fbx" in data]
    roles = roles if args.roles == "all" else args.roles.split(",")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results = {role:build(role,report,args.triangles) for role in roles}
    (OUTPUT/"report.json").write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")

