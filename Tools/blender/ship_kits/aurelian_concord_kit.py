#!/usr/bin/env python3
"""Aurelian Works & Concord Naval Yards — Ship Company #3 Complete 36-Part Modular Ship Kit (`aurelian_concord_kit.py`).

Unifies all 36 hyper-detailed Nanite-ready modular capital & luxury-industrial corvette parts:
  - Category 1: Wide Multi-Deck Naval & Luxury-Industrial Interior Architecture (8 parts)
  - Category 2: Heavy S2/S3 Physicalized Capital & Corvette Systems (10 parts)
  - Category 3: Capital & Corvette Panoramic Command Bridge / CIC (6 parts)
  - Category 4: Aurelian & Concord Heavy Naval Exterior Hardware (12 parts)

Usage (standalone GLB + manifest export on AWS NVIDIA L4):
    python3 Tools/cloud_gpu.py blender Tools/blender/ship_kits/aurelian_concord_kit.py \
      --sync-out SourceAssets/generated/ship_kits/aurelian_concord
"""

from __future__ import annotations

import json
import os
import struct
import sys
import time
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy  # noqa: E402

from ship_kits.aw_materials_lib import (  # noqa: E402
    AW_OUT_DIR,
    AW_SLOTS,
    AurelianBuilder,
    build_aurelian_concord_materials,
)
from ship_kits.aw_parts_bridge import BRIDGE_BUILDERS  # noqa: E402
from ship_kits.aw_parts_exterior import EXTERIOR_BUILDERS  # noqa: E402
from ship_kits.aw_parts_interior import INTERIOR_BUILDERS  # noqa: E402
from ship_kits.aw_parts_systems import SYSTEMS_BUILDERS  # noqa: E402
from ship_kits.ship_geom import export_ship_glb  # noqa: E402

AURELIAN_CONCORD_PARTS: dict[str, tuple[Callable[[AurelianBuilder], None], dict[str, Any]]] = {}
AURELIAN_CONCORD_PARTS.update(INTERIOR_BUILDERS)
AURELIAN_CONCORD_PARTS.update(SYSTEMS_BUILDERS)
AURELIAN_CONCORD_PARTS.update(BRIDGE_BUILDERS)
AURELIAN_CONCORD_PARTS.update(EXTERIOR_BUILDERS)

PART_ORDER: list[str] = list(AURELIAN_CONCORD_PARTS.keys())


def inspect_glb_materials(filepath: str) -> dict[str, Any]:
    """Pure-Python binary glTF 2.0 header/JSON inspector verifying embedded multi-material slots."""
    with open(filepath, "rb") as fh:
        magic, _version, total_len = struct.unpack("<4sII", fh.read(12))
        if magic != b"glTF":
            raise ValueError(f"Not a valid GLB file: {filepath}")
        chunk_len, chunk_type = struct.unpack("<I4s", fh.read(8))
        if chunk_type != b"JSON":
            raise ValueError(f"First GLB chunk is not JSON: {filepath}")
        gltf = json.loads(fh.read(chunk_len).decode("utf-8"))
    mats = [m.get("name", "") for m in gltf.get("materials", [])]
    n_prims = sum(len(m.get("primitives", [])) for m in gltf.get("meshes", []))
    return {
        "file_bytes": total_len,
        "material_count": len(mats),
        "materials": mats,
        "primitive_count": n_prims,
        "valid_multi_material": len(mats) >= 6 and all(bool(n) for n in mats),
    }


def _mesh_bounds_and_stats(obj: bpy.types.Object) -> dict[str, Any]:
    me = obj.data
    me.calc_loop_triangles()
    tris = len(me.loop_triangles)
    verts = len(me.vertices)
    if verts == 0:
        bmin = [0.0, 0.0, 0.0]
        bmax = [0.0, 0.0, 0.0]
    else:
        xs = [v.co.x for v in me.vertices]
        ys = [v.co.y for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        bmin = [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)]
        bmax = [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)]
    size = [round(bmax[i] - bmin[i], 4) for i in range(3)]
    return {
        "tris": tris,
        "verts": verts,
        "bbox_min": bmin,
        "bbox_max": bmax,
        "bbox_size": size,
        "slots": [m.name for m in me.materials if m is not None],
    }


