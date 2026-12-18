#!/usr/bin/env python3
"""
Parallel Batch Converter: All Staged Quixel Megascans Foliage Packs -> 100% Opaque Contoured Nanite GLBs.

Orchestrates `Tools/blender/convert_masked_foliage_to_opaque_nanite.py` across multiple CPU cores:
1. Pre-pass (parallel across packs): generates one pull-push bleed-dilated 24-bit opaque BaseColor PNG
   (`T_<asset_id>_Opaque_B.png`) per foliage pack.
2. Main pass (parallel across all LOD0 variants): converts every LOD0 variant with Exact-Surface Contouring
   (`eps=1.5px`) + 3D QEM Collapse (`--target-tri-multiplier` tuned per foliage family: Grass=1.4x,
   Shrub=1.8x, Serrated Fern=2.0x) + original `CUSTOM_NORMAL` `DATA_TRANSFER`.
3. Strict GLB binary header verification on 100% of outputs (`alphaMode == OPAQUE`, `POSITION + NORMAL +
   TEXCOORD_0 + COLOR_0`, `0` NaNs, `0` zero-area tris, `0` flipped normals).
4. Emits a comprehensive manifest (`megascans_opaque_nanite_manifest.json`) mapping every asset & variant
   to its converted opaque GLB, dilated opaque albedo PNG, and exact verification metrics.

Usage (on Machine #2 / multi-core Linux host):
    python3 Tools/blender/batch_convert_megascans_foliage.py \\
        --blender /opt/blender/blender \\
        --plants-dir /mnt/ue58/nanite_foliage_batch/input/plants \\
        --out-dir /mnt/ue58/nanite_foliage_batch/out \\
        --workers 12
"""

from __future__ import annotations

import argparse
import concurrent.futures
import glob
import json
import os
import struct
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

# Exact QEM target-tri-multiplier policy per foliage family
PACK_POLICIES: dict[str, dict[str, Any]] = {
    # Grass packs (1.4x)
    "rough_meadow_grass_skfjj": {"family": "grass", "multiplier": 1.4},
    "swamp_grass_tefocd1r": {"family": "grass", "multiplier": 1.4},
    "wild_grass_vczndjqja": {"family": "grass", "multiplier": 1.4},
    "wild_grass_vlkhcbxia": {"family": "grass", "multiplier": 1.4},
    "dry_grass_tbbqejqr": {"family": "grass", "multiplier": 1.4},
    "grass_slbm1": {"family": "grass", "multiplier": 1.4},
    # Shrub packs (1.8x)
    "dead_shrubs_vdknafgha": {"family": "shrub", "multiplier": 1.8},
    "dead_shrubs_vdknbbuha": {"family": "shrub", "multiplier": 1.8},
    # Serrated Fern pack (2.0x)
    "lady_fern_wdvlditia": {"family": "fern", "multiplier": 2.0},
}


def inspect_glb_header(glb_path: str) -> dict[str, Any]:
    """Strictly verify GLB binary header: alphaMode==OPAQUE, POSITION/NORMAL/TEXCOORD_0/COLOR_0, geom bytes."""
    with open(glb_path, "rb") as f:
        magic, ver, total_len = struct.unpack("<III", f.read(12))
        if magic != 0x46546C67:
            raise ValueError(f"Invalid GLB magic in {glb_path}")
        clen, ctype = struct.unpack("<II", f.read(8))
        g = json.loads(f.read(clen))

    mats = g.get("materials", [])
    alpha_modes = [m.get("alphaMode", "OPAQUE") for m in mats]
    all_opaque = all(am == "OPAQUE" for am in alpha_modes)

    attrs_all: set[str] = set()
    tris = 0
    for m in g.get("meshes", []):
        for pr in m.get("primitives", []):
            attrs_all.update(pr.get("attributes", {}).keys())
            if "indices" in pr:
                tris += g["accessors"][pr["indices"]]["count"] // 3

    img_bvs = {im["bufferView"] for im in g.get("images", []) if "bufferView" in im}
    img_bytes = sum(g["bufferViews"][i]["byteLength"] for i in img_bvs)
    geom_bytes = sum(bv["byteLength"] for i, bv in enumerate(g.get("bufferViews", [])) if i not in img_bvs)
    required_attrs = {"POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0"}
    missing_attrs = sorted(required_attrs - attrs_all)

    return {
        "glb_bytes": total_len,
        "geom_bytes": geom_bytes,
        "tex_bytes": img_bytes,
        "tris": tris,
        "alpha_modes": alpha_modes,
        "all_opaque": all_opaque,
        "attrs": sorted(attrs_all),
        "missing_attrs": missing_attrs,
        "valid": all_opaque and not missing_attrs and tris > 0,
    }


