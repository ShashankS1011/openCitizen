#!/usr/bin/env python3
"""Automated Tier-3 AAA GLB Validation & Studio 4-View Contact-Sheet Gate (`tier3_qa_gate.py`).

Wave 0 Automated QA Gate for SpaceGame (UE 5.8.4 + Blender 5.2.1).

Two execution modes:
  1. **Offline Pure-Python GLB Validation** (ZERO `bpy` required — runs in milliseconds in CI/tests):
       python3 Tools/blender/loc_kit/tier3_qa_gate.py <glb1> [glb2 ...] [--tier auto|small|medium|hero]
                                                      [--mount ground|wall|ceiling|floating]
                                                      [--z-tol 0.008] [--bbox-tol 0.05]
                                                      [--min-materials 3] [--strict-glass]
                                                      [--json-out report.json]
     Checks every `.glb` for:
       (a) `z_min` ground contact within `±0.008 m` (configurable for wall/ceiling props),
       (b) Triangle count within Tier-3 band (`>= 8,000` small, `>= 20,000` furniture/doors/barricades,
           `>= 35,000` hero assemblies),
       (c) Smart-Object bounding-box parity (`±5%` on X/Y/Z against
           `Content/Animation/SmartObjects/prop_interaction_registry.json` for all registered props),
       (d) Zero forbidden translucent glass materials on Nanite meshes (`MI_PBR_Glass_Tinted`,
           `MI_Glass_Clear`, `MI_Glass_Architectural`, `MI_PBR_WaterBasin`, `M_SpaceGame_Glass`,
           glTF `alphaMode == "BLEND"`, `KHR_materials_transmission`, or `baseColorFactor.a < 0.99`),
       (e) Valid multi-material contrast (`>= 3` distinct referenced materials on Tier-3 props).

  2. **Blender 5.2.1 Cycles 4-View Contact-Sheet Mode (`--render-sheet`)**:
       blender --background --python Tools/blender/loc_kit/tier3_qa_gate.py -- \\
         --render-sheet <glb1> [glb2 ...] --out <contact_sheet.jpg> [--samples 32]
     Renders 4 studio turntable angles per prop (`front-3/4`, `rear-3/4`, `side`, `close-up`) and
     composes a labeled 4x4 JPEG contact sheet guaranteed `< 450 KB` for coordinator visual sign-off.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import struct
import sys
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Sequence

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SMART_OBJECT_REGISTRY = (
    PROJECT_ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"
)

# Tier-3 minimum triangle bands
TIER3_TRI_BANDS: dict[str, int] = {
    "small": 8_000,
    "medium": 20_000,
    "hero": 35_000,
}

# Forbidden translucent UE Material Instances on Nanite meshes
FORBIDDEN_TRANSLUCENT_MI_NAMES: frozenset[str] = frozenset(
    {
        "mi_pbr_glass_tinted",
        "mi_glass_clear",
        "mi_glass_architectural",
        "mi_pbr_waterbasin",
        "m_spacegame_glass",
    }
)

# Raw Blender glass slot tokens (warned by default because import_tier3_eye_level_props remaps them;
# hard-failed when --strict-glass is enabled)
RAW_GLASS_SLOT_TOKENS: tuple[str, ...] = (
    "_glass",
    "glass_clear",
    "canopy_glass",
    "canopy_gold_glass",
    "bridge_glass_smoked",
    "glass_smoked",
    "glass_sapphire",
    "water_basin",
    "water_pool",
)

# glTF 2.0 component type byte sizes & struct format codes
_GLTF_COMP_FMT: dict[int, tuple[str, int]] = {
    5120: ("b", 1),  # BYTE
    5121: ("B", 1),  # UNSIGNED_BYTE
    5122: ("h", 2),  # SHORT
    5123: ("H", 2),  # UNSIGNED_SHORT
    5125: ("I", 4),  # UNSIGNED_INT
    5126: ("f", 4),  # FLOAT
}

_GLTF_TYPE_COUNTS: dict[str, int] = {
    "SCALAR": 1,
    "VEC2": 2,
    "VEC3": 3,
    "VEC4": 4,
    "MAT2": 4,
    "MAT3": 9,
    "MAT4": 16,
}

# Keywords used for auto tier-band inference when --tier auto is selected
_HERO_KEYWORDS: tuple[str, ...] = (
    "hero",
    "turret",
    "airlock_gate",
    "bridge_console",
    "holo_kiosk_hero",
    "medbay_pod",
    "reactor_core",
    "landing_pad",
)
_MEDIUM_KEYWORDS: tuple[str, ...] = (
    "bench",
    "barricade",
    "door",
    "gate",
    "table",
    "desk",
    "booth",
    "counter",
    "sofa",
    "couch",
    "bunk",
    "bed",
    "kiosk",
    "stall",
    "cabinet",
    "locker",
    "planter",
    "bollard_row",
    "workbench",
    "console",
    "rack",
    "crate",
    "canopy",
    "awning",
)


# ---------------------------------------------------------------------------
# Pure-Python 4x4 Transform Helpers for glTF Node Hierarchy
# ---------------------------------------------------------------------------

def _mat4_identity() -> list[list[float]]:
    return [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]


def _mat4_mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [
        [sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)]
        for r in range(4)
    ]


def _mat4_from_node(node: dict[str, Any]) -> list[list[float]]:
    if "matrix" in node:
        m = [float(v) for v in node["matrix"]]
        # glTF stores matrices column-major
        return [
            [m[0], m[4], m[8], m[12]],
            [m[1], m[5], m[9], m[13]],
            [m[2], m[6], m[10], m[14]],
            [m[3], m[7], m[11], m[15]],
        ]
    tx, ty, tz = [float(v) for v in node.get("translation", (0.0, 0.0, 0.0))]
    qx, qy, qz, qw = [float(v) for v in node.get("rotation", (0.0, 0.0, 0.0, 1.0))]
    sx, sy, sz = [float(v) for v in node.get("scale", (1.0, 1.0, 1.0))]
    # Quaternion to rotation matrix
    xx, yy, zz = qx * qx, qy * qy, qz * qz
    xy, xz, yz = qx * qy, qx * qz, qy * qz
    wx, wy, wz = qw * qx, qw * qy, qw * qz
    r00 = (1.0 - 2.0 * (yy + zz)) * sx
    r01 = (2.0 * (xy - wz)) * sy
    r02 = (2.0 * (xz + wy)) * sz
    r10 = (2.0 * (xy + wz)) * sx
    r11 = (1.0 - 2.0 * (xx + zz)) * sy
    r12 = (2.0 * (yz - wx)) * sz
    r20 = (2.0 * (xz - wy)) * sx
    r21 = (2.0 * (yz + wx)) * sy
    r22 = (1.0 - 2.0 * (xx + yy)) * sz
    return [
        [r00, r01, r02, tx],
        [r10, r11, r12, ty],
        [r20, r21, r22, tz],
        [0.0, 0.0, 0.0, 1.0],
    ]


def _mat4_is_identity(m: list[list[float]], eps: float = 1e-6) -> bool:
    for r in range(4):
        for c in range(4):
            target = 1.0 if r == c else 0.0
            if abs(m[r][c] - target) > eps:
                return False
    return True


def _mat4_apply(m: list[list[float]], x: float, y: float, z: float) -> tuple[float, float, float]:
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3],
        m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3],
        m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3],
    )


def _gltf_yup_to_blender_zup(gx: float, gy: float, gz: float) -> tuple[float, float, float]:
    """Converts glTF right-handed +Y-up coordinates into Blender/UE local +Z-up metres."""
    return (gx, -gz, gy)


# ---------------------------------------------------------------------------
# Pure-Python Binary GLB Parser
# ---------------------------------------------------------------------------

@dataclass
class MaterialInfo:
    index: int
    name: str
    alpha_mode: str = "OPAQUE"
    base_alpha: float = 1.0
    has_transmission: bool = False
    referenced: bool = False


@dataclass
class GlbMetrics:
    path: str
    part_id: str
    file_bytes: int
    triangles: int
    vertices: int
    primitives: int
    bmin_zup: tuple[float, float, float]
    bmax_zup: tuple[float, float, float]
    size_zup: tuple[float, float, float]
    z_min: float
    materials: list[MaterialInfo] = field(default_factory=list)
    used_material_names: list[str] = field(default_factory=list)


def _read_vec3_accessor(gltf: dict[str, Any], bin_blob: bytes, acc_idx: int) -> list[tuple[float, float, float]]:
    acc = gltf["accessors"][acc_idx]
    count = int(acc["count"])
    comp_type = int(acc["componentType"])
    fmt_char, comp_sz = _GLTF_COMP_FMT[comp_type]
    bv_idx = acc.get("bufferView")
    if bv_idx is None:
        return [(0.0, 0.0, 0.0)] * count
    bv = gltf["bufferViews"][bv_idx]
    base_off = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
    stride = int(bv.get("byteStride", comp_sz * 3))
    out: list[tuple[float, float, float]] = []
    unpack = struct.Struct(f"<3{fmt_char}").unpack_from
    for i in range(count):
        x, y, z = unpack(bin_blob, base_off + i * stride)
        out.append((float(x), float(y), float(z)))
    return out


def parse_glb_metrics(glb_path: Path | str) -> GlbMetrics:
    """Parses a binary glTF 2.0 `.glb` file in pure Python without `bpy`."""
    p = Path(glb_path)
    raw = p.read_bytes()
    if len(raw) < 20:
        raise ValueError(f"GLB too small ({len(raw)} bytes): {p}")
    magic, version, total_len = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError(f"Not a valid glTF 2.0 binary file (magic={magic!r}, version={version}): {p}")

    # Parse chunks (JSON chunk 0 + optional BIN chunk 1)
    offset = 12
    gltf: dict[str, Any] | None = None
    bin_blob = b""
    while offset + 8 <= len(raw):
        chunk_len, chunk_type = struct.unpack_from("<II", raw, offset)
        chunk_data = raw[offset + 8 : offset + 8 + chunk_len]
        offset += 8 + chunk_len
        if chunk_type == 0x4E4F534A:  # JSON
            gltf = json.loads(chunk_data.decode("utf-8"))
        elif chunk_type == 0x004E4942:  # BIN
            bin_blob = chunk_data
    if gltf is None:
        raise ValueError(f"GLB missing JSON chunk: {p}")

    # Materials metadata
    mat_list: list[MaterialInfo] = []
    for idx, m in enumerate(gltf.get("materials", [])):
        pbr = m.get("pbrMetallicRoughness", {})
        bcf = pbr.get("baseColorFactor", [1.0, 1.0, 1.0, 1.0])
        base_alpha = float(bcf[3]) if len(bcf) >= 4 else 1.0
        exts = m.get("extensions", {})
        mat_list.append(
            MaterialInfo(
                index=idx,
                name=str(m.get("name", f"material_{idx}")),
                alpha_mode=str(m.get("alphaMode", "OPAQUE")),
                base_alpha=base_alpha,
                has_transmission=("KHR_materials_transmission" in exts),
                referenced=False,
            )
        )

    # Walk scene node graph to collect (mesh_index, world_mat4) pairs
    nodes = gltf.get("nodes", [])
    mesh_instances: list[tuple[int, list[list[float]]]] = []
    scenes = gltf.get("scenes", [])
    if scenes and nodes:
        scene_idx = int(gltf.get("scene", 0))
        roots = scenes[scene_idx].get("nodes", [])

        def _walk(ni: int, parent_m: list[list[float]]) -> None:
            nd = nodes[ni]
            cur_m = _mat4_mul(parent_m, _mat4_from_node(nd))
            if "mesh" in nd:
                mesh_instances.append((int(nd["mesh"]), cur_m))
            for ch in nd.get("children", []):
                _walk(int(ch), cur_m)

        for r in roots:
            _walk(int(r), _mat4_identity())
    else:
        for mi in range(len(gltf.get("meshes", []))):
            mesh_instances.append((mi, _mat4_identity()))

    meshes = gltf.get("meshes", [])
    accessors = gltf.get("accessors", [])
    triangles = 0
    vertices = 0
    primitives = 0
    zup_min = [float("inf"), float("inf"), float("inf")]
    zup_max = [float("-inf"), float("-inf"), float("-inf")]

    def _accum_zup(x: float, y: float, z: float) -> None:
        if x < zup_min[0]:
            zup_min[0] = x
        if y < zup_min[1]:
            zup_min[1] = y
        if z < zup_min[2]:
            zup_min[2] = z
        if x > zup_max[0]:
            zup_max[0] = x
        if y > zup_max[1]:
            zup_max[1] = y
        if z > zup_max[2]:
            zup_max[2] = z

    for mesh_idx, world_m in mesh_instances:
        mesh = meshes[mesh_idx]
        is_id = _mat4_is_identity(world_m)
        for prim in mesh.get("primitives", []):
            primitives += 1
            mode = int(prim.get("mode", 4))  # 4 = TRIANGLES
            mat_idx = prim.get("material")
            if mat_idx is not None and 0 <= int(mat_idx) < len(mat_list):
                mat_list[int(mat_idx)].referenced = True
            attrs = prim.get("attributes", {})
            pos_idx = attrs.get("POSITION")
            v_count = int(accessors[pos_idx]["count"]) if pos_idx is not None else 0
            vertices += v_count
            if "indices" in prim:
                ic = int(accessors[prim["indices"]]["count"])
            else:
                ic = v_count
            if mode == 4:
                triangles += ic // 3
            elif mode in (5, 6):  # TRIANGLE_STRIP / TRIANGLE_FAN
                triangles += max(0, ic - 2)

            if pos_idx is not None:
                pos_acc = accessors[pos_idx]
                if is_id and "min" in pos_acc and "max" in pos_acc:
                    mn = [float(v) for v in pos_acc["min"]]
                    mx = [float(v) for v in pos_acc["max"]]
                    # Exact AABB transform under identity -> glTF Y-up to Blender Z-up
                    for gx in (mn[0], mx[0]):
                        for gy in (mn[1], mx[1]):
                            for gz in (mn[2], mx[2]):
                                _accum_zup(*_gltf_yup_to_blender_zup(gx, gy, gz))
                elif bin_blob:
                    for gx, gy, gz in _read_vec3_accessor(gltf, bin_blob, pos_idx):
                        wx, wy, wz = _mat4_apply(world_m, gx, gy, gz)
                        _accum_zup(*_gltf_yup_to_blender_zup(wx, wy, wz))
                elif "min" in pos_acc and "max" in pos_acc:
                    mn = [float(v) for v in pos_acc["min"]]
                    mx = [float(v) for v in pos_acc["max"]]
                    for gx in (mn[0], mx[0]):
                        for gy in (mn[1], mx[1]):
                            for gz in (mn[2], mx[2]):
                                wx, wy, wz = _mat4_apply(world_m, gx, gy, gz)
                                _accum_zup(*_gltf_yup_to_blender_zup(wx, wy, wz))

    if zup_min[0] == float("inf"):
        bmin = (0.0, 0.0, 0.0)
        bmax = (0.0, 0.0, 0.0)
    else:
        bmin = (round(zup_min[0], 5), round(zup_min[1], 5), round(zup_min[2], 5))
        bmax = (round(zup_max[0], 5), round(zup_max[1], 5), round(zup_max[2], 5))
    size = (
        round(bmax[0] - bmin[0], 5),
        round(bmax[1] - bmin[1], 5),
        round(bmax[2] - bmin[2], 5),
    )
    used_names = [m.name for m in mat_list if m.referenced]
    return GlbMetrics(
        path=str(p),
        part_id=p.stem,
        file_bytes=len(raw),
        triangles=triangles,
        vertices=vertices,
        primitives=primitives,
        bmin_zup=bmin,
        bmax_zup=bmax,
        size_zup=size,
        z_min=bmin[2],
        materials=mat_list,
        used_material_names=used_names,
    )


# ---------------------------------------------------------------------------
# Smart-Object Registry Loader & Automated 5-Point QA Validator
# ---------------------------------------------------------------------------

def load_smart_object_bounds(
    registry_path: Path | str | None = None,
) -> dict[str, dict[str, Any]]:
    """Loads expected Smart-Object prop bounding boxes keyed by `part_id`."""
    reg_p = Path(registry_path) if registry_path is not None else DEFAULT_SMART_OBJECT_REGISTRY
    if not reg_p.exists():
        return {}
    data = json.loads(reg_p.read_text(encoding="utf-8"))
    out: dict[str, dict[str, Any]] = {}
    for prop in data.get("props", []):
        bounds = prop.get("mesh_bounds_local_m")
        if not bounds or "size" not in bounds:
            continue
        pid = str(prop.get("part_id", ""))
        entry = {
            "part_id": pid,
            "family": prop.get("family", ""),
            "size": [float(v) for v in bounds["size"]],
            "min": [float(v) for v in bounds.get("min", [0.0, 0.0, 0.0])],
            "max": [float(v) for v in bounds.get("max", [0.0, 0.0, 0.0])],
        }
        if pid:
            out[pid] = entry
        src_glb = prop.get("source_glb")
        if src_glb:
            stem = Path(src_glb).stem
            out.setdefault(stem, entry)
    return out


def infer_tier_band(part_id: str, size_zup: tuple[float, float, float]) -> str:
    """Infers Tier-3 triangle budget band ('small' / 'medium' / 'hero') from part ID & size."""
    low = part_id.lower()
    max_dim = max(size_zup) if size_zup else 0.0
    if any(k in low for k in _HERO_KEYWORDS) or max_dim >= 4.5:
        return "hero"
    if any(k in low for k in _MEDIUM_KEYWORDS) or max_dim >= 1.35:
        return "medium"
    return "small"


@dataclass
class QaResult:
    part_id: str
    path: str
    passed: bool
    tier_band: str
    min_tris_required: int
    triangles: int
    z_min: float
    size_zup: tuple[float, float, float]
    material_count: int
    used_materials: list[str]
    smart_object_registered: bool
    smart_object_delta_pct: dict[str, float] = field(default_factory=dict)
    checks: dict[str, bool] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def validate_glb(
    glb_path: Path | str,
    *,
    tier: str = "auto",
    min_tris: int | None = None,
    mount_mode: str = "ground",
    z_tol: float = 0.008,
    bbox_tol: float = 0.05,
    min_materials: int = 3,
    strict_glass: bool = False,
    allow_translucent: bool = False,
    smart_object_bounds: dict[str, dict[str, Any]] | None = None,
    registry_path: Path | str | None = None,
) -> QaResult:
    """Runs all 5 Tier-3 AAA QA checks on a single `.glb` file."""
    metrics = parse_glb_metrics(glb_path)
    so_map = (
        smart_object_bounds
        if smart_object_bounds is not None
        else load_smart_object_bounds(registry_path)
    )

    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, bool] = {}

    # 1. Ground contact z_min check
    if mount_mode == "ground":
        ok_ground = abs(metrics.z_min) <= z_tol
        checks["ground_contact"] = ok_ground
        if not ok_ground:
            errors.append(
                f"ground_contact: z_min={metrics.z_min:+.5f} m exceeds ±{z_tol:.4f} m tolerance"
            )
    else:
        checks["ground_contact"] = True

    # 2. Tier-3 triangle count band check
    tier_band = infer_tier_band(metrics.part_id, metrics.size_zup) if tier == "auto" else tier
    if tier_band not in TIER3_TRI_BANDS:
        raise ValueError(f"Unknown tier band '{tier_band}'; expected one of {list(TIER3_TRI_BANDS)}")
    req_tris = int(min_tris) if min_tris is not None else TIER3_TRI_BANDS[tier_band]
    ok_tris = metrics.triangles >= req_tris
    checks["tri_budget"] = ok_tris
    if not ok_tris:
        errors.append(
            f"tri_budget: {metrics.triangles:,} tris < {req_tris:,} required for tier '{tier_band}'"
        )

    # 3. Smart-Object bounding-box parity (±5% on X/Y/Z)
    so_entry = so_map.get(metrics.part_id)
    so_deltas: dict[str, float] = {}
    if so_entry is not None:
        exp = so_entry["size"]
        ok_bbox = True
        for axis_i, axis_name in enumerate(("x", "y", "z")):
            exp_v = float(exp[axis_i])
            act_v = float(metrics.size_zup[axis_i])
            if exp_v > 1e-5:
                rel = abs(act_v - exp_v) / exp_v
            else:
                rel = abs(act_v - exp_v)
            so_deltas[axis_name] = round(rel * 100.0, 2)
            if rel > bbox_tol:
                ok_bbox = False
                errors.append(
                    f"smart_object_bbox_{axis_name}: actual={act_v:.4f} m vs registry={exp_v:.4f} m "
                    f"(drift {rel * 100.0:.2f}% > ±{bbox_tol * 100.0:.1f}%)"
                )
        checks["smart_object_bbox"] = ok_bbox
    else:
        checks["smart_object_bbox"] = True

    # 4. Zero forbidden translucent glass materials on Nanite meshes
    ok_glass = True
    if not allow_translucent:
        for m in metrics.materials:
            if not m.referenced:
                continue
            low = m.name.lower()
            is_forbidden_mi = any(tok in low for tok in FORBIDDEN_TRANSLUCENT_MI_NAMES)
            is_gltf_translucent = (
                m.alpha_mode.upper() == "BLEND"
                or m.has_transmission
                or m.base_alpha < 0.99
            )
            is_raw_glass_slot = any(tok in low for tok in RAW_GLASS_SLOT_TOKENS)
            if is_forbidden_mi or is_gltf_translucent:
                ok_glass = False
                errors.append(
                    f"nanite_translucent_glass: forbidden translucent material '{m.name}' "
                    f"(alphaMode={m.alpha_mode}, alpha={m.base_alpha:.2f}, transmission={m.has_transmission})"
                )
            elif is_raw_glass_slot:
                msg = (
                    f"raw_glass_slot: '{m.name}' requires UE import remap to opaque "
                    f"MI_PBR_ArchGlass_CurtainWall (or replace with opaque emissive/chrome slot)"
                )
                if strict_glass:
                    ok_glass = False
                    errors.append(msg)
                else:
                    warnings.append(msg)
    checks["no_translucent_glass"] = ok_glass

    # 5. Multi-material contrast (>= 3 distinct referenced materials)
    n_mats = len(metrics.used_material_names)
    ok_mats = n_mats >= min_materials
    checks["material_contrast"] = ok_mats
    if not ok_mats:
        errors.append(
            f"material_contrast: {n_mats} distinct material(s) < {min_materials} required ({metrics.used_material_names})"
        )

    passed = all(checks.values()) and not errors
    return QaResult(
        part_id=metrics.part_id,
        path=metrics.path,
        passed=passed,
        tier_band=tier_band,
        min_tris_required=req_tris,
        triangles=metrics.triangles,
        z_min=metrics.z_min,
        size_zup=metrics.size_zup,
        material_count=n_mats,
        used_materials=metrics.used_material_names,
        smart_object_registered=(so_entry is not None),
        smart_object_delta_pct=so_deltas,
        checks=checks,
        errors=errors,
        warnings=warnings,
    )


def validate_glbs(
    glb_paths: Sequence[Path | str],
    **kwargs: Any,
) -> dict[str, Any]:
    """Validates a batch of GLBs and returns a structured summary dict."""
    so_map = kwargs.pop("smart_object_bounds", None)
    if so_map is None:
        so_map = load_smart_object_bounds(kwargs.get("registry_path"))
    results = [validate_glb(p, smart_object_bounds=so_map, **kwargs) for p in glb_paths]
    passed_n = sum(1 for r in results if r.passed)
    return {
        "ok": passed_n == len(results) and len(results) > 0,
        "total": len(results),
        "passed": passed_n,
        "failed": len(results) - passed_n,
        "results": [asdict(r) for r in results],
    }


# ---------------------------------------------------------------------------
# Blender 5.2.1 Cycles 4-View Studio Turntable & 4x4 Contact-Sheet Renderer
# ---------------------------------------------------------------------------

# Compact 5x7 uppercase bitmap font (pure Python — works without Pillow or system fonts!)
_FONT_5X7: dict[str, tuple[str, ...]] = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10011", "10101", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}

STUDIO_ANGLES: tuple[tuple[str, float, float, float, float], ...] = (
    # (label, azimuth_deg, elevation_deg, dist_mult, target_z_frac)
    ("FRONT-3/4", -35.0, 22.0, 2.05, 0.48),
    ("REAR-3/4", 145.0, 24.0, 2.05, 0.48),
    ("SIDE", 90.0, 14.0, 2.15, 0.48),
    ("CLOSE-UP", -22.0, 16.0, 1.12, 0.58),
)


def _draw_text_np(
    canvas: Any,
    x0: int,
    y0: int,
    text: str,
    color: tuple[int, int, int] = (232, 236, 240),
    scale: int = 2,
) -> None:
    h, w, _ = canvas.shape
    cx = x0
    for ch in text.upper():
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    px0 = cx + rx * scale
                    py0 = y0 + ry * scale
                    px1 = min(w, px0 + scale)
                    py1 = min(h, py0 + scale)
                    if 0 <= px0 < w and 0 <= py0 < h:
                        canvas[py0:py1, px0:px1] = color
        cx += 6 * scale


def _save_jpeg_under_450kb(
    path_jpg: str,
    rgb_u8: Any,
    max_bytes: int = 440_000,
    start_quality: int = 90,
) -> int:
    import numpy as np

    os.makedirs(os.path.dirname(os.path.abspath(path_jpg)), exist_ok=True)
    try:
        from PIL import Image

        im = Image.fromarray(rgb_u8, mode="RGB")
        for q in (start_quality, 86, 82, 78, 72, 66, 60):
            im.save(path_jpg, format="JPEG", quality=q, optimize=True)
            sz = os.path.getsize(path_jpg)
            if sz <= max_bytes:
                return sz
        scale = 0.88
        while True:
            nw = max(480, int(im.width * scale))
            nh = max(320, int(im.height * scale))
            im_s = im.resize((nw, nh), Image.LANCZOS)
            im_s.save(path_jpg, format="JPEG", quality=74, optimize=True)
            sz = os.path.getsize(path_jpg)
            if sz <= max_bytes or nw <= 640:
                return sz
            scale *= 0.88
    except ImportError:
        import bpy

        h, w, _ = rgb_u8.shape
        srgb = rgb_u8[::-1, :, :].astype(np.float32) / 255.0
        lin = np.where(srgb <= 0.04045, srgb / 12.92, np.power((srgb + 0.055) / 1.055, 2.4))
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = lin
        img = bpy.data.images.new("_tmp_tier3_qa_sheet", width=w, height=h, alpha=False)
        img.pixels.foreach_set(rgba.reshape(-1))
        sc = bpy.context.scene
        old_vt, old_exp = sc.view_settings.view_transform, sc.view_settings.exposure
        old_fmt, old_q = sc.render.image_settings.file_format, sc.render.image_settings.quality
        try:
            sc.view_settings.view_transform = "Standard"
            sc.view_settings.exposure = 0.0
            sc.render.image_settings.file_format = "JPEG"
            for q in (start_quality, 84, 76, 68, 60):
                sc.render.image_settings.quality = q
                img.save_render(path_jpg, scene=sc)
                sz = os.path.getsize(path_jpg)
                if sz <= max_bytes:
                    return sz
            return os.path.getsize(path_jpg)
        finally:
            sc.view_settings.view_transform = old_vt
            sc.view_settings.exposure = old_exp
            sc.render.image_settings.file_format = old_fmt
            sc.render.image_settings.quality = old_q
            bpy.data.images.remove(img)


def render_contact_sheet(
    glb_paths: Sequence[Path | str],
    out_jpg: Path | str,
    *,
    cell_w: int = 384,
    cell_h: int = 288,
    samples: int = 32,
    max_bytes: int = 440_000,
    qa_kwargs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Renders 4 studio turntable views per prop inside Blender 5.2.1 Cycles and saves a labeled 4x4 JPEG (<450 KB)."""
    try:
        import bpy
        import numpy as np
        from mathutils import Vector
    except ImportError as exc:
        raise RuntimeError(
            "--render-sheet requires Blender 5.2.1 Python (`bpy` + `numpy`). "
            "Run via `blender --background --python Tools/blender/loc_kit/tier3_qa_gate.py -- --render-sheet ...`."
        ) from exc

    selected = list(glb_paths)[:4]
    if not selected:
        raise ValueError("render_contact_sheet requires at least one GLB path")

    qa_report = validate_glbs(selected, **(qa_kwargs or {}))
    qa_by_id = {r["part_id"]: r for r in qa_report["results"]}

    n_rows = 4  # Always compose a canonical 4x4 studio sheet (4 props max x 4 views)
    n_cols = 4
    header_h = 44
    row_hdr_h = 24
    pad = 6
    sheet_w = pad + n_cols * (cell_w + pad)
    sheet_h = header_h + pad + n_rows * (row_hdr_h + cell_h + pad)
    canvas = np.full((sheet_h, sheet_w, 3), (14, 17, 22), dtype=np.uint8)
    canvas[:header_h, :, :] = (20, 25, 32)
    _draw_text_np(
        canvas,
        14,
        14,
        f"SPACEGAME TIER-3 STUDIO QA SHEET | {qa_report['passed']}/{qa_report['total']} PASSED",
        color=(226, 232, 238),
        scale=2,
    )

    def _setup_studio_scene() -> None:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for dev_type in ("OPTIX", "CUDA", "METAL"):
                try:
                    prefs.compute_device_type = dev_type
                    prefs.get_devices()
                    if any(d.type == dev_type for d in prefs.devices):
                        for d in prefs.devices:
                            d.use = True
                        sc.cycles.device = "GPU"
                        break
                except Exception:
                    continue
        except Exception:
            sc.cycles.device = "CPU"
        sc.render.resolution_x = cell_w
        sc.render.resolution_y = cell_h
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = "PNG"
        try:
            sc.view_settings.view_transform = "AgX"
        except Exception:
            sc.view_settings.view_transform = "Filmic"
        sc.view_settings.exposure = 0.0

        # Neutral dark-slate studio world
        world = bpy.data.worlds.new("Tier3QAStudio")
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg is not None:
            bg.inputs[0].default_value = (0.045, 0.052, 0.064, 1.0)
            bg.inputs[1].default_value = 0.85
        sc.world = world

        # Matte dark studio plinth floor at Z=0
        bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, 0.0))
        floor = bpy.context.active_object
        fmat = bpy.data.materials.new("StudioFloor")
        fmat.use_nodes = True
        bsdf = fmat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.06, 0.068, 0.08, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.72
        floor.data.materials.append(fmat)

    def _add_area_light(name: str, loc: tuple[float, float, float], target: Vector, energy: float, size: float, color: tuple[float, float, float]) -> None:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        direction = (target - Vector(loc)).normalized()
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(lo)

    with tempfile.TemporaryDirectory(prefix="tier3_qa_sheet_") as tmp_dir:
        for row_idx, glb_p in enumerate(selected):
            glb_p = Path(glb_p)
            _setup_studio_scene()
            bpy.ops.import_scene.gltf(filepath=str(glb_p))
            imported_meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name != "Plane"]

            # Compute imported asset bounds
            bmin = Vector((1e9, 1e9, 1e9))
            bmax = Vector((-1e9, -1e9, -1e9))
            for obj in imported_meshes:
                for corner in obj.bound_box:
                    wc = obj.matrix_world @ Vector(corner)
                    bmin.x, bmin.y, bmin.z = min(bmin.x, wc.x), min(bmin.y, wc.y), min(bmin.z, wc.z)
                    bmax.x, bmax.y, bmax.z = max(bmax.x, wc.x), max(bmax.y, wc.y), max(bmax.z, wc.z)
            if bmin.x > 1e8:
                bmin, bmax = Vector((-0.5, -0.5, 0.0)), Vector((0.5, 0.5, 1.0))
            center = (bmin + bmax) * 0.5
            extent = bmax - bmin
            radius = max(0.25, extent.length * 0.5)

            # 3-point studio lighting scaled to prop radius
            _add_area_light("Key", (center.x - radius * 2.2, center.y - radius * 2.4, center.z + radius * 2.2), center, 280.0 * radius * radius, radius * 1.4, (1.0, 0.96, 0.90))
            _add_area_light("Fill", (center.x + radius * 2.6, center.y - radius * 1.4, center.z + radius * 1.2), center, 110.0 * radius * radius, radius * 1.8, (0.78, 0.88, 1.0))
            _add_area_light("Rim", (center.x + radius * 0.6, center.y + radius * 2.6, center.z + radius * 2.0), center, 190.0 * radius * radius, radius * 1.2, (0.94, 0.97, 1.0))

            cam_data = bpy.data.cameras.new("StudioCam")
            cam_data.lens = 50.0
            cam_obj = bpy.data.objects.new("StudioCam", cam_data)
            bpy.context.scene.collection.objects.link(cam_obj)
            bpy.context.scene.camera = cam_obj

            y_row_top = header_h + pad + row_idx * (row_hdr_h + cell_h + pad)
            qa_r = qa_by_id.get(glb_p.stem, {})
            badge = "PASS" if qa_r.get("passed", False) else "FAIL"
            badge_col = (96, 214, 134) if badge == "PASS" else (238, 86, 86)
            canvas[y_row_top : y_row_top + row_hdr_h, pad : sheet_w - pad] = (24, 30, 38)
            sz = qa_r.get("size_zup", (0, 0, 0))
            info_str = (
                f"{glb_p.stem} | {qa_r.get('triangles', 0)} TRIS | "
                f"{qa_r.get('material_count', 0)} MATS | "
                f"{sz[0]:.2f}X{sz[1]:.2f}X{sz[2]:.2f}M | {badge}"
            )
            _draw_text_np(canvas, pad + 8, y_row_top + 6, info_str, color=badge_col, scale=1)

            for col_idx, (v_label, az_deg, el_deg, d_mult, z_frac) in enumerate(STUDIO_ANGLES):
                az = math.radians(az_deg)
                el = math.radians(el_deg)
                dist = radius * d_mult
                tgt = Vector((center.x, center.y, bmin.z + extent.z * z_frac))
                cam_pos = Vector(
                    (
                        tgt.x + dist * math.cos(el) * math.sin(az),
                        tgt.y - dist * math.cos(el) * math.cos(az),
                        tgt.z + dist * math.sin(el),
                    )
                )
                cam_obj.location = cam_pos
                cam_obj.rotation_euler = (tgt - cam_pos).normalized().to_track_quat("-Z", "Y").to_euler()

                tmp_png = os.path.join(tmp_dir, f"r{row_idx}_c{col_idx}.png")
                bpy.context.scene.render.filepath = tmp_png
                bpy.ops.render.render(write_still=True)

                img = bpy.data.images.load(tmp_png, check_existing=False)
                pix = np.empty(cell_w * cell_h * 4, dtype=np.float32)
                img.pixels.foreach_get(pix)
                bpy.data.images.remove(img)
                tile = np.clip(np.round(pix.reshape(cell_h, cell_w, 4)[::-1, :, :3] * 255.0), 0, 255).astype(np.uint8)
                # Label view corner
                tile[0:18, 0:88] = (14, 18, 24)
                _draw_text_np(tile, 6, 5, v_label, color=(212, 224, 236), scale=1)

                x0 = pad + col_idx * (cell_w + pad)
                y0 = y_row_top + row_hdr_h
                canvas[y0 : y0 + cell_h, x0 : x0 + cell_w] = tile

    out_bytes = _save_jpeg_under_450kb(str(out_jpg), canvas, max_bytes=max_bytes)
    return {
        "ok": qa_report["ok"] and out_bytes <= max_bytes,
        "sheet_jpg": str(out_jpg),
        "sheet_bytes": out_bytes,
        "qa": qa_report,
    }


