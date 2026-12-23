#!/usr/bin/env python3
"""Automated Blender-to-UE 5.8 Visual & Static Parity Gate for SpaceGame.

Two execution modes:
  1. `--static` (<3s locally, zero GPU):
     - Audits `Content/Data/material_spec.json` validity (100% required fields, calm normals,
       non-crushed albedo calibration, non-halved metals, non-metallic rugs).
     - Audits `Content/Places/v6_mega_*.json` & `Content/Data/World/Stations/v6_mega_*.json`
       schema (`centre` pads, `lumens_suggested` & `colour` lights, mirror sync, 0 exterior-vs-interior overlaps).
     - Audits `Content/Places/CityInteriors/*_interior_manifest_v2.json` building envelope invariants
       (`0` roof dome clips, `slab_thickness_m >= 0.20`, `100%` open street doors, `0` party-wall windows).
     - Audits native input resolution and UE lighting scalability, including
       conflicting programmatic and platform-specific overrides.
     - Audits `.glb` vs `.uasset` freshness & attribute integrity (`mats > 0`, `TEXCOORD_0`, `COLOR_0`,
       `TANGENT` coverage, stale `.uasset`s where `glb_mtime > uasset_mtime`) and emits
       `Saved/Reports/parity_gate_static.json`.

  2. `--visual --blender-dir <dir> --ue-dir <dir> [--out <json>]`:
     - Matches Blender Cycles reference shots against live UE 5.8 captures.
     - Computes per-shot mean luminance delta, p10 shadow / p95 highlight contrast ratio,
       RGB & HSV histogram L1 distances, and 8x8 patch-based structural SSIM.
     - Prints a crisp pass/fail table and writes `Saved/Reports/parity_gate_visual.json`.
     - Uses Pillow + NumPy when installed, with a pure-Python stdlib PNG/PPM fallback so
       local CI tests run cleanly everywhere.
"""

from __future__ import annotations

import argparse
import colorsys
import json
import math
import os
import re
import struct
import sys
import time
import zlib
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import numpy as np  # type: ignore
except ImportError:
    np = None

try:
    from PIL import Image as PILImage  # type: ignore
except ImportError:
    PILImage = None


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STATIC_REPORT = REPO_ROOT / "Saved" / "Reports" / "parity_gate_static.json"
DEFAULT_VISUAL_REPORT = REPO_ROOT / "Saved" / "Reports" / "parity_gate_visual.json"

HOLLOW_HANGAR_SURROUNDS = {
    "orb6_mega_ring_arc_90deg_hangar_cutout",
    "orb6_mega_hangar_rim_collar",
}

KIT_SOURCE_DIR = {
    "orb6": "orbital_v6_megascale_kit",
    "orb4": "orbital_v4_specialty_kit",
    "orbital_v4_specialty_kit": "orbital_v4_specialty_kit",
    "outpost_interior_military_kit": "outpost_interior_military_kit",
    "city_diversity_interiors_kit_w3": "city_diversity_interiors_kit_w3",
    "military_v3": "military_v3",
}

DEFAULT_VISUAL_THRESHOLDS: dict[str, float] = {
    "max_luma_delta": 0.14,
    "max_contrast_ratio_factor": 2.0,
    "max_rgb_hist_l1": 0.38,
    "max_hsv_hist_l1": 0.42,
    "min_patch_ssim": 0.55,
}

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".ppm"}


# ---------------------------------------------------------------------------
# Fast GLB Header Reader & AABB Helpers
# ---------------------------------------------------------------------------


def read_glb_json_header(glb_path: Path | str) -> dict[str, Any]:
    """Reads ONLY the glTF 2.0 JSON chunk header of a `.glb` (never loads the BIN buffer)."""
    with open(glb_path, "rb") as fh:
        hdr = fh.read(20)
        if len(hdr) < 20 or hdr[:4] != b"glTF":
            raise ValueError(f"Not a valid GLB file: {glb_path}")
        jlen, jtype = struct.unpack_from("<II", hdr, 12)
        if jtype != 0x4E4F534A:
            raise ValueError(f"Missing JSON chunk in GLB: {glb_path}")
        raw_json = fh.read(jlen)
        if len(raw_json) < jlen:
            raise ValueError(f"Truncated JSON chunk in GLB: {glb_path}")
        return json.loads(raw_json.decode("utf-8"))


def _glb_bounds_zup_fast(glb_path: Path) -> tuple[list[float], list[float]]:
    """Extracts Blender/UE Z-up bounding box from a `.glb` JSON header."""
    doc = read_glb_json_header(glb_path)
    bmin = [1e9, 1e9, 1e9]
    bmax = [-1e9, -1e9, -1e9]
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pos_i = prim.get("attributes", {}).get("POSITION")
            if pos_i is None:
                continue
            acc = doc["accessors"][pos_i]
            mn, mx = acc.get("min"), acc.get("max")
            if mn and mx:
                # glTF Y-up -> Z-up: (x, -z, y)
                for x, y, z in ((mn[0], -mx[2], mn[1]), (mx[0], -mn[2], mx[1])):
                    bmin = [min(bmin[0], x), min(bmin[1], y), min(bmin[2], z)]
                    bmax = [max(bmax[0], x), max(bmax[1], y), max(bmax[2], z)]
    return bmin, bmax


def _transform_aabb(
    bmin: list[float],
    bmax: list[float],
    pos: list[float],
    rot_zyx_deg: list[float],
    scale: float,
) -> tuple[list[float], list[float]]:
    rz, ry, rx = [math.radians(a) for a in rot_zyx_deg]
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    wmin = [1e9, 1e9, 1e9]
    wmax = [-1e9, -1e9, -1e9]
    for x0 in (bmin[0], bmax[0]):
        for y0 in (bmin[1], bmax[1]):
            for z0 in (bmin[2], bmax[2]):
                x, y, z = x0 * scale, y0 * scale, z0 * scale
                y, z = y * cx - z * sx, y * sx + z * cx
                x, z = x * cy + z * sy, -x * sy + z * cy
                x, y = x * cz - y * sz, x * sz + y * cz
                x, y, z = x + pos[0], y + pos[1], z + pos[2]
                wmin = [min(wmin[0], x), min(wmin[1], y), min(wmin[2], z)]
                wmax = [max(wmax[0], x), max(wmax[1], y), max(wmax[2], z)]
    return wmin, wmax


def _aabb_overlap(
    a: tuple[list[float], list[float]],
    b: tuple[list[float], list[float]],
    eps: float = 1e-3,
) -> bool:
    return all(a[0][i] < b[1][i] - eps and b[0][i] < a[1][i] - eps for i in range(3))


# ---------------------------------------------------------------------------
# Static Audit 1: Content/Data/material_spec.json
# ---------------------------------------------------------------------------


