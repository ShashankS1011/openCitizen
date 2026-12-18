#!/usr/bin/env python3
"""Blender 5.2.1 Megascans Greybox Placeholder Generator & UE 5.8.4 Import Helper.

`Tools/blender/build_megascans_placeholders.py`

Reads `Content/Art/Megascans/megascans_placeholder_registry.json` and operates in three modes:

1. **Blender 5.2.1 Batch Export Mode** (generates silhouette-accurate, exact-dimension `.glb`
   placeholders under `SourceAssets/generated/megascans_placeholders/`):
       blender -b --factory-startup --python-exit-code 1 -P Tools/blender/build_megascans_placeholders.py
       blender -b --factory-startup --python-exit-code 1 -P Tools/blender/build_megascans_placeholders.py -- \
           --category handheld --only ms_handheld_ceramic_mug,ms_handheld_steel_spanner

2. **Unreal Engine 5.8.4 Import Mode** (imports `.glb` placeholders to
   `/Game/Art/Megascans/Placeholders/SM_ms_ph_<id>` and generates tinted placeholder decal
   MaterialInstances under `/Game/Art/Megascans/Placeholders/Decals/`):
       python3 Tools/cloud_ue.py script Tools/blender/build_megascans_placeholders.py -- --ue-import

3. **Pure-Python Offline Validation / Plan Mode** (zero Blender or Unreal dependency):
       python3 Tools/blender/build_megascans_placeholders.py --validate
       python3 Tools/blender/build_megascans_placeholders.py --dry-run

Conventions:
  - Units: meters, +Z up (glTF 2.0 Y-up on export; UE 5.8 imports back to +Z up).
  - Pivots:
      * `base_center`: X centered at 0, Y centered at 0, Z min = 0.0 (ground/table contact).
      * `grip_center`: X centered at 0, Y centered at 0, Z centered at 0.0 (handheld palm center).
  - Exact Dimensions: every generated placeholder mesh is uniformly fitted per-axis to match
    `dimensions_m = [W, D, H]` from the registry so swapping in the real Fab/Quixel Megascan
    requires zero scale guesswork.
  - Materials: single matte Principled BSDF slot `M_ms_ph_<category>` tinted with
    `greybox_tint_rgb` so QA can immediately spot Megascans placeholders by category.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

try:
    import bpy  # type: ignore
    import bmesh  # type: ignore
    from mathutils import Euler, Matrix, Vector  # type: ignore
except ImportError:
    bpy = None
    bmesh = None
    Euler = None
    Matrix = None
    Vector = None

try:
    import unreal  # type: ignore
except ImportError:
    unreal = None

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTRY_PATH = REPO_ROOT / "Content" / "Art" / "Megascans" / "megascans_placeholder_registry.json"
DEFAULT_OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "megascans_placeholders"

VALID_ASSET_STATUSES = {"placeholder_greybox", "imported_real_megascan"}
VALID_SWAP_STATUSES = {"planned_megascan_swap", "imported_real_megascan"}
VALID_PIVOTS = {"base_center", "grip_center"}


# --------------------------------------------------------------------------------------------------
# Pure-Python Registry & Plan Helpers (safe without Blender or Unreal)
# --------------------------------------------------------------------------------------------------

def load_registry(registry_path: Path = DEFAULT_REGISTRY_PATH) -> Dict[str, Any]:
    return json.loads(Path(registry_path).read_text(encoding="utf-8"))


def compute_expected_glb_path(asset_id: str, out_dir: Path = DEFAULT_OUT_DIR) -> Path:
    return Path(out_dir) / f"SM_ms_ph_{asset_id}.glb"


def build_ue_import_plan(
    registry: Dict[str, Any],
    out_dir: Path = DEFAULT_OUT_DIR,
    only_ids: Optional[set[str]] = None,
    category_filter: Optional[str] = None,
    include_imported: bool = False,
) -> Dict[str, Any]:
    """Builds a deterministic import plan for both 3D placeholder GLBs and placeholder decals."""
    mesh_tasks: List[Dict[str, Any]] = []
    for entry in registry.get("assets", []):
        aid = entry["id"]
        if only_ids is not None and aid not in only_ids:
            continue
        if category_filter and entry.get("category") != category_filter:
            continue
        if not include_imported and entry.get("status") == "imported_real_megascan":
            continue
        glb_path = compute_expected_glb_path(aid, out_dir)
        placeholder_ue = entry["placeholder_ue_mesh"]
        dest_path, asset_name = placeholder_ue.rsplit("/", 1)
        enable_nanite = entry.get("category") != "handheld"
        mesh_tasks.append({
            "id": aid,
            "category": entry["category"],
            "glb_path": str(glb_path),
            "ue_destination_path": dest_path,
            "ue_asset_name": asset_name,
            "ue_mesh_path": placeholder_ue,
            "final_ue_mesh": entry["final_ue_mesh"],
            "enable_nanite": enable_nanite,
            "dimensions_m": entry["dimensions_m"],
            "pivot": entry["pivot"],
            "greybox_shape": entry["greybox_shape"],
            "greybox_tint_rgb": entry["greybox_tint_rgb"],
        })

    decal_tasks: List[Dict[str, Any]] = []
    for entry in registry.get("decals", []):
        did = entry["id"]
        if only_ids is not None and did not in only_ids:
            continue
        if category_filter and entry.get("decal_category") != category_filter:
            continue
        placeholder_mat = entry["placeholder_decal_material"]
        dest_path, mat_name = placeholder_mat.rsplit("/", 1)
        decal_tasks.append({
            "id": did,
            "decal_category": entry["decal_category"],
            "ue_destination_path": dest_path,
            "ue_asset_name": mat_name,
            "ue_decal_material": placeholder_mat,
            "final_ue_decal_material": entry["final_ue_decal_material"],
            "dimensions_m": entry["dimensions_m"],
            "greybox_tint_rgb": entry["greybox_tint_rgb"],
        })

    return {
        "schema_version": registry.get("schema_version"),
        "mesh_count": len(mesh_tasks),
        "decal_count": len(decal_tasks),
        "surface_count": len(registry.get("surfaces", [])),
        "mesh_tasks": mesh_tasks,
        "decal_tasks": decal_tasks,
    }


def validate_registry(registry_path: Path = DEFAULT_REGISTRY_PATH) -> Dict[str, Any]:
    """Validates registry schema, shape builder coverage, dimensions, texel density, and paths."""
    reg = load_registry(registry_path)
    errors: List[str] = []

    categories = set(reg.get("categories", []))
    biomes = set(reg.get("placement_biomes", []))
    surface_families = set(reg.get("surface_families", []))
    decal_categories = set(reg.get("decal_categories", []))
    min_texels_per_m = int(reg.get("min_surface_texels_per_m", 1024))

    seen_ids: set[str] = set()
    for entry in reg.get("assets", []):
        aid = entry.get("id", "")
        if not aid or aid in seen_ids:
            errors.append(f"Duplicate or missing asset id: {aid!r}")
        seen_ids.add(aid)
        if entry.get("category") not in categories:
            errors.append(f"{aid}: invalid category {entry.get('category')!r}")
        if entry.get("status") not in VALID_ASSET_STATUSES:
            errors.append(f"{aid}: invalid status {entry.get('status')!r}")
        if entry.get("pivot") not in VALID_PIVOTS:
            errors.append(f"{aid}: invalid pivot {entry.get('pivot')!r}")
        shape = entry.get("greybox_shape")
        if shape not in SUPPORTED_SHAPES:
            errors.append(f"{aid}: unsupported greybox_shape {shape!r}")
        dims = entry.get("dimensions_m")
        if not isinstance(dims, list) or len(dims) != 3 or any(not isinstance(v, (int, float)) or v <= 0 for v in dims):
            errors.append(f"{aid}: invalid dimensions_m {dims!r}")
        expected_ph = f"/Game/Art/Megascans/Placeholders/SM_ms_ph_{aid}"
        if entry.get("placeholder_ue_mesh") != expected_ph:
            errors.append(f"{aid}: placeholder_ue_mesh mismatch ({entry.get('placeholder_ue_mesh')!r} != {expected_ph!r})")
        if not str(entry.get("final_ue_mesh", "")).startswith("/Game/Fab/Megascans/3D/"):
            errors.append(f"{aid}: final_ue_mesh must start with /Game/Fab/Megascans/3D/")
        p_biomes = entry.get("placement_biomes", [])
        if not p_biomes or any(b not in biomes for b in p_biomes):
            errors.append(f"{aid}: invalid placement_biomes {p_biomes!r}")

    for entry in reg.get("surfaces", []):
        sid = entry.get("id", "")
        if not sid or sid in seen_ids:
            errors.append(f"Duplicate or missing surface id: {sid!r}")
        seen_ids.add(sid)
        if entry.get("surface_family") not in surface_families:
            errors.append(f"{sid}: invalid surface_family {entry.get('surface_family')!r}")
        if entry.get("status") not in VALID_SWAP_STATUSES:
            errors.append(f"{sid}: invalid surface status {entry.get('status')!r}")
        res = entry.get("target_resolution", "")
        phys = entry.get("physical_size_m", 99.0)
        if res not in {"2K", "4K"}:
            errors.append(f"{sid}: invalid target_resolution {res!r}")
        else:
            px = 2048 if res == "2K" else 4096
            if not isinstance(phys, (int, float)) or phys <= 0 or phys > 2.0:
                errors.append(f"{sid}: physical_size_m {phys!r} exceeds 2.0 m standard")
            elif (px / phys) < min_texels_per_m:
                errors.append(f"{sid}: texel density {px / phys:.1f} px/m < {min_texels_per_m} px/m")

    for entry in reg.get("decals", []):
        did = entry.get("id", "")
        if not did or did in seen_ids:
            errors.append(f"Duplicate or missing decal id: {did!r}")
        seen_ids.add(did)
        if entry.get("decal_category") not in decal_categories:
            errors.append(f"{did}: invalid decal_category {entry.get('decal_category')!r}")
        if entry.get("status") not in VALID_SWAP_STATUSES:
            errors.append(f"{did}: invalid decal status {entry.get('status')!r}")
        expected_dm = f"/Game/Art/Megascans/Placeholders/Decals/MI_ms_ph_decal_{did}"
        if entry.get("placeholder_decal_material") != expected_dm:
            errors.append(f"{did}: placeholder_decal_material mismatch")

    return {
        "passed": len(errors) == 0,
        "error_count": len(errors),
        "errors": errors,
        "asset_count": len(reg.get("assets", [])),
        "surface_count": len(reg.get("surfaces", [])),
        "decal_count": len(reg.get("decals", [])),
        "supported_shapes": len(SUPPORTED_SHAPES),
    }


# --------------------------------------------------------------------------------------------------
# Blender 5.2.1 Procedural Silhouette Builders
# --------------------------------------------------------------------------------------------------

def _seed_for_id(asset_id: str) -> int:
    digest = hashlib.sha256(asset_id.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "little")


def _add_box(bm: Any, size: Tuple[float, float, float], center: Tuple[float, float, float], rot_xyz: Tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
    sx, sy, sz = size
    mat = Matrix.Translation(center) @ Euler(rot_xyz, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def _add_cylinder(
    bm: Any,
    radius1: float,
    radius2: float,
    depth: float,
    center: Tuple[float, float, float],
    segments: int = 18,
    rot_xyz: Tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    mat = Matrix.Translation(center) @ Euler(rot_xyz, "XYZ").to_matrix().to_4x4()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
        matrix=mat,
    )


def _add_lathe(bm: Any, profile_rz: Sequence[Tuple[float, float]], segments: int = 20, offset: Tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
    """Revolves a (radius, z) profile around +Z and caps bottom & top cleanly."""
    ox, oy, oz = offset
    rings: List[List[Any]] = []
    for r, z in profile_rz:
        ring = []
        rr = max(r, 1e-4)
        for i in range(segments):
            ang = 2.0 * math.pi * i / segments
            v = bm.verts.new((ox + rr * math.cos(ang), oy + rr * math.sin(ang), oz + z))
            ring.append(v)
        rings.append(ring)

    for ri in range(len(rings) - 1):
        r0 = rings[ri]
        r1 = rings[ri + 1]
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    # Cap bottom and top
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def _add_icosphere_rock(
    bm: Any,
    radii: Tuple[float, float, float],
    center: Tuple[float, float, float],
    rng: random.Random,
    subdivisions: int = 2,
    jaggedness: float = 0.24,
) -> None:
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    verts = res["verts"]
    rx, ry, rz = radii
    cx, cy, cz = center
    # Deterministic low-frequency rock facets via random directional planes
    axes = [Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized() for _ in range(5)]
    phases = [rng.uniform(0.0, math.tau) for _ in range(5)]
    for v in verts:
        p = v.co.copy()
        disp = 1.0
        for ax, ph in zip(axes, phases):
            disp += (jaggedness / 5.0) * math.sin(p.dot(ax) * 3.1 + ph)
        v.co = Vector((cx + p.x * rx * disp, cy + p.y * ry * disp, cz + p.z * rz * disp))


def _shape_mug_handled(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    r = min(w, d) * 0.44
    _add_lathe(bm, [
        (r * 0.90, 0.0),
        (r * 0.96, h * 0.08),
        (r * 1.00, h * 0.88),
        (r * 1.03, h * 0.97),
        (r * 0.88, h * 1.00),
        (r * 0.84, h * 0.20),
    ], segments=20)
    # C-shaped side handle along +Y
    hy_outer = r + (d - 2.0 * r) * 0.95
    bar_t = max(r * 0.18, 0.008)
    _add_box(bm, (bar_t, hy_outer - r * 0.85, bar_t), (0.0, r * 0.85 + (hy_outer - r * 0.85) * 0.5, h * 0.74))
    _add_box(bm, (bar_t, hy_outer - r * 0.85, bar_t), (0.0, r * 0.85 + (hy_outer - r * 0.85) * 0.5, h * 0.26))
    _add_box(bm, (bar_t, bar_t, h * 0.50), (0.0, hy_outer - bar_t * 0.5, h * 0.50))


def _shape_tumbler_tapered(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    r = min(w, d) * 0.5
    _add_lathe(bm, [
        (r * 0.72, 0.0),
        (r * 0.82, h * 0.25),
        (r * 0.96, h * 0.85),
        (r * 1.00, h * 0.98),
        (r * 0.86, h * 1.00),
        (r * 0.78, h * 0.18),
    ], segments=20)


def _shape_stemmed_glass(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    r = min(w, d) * 0.5
    _add_lathe(bm, [
        (r * 0.84, 0.0),
        (r * 0.82, h * 0.04),
        (r * 0.18, h * 0.09),
        (r * 0.14, h * 0.46),
        (r * 0.42, h * 0.55),
        (r * 0.96, h * 0.82),
        (r * 1.00, h * 1.00),
        (r * 0.88, h * 1.00),
        (r * 0.36, h * 0.58),
    ], segments=20)


def _shape_bowl_ceramic(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    r = min(w, d) * 0.5
    _add_lathe(bm, [
        (r * 0.50, 0.0),
        (r * 0.54, h * 0.12),
        (r * 0.82, h * 0.45),
        (r * 0.98, h * 0.85),
        (r * 1.00, h * 1.00),
        (r * 0.88, h * 1.00),
        (r * 0.65, h * 0.35),
        (r * 0.35, h * 0.18),
    ], segments=22)


def _shape_serving_tray(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    base_h = h * 0.32
    rim_t = min(w, d) * 0.07
    _add_box(bm, (w, d, base_h), (0.0, 0.0, base_h * 0.5))
    _add_box(bm, (w, rim_t, h), (0.0, (d - rim_t) * 0.5, h * 0.5))
    _add_box(bm, (w, rim_t, h), (0.0, -(d - rim_t) * 0.5, h * 0.5))
    _add_box(bm, (rim_t, d, h), ((w - rim_t) * 0.5, 0.0, h * 0.5))
    _add_box(bm, (rim_t, d, h), (-(w - rim_t) * 0.5, 0.0, h * 0.5))


def _shape_folded_cloth(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    _add_box(bm, (w * 0.98, d * 0.96, h * 0.48), (0.0, 0.0, h * 0.24))
    _add_box(bm, (w * 0.94, d * 0.92, h * 0.46), (w * 0.02, -d * 0.02, h * 0.72), rot_xyz=(0.0, 0.0, 0.03))


def _shape_tablet_slate(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    _add_box(bm, (w, d, h * 0.70), (0.0, 0.0, h * 0.35))
    # Top clip / bezel ridge
    _add_box(bm, (w * 0.42, d * 0.10, h * 0.35), (0.0, d * 0.42, h * 0.82))


def _shape_wrench_spanner(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    # Elongated shank along X
    _add_box(bm, (w * 0.68, d * 0.38, h * 0.34), (0.0, 0.0, h * 0.5))
    # C-jaw open head at +X
    _add_box(bm, (w * 0.18, d * 0.96, h * 0.58), (w * 0.38, 0.0, h * 0.5))
    _add_box(bm, (w * 0.14, d * 0.28, h * 0.58), (w * 0.45, d * 0.34, h * 0.5))
    _add_box(bm, (w * 0.14, d * 0.28, h * 0.58), (w * 0.45, -d * 0.34, h * 0.5))
    # Closed ring end at -X
    _add_cylinder(bm, d * 0.44, d * 0.44, h * 0.52, (-w * 0.41, 0.0, h * 0.5), segments=14)


def _shape_pipe_wrench(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    _add_box(bm, (w * 0.72, d * 0.44, h * 0.42), (-w * 0.08, 0.0, h * 0.42))
    # Heavy forged head + adjustable hook jaw at +X
    _add_box(bm, (w * 0.24, d * 0.82, h * 0.95), (w * 0.32, 0.0, h * 0.50))
    _add_box(bm, (w * 0.16, d * 0.98, h * 0.36), (w * 0.42, 0.0, h * 0.80))
    _add_cylinder(bm, d * 0.32, d * 0.32, h * 0.44, (w * 0.22, 0.0, h * 0.52), segments=12, rot_xyz=(0.0, math.pi * 0.5, 0.0))


def _shape_handheld_scanner(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    # Ergonomic body + angled sensor housing at +X
    _add_box(bm, (w * 0.72, d * 0.72, h * 0.64), (-w * 0.12, 0.0, h * 0.42))
    _add_box(bm, (w * 0.34, d * 0.98, h * 0.96), (w * 0.32, 0.0, h * 0.50))
    _add_cylinder(bm, d * 0.22, d * 0.18, w * 0.12, (w * 0.46, 0.0, h * 0.58), segments=14, rot_xyz=(0.0, math.pi * 0.5, 0.0))


def _shape_rugged_case(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    _add_box(bm, (w * 0.96, d * 0.94, h * 0.84), (0.0, 0.0, h * 0.42))
    # Lid rim + reinforcement ribs
    _add_box(bm, (w, d * 0.98, h * 0.14), (0.0, 0.0, h * 0.84))
    for rx in (-0.30, 0.0, 0.30):
        _add_box(bm, (w * 0.08, d, h * 0.88), (w * rx, 0.0, h * 0.44))
    # Top carry handle bar
    _add_box(bm, (w * 0.34, d * 0.10, h * 0.09), (0.0, 0.0, h * 0.955))


def _shape_cliff_monolith(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    # Stratified stepped cliff core + flanking angular rock buttresses
    tiers = [
        ((w * 0.50, d * 0.48, h * 0.40), (0.0, 0.0, h * 0.30)),
        ((w * 0.40, d * 0.38, h * 0.44), (-w * 0.14, d * 0.06, h * 0.58)),
        ((w * 0.34, d * 0.34, h * 0.38), (w * 0.18, -d * 0.08, h * 0.48)),
        ((w * 0.26, d * 0.28, h * 0.28), (-w * 0.04, -d * 0.04, h * 0.80)),
    ]
    for radii, center in tiers:
        _add_icosphere_rock(bm, radii, center, rng, subdivisions=2, jaggedness=0.30)


def _shape_boulder_cluster(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    _add_icosphere_rock(bm, (w * 0.38, d * 0.40, h * 0.48), (-w * 0.08, 0.0, h * 0.46), rng, subdivisions=2, jaggedness=0.25)
    _add_icosphere_rock(bm, (w * 0.26, d * 0.28, h * 0.30), (w * 0.24, d * 0.14, h * 0.26), rng, subdivisions=2, jaggedness=0.26)
    _add_icosphere_rock(bm, (w * 0.20, d * 0.22, h * 0.22), (w * 0.16, -d * 0.24, h * 0.18), rng, subdivisions=1, jaggedness=0.22)


def _shape_fallen_log(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    r = min(d, h) * 0.48
    _add_cylinder(bm, r * 1.05, r * 0.78, w, (0.0, 0.0, r), segments=14, rot_xyz=(0.0, math.pi * 0.5, 0.0))
    # Broken branch stubs
    _add_cylinder(bm, r * 0.36, r * 0.18, r * 1.2, (-w * 0.18, r * 0.45, r * 1.25), segments=8, rot_xyz=(0.55, 0.3, 0.2))
    _add_cylinder(bm, r * 0.30, r * 0.14, r * 1.0, (w * 0.22, -r * 0.42, r * 1.15), segments=8, rot_xyz=(-0.6, -0.25, -0.2))


def _shape_tree_stump(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    r = min(w, d) * 0.34
    _add_lathe(bm, [
        (r * 1.45, 0.0),
        (r * 1.15, h * 0.22),
        (r * 0.92, h * 0.65),
        (r * 0.88, h * 1.00),
    ], segments=14)
    for i in range(4):
        ang = i * (math.pi * 0.5) + 0.35
        _add_box(bm, (r * 0.95, r * 0.32, h * 0.32), (math.cos(ang) * r * 1.0, math.sin(ang) * r * 1.0, h * 0.14), rot_xyz=(0.0, 0.32, ang))


def _shape_shrub_cluster(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    # Radiating arched frond / foliage fans
    frond_count = 10
    for i in range(frond_count):
        ang = (i / frond_count) * math.tau + rng.uniform(-0.12, 0.12)
        pitch = rng.uniform(0.35, 0.82)
        fl = min(w, d) * rng.uniform(0.38, 0.52)
        fw = fl * 0.34
        ft = max(h * 0.06, 0.025)
        cx = math.cos(ang) * fl * 0.44
        cy = math.sin(ang) * fl * 0.44
        cz = h * rng.uniform(0.32, 0.68)
        _add_box(bm, (fl, fw, ft), (cx, cy, cz), rot_xyz=(0.0, -pitch, ang))
    _add_icosphere_rock(bm, (w * 0.24, d * 0.24, h * 0.28), (0.0, 0.0, h * 0.24), rng, subdivisions=1, jaggedness=0.2)


def _shape_debris_scatter(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    for i in range(7):
        px = rng.uniform(-w * 0.36, w * 0.36)
        py = rng.uniform(-d * 0.36, d * 0.36)
        rx = w * rng.uniform(0.12, 0.24)
        ry = d * rng.uniform(0.12, 0.24)
        rz = h * rng.uniform(0.28, 0.50)
        _add_icosphere_rock(bm, (rx, ry, rz), (px, py, rz * 0.85), rng, subdivisions=1, jaggedness=0.28)


def _shape_amphora_vessel(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    r = min(w, d) * 0.50
    _add_lathe(bm, [
        (r * 0.42, 0.0),
        (r * 0.72, h * 0.20),
        (r * 1.00, h * 0.48),
        (r * 0.82, h * 0.72),
        (r * 0.40, h * 0.84),
        (r * 0.46, h * 0.96),
        (r * 0.54, h * 1.00),
        (r * 0.34, h * 1.00),
        (r * 0.30, h * 0.82),
    ], segments=20)
    # Twin side handles
    for sign in (-1.0, 1.0):
        _add_box(bm, (r * 0.16, r * 0.44, h * 0.22), (0.0, sign * r * 0.64, h * 0.80))


def _shape_pottery_vase(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    r = min(w, d) * 0.50
    _add_lathe(bm, [
        (r * 0.56, 0.0),
        (r * 0.96, h * 0.34),
        (r * 1.00, h * 0.56),
        (r * 0.70, h * 0.80),
        (r * 0.52, h * 0.92),
        (r * 0.64, h * 1.00),
        (r * 0.46, h * 1.00),
        (r * 0.42, h * 0.75),
    ], segments=20)


def _shape_woven_basket(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    r = min(w, d) * 0.50
    _add_lathe(bm, [
        (r * 0.74, 0.0),
        (r * 0.88, h * 0.35),
        (r * 0.98, h * 0.85),
        (r * 1.00, h * 0.96),
        (r * 0.92, h * 1.00),
        (r * 0.84, h * 0.92),
        (r * 0.68, h * 0.15),
    ], segments=18)


def _shape_fabric_sack(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    if w > d * 1.25:
        # Stacked multi-sack cluster
        _add_icosphere_rock(bm, (w * 0.34, d * 0.44, h * 0.30), (-w * 0.18, 0.0, h * 0.28), rng, subdivisions=2, jaggedness=0.14)
        _add_icosphere_rock(bm, (w * 0.34, d * 0.44, h * 0.30), (w * 0.18, 0.0, h * 0.28), rng, subdivisions=2, jaggedness=0.14)
        _add_icosphere_rock(bm, (w * 0.36, d * 0.40, h * 0.28), (0.0, 0.02, h * 0.72), rng, subdivisions=2, jaggedness=0.14)
    else:
        r = min(w, d) * 0.50
        _add_lathe(bm, [
            (r * 0.86, 0.0),
            (r * 1.00, h * 0.30),
            (r * 0.92, h * 0.66),
            (r * 0.48, h * 0.84),
            (r * 0.62, h * 1.00),
        ], segments=16)


def _shape_crate_slatted(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    # Core inner box + corner posts + horizontal perimeter slats
    _add_box(bm, (w * 0.90, d * 0.90, h * 0.94), (0.0, 0.0, h * 0.47))
    post = min(w, d) * 0.11
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _add_box(bm, (post, post, h), (sx * (w - post) * 0.5, sy * (d - post) * 0.5, h * 0.5))
    for zf in (0.14, 0.50, 0.86):
        _add_box(bm, (w, d * 0.98, h * 0.14), (0.0, 0.0, h * zf))


def _shape_draped_rug(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    if h <= 0.08:
        # Flat floor rug with rolled fringe trim
        _add_box(bm, (w, d, h), (0.0, 0.0, h * 0.5))
    elif h > d * 2.0:
        # Hanging vertical bazaar rug + top wooden dowel rod
        _add_box(bm, (w * 0.96, d * 0.55, h * 0.94), (0.0, 0.0, h * 0.47))
        _add_cylinder(bm, d * 0.42, d * 0.42, w, (0.0, 0.0, h * 0.95), segments=12, rot_xyz=(0.0, math.pi * 0.5, 0.0))
    else:
        # Rolled carpet cylinder bundle
        r = min(d, h) * 0.50
        _add_cylinder(bm, r, r, w, (0.0, 0.0, r), segments=18, rot_xyz=(0.0, math.pi * 0.5, 0.0))


def _shape_bottle_group(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    placements = [
        (-w * 0.24, -d * 0.12, h * 1.00, min(w, d) * 0.17),
        (w * 0.06, d * 0.18, h * 0.86, min(w, d) * 0.16),
        (w * 0.28, -d * 0.14, h * 0.72, min(w, d) * 0.15),
        (-w * 0.06, -d * 0.24, h * 0.44, min(w, d) * 0.13),
    ]
    for px, py, bh, br in placements:
        _add_lathe(bm, [
            (br * 0.96, 0.0),
            (br * 1.00, bh * 0.56),
            (br * 0.40, bh * 0.74),
            (br * 0.34, bh * 0.95),
            (br * 0.42, bh * 1.00),
        ], segments=12, offset=(px, py, 0.0))


def _shape_table_lantern(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    r = min(w, d) * 0.50
    _add_lathe(bm, [
        (r * 0.92, 0.0),
        (r * 0.96, h * 0.18),
        (r * 0.72, h * 0.24),
        (r * 0.68, h * 0.66),
        (r * 0.94, h * 0.72),
        (r * 0.56, h * 0.88),
        (r * 0.22, h * 1.00),
    ], segments=12)


def _shape_plant_pot(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    pot_h = h * 0.44
    pot_r = min(w, d) * 0.36
    _add_lathe(bm, [
        (pot_r * 0.70, 0.0),
        (pot_r * 0.96, pot_h * 0.86),
        (pot_r * 1.04, pot_h * 0.94),
        (pot_r * 1.04, pot_h),
    ], segments=18)
    # Stem + leafy foliage crown
    _add_cylinder(bm, pot_r * 0.14, pot_r * 0.10, h * 0.34, (0.0, 0.0, pot_h + h * 0.15), segments=10)
    for i in range(6):
        ang = i * (math.tau / 6.0)
        _add_icosphere_rock(
            bm,
            (w * 0.26, d * 0.26, h * 0.20),
            (math.cos(ang) * w * 0.18, math.sin(ang) * d * 0.18, pot_h + h * rng.uniform(0.24, 0.38)),
            rng,
            subdivisions=1,
            jaggedness=0.22,
        )


def _shape_oil_drum(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    r = min(w, d) * 0.50
    _add_lathe(bm, [
        (r * 0.96, 0.0),
        (r * 0.96, h * 0.30),
        (r * 1.00, h * 0.33),
        (r * 0.96, h * 0.36),
        (r * 0.96, h * 0.64),
        (r * 1.00, h * 0.67),
        (r * 0.96, h * 0.70),
        (r * 0.96, h * 0.97),
        (r * 1.00, h * 1.00),
    ], segments=22)


def _shape_corrugated_scrap(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    # Three leaning corrugated sheets
    for idx, (ox, oy, rot_x, rot_z) in enumerate([
        (-w * 0.10, -d * 0.18, 0.14, 0.04),
        (w * 0.06, 0.0, 0.18, -0.05),
        (w * 0.12, d * 0.18, 0.22, 0.08),
    ]):
        _add_box(bm, (w * 0.78, d * 0.16, h * (0.96 - idx * 0.06)), (ox, oy, h * 0.48), rot_xyz=(rot_x, 0.0, rot_z))


def _shape_cable_spool(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    flange_r = min(w, h) * 0.50
    flange_t = d * 0.14
    # Resting upright on twin circular flanges (axis along Y)
    _add_cylinder(bm, flange_r, flange_r, flange_t, (0.0, -(d - flange_t) * 0.5, flange_r), segments=24, rot_xyz=(math.pi * 0.5, 0.0, 0.0))
    _add_cylinder(bm, flange_r, flange_r, flange_t, (0.0, (d - flange_t) * 0.5, flange_r), segments=24, rot_xyz=(math.pi * 0.5, 0.0, 0.0))
    _add_cylinder(bm, flange_r * 0.66, flange_r * 0.66, d - flange_t * 2.0, (0.0, 0.0, flange_r), segments=20, rot_xyz=(math.pi * 0.5, 0.0, 0.0))


def _shape_rubble_pile(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    # Central debris mound + angular concrete slabs / cinderblocks
    _add_icosphere_rock(bm, (w * 0.44, d * 0.42, h * 0.42), (0.0, 0.0, h * 0.34), rng, subdivisions=2, jaggedness=0.28)
    for _ in range(6):
        bx = rng.uniform(-w * 0.32, w * 0.32)
        by = rng.uniform(-d * 0.30, d * 0.30)
        bz = rng.uniform(h * 0.14, h * 0.70)
        _add_box(
            bm,
            (w * rng.uniform(0.18, 0.32), d * rng.uniform(0.14, 0.24), h * rng.uniform(0.18, 0.32)),
            (bx, by, bz),
            rot_xyz=(rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(0, math.tau)),
        )


def _shape_pallet_stack(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    pal_h = h * 0.14
    # Pallet runners + top deck
    for sy in (-0.42, 0.0, 0.42):
        _add_box(bm, (w, d * 0.12, pal_h * 0.72), (0.0, d * sy, pal_h * 0.36))
    _add_box(bm, (w, d, pal_h * 0.28), (0.0, 0.0, pal_h * 0.86))
    # Two tiers of industrial totes
    tote_h = (h - pal_h) * 0.48
    for tier in range(2):
        zc = pal_h + tote_h * (tier + 0.5)
        for sx in (-0.24, 0.24):
            for sy in (-0.23, 0.23):
                if tier == 1 and sx > 0 and sy > 0:
                    continue
                _add_box(bm, (w * 0.44, d * 0.42, tote_h * 0.94), (w * sx, d * sy, zc))


def _shape_sandbag_wall(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    courses = 4
    bags_per_row = 4
    bag_h = h / courses
    bag_w = w / bags_per_row
    for c in range(courses):
        offset = (bag_w * 0.35) if (c % 2 == 1) else 0.0
        for b in range(bags_per_row):
            bx = -w * 0.5 + bag_w * (b + 0.5) + offset * 0.35
            bx = max(-w * 0.44, min(w * 0.44, bx))
            _add_icosphere_rock(
                bm,
                (bag_w * 0.48, d * 0.46, bag_h * 0.54),
                (bx, rng.uniform(-d * 0.04, d * 0.04), bag_h * (c + 0.5)),
                rng,
                subdivisions=1,
                jaggedness=0.10,
            )


def _shape_tarp_supply_stack(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    # Stepped cargo crates draped under a tented sloped tarp profile
    _add_box(bm, (w, d, h * 0.56), (0.0, 0.0, h * 0.28))
    _add_box(bm, (w * 0.84, d * 0.82, h * 0.28), (-w * 0.04, 0.0, h * 0.70))
    _add_box(bm, (w * 0.56, d * 0.60, h * 0.16), (-w * 0.08, 0.04, h * 0.92))


def _shape_toolbox_metal(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    _add_box(bm, (w, d, h * 0.62), (0.0, 0.0, h * 0.31))
    # Hip-roofed hinged lid + top handle bar
    _add_box(bm, (w * 0.98, d * 0.80, h * 0.22), (0.0, 0.0, h * 0.73))
    _add_box(bm, (w * 0.46, d * 0.14, h * 0.12), (0.0, 0.0, h * 0.94))


def _shape_gas_cylinder(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    # Twin pressurized tanks side-by-side
    r = min(w * 0.24, d * 0.48)
    for sx in (-w * 0.24, w * 0.24):
        _add_lathe(bm, [
            (r * 0.96, 0.0),
            (r * 1.00, h * 0.74),
            (r * 0.82, h * 0.84),
            (r * 0.32, h * 0.90),
            (r * 0.36, h * 1.00),
        ], segments=18, offset=(sx, 0.0, 0.0))


def _shape_stone_planter(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    box_h = h * 0.62
    _add_box(bm, (w * 0.94, d * 0.92, box_h * 0.84), (0.0, 0.0, box_h * 0.42))
    _add_box(bm, (w, d, box_h * 0.16), (0.0, 0.0, box_h * 0.92))
    # Trimmed civic ornamental shrubs along planter bed
    for sx in (-w * 0.28, 0.0, w * 0.28):
        _add_icosphere_rock(bm, (w * 0.20, d * 0.34, h * 0.22), (sx, 0.0, box_h + h * 0.16), rng, subdivisions=1, jaggedness=0.22)


def _shape_book_stack(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    n = 5
    bh = h / n
    for i in range(n):
        scale = 1.0 - i * 0.04
        yaw = rng.uniform(-0.14, 0.14)
        _add_box(bm, (w * scale, d * scale, bh * 0.94), (0.0, 0.0, bh * (i + 0.5)), rot_xyz=(0.0, 0.0, yaw))


def _shape_wall_plaque(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    # Outer molded frame + recessed backing panel
    border = min(w, h) * 0.10
    _add_box(bm, (w * 0.94, d * 0.45, h * 0.94), (0.0, -d * 0.22, h * 0.5))
    _add_box(bm, (w, d, border), (0.0, 0.0, border * 0.5))
    _add_box(bm, (w, d, border), (0.0, 0.0, h - border * 0.5))
    _add_box(bm, (border, d, h), (-(w - border) * 0.5, 0.0, h * 0.5))
    _add_box(bm, (border, d, h), ((w - border) * 0.5, 0.0, h * 0.5))


def _shape_cushion_pile(bm: Any, dims: Tuple[float, float, float], rng: random.Random) -> None:
    w, d, h = dims
    _add_icosphere_rock(bm, (w * 0.48, d * 0.46, h * 0.28), (0.0, 0.0, h * 0.26), rng, subdivisions=2, jaggedness=0.08)
    _add_icosphere_rock(bm, (w * 0.40, d * 0.38, h * 0.26), (w * 0.04, -d * 0.04, h * 0.72), rng, subdivisions=2, jaggedness=0.08)


SHAPE_BUILDERS: Dict[str, Callable[[Any, Tuple[float, float, float], random.Random], None]] = {
    "mug_handled": _shape_mug_handled,
    "tumbler_tapered": _shape_tumbler_tapered,
    "stemmed_glass": _shape_stemmed_glass,
    "bowl_ceramic": _shape_bowl_ceramic,
    "serving_tray": _shape_serving_tray,
    "folded_cloth": _shape_folded_cloth,
    "tablet_slate": _shape_tablet_slate,
    "wrench_spanner": _shape_wrench_spanner,
    "pipe_wrench": _shape_pipe_wrench,
    "handheld_scanner": _shape_handheld_scanner,
    "rugged_case": _shape_rugged_case,
    "cliff_monolith": _shape_cliff_monolith,
    "boulder_cluster": _shape_boulder_cluster,
    "fallen_log": _shape_fallen_log,
    "tree_stump": _shape_tree_stump,
    "shrub_cluster": _shape_shrub_cluster,
    "debris_scatter": _shape_debris_scatter,
    "amphora_vessel": _shape_amphora_vessel,
    "pottery_vase": _shape_pottery_vase,
    "woven_basket": _shape_woven_basket,
    "fabric_sack": _shape_fabric_sack,
    "crate_slatted": _shape_crate_slatted,
    "draped_rug": _shape_draped_rug,
    "bottle_group": _shape_bottle_group,
    "table_lantern": _shape_table_lantern,
    "plant_pot": _shape_plant_pot,
    "oil_drum": _shape_oil_drum,
    "corrugated_scrap": _shape_corrugated_scrap,
    "cable_spool": _shape_cable_spool,
    "rubble_pile": _shape_rubble_pile,
    "pallet_stack": _shape_pallet_stack,
    "sandbag_wall": _shape_sandbag_wall,
    "tarp_supply_stack": _shape_tarp_supply_stack,
    "toolbox_metal": _shape_toolbox_metal,
    "gas_cylinder": _shape_gas_cylinder,
    "stone_planter": _shape_stone_planter,
    "book_stack": _shape_book_stack,
    "wall_plaque": _shape_wall_plaque,
    "cushion_pile": _shape_cushion_pile,
}

SUPPORTED_SHAPES = frozenset(SHAPE_BUILDERS.keys())


def _normalize_bmesh_to_target(bm: Any, dims: Tuple[float, float, float], pivot: str) -> Tuple[Tuple[float, float, float], Tuple[float, float, float]]:
    """Fits geometry cleanly to exact [W, D, H] and places origin at base_center or grip_center."""
    bm.verts.ensure_lookup_table()
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)

    cur_w = max(max_x - min_x, 1e-5)
    cur_d = max(max_y - min_y, 1e-5)
    cur_h = max(max_z - min_z, 1e-5)
    tw, td, th = dims
    sx, sy, sz = tw / cur_w, td / cur_d, th / cur_h

    cx = (min_x + max_x) * 0.5
    cy = (min_y + max_y) * 0.5
    cz = (min_z + max_z) * 0.5 if pivot == "grip_center" else min_z

    for v in bm.verts:
        v.co.x = (v.co.x - cx) * sx
        v.co.y = (v.co.y - cy) * sy
        v.co.z = (v.co.z - cz) * sz

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    out_xs = [v.co.x for v in bm.verts]
    out_ys = [v.co.y for v in bm.verts]
    out_zs = [v.co.z for v in bm.verts]
    return (min(out_xs), min(out_ys), min(out_zs)), (max(out_xs), max(out_ys), max(out_zs))


def _assign_box_uvs(bm: Any, uv_scale: float = 1.0) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x, co.y
            elif ax >= ay:
                u, v = co.y, co.z
            else:
                u, v = co.x, co.z
            loop[uv_layer].uv = (u * uv_scale, v * uv_scale)


def _get_or_create_placeholder_material(category: str, tint_rgb: Sequence[float]) -> Any:
    mat_name = f"M_ms_ph_{category}"
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(mat_name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        r, g, b = float(tint_rgb[0]), float(tint_rgb[1]), float(tint_rgb[2])
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = 0.78
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.35
        mat.diffuse_color = (r, g, b, 1.0)
    return mat


def _export_single_glb(obj: Any, glb_path: Path) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_image_format="NONE",
        export_yup=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
    )


def run_blender_batch(
    registry: Dict[str, Any],
    out_dir: Path,
    only_ids: Optional[set[str]] = None,
    category_filter: Optional[str] = None,
    include_imported: bool = False,
) -> Dict[str, Any]:
    if bpy is None or bmesh is None:
        raise RuntimeError("Blender batch mode requires running inside Blender 5.2.1+ (`blender -b -P ...`).")

    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    exported: List[Dict[str, Any]] = []
    total_tris = 0

    for entry in registry.get("assets", []):
        aid = entry["id"]
        if only_ids is not None and aid not in only_ids:
            continue
        if category_filter and entry.get("category") != category_filter:
            continue
        if not include_imported and entry.get("status") == "imported_real_megascan":
            continue

        shape = entry["greybox_shape"]
        builder = SHAPE_BUILDERS[shape]
        dims = tuple(float(v) for v in entry["dimensions_m"])
        pivot = entry["pivot"]
        rng = random.Random(_seed_for_id(aid))

        bm = bmesh.new()
        builder(bm, dims, rng)
        bmin, bmax = _normalize_bmesh_to_target(bm, dims, pivot)
        _assign_box_uvs(bm, uv_scale=1.0)

        mesh_name = f"SM_ms_ph_{aid}"
        mesh = bpy.data.meshes.new(mesh_name)
        bm.to_mesh(mesh)
        bm.free()

        mat = _get_or_create_placeholder_material(entry["category"], entry["greybox_tint_rgb"])
        mesh.materials.append(mat)

        obj = bpy.data.objects.new(mesh_name, mesh)
        bpy.context.collection.objects.link(obj)

        glb_path = compute_expected_glb_path(aid, out_dir)
        _export_single_glb(obj, glb_path)

        mesh.calc_loop_triangles()
        tris = len(mesh.loop_triangles)
        total_tris += tris

        exported.append({
            "id": aid,
            "mesh_name": mesh_name,
            "category": entry["category"],
            "greybox_shape": shape,
            "pivot": pivot,
            "glb_path": str(glb_path.relative_to(REPO_ROOT)) if glb_path.is_relative_to(REPO_ROOT) else str(glb_path),
            "placeholder_ue_mesh": entry["placeholder_ue_mesh"],
            "final_ue_mesh": entry["final_ue_mesh"],
            "bounds_min_m": [round(v, 4) for v in bmin],
            "bounds_max_m": [round(v, 4) for v in bmax],
            "triangles": tris,
            "file_bytes": glb_path.stat().st_size,
        })

        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh, do_unlink=True)

        print(f"[MS-PH] {mesh_name:44s} | {shape:18s} | {dims[0]:.2f}x{dims[1]:.2f}x{dims[2]:.2f}m | {tris:4d} tris")

    manifest = {
        "schema_version": registry.get("schema_version", 1),
        "blender_version": bpy.app.version_string,
        "exported_count": len(exported),
        "total_triangles": total_tris,
        "elapsed_sec": round(time.time() - t0, 2),
        "meshes": exported,
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[MS-PH] Exported {len(exported)} greybox placeholders ({total_tris} tris) -> {manifest_path}")
    print("[script] done")
    return manifest


# --------------------------------------------------------------------------------------------------
# Unreal Engine 5.8.4 `--ue-import` Helper
# --------------------------------------------------------------------------------------------------

def run_ue_import(
    registry: Dict[str, Any],
    out_dir: Path,
    only_ids: Optional[set[str]] = None,
    category_filter: Optional[str] = None,
    include_imported: bool = False,
) -> Dict[str, Any]:
    if unreal is None:
        raise RuntimeError("`--ue-import` must run inside Unreal Editor 5.8 Python.")

    plan = build_ue_import_plan(
        registry,
        out_dir=out_dir,
        only_ids=only_ids,
        category_filter=category_filter,
        include_imported=include_imported,
    )

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    imported_meshes = 0
    missing_glbs: List[str] = []

    for item in plan["mesh_tasks"]:
        glb = Path(item["glb_path"])
        if not glb.exists():
            missing_glbs.append(str(glb))
            continue

        task = unreal.AssetImportTask()
        task.filename = str(glb)
        task.destination_path = item["ue_destination_path"]
        task.destination_name = item["ue_asset_name"]
        task.automated = True
        task.replace_existing = True
        task.save = True
        asset_tools.import_asset_tasks([task])

        mesh = unreal.EditorAssetLibrary.load_asset(item["ue_mesh_path"])
        if isinstance(mesh, unreal.StaticMesh):
            if item["enable_nanite"]:
                nanite_settings = mesh.get_editor_property("nanite_settings")
                nanite_settings.set_editor_property("enabled", True)
                mesh.set_editor_property("nanite_settings", nanite_settings)
            unreal.EditorAssetLibrary.save_asset(item["ue_mesh_path"], only_if_is_dirty=False)
            imported_meshes += 1

    # Create lightweight placeholder deferred decal material instances if a base decal master exists
    created_decals = 0
    decal_parent = unreal.EditorAssetLibrary.load_asset("/Game/Art/Megascans/Placeholders/Decals/M_ms_ph_DecalMaster")
    if decal_parent is None:
        unreal.EditorAssetLibrary.make_directory("/Game/Art/Megascans/Placeholders/Decals")
    for ditem in plan["decal_tasks"]:
        if decal_parent is None:
            break
        mi_path = ditem["ue_decal_material"]
        if not unreal.EditorAssetLibrary.does_asset_exist(mi_path):
            factory = unreal.MaterialInstanceConstantFactoryNew()
            mi = asset_tools.create_asset(
                ditem["ue_asset_name"],
                ditem["ue_destination_path"],
                unreal.MaterialInstanceConstant,
                factory,
            )
            if mi is not None:
                mi.set_editor_property("parent", decal_parent)
                r, g, b = ditem["greybox_tint_rgb"]
                unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
                    mi, "TintColor", unreal.LinearColor(r, g, b, 0.55)
                )
                unreal.EditorAssetLibrary.save_asset(mi_path, only_if_is_dirty=False)
                created_decals += 1

    summary = {
        "ok": len(missing_glbs) == 0,
        "imported_meshes": imported_meshes,
        "planned_meshes": plan["mesh_count"],
        "missing_glbs": missing_glbs,
        "created_decal_placeholders": created_decals,
    }
    print(json.dumps(summary, indent=2))
    unreal.log(f"[MegascansPlaceholders] Imported {imported_meshes}/{plan['mesh_count']} placeholder GLBs, {created_decals} decals.")
    unreal.log("[script] done")
    return summary


# --------------------------------------------------------------------------------------------------
# CLI Entry Point
# --------------------------------------------------------------------------------------------------

def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    if argv is None:
        raw = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    else:
        raw = list(argv)

    parser = argparse.ArgumentParser(
        description="Build exact-dimension Megascans greybox placeholder GLBs (Blender 5.2.1) or import them into UE 5.8.4."
    )
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY_PATH), help="Path to megascans_placeholder_registry.json")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR), help="Output directory for generated placeholder GLBs")
    parser.add_argument("--only", default="", help="Optional comma-separated asset IDs to process")
    parser.add_argument("--category", default="", help="Optional category filter")
    parser.add_argument("--include-imported", action="store_true", help="Also generate/import placeholders for already-imported Megascans")
    parser.add_argument("--validate", action="store_true", help="Pure-Python schema and shape coverage validation")
    parser.add_argument("--dry-run", action="store_true", help="Print build/import plan JSON without invoking Blender or UE")
    parser.add_argument("--ue-import", action="store_true", help="Import generated GLBs into UE 5.8.4 (run inside UE Python)")
    return parser.parse_args(raw)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    reg_path = Path(args.registry)
    out_dir = Path(args.out_dir)
    only_ids = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else None
    category_filter = args.category.strip() or None

    if args.validate:
        res = validate_registry(reg_path)
        print(json.dumps(res, indent=2))
        if not res["passed"]:
            print("[Validation] FAIL")
            return 1
        print("[Validation] PASS")
        print("[script] done")
        return 0

    registry = load_registry(reg_path)

    if args.dry_run:
        plan = build_ue_import_plan(
            registry,
            out_dir=out_dir,
            only_ids=only_ids,
            category_filter=category_filter,
            include_imported=args.include_imported,
        )
        print(json.dumps(plan, indent=2))
        print("[script] done")
        return 0

    if args.ue_import:
        res = run_ue_import(
            registry,
            out_dir=out_dir,
            only_ids=only_ids,
            category_filter=category_filter,
            include_imported=args.include_imported,
        )
        return 0 if res.get("ok") else 1

    run_blender_batch(
        registry,
        out_dir=out_dir,
        only_ids=only_ids,
        category_filter=category_filter,
        include_imported=args.include_imported,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
