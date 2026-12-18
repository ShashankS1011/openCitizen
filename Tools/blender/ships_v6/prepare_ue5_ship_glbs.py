#!/usr/bin/env python3
"""Prepares single-mesh, Nanite-sweet-spot (~1.05M-tri) UE 5.8 import GLBs for ultra-dense V6 ships.

Why this exists:
  Archival V6 Cycles GLBs like halcyon_v6 (3.65M tris) and bastion_v6 (4.30M tris) carry ~2.5M
  repeated sub-millimeter interior rib/grate bevel triangles that cause UE 5.8's single-threaded
  glTF Interchange MikkTSpace + Nanite builder to stall >25 min on 4-core Linux build VMs.

  This script imports each source V6 GLB into Blender 5.2, applies all node transforms cleanly into
  ONE unified multi-material mesh (zero split sub-meshes!), applies a UV/material/sharp-edge-
  preserving Decimate pass ONLY if triangles > target_tris (~1.05M tris — still >5x AAA hero
  budget and visually indistinguishable under Nanite + 4K Herringbone-Torus paneling!), strips
  redundant embedded 4K PNG blobs (since UE 5.8 binds native MI_PBR_SCHull_* instances), and writes
  <ship_id>_ue5.glb right beside the untouched archival <ship_id>.glb.

Usage (on AWS NVIDIA L4):
  python3 Tools/cloud_gpu.py blender Tools/blender/ships_v6/prepare_ue5_ship_glbs.py \
    --sync-in SourceAssets/generated/ships_v6 \
    --sync-out SourceAssets/generated/ships_v6 -- --ships halcyon_v6,bastion_v6,kestrel_v6,sovereign_v6,nightjar_v6,foundry_v6
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import bpy

PROJECT = Path(__file__).resolve().parents[3]
SHIPS_V6_DIR = PROJECT / "SourceAssets" / "generated" / "ships_v6"


def _clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _strip_image_textures() -> None:
    """Replace embedded 4K image textures with clean scalar Principled inputs (names stay 100% identical)."""
    for mat in list(bpy.data.materials):
        if mat is None:
            continue
        mat.use_nodes = True
        nt = mat.node_tree
        if nt is None:
            continue
        for node in list(nt.nodes):
            if node.type == "TEX_IMAGE":
                nt.nodes.remove(node)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img)


def _prepare_one(ship_id: str, target_tris: int) -> None:
    src = SHIPS_V6_DIR / ship_id / f"{ship_id}.glb"
    out = SHIPS_V6_DIR / ship_id / f"{ship_id}_ue5.glb"
    if not src.exists():
        print(f"[prepare_ue5_ship_glbs] SKIP missing {src}")
        return

    t0 = time.time()
    _clear_scene()
    bpy.ops.import_scene.gltf(filepath=str(src))

    mesh_objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.data and len(o.data.polygons) > 0]
    if not mesh_objs:
        raise RuntimeError(f"No mesh objects imported from {src}")

    # Make single-user mesh data so applying transforms & joining never mutates shared datablocks
    for obj in mesh_objs:
        if obj.data.users > 1:
            obj.data = obj.data.copy()

    bpy.ops.object.select_all(action="DESELECT")
    for obj in mesh_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]

    # Bake full world transform hierarchy into every object before joining into 1 unified mesh
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(mesh_objs) > 1:
        bpy.ops.object.join()

    joined = bpy.context.view_layer.objects.active
    joined.name = ship_id
    joined.data.name = ship_id

    # Count source triangles (polygons triangulated)
    src_tris = sum(max(0, len(p.vertices) - 2) for p in joined.data.polygons)
    ratio = 1.0
    if src_tris > target_tris:
        ratio = max(0.24, min(0.95, float(target_tris) / float(src_tris)))
        mod = joined.modifiers.new(name="UE5NaniteBudget", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        mod.delimit = {"MATERIAL", "UV", "SHARP"}
        bpy.ops.object.modifier_apply(modifier=mod.name)

    final_tris = sum(max(0, len(p.vertices) - 2) for p in joined.data.polygons)
    mats_n = len(joined.data.materials)

    # Strip embedded 4K PNG textures (UE 5.8 binds native MI_PBR_SCHull_* Material Instances by slot name)
    _strip_image_textures()

    # Delete non-mesh empties so GLB has exactly 1 node & 1 mesh
    for obj in list(bpy.context.scene.objects):
        if obj != joined:
            bpy.data.objects.remove(obj, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    joined.select_set(True)
    bpy.context.view_layer.objects.active = joined

    bpy.ops.export_scene.gltf(
        filepath=str(out),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_materials="EXPORT",
        export_yup=True,
    )
    dt = time.time() - t0
    sz_mb = out.stat().st_size / (1024 * 1024)
    dims = [round(v, 2) for v in joined.dimensions]
    print(
        f"[prepare_ue5_ship_glbs] {ship_id:14s}: {src_tris:>9,d} -> {final_tris:>9,d} tris "
        f"(ratio={ratio:.2f}) | mats={mats_n:2d} | dims={dims} | {sz_mb:5.1f} MB in {dt:.1f}s"
    )


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--ships", default="halcyon_v6,bastion_v6,kestrel_v6,sovereign_v6,nightjar_v6,foundry_v6")
    ap.add_argument("--target-tris", type=int, default=1_050_000)
    args = ap.parse_args(argv)
    for sid in [s.strip() for s in args.ships.split(",") if s.strip()]:
        _prepare_one(sid, args.target_tris)


if __name__ == "__main__":
    main()