def discover_gltf_packs(plants_dir: Path) -> list[dict[str, Any]]:
    packs: list[dict[str, Any]] = []
    for gltf_str in sorted(glob.glob(str(plants_dir / "*" / "*" / "standard" / "*_nonUE.gltf"))):
        gltf_path = Path(gltf_str)
        pack_dir = gltf_path.parent.parent
        planet = pack_dir.parent.name
        asset_id = pack_dir.name
        with open(gltf_path, encoding="utf-8") as f:
            g = json.load(f)
        lod0_meshes = [m["name"] for m in g.get("meshes", []) if "LOD" not in m["name"] and "Billboard" not in m["name"]]
        policy = PACK_POLICIES.get(asset_id, {"family": "foliage", "multiplier": 1.6})
        packs.append({
            "planet": planet,
            "asset_id": asset_id,
            "family": policy["family"],
            "multiplier": float(policy["multiplier"]),
            "pack_dir": str(pack_dir),
            "gltf_path": str(gltf_path),
            "lod0_variants": lod0_meshes,
        })
    return packs


def run_dilate_pack(pack: dict[str, Any], blender_bin: str, converter_script: str, out_dir: Path) -> dict[str, Any]:
    t0 = time.perf_counter()
    pack_out = out_dir / pack["planet"] / pack["asset_id"]
    pack_out.mkdir(parents=True, exist_ok=True)
    albedo_out = pack_out / f"T_{pack['asset_id']}_Opaque_B.png"
    dummy_glb = pack_out / "_dilate_tmp.glb"
    cmd = [
        blender_bin, "-b", "--python", converter_script, "--",
        "--input", pack["gltf_path"],
        "--mesh-name", pack["lod0_variants"][0],
        "--output-glb", str(dummy_glb),
        "--opaque-albedo-out", str(albedo_out),
        "--only-dilate-albedo",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not albedo_out.is_file():
        raise RuntimeError(f"Dilation failed for {pack['asset_id']}: {res.stderr[-800:]}\n{res.stdout[-800:]}")
    return {
        "asset_id": pack["asset_id"],
        "opaque_albedo_png": str(albedo_out),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
    }


def run_convert_variant(
    pack: dict[str, Any],
    mesh_name: str,
    albedo_png: str,
    blender_bin: str,
    converter_script: str,
    out_dir: Path,
    export_image_format: str,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    pack_out = out_dir / pack["planet"] / pack["asset_id"]
    var_dir = pack_out / "variants"
    var_dir.mkdir(parents=True, exist_ok=True)
    out_glb = var_dir / f"{mesh_name}_OpaqueNanite.glb"
    stats_json = var_dir / f"{mesh_name}_stats.json"

    cmd = [
        blender_bin, "-b", "--python", converter_script, "--",
        "--input", pack["gltf_path"],
        "--mesh-name", mesh_name,
        "--output-glb", str(out_glb),
        "--opaque-albedo-out", albedo_png,
        "--reuse-opaque-albedo",
        "--stats-json", str(stats_json),
        "--interior-mode", "all_edges",
        "--epsilon-px", "1.5",
        "--vw-area-px2", "0",
        "--target-tri-multiplier", str(pack["multiplier"]),
        "--export-image-format", export_image_format,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not out_glb.is_file() or not stats_json.is_file():
        return {
            "planet": pack["planet"],
            "asset_id": pack["asset_id"],
            "variant": mesh_name,
            "ok": False,
            "error": (res.stderr[-600:] + "\n" + res.stdout[-600:]).strip(),
        }

    with open(stats_json, encoding="utf-8") as f:
        st = json.load(f)["meshes"][0]
    glb_check = inspect_glb_header(str(out_glb))

    integrity_ok = (
        st["converted"]["nan_count"] == 0
        and st["converted"]["zero_area_tris"] == 0
        and st["converted"]["flipped_normals"] == 0
        and glb_check["valid"]
    )
    return {
        "planet": pack["planet"],
        "asset_id": pack["asset_id"],
        "family": pack["family"],
        "multiplier_target": pack["multiplier"],
        "variant": mesh_name,
        "ok": integrity_ok,
        "glb_path": str(out_glb),
        "stats_json": str(stats_json),
        "orig_tris": st["original"]["tri_count"],
        "conv_tris": st["converted"]["tri_count"],
        "conv_verts": st["converted"]["vert_count"],
        "tri_ratio": round(st["converted"]["tri_count"] / max(st["original"]["tri_count"], 1), 3),
        "orig_wasted_overdraw_pct": st["original_wasted_overdraw_pct"],
        "opaque_area_retention_pct": st["opaque_area_retention_pct"],
        "residual_transparent_pct": st["residual_transparent_coverage_pct"],
        "overdraw_eliminated_pct": st["transparent_overdraw_eliminated_pct"],
        "nan_count": st["converted"]["nan_count"],
        "zero_area_tris": st["converted"]["zero_area_tris"],
        "flipped_normals": st["converted"]["flipped_normals"],
        "glb_check": glb_check,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
    }


def main() -> int:
    t_start = time.perf_counter()
    p = argparse.ArgumentParser(description="Parallel batch converter for Megascans foliage -> 100% Opaque Nanite GLBs.")
    p.add_argument("--blender", default="/opt/blender/blender")
    p.add_argument("--converter", default=str(Path(__file__).resolve().parent / "convert_masked_foliage_to_opaque_nanite.py"))
    p.add_argument("--plants-dir", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--manifest-out", default="")
    p.add_argument("--workers", type=int, default=12)
    p.add_argument("--export-image-format", default="NONE", choices=["NONE", "AUTO"])
    args = p.parse_args()

    plants_dir = Path(args.plants_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_out = Path(args.manifest_out) if args.manifest_out else (out_dir / "megascans_opaque_nanite_manifest.json")

    packs = discover_gltf_packs(plants_dir)
    total_variants = sum(len(pk["lod0_variants"]) for pk in packs)
    print(f"[BATCH] Discovered {len(packs)} glTF plant packs, {total_variants} LOD0 variants. Workers={args.workers}", flush=True)

    # Phase A: Parallel per-pack shared 4K pull-push RGB dilation
    t_dil = time.perf_counter()
    albedo_by_pack: dict[str, str] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(packs), args.workers)) as ex:
        futs = {ex.submit(run_dilate_pack, pk, args.blender, args.converter, out_dir): pk for pk in packs}
        for fut in concurrent.futures.as_completed(futs):
            r = fut.result()
            albedo_by_pack[r["asset_id"]] = r["opaque_albedo_png"]
            print(f"  [DILATE] {r['asset_id']:28s} -> OK ({r['elapsed_sec']}s)", flush=True)
    print(f"[BATCH] Phase A (9x 4K pull-push RGB dilation) done in {time.perf_counter()-t_dil:.1f}s\n", flush=True)

    # Phase B: Parallel per-variant geometry conversion across all 65 LOD0 variants
    t_conv = time.perf_counter()
    jobs = [(pk, v) for pk in packs for v in pk["lod0_variants"]]
    results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [
            ex.submit(
                run_convert_variant,
                pk,
                v,
                albedo_by_pack[pk["asset_id"]],
                args.blender,
                args.converter,
                out_dir,
                args.export_image_format,
            )
            for pk, v in jobs
        ]
        for done_i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            r = fut.result()
            results.append(r)
            if r["ok"]:
                print(
                    f"  [{done_i:2d}/{len(jobs)}] {r['asset_id']:26s} {r['variant']:22s} "
                    f"{r['orig_tris']:6,d} -> {r['conv_tris']:6,d} ({r['tri_ratio']:.2f}x) | "
                    f"geom={r['glb_check']['geom_bytes']/1e6:.2f}MB | elim={r['overdraw_eliminated_pct']:.1f}% | {r['elapsed_sec']}s",
                    flush=True,
                )
            else:
                print(f"  [{done_i:2d}/{len(jobs)}] FAIL {r['asset_id']} {r['variant']}: {r.get('error', 'gate failed')}", flush=True)

    results.sort(key=lambda r: (r["planet"], r["asset_id"], r["variant"]))
    passed = [r for r in results if r["ok"]]
    failed = [r for r in results if not r["ok"]]

    # Group per pack summary & identify primary hero variant (VarA)
    pack_summaries: dict[str, Any] = {}
    for pk in packs:
        aid = pk["asset_id"]
        p_res = [r for r in results if r["asset_id"] == aid]
        primary = next((r for r in p_res if r["variant"].endswith("_VarA")), p_res[0] if p_res else None)
        pack_summaries[aid] = {
            "planet": pk["planet"],
            "asset_id": aid,
            "family": pk["family"],
            "target_tri_multiplier": pk["multiplier"],
            "opaque_albedo_png": albedo_by_pack[aid],
            "primary_variant": primary["variant"] if primary else "",
            "primary_glb": primary["glb_path"] if primary else "",
            "variant_count": len(p_res),
            "passed_count": sum(1 for r in p_res if r["ok"]),
            "total_orig_tris": sum(r.get("orig_tris", 0) for r in p_res),
            "total_conv_tris": sum(r.get("conv_tris", 0) for r in p_res),
            "total_geom_mb": round(sum(r.get("glb_check", {}).get("geom_bytes", 0) for r in p_res) / 1e6, 2),
            "avg_orig_wasted_overdraw_pct": round(
                sum(r.get("orig_wasted_overdraw_pct", 0.0) for r in p_res) / max(len(p_res), 1), 2
            ),
            "variants": p_res,
        }

    total_orig_tris = sum(r.get("orig_tris", 0) for r in passed)
    total_conv_tris = sum(r.get("conv_tris", 0) for r in passed)
    total_geom_mb = round(sum(r["glb_check"]["geom_bytes"] for r in passed) / 1e6, 2)
    wall_sec = round(time.perf_counter() - t_start, 2)

    manifest = {
        "schema_version": "1.0.0",
        "generated_by": "Tools/blender/batch_convert_megascans_foliage.py",
        "wall_clock_sec": wall_sec,
        "convert_phase_sec": round(time.perf_counter() - t_conv, 2),
        "summary": {
            "packs_total": len(packs),
            "variants_total": len(results),
            "variants_passed": len(passed),
            "variants_failed": len(failed),
            "total_orig_tris": total_orig_tris,
            "total_conv_tris": total_conv_tris,
            "overall_tri_ratio": round(total_conv_tris / max(total_orig_tris, 1), 3),
            "total_geom_mb": total_geom_mb,
            "all_opaque_verified": all(r["glb_check"]["all_opaque"] for r in passed) and len(failed) == 0,
        },
        "packs": pack_summaries,
    }
    manifest_out.parent.mkdir(parents=True, exist_ok=True)
    manifest_out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print("\n================ BATCH SUMMARY ================", flush=True)
    print(f"  Packs     : {len(packs)} glTF packs ({len(passed)}/{len(results)} variants PASSED, {len(failed)} failed)", flush=True)
    print(f"  Triangles : {total_orig_tris:,} orig -> {total_conv_tris:,} opaque Nanite ({manifest['summary']['overall_tri_ratio']:.2f}x)", flush=True)
    print(f"  Geom Size : {total_geom_mb:.2f} MB across all {len(passed)} variants (0% GPU alpha overdraw!)", flush=True)
    print(f"  Wall Time : {wall_sec:.1f}s ({args.workers} workers)", flush=True)
    print(f"  Manifest  : {manifest_out}", flush=True)
    return 0 if len(failed) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