def build_part(
    part_id: str,
    mats: dict[str, bpy.types.Material] | None = None,
    livery: str = "standard",
) -> tuple[bpy.types.Object, list[dict[str, Any]]]:
    """Builds a single Aurelian Works / Concord Naval Yards modular Nanite Blender object."""
    if part_id not in AURELIAN_CONCORD_PARTS:
        raise KeyError(f"Unknown Aurelian/Concord part_id: {part_id!r}")
    if mats is None:
        mats = build_aurelian_concord_materials(livery=livery)
    builder_fn, _meta = AURELIAN_CONCORD_PARTS[part_id]
    b = AurelianBuilder(part_id, slots=AW_SLOTS)
    builder_fn(b)
    obj = b.finish(mats)
    return obj, b.sockets


def build_and_export_all(
    out_dir: str = AW_OUT_DIR,
    livery: str = "standard",
    keep_meshes: bool = False,
) -> tuple[dict[str, Any], dict[str, bpy.types.Mesh]]:
    """Builds all 36 Aurelian/Concord parts, exports `.glb`s, verifies >=6 multi-material slots,
    and writes `aurelian_concord_manifest.json`.
    """
    os.makedirs(out_dir, exist_ok=True)
    mats = build_aurelian_concord_materials(livery=livery)

    manifest_parts: dict[str, Any] = {}
    cached_meshes: dict[str, bpy.types.Mesh] = {}
    total_tris = 0
    total_verts = 0
    total_bytes = 0
    valid_glbs = 0
    min_mats = 999
    max_mats = 0

    for idx, part_id in enumerate(PART_ORDER, start=1):
        _fn, meta = AURELIAN_CONCORD_PARTS[part_id]
        obj, sockets = build_part(part_id, mats=mats, livery=livery)
        stats = _mesh_bounds_and_stats(obj)
        glb_path = os.path.join(out_dir, f"{part_id}.glb")
        export_ship_glb(obj, glb_path)
        glb_check = inspect_glb_materials(glb_path)

        total_tris += stats["tris"]
        total_verts += stats["verts"]
        total_bytes += glb_check["file_bytes"]
        min_mats = min(min_mats, glb_check["material_count"])
        max_mats = max(max_mats, glb_check["material_count"])
        if glb_check["valid_multi_material"]:
            valid_glbs += 1

        manifest_parts[part_id] = {
            "index": idx,
            "id": part_id,
            "glb": f"{part_id}.glb",
            "category": meta["category"],
            "meta": meta,
            "sockets": sockets,
            **stats,
            "glb_bytes": glb_check["file_bytes"],
            "glb_material_count": glb_check["material_count"],
            "glb_materials": glb_check["materials"],
            "glb_valid_multi_material": glb_check["valid_multi_material"],
        }
        print(
            f"[aurelian_concord_kit] ({idx:02d}/{len(PART_ORDER)}) {part_id:36s} | "
            f"{stats['tris']:6,d} tris | {glb_check['material_count']:2d} mats | "
            f"{glb_check['file_bytes'] // 1024:4d} KB",
            flush=True,
        )

        mesh_ref = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if keep_meshes:
            mesh_ref.use_fake_user = True
            cached_meshes[part_id] = mesh_ref
        else:
            bpy.data.meshes.remove(mesh_ref)

    manifest = {
        "manufacturer": "Aurelian Works & Concord Naval Yards",
        "kit_id": "aurelian_concord_naval_v1",
        "part_count": len(PART_ORDER),
        "valid_multi_material_glbs": valid_glbs,
        "min_material_slots": min_mats if PART_ORDER else 0,
        "max_material_slots": max_mats,
        "total_tris": total_tris,
        "total_verts": total_verts,
        "total_glb_bytes": total_bytes,
        "livery": livery,
        "parts": manifest_parts,
    }
    manifest_path = os.path.join(out_dir, "aurelian_concord_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print(
        f"[aurelian_concord_kit] COMPLETE: {valid_glbs}/{len(PART_ORDER)} valid multi-material GLBs "
        f"(mats {min_mats}..{max_mats}) | {total_tris:,d} total Nanite tris | "
        f"{total_bytes / (1024 * 1024):.2f} MB total GLBs | manifest -> {manifest_path}",
        flush=True,
    )
    return manifest, cached_meshes


def main() -> int:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_and_export_all(out_dir=AW_OUT_DIR, livery="standard", keep_meshes=False)
    print(f"[aurelian_concord_kit] Export finished in {time.time() - t0:.1f}s.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
