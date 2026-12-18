#!/usr/bin/env python3
"""Varda Aerospace — Ship Company #2 Complete 36-Part Star-Citizen Stealth Modular Ship Kit (`varda_aerospace_kit.py`).

Unifies all 36 hyper-detailed Nanite-ready modular stealth parts across 4 categories:
  - Category 1: Sleek Interior & Boarding Architecture (`va_int_*`, 8 parts)
  - Category 2: Physicalized Compact S1/S2 Stealth Systems (`va_sys_*`, 10 parts)
  - Category 3: Predatory Fighter & Stealth Courier Cockpit (`va_cockpit_*`, 6 parts)
  - Category 4: Stealth-Fighter & Fast-Courier Exterior Hardware (`va_ext_*`, 12 parts)

Usage (standalone GLB export on AWS NVIDIA L4 GPU):
    python3 Tools/cloud_gpu.py blender Tools/blender/ship_kits/varda_aerospace_kit.py \
      --sync-out SourceAssets/generated/ship_kits/varda_aerospace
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

from ship_kits.ship_geom import export_ship_glb  # noqa: E402
from ship_kits.va_materials_lib import (  # noqa: E402
    VA_OUT_DIR,
    VA_SLOTS,
    VardaKitBuilder,
    build_varda_aerospace_materials,
)
from ship_kits.va_parts_cockpit import COCKPIT_BUILDERS  # noqa: E402
from ship_kits.va_parts_exterior import EXTERIOR_BUILDERS  # noqa: E402
from ship_kits.va_parts_interior import INTERIOR_BUILDERS  # noqa: E402
from ship_kits.va_parts_systems import SYSTEMS_BUILDERS  # noqa: E402

VARDA_AEROSPACE_PARTS: dict[str, tuple[Callable[[VardaKitBuilder], None], dict[str, Any]]] = {}
VARDA_AEROSPACE_PARTS.update(INTERIOR_BUILDERS)
VARDA_AEROSPACE_PARTS.update(SYSTEMS_BUILDERS)
VARDA_AEROSPACE_PARTS.update(COCKPIT_BUILDERS)
VARDA_AEROSPACE_PARTS.update(EXTERIOR_BUILDERS)

PART_ORDER: list[str] = list(VARDA_AEROSPACE_PARTS.keys())


def inspect_glb_materials(filepath: str) -> dict[str, Any]:
    """Pure-Python binary glTF 2.0 header/JSON inspector verifying embedded multi-material slots."""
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
    livery: str = "stealth",
) -> tuple[bpy.types.Object, list[dict[str, Any]]]:
    """Builds a single Varda Aerospace modular Nanite Blender object with all embedded materials."""
    if part_id not in VARDA_AEROSPACE_PARTS:
        raise KeyError(f"Unknown Varda Aerospace part_id: {part_id!r}")
    if mats is None:
        mats = build_varda_aerospace_materials(livery=livery)
    builder_fn, _meta = VARDA_AEROSPACE_PARTS[part_id]
    b = VardaKitBuilder(part_id)
    builder_fn(b)
    obj = b.finish(mats)
    return obj, b.sockets


def build_and_export_all(
    out_dir: str = VA_OUT_DIR,
    livery: str = "stealth",
    keep_meshes: bool = False,
) -> tuple[dict[str, Any], dict[str, bpy.types.Mesh]]:
    """Builds all 36 Varda Aerospace parts, exports each to `.glb`, verifies >= 6 embedded PBR slots,
    and writes `varda_aerospace_manifest.json`."""
    os.makedirs(out_dir, exist_ok=True)
    mats = build_varda_aerospace_materials(livery=livery)

    manifest_parts: dict[str, Any] = {}
    cached_meshes: dict[str, bpy.types.Mesh] = {}
    total_tris = 0
    total_verts = 0
    total_glb_bytes = 0
    valid_glbs = 0
    min_mats = 999
    max_mats = 0

    for idx, part_id in enumerate(PART_ORDER, start=1):
        _fn, meta = VARDA_AEROSPACE_PARTS[part_id]
        obj, sockets = build_part(part_id, mats=mats, livery=livery)
        stats = _mesh_bounds_and_stats(obj)
        glb_path = os.path.join(out_dir, f"{part_id}.glb")
        export_ship_glb(obj, glb_path)
        glb_check = inspect_glb_materials(glb_path)

        total_tris += stats["tris"]
        total_verts += stats["verts"]
        total_glb_bytes += glb_check["file_bytes"]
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
        flag = "OK" if glb_check["valid_multi_material"] else "LOW_MATS"
        print(
            f"[varda_aerospace_kit] ({idx:02d}/{len(PART_ORDER)}) {part_id:36s} | "
            f"{stats['tris']:6,d} tris | {glb_check['material_count']:2d} mats ({flag}) | "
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
        "manufacturer": "Varda Aerospace",
        "kit_id": "varda_aerospace_mk5",
        "part_count": len(PART_ORDER),
        "valid_multi_material_glbs": valid_glbs,
        "total_tris": total_tris,
        "total_verts": total_verts,
        "total_glb_bytes": total_glb_bytes,
        "material_slot_range": [min_mats, max_mats],
        "livery": livery,
        "parts": manifest_parts,
    }
    manifest_path = os.path.join(out_dir, "varda_aerospace_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print(
        f"[varda_aerospace_kit] COMPLETE: {valid_glbs}/{len(PART_ORDER)} valid multi-material GLBs "
        f"(mats {min_mats}-{max_mats}) | {total_tris:,d} total Nanite tris | "
        f"{total_glb_bytes / (1024 * 1024):.2f} MB | manifest -> {manifest_path}",
        flush=True,
    )
    return manifest, cached_meshes


def main() -> int:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_and_export_all(out_dir=VA_OUT_DIR, livery="stealth", keep_meshes=False)
    print(f"[varda_aerospace_kit] Export finished in {time.time() - t0:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