# ---------------------------------------------------------------------------
# CLI Entry Point (Handles Both Direct Python & Blender `--` Args)
# ---------------------------------------------------------------------------

def _extract_cli_argv(argv: Sequence[str] | None = None) -> list[str]:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--" in args:
        return args[args.index("--") + 1 :]
    return args


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SpaceGame Tier-3 AAA GLB Automated QA Gate & Studio Sheet Renderer")
    parser.add_argument("glbs", nargs="+", help="One or more .glb files to validate (or render)")
    parser.add_argument("--tier", choices=("auto", "small", "medium", "hero"), default="auto")
    parser.add_argument("--min-tris", type=int, default=None, help="Explicit minimum triangle override")
    parser.add_argument("--mount", choices=("ground", "wall", "ceiling", "floating"), default="ground")
    parser.add_argument("--z-tol", type=float, default=0.008, help="Max |z_min| tolerance in metres for ground props")
    parser.add_argument("--bbox-tol", type=float, default=0.05, help="Max Smart-Object bbox drift ratio (default 0.05 = 5%)")
    parser.add_argument("--min-materials", type=int, default=3, help="Minimum distinct materials required")
    parser.add_argument("--strict-glass", action="store_true", help="Also fail on raw Blender *_glass slot names")
    parser.add_argument("--allow-translucent", action="store_true", help="Skip translucent glass check (for non-Nanite glass overlays)")
    parser.add_argument("--registry", type=str, default=str(DEFAULT_SMART_OBJECT_REGISTRY))
    parser.add_argument("--json-out", type=str, default=None, help="Optional JSON report output path")
    parser.add_argument("--render-sheet", action="store_true", help="Blender 5.2.1 Cycles mode: render 4-view studio turntable sheet")
    parser.add_argument("--out", type=str, default="tier3_qa_sheet.jpg", help="Output JPEG path for --render-sheet")
    parser.add_argument("--samples", type=int, default=32, help="Cycles samples for --render-sheet")
    ns = parser.parse_args(_extract_cli_argv(argv))

    qa_kwargs = {
        "tier": ns.tier,
        "min_tris": ns.min_tris,
        "mount_mode": ns.mount,
        "z_tol": ns.z_tol,
        "bbox_tol": ns.bbox_tol,
        "min_materials": ns.min_materials,
        "strict_glass": ns.strict_glass,
        "allow_translucent": ns.allow_translucent,
        "registry_path": ns.registry,
    }

    if ns.render_sheet:
        report = render_contact_sheet(ns.glbs, ns.out, samples=ns.samples, qa_kwargs=qa_kwargs)
    else:
        report = validate_glbs(ns.glbs, **qa_kwargs)

    text = json.dumps(report, indent=2)
    if ns.json_out:
        Path(ns.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(ns.json_out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
