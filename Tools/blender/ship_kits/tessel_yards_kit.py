"""Tessel Yards — Ship Company #1 Complete 40-Part Star-Citizen Modular Ship Kit (`tessel_yards_kit.py`).

Unifies all 40 hyper-detailed Nanite-ready modular parts across 4 groups:
  - Group A: Interior Structural Shell (10 parts)
  - Group B: Physicalized Ship Systems, Piping & Engine Room (12 parts)
  - Group C: Cockpit & Bridge Elements (6 parts)
  - Group D: Exterior Manufacturer Design Philosophy Kit (12 parts)

Provides clean `build_part()`, `build_and_export_all()`, and binary GLB multi-material
slot verification (`inspect_glb_materials`).
"""

from __future__ import annotations

import json
import os
import struct
import sys
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from ship_kits.ship_geom import ShipKitBuilder, export_ship_glb  # noqa: E402
from ship_kits.ship_materials_lib import (  # noqa: E402
    TY_OUT_DIR,
    TY_SLOTS,
    build_tessel_yards_materials,
)
from ship_kits.ty_parts_cockpit import COCKPIT_BUILDERS  # noqa: E402
from ship_kits.ty_parts_exterior import EXTERIOR_BUILDERS  # noqa: E402
from ship_kits.ty_parts_interior import INTERIOR_BUILDERS  # noqa: E402
from ship_kits.ty_parts_systems import SYSTEMS_BUILDERS  # noqa: E402

TESSEL_YARDS_PARTS: dict[str, tuple[Callable[[ShipKitBuilder], None], dict[str, Any]]] = {}
TESSEL_YARDS_PARTS.update(INTERIOR_BUILDERS)
TESSEL_YARDS_PARTS.update(SYSTEMS_BUILDERS)
TESSEL_YARDS_PARTS.update(COCKPIT_BUILDERS)
TESSEL_YARDS_PARTS.update(EXTERIOR_BUILDERS)

PART_ORDER: list[str] = list(TESSEL_YARDS_PARTS.keys())


def inspect_glb_materials(filepath: str) -> dict[str, Any]:
    """Pure-Python binary glTF 2.0 header/JSON inspector to verify embedded multi-material slots."""
    with open(filepath, "rb") as fh:
        magic, version, total_len = struct.unpack("<4sII", fh.read(12))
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
        "valid_multi_material": len(mats) >= 2 and all(bool(n) for n in mats),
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
    """Builds a single Tessel Yards modular Nanite Blender object with all embedded materials."""
    if part_id not in TESSEL_YARDS_PARTS:
        raise KeyError(f"Unknown Tessel Yards part_id: {part_id!r}")
    if mats is None:
        mats = build_tessel_yards_materials(livery=livery)
    builder_fn, _meta = TESSEL_YARDS_PARTS[part_id]
    b = ShipKitBuilder(part_id, slots=TY_SLOTS)
    builder_fn(b)
    obj = b.finish(mats)
    return obj, b.sockets


def build_and_export_all(
    out_dir: str = TY_OUT_DIR,
    livery: str = "standard",
    keep_meshes: bool = False,
) -> tuple[dict[str, Any], dict[str, bpy.types.Mesh]]:
    """Builds all 40 Tessel Yards parts, exports each to `.glb`, verifies multi-material slots,
    and writes `tessel_yards_manifest.json`. Optionally caches Blender Mesh datablocks for instant
    scene assembly & catalog rendering without rebuilding.
    """
    os.makedirs(out_dir, exist_ok=True)
    mats = build_tessel_yards_materials(livery=livery)

    manifest_parts: dict[str, Any] = {}
    cached_meshes: dict[str, bpy.types.Mesh] = {}
    total_tris = 0
    total_verts = 0
    valid_glbs = 0

    for idx, part_id in enumerate(PART_ORDER, start=1):
        _fn, meta = TESSEL_YARDS_PARTS[part_id]
        obj, sockets = build_part(part_id, mats=mats, livery=livery)
        stats = _mesh_bounds_and_stats(obj)
        glb_path = os.path.join(out_dir, f"{part_id}.glb")
        export_ship_glb(obj, glb_path)
        glb_check = inspect_glb_materials(glb_path)

        total_tris += stats["tris"]
        total_verts += stats["verts"]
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
            f"[tessel_yards_kit] ({idx:02d}/{len(PART_ORDER)}) {part_id:34s} | "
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
        "manufacturer": "Tessel Yards",
        "kit_id": "tessel_yards_mk4",
        "part_count": len(PART_ORDER),
        "valid_multi_material_glbs": valid_glbs,
        "total_tris": total_tris,
        "total_verts": total_verts,
        "livery": livery,
        "parts": manifest_parts,
    }
    manifest_path = os.path.join(out_dir, "tessel_yards_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print(
        f"[tessel_yards_kit] COMPLETE: {valid_glbs}/{len(PART_ORDER)} valid multi-material GLBs | "
        f"{total_tris:,d} total Nanite tris | manifest -> {manifest_path}",
        flush=True,
    )
    return manifest, cached_meshes