def audit_material_spec(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    spec_path = repo_root / "Content" / "Data" / "material_spec.json"
    errors: list[str] = []
    if not spec_path.is_file():
        return {
            "name": "material_spec",
            "status": "FAIL",
            "passed": False,
            "path": str(spec_path),
            "errors": [f"Missing canonical material spec: {spec_path}"],
        }

    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {
            "name": "material_spec",
            "status": "FAIL",
            "passed": False,
            "path": str(spec_path),
            "errors": [f"Invalid JSON in {spec_path}: {exc}"],
        }

    if spec.get("schema") != "spacegame_material_spec_v1":
        errors.append(f"Unexpected schema: {spec.get('schema')!r} (expected 'spacegame_material_spec_v1')")

    req_top = (
        "shader_calibration",
        "base_pbr_calibration",
        "forged_gunmetal",
        "culture_overrides",
        "specialized_pbr",
        "sc_ship_interior_pbr",
        "semantic_interior_pbr",
        "emissive_instances",
        "glass_instances",
    )
    for k in req_top:
        if k not in spec:
            errors.append(f"Missing top-level section: {k}")
    if errors:
        return {
            "name": "material_spec",
            "status": "FAIL",
            "passed": False,
            "path": str(spec_path),
            "errors": errors,
        }

    # 1. Shader calibration calm normals & puddle physics
    sc = spec["shader_calibration"]
    for k in (
        "normal_scale_triplanar",
        "normal_scale_large_panel",
        "normal_scale_uv",
        "micro_normal_weight",
        "puddle_mirror_roughness",
        "puddle_thresh_dry",
        "puddle_thresh_wet",
        "puddle_halo_albedo_darken",
        "weathering_custom_data_channels",
    ):
        if k not in sc:
            errors.append(f"shader_calibration missing field: {k}")

    if float(sc.get("normal_scale_triplanar", 99.0)) > 0.70:
        errors.append(f"shader_calibration.normal_scale_triplanar too harsh: {sc.get('normal_scale_triplanar')}")
    if float(sc.get("normal_scale_large_panel", 99.0)) > 0.65:
        errors.append(f"shader_calibration.normal_scale_large_panel too harsh: {sc.get('normal_scale_large_panel')}")
    if float(sc.get("normal_scale_uv", 99.0)) > 0.70:
        errors.append(f"shader_calibration.normal_scale_uv too harsh: {sc.get('normal_scale_uv')}")
    if float(sc.get("micro_normal_weight", 99.0)) > 0.18:
        errors.append(f"shader_calibration.micro_normal_weight too harsh: {sc.get('micro_normal_weight')}")
    if float(sc.get("puddle_mirror_roughness", 99.0)) > 0.02:
        errors.append(f"shader_calibration.puddle_mirror_roughness > 0.02: {sc.get('puddle_mirror_roughness')}")

    # 2. Required fields & calm normals / albedo across base_pbr_calibration
    base_req = ("tint", "albedo_cal", "physical_size_m", "normal_str", "rmin", "rmax", "rbias", "metallic", "wealth", "wear")
    base_pbr = spec["base_pbr_calibration"]
    for mid, m in base_pbr.items():
        for rk in base_req:
            if rk not in m:
                errors.append(f"base_pbr_calibration[{mid}] missing required field '{rk}'")
        if "normal_str" in m and float(m["normal_str"]) > 0.48:
            errors.append(f"base_pbr_calibration[{mid}] normal_str too harsh: {m['normal_str']}")
        if "albedo_cal" in m and not (0.68 <= float(m["albedo_cal"]) <= 0.85):
            errors.append(f"base_pbr_calibration[{mid}] albedo_cal out of [0.68..0.85]: {m['albedo_cal']}")
        if "physical_size_m" in m and float(m["physical_size_m"]) > 2.0:
            errors.append(f"base_pbr_calibration[{mid}] physical_size_m > 2.0m: {m['physical_size_m']}")

    for arch_mid in ("adobe_plaster", "interior_plaster", "sandstone_block", "concrete_brutalist", "weathered_wood", "asphalt_pad"):
        if arch_mid not in base_pbr:
            errors.append(f"base_pbr_calibration missing architectural material '{arch_mid}'")
        else:
            ns = float(base_pbr[arch_mid].get("normal_str", 99.0))
            if not (0.16 <= ns <= 0.38):
                errors.append(f"base_pbr_calibration[{arch_mid}] normal_str={ns} outside calm [0.16..0.38]")

    # 3. Forged gunmetal
    fg = spec["forged_gunmetal"]
    for rk in ("mi_name", "source_base_id", "tint", "albedo_cal", "physical_size_m", "normal_strength", "metallic_override"):
        if rk not in fg:
            errors.append(f"forged_gunmetal missing required field '{rk}'")
    if float(fg.get("metallic_override", 0.0)) < 0.76:
        errors.append(f"forged_gunmetal metallic_override halved/too low: {fg.get('metallic_override')}")
    if float(fg.get("normal_strength", 99.0)) > 0.40:
        errors.append(f"forged_gunmetal normal_strength too harsh: {fg.get('normal_strength')}")

    # 4. Culture overrides
    culture_req = ("source", "tint", "AlbedoCalibration", "PhysicalSizeM", "NormalStrength", "RoughMin", "RoughMax", "MetallicOverride")
    cultures = spec["culture_overrides"]
    for cname, c in cultures.items():
        for rk in culture_req:
            if rk not in c:
                errors.append(f"culture_overrides[{cname}] missing required field '{rk}'")
        if "AlbedoCalibration" in c and not (0.68 <= float(c["AlbedoCalibration"]) <= 0.85):
            errors.append(f"culture_overrides[{cname}] AlbedoCalibration out of [0.68..0.85]: {c['AlbedoCalibration']}")
        if "NormalStrength" in c and float(c["NormalStrength"]) > 0.45:
            errors.append(f"culture_overrides[{cname}] NormalStrength too harsh: {c['NormalStrength']}")

    # 5. Specialized / Ship Interior / Semantic Interior PBR lists
    list_req = ("name", "category", "source", "tint", "albedo_cal", "physical_size_m", "metallic", "rmin", "rmax", "normal_str")
    by_name: dict[str, dict[str, Any]] = {}
    rug_checked = 0
    for sec_name in ("specialized_pbr", "sc_ship_interior_pbr", "semantic_interior_pbr"):
        for rec in spec[sec_name]:
            rname = rec.get("name", "<unnamed>")
            by_name[rname] = rec
            for rk in list_req:
                if rk not in rec:
                    errors.append(f"{sec_name}[{rname}] missing required field '{rk}'")
            if "albedo_cal" in rec and not (0.68 <= float(rec["albedo_cal"]) <= 0.85):
                errors.append(f"{sec_name}[{rname}] albedo_cal out of [0.68..0.85]: {rec['albedo_cal']}")
            if "normal_str" in rec and float(rec["normal_str"]) > 0.45:
                errors.append(f"{sec_name}[{rname}] normal_str too harsh: {rec['normal_str']}")
            if "physical_size_m" in rec and float(rec["physical_size_m"]) > 2.0:
                errors.append(f"{sec_name}[{rname}] physical_size_m > 2.0m: {rec['physical_size_m']}")
            if rec.get("category") == "rug_textile" or "rug" in rname.lower() or "carpet" in rname.lower():
                rug_checked += 1
                if float(rec.get("metallic", 1.0)) != 0.0:
                    errors.append(f"Rug/textile {rname} MUST have metallic == 0.0 (got {rec.get('metallic')})")
                if float(rec.get("rmin", 0.0)) < 0.84:
                    errors.append(f"Rug/textile {rname} rmin too glossy (<0.84): {rec.get('rmin')}")

    for req_rug in ("MI_PBR_KilimRug", "MI_PBR_EmeraldGoldRug", "MI_PBR_WovenWoolRug"):
        if req_rug not in by_name:
            errors.append(f"Missing required rug material: {req_rug}")

    # Non-halved metallic check on true metals
    metal_checks = [
        ("base.brushed_titanium", base_pbr.get("brushed_titanium", {}).get("metallic")),
        ("base.aerospace_panel", base_pbr.get("aerospace_panel", {}).get("metallic")),
        ("base.dark_metal", base_pbr.get("dark_metal", {}).get("metallic")),
        ("culture.CivicTitanium", cultures.get("CivicTitanium", {}).get("MetallicOverride")),
        ("culture.MilitaryArmor", cultures.get("MilitaryArmor", {}).get("MetallicOverride")),
        ("MI_PBR_DarkSlateMetal", by_name.get("MI_PBR_DarkSlateMetal", {}).get("metallic")),
        ("MI_PBR_CopperBrass", by_name.get("MI_PBR_CopperBrass", {}).get("metallic")),
        ("MI_PBR_BrushedSteel", by_name.get("MI_PBR_BrushedSteel", {}).get("metallic")),
        ("MI_PBR_AnodizedBronze", by_name.get("MI_PBR_AnodizedBronze", {}).get("metallic")),
        ("MI_PBR_ChromePolished", by_name.get("MI_PBR_ChromePolished", {}).get("metallic")),
        ("MI_PBR_GalvanizedDuct", by_name.get("MI_PBR_GalvanizedDuct", {}).get("metallic")),
    ]
    for mlabel, mval in metal_checks:
        if mval is None or float(mval) < 0.76:
            errors.append(f"True metal {mlabel} has halved/low metallic: {mval} (required >= 0.76)")

    # 6. Emissive & glass instances
    for e in spec["emissive_instances"]:
        for rk in ("name", "color", "strength", "roughness", "metallic"):
            if rk not in e:
                errors.append(f"emissive_instances[{e.get('name', '?')}] missing '{rk}'")
    for g in spec["glass_instances"]:
        for rk in ("name", "tint", "roughness", "opacity", "ior"):
            if rk not in g:
                errors.append(f"glass_instances[{g.get('name', '?')}] missing '{rk}'")

    total_records = (
        len(base_pbr)
        + 1
        + len(cultures)
        + len(spec["specialized_pbr"])
        + len(spec["sc_ship_interior_pbr"])
        + len(spec["semantic_interior_pbr"])
        + len(spec["emissive_instances"])
        + len(spec["glass_instances"])
    )

    passed = len(errors) == 0
    return {
        "name": "material_spec",
        "status": "PASS" if passed else "FAIL",
        "passed": passed,
        "path": str(spec_path.relative_to(repo_root)),
        "records_audited": total_records,
        "rugs_audited": rug_checked,
        "metals_audited": len(metal_checks),
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Static Audit 2: Orbital V6.5 Station Manifests (Places + Stations)
# ---------------------------------------------------------------------------


def audit_orbital_v6_manifests(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    places_dir = repo_root / "Content" / "Places"
    stations_dir = repo_root / "Content" / "Data" / "World" / "Stations"
    loc_root = repo_root / "SourceAssets" / "generated" / "loc_kit"

    places_files = sorted(places_dir.glob("v6_mega_*.json")) if places_dir.is_dir() else []
    stations_files = sorted(stations_dir.glob("v6_mega_*.json")) if stations_dir.is_dir() else []

    errors: list[str] = []
    if not places_files:
        errors.append(f"No v6_mega_*.json manifests found in {places_dir}")
    if not stations_files:
        errors.append(f"No v6_mega_*.json manifests found in {stations_dir}")

    p_map = {p.name: p for p in places_files}
    s_map = {p.name: p for p in stations_files}
    all_names = sorted(set(p_map.keys()) | set(s_map.keys()))

    bounds_cache: dict[tuple[str, str], tuple[list[float], list[float]] | None] = {}

    def _get_bounds(kit: str, mid: str) -> tuple[list[float], list[float]] | None:
        key = (kit, mid)
        if key not in bounds_cache:
            kit_dir = KIT_SOURCE_DIR.get(kit, kit)
            glb = loc_root / kit_dir / f"{mid}.glb"
            if glb.is_file():
                bounds_cache[key] = _glb_bounds_zup_fast(glb)
            else:
                bounds_cache[key] = None
        return bounds_cache[key]

    station_summaries: list[dict[str, Any]] = []
    total_overlaps = 0
    total_pads = 0
    total_lights = 0

    for fname in all_names:
        p_path = p_map.get(fname)
        s_path = s_map.get(fname)
        if p_path is None:
            errors.append(f"Missing mirror in Content/Places/: {fname}")
            continue
        if s_path is None:
            errors.append(f"Missing mirror in Content/Data/World/Stations/: {fname}")
            continue

        p_txt = p_path.read_text(encoding="utf-8")
        s_txt = s_path.read_text(encoding="utf-8")
        if p_txt != s_txt:
            errors.append(f"Content mismatch between Places and Stations for {fname}")

        mf = json.loads(p_txt)
        sid = mf.get("site_id", p_path.stem)
        if mf.get("schema") != "spacegame_modular_site_v2":
            errors.append(f"{sid}: unexpected schema {mf.get('schema')!r}")

        # Pads schema
        pads = mf.get("pads", [])
        total_pads += len(pads)
        if len(pads) < 1:
            errors.append(f"{sid}: zero landing pads defined")
        for idx, pad in enumerate(pads):
            if "centre" not in pad or not isinstance(pad["centre"], list) or len(pad["centre"]) != 3:
                errors.append(f"{sid}: pad[{idx}] missing valid 3D 'centre'")
            if "point" in pad:
                errors.append(f"{sid}: pad[{idx}] uses legacy 'point' instead of 'centre'")
            if "nose" not in pad or not isinstance(pad["nose"], list) or len(pad["nose"]) != 3:
                errors.append(f"{sid}: pad[{idx}] missing valid 3D 'nose'")
            if "size_m" not in pad or not isinstance(pad["size_m"], list) or len(pad["size_m"]) != 2:
                errors.append(f"{sid}: pad[{idx}] missing 2D 'size_m'")
            if float(pad.get("clear_height_m", 0.0)) < 15.0:
                errors.append(f"{sid}: pad[{idx}] clear_height_m < 15.0")

        # Lights & lamps schema
        lights = mf.get("lights", [])
        lamps = mf.get("lamps", [])
        total_lights += len(lights)
        if len(lights) < 1:
            errors.append(f"{sid}: zero lights defined")
        if lights != lamps:
            errors.append(f"{sid}: 'lights' and 'lamps' arrays diverged")
        for idx, lgt in enumerate(lights):
            if "lumens_suggested" not in lgt or float(lgt["lumens_suggested"]) <= 0.0:
                errors.append(f"{sid}: light[{idx}] missing positive 'lumens_suggested'")
            if "colour" not in lgt or not isinstance(lgt["colour"], list) or len(lgt["colour"]) != 3:
                errors.append(f"{sid}: light[{idx}] missing 3-float 'colour'")
            if "intensity" in lgt:
                errors.append(f"{sid}: light[{idx}] uses legacy 'intensity'")
            if "rgb" in lgt:
                errors.append(f"{sid}: light[{idx}] uses legacy 'rgb'")

        # Exterior-vs-interior 3D AABB overlap check
        nodes = mf.get("structural_graph", {}).get("nodes", [])
        ext_nodes = [n for n in nodes if n.get("layer") == "exterior_structural"]
        room_nodes = [n for n in nodes if n.get("layer") in ("interior_room", "interior_corridor")]

        room_boxes: list[tuple[str, tuple[list[float], list[float]]]] = []
        missing_glbs: list[str] = []
        for rn in room_nodes:
            bnds = _get_bounds(rn["kit"], rn["mesh_id"])
            if bnds is None:
                missing_glbs.append(f"{rn['kit']}/{rn['mesh_id']}")
                continue
            room_boxes.append((rn["node_id"], _transform_aabb(bnds[0], bnds[1], rn["pos"], rn["rot_deg"], float(rn["scale"]))))

        overlaps: list[dict[str, str]] = []
        for en in ext_nodes:
            if en["mesh_id"] in HOLLOW_HANGAR_SURROUNDS:
                continue
            bnds = _get_bounds(en["kit"], en["mesh_id"])
            if bnds is None:
                missing_glbs.append(f"{en['kit']}/{en['mesh_id']}")
                continue
            eb = _transform_aabb(bnds[0], bnds[1], en["pos"], en["rot_deg"], float(en["scale"]))
            for rid, rb in room_boxes:
                if _aabb_overlap(eb, rb):
                    overlaps.append({"exterior": en["node_id"], "mesh": en["mesh_id"], "interior": rid})

        total_overlaps += len(overlaps)
        if overlaps:
            errors.append(f"{sid}: {len(overlaps)} exterior-vs-interior overlap(s): {overlaps[:5]}")

        station_summaries.append(
            {
                "site_id": sid,
                "pads": len(pads),
                "lights": len(lights),
                "exterior_nodes": len(ext_nodes),
                "interior_nodes": len(room_nodes),
                "overlaps": len(overlaps),
                "missing_bounds_glbs": sorted(set(missing_glbs)),
            }
        )

    passed = len(errors) == 0
    return {
        "name": "orbital_v6_manifests",
        "status": "PASS" if passed else "FAIL",
        "passed": passed,
        "stations_audited": len(station_summaries),
        "total_pads": total_pads,
        "total_lights": total_lights,
        "total_overlaps": total_overlaps,
        "stations": station_summaries,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Static Audit 3: City Interior Manifest Building Envelope Invariants
# ---------------------------------------------------------------------------


def _find_companion_city_json(repo_root: Path, manifest_path: Path) -> Path | None:
    places_dir = repo_root / "Content" / "Places"
    stem = manifest_path.stem
    if stem.startswith("meridian"):
        cand = places_dir / "meridian_v2.json"
        if cand.is_file():
            return cand
    if stem.startswith("mos_karran"):
        cand = places_dir / "mos_karran_v2.json"
        if cand.is_file():
            return cand
    prefix = stem.split("_v", 1)[0]
    cand = places_dir / f"{prefix}_v2.json"
    return cand if cand.is_file() else None


def audit_city_interior_envelopes(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    interiors_dir = repo_root / "Content" / "Places" / "CityInteriors"
    manifests = sorted(interiors_dir.glob("*_interior_manifest_v2.json")) if interiors_dir.is_dir() else []
    errors: list[str] = []
    if not manifests:
        return {
            "name": "city_interior_envelopes",
            "status": "FAIL",
            "passed": False,
            "manifests_audited": 0,
            "buildings_audited": 0,
            "errors": [f"No *_interior_manifest_v2.json found in {interiors_dir}"],
        }

    # Try importing canonical city_envelope_contract for full exterior roof-dome intersection checks
    cec = None
    city_gen_dir = repo_root / "Tools" / "sites" / "city_gen"
    if (city_gen_dir / "city_envelope_contract.py").is_file():
        if str(city_gen_dir) not in sys.path:
            sys.path.insert(0, str(city_gen_dir))
        try:
            import city_envelope_contract as _cec  # type: ignore

            cec = _cec
        except Exception:
            cec = None

    total_buildings = 0
    total_roof_clips = 0
    total_bad_slabs = 0
    total_unverified_doors = 0
    total_party_windows = 0
    total_window_bays = 0
    manifest_reports: list[dict[str, Any]] = []

    for man_path in manifests:
        man = json.loads(man_path.read_text(encoding="utf-8"))
        shells = man.get("full_shells", [])
        # An 'envelope' is what the floor plan matcher writes for a room put into a finished house. The newer cities build house and rooms
        # together and hold them to their own rules (test_quarter_envelopes, test_kharis_*): only their matched houses are judged here.
        if str(man.get("engine") or ("" if man.get("schema") else "city_gen_v2")).startswith("city_gen_v2"):
            shells = [sh for sh in shells if "envelope" in sh]
        n_bldgs = len(shells)
        total_buildings += n_bldgs

        roof_clips = 0
        bad_slabs = 0
        unverified_doors = 0
        party_windows = 0
        win_count = 0

        # Direct manifest invariant checks (always run, even in synthetic unit test fixtures without city JSON)
        for sh in shells:
            uid = sh.get("unit_id", "<unknown>")
            env = sh.get("envelope")
            if not isinstance(env, dict):
                errors.append(f"{man_path.name}/{uid}: missing 'envelope'")
                roof_clips += 1
                bad_slabs += 1
                unverified_doors += 1
                continue

            slab = float(env.get("slab_thickness_m", 0.0))
            if slab < 0.20 - 1e-6:
                bad_slabs += 1
                errors.append(f"{man_path.name}/{uid}: slab_thickness_m={slab} < 0.20")

            roof_z = float(env.get("roof_z_m", -1e9))
            max_ceil = float(env.get("max_interior_ceiling_z_m", 1e9))
            if roof_z - max_ceil < 0.25 - 1e-4:
                roof_clips += 1
                errors.append(
                    f"{man_path.name}/{uid}: roof clearance violation (roof_z={roof_z:.3f}, max_ceil={max_ceil:.3f})"
                )

            party = set(env.get("party_wall_sides", []))
            doors = env.get("street_door_anchors", [])
            if not doors:
                unverified_doors += 1
                errors.append(f"{man_path.name}/{uid}: zero street_door_anchors")
            else:
                for d in doors:
                    if not d.get("verified_open", False) or d.get("wall_side") in party:
                        unverified_doors += 1
                        errors.append(f"{man_path.name}/{uid}: unverified or party-wall street door {d}")

            for wb in env.get("exterior_window_bays", []):
                win_count += 1
                if wb.get("wall_side") in party or int(wb.get("floor_idx", -1)) < 0:
                    party_windows += 1
                    errors.append(f"{man_path.name}/{uid}: invalid/party-wall window bay {wb}")

        # Full exterior dome + city collision check via city_envelope_contract if companion city JSON exists
        dome_collisions = 0
        city_json_path = _find_companion_city_json(repo_root, man_path)
        if cec is not None and city_json_path is not None:
            city_doc = json.loads(city_json_path.read_text(encoding="utf-8"))
            audit = cec.audit_manifest_envelope_alignment(city_doc, man)
            dome_collisions = len(audit.get("roof_dome_collisions", []))
            if dome_collisions > 0:
                roof_clips += dome_collisions
                errors.append(
                    f"{man_path.name}: {dome_collisions} roof dome collision(s): {audit['roof_dome_collisions'][:5]}"
                )
            if not audit.get("passed", False) and dome_collisions == 0:
                for k in ("roof_clearance_violations", "bad_slab_thickness", "unverified_doors", "bad_window_bays"):
                    vals = audit.get(k, [])
                    if vals:
                        errors.append(f"{man_path.name}: city_envelope_contract.{k} ({len(vals)}): {vals[:3]}")

        total_roof_clips += roof_clips
        total_bad_slabs += bad_slabs
        total_unverified_doors += unverified_doors
        total_party_windows += party_windows
        total_window_bays += win_count

        manifest_reports.append(
            {
                "manifest": man_path.name,
                "buildings": n_bldgs,
                "roof_clips": roof_clips,
                "roof_dome_collisions": dome_collisions,
                "bad_slab_thickness": bad_slabs,
                "unverified_doors": unverified_doors,
                "party_wall_windows": party_windows,
                "window_bays": win_count,
            }
        )

    passed = len(errors) == 0
    return {
        "name": "city_interior_envelopes",
        "status": "PASS" if passed else "FAIL",
        "passed": passed,
        "manifests_audited": len(manifest_reports),
        "buildings_audited": total_buildings,
        "roof_clips": total_roof_clips,
        "bad_slab_thickness": total_bad_slabs,
        "unverified_doors": total_unverified_doors,
        "party_wall_windows": total_party_windows,
        "total_window_bays": total_window_bays,
        "manifests": manifest_reports,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Static Audit 4: Engine Quality Config (SpaceOptions.cpp/.h + LinuxEngine.ini)
# ---------------------------------------------------------------------------


def _parse_ini_kv(ini_text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw_line in ini_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(";") or line.startswith("#") or line.startswith("["):
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def audit_engine_quality_config(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    cpp_path = repo_root / "Source" / "SpaceGame" / "Private" / "SpaceOptions.cpp"
    hdr_path = repo_root / "Source" / "SpaceGame" / "Public" / "SpaceOptions.h"
    ini_path = repo_root / "Config" / "Linux" / "LinuxEngine.ini"
    errors: list[str] = []
    parsed: dict[str, Any] = {}

    if not cpp_path.is_file():
        errors.append(f"Missing {cpp_path}")
    if not ini_path.is_file():
        errors.append(f"Missing {ini_path}")

    if hdr_path.is_file():
        hdr = hdr_path.read_text(encoding="utf-8")
        def default(name, can_use_epic=False):
            match = re.search(r"\bint32\s+" + name + r"\s*=\s*(\d+|Epic)\s*;", hdr)
            if not match:
                return None
            token = match.group(1)
            if token == "Epic" and can_use_epic:
                return default("Epic")
            return int(token) if token.isnumeric() else None

        for field, expected in (("Detail", 3), ("RenderScale", 100)):
            got = default(field, field == "Detail")
            parsed["header_" + field + "_default"] = got
            if got != expected:
                errors.append(f"SpaceOptions.h default {field}={got} (required {expected})")
    else:
        errors.append(f"Missing {hdr_path}")

    # Explicit numeric 'Epic' overrides get higher priority than scalability.
    # Judge the actual values separately using check_engine_lighting.py.
    override = re.compile(
        r"^r\.(Lumen(?:Scene)?\.|Shadow\.(?:RadiusThreshold|Virtual\.(?:Resolution|SMRT))"
        r"|AmbientOcclusionLevels|VolumetricFog\.Grid|Water\.SingleLayer\.Reflection"
        r"|TSR\.History|SSS\.HalfRes|SceneColorFormat)", re.I)
    groups = ("GlobalIlluminationQuality", "ReflectionQuality", "ShadowQuality")
    if cpp_path.is_file():
        cpp_txt = cpp_path.read_text(encoding="utf-8")
        if not re.search(r'"r\.ScreenPercentage"[^;]*\)[^}]*RenderScale', cpp_txt):
            errors.append("SpaceOptions.cpp must preserve explicit picture size")
        native = "Scalability::SetQualityLevels" in cpp_txt and "Scalability::GetQualityLevels" in cpp_txt
        for group in groups:
            if not re.search(r"\." + group + r"\s*=\s*Lighting\s*;", cpp_txt):
                errors.append(f"SpaceOptions.cpp missing {group} scalability")
                native = False
        parsed["engine_lighting"] = native
        if not native:
            errors.append("Lighting must use the native Unreal groups")
        for cvar in sorted(set(re.findall(r'TEXT\("(r\.[\w.]+)"\)', cpp_txt))):
            if override.match(cvar):
                errors.append(f"SpaceOptions.cpp overrides {cvar}")

    project = repo_root / "Config" / "DefaultEngine.ini"
    for file in (project, ini_path):
        if not file.exists():
            if file == project:
                errors.append(f"Missing {file}")
            continue
        settings = _parse_ini_kv(file.read_text(encoding="utf-8"))
        for key, value in settings.items():
            if override.match(key) or (key == "r.ScreenPercentage" and value not in ("100", "100.0")):
                errors.append(f"{file.name} overrides {key}={value}")
        if file == project:
            for key in ("r.DynamicGlobalIlluminationMethod", "r.ReflectionMethod", "r.Shadow.Virtual.Enable"):
                if settings.get(key) != "1":
                    errors.append(f"{file.name} {key} must be 1")

    passed = len(errors) == 0
    return {
        "name": "engine_quality_config",
        "status": "PASS" if passed else "FAIL",
        "passed": passed,
        "values": parsed,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Static Audit 5: GLB vs UASSET Freshness & Attribute Integrity
# ---------------------------------------------------------------------------


def _is_auxiliary_glb(path: Path) -> bool:
    stem = path.stem.lower()
    return stem.endswith("_c") or stem.endswith("_collision") or "_assembled" in stem


def _walk_ext_fast(root: Path, suffix_lower: str) -> list[tuple[str, str, float]]:
    """Fast recursive os.scandir collector returning `(full_path, stem_lower, mtime)`."""
    results: list[tuple[str, str, float]] = []
    if not root.is_dir():
        return results
    stack = [str(root)]
    slen = len(suffix_lower)
    while stack:
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                for entry in it:
                    name = entry.name
                    if entry.is_dir(follow_symlinks=False):
                        stack.append(entry.path)
                    elif len(name) > slen and name.lower().endswith(suffix_lower):
                        try:
                            mt = entry.stat(follow_symlinks=False).st_mtime
                        except OSError:
                            continue
                        results.append((entry.path, name[:-slen].lower(), mt))
        except OSError:
            continue
    return results


def audit_glb_uasset_freshness(
    repo_root: Path = REPO_ROOT,
    *,
    strict_assets: bool = False,
) -> dict[str, Any]:
    src_root = repo_root / "SourceAssets"
    content_root = repo_root / "Content"
    root_str = str(repo_root)
    if not root_str.endswith(os.sep):
        root_str += os.sep

    def _rel(p: str) -> str:
        return p[len(root_str) :] if p.startswith(root_str) else p

    # Build fast lookup of Content/**/*.uasset by lowercase stem
    uassets_by_stem: dict[str, list[tuple[str, float]]] = {}
    for upath, ustem, umt in _walk_ext_fast(content_root, ".uasset"):
        uassets_by_stem.setdefault(ustem, []).append((upath, umt))

    all_glbs = sorted(_walk_ext_fast(src_root, ".glb"), key=lambda t: t[0])
    core_glbs: list[tuple[str, str, float]] = []
    skipped_aux = 0
    for gpath, gstem, gmt in all_glbs:
        if gstem.endswith("_c") or gstem.endswith("_collision") or "_assembled" in gstem:
            skipped_aux += 1
        else:
            core_glbs.append((gpath, gstem, gmt))

    corrupt_glbs: list[str] = []
    missing_texcoord0: list[str] = []
    zero_mat_dirs: Counter[str] = Counter()
    missing_color0_dirs: Counter[str] = Counter()
    stale_uassets: list[dict[str, Any]] = []

    valid_glbs = 0
    mats_gt_zero = 0
    texcoord0_ok = 0
    color0_ok = 0
    tangent_ok = 0
    matched_uassets = 0

    for gpath, gstem, gmt in core_glbs:
        rel_g = _rel(gpath)
        rel_dir = _rel(os.path.dirname(gpath))
        try:
            doc = read_glb_json_header(gpath)
        except Exception as exc:
            corrupt_glbs.append(f"{rel_g}: {exc}")
            continue

        valid_glbs += 1
        mats = doc.get("materials") or []
        if len(mats) > 0:
            mats_gt_zero += 1
        else:
            zero_mat_dirs[rel_dir] += 1

        attrs: set[str] = set()
        for mesh in doc.get("meshes", []):
            for prim in mesh.get("primitives", []):
                attrs.update(prim.get("attributes", {}).keys())

        if "TEXCOORD_0" in attrs:
            texcoord0_ok += 1
        else:
            missing_texcoord0.append(rel_g)

        if "COLOR_0" in attrs:
            color0_ok += 1
        else:
            missing_color0_dirs[rel_dir] += 1

        if "TANGENT" in attrs:
            tangent_ok += 1

        # Match GLB to corresponding .uasset (`SM_<stem>` preferred, then `<stem>`)
        hits = uassets_by_stem.get(f"sm_{gstem}") or uassets_by_stem.get(gstem) or []
        if hits:
            matched_uassets += 1
            best_u, best_mt = max(hits, key=lambda pair: pair[1])
            if gmt > best_mt + 1.0:
                stale_uassets.append(
                    {
                        "glb": rel_g,
                        "uasset": _rel(best_u),
                        "delta_seconds": round(gmt - best_mt, 1),
                    }
                )

    stale_uassets.sort(key=lambda r: r["delta_seconds"], reverse=True)

    def _pct(num: int, den: int) -> float:
        return round((100.0 * num / den), 2) if den > 0 else 100.0

    zero_mat_count = valid_glbs - mats_gt_zero
    missing_color0_count = valid_glbs - color0_ok

    hard_errors: list[str] = []
    warnings: list[str] = []
    if corrupt_glbs:
        hard_errors.append(f"{len(corrupt_glbs)} corrupt/unreadable GLB(s)")
    if missing_texcoord0:
        hard_errors.append(f"{len(missing_texcoord0)} GLB(s) missing TEXCOORD_0")

    if zero_mat_count > 0:
        msg = f"{zero_mat_count}/{valid_glbs} GLBs have mats == 0 ({_pct(mats_gt_zero, valid_glbs)}% coverage)"
        (hard_errors if strict_assets else warnings).append(msg)
    if missing_color0_count > 0:
        msg = f"{missing_color0_count}/{valid_glbs} GLBs missing COLOR_0 ({_pct(color0_ok, valid_glbs)}% coverage)"
        (hard_errors if strict_assets else warnings).append(msg)
    if stale_uassets:
        msg = f"{len(stale_uassets)}/{matched_uassets} matched .uasset(s) are stale (glb_mtime > uasset_mtime)"
        (hard_errors if strict_assets else warnings).append(msg)

    passed = len(hard_errors) == 0
    if not passed:
        status = "FAIL"
    elif warnings:
        status = "WARN"
    else:
        status = "PASS"

    return {
        "name": "glb_uasset_freshness_and_attributes",
        "status": status,
        "passed": passed,
        "strict_assets": strict_assets,
        "total_core_glbs": len(core_glbs),
        "skipped_auxiliary_glbs": skipped_aux,
        "valid_glbs": valid_glbs,
        "corrupt_glbs": corrupt_glbs,
        "mats_gt_zero_count": mats_gt_zero,
        "mats_gt_zero_pct": _pct(mats_gt_zero, valid_glbs),
        "zero_mat_count": zero_mat_count,
        "top_zero_mat_dirs": [{"dir": d, "count": c} for d, c in zero_mat_dirs.most_common(15)],
        "texcoord0_count": texcoord0_ok,
        "texcoord0_pct": _pct(texcoord0_ok, valid_glbs),
        "missing_texcoord0": missing_texcoord0[:50],
        "color0_count": color0_ok,
        "color0_pct": _pct(color0_ok, valid_glbs),
        "missing_color0_count": missing_color0_count,
        "top_missing_color0_dirs": [{"dir": d, "count": c} for d, c in missing_color0_dirs.most_common(15)],
        "tangent_count": tangent_ok,
        "tangent_pct": _pct(tangent_ok, valid_glbs),
        "matched_uassets": matched_uassets,
        "stale_uasset_count": len(stale_uassets),
        "stale_uasset_pct": _pct(len(stale_uassets), matched_uassets) if matched_uassets else 0.0,
        "stale_uassets": stale_uassets,
        "warnings": warnings,
        "errors": hard_errors,
    }


def run_static_gate(
    repo_root: Path = REPO_ROOT,
    *,
    out_path: Path | None = None,
    strict_assets: bool = False,
    quiet: bool = False,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    gates = [
        audit_material_spec(repo_root),
        audit_orbital_v6_manifests(repo_root),
        audit_city_interior_envelopes(repo_root),
        audit_engine_quality_config(repo_root),
        audit_glb_uasset_freshness(repo_root, strict_assets=strict_assets),
    ]
    elapsed = round(time.perf_counter() - t0, 3)
    passed = all(g["passed"] for g in gates)

    report = {
        "schema": "spacegame_parity_gate_static_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "repo_root": str(repo_root),
        "elapsed_seconds": elapsed,
        "strict_assets": strict_assets,
        "passed": passed,
        "status": "PASS" if passed else "FAIL",
        "gates": {g["name"]: g for g in gates},
    }

    target_out = out_path if out_path is not None else (repo_root / "Saved" / "Reports" / "parity_gate_static.json")
    target_out.parent.mkdir(parents=True, exist_ok=True)
    target_out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not quiet:
        print("=" * 84)
        print(f"SpaceGame Blender-to-UE 5.8 Static Parity Gate  ({elapsed:.2f}s)  [{report['status']}]")
        print("=" * 84)
        for g in gates:
            summary = _format_static_gate_line(g)
            print(f"  [{g['status']:4s}] {g['name']:<38s} | {summary}")
            for err in g.get("errors", [])[:5]:
                print(f"         ERROR: {err}")
            for warn in g.get("warnings", [])[:5]:
                print(f"         WARN : {warn}")
        print("-" * 84)
        print(f"Report written: {target_out}")

    return report


def _format_static_gate_line(g: dict[str, Any]) -> str:
    nm = g["name"]
    if nm == "material_spec":
        return f"records={g.get('records_audited', 0)}, rugs={g.get('rugs_audited', 0)}, metals={g.get('metals_audited', 0)}"
    if nm == "orbital_v6_manifests":
        return (
            f"stations={g.get('stations_audited', 0)}, pads={g.get('total_pads', 0)}, "
            f"lights={g.get('total_lights', 0)}, overlaps={g.get('total_overlaps', 0)}"
        )
    if nm == "city_interior_envelopes":
        return (
            f"buildings={g.get('buildings_audited', 0)}, roof_clips={g.get('roof_clips', 0)}, "
            f"bad_slabs={g.get('bad_slab_thickness', 0)}, bad_doors={g.get('unverified_doors', 0)}, "
            f"party_wins={g.get('party_wall_windows', 0)}"
        )
    if nm == "engine_quality_config":
        vals = g.get("values", {})
        return (
            f"Detail={vals.get('header_Detail_default')}, Scale={vals.get('header_RenderScale_default')}%, "
            f"Unreal lighting groups={vals.get('engine_lighting')}"
        )
    if nm == "glb_uasset_freshness_and_attributes":
        return (
            f"glbs={g.get('valid_glbs', 0)}, UV={g.get('texcoord0_pct', 0):.1f}%, "
            f"mats>0={g.get('mats_gt_zero_pct', 0):.1f}%, COLOR_0={g.get('color0_pct', 0):.1f}%, "
            f"stale_uassets={g.get('stale_uasset_count', 0)}/{g.get('matched_uassets', 0)}"
        )
    return ""


# ---------------------------------------------------------------------------
# Visual Parity Gate (--visual): Image Loading (Pillow+NumPy + Stdlib PNG/PPM Fallback)
# ---------------------------------------------------------------------------


def _paeth_predictor(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _read_png_stdlib(path: Path) -> tuple[int, int, list[tuple[float, float, float]]]:
    """Pure-Python stdlib 8-bit PNG decoder (Grayscale, RGB, RGBA; non-interlaced)."""
    raw = path.read_bytes()
    if len(raw) < 24 or raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a PNG file: {path}")
    pos = 8
    width = height = bit_depth = color_type = interlace = 0
    idat_chunks: list[bytes] = []
    while pos + 8 <= len(raw):
        clen, ctype = struct.unpack_from(">I4s", raw, pos)
        cdata = raw[pos + 8 : pos + 8 + clen]
        pos += 12 + clen
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(">IIBBBBB", cdata)
        elif ctype == b"IDAT":
            idat_chunks.append(cdata)
        elif ctype == b"IEND":
            break
    if bit_depth != 8 or interlace != 0:
        raise ValueError(f"Stdlib PNG fallback supports 8-bit non-interlaced PNGs (install Pillow for {path})")
    bpp_map = {0: 1, 2: 3, 4: 2, 6: 4}
    if color_type not in bpp_map:
        raise ValueError(f"Unsupported PNG color_type={color_type} without Pillow: {path}")
    bpp = bpp_map[color_type]
    stride = width * bpp
    decomp = zlib.decompress(b"".join(idat_chunks))

    prev_row = bytearray(stride)
    pixels: list[tuple[float, float, float]] = []
    idx = 0
    inv255 = 1.0 / 255.0
    for _y in range(height):
        ftype = decomp[idx]
        idx += 1
        row = bytearray(decomp[idx : idx + stride])
        idx += stride
        if ftype == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                row[i] = (row[i] + prev_row[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + prev_row[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                up = prev_row[i]
                up_left = prev_row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth_predictor(left, up, up_left)) & 0xFF
        elif ftype != 0:
            raise ValueError(f"Unknown PNG filter type {ftype} in {path}")
        prev_row = row

        if color_type in (2, 6):
            for x in range(0, stride, bpp):
                pixels.append((row[x] * inv255, row[x + 1] * inv255, row[x + 2] * inv255))
        else:
            for x in range(0, stride, bpp):
                v = row[x] * inv255
                pixels.append((v, v, v))
    return width, height, pixels


def _read_ppm_stdlib(path: Path) -> tuple[int, int, list[tuple[float, float, float]]]:
    raw = path.read_bytes()
    if not raw.startswith(b"P6"):
        raise ValueError(f"Unsupported PPM format: {path}")
    tokens: list[bytes] = []
    i = 2
    n = len(raw)
    while len(tokens) < 3 and i < n:
        while i < n and raw[i] in b" \t\r\n":
            i += 1
        if i < n and raw[i] == ord("#"):
            while i < n and raw[i] != ord("\n"):
                i += 1
            continue
        start = i
        while i < n and raw[i] not in b" \t\r\n":
            i += 1
        if i > start:
            tokens.append(raw[start:i])
    i += 1  # single whitespace after maxval
    width, height, maxv = int(tokens[0]), int(tokens[1]), int(tokens[2])
    body = raw[i : i + width * height * 3]
    inv = 1.0 / float(maxv)
    pixels = [(body[k] * inv, body[k + 1] * inv, body[k + 2] * inv) for k in range(0, len(body), 3)]
    return width, height, pixels


def _resize_pixels_nn(
    pixels: list[tuple[float, float, float]],
    src_w: int,
    src_h: int,
    dst_w: int,
    dst_h: int,
) -> list[tuple[float, float, float]]:
    if src_w == dst_w and src_h == dst_h:
        return pixels
    out: list[tuple[float, float, float]] = []
    for y in range(dst_h):
        sy = min(src_h - 1, int((y + 0.5) * src_h / dst_h))
        row_off = sy * src_w
        for x in range(dst_w):
            sx = min(src_w - 1, int((x + 0.5) * src_w / dst_w))
            out.append(pixels[row_off + sx])
    return out


def _load_image_pair(
    blender_path: Path,
    ue_path: Path,
    max_dim: int = 512,
) -> tuple[int, int, Any, Any, bool]:
    """Returns `(w, h, img_blender, img_ue, is_numpy)` in float32 RGB `[0..1]`."""
    if PILImage is not None and np is not None:
        ib = PILImage.open(blender_path).convert("RGB")
        iu = PILImage.open(ue_path).convert("RGB")
        w, h = ib.size
        if max(w, h) > max_dim:
            scale = max_dim / float(max(w, h))
            w = max(8, int(round(w * scale)))
            h = max(8, int(round(h * scale)))
            ib = ib.resize((w, h), PILImage.Resampling.BILINEAR)
        if iu.size != (w, h):
            iu = iu.resize((w, h), PILImage.Resampling.BILINEAR)
        ab = np.asarray(ib, dtype=np.float32) / 255.0
        au = np.asarray(iu, dtype=np.float32) / 255.0
        return w, h, ab, au, True

    # Pure-Python stdlib fallback (PNG / PPM)
    def _read_one(p: Path):
        ext = p.suffix.lower()
        if ext == ".png":
            return _read_png_stdlib(p)
        if ext == ".ppm":
            return _read_ppm_stdlib(p)
        raise RuntimeError(f"Pillow is required to decode {p.suffix} images (file: {p})")

    wb, hb, pb = _read_one(blender_path)
    wu, hu, pu = _read_one(ue_path)
    w, h = wb, hb
    if max(w, h) > max_dim:
        scale = max_dim / float(max(w, h))
        w = max(8, int(round(w * scale)))
        h = max(8, int(round(h * scale)))
    pb = _resize_pixels_nn(pb, wb, hb, w, h)
    pu = _resize_pixels_nn(pu, wu, hu, w, h)
    return w, h, pb, pu, False


# ---------------------------------------------------------------------------
# Visual Parity Metrics (Vectorized NumPy + Exact Pure-Python Parity)
# ---------------------------------------------------------------------------


def _rgb_to_hsv_np(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    maxc = np.maximum(np.maximum(r, g), b)
    minc = np.minimum(np.minimum(r, g), b)
    delta = maxc - minc
    h = np.zeros_like(maxc)
    nz = delta > 1e-6
    mr = nz & (maxc == r)
    mg = nz & (maxc == g) & (~mr)
    mb = nz & (~mr) & (~mg)
    h[mr] = ((g[mr] - b[mr]) / delta[mr]) % 6.0
    h[mg] = ((b[mg] - r[mg]) / delta[mg]) + 2.0
    h[mb] = ((r[mb] - g[mb]) / delta[mb]) + 4.0
    h = (h / 6.0) % 1.0
    s = np.where(maxc > 1e-6, delta / np.maximum(maxc, 1e-6), 0.0)
    v = maxc
    return np.stack([h, s, v], axis=-1)


def _hist_l1_3ch_np(a, b, bins: int = 32) -> float:
    dists: list[float] = []
    for ch in range(3):
        ha, _ = np.histogram(a[..., ch], bins=bins, range=(0.0, 1.0))
        hb, _ = np.histogram(b[..., ch], bins=bins, range=(0.0, 1.0))
        ha = ha.astype(np.float64)
        hb = hb.astype(np.float64)
        ha /= max(ha.sum(), 1.0)
        hb /= max(hb.sum(), 1.0)
        # 0.5 * L1 normalizes total variation distance cleanly into [0.0 .. 1.0]
        dists.append(0.5 * float(np.abs(ha - hb).sum()))
    return float(sum(dists) / 3.0)


def _patch_ssim_np(ya, yb, patch: int = 8) -> float:
    h, w = ya.shape
    ph = min(patch, h)
    pw = min(patch, w)
    nh = max(1, h // ph)
    nw = max(1, w // pw)
    xa = ya[: nh * ph, : nw * pw].reshape(nh, ph, nw, pw).transpose(0, 2, 1, 3).reshape(-1, ph * pw)
    xb = yb[: nh * ph, : nw * pw].reshape(nh, ph, nw, pw).transpose(0, 2, 1, 3).reshape(-1, ph * pw)
    mu_a = xa.mean(axis=1)
    mu_b = xb.mean(axis=1)
    da = xa - mu_a[:, None]
    db = xb - mu_b[:, None]
    var_a = (da * da).mean(axis=1)
    var_b = (db * db).mean(axis=1)
    cov_ab = (da * db).mean(axis=1)
    c1 = 0.01 * 0.01
    c2 = 0.03 * 0.03
    num = (2.0 * mu_a * mu_b + c1) * (2.0 * cov_ab + c2)
    den = (mu_a * mu_a + mu_b * mu_b + c1) * (var_a + var_b + c2)
    return float(np.mean(num / np.maximum(den, 1e-12)))


def _percentile_sorted(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    pos = (len(sorted_vals) - 1) * (pct / 100.0)
    lo = int(math.floor(pos))
    hi = min(len(sorted_vals) - 1, lo + 1)
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def _hist_l1_3ch_py(
    pa: list[tuple[float, float, float]],
    pb: list[tuple[float, float, float]],
    bins: int = 32,
) -> float:
    n = max(len(pa), 1)
    total = 0.0
    for ch in range(3):
        ha = [0] * bins
        hb = [0] * bins
        for p in pa:
            bi = min(bins - 1, max(0, int(p[ch] * bins)))
            ha[bi] += 1
        for p in pb:
            bi = min(bins - 1, max(0, int(p[ch] * bins)))
            hb[bi] += 1
        l1 = sum(abs(ha[i] - hb[i]) for i in range(bins)) / float(n)
        total += 0.5 * l1
    return total / 3.0


def _patch_ssim_py(ya: list[float], yb: list[float], w: int, h: int, patch: int = 8) -> float:
    ph = min(patch, h)
    pw = min(patch, w)
    nh = max(1, h // ph)
    nw = max(1, w // pw)
    c1 = 0.01 * 0.01
    c2 = 0.03 * 0.03
    n_pix = float(ph * pw)
    ssim_sum = 0.0
    for by in range(nh):
        y0 = by * ph
        for bx in range(nw):
            x0 = bx * pw
            sa = sb = 0.0
            vals_a: list[float] = []
            vals_b: list[float] = []
            for dy in range(ph):
                off = (y0 + dy) * w + x0
                for dx in range(pw):
                    va = ya[off + dx]
                    vb = yb[off + dx]
                    vals_a.append(va)
                    vals_b.append(vb)
                    sa += va
                    sb += vb
            mu_a = sa / n_pix
            mu_b = sb / n_pix
            va_acc = vb_acc = cov_acc = 0.0
            for va, vb in zip(vals_a, vals_b):
                da = va - mu_a
                db = vb - mu_b
                va_acc += da * da
                vb_acc += db * db
                cov_acc += da * db
            var_a = va_acc / n_pix
            var_b = vb_acc / n_pix
            cov_ab = cov_acc / n_pix
            num = (2.0 * mu_a * mu_b + c1) * (2.0 * cov_ab + c2)
            den = (mu_a * mu_a + mu_b * mu_b + c1) * (var_a + var_b + c2)
            ssim_sum += num / max(den, 1e-12)
    return ssim_sum / float(nh * nw)


def compare_image_pair(
    blender_path: Path,
    ue_path: Path,
    *,
    thresholds: dict[str, float] | None = None,
    max_dim: int = 512,
) -> dict[str, Any]:
    """Computes full Blender-Cycles vs UE 5.8 visual parity metrics for one matched shot pair."""
    thr = dict(DEFAULT_VISUAL_THRESHOLDS)
    if thresholds:
        thr.update(thresholds)

    w, h, ab, au, is_np = _load_image_pair(blender_path, ue_path, max_dim=max_dim)
    eps_cr = 0.02

    if is_np:
        yb = 0.2126 * ab[..., 0] + 0.7152 * ab[..., 1] + 0.0722 * ab[..., 2]
        yu = 0.2126 * au[..., 0] + 0.7152 * au[..., 1] + 0.0722 * au[..., 2]
        mean_b = float(yb.mean())
        mean_u = float(yu.mean())
        p10_b, p95_b = [float(v) for v in np.percentile(yb, [10, 95])]
        p10_u, p95_u = [float(v) for v in np.percentile(yu, [10, 95])]
        rgb_l1 = _hist_l1_3ch_np(ab, au, bins=32)
        hsv_l1 = _hist_l1_3ch_np(_rgb_to_hsv_np(ab), _rgb_to_hsv_np(au), bins=32)
        ssim = _patch_ssim_np(yb, yu, patch=8)
    else:
        yb = [0.2126 * r + 0.7152 * g + 0.0722 * b for (r, g, b) in ab]
        yu = [0.2126 * r + 0.7152 * g + 0.0722 * b for (r, g, b) in au]
        n = max(len(yb), 1)
        mean_b = sum(yb) / float(n)
        mean_u = sum(yu) / float(n)
        syb = sorted(yb)
        syu = sorted(yu)
        p10_b, p95_b = _percentile_sorted(syb, 10.0), _percentile_sorted(syb, 95.0)
        p10_u, p95_u = _percentile_sorted(syu, 10.0), _percentile_sorted(syu, 95.0)
        rgb_l1 = _hist_l1_3ch_py(ab, au, bins=32)
        hsv_b = [colorsys.rgb_to_hsv(r, g, b) for (r, g, b) in ab]
        hsv_u = [colorsys.rgb_to_hsv(r, g, b) for (r, g, b) in au]
        hsv_l1 = _hist_l1_3ch_py(hsv_b, hsv_u, bins=32)
        ssim = _patch_ssim_py(yb, yu, w, h, patch=8)

    signed_luma_delta = mean_u - mean_b
    luma_delta = abs(signed_luma_delta)
    cr_b = (p95_b + eps_cr) / (p10_b + eps_cr)
    cr_u = (p95_u + eps_cr) / (p10_u + eps_cr)
    cr_factor = max(cr_b, cr_u) / max(min(cr_b, cr_u), 1e-6)

    reasons: list[str] = []
    if luma_delta > thr["max_luma_delta"]:
        reasons.append(f"mean_luma_delta={luma_delta:.4f} > {thr['max_luma_delta']}")
    if cr_factor > thr["max_contrast_ratio_factor"]:
        reasons.append(f"contrast_ratio_factor={cr_factor:.3f} > {thr['max_contrast_ratio_factor']}")
    if rgb_l1 > thr["max_rgb_hist_l1"]:
        reasons.append(f"rgb_hist_l1={rgb_l1:.4f} > {thr['max_rgb_hist_l1']}")
    if hsv_l1 > thr["max_hsv_hist_l1"]:
        reasons.append(f"hsv_hist_l1={hsv_l1:.4f} > {thr['max_hsv_hist_l1']}")
    if ssim < thr["min_patch_ssim"]:
        reasons.append(f"patch_ssim={ssim:.4f} < {thr['min_patch_ssim']}")

    passed = len(reasons) == 0
    return {
        "shot": blender_path.stem,
        "blender_image": str(blender_path),
        "ue_image": str(ue_path),
        "compared_size": [w, h],
        "mean_luminance_blender": round(mean_b, 4),
        "mean_luminance_ue": round(mean_u, 4),
        "mean_luminance_delta": round(luma_delta, 4),
        "signed_luminance_delta": round(signed_luma_delta, 4),
        "p10_shadow_blender": round(p10_b, 4),
        "p95_highlight_blender": round(p95_b, 4),
        "p10_shadow_ue": round(p10_u, 4),
        "p95_highlight_ue": round(p95_u, 4),
        "contrast_ratio_blender": round(cr_b, 3),
        "contrast_ratio_ue": round(cr_u, 3),
        "contrast_ratio_factor": round(cr_factor, 3),
        "rgb_hist_l1": round(rgb_l1, 4),
        "hsv_hist_l1": round(hsv_l1, 4),
        "patch_ssim": round(ssim, 4),
        "passed": passed,
        "status": "PASS" if passed else "FAIL",
        "reasons": reasons,
        "backend": "pillow+numpy" if is_np else "stdlib",
    }


def _normalize_shot_key(stem: str) -> str:
    s = stem.lower()
    for prefix in ("blender_", "cycles_", "ref_", "ue58_", "ue5_", "ue_", "live_"):
        if s.startswith(prefix):
            s = s[len(prefix) :]
            break
    return s


def match_shot_pairs(blender_dir: Path, ue_dir: Path) -> tuple[list[tuple[Path, Path]], list[str], list[str]]:
    b_imgs = sorted(p for p in blender_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
    u_imgs = sorted(p for p in ue_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS)

    u_by_exact = {p.stem.lower(): p for p in u_imgs}
    u_by_norm = {_normalize_shot_key(p.stem): p for p in u_imgs}

    pairs: list[tuple[Path, Path]] = []
    used_u: set[Path] = set()
    unmatched_b: list[str] = []

    for bp in b_imgs:
        hit = u_by_exact.get(bp.stem.lower()) or u_by_norm.get(_normalize_shot_key(bp.stem))
        if hit is not None and hit not in used_u:
            pairs.append((bp, hit))
            used_u.add(hit)
        else:
            unmatched_b.append(bp.name)

    unmatched_u = [p.name for p in u_imgs if p not in used_u]
    return pairs, unmatched_b, unmatched_u


def run_visual_gate(
    blender_dir: Path,
    ue_dir: Path,
    *,
    out_path: Path | None = None,
    thresholds: dict[str, float] | None = None,
    quiet: bool = False,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    thr = dict(DEFAULT_VISUAL_THRESHOLDS)
    if thresholds:
        thr.update(thresholds)

    if not blender_dir.is_dir():
        raise FileNotFoundError(f"Blender directory not found: {blender_dir}")
    if not ue_dir.is_dir():
        raise FileNotFoundError(f"UE directory not found: {ue_dir}")

    pairs, unmatched_b, unmatched_u = match_shot_pairs(blender_dir, ue_dir)
    results = [compare_image_pair(bp, up, thresholds=thr) for bp, up in pairs]
    elapsed = round(time.perf_counter() - t0, 3)

    passed = len(results) > 0 and all(r["passed"] for r in results)
    n_pass = sum(1 for r in results if r["passed"])

    report = {
        "schema": "spacegame_parity_gate_visual_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "blender_dir": str(blender_dir),
        "ue_dir": str(ue_dir),
        "elapsed_seconds": elapsed,
        "thresholds": thr,
        "matched_shots": len(results),
        "passed_shots": n_pass,
        "failed_shots": len(results) - n_pass,
        "unmatched_blender": unmatched_b,
        "unmatched_ue": unmatched_u,
        "passed": passed,
        "status": "PASS" if passed else "FAIL",
        "shots": results,
    }

    target_out = out_path if out_path is not None else DEFAULT_VISUAL_REPORT
    target_out.parent.mkdir(parents=True, exist_ok=True)
    target_out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not quiet:
        print("=" * 98)
        print(
            f"SpaceGame Blender-to-UE 5.8 Visual Parity Gate  ({elapsed:.2f}s)  "
            f"[{report['status']}]  ({n_pass}/{len(results)} passed)"
        )
        print("=" * 98)
        print(f"  {'Shot':<32s} | {'LumaΔ':>7s} | {'CR(B->U)':>13s} | {'RGB-L1':>6s} | {'HSV-L1':>6s} | {'SSIM':>6s} | Status")
        print("  " + "-" * 94)
        for r in results:
            cr_str = f"{r['contrast_ratio_blender']:.2f}->{r['contrast_ratio_ue']:.2f}"
            print(
                f"  {r['shot'][:32]:<32s} | {r['mean_luminance_delta']:>7.4f} | {cr_str:>13s} | "
                f"{r['rgb_hist_l1']:>6.4f} | {r['hsv_hist_l1']:>6.4f} | {r['patch_ssim']:>6.4f} | {r['status']}"
            )
            for reason in r["reasons"]:
                print(f"      -> FAIL: {reason}")
        if not results:
            print("  (no matched image pairs found!)")
        print("-" * 98)
        print(f"Report written: {target_out}")

    return report


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="SpaceGame Blender-to-UE 5.8 Automated Parity Gate")
    p.add_argument("--static", action="store_true", help="Run fast (<3s) zero-GPU static parity gate")
    p.add_argument("--visual", action="store_true", help="Run visual parity comparison between Blender and UE renders")
    p.add_argument("--repo-root", type=Path, default=REPO_ROOT, help="Repository root (default: auto-detected)")
    p.add_argument("--strict-assets", action="store_true", help="Fail static gate on stale .uassets or missing COLOR_0 / mats==0")
    p.add_argument("--blender-dir", type=Path, help="Directory of Blender Cycles reference renders (--visual)")
    p.add_argument("--ue-dir", type=Path, help="Directory of live UE 5.8 captures (--visual)")
    p.add_argument("--out", type=Path, default=None, help="Output JSON report path")
    p.add_argument("--max-luma-delta", type=float, default=DEFAULT_VISUAL_THRESHOLDS["max_luma_delta"])
    p.add_argument("--max-cr-factor", type=float, default=DEFAULT_VISUAL_THRESHOLDS["max_contrast_ratio_factor"])
    p.add_argument("--max-rgb-l1", type=float, default=DEFAULT_VISUAL_THRESHOLDS["max_rgb_hist_l1"])
    p.add_argument("--max-hsv-l1", type=float, default=DEFAULT_VISUAL_THRESHOLDS["max_hsv_hist_l1"])
    p.add_argument("--min-ssim", type=float, default=DEFAULT_VISUAL_THRESHOLDS["min_patch_ssim"])
    p.add_argument("--quiet", action="store_true", help="Suppress stdout tables")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    if not args.static and not args.visual:
        args.static = True

    overall_ok = True
    if args.static:
        out_static = args.out if (args.out and not args.visual) else None
        rep = run_static_gate(
            args.repo_root,
            out_path=out_static,
            strict_assets=args.strict_assets,
            quiet=args.quiet,
        )
        overall_ok = overall_ok and bool(rep["passed"])

    if args.visual:
        if not args.blender_dir or not args.ue_dir:
            print("ERROR: --visual requires both --blender-dir and --ue-dir", file=sys.stderr)
            return 2
        thresholds = {
            "max_luma_delta": args.max_luma_delta,
            "max_contrast_ratio_factor": args.max_cr_factor,
            "max_rgb_hist_l1": args.max_rgb_l1,
            "max_hsv_hist_l1": args.max_hsv_l1,
            "min_patch_ssim": args.min_ssim,
        }
        rep_v = run_visual_gate(
            args.blender_dir,
            args.ue_dir,
            out_path=args.out,
            thresholds=thresholds,
            quiet=args.quiet,
        )
        overall_ok = overall_ok and bool(rep_v["passed"])

    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
