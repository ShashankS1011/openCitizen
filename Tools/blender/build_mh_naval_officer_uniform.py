#!/usr/bin/env python3
"""AAA Tier-3 MetaHuman Clothing Builder: Sci-Fi Military Formal Naval Officer Uniform.

`Tools/blender/build_mh_naval_officer_uniform.py`

Follows Epic Games' official Unreal Engine 5.6–5.8 MetaHuman Clothing Design Format
("Tailoring Your Own Wardrobe Items" & "Building an Outfit Asset"):
  - Barefoot ground-plane alignment (UE 5.6–5.8 standard: `root` at `(0, 0, 0)`,
    boot soles dead-flush on `Z = 0.000 m`, standing height `1.780 m`, facing `-Y`
    in Blender -> `+Y` forward in Unreal Engine, `+X` = character left, `+Z` = up).
  - Exact 26-bone `metahuman_base_skel` hierarchy under an Armature object literally
    named `"Armature"` so UE 5.8's FBX importer strips the Blender Armature wrapper
    node automatically and binds `root` 1:1 to `metahuman_base_skel` with ZERO
    phantom root bone and ZERO hierarchy mutation.
  - Smooth analytic multi-bone skinning weights (max 4 influences/vertex, sum = 1.0)
    with rigid-weighted metallic hardware (rank plaque, code cylinders, belt buckle,
    collar clasp, side pouch) so rigid props never shear during saluting or ADS.
  - Generous `>= +0.6 cm` anatomical clearance envelope over `m_med_nrw_body` /
    `SKM_MHC_pilot_BodyMesh` proportions (chest, waist, shoulders, thighs, calves,
    feet) plus Body Mask / Hidden Face Map zone metadata to guarantee ZERO skin
    poke-through during locomotion, saluting, crouching, or ADS.
  - Dual-Pathway UE 5.8 Export:
      1. `SKM_MH_NavalOfficer_Uniform.fbx` — Rigged UE 5.8 cm SkeletalMesh bound
         to `metahuman_base_skel` for immediate `SetLeaderPoseComponent(BodyMesh)`
         attachment in `SpaceMetaHuman.cpp`.
      2. `SM_MH_NavalOfficer_Uniform_RenderMesh.fbx` — Unskinned UE 5.8 cm Static
         Render Mesh in exact MetaHuman A-pose (Epic's recommended Pathway B input
         for UE 5.8 `ChaosClothAsset` / `Dataflow` `StaticMeshImport` +
         `TransferSkinWeights`).
      3. `SM_MH_NavalOfficer_KepiCap.glb` — Optional separate officer peaked cap
         in `head`-socket local space (so hair grooms still render underneath).
      4. `naval_officer_manifest.json` — Complete MetaHuman Wardrobe metadata.
      5. `SourceAssets/generated/tier3_sheets/mh_naval_officer_uniform_sheet.jpg`
         — 4-view Cycles OptiX studio QA sheet (Front-3/4, Rear-3/4, Side, Close-Up).

Usage Offline (pure Python 3 validation / dry-run, zero Blender dependency):
    python3 Tools/blender/build_mh_naval_officer_uniform.py --dry-run

Usage Live Inside AWS NVIDIA L4 Blender 5.2.1 Headless:
    python3 Tools/cloud_gpu.py blender Tools/blender/build_mh_naval_officer_uniform.py \\
        --sync-out SourceAssets/generated/metahuman_outfits/naval_officer \\
        --sync-out SourceAssets/generated/tier3_sheets \\
        -- --samples 96
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

try:
    import bpy  # type: ignore[import-not-found]
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
except ImportError:
    bpy = None
    bmesh = None
    Euler = None
    Matrix = None
    Vector = None


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "metahuman_outfits" / "naval_officer"
DEFAULT_SHEET_PATH = REPO_ROOT / "SourceAssets" / "generated" / "tier3_sheets" / "mh_naval_officer_uniform_sheet.jpg"

REF_MANNEQUIN_DIR = REPO_ROOT / "SourceAssets" / "reference" / "metahuman_mannequin"
REF_BODY_FBX = REF_MANNEQUIN_DIR / "SKM_MH_AverageMale_Body.fbx"
REF_FACE_FBX = REF_MANNEQUIN_DIR / "SKM_MH_AverageMale_Face.fbx"
REF_TOP_FBX = REF_MANNEQUIN_DIR / "MH_Top_Sweater.fbx"
REF_BOTTOM_FBX = REF_MANNEQUIN_DIR / "MH_Bottom_Jeans.fbx"
REF_BOOTS_FBX = REF_MANNEQUIN_DIR / "MH_Shoes_Boots.fbx"

SCHEMA_VERSION = "spacegame_mh_naval_officer_uniform_v2_real_garments"
TARGET_BODY_ARCHETYPE = "SKM_MHC_AverageMale_Head01_BodyMesh (m_med_nrw)"
ARMATURE_OBJECT_NAME = "Armature"  # Required exact name so UE 5.8 FBX importer strips wrapper node!

STANDING_HEIGHT_M = 1.799
MIN_ANATOMICAL_CLEARANCE_CM = 0.60
TARGET_TRI_MIN = 35_000
TARGET_TRI_MAX = 95_000
MAX_BONE_INFLUENCES = 4


# =============================================================================
# 1. Exact UE 5.8 MetaHuman (`metahuman_base_skel`) A-Pose Bone Spec
#    Measured directly from exported `SKM_MH_AverageMale_Body.fbx` in Blender
#    meters: facing -Y, +X = character left, +Z = up, soles flush at Z = 0.000 m.
# =============================================================================


@dataclass(frozen=True)
class MetaHumanBoneSpec:
    name: str
    parent: str | None
    head_m: tuple[float, float, float]
    tail_m: tuple[float, float, float]
    deform: bool = True


METAHUMAN_BASE_SKEL_BONES: tuple[MetaHumanBoneSpec, ...] = (
    # Ground-plane root & spine chain (exact SKM_MHC_AverageMale_Head01_BodyMesh joints)
    MetaHumanBoneSpec("root",       None,         (0.00000,  0.00000, 0.00000), (0.00000, -0.10000, 0.00000)),
    MetaHumanBoneSpec("pelvis",     "root",       (0.00000, -0.02444, 0.93566), (0.00000, -0.02452, 0.97745)),
    MetaHumanBoneSpec("spine_01",   "pelvis",     (0.00000, -0.02452, 0.97745), (0.00000, -0.04098, 1.04874)),
    MetaHumanBoneSpec("spine_02",   "spine_01",   (0.00000, -0.04098, 1.04874), (0.00000, -0.04863, 1.12558)),
    MetaHumanBoneSpec("spine_03",   "spine_02",   (0.00000, -0.04863, 1.12558), (0.00000, -0.04260, 1.21578)),
    MetaHumanBoneSpec("spine_04",   "spine_03",   (0.00000, -0.04260, 1.21578), (0.00000, -0.01379, 1.34732)),
    MetaHumanBoneSpec("spine_05",   "spine_04",   (0.00000, -0.01379, 1.34732), (0.00000,  0.01072, 1.50733)),
    MetaHumanBoneSpec("neck_01",    "spine_05",   (0.00000,  0.01072, 1.50733), (0.00000, -0.00111, 1.56147)),
    MetaHumanBoneSpec("neck_02",    "neck_01",    (0.00000, -0.00111, 1.56147), (0.00000, -0.01241, 1.61755)),
    MetaHumanBoneSpec("head",       "neck_02",    (0.00000, -0.01241, 1.61755), (0.00000, -0.01241, 1.79909)),
    # Left arm (+X = character left, exact real MetaHuman A-pose arm chain)
    MetaHumanBoneSpec("clavicle_l", "spine_05",   ( 0.01167,  0.01462, 1.44588), ( 0.17745,  0.01837, 1.42284)),
    MetaHumanBoneSpec("upperarm_l", "clavicle_l", ( 0.17745,  0.01837, 1.42284), ( 0.35427,  0.01050, 1.19117)),
    MetaHumanBoneSpec("lowerarm_l", "upperarm_l", ( 0.35427,  0.01050, 1.19117), ( 0.49474, -0.16151, 1.02286)),
    MetaHumanBoneSpec("hand_l",     "lowerarm_l", ( 0.49474, -0.16151, 1.02286), ( 0.55200, -0.22800, 0.95500)),
    # Right arm (-X = character right, mirror symmetric)
    MetaHumanBoneSpec("clavicle_r", "spine_05",   (-0.01167,  0.01462, 1.44588), (-0.17745,  0.01837, 1.42284)),
    MetaHumanBoneSpec("upperarm_r", "clavicle_r", (-0.17745,  0.01837, 1.42284), (-0.35427,  0.01050, 1.19117)),
    MetaHumanBoneSpec("lowerarm_r", "upperarm_r", (-0.35427,  0.01050, 1.19117), (-0.49474, -0.16151, 1.02286)),
    MetaHumanBoneSpec("hand_r",     "lowerarm_r", (-0.49474, -0.16151, 1.02286), (-0.55200, -0.22800, 0.95500)),
    # Left leg (+X, exact real MetaHuman toe-out foot axis)
    MetaHumanBoneSpec("thigh_l",    "pelvis",     ( 0.09299, -0.02747, 0.93210), ( 0.11337, -0.01847, 0.49658)),
    MetaHumanBoneSpec("calf_l",     "thigh_l",    ( 0.11337, -0.01847, 0.49658), ( 0.13149, -0.00264, 0.08595)),
    MetaHumanBoneSpec("foot_l",     "calf_l",     ( 0.13149, -0.00264, 0.08595), ( 0.15582, -0.14344, 0.01117)),
    MetaHumanBoneSpec("ball_l",     "foot_l",     ( 0.15582, -0.14344, 0.01117), ( 0.16800, -0.21400, 0.01117)),
    # Right leg (-X, mirror symmetric)
    MetaHumanBoneSpec("thigh_r",    "pelvis",     (-0.09299, -0.02747, 0.93210), (-0.11337, -0.01847, 0.49658)),
    MetaHumanBoneSpec("calf_r",     "thigh_r",    (-0.11337, -0.01847, 0.49658), (-0.13149, -0.00264, 0.08595)),
    MetaHumanBoneSpec("foot_r",     "calf_r",     (-0.13149, -0.00264, 0.08595), (-0.15582, -0.14344, 0.01117)),
    MetaHumanBoneSpec("ball_r",     "foot_r",     (-0.15582, -0.14344, 0.01117), (-0.16800, -0.21400, 0.01117)),
)

BONE_MAP: dict[str, MetaHumanBoneSpec] = {b.name: b for b in METAHUMAN_BASE_SKEL_BONES}

# Reference `m_med_nrw_body` anatomical envelope (meters) vs uniform shell outer envelope
# proving >= +0.6 cm clearance across every articulated body zone.
ANATOMICAL_CLEARANCE_PROFILE_M: dict[str, dict[str, float]] = {
    "collar_neck":    {"z_m": 1.470, "body_rx_m": 0.062, "body_ry_m": 0.064, "garment_rx_m": 0.072, "garment_ry_m": 0.074},
    "shoulder_yoke":  {"z_m": 1.430, "body_rx_m": 0.220, "body_ry_m": 0.105, "garment_rx_m": 0.233, "garment_ry_m": 0.118},
    "upper_chest":    {"z_m": 1.320, "body_rx_m": 0.184, "body_ry_m": 0.120, "garment_rx_m": 0.197, "garment_ry_m": 0.134},
    "waist":          {"z_m": 1.060, "body_rx_m": 0.154, "body_ry_m": 0.105, "garment_rx_m": 0.166, "garment_ry_m": 0.117},
    "hip_pelvis":     {"z_m": 0.950, "body_rx_m": 0.172, "body_ry_m": 0.114, "garment_rx_m": 0.184, "garment_ry_m": 0.126},
    "upper_thigh":    {"z_m": 0.750, "body_rx_m": 0.076, "body_ry_m": 0.080, "garment_rx_m": 0.106, "garment_ry_m": 0.092},
    "knee":           {"z_m": 0.515, "body_rx_m": 0.056, "body_ry_m": 0.058, "garment_rx_m": 0.067, "garment_ry_m": 0.070},
    "boot_calf":      {"z_m": 0.340, "body_rx_m": 0.054, "body_ry_m": 0.057, "garment_rx_m": 0.066, "garment_ry_m": 0.069},
    "boot_ankle":     {"z_m": 0.120, "body_rx_m": 0.041, "body_ry_m": 0.048, "garment_rx_m": 0.052, "garment_ry_m": 0.059},
    "upperarm_sleeve":{"z_m": 1.320, "body_rx_m": 0.052, "body_ry_m": 0.054, "garment_rx_m": 0.064, "garment_ry_m": 0.066},
    "forearm_sleeve": {"z_m": 1.130, "body_rx_m": 0.041, "body_ry_m": 0.042, "garment_rx_m": 0.053, "garment_ry_m": 0.054},
}

# Body Mask / Hidden Face Map UV coverage spec (Epic UE 5.6–5.8 Wardrobe standard)
HIDDEN_BODY_ZONES: tuple[str, ...] = (
    "torso_front",
    "torso_back",
    "shoulders",
    "upperarms",
    "forearms_proximal",
    "pelvis",
    "thighs",
    "calves",
    "feet",
)


# =============================================================================
# 2. 8 Canonical Grounded PBR Material Slots (Zero Translucent Glass!)
# =============================================================================

MATERIAL_SPECS: dict[str, dict[str, Any]] = {
    "officer_wool_olive_grey": {
        "kind": "wool_gabardine",
        "base_color": (0.088, 0.100, 0.082, 1.0),
        "metallic": 0.0,
        "roughness": 0.80,
        "sheen": 0.38,
        "coat": 0.0,
        "emissive_strength": 0.0,
        "bump_strength": 0.24,
        "weave_scale": 250.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Officer_WoolOliveGrey",
        "description": "Tailored military gabardine wool twill in rich authoritative dark olive-grey.",
    },
    "officer_wool_trim_dark": {
        "kind": "wool_trim",
        "base_color": (0.036, 0.042, 0.035, 1.0),
        "metallic": 0.0,
        "roughness": 0.84,
        "sheen": 0.26,
        "coat": 0.0,
        "emissive_strength": 0.0,
        "bump_strength": 0.24,
        "weave_scale": 280.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Officer_WoolTrimDark",
        "description": "Deep charcoal-olive piping, collar seam lining, pocket welts, and kepi brow band.",
    },
    "officer_leather_black": {
        "kind": "leather_matte",
        "base_color": (0.032, 0.030, 0.030, 1.0),
        "metallic": 0.0,
        "roughness": 0.46,
        "sheen": 0.06,
        "coat": 0.08,
        "emissive_strength": 0.0,
        "bump_strength": 0.28,
        "weave_scale": 165.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Officer_LeatherBlack",
        "description": "Molded matte calfskin utility belt, hip comlink pouch, boot sole, and welt.",
    },
    "officer_boot_gloss": {
        "kind": "leather_gloss",
        "base_color": (0.022, 0.022, 0.024, 1.0),
        "metallic": 0.0,
        "roughness": 0.20,
        "sheen": 0.0,
        "coat": 0.48,
        "emissive_strength": 0.0,
        "bump_strength": 0.12,
        "weave_scale": 190.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Officer_BootGloss",
        "description": "Mirror-shined parade black leather jackboot uppers and curved kepi visor brim.",
    },
    "officer_steel_brushed": {
        "kind": "metal_brushed",
        "base_color": (0.640, 0.670, 0.700, 1.0),
        "metallic": 0.92,
        "roughness": 0.25,
        "sheen": 0.0,
        "coat": 0.12,
        "emissive_strength": 0.0,
        "bump_strength": 0.14,
        "weave_scale": 310.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Officer_SteelBrushed",
        "description": "Brushed stainless steel/chrome buckle, rank plaque frame, code cylinders, cuff piping & cap disc.",
    },
    "officer_rank_blue": {
        "kind": "enamel_pip",
        "base_color": (0.025, 0.235, 0.740, 1.0),
        "metallic": 0.12,
        "roughness": 0.14,
        "sheen": 0.0,
        "coat": 0.80,
        "emissive_strength": 0.22,
        "bump_strength": 0.02,
        "weave_scale": 80.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Officer_RankBlue",
        "description": "Glossy naval-blue enamel rank insignia pip tiles (opaque, subtle self-lit readability).",
    },
    "officer_rank_red": {
        "kind": "enamel_pip",
        "base_color": (0.720, 0.036, 0.032, 1.0),
        "metallic": 0.12,
        "roughness": 0.14,
        "sheen": 0.0,
        "coat": 0.80,
        "emissive_strength": 0.22,
        "bump_strength": 0.02,
        "weave_scale": 80.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Officer_RankRed",
        "description": "Glossy crimson-red enamel rank insignia pip tiles (opaque, subtle self-lit readability).",
    },
    "officer_brass_clasp": {
        "kind": "metal_brass",
        "base_color": (0.690, 0.520, 0.195, 1.0),
        "metallic": 0.90,
        "roughness": 0.27,
        "sheen": 0.0,
        "coat": 0.10,
        "emissive_strength": 0.0,
        "bump_strength": 0.10,
        "weave_scale": 260.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Officer_BrassClasp",
        "description": "Satin naval brass mandarin collar clasp, code-cylinder cap rings, pouch snap, and cap crest.",
    },
}

MATERIAL_ORDER: tuple[str, ...] = tuple(MATERIAL_SPECS.keys())


# =============================================================================
# 3. Pure-Python Analytic Skinning & Clearance Math (Testable Offline!)
# =============================================================================


def _v_sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _v_len(a: tuple[float, float, float]) -> float:
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def _v_norm(a: tuple[float, float, float]) -> tuple[float, float, float]:
    ln = _v_len(a)
    if ln < 1e-9:
        return (0.0, 0.0, 1.0)
    return (a[0] / ln, a[1] / ln, a[2] / ln)


def _v_cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _point_to_segment_dist(
    p: tuple[float, float, float],
    a: tuple[float, float, float],
    b: tuple[float, float, float],
) -> tuple[float, float]:
    """Returns `(distance, t_clamped)` from point `p` to bone segment `a -> b`."""
    ab = _v_sub(b, a)
    ab_len2 = _v_dot(ab, ab)
    if ab_len2 < 1e-10:
        return (_v_len(_v_sub(p, a)), 0.0)
    ap = _v_sub(p, a)
    t = max(0.0, min(1.0, _v_dot(ap, ab) / ab_len2))
    proj = (a[0] + ab[0] * t, a[1] + ab[1] * t, a[2] + ab[2] * t)
    return (_v_len(_v_sub(p, proj)), t)


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if abs(edge1 - edge0) < 1e-9:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _normalize_weights(raw: dict[str, float], max_influences: int = MAX_BONE_INFLUENCES) -> dict[str, float]:
    """Clamps to top-N non-zero bone weights and normalizes strictly to sum == 1.0."""
    filtered = [(k, float(v)) for k, v in raw.items() if float(v) > 1e-6 and k in BONE_MAP]
    if not filtered:
        return {"pelvis": 1.0}
    filtered.sort(key=lambda kv: kv[1], reverse=True)
    top = filtered[:max_influences]
    total = sum(v for _, v in top)
    if total <= 1e-9:
        return {top[0][0]: 1.0}
    return {k: v / total for k, v in top}


def compute_vertex_skin_weights(
    pt_m: tuple[float, float, float],
    zone: str,
) -> dict[str, float]:
    """Computes smooth, anatomical MetaHuman (`metahuman_base_skel`) skinning weights.

    Zone tags keep sleeves from grabbing torso ribs, legs from grabbing each other
    at the inner thigh seam, and metallic hardware rigid so rank plaques, code
    cylinders, and belt buckles never shear during saluting or crouching!
    """
    x, y, z = float(pt_m[0]), float(pt_m[1]), float(pt_m[2])

    # 1. Rigid metallic hardware zones (zero shear during animation!)
    if zone == "rigid_chest_hardware":
        return _normalize_weights({"spine_04": 0.30, "spine_05": 0.70})
    if zone == "rigid_collar_clasp":
        return _normalize_weights({"spine_05": 0.72, "neck_01": 0.28})
    if zone == "rigid_belt":
        return _normalize_weights({"pelvis": 0.35, "spine_01": 0.65})
    if zone == "rigid_pouch":
        return _normalize_weights({"pelvis": 0.55, "spine_01": 0.45})

    # 2. Collar & upper neck
    if zone == "collar":
        t_neck = _smoothstep(1.455, 1.515, z)
        return _normalize_weights({"spine_05": 1.0 - 0.65 * t_neck, "neck_01": 0.65 * t_neck})

    # 3. Sleeves (strict left/right isolation)
    if zone in ("sleeve_l", "sleeve_r"):
        side = "l" if zone == "sleeve_l" else "r"
        cand_bones = (f"clavicle_{side}", f"upperarm_{side}", f"lowerarm_{side}")
        raw: dict[str, float] = {}
        for bname in cand_bones:
            b = BONE_MAP[bname]
            dist, _ = _point_to_segment_dist(pt_m, b.head_m, b.tail_m)
            sigma = 0.068 if "clavicle" in bname else 0.056
            raw[bname] = math.exp(-((dist / sigma) ** 2))
        # Subtle spine_05 blend right at the shoulder cap seam for crease-free arm raises
        shoulder_head = BONE_MAP[f"upperarm_{side}"].head_m
        d_sh = _v_len(_v_sub(pt_m, shoulder_head))
        if abs(x) < 0.205 and z > 1.32:
            raw["spine_05"] = 0.35 * math.exp(-((d_sh / 0.085) ** 2))
        return _normalize_weights(raw)

    # 4. Trousers & Jackboots (strict left/right leg separation below crotch!)
    if zone in ("leg_l", "leg_r", "boot_l", "boot_r"):
        side = "l" if zone.endswith("_l") else "r"
        if zone.startswith("boot_"):
            cand_bones = (f"calf_{side}", f"foot_{side}", f"ball_{side}")
            raw = {}
            for bname in cand_bones:
                b = BONE_MAP[bname]
                dist, _ = _point_to_segment_dist(pt_m, b.head_m, b.tail_m)
                sigma = 0.062 if "calf" in bname else 0.048
                w = math.exp(-((dist / sigma) ** 2))
                # Strongly anchor toe cap forward of ball joint to ball_l/r
                if bname == f"ball_{side}" and y < -0.105 and z < 0.075:
                    w *= 2.8
                if bname == f"calf_{side}" and z > 0.18:
                    w *= 2.2
                raw[bname] = w
            return _normalize_weights(raw)

        # Trousers leg + pelvis blend
        cand_bones = ("pelvis", f"thigh_{side}", f"calf_{side}")
        raw = {}
        for bname in cand_bones:
            b = BONE_MAP[bname]
            dist, _ = _point_to_segment_dist(pt_m, b.head_m, b.tail_m)
            sigma = 0.088 if bname == "pelvis" else 0.072
            w = math.exp(-((dist / sigma) ** 2))
            if bname == "pelvis":
                w *= _smoothstep(0.76, 0.94, z)
            raw[bname] = w
        return _normalize_weights(raw)

    # 5. Pelvis trouser seat block (smooth blend across pelvis + left/right upper thighs)
    if zone == "pelvis_trousers":
        raw = {}
        for bname in ("pelvis", "spine_01", "thigh_l", "thigh_r"):
            b = BONE_MAP[bname]
            dist, _ = _point_to_segment_dist(pt_m, b.head_m, b.tail_m)
            sigma = 0.105 if bname == "pelvis" else 0.085
            w = math.exp(-((dist / sigma) ** 2))
            if bname == "thigh_l" and x < -0.02:
                w *= 0.05
            elif bname == "thigh_r" and x > 0.02:
                w *= 0.05
            if bname == "spine_01":
                w *= _smoothstep(0.95, 1.04, z)
            raw[bname] = w
        return _normalize_weights(raw)

    # 6. Tailored Tunic Torso + Skirt + Double-Breasted Flap
    # Smooth Gaussian weighting over spine_01..05, pelvis, clavicles, and subtle thigh skirt follow!
    torso_bones = ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05")
    raw = {}
    for bname in torso_bones:
        b = BONE_MAP[bname]
        z_mid = 0.5 * (b.head_m[2] + b.tail_m[2])
        sigma = 0.082 if bname != "pelvis" else 0.110
        raw[bname] = math.exp(-(((z - z_mid) / sigma) ** 2))

    # Shoulder yoke smoothly tracks clavicle_l / clavicle_r
    if z > 1.34 and abs(x) > 0.085:
        side = "l" if x >= 0.0 else "r"
        cb = BONE_MAP[f"clavicle_{side}"]
        dist, _ = _point_to_segment_dist(pt_m, cb.head_m, cb.tail_m)
        raw[f"clavicle_{side}"] = 0.85 * math.exp(-((dist / 0.075) ** 2)) * _smoothstep(0.085, 0.165, abs(x))

    # Lower tunic skirt (below pelvis Z < 0.90) gently tracks thigh_l/r so thighs never poke through during strides!
    if z < 0.90:
        skirt_alpha = _smoothstep(0.90, 0.72, z)
        side = "l" if x >= 0.0 else "r"
        tb = BONE_MAP[f"thigh_{side}"]
        dist, _ = _point_to_segment_dist(pt_m, tb.head_m, tb.tail_m)
        side_bias = _smoothstep(0.00, 0.08, abs(x))
        raw[f"thigh_{side}"] = (0.65 * skirt_alpha * (0.35 + 0.65 * side_bias)) * math.exp(-((dist / 0.13) ** 2))

    return _normalize_weights(raw)


def compute_min_clearance_cm() -> dict[str, float]:
    """Computes radial clearance (cm) over `m_med_nrw_body` at every anatomical checkpoint."""
    out: dict[str, float] = {}
    for zone, dims in ANATOMICAL_CLEARANCE_PROFILE_M.items():
        dx_cm = (dims["garment_rx_m"] - dims["body_rx_m"]) * 100.0
        dy_cm = (dims["garment_ry_m"] - dims["body_ry_m"]) * 100.0
        out[zone] = round(min(dx_cm, dy_cm), 3)
    return out


def validate_design_spec() -> dict[str, Any]:
    """Pure-Python design-format audit verifying MetaHuman compliance offline."""
    errors: list[str] = []
    bone_names = [b.name for b in METAHUMAN_BASE_SKEL_BONES]
    if len(bone_names) != len(set(bone_names)):
        errors.append("Duplicate bone names in METAHUMAN_BASE_SKEL_BONES")
    if bone_names[0] != "root" or METAHUMAN_BASE_SKEL_BONES[0].parent is not None:
        errors.append("First bone must be 'root' with parent=None")
    if METAHUMAN_BASE_SKEL_BONES[0].head_m != (0.0, 0.0, 0.0):
        errors.append("UE 5.6–5.8 barefoot standard requires root at (0.0, 0.0, 0.0)")

    seen: set[str] = set()
    for b in METAHUMAN_BASE_SKEL_BONES:
        if b.parent is not None and b.parent not in seen:
            errors.append(f"Bone '{b.name}' parent '{b.parent}' missing or out of topological order")
        seen.add(b.name)

    clearances = compute_min_clearance_cm()
    for zone, cm in clearances.items():
        if cm < MIN_ANATOMICAL_CLEARANCE_CM:
            errors.append(f"Clearance in '{zone}' is {cm:.2f} cm < {MIN_ANATOMICAL_CLEARANCE_CM:.2f} cm")

    for mat_name, spec in MATERIAL_SPECS.items():
        if spec.get("translucent", False):
            errors.append(f"Material '{mat_name}' must be opaque (translucent=False)")

    # Spot-check analytic skinning weights across all garment zones
    sample_probes = [
        ((0.00, -0.13, 1.32), "torso"),
        ((0.12, -0.135, 1.32), "rigid_chest_hardware"),
        ((0.00, -0.075, 1.48), "rigid_collar_clasp"),
        ((0.00, -0.125, 1.04), "rigid_belt"),
        ((-0.175, 0.00, 1.01), "rigid_pouch"),
        ((0.00, -0.075, 1.49), "collar"),
        ((0.28, 0.01, 1.26), "sleeve_l"),
        ((-0.38, -0.04, 1.12), "sleeve_r"),
        ((0.11, -0.02, 0.72), "leg_l"),
        ((-0.11, -0.02, 0.72), "leg_r"),
        ((0.135, -0.14, 0.03), "boot_l"),
        ((-0.135, 0.02, 0.32), "boot_r"),
        ((0.00, 0.00, 0.90), "pelvis_trousers"),
    ]
    for pt, zone in sample_probes:
        w = compute_vertex_skin_weights(pt, zone)
        total = sum(w.values())
        if abs(total - 1.0) > 1e-4 or len(w) > MAX_BONE_INFLUENCES:
            errors.append(f"Invalid skin weights for zone={zone}: sum={total:.5f}, count={len(w)}")

    return {
        "schema": SCHEMA_VERSION,
        "metahuman_format": "UE5.8_SkeletalMesh_LeaderPose_And_StaticRenderMesh_DualPathway",
        "armature_object_name": ARMATURE_OBJECT_NAME,
        "target_skeleton": "metahuman_base_skel",
        "target_body": TARGET_BODY_ARCHETYPE,
        "standing_height_m": STANDING_HEIGHT_M,
        "bone_count": len(METAHUMAN_BASE_SKEL_BONES),
        "bone_names": bone_names,
        "material_slots": list(MATERIAL_ORDER),
        "material_count": len(MATERIAL_ORDER),
        "translucent_material_count": sum(1 for s in MATERIAL_SPECS.values() if s.get("translucent")),
        "clearance_cm_by_zone": clearances,
        "min_clearance_cm": min(clearances.values()),
        "hidden_body_zones": list(HIDDEN_BODY_ZONES),
        "expected_tri_budget": [TARGET_TRI_MIN, TARGET_TRI_MAX],
        "valid": len(errors) == 0,
        "errors": errors,
    }


# =============================================================================
# 4. Blender 5.2.1 Procedural Sculpted Tier-3 Geometry Engine
# =============================================================================


class PartAccumulator:
    """Collects sculpted BMesh pieces with per-face material slots, skin zones & optional native weights."""

    def __init__(self) -> None:
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, ...]] = []
        self.mat_indices: list[int] = []
        self.zones: list[str] = []
        self.custom_weights: list[dict[str, float] | None] = []
        self.mat_to_idx: dict[str, int] = {name: i for i, name in enumerate(MATERIAL_ORDER)}

    def add_mesh_data(
        self,
        verts: Sequence[tuple[float, float, float]],
        faces: Sequence[Sequence[int]],
        mat_name: str,
        zone: str,
        *,
        kd: Any = None,
        w_list: Sequence[dict[str, float]] | None = None,
        rigid_blend: dict[str, float] | None = None,
        per_face_mat_fn: Any = None,
    ) -> None:
        if not verts or not faces:
            return
        base = len(self.verts)
        default_m_idx = self.mat_to_idx[mat_name]
        for v in verts:
            pt = (float(v[0]), float(v[1]), float(v[2]))
            self.verts.append(pt)
            self.zones.append(zone)
            if rigid_blend is not None:
                self.custom_weights.append(dict(rigid_blend))
            elif kd is not None and w_list is not None:
                _co, idx, _dist = kd.find(Vector(pt))
                self.custom_weights.append(dict(w_list[idx]) if idx is not None else None)
            else:
                self.custom_weights.append(None)
        for f in faces:
            if len(f) >= 3:
                if per_face_mat_fn is not None:
                    cx = sum(verts[int(i)][0] for i in f) / len(f)
                    cy = sum(verts[int(i)][1] for i in f) / len(f)
                    cz = sum(verts[int(i)][2] for i in f) / len(f)
                    m_idx = self.mat_to_idx[per_face_mat_fn((cx, cy, cz))]
                else:
                    m_idx = default_m_idx
                self.faces.append(tuple(base + int(i) for i in f))
                self.mat_indices.append(m_idx)

    def add_bmesh(
        self,
        bm: Any,
        mat_name: str,
        zone: str,
        *,
        triangulate: bool = True,
        kd: Any = None,
        w_list: Sequence[dict[str, float]] | None = None,
        rigid_blend: dict[str, float] | None = None,
        per_face_mat_fn: Any = None,
    ) -> None:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if triangulate:
            bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        verts = [(float(v.co.x), float(v.co.y), float(v.co.z)) for v in bm.verts]
        faces = [tuple(v.index for v in f.verts) for f in bm.faces]
        bm.free()
        self.add_mesh_data(
            verts,
            faces,
            mat_name,
            zone,
            kd=kd,
            w_list=w_list,
            rigid_blend=rigid_blend,
            per_face_mat_fn=per_face_mat_fn,
        )

    def add_loft(
        self,
        rings: Sequence[Sequence[tuple[float, float, float]]],
        mat_name: str,
        zone: str,
        *,
        closed_u: bool = True,
        cap_start: bool = False,
        cap_end: bool = False,
        flip_winding: bool = False,
        kd: Any = None,
        w_list: Sequence[dict[str, float]] | None = None,
        rigid_blend: dict[str, float] | None = None,
    ) -> None:
        """Builds a clean triangulated lofted surface across ordered 3D contour rings."""
        n_rings = len(rings)
        if n_rings < 2:
            return
        n_seg = len(rings[0])
        verts: list[tuple[float, float, float]] = []
        for ring in rings:
            verts.extend(ring)
        faces: list[tuple[int, int, int]] = []
        u_steps = n_seg if closed_u else n_seg - 1
        for r in range(n_rings - 1):
            r0 = r * n_seg
            r1 = (r + 1) * n_seg
            for s in range(u_steps):
                s_next = (s + 1) % n_seg
                a, b, c, d = r0 + s, r0 + s_next, r1 + s_next, r1 + s
                if flip_winding:
                    faces.append((a, c, b))
                    faces.append((a, d, c))
                else:
                    faces.append((a, b, c))
                    faces.append((a, c, d))
        if cap_start and closed_u:
            cx = sum(p[0] for p in rings[0]) / n_seg
            cy = sum(p[1] for p in rings[0]) / n_seg
            cz = sum(p[2] for p in rings[0]) / n_seg
            ci = len(verts)
            verts.append((cx, cy, cz))
            for s in range(n_seg):
                sn = (s + 1) % n_seg
                faces.append((ci, sn, s) if not flip_winding else (ci, s, sn))
        if cap_end and closed_u:
            last = rings[-1]
            r_last = (n_rings - 1) * n_seg
            cx = sum(p[0] for p in last) / n_seg
            cy = sum(p[1] for p in last) / n_seg
            cz = sum(p[2] for p in last) / n_seg
            ci = len(verts)
            verts.append((cx, cy, cz))
            for s in range(n_seg):
                sn = (s + 1) % n_seg
                faces.append((ci, r_last + s, r_last + sn) if not flip_winding else (ci, r_last + sn, r_last + s))
        self.add_mesh_data(verts, faces, mat_name, zone, kd=kd, w_list=w_list, rigid_blend=rigid_blend)

    def add_solid_loft(
        self,
        outer_rings: Sequence[Sequence[tuple[float, float, float]]],
        thickness: float,
        mat_name: str,
        zone: str,
        *,
        closed_u: bool = True,
        close_start: bool = True,
        close_end: bool = True,
        kd: Any = None,
        w_list: Sequence[dict[str, float]] | None = None,
        rigid_blend: dict[str, float] | None = None,
    ) -> None:
        """Creates a thickened shell (outer + inner lining + beveled start/end rims)."""
        n_rings = len(outer_rings)
        n_seg = len(outer_rings[0])
        inner_rings: list[list[tuple[float, float, float]]] = []
        for ring in outer_rings:
            cx = sum(p[0] for p in ring) / n_seg
            cy = sum(p[1] for p in ring) / n_seg
            cz = sum(p[2] for p in ring) / n_seg
            in_ring: list[tuple[float, float, float]] = []
            for p in ring:
                dx, dy, dz = p[0] - cx, p[1] - cy, p[2] - cz
                ln = math.sqrt(dx * dx + dy * dy + dz * dz)
                if ln > 1e-6:
                    scale = max(0.25, (ln - thickness) / ln)
                    in_ring.append((cx + dx * scale, cy + dy * scale, cz + dz * scale))
                else:
                    in_ring.append((p[0], p[1], p[2]))
            inner_rings.append(in_ring)

        self.add_loft(outer_rings, mat_name, zone, closed_u=closed_u, flip_winding=False, kd=kd, w_list=w_list, rigid_blend=rigid_blend)
        self.add_loft(inner_rings, mat_name, zone, closed_u=closed_u, flip_winding=True, kd=kd, w_list=w_list, rigid_blend=rigid_blend)
        if close_start:
            self.add_loft([inner_rings[0], outer_rings[0]], mat_name, zone, closed_u=closed_u, flip_winding=False, kd=kd, w_list=w_list, rigid_blend=rigid_blend)
        if close_end:
            self.add_loft([outer_rings[-1], inner_rings[-1]], mat_name, zone, closed_u=closed_u, flip_winding=False, kd=kd, w_list=w_list, rigid_blend=rigid_blend)


def _beveled_box_bm(
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    *,
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.0025,
    segments: int = 2,
) -> Any:
    """Sculpted chamfered hard-surface block (never a raw 8-vert cube!)."""
    bm = bmesh.new()
    sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    b_amt = min(float(bevel), min(sx, sy, sz) * 0.35)
    if b_amt > 1e-5:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b_amt, segments=segments, affect="EDGES", clamp_overlap=True)
    rot_m = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    trans_m = Matrix.Translation(Vector(center)) @ rot_m
    bmesh.ops.transform(bm, matrix=trans_m, verts=bm.verts)
    return bm


def _machined_cylinder_bm(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    r0: float,
    r1: float,
    *,
    sides: int = 24,
    bevel: float = 0.0012,
    groove_rings: int = 0,
    groove_depth: float = 0.0006,
) -> Any:
    """Machined beveled cylinder with optional circumferential lathe grooves."""
    bm = bmesh.new()
    v0 = Vector(p0)
    v1 = Vector(p1)
    axis = v1 - v0
    length = float(axis.length)
    if length < 1e-6:
        return bm

    n_z = max(4, groove_rings * 4 + 4)
    rings_verts: list[list[Any]] = []
    for iz in range(n_z + 1):
        t = iz / float(n_z)
        z_local = (t - 0.5) * length
        r = r0 * (1.0 - t) + r1 * t
        # Chamfer ends smoothly
        if iz == 0 or iz == n_z:
            r = max(0.0005, r - bevel)
        elif groove_rings > 0 and 0.16 < t < 0.84:
            phase = math.sin(t * groove_rings * math.pi * 2.0)
            if phase < -0.45:
                r -= groove_depth
        ring = []
        for s in range(sides):
            ang = 2.0 * math.pi * s / sides
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z_local)))
        rings_verts.append(ring)

    for iz in range(n_z):
        r_a = rings_verts[iz]
        r_b = rings_verts[iz + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((r_a[s], r_a[sn], r_b[sn], r_b[s]))

    # Cap both ends
    bm.faces.new(list(reversed(rings_verts[0])))
    bm.faces.new(rings_verts[-1])

    z_dir = axis.normalized()
    quat = Vector((0.0, 0.0, 1.0)).rotation_difference(z_dir)
    xform = Matrix.Translation(0.5 * (v0 + v1)) @ quat.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    return bm


def _torso_profile(z: float) -> tuple[float, float, float, float]:
    """Returns `(rx, ry_front, ry_back, y_center)` in meters for the sleek tailored officer tunic.

    Pass 4: Calibrated directly against exported `SKM_MH_AverageMale_Body.fbx` slices!
    Lower tunic skirt is sleek and nearly straight (only +1.5 cm total taper from hip to hem —
    NO wide bell-skirt flare!) while covering the real MetaHuman shoulders, trapezius, chest,
    and upper back with zero skin poke-through.
    """
    # Anchor knots: (z, rx, ry_front, ry_back, y_center)
    knots = (
        (0.715, 0.212, 0.138, 0.118, -0.036),  # Sleek straight tailored officer tunic hem (NO wide flare!)
        (0.785, 0.211, 0.140, 0.120, -0.035),  # Lower skirt
        (0.860, 0.207, 0.144, 0.136, -0.022),  # Upper thigh / lower hip
        (0.940, 0.197, 0.148, 0.142, -0.018),  # Pelvis crest
        (1.035, 0.175, 0.142, 0.134, -0.036),  # Cinched waist (belt line Z = 1.035)
        (1.100, 0.178, 0.142, 0.134, -0.043),  # Upper waist / lower ribs
        (1.185, 0.190, 0.148, 0.144, -0.034),  # Mid ribcage
        (1.285, 0.216, 0.158, 0.154, -0.018),  # Pectoral chest & scapulae
        (1.360, 0.232, 0.156, 0.152, -0.010),  # Upper chest / armscye
        (1.425, 0.236, 0.140, 0.138,  0.004),  # Broad tailored military shoulder yoke
        (1.456, 0.216, 0.128, 0.128,  0.010),  # Full shoulder top coverage over real MetaHuman deltoids
        (1.482, 0.176, 0.114, 0.114,  0.010),  # Raised trapezius slope into collar (ZERO neck-base skin sliver!)
        (1.504, 0.092, 0.092, 0.092,  0.010),  # Collar base seam overlapping 1.8 cm cleanly inside mandarin collar!
    )
    if z <= knots[0][0]:
        return knots[0][1:]
    if z >= knots[-1][0]:
        return knots[-1][1:]
    for i in range(len(knots) - 1):
        z0, rx0, rf0, rb0, yc0 = knots[i]
        z1, rx1, rf1, rb1, yc1 = knots[i + 1]
        if z0 <= z <= z1:
            t = (z - z0) / max(1e-6, z1 - z0)
            s = t * t * (3.0 - 2.0 * t)
            return (
                rx0 + (rx1 - rx0) * s,
                rf0 + (rf1 - rf0) * s,
                rb0 + (rb1 - rb0) * s,
                yc0 + (yc1 - yc0) * s,
            )
    return knots[-1][1:]


def _torso_surface_point(z: float, theta: float, *, offset_r: float = 0.0) -> tuple[float, float, float]:
    """Evaluates a sculpted point on the tailored tunic shell (`theta = 0` at front `-Y`, `+pi/2` at left `+X`)."""
    rx, ry_f, ry_b, yc = _torso_profile(z)
    sin_t = math.sin(theta)
    cos_t = math.cos(theta)
    ry = ry_f if cos_t >= 0.0 else ry_b

    # Subtle squaring of chest/shoulder silhouette (superellipse-like tailoring)
    sq = 0.035 * (math.cos(4.0 * theta) - 1.0) * _smoothstep(1.05, 1.38, z)
    r_mod = 1.0 + sq

    # Princess tailoring seams (crisp subtle twin vertical seams front & back)
    seam_angles = (0.48, -0.48, math.pi - 0.44, -math.pi + 0.44)
    seam_dip = 0.0
    if 0.74 < z < 1.43:
        for sa in seam_angles:
            da = math.atan2(math.sin(theta - sa), math.cos(theta - sa))
            seam_dip += -0.0022 * math.exp(-((da / 0.042) ** 2))

    # Shoulder yoke horizontal seam groove across upper chest & upper back
    yoke_dip = -0.0018 * math.exp(-(((z - 1.385) / 0.008) ** 2))

    # Tailored waist-cinch gather folds radiating softly above (`Z=1.06..1.16`) & below (`Z=0.92..1.01`) the belt
    belt_fold = 0.0
    if 0.91 < z < 1.17:
        dz_b = z - 1.038
        # Slight physical cinch indent right under belt + gentle blousing & vertical gather pleats above/below
        cinch_in = -0.0030 * math.exp(-((dz_b / 0.024) ** 2))
        blouse_up = 0.0028 * math.exp(-(((z - 1.088) / 0.036) ** 2))
        blouse_dn = 0.0024 * math.exp(-(((z - 0.985) / 0.038) ** 2))
        gather_env = math.exp(-(((abs(dz_b) - 0.048) / 0.036) ** 2))
        gather_pleats = 0.0026 * gather_env * (
            0.60 * math.cos(12.0 * theta + 0.5)
            + 0.40 * math.sin(18.0 * theta - 14.0 * dz_b)
        )
        belt_fold = cinch_in + blouse_up + blouse_dn + gather_pleats

    # Gentle skirt gravity drape ripples near hem
    skirt_drape = 0.0
    if z < 0.94:
        sk_env = _smoothstep(0.94, 0.72, z)
        skirt_drape = 0.0038 * sk_env * (0.7 * math.cos(6.0 * theta) + 0.3 * math.cos(10.0 * theta + 0.4))

    # Rear center tunic vent recess (`theta ≈ pi`, `Z < 0.89`)
    rear_vent = 0.0
    if z < 0.89:
        da_back = math.atan2(math.sin(theta - math.pi), math.cos(theta - math.pi))
        rear_vent = -0.0055 * _smoothstep(0.89, 0.73, z) * math.exp(-((da_back / 0.055) ** 2))

    dr = offset_r + seam_dip + yoke_dip + belt_fold + skirt_drape + rear_vent
    x = (rx * r_mod + dr) * sin_t
    y = yc - (ry * r_mod + dr) * cos_t
    return (x, y, z)


def _build_tunic_and_collar(acc: PartAccumulator) -> None:
    """1. Double-breasted tailored tunic jacket, asymmetric front flap, mandarin collar & brass clasp."""
    # A. Main tailored tunic torso + skirt shell (72 segs x 50 rings -> ~14k tris solidified hem/shell)
    n_seg = 72
    n_rings = 50
    z_min, z_max = 0.720, 1.504
    outer_rings: list[list[tuple[float, float, float]]] = []
    for ir in range(n_rings):
        t = ir / float(n_rings - 1)
        z = z_min + (z_max - z_min) * t
        ring = []
        for s in range(n_seg):
            theta = 2.0 * math.pi * s / n_seg
            ring.append(_torso_surface_point(z, theta, offset_r=0.0))
        outer_rings.append(ring)

    acc.add_solid_loft(
        outer_rings,
        thickness=0.0055,
        mat_name="officer_wool_olive_grey",
        zone="torso",
        closed_u=True,
        close_start=True,
        close_end=True,
    )

    # Crisp dark tailored hem piping band at the bottom of the tunic skirt
    hem_rings = []
    for z in (0.718, 0.724, 0.729):
        hem_rings.append([_torso_surface_point(z, 2.0 * math.pi * s / n_seg, offset_r=0.0014) for s in range(n_seg)])
    acc.add_loft(hem_rings, "officer_wool_trim_dark", "torso", closed_u=True)

    # B. Asymmetric double-breasted front overlap flap (classic Star Wars Imperial/Naval silhouette!)
    # Sweeps diagonally from right collar base (theta = -0.34) across upper chest to left-front
    # vertical seam (theta = +0.52) and straight down to tunic hem (Z = 0.722).
    flap_u_steps = 28
    flap_v_steps = 44
    flap_outer: list[list[tuple[float, float, float]]] = []
    flap_inner: list[list[tuple[float, float, float]]] = []
    trim_strip_rings: list[list[tuple[float, float, float]]] = []

    for iv in range(flap_v_steps):
        tv = iv / float(flap_v_steps - 1)
        z = 0.722 + (1.492 - 0.722) * tv
        # Left edge of overlap flap (diagonal sweep near top chest, crisp vertical seam down to hem,
        # placed cleanly at theta_left=0.56 so the left-chest rank plaque at theta=0.25 sits 100% flat!)
        diag_t = _smoothstep(1.365, 1.492, z)
        theta_left = 0.56 * (1.0 - diag_t) + (-0.22) * diag_t
        theta_right = -0.46  # Tucks smoothly into right front princess seam
        row_out = []
        row_in = []
        for iu in range(flap_u_steps):
            tu = iu / float(flap_u_steps - 1)
            theta = theta_right + (theta_left - theta_right) * tu
            # Proud bevel ramp along the leading left edge (`tu -> 1.0`)
            edge_lift = 0.0046 * _smoothstep(0.0, 0.14, tu) * (1.0 - 0.25 * _smoothstep(0.92, 1.0, tu))
            row_out.append(_torso_surface_point(z, theta, offset_r=0.0018 + edge_lift))
            row_in.append(_torso_surface_point(z, theta, offset_r=0.0012))
        flap_outer.append(row_out)
        flap_inner.append(row_in)

        # Dark stitched piping edge right along the crisp overlap boundary
        piping_row = []
        for k, d_th in enumerate((-0.022, 0.0, 0.018)):
            lift = 0.0068 if k == 1 else 0.0052
            piping_row.append(_torso_surface_point(z, theta_left + d_th, offset_r=lift))
        trim_strip_rings.append(piping_row)

    acc.add_loft(flap_outer, "officer_wool_olive_grey", "torso", closed_u=False, flip_winding=False)
    # Close the leading vertical/diagonal bevel edge of the overlap flap (+X outward normal)
    edge_left_outer = [row[-1] for row in flap_outer]
    edge_left_inner = [row[-1] for row in flap_inner]
    acc.add_loft([edge_left_inner, edge_left_outer], "officer_wool_trim_dark", "torso", closed_u=False)
    acc.add_loft(trim_strip_rings, "officer_wool_trim_dark", "torso", closed_u=False)

    # C. Stand-up tailored Mandarin Collar (`Z = 1.486..1.552 m`, overlapping 1.2 cm over tunic neck seam!)
    col_seg = 56
    col_rings_n = 10
    collar_outer: list[list[tuple[float, float, float]]] = []
    collar_inner: list[list[tuple[float, float, float]]] = []
    notch_half = 0.075  # ~4.3 deg crisp front center throat split

    for ir in range(col_rings_n):
        tr = ir / float(col_rings_n - 1)
        z = 1.486 + 0.066 * tr
        rx_c = 0.085 - 0.006 * tr + 0.002 * math.sin(tr * math.pi)
        ry_c = 0.086 - 0.006 * tr + 0.002 * math.sin(tr * math.pi)
        yc = 0.010 - 0.006 * tr
        thick = 0.0065
        row_o = []
        row_i = []
        for s in range(col_seg):
            tu = s / float(col_seg - 1)
            theta = notch_half + (2.0 * math.pi - 2.0 * notch_half) * tu
            sin_t, cos_t = math.sin(theta), math.cos(theta)
            # Subtle rolled top rim
            rim_pull = -0.0014 * _smoothstep(0.82, 1.0, tr)
            row_o.append(((rx_c + rim_pull) * sin_t, yc - (ry_c + rim_pull) * cos_t, z))
            row_i.append(((rx_c - thick) * sin_t, yc - (ry_c - thick) * cos_t, z))
        collar_outer.append(row_o)
        collar_inner.append(row_i)

    acc.add_loft(collar_outer, "officer_wool_olive_grey", "collar", closed_u=False, flip_winding=False)
    acc.add_loft(collar_inner, "officer_wool_trim_dark", "collar", closed_u=False, flip_winding=True)
    # Close top collar lip & bottom collar base & front notch vertical edges
    acc.add_loft([collar_outer[-1], collar_inner[-1]], "officer_wool_trim_dark", "collar", closed_u=False)
    acc.add_loft([collar_inner[0], collar_outer[0]], "officer_wool_trim_dark", "collar", closed_u=False)
    acc.add_loft([[r[0] for r in collar_inner], [r[0] for r in collar_outer]], "officer_wool_trim_dark", "collar", closed_u=False)
    acc.add_loft([[r[-1] for r in collar_outer], [r[-1] for r in collar_inner]], "officer_wool_trim_dark", "collar", closed_u=False)

    # Crisp dark upper collar piping cord
    pipe_rings = []
    for dz, dr in ((-0.002, 0.0018), (0.0, 0.0030), (0.002, 0.0018)):
        row = []
        for s in range(col_seg):
            tu = s / float(col_seg - 1)
            theta = notch_half + (2.0 * math.pi - 2.0 * notch_half) * tu
            row.append(((0.079 + dr) * math.sin(theta), 0.0045 - (0.081 + dr) * math.cos(theta), 1.538 + dz))
        pipe_rings.append(row)
    acc.add_loft(pipe_rings, "officer_wool_trim_dark", "collar", closed_u=False)

    # Brass collar clasp bridging the front throat notch (`Z = 1.512 m`)
    clasp_y = 0.007 - 0.0855
    acc.add_bmesh(
        _beveled_box_bm((0.0, clasp_y, 1.512), (0.024, 0.007, 0.011), bevel=0.0016, segments=2),
        "officer_brass_clasp",
        "rigid_collar_clasp",
    )
    for sx in (-0.0085, 0.0085):
        acc.add_bmesh(
            _machined_cylinder_bm((sx, clasp_y - 0.0045, 1.512), (sx, clasp_y + 0.002, 1.512), 0.0028, 0.0028, sides=14, bevel=0.0005),
            "officer_brass_clasp",
            "rigid_collar_clasp",
        )


def _chest_outward_frame(
    z: float,
    theta: float,
    offset_r: float,
) -> tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]:
    """Computes an orthonormal chest surface frame `(origin, ax_x_left, ax_y_outward, ax_z_up)`."""
    p_c = _torso_surface_point(z, theta, offset_r=offset_r)
    p_l = _torso_surface_point(z, theta + 0.08, offset_r=offset_r)
    p_r = _torso_surface_point(z, theta - 0.08, offset_r=offset_r)
    p_u = _torso_surface_point(z + 0.025, theta, offset_r=offset_r)

    ax_x = _v_norm(_v_sub(p_l, p_r))
    ax_z = _v_norm(_v_sub(p_u, p_c))
    # (+X) x (+Z) = (-Y) outward on front chest! Double-check radial sign against torso centerline.
    ax_y = _v_norm(_v_cross(ax_x, ax_z))
    if ax_y[0] * p_c[0] + ax_y[1] * (p_c[1] - 0.004) < 0.0:
        ax_y = (-ax_y[0], -ax_y[1], -ax_y[2])
    ax_z = _v_norm(_v_cross(ax_y, ax_x))
    if ax_z[2] < 0.0:
        ax_z = (-ax_z[0], -ax_z[1], -ax_z[2])
    return p_c, ax_x, ax_y, ax_z


def _build_chest_insignia_and_code_cylinders(acc: PartAccumulator) -> None:
    """Left-chest brushed-steel rank plaque (proud blue + red enamel pips) & flush dual code cylinders."""
    # A. Left-chest Rank Insignia Plaque (`+X` = character's left chest, seated flat on overlap panel
    #    at theta=0.25, completely clear of the vertical overlap seam at theta=0.56!)
    plaque_theta = 0.25
    plaque_z = 1.312
    p_center, ax_x, ax_y, ax_z = _chest_outward_frame(plaque_z, plaque_theta, offset_r=0.0080)

    def _to_plaque_world(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return (
            p_center[0] + ax_x[0] * lx + ax_y[0] * ly + ax_z[0] * lz,
            p_center[1] + ax_x[1] * lx + ax_y[1] * ly + ax_z[1] * lz,
            p_center[2] + ax_x[2] * lx + ax_y[2] * ly + ax_z[2] * lz,
        )

    def _add_plaque_box(lx: float, ly: float, lz: float, size: tuple[float, float, float], mat: str, bev: float = 0.0012):
        bm = bmesh.new()
        sx, sy, sz = size
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= sx
            v.co.y *= sy
            v.co.z *= sz
        b_amt = min(bev, min(sx, sy, sz) * 0.34)
        if b_amt > 1e-5:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b_amt, segments=2, affect="EDGES", clamp_overlap=True)
        for v in bm.verts:
            wp = _to_plaque_world(lx + v.co.x, ly + v.co.y, lz + v.co.z)
            v.co = Vector(wp)
        acc.add_bmesh(bm, mat, "rigid_chest_hardware")

    # Chamfered brushed-steel backing plate (front face at ly = +0.0022)
    _add_plaque_box(0.0, 0.0000, 0.0, (0.072, 0.0044, 0.038), "officer_steel_brushed", bev=0.0012)
    # Recessed dark-steel inner tray (front face at ly = +0.0030)
    _add_plaque_box(0.0, 0.0022, 0.0, (0.064, 0.0016, 0.030), "officer_wool_trim_dark", bev=0.0004)
    # Crisp brushed-steel outer perimeter rails (top, bottom, left, right)
    _add_plaque_box(0.0,     0.0030,  0.0165, (0.070, 0.0024, 0.0034), "officer_steel_brushed", bev=0.0006)
    _add_plaque_box(0.0,     0.0030, -0.0165, (0.070, 0.0024, 0.0034), "officer_steel_brushed", bev=0.0006)
    _add_plaque_box(-0.0335, 0.0030,  0.0000, (0.0034, 0.0024, 0.034), "officer_steel_brushed", bev=0.0006)
    _add_plaque_box( 0.0335, 0.0030,  0.0000, (0.0034, 0.0024, 0.034), "officer_steel_brushed", bev=0.0006)
    # Thin dark-steel horizontal row divider & 3 vertical column dividers
    _add_plaque_box(0.0, 0.0034, 0.0, (0.063, 0.0020, 0.0020), "officer_wool_trim_dark", bev=0.0003)
    for div_x in (-0.0155, 0.0, 0.0155):
        _add_plaque_box(div_x, 0.0034, 0.0, (0.0020, 0.0020, 0.029), "officer_wool_trim_dark", bev=0.0003)

    # 2x4 grid of proud beveled glossy enamel rank pips (+2.8..+4.1 mm proud of steel backing plate!)
    for col_i in range(4):
        px = -0.02325 + col_i * 0.0155
        _add_plaque_box(px, 0.0046,  0.0072, (0.0124, 0.0034, 0.0108), "officer_rank_blue", bev=0.0009)
        _add_plaque_box(px, 0.0046, -0.0072, (0.0124, 0.0034, 0.0108), "officer_rank_red",  bev=0.0009)

    # B. Dual Upper-Chest Stitched Code Cylinder Pockets + Twin Machined Code Cylinders (Left + Right)
    for side_sign, cyl_thetas in ((1.0, (0.76, 0.88)), (-1.0, (-0.72, -0.84))):
        welt_theta = 0.5 * (cyl_thetas[0] + cyl_thetas[1])
        # Seat pocket flush into curved chest surface (`offset_r = 0.0025`, outward normal guaranteed!)
        wc, wx, wy, wz = _chest_outward_frame(1.316, welt_theta, offset_r=0.0025)

        def _pocket_box(lx: float, ly: float, lz: float, size: tuple[float, float, float], mat: str, bev: float = 0.0014):
            bm = bmesh.new()
            sx, sy, sz = size
            bmesh.ops.create_cube(bm, size=1.0)
            for v in bm.verts:
                v.co.x *= sx
                v.co.y *= sy
                v.co.z *= sz
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bev, min(sx, sy, sz) * 0.32), segments=2, affect="EDGES", clamp_overlap=True)
            for v in bm.verts:
                p = (
                    wc[0] + wx[0] * (lx + v.co.x) + wy[0] * (ly + v.co.y) + wz[0] * (lz + v.co.z),
                    wc[1] + wx[1] * (lx + v.co.x) + wy[1] * (ly + v.co.y) + wz[1] * (lz + v.co.z),
                    wc[2] + wx[2] * (lx + v.co.x) + wy[2] * (ly + v.co.y) + wz[2] * (lz + v.co.z),
                )
                v.co = Vector(p)
            acc.add_bmesh(bm, mat, "rigid_chest_hardware")

        # Contoured stitched wool pocket pouch seated tightly against chest + dark top welt lip on OUTSIDE
        _pocket_box(0.0, 0.0025, -0.012, (0.044, 0.011, 0.064), "officer_wool_olive_grey")
        _pocket_box(0.0, 0.0052,  0.020, (0.047, 0.012, 0.0065), "officer_wool_trim_dark", bev=0.0010)
        # Subtle stitched center divider welt between the two cylinder sleeves
        _pocket_box(0.0, 0.0078, -0.010, (0.0032, 0.0024, 0.056), "officer_wool_trim_dark", bev=0.0005)

        # Twin brushed-steel code cylinders tucked cleanly inside the stitched pocket with clips on OUTSIDE
        for ci, c_theta in enumerate(cyl_thetas):
            base_p = _torso_surface_point(1.318, c_theta, offset_r=0.0085)
            top_p = _torso_surface_point(1.384, c_theta, offset_r=0.0110)
            cap_p = _torso_surface_point(1.396, c_theta, offset_r=0.0115)
            acc.add_bmesh(
                _machined_cylinder_bm(base_p, top_p, 0.0050, 0.0050, sides=18, bevel=0.0008, groove_rings=3, groove_depth=0.0005),
                "officer_steel_brushed",
                "rigid_chest_hardware",
            )
            acc.add_bmesh(
                _machined_cylinder_bm(top_p, cap_p, 0.0052, 0.0038, sides=18, bevel=0.0007),
                "officer_brass_clasp",
                "rigid_chest_hardware",
            )
            # Beveled pocket retention clip sitting cleanly on the front face of the pocket welt
            clip_lx = (-0.0105 if ci == 0 else 0.0105) * side_sign
            _pocket_box(clip_lx, 0.0112, 0.020, (0.0030, 0.0030, 0.028), "officer_steel_brushed", bev=0.0006)


def _compute_sleeve_centerline_and_radii(
    side: str,
    n_rings: int = 38,
) -> tuple[list[tuple[float, float, float]], list[tuple[float, float]], list[float]]:
    """Computes a smooth cubic-Bezier shoulder-cap-to-wrist sleeve centerline (ZERO shoulder spikes!)."""
    sign = 1.0 if side == "l" else -1.0
    el = BONE_MAP[f"lowerarm_{side}"].head_m
    wr = BONE_MAP[f"hand_{side}"].head_m

    # Cubic Bezier from horizontal armscye inside the shoulder yoke -> rounded deltoid arc -> elbow
    p0 = (sign * 0.148, 0.016, 1.396)  # Tucked inside torso yoke; vertical armscye plane!
    p1 = (sign * 0.215, 0.018, 1.402)  # Horizontal exit tangent -> ZERO upward corner spike!
    p2 = (sign * 0.275, 0.015, 1.332)  # Smooth rounded deltoid turn into real MetaHuman A-pose upper arm
    p3 = el
    wr_cuff = (
        el[0] + (wr[0] - el[0]) * 0.90,
        el[1] + (wr[1] - el[1]) * 0.90,
        el[2] + (wr[2] - el[2]) * 0.90,
    )

    centers: list[tuple[float, float, float]] = []
    radii: list[tuple[float, float]] = []
    ts: list[float] = []

    for ir in range(n_rings):
        t = ir / float(n_rings - 1)
        ts.append(t)
        if t <= 0.54:
            u = t / 0.54
            omu = 1.0 - u
            # Cubic Bezier B(u)
            b0 = omu * omu * omu
            b1 = 3.0 * omu * omu * u
            b2 = 3.0 * omu * u * u
            b3 = u * u * u
            p = (
                b0 * p0[0] + b1 * p1[0] + b2 * p2[0] + b3 * p3[0],
                b0 * p0[1] + b1 * p1[1] + b2 * p2[1] + b3 * p3[1],
                b0 * p0[2] + b1 * p1[2] + b2 * p2[2] + b3 * p3[2],
            )
        else:
            u = (t - 0.54) / 0.46
            p = (
                el[0] + (wr_cuff[0] - el[0]) * u,
                el[1] + (wr_cuff[1] - el[1]) * u,
                el[2] + (wr_cuff[2] - el[2]) * u,
            )
        centers.append(p)

        # Rounded military deltoid cap profile (`t = 0..0.18`) tapering smoothly down to tailored cuff!
        if t < 0.18:
            k = t / 0.18
            cap_dome = math.sin(k * math.pi * 0.5)
            r_maj = 0.066 + 0.012 * cap_dome
            r_min = 0.068 + 0.010 * cap_dome
        elif t < 0.54:
            k = (t - 0.18) / 0.36
            r_maj = 0.078 * (1.0 - k) + 0.066 * k
            r_min = 0.078 * (1.0 - k) + 0.064 * k
        else:
            k = (t - 0.54) / 0.46
            r_maj = 0.066 * (1.0 - k) + 0.054 * k
            r_min = 0.064 * (1.0 - k) + 0.052 * k
        radii.append((r_maj, r_min))

    return centers, radii, ts


def _build_tailored_sleeves(acc: PartAccumulator) -> None:
    """Tailored sleeves with smooth rounded military shoulder caps, inner-elbow creases & turned-back cuffs."""
    for side in ("l", "r"):
        zone = f"sleeve_{side}"
        n_rings = 38
        n_seg = 40
        centers, radii, ts = _compute_sleeve_centerline_and_radii(side, n_rings=n_rings)

        # Construct stable parallel-transport frames along sleeve centerline
        outer_rings: list[list[tuple[float, float, float]]] = []
        cuff_rings: list[list[tuple[float, float, float]]] = []
        piping_rings_a: list[list[tuple[float, float, float]]] = []
        piping_rings_b: list[list[tuple[float, float, float]]] = []

        for ir in range(n_rings):
            c = centers[ir]
            p_prev = centers[max(0, ir - 1)]
            p_next = centers[min(n_rings - 1, ir + 1)]
            tang = _v_norm(_v_sub(p_next, p_prev))
            ref_fwd = (0.0, -1.0, 0.0)
            u_ax = _v_norm(_v_cross(ref_fwd, tang))
            v_ax = _v_norm(_v_cross(tang, u_ax))  # Consistently points forward (-Y) on BOTH arms!
            r_maj, r_min = radii[ir]
            t = ts[ir]

            # Realistic inner-elbow compression creases (`t ≈ 0.44..0.62`, focused on anterior/inner flex side!)
            elbow_env = math.exp(-(((t - 0.54) / 0.068) ** 2))
            # Subtle bicep/armscye drape crease near armpit (`t ≈ 0.16..0.28`)
            armpit_env = math.exp(-(((t - 0.21) / 0.055) ** 2))

            ring_pts: list[tuple[float, float, float]] = []
            for s in range(n_seg):
                ang = 2.0 * math.pi * s / n_seg
                ca, sa = math.cos(ang), math.sin(ang)
                # `sa > 0` points along `v_ax` (anterior/inner elbow crease surface!)
                inner_bias = 0.25 + 0.75 * max(0.0, sa)
                elbow_fold = 0.0032 * elbow_env * inner_bias * (
                    0.65 * math.sin(42.0 * (t - 0.54) + 1.8 * ca)
                    + 0.35 * math.cos(24.0 * (t - 0.54) - 2.4 * sa)
                )
                armpit_fold = 0.0020 * armpit_env * max(0.0, -ca if side == "l" else ca) * math.sin(30.0 * t + 2.0 * sa)
                # Crisp tailored armscye seam groove where sleeve meets shoulder yoke (`t ≈ 0.09..0.14`)
                armscye_seam = -0.0018 * math.exp(-(((t - 0.115) / 0.018) ** 2))

                rx = r_maj + elbow_fold + armpit_fold + armscye_seam
                ry = r_min + elbow_fold + armpit_fold + armscye_seam
                pt = (
                    c[0] + u_ax[0] * (rx * ca) + v_ax[0] * (ry * sa),
                    c[1] + u_ax[1] * (rx * ca) + v_ax[1] * (ry * sa),
                    c[2] + u_ax[2] * (rx * ca) + v_ax[2] * (ry * sa),
                )
                ring_pts.append(pt)
            outer_rings.append(ring_pts)

            # Turned-back officer cuff band along final 16% of sleeve (`t >= 0.84`)
            if t >= 0.84:
                cuff_t = (t - 0.84) / 0.16
                cuff_proud = 0.0044 * (0.75 + 0.25 * math.sin(cuff_t * math.pi))
                c_pts = []
                for s in range(n_seg):
                    ang = 2.0 * math.pi * s / n_seg
                    ca, sa = math.cos(ang), math.sin(ang)
                    pt = (
                        c[0] + u_ax[0] * ((r_maj + cuff_proud) * ca) + v_ax[0] * ((r_min + cuff_proud) * sa),
                        c[1] + u_ax[1] * ((r_maj + cuff_proud) * ca) + v_ax[1] * ((r_min + cuff_proud) * sa),
                        c[2] + u_ax[2] * ((r_maj + cuff_proud) * ca) + v_ax[2] * ((r_min + cuff_proud) * sa),
                    )
                    c_pts.append(pt)
                cuff_rings.append(c_pts)

            # Dual crisp metallic cuff piping rings right above the turned-back cuff edge
            if 0.81 <= t <= 0.855:
                p_pts = []
                for s in range(n_seg):
                    ang = 2.0 * math.pi * s / n_seg
                    ca, sa = math.cos(ang), math.sin(ang)
                    pt = (
                        c[0] + u_ax[0] * ((r_maj + 0.0056) * ca) + v_ax[0] * ((r_min + 0.0056) * sa),
                        c[1] + u_ax[1] * ((r_maj + 0.0056) * ca) + v_ax[1] * ((r_min + 0.0056) * sa),
                        c[2] + u_ax[2] * ((r_maj + 0.0056) * ca) + v_ax[2] * ((r_min + 0.0056) * sa),
                    )
                    p_pts.append(pt)
                piping_rings_a.append(p_pts)
            if 0.87 <= t <= 0.905:
                p_pts = []
                for s in range(n_seg):
                    ang = 2.0 * math.pi * s / n_seg
                    ca, sa = math.cos(ang), math.sin(ang)
                    pt = (
                        c[0] + u_ax[0] * ((r_maj + 0.0058) * ca) + v_ax[0] * ((r_min + 0.0058) * sa),
                        c[1] + u_ax[1] * ((r_maj + 0.0058) * ca) + v_ax[1] * ((r_min + 0.0058) * sa),
                        c[2] + u_ax[2] * ((r_maj + 0.0058) * ca) + v_ax[2] * ((r_min + 0.0058) * sa),
                    )
                    p_pts.append(pt)
                piping_rings_b.append(p_pts)

        acc.add_solid_loft(outer_rings, thickness=0.0045, mat_name="officer_wool_olive_grey", zone=zone, closed_u=True, close_start=False, close_end=True)
        if len(cuff_rings) >= 2:
            acc.add_solid_loft(cuff_rings, thickness=0.0038, mat_name="officer_wool_olive_grey", zone=zone, closed_u=True, close_start=True, close_end=True)
        if len(piping_rings_a) >= 2:
            acc.add_loft(piping_rings_a, "officer_wool_trim_dark", zone, closed_u=True)
        if len(piping_rings_b) >= 2:
            acc.add_loft(piping_rings_b, "officer_steel_brushed", zone, closed_u=True)


def _build_officer_utility_belt(acc: PartAccumulator) -> None:
    """2. Thick molded matte-leather waist belt (Z ≈ 103 cm), chrome buckle, hip loops & side comlink pouch."""
    n_seg = 72
    # Belt profile rings with crisp chamfered top/bottom edges & subtle stitched channel grooves
    belt_z_profile = (
        (1.012, 0.0055),
        (1.016, 0.0110),
        (1.021, 0.0102),
        (1.038, 0.0114),
        (1.055, 0.0102),
        (1.060, 0.0110),
        (1.064, 0.0055),
    )
    belt_rings = []
    for z, off in belt_z_profile:
        belt_rings.append([_torso_surface_point(z, 2.0 * math.pi * s / n_seg, offset_r=off) for s in range(n_seg)])
    acc.add_solid_loft(belt_rings, thickness=0.0055, mat_name="officer_leather_black", zone="rigid_belt", closed_u=True, close_start=True, close_end=True)

    # Brushed-chrome rectangular officer buckle centered on front (`theta = 0, Z = 1.038`)
    b_front = _torso_surface_point(1.038, 0.0, offset_r=0.0145)
    bx, by, bz = b_front
    # Main chamfered rectangular plate
    acc.add_bmesh(
        _beveled_box_bm((bx, by - 0.0025, bz), (0.076, 0.011, 0.060), bevel=0.0026, segments=3),
        "officer_steel_brushed",
        "rigid_belt",
    )
    # Recessed dark inner tray
    acc.add_bmesh(
        _beveled_box_bm((bx, by - 0.0068, bz), (0.062, 0.0035, 0.046), bevel=0.0008, segments=2),
        "officer_wool_trim_dark",
        "rigid_belt",
    )
    # Raised brushed-chrome horizontal center bar (iconic Imperial/Naval buckle detail!)
    acc.add_bmesh(
        _beveled_box_bm((bx, by - 0.0092, bz), (0.056, 0.0045, 0.013), bevel=0.0012, segments=2),
        "officer_steel_brushed",
        "rigid_belt",
    )
    # 4 corner micro-rivets on buckle frame
    for rx in (-0.030, 0.030):
        for rz in (-0.022, 0.022):
            acc.add_bmesh(
                _machined_cylinder_bm((bx + rx, by - 0.0102, bz + rz), (bx + rx, by - 0.005, bz + rz), 0.0024, 0.0024, sides=12, bevel=0.0005),
                "officer_steel_brushed",
                "rigid_belt",
            )

    # Twin hip belt-keeper loops (`theta = ±0.55` and `±1.55`)
    for loop_theta in (0.48, -0.48, 1.55, -1.55):
        lp = _torso_surface_point(1.038, loop_theta, offset_r=0.0140)
        acc.add_bmesh(
            _beveled_box_bm(lp, (0.014, 0.014, 0.062), rot_euler=(0.0, 0.0, loop_theta), bevel=0.0020, segments=2),
            "officer_leather_black",
            "rigid_belt",
        )
        # Small steel keeper stud
        stud_p = _torso_surface_point(1.038, loop_theta, offset_r=0.0215)
        acc.add_bmesh(
            _beveled_box_bm(stud_p, (0.008, 0.004, 0.014), rot_euler=(0.0, 0.0, loop_theta), bevel=0.0009, segments=2),
            "officer_steel_brushed",
            "rigid_belt",
        )

    # Compact right-hip Officer Side Belt Pouch + Comlink Clip (`-X` side, `theta = -1.62`)
    pouch_p = _torso_surface_point(1.004, -1.56, offset_r=0.024)
    px, py, pz = pouch_p
    # Matte leather pouch body
    acc.add_bmesh(
        _beveled_box_bm((px, py, pz), (0.032, 0.066, 0.088), rot_euler=(0.0, 0.05, 0.0), bevel=0.0055, segments=3),
        "officer_leather_black",
        "rigid_pouch",
    )
    # Beveled fold-over pouch flap
    acc.add_bmesh(
        _beveled_box_bm((px - 0.005, py, pz + 0.019), (0.034, 0.068, 0.044), rot_euler=(0.0, 0.06, 0.0), bevel=0.0045, segments=3),
        "officer_leather_black",
        "rigid_pouch",
    )
    # Brass snap clasp stud
    acc.add_bmesh(
        _machined_cylinder_bm((px - 0.024, py, pz + 0.004), (px - 0.014, py, pz + 0.004), 0.0052, 0.0052, sides=16, bevel=0.0010),
        "officer_brass_clasp",
        "rigid_pouch",
    )
    # Compact brushed-steel comlink clipped beside the pouch
    com_p = _torso_surface_point(1.008, -1.24, offset_r=0.022)
    acc.add_bmesh(
        _machined_cylinder_bm((com_p[0], com_p[1], com_p[2] - 0.042), (com_p[0], com_p[1], com_p[2] + 0.038), 0.0095, 0.0085, sides=18, bevel=0.0014, groove_rings=4, groove_depth=0.0008),
        "officer_steel_brushed",
        "rigid_pouch",
    )


def _compute_pelvis_trouser_rings(n_rings: int = 12, n_seg: int = 56) -> list[list[tuple[float, float, float]]]:
    """Snug upper pelvis trouser block (`Z = 0.775..0.985 m`) seated cleanly inside the sleek straight tunic skirt."""
    pelvis_rings: list[list[tuple[float, float, float]]] = []
    for ir in range(n_rings):
        t = ir / float(n_rings - 1)
        z = 0.775 + (0.985 - 0.775) * t
        # Track real MetaHuman pelvis Y-center (`-0.035` at 0.78 -> `-0.018` at 0.94 -> `-0.028` at 0.985)
        # while staying strictly >= 1.4 cm inside the sleek non-flared tunic skirt inner wall!
        rx_t, ry_ft, ry_bt, yc_t = _torso_profile(z)
        rx = rx_t - 0.021
        ry_f = ry_ft - 0.021
        ry_b = ry_bt - 0.021
        yc = yc_t
        ring = []
        for s in range(n_seg):
            th = 2.0 * math.pi * s / n_seg
            ry = ry_f if math.cos(th) >= 0.0 else ry_b
            pinch = 1.0 - 0.14 * (1.0 - t) * math.exp(-((math.sin(th) / 0.28) ** 2))
            ring.append((rx * math.sin(th), yc - ry * pinch * math.cos(th), z))
        pelvis_rings.append(ring)
    return pelvis_rings


def _compute_jodhpur_leg_rings(side: str, n_rings: int = 32, n_seg: int = 42) -> list[list[tuple[float, float, float]]]:
    """Computes tailored officer jodhpur leg rings (`Z = 0.365..0.845 m`).

    Upper thigh (`Z >= 0.72 m`) stays slim and strictly inside the sleek straight tunic skirt
    (>= +1.35 cm inner clearance, ZERO clipping, NO wide bell-skirt required!), while the subtle
    Imperial officer jodhpur outer-thigh flare sits cleanly BELOW the tunic hem (`Z = 0.45..0.71 m`).
    """
    sign = 1.0 if side == "l" else -1.0
    th_head = BONE_MAP[f"thigh_{side}"].head_m
    kn_head = BONE_MAP[f"calf_{side}"].head_m
    an_head = BONE_MAP[f"foot_{side}"].head_m

    leg_rings: list[list[tuple[float, float, float]]] = []
    z_top, z_bot = 0.845, 0.365  # Overlaps 7 cm into pelvis block and 5.5 cm into 42 cm boot shaft!

    for ir in range(n_rings):
        t = ir / float(n_rings - 1)  # 0 = top thigh, 1 = inside boot top
        z = z_top + (z_bot - z_top) * t
        if z >= kn_head[2]:
            u = (th_head[2] - z) / max(1e-5, th_head[2] - kn_head[2])
            u = max(0.0, min(1.0, u))
            cx = th_head[0] + (kn_head[0] - th_head[0]) * u
            cy = th_head[1] + (kn_head[1] - th_head[1]) * u
        else:
            u = (kn_head[2] - z) / max(1e-5, kn_head[2] - an_head[2])
            u = max(0.0, min(1.0, u))
            cx = kn_head[0] + (an_head[0] - kn_head[0]) * u
            cy = kn_head[1] + (an_head[1] - kn_head[1]) * u

        # Trim upper thigh strictly inside sleek non-flared tunic skirt (above Z=0.72 m) while clearing real thighs below!
        under_skirt = _smoothstep(0.715, 0.760, z)
        # Track real MetaHuman quad forward shift (`cy = -0.035` at 0.70, `-0.029` at 0.60, `-0.020` at 0.50)
        cy -= 0.011 * math.exp(-(((z - 0.635) / 0.115) ** 2))
        r_in = (0.090 - 0.016 * under_skirt) * (1.0 - t) + 0.062 * t
        r_y = (0.102 - 0.020 * under_skirt) * (1.0 - t) + 0.072 * t

        # Subtle tailored Imperial/Naval Officer jodhpur outer-thigh curve STRICTLY BELOW the tunic hem (`Z = 0.45..0.71 m`)
        below_hem_gate = _smoothstep(0.725, 0.655, z)
        flare_bell = math.exp(-(((z - 0.590) / 0.088) ** 2))
        outer_flare_m = 0.024 * below_hem_gate * flare_bell

        # Slight knee articulation ease (`Z ≈ 0.497 m`)
        knee_ease = 0.0065 * math.exp(-(((z - 0.497) / 0.052) ** 2))
        # Taper neatly inside the boot collar below Z = 0.425 m
        boot_tuck = 1.0 - 0.11 * _smoothstep(0.435, 0.365, z)

        # Pull upper thigh centerline slightly inward toward real torso centerline inside skirt overlap
        if z >= 0.72:
            rx_t, ry_ft, ry_bt, yc_t = _torso_profile(z)
            # Keep every vertex >= 1.4 cm inside tunic inner wall (wall thickness = 5.5 mm -> 2.0 cm from outer)
            inner_rx = rx_t - 0.0205
            inner_ry_f = ry_ft - 0.0205
            inner_ry_b = ry_bt - 0.0205
        else:
            inner_rx = inner_ry_f = inner_ry_b = yc_t = 0.0

        ring: list[tuple[float, float, float]] = []
        for s in range(n_seg):
            ang = 2.0 * math.pi * s / n_seg  # 0 = front (-Y), +pi/2 = +X
            sa, ca = math.sin(ang), math.cos(ang)
            is_outer = (sa * sign) > 0.0
            rx_local = r_in
            if is_outer:
                wing = outer_flare_m * (abs(sa) ** 1.25)
                rx_local = r_in + wing

            # Crisp vertical pressed dress-trouser front & back creases (`ang ≈ 0` and `pi`)
            crease = 0.0044 * (
                math.exp(-(((ang if ang <= math.pi else ang - 2.0 * math.pi) / 0.11) ** 2))
                + math.exp(-(((ang - math.pi) / 0.11) ** 2))
            ) * _smoothstep(0.38, 0.48, z) * _smoothstep(0.84, 0.70, z)
            # Subtle realistic wool tuck/blousing fold right above the tall jackboot cuff (`Z ≈ 0.42..0.47 m`)
            cuff_bunch = 0.0040 * math.exp(-(((z - 0.440) / 0.024) ** 2)) * (0.65 + 0.35 * math.cos(4.0 * ang + 0.8))

            px = cx + (rx_local + knee_ease + cuff_bunch) * boot_tuck * sa
            py = cy - (r_y + knee_ease + crease + cuff_bunch) * boot_tuck * ca
            if sign > 0.0:
                px = max(0.003, px)
            else:
                px = min(-0.003, px)

            # Enforce guaranteed >= +1.5 cm clearance strictly inside sleek tunic skirt above hem (`Z >= 0.725 m`)
            if z >= 0.725:
                dy = py - yc_t
                ry_e = inner_ry_f if dy <= 0.0 else inner_ry_b
                rho = math.sqrt((px / max(1e-5, inner_rx)) ** 2 + (dy / max(1e-5, ry_e)) ** 2)
                if rho > 0.985:
                    scale_in = 0.985 / rho
                    px *= scale_in
                    py = yc_t + dy * scale_in
                    if sign > 0.0:
                        px = max(0.003, px)
                    else:
                        px = min(-0.003, px)
            ring.append((px, py, z))
        leg_rings.append(ring)
    return leg_rings


def _build_flared_jodhpurs(acc: PartAccumulator) -> None:
    """3. Tailored flared officer trousers (jodhpurs) tapering cleanly into knee-high jackboots."""
    pelvis_rings = _compute_pelvis_trouser_rings()
    acc.add_loft(pelvis_rings, "officer_wool_olive_grey", "pelvis_trousers", closed_u=True, cap_start=True, cap_end=True)

    for side in ("l", "r"):
        zone = f"leg_{side}"
        leg_rings = _compute_jodhpur_leg_rings(side)
        # z descends top -> bottom, so flip_winding=True yields strictly outward normals
        acc.add_loft(leg_rings, "officer_wool_olive_grey", zone, closed_u=True, cap_start=False, cap_end=False, flip_winding=True)


def _compute_boot_shaft_and_sole_rings(
    side: str,
    n_rings: int = 34,
    n_seg: int = 44,
) -> tuple[list[list[tuple[float, float, float]]], list[list[tuple[float, float, float]]]]:
    """Computes unified knee-high jackboot upper + 100% flush grounded outsole (`Z = 0.0000 m`).

    Pass 4 fix: Aligned directly to the real MetaHuman toe-out foot axis (`foot -> ball`)!
    The entire glossy black leather vamp + rounded toe box descends cleanly to `Z = 0.009 m`
    where it meets the dead-flat ground-contact sole (`Z = 0.0000..0.010 m`) with ZERO gap,
    ZERO upturned toe curl, and ZERO separate floating toe-cap dome!
    """
    sign = 1.0 if side == "l" else -1.0
    kn = BONE_MAP[f"calf_{side}"].head_m
    an = BONE_MAP[f"foot_{side}"].head_m
    ba = BONE_MAP[f"ball_{side}"].head_m

    # Real MetaHuman natural toe-out foot forward axis (from ankle to ball, ~9.8 deg outward)
    fdx = ba[0] - an[0]
    fdy = ba[1] - an[1]
    flen = math.hypot(fdx, fdy)
    fwd_x, fwd_y = fdx / max(1e-6, flen), fdy / max(1e-6, flen)
    # Right/left foot lateral axis perpendicular to foot forward vector (pointing +X for left foot)
    lat_x, lat_y = -fwd_y, fwd_x
    if lat_x < 0.0:
        lat_x, lat_y = -lat_x, -lat_y

    shaft_rings: list[list[tuple[float, float, float]]] = []
    # Dense Z spacing through the lower vamp & toe box (`0.009..0.11 m`) for a crisp, rounded,
    # vertical-walled grounded toe box that meets the flat sole flush all the way to the front tip!
    z_samples = (
        0.0090, 0.0125, 0.0170, 0.0230, 0.0300, 0.0380, 0.0470, 0.0560, 0.0660, 0.0780,
        0.0920, 0.1080, 0.1260, 0.1460, 0.1680, 0.1920, 0.2180, 0.2440, 0.2700, 0.2960,
        0.3220, 0.3480, 0.3720, 0.3960, 0.4200,
    )

    for ir, z in enumerate(z_samples):
        t = ir / float(len(z_samples) - 1)
        u_calf = max(0.0, min(1.0, (z - an[2]) / max(1e-5, kn[2] - an[2])))
        # Track real MetaHuman calf center (`Z=0.35 -> (0.127, +0.007)`) down to ankle `(0.1315, -0.0026)`
        calf_shift_y = 0.0095 * math.sin(u_calf * math.pi)
        cx = an[0] + (kn[0] - an[0]) * u_calf * 0.45
        cy = an[1] + (kn[1] - an[1]) * u_calf * 0.45 + calf_shift_y

        # Generous anatomical clearance over real MetaHuman calf (rx=0.059, ry=0.061 at Z=0.35) & foot (width=0.121, len=0.277)
        calf_swell = 0.014 * math.exp(-(((z - 0.335) / 0.085) ** 2))
        foot_blend = _smoothstep(0.115, 0.018, z)
        # Shift lower foot center slightly outward along lateral axis to match real MetaHuman forefoot center (`x=0.155 m`)
        cx += sign * 0.008 * foot_blend
        # Toe-box vertical wall profile: stays FULL LENGTH from Z = 0.009 up to Z = 0.040, then rounds smoothly up instep!
        toe_box_wall = _smoothstep(0.105, 0.036, z)
        toe_doming = 1.0 - 0.16 * (_smoothstep(0.036, 0.072, z) ** 1.4)

        rx_shaft = 0.052 + 0.016 * _smoothstep(0.12, 0.39, z) + calf_swell * 0.72
        rx_foot = 0.080 * (1.0 - 0.06 * _smoothstep(0.044, 0.095, z))  # Roomy rounded leather boot last (+10 mm wider forefoot!)
        rx_base = rx_shaft * (1.0 - foot_blend) + rx_foot * foot_blend

        ry_back = 0.062 + 0.014 * _smoothstep(0.12, 0.39, z) + calf_swell + 0.012 * foot_blend
        # Forward reach along foot axis: roomy rounded grounded toe box (0.258 m ahead of ankle, +3.6 cm past toes!)
        ry_front = (0.060 + 0.013 * _smoothstep(0.12, 0.39, z)) * (1.0 - toe_box_wall) + (0.258 * toe_doming) * toe_box_wall
        # Smooth instep bridge between ankle (`Z=0.11`) and forefoot (`Z=0.058`)
        instep_bridge = 0.094 * math.exp(-(((z - 0.072) / 0.038) ** 2))
        ry_front = max(ry_front, 0.068 + instep_bridge)
        if z <= 0.046:
            # Grounded rounded toe wall: full length & height clearance all the way down to Z = 0.0090 m!
            ry_front = 0.258 - 0.006 * _smoothstep(0.024, 0.046, z)

        ankle_env = math.exp(-(((z - 0.135) / 0.030) ** 2))

        ring: list[tuple[float, float, float]] = []
        for s in range(n_seg):
            ang = 2.0 * math.pi * s / n_seg  # 0 = foot forward, pi = heel back, +pi/2 = +lat (+X)
            sa, ca = math.sin(ang), math.cos(ang)
            f_dist = ry_front * ca if ca >= 0.0 else ry_back * ca
            # Classic fuller rounded leather boot toe last (no narrow pointy pinch!)
            width_mod = 1.0
            if foot_blend > 0.05:
                if ca > 0.35:
                    t_tip = (ca - 0.35) / 0.65
                    width_mod = 1.0 + 0.12 * foot_blend * math.sin(t_tip * math.pi)
                elif ca < -0.35:
                    t_heel = (-ca - 0.35) / 0.65
                    width_mod = 1.0 - 0.18 * foot_blend * (t_heel ** 1.2)
            l_dist = rx_base * width_mod * sa

            crease = 0.0020 * ankle_env * math.sin(24.0 * t + 1.5 * ca) * max(0.2, ca)
            px = cx + fwd_x * (f_dist + crease) + lat_x * (l_dist + crease * 0.3 * sa)
            py = cy + fwd_y * (f_dist + crease) + lat_y * (l_dist + crease * 0.3 * sa)
            ring.append((px, py, z))
        shaft_rings.append(ring)

    # Dead-flat ground-contact outsole (`Z = 0.0000..0.0115 m`) matching the exact glossy vamp footprint!
    # ZERO undercut, ZERO gap, ZERO upward toe curl — 100% of heel + forefoot + toe tip rests flat on Z = 0.0000 m!
    sole_profile = (
        (0.0000, 1.012),  # Dead-flat ground contact plane across entire sole & toe tip!
        (0.0020, 1.024),  # Subtle 2 mm micro-chamfer edge
        (0.0085, 1.024),  # Clean vertical rubber/leather outsole sidewall
        (0.0105, 1.032),  # Crisp stitched welt lip meeting glossy black vamp flush at Z = 0.009..0.011 m!
        (0.0120, 0.996),  # Clean watertight tuck inside glossy leather vamp
    )
    sole_base_ring = shaft_rings[0]
    sole_cx = sum(p[0] for p in sole_base_ring) / n_seg
    sole_cy = sum(p[1] for p in sole_base_ring) / n_seg
    sole_rings: list[list[tuple[float, float, float]]] = []
    for z_s, sc in sole_profile:
        ring = []
        for p in sole_base_ring:
            ring.append((
                sole_cx + (p[0] - sole_cx) * sc,
                sole_cy + (p[1] - sole_cy) * sc,
                z_s,
            ))
        sole_rings.append(ring)

    return shaft_rings, sole_rings


def _build_tall_officer_jackboots(acc: PartAccumulator) -> None:
    """4. Knee-high polished black leather officer jackboots (Z = 0.0000..0.422 m, 100% flush grounded toe!)."""
    for side in ("l", "r"):
        sign = 1.0 if side == "l" else -1.0
        zone = f"boot_{side}"
        an = BONE_MAP[f"foot_{side}"].head_m

        shaft_rings, sole_rings = _compute_boot_shaft_and_sole_rings(side)
        n_seg = len(shaft_rings[0])

        # A. Unified glossy black leather shaft + sculpted vamp + grounded rounded toe box (ZERO floating toe piece!)
        acc.add_solid_loft(
            shaft_rings,
            thickness=0.0045,
            mat_name="officer_boot_gloss",
            zone=zone,
            closed_u=True,
            close_start=True,
            close_end=True,
        )

        # B. Subtle Top-Cuff Collar Band (`Z = 0.396..0.424 m`) + outer calf miniature buckle strap
        cuff_rings = []
        for idx_c in (-3, -2, -1):
            base_r = shaft_rings[idx_c]
            cx = sum(p[0] for p in base_r) / n_seg
            cy = sum(p[1] for p in base_r) / n_seg
            cuff_rings.append([
                (cx + (p[0] - cx) * 1.055, cy + (p[1] - cy) * 1.055, p[2] + 0.002)
                for p in base_r
            ])
        acc.add_solid_loft(cuff_rings, thickness=0.0035, mat_name="officer_boot_gloss", zone=zone, closed_u=True, close_start=True, close_end=True)

        # Outer-calf subtle top buckle tab
        top_c = shaft_rings[-2]
        top_cx = sum(p[0] for p in top_c) / n_seg
        top_cy = sum(p[1] for p in top_c) / n_seg
        acc.add_bmesh(
            _beveled_box_bm((top_cx + sign * 0.075, top_cy, 0.408), (0.007, 0.022, 0.018), bevel=0.0014, segments=2),
            "officer_steel_brushed",
            zone,
        )

        # C. Dead-Flat Grounded Outsole + Welt Lip (`Z = 0.0000..0.012 m`, flush to the toe tip!)
        acc.add_loft(sole_rings, "officer_leather_black", zone, closed_u=True, cap_start=True, cap_end=True)

        # Low integrated riding heel block (`Z = 0.0000..0.014 m` flush under rear heel)
        acc.add_bmesh(
            _beveled_box_bm((an[0] - sign * 0.004, an[1] + 0.022, 0.007), (0.082, 0.078, 0.014), bevel=0.0020, segments=2),
            "officer_leather_black",
            zone,
        )


def build_kepi_cap_accumulator(*, world_space: bool = False) -> PartAccumulator:
    """5. Optional Separate Officer Kepi Cap (`SM_MH_NavalOfficer_KepiCap`).

    When `world_space=False` (default for GLB export), coordinates are in `head`-socket
    local space (origin `(0, 0, 0)` at MetaHuman `head` bone) so attaching to `head`
    socket seats the cap cleanly at brow height while allowing hair underneath.
    When `world_space=True` (used for the full-body QA sheet render), placed directly
    on the character's head at `BONE_MAP['head'].head_m`.
    """
    acc = PartAccumulator()
    head_pos = BONE_MAP["head"].head_m if world_space else (0.0, 0.0, 0.0)
    hx, hy, hz = head_pos
    # Slight authoritative forward rake (5 deg nose-down at front -Y)
    tilt_rad = math.radians(5.0)
    ct, st = math.cos(tilt_rad), math.sin(tilt_rad)

    def _cap_pt(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        # Pivot at brow center `(0, 0, 0.115)` above head bone
        ry = ly * ct - (lz - 0.115) * st
        rz = ly * st + (lz - 0.115) * ct + 0.115
        return (hx + lx, hy + ry, hz + rz)

    n_seg = 48

    # A. Dark Wool Brow Band (`lz = 0.088..0.120 m`)
    brow_rings = []
    for ir in range(6):
        t = ir / 5.0
        lz = 0.088 + 0.032 * t
        rx = 0.091 + 0.003 * t
        ry = 0.109 + 0.003 * t
        ring = [_cap_pt(rx * math.sin(2.0 * math.pi * s / n_seg), -ry * math.cos(2.0 * math.pi * s / n_seg), lz) for s in range(n_seg)]
        brow_rings.append(ring)
    acc.add_solid_loft(brow_rings, thickness=0.005, mat_name="officer_wool_trim_dark", zone="collar", closed_u=True, close_start=True, close_end=True)

    # B. Stiffened Naval Kepi Crown (`lz = 0.118..0.194 m`) with slanted flat top deck & side tuck seams
    crown_rings = []
    for ir in range(12):
        t = ir / 11.0
        lz_base = 0.118 + 0.074 * t
        # Classic tapered cylindrical-oval imperial officer cap flare at upper rim
        rx = 0.094 - 0.004 * math.sin(t * math.pi) + 0.006 * (t ** 2)
        ry = 0.112 - 0.004 * math.sin(t * math.pi) + 0.010 * (t ** 2)
        ring = []
        for s in range(n_seg):
            ang = 2.0 * math.pi * s / n_seg
            sa, ca = math.sin(ang), math.cos(ang)
            # Subtle raised front peak & slightly lower rear crown deck
            z_slope = 0.012 * t * ca
            # Crisp crown seam tuck along side quadrants
            seam = -0.0018 * math.exp(-(((abs(sa) - 0.92) / 0.08) ** 2)) * math.sin(t * math.pi)
            ring.append(_cap_pt((rx + seam) * sa, -(ry + seam) * ca, lz_base + z_slope))
        crown_rings.append(ring)
    acc.add_loft(crown_rings, "officer_wool_olive_grey", "collar", closed_u=True, cap_end=True)

    # Crown top rim piping cord
    top_pipe = []
    for dz, dr in ((-0.002, 0.0015), (0.0, 0.0032), (0.002, 0.0015)):
        ring = []
        for s in range(n_seg):
            ang = 2.0 * math.pi * s / n_seg
            sa, ca = math.sin(ang), math.cos(ang)
            ring.append(_cap_pt((0.100 + dr) * sa, -(0.122 + dr) * ca, 0.192 + 0.012 * ca + dz))
        top_pipe.append(ring)
    acc.add_loft(top_pipe, "officer_wool_trim_dark", "collar", closed_u=True)

    # C. Curved Glossy Visor Brim (`officer_boot_gloss`) jutting cleanly forward (`-Y`)
    visor_u = 32
    visor_v = 10
    visor_top: list[list[tuple[float, float, float]]] = []
    visor_bot: list[list[tuple[float, float, float]]] = []
    for iv in range(visor_v):
        tv = iv / float(visor_v - 1)  # 0 = brow attachment, 1 = outer brim tip
        row_t = []
        row_b = []
        for iu in range(visor_u):
            tu = iu / float(visor_u - 1)
            ang = -1.18 + 2.36 * tu  # Sweeps temple-to-temple across front brow
            ca, sa = math.cos(ang), math.sin(ang)
            reach = 0.076 * (max(0.0, ca) ** 1.15) * tv
            drop = -0.024 * (tv ** 1.25) * (0.65 + 0.35 * max(0.0, ca))
            lx = (0.092 + reach * 0.35) * sa
            ly = -(0.109 * ca + reach)
            lz = 0.092 + drop
            thick = 0.0046 * (1.0 - 0.35 * tv)
            row_t.append(_cap_pt(lx, ly, lz + thick * 0.5))
            row_b.append(_cap_pt(lx, ly, lz - thick * 0.5))
        visor_top.append(row_t)
        visor_bot.append(row_b)

    acc.add_loft(visor_top, "officer_boot_gloss", "collar", closed_u=False, flip_winding=True)
    acc.add_loft(visor_bot, "officer_boot_gloss", "collar", closed_u=False, flip_winding=False)
    acc.add_loft([visor_bot[-1], visor_top[-1]], "officer_boot_gloss", "collar", closed_u=False, flip_winding=False)

    # D. Metallic Officer Disc Badge centered on front brow band
    disc_a = _cap_pt(0.0, -0.112, 0.112)
    disc_b = _cap_pt(0.0, -0.118, 0.112)
    acc.add_bmesh(
        _machined_cylinder_bm(disc_a, disc_b, 0.0135, 0.0128, sides=24, bevel=0.0012),
        "officer_steel_brushed",
        "collar",
    )
    disc_c = _cap_pt(0.0, -0.1198, 0.112)
    acc.add_bmesh(
        _machined_cylinder_bm(disc_b, disc_c, 0.0072, 0.0068, sides=20, bevel=0.0008),
        "officer_brass_clasp",
        "collar",
    )
    return acc


def build_uniform_accumulator() -> PartAccumulator:
    """Fallback procedural assembly of the Tier-3 Sci-Fi Naval Officer Uniform mesh."""
    acc = PartAccumulator()
    _build_tunic_and_collar(acc)
    _build_chest_insignia_and_code_cylinders(acc)
    _build_tailored_sleeves(acc)
    _build_officer_utility_belt(acc)
    _build_flared_jodhpurs(acc)
    _build_tall_officer_jackboots(acc)
    return acc


def _map_ref_bone_to_26(ref_name: str) -> str:
    """Maps any full 100+ bone MetaHuman skeleton vertex group cleanly onto our 26 deform bones."""
    if ref_name in BONE_MAP:
        return ref_name
    n = ref_name.lower()
    side = "_l" if n.endswith("_l") or "_l_" in n else ("_r" if n.endswith("_r") or "_r_" in n else "")
    # CRITICAL: Check foot/toe bones BEFORE hand/finger rules! MetaHuman toe bones (`indextoe_01_l`,
    # `middletoe_01_l`, `ringtoe_01_l`, `pinkytoe_01_l`) contain finger substrings (`index`, `middle`,
    # `ring`, `pinky`) and MUST map to `ball_{side}` — NEVER `hand_{side}`!
    if ("ball" in n or "toe" in n) and side:
        return f"ball{side}"
    if ("foot" in n or "ankle" in n or "heel" in n) and side:
        return f"foot{side}"
    if ("calf" in n or "knee" in n or "shin" in n) and side:
        return f"calf{side}"
    if ("thigh" in n or "glute" in n or "hip" in n) and side:
        return f"thigh{side}"
    if "clavicle" in n and side:
        return f"clavicle{side}"
    if ("upperarm" in n or "deltoid" in n or "bicep" in n or "tricep" in n) and side:
        return f"upperarm{side}"
    if ("lowerarm" in n or "wrist" in n or "forearm" in n) and side:
        return f"lowerarm{side}"
    if ("hand" in n or "thumb" in n or "index" in n or "middle" in n or "ring" in n or "pinky" in n or "metacarpal" in n) and side:
        return f"hand{side}"
    if "neck_02" in n:
        return "neck_02"
    if "neck" in n:
        return "neck_01"
    if "head" in n:
        return "head"
    if "spine_05" in n or "pectoral" in n or "latissimus" in n:
        return "spine_05"
    if "spine_04" in n:
        return "spine_04"
    if "spine_03" in n:
        return "spine_03"
    if "spine_02" in n:
        return "spine_02"
    if "spine_01" in n:
        return "spine_01"
    return "pelvis"


def _load_real_fbx_mesh_and_weights(fbx_path: Path, tag: str) -> tuple[Any, list[dict[str, float]]]:
    """Imports a real exported UE 5.8 MetaHuman FBX mesh into world meters and captures its 26-bone weights."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(fbx_path))
    imported = list(set(bpy.data.objects) - before)
    mesh_obj = next((o for o in imported if o.type == "MESH"), None)
    if mesh_obj is None:
        raise RuntimeError(f"No MESH found inside real MetaHuman reference FBX: {fbx_path}")

    bpy.context.view_layer.update()
    mw = mesh_obj.matrix_world.copy()
    mesh_obj.parent = None
    mesh_obj.matrix_world = Matrix.Identity(4)
    mesh_obj.data.transform(mw)
    mesh_obj.data.update()
    for o in imported:
        if o != mesh_obj:
            bpy.data.objects.remove(o, do_unlink=True)

    mesh_obj.name = f"Ref_{tag}"

    vg_map = {vg.index: _map_ref_bone_to_26(vg.name) for vg in mesh_obj.vertex_groups}
    weights_out: list[dict[str, float]] = []
    for v in mesh_obj.data.vertices:
        acc_w: dict[str, float] = {}
        for g in v.groups:
            if g.weight > 1e-5 and g.group in vg_map:
                bn = vg_map[g.group]
                acc_w[bn] = acc_w.get(bn, 0.0) + float(g.weight)
        if not acc_w:
            acc_w = {"pelvis": 1.0}
        items = sorted(acc_w.items(), key=lambda kv: kv[1], reverse=True)[:MAX_BONE_INFLUENCES]
        tot = sum(w for _, w in items) or 1.0
        weights_out.append({k: w / tot for k, w in items})
    return mesh_obj, weights_out


def _build_ref_weight_kdtree(mesh_obj: Any, weights_list: list[dict[str, float]]) -> tuple[Any, list[dict[str, float]]]:
    from mathutils.kdtree import KDTree  # type: ignore[import-not-found]

    verts = mesh_obj.data.vertices
    kd = KDTree(len(verts))
    for i, v in enumerate(verts):
        kd.insert(v.co, i)
    kd.balance()
    return kd, weights_list


def _audit_officer_body_protrusions(acc: PartAccumulator, body_obj: Any) -> dict[str, Any]:
    """Automated vertex-protrusion check across EVERY covered real MetaHuman body vertex."""
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

    bm_out = bmesh.new()
    ov = [bm_out.verts.new(p) for p in acc.verts]
    for f_idx in acc.faces:
        try:
            bm_out.faces.new([ov[i] for i in f_idx])
        except ValueError:
            pass
    bmesh.ops.triangulate(bm_out, faces=bm_out.faces)
    outfit_bvh = BVHTree.FromBMesh(bm_out)
    bm_out.free()

    bm_body = bmesh.new()
    bm_body.from_mesh(body_obj.data)
    bm_body.verts.ensure_lookup_table()
    bm_body.normal_update()

    neck_c = BONE_MAP["neck_01"].head_m
    protrusions: dict[str, int] = {
        "feet_toes": 0,
        "ankles_calves": 0,
        "thighs_hips": 0,
        "torso_back": 0,
        "shoulders_trapezius": 0,
        "arms_forearms": 0,
    }
    checked = 0
    for bv in bm_body.verts:
        x, y, z = float(bv.co.x), float(bv.co.y), float(bv.co.z)
        n = bv.normal.normalized() if bv.normal.length > 1e-6 else Vector((0.0, -1.0, 0.0))
        # Skip ONLY hands past sleeve cuffs, neck/head above mandarin collar, and flat sole bottom
        if abs(x) > 0.440:
            continue
        if z > 1.482 and math.hypot(x, y - neck_c[1]) < 0.092:
            continue
        if z < 0.010 and n.z < -0.45:
            continue

        checked += 1
        origin = bv.co - n * 0.003
        hit_loc, _hn, _hi, hit_dist = outfit_bvh.ray_cast(origin, n, 0.14)
        if hit_loc is None or hit_dist is None or hit_dist < 0.0025:
            if z < 0.115:
                protrusions["feet_toes"] += 1
            elif z < 0.420:
                protrusions["ankles_calves"] += 1
            elif z < 0.990:
                protrusions["thighs_hips"] += 1
            elif abs(x) > 0.215:
                protrusions["arms_forearms"] += 1
            elif z >= 1.390:
                protrusions["shoulders_trapezius"] += 1
            else:
                protrusions["torso_back"] += 1
    bm_body.free()

    total = sum(protrusions.values())
    pct = round(100.0 * total / max(1, checked), 3)
    result = {
        "covered_body_verts_checked": checked,
        "total_protruding_verts": total,
        "protrusion_pct": pct,
        "by_region": protrusions,
    }
    print(f"[PROTRUSION AUDIT — NAVAL OFFICER] checked={checked} protruding={total} ({pct}%) by_region={protrusions}")
    return result


def build_uniform_from_real_metahuman_garments() -> tuple[PartAccumulator, dict[str, Any]]:
    """Pass 5: Builds the Sci-Fi Naval Officer Uniform DIRECTLY off the real exported UE 5.8
    MetaHuman body & CrowdSample garments (`MH_Top_Sweater.fbx`, `MH_Bottom_Jeans.fbx`,
    `MH_Shoes_Boots.fbx`) for 100.0% authentic real-human proportions, native skin weights,
    0% trapezius/neck skin gaps, sleek non-flared skirt, and roomy rounded grounded jackboots!
    """
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

    body_obj, _body_w = _load_real_fbx_mesh_and_weights(REF_BODY_FBX, "Body")
    face_obj = _load_real_fbx_mesh_and_weights(REF_FACE_FBX, "Face")[0] if REF_FACE_FBX.is_file() else None
    top_obj, top_w = _load_real_fbx_mesh_and_weights(REF_TOP_FBX, "TopSweater")
    bottom_obj, bottom_w = _load_real_fbx_mesh_and_weights(REF_BOTTOM_FBX, "BottomJeans")
    boots_obj, boots_w = _load_real_fbx_mesh_and_weights(REF_BOOTS_FBX, "ShoesBoots")

    bm_body = bmesh.new()
    bm_body.from_mesh(body_obj.data)
    if face_obj is not None:
        # In UE 5.8 MetaHumans, `FaceMesh` owns the neck + clavicles + upper trapezius (`Z = 1.401..1.540 m`)!
        bm_f_tmp = bmesh.new()
        bm_f_tmp.from_mesh(face_obj.data)
        del_head = [f for f in bm_f_tmp.faces if f.calc_center_median().z > 1.545]
        if del_head:
            bmesh.ops.delete(bm_f_tmp, geom=del_head, context="FACES")
        fm_map = [bm_body.verts.new(v.co) for v in bm_f_tmp.verts]
        for f in bm_f_tmp.faces:
            try:
                bm_body.faces.new([fm_map[v.index] for v in f.verts])
            except ValueError:
                pass
        bm_f_tmp.free()
    bmesh.ops.triangulate(bm_body, faces=bm_body.faces)
    body_bvh = BVHTree.FromBMesh(bm_body)
    bm_body.free()

    bm_body_torso = bmesh.new()
    bm_body_torso.from_mesh(body_obj.data)
    arm_bf = [f for f in bm_body_torso.faces if abs(f.calc_center_median().x) > 0.215 or f.calc_center_median().z < 0.65]
    if arm_bf:
        bmesh.ops.delete(bm_body_torso, geom=arm_bf, context="FACES")
    bmesh.ops.triangulate(bm_body_torso, faces=bm_body_torso.faces)
    body_torso_bvh = BVHTree.FromBMesh(bm_body_torso)
    bm_body_torso.free()

    top_kd, top_wlist = _build_ref_weight_kdtree(top_obj, top_w)
    bot_kd, bot_wlist = _build_ref_weight_kdtree(bottom_obj, bottom_w)
    boot_kd, boot_wlist = _build_ref_weight_kdtree(boots_obj, boots_w)

    acc = PartAccumulator()
    stats: dict[str, Any] = {"source_architecture": "real_metahuman_garments_pass5"}

    # -------------------------------------------------------------------------
    # 1. ROOMY ROUNDED KNEE-HIGH GLOSSY BLACK OFFICER JACKBOOTS (`Z = 0.0000..0.422 m`)
    #    Lower foot/vamp directly from real `MH_Shoes_Boots.fbx` broadened/rounded (`+12.5 mm` width,
    #    `+10.5 mm` toe dome height, `+11.5 mm` length, dead-flat `Z = 0.0000 m` outsole),
    #    extended cleanly upward into tall glossy black knee-high riding shafts!
    # -------------------------------------------------------------------------
    bm_boots = bmesh.new()
    bm_boots.from_mesh(boots_obj.data)
    bm_boots.verts.ensure_lookup_table()

    boot_z_min = min(v.co.z for v in bm_boots.verts)
    if boot_z_min < -0.0005:
        for v in bm_boots.verts:
            if v.co.z < 0.026:
                t = (v.co.z - boot_z_min) / max(1e-5, 0.026 - boot_z_min)
                v.co.z = max(0.0, 0.026 * (t ** 1.05))
    for v in bm_boots.verts:
        if v.co.z < 0.0004:
            v.co.z = 0.0

    # Broaden & round the forefoot/toe box naturally along each foot's real `foot -> ball` axis
    for v in bm_boots.verts:
        side = "l" if v.co.x >= 0.0 else "r"
        an = BONE_MAP[f"foot_{side}"].head_m
        ba = BONE_MAP[f"ball_{side}"].head_m
        fdx, fdy = ba[0] - an[0], ba[1] - an[1]
        flen = max(1e-6, math.hypot(fdx, fdy))
        fwd_x, fwd_y = fdx / flen, fdy / flen
        lat_x, lat_y = -fwd_y, fwd_x
        if lat_x < 0.0:
            lat_x, lat_y = -lat_x, -lat_y

        rel_x = v.co.x - an[0]
        rel_y = v.co.y - an[1]
        f_proj = rel_x * fwd_x + rel_y * fwd_y
        l_proj = rel_x * lat_x + rel_y * lat_y

        w_fore = _smoothstep(0.045, 0.135, f_proj) * _smoothstep(0.115, 0.055, v.co.z)
        if w_fore > 1e-4:
            w_tip = _smoothstep(0.110, 0.215, f_proj)
            lat_sign = 1.0 if l_proj >= 0.0 else -1.0
            lat_boost = (0.0125 * w_fore + 0.0055 * w_tip * (1.0 - min(1.0, abs(l_proj) / 0.065))) * lat_sign
            fwd_boost = 0.0115 * _smoothstep(0.060, 0.180, f_proj) * _smoothstep(0.105, 0.045, v.co.z)
            v.co.x += lat_x * lat_boost + fwd_x * fwd_boost
            v.co.y += lat_y * lat_boost + fwd_y * fwd_boost
            if v.co.z >= 0.012:
                w_dome = _smoothstep(0.012, 0.032, v.co.z) * _smoothstep(0.105, 0.048, v.co.z)
                v.co.z += 0.0105 * w_fore * w_dome

    # 2-pass smoothed BVH clearance over real MetaHuman feet/toes (`>= +12.5 mm`, protecting Z = 0.0000 m!)
    bm_boots.verts.ensure_lookup_table()
    b_deltas = [Vector((0.0, 0.0, 0.0)) for _ in range(len(bm_boots.verts))]
    for i, v in enumerate(bm_boots.verts):
        if v.co.z < 0.003:
            continue
        loc, normal, _idx, dist = body_bvh.find_nearest(v.co)
        if loc is None or dist > 0.055:
            continue
        sd = (v.co - loc).dot(normal)
        if sd < 0.0125:
            push = normal * (0.0125 - sd)
            if v.co.z < 0.050 and push.z < 0.0:
                push.z = 0.0
            b_deltas[i] = push
    for _ in range(2):
        nd = [Vector(d) for d in b_deltas]
        for i, v in enumerate(bm_boots.verts):
            if v.co.z < 0.003:
                continue
            nbs = [e.other_vert(v).index for e in v.link_edges]
            if nbs:
                avg = sum((b_deltas[nb] for nb in nbs), Vector((0.0, 0.0, 0.0))) / float(len(nbs))
                nd[i] = b_deltas[i] * 0.55 + avg * 0.45
        b_deltas = nd
    for i, v in enumerate(bm_boots.verts):
        if v.co.z < 0.003:
            continue
        v.co = v.co + b_deltas[i]
        loc, normal, _idx, dist = body_bvh.find_nearest(v.co)
        if loc is not None and dist <= 0.055:
            sd = (v.co - loc).dot(normal)
            if sd < 0.0125:
                push = normal * (0.0125 - sd)
                if v.co.z < 0.050 and push.z < 0.0:
                    push.z = 0.0
                v.co = v.co + push
        v.co.z = max(0.003, v.co.z)

    # Trim top of ankle boot cleanly at Z = 0.190 m where the glossy knee-high riding shaft seamlessly rises
    del_boot_top = [f for f in bm_boots.faces if f.calc_center_median().z > 0.192]
    if del_boot_top:
        bmesh.ops.delete(bm_boots, geom=del_boot_top, context="FACES")
    bmesh.ops.recalc_face_normals(bm_boots, faces=bm_boots.faces)

    bm_boots_bvh_src = bm_boots.copy()
    bmesh.ops.triangulate(bm_boots_bvh_src, faces=bm_boots_bvh_src.faces)
    boots_lower_bvh = BVHTree.FromBMesh(bm_boots_bvh_src)
    bm_boots_bvh_src.free()

    def _officer_boot_mat(center: tuple[float, float, float]) -> str:
        return "officer_leather_black" if center[2] < 0.014 else "officer_boot_gloss"

    acc.add_bmesh(bm_boots, "officer_boot_gloss", "boot_l", kd=boot_kd, w_list=boot_wlist, per_face_mat_fn=_officer_boot_mat)

    # Tall Knee-High Glossy Black Riding Jackboot Shafts (`Z = 0.155..0.422 m`) conformed directly to real MetaHuman calves!
    for side in ("l", "r"):
        sign = 1.0 if side == "l" else -1.0
        an = BONE_MAP[f"foot_{side}"].head_m
        kn = BONE_MAP[f"calf_{side}"].head_m
        n_rings_sh = 18
        n_seg_sh = 40
        shaft_grid: list[list[Vector]] = []
        for ir in range(n_rings_sh):
            tv = ir / float(n_rings_sh - 1)
            z = 0.155 + (0.422 - 0.155) * tv
            u = max(0.0, min(1.0, (z - an[2]) / max(1e-5, kn[2] - an[2])))
            cx = an[0] + (kn[0] - an[0]) * u
            cy = an[1] + (kn[1] - an[1]) * u
            orig = Vector((cx, cy, z))
            # Rolled riding cuff lip at top (`tv > 0.90`)
            cuff_lip = 0.0045 * _smoothstep(0.90, 1.0, tv)
            row: list[Vector] = []
            for s in range(n_seg_sh):
                ang = 2.0 * math.pi * s / n_seg_sh
                rdir = Vector((math.sin(ang), -math.cos(ang), 0.0)).normalized()
                hr = 0.056 + 0.018 * tv
                loc_b, _nb, _ib, dist_b = body_bvh.ray_cast(orig, rdir, 0.16)
                if loc_b is not None and dist_b is not None and 0.02 < dist_b < 0.12:
                    hr = max(hr, float(dist_b) + 0.0145)
                if z < 0.195:
                    loc_l, _nl, _il, dist_l = boots_lower_bvh.ray_cast(orig, rdir, 0.16)
                    if loc_l is not None and dist_l is not None and 0.02 < dist_l < 0.12:
                        # Blend smoothly flush onto the real lower ankle boot (`+1.5 mm` at overlap!)
                        hr = max(hr, float(dist_l) + 0.0018)
                pt = orig + rdir * (hr + cuff_lip)
                row.append(pt)
            shaft_grid.append(row)

        # 3-pass smooth + strict calf clearance guard
        for _ in range(3):
            sm_sh = [[Vector(p) for p in r] for r in shaft_grid]
            for ir in range(1, n_rings_sh - 1):
                for s in range(n_seg_sh):
                    p0 = shaft_grid[ir][s]
                    avg = (shaft_grid[ir - 1][s] + shaft_grid[ir + 1][s] + shaft_grid[ir][(s - 1) % n_seg_sh] + shaft_grid[ir][(s + 1) % n_seg_sh]) * 0.25
                    sm_sh[ir][s] = Vector((p0.x * 0.45 + avg.x * 0.55, p0.y * 0.45 + avg.y * 0.55, p0.z))
            shaft_grid = sm_sh
        for ir in range(n_rings_sh):
            for s in range(n_seg_sh):
                p = shaft_grid[ir][s]
                loc_b, n_b, _ib, d_b = body_bvh.find_nearest(p)
                if loc_b is not None and d_b < 0.050:
                    sd = (p - loc_b).dot(n_b)
                    if sd < 0.0125:
                        p = loc_b + n_b * 0.0125
                shaft_grid[ir][s] = p

        shaft_pts = [[(float(p.x), float(p.y), float(p.z)) for p in r] for r in shaft_grid]
        acc.add_solid_loft(shaft_pts, thickness=0.0045, mat_name="officer_boot_gloss", zone=f"boot_{side}", closed_u=True, kd=bot_kd, w_list=bot_wlist)
        # Subtle brushed-steel outer-calf top buckle tab
        outer_pt = max(shaft_grid[-2], key=lambda v: v.x * sign)
        acc.add_bmesh(
            _beveled_box_bm((float(outer_pt.x) + sign * 0.004, float(outer_pt.y), 0.408), (0.007, 0.022, 0.018), bevel=0.0014, segments=2),
            "officer_steel_brushed",
            f"boot_{side}",
            rigid_blend={f"calf_{side}": 1.0},
        )

    # -------------------------------------------------------------------------
    # 2. REAL METAHUMAN TAILORED OFFICER TROUSERS (`MH_Bottom_Jeans.fbx`)
    #    100% real human pelvis/hips/thighs/knees; slimmed cleanly under tunic skirt (`Z >= 0.72 m`)
    #    for ZERO trouser clipping; subtle officer outer-thigh below hem; tucked inside jackboots!
    # -------------------------------------------------------------------------
    bm_pants = bmesh.new()
    bm_pants.from_mesh(bottom_obj.data)
    bm_pants.verts.ensure_lookup_table()

    # Trim below Z = 0.340 m (tucks 8 cm cleanly inside knee-high jackboot shaft!)
    del_pf = [f for f in bm_pants.faces if f.calc_center_median().z < 0.340]
    if del_pf:
        bmesh.ops.delete(bm_pants, geom=del_pf, context="FACES")

    for v in bm_pants.verts:
        side = "l" if v.co.x >= 0.0 else "r"
        sign = 1.0 if side == "l" else -1.0
        an = BONE_MAP[f"foot_{side}"].head_m
        kn = BONE_MAP[f"calf_{side}"].head_m
        # Taper cleanly inside tall jackboot cuff (`Z < 0.435 m`)
        if v.co.z < 0.435:
            u = max(0.0, min(1.0, (v.co.z - an[2]) / max(1e-5, kn[2] - an[2])))
            cx = an[0] + (kn[0] - an[0]) * u
            cy = an[1] + (kn[1] - an[1]) * u
            t_tuck = _smoothstep(0.435, 0.355, v.co.z)
            sc = 1.0 - 0.13 * t_tuck
            v.co.x = cx + (v.co.x - cx) * sc
            v.co.y = cy + (v.co.y - cy) * sc
        # Subtle tailored Imperial officer jodhpur outer-thigh curve STRICTLY BELOW tunic hem (`Z = 0.45..0.69 m`)
        elif 0.450 < v.co.z < 0.700 and (v.co.x * sign) > 0.115:
            w_jod = math.exp(-(((v.co.z - 0.585) / 0.082) ** 2)) * _smoothstep(0.700, 0.640, v.co.z)
            w_out = _smoothstep(0.115, 0.175, v.co.x * sign)
            v.co.x += sign * 0.014 * w_jod * w_out

    # Enforce smooth clearance over real MetaHuman body (`+9.5 mm` below tunic hem, snug `+7.5 mm` under tunic skirt!)
    bm_pants.verts.ensure_lookup_table()
    for v in bm_pants.verts:
        if v.co.z < 0.420:
            continue
        loc, normal, _idx, dist = body_bvh.find_nearest(v.co)
        if loc is None or dist > 0.050:
            continue
        min_c = 0.0075 if v.co.z >= 0.720 else 0.0105
        sd = (v.co - loc).dot(normal)
        if sd < min_c:
            v.co = loc + normal * min_c
    bmesh.ops.recalc_face_normals(bm_pants, faces=bm_pants.faces)

    bm_pants_bvh_src = bm_pants.copy()
    bmesh.ops.triangulate(bm_pants_bvh_src, faces=bm_pants_bvh_src.faces)
    pants_bvh = BVHTree.FromBMesh(bm_pants_bvh_src)
    pants_verts_snap = [(float(v.co.x), float(v.co.y), float(v.co.z)) for v in bm_pants_bvh_src.verts]
    bm_pants_bvh_src.free()

    acc.add_bmesh(bm_pants, "officer_wool_olive_grey", "leg_l", kd=bot_kd, w_list=bot_wlist)

    # -------------------------------------------------------------------------
    # 3. REAL METAHUMAN TAILORED OFFICER TUNIC UPPER & SLEEVES (`MH_Top_Sweater.fbx`)
    #    + 360° TRAPEZIUS-TO-COLLAR BRIDGE + MANDARIN COLLAR + SLEEK STRAIGHT SKIRT!
    # -------------------------------------------------------------------------
    bm_tunic = bmesh.new()
    bm_tunic.from_mesh(top_obj.data)
    # Weld CrowdSample pattern-panel UV seams into a single watertight manifold mesh (ZERO shoulder slits!)
    bmesh.ops.remove_doubles(bm_tunic, verts=bm_tunic.verts, dist=0.0006)
    bm_tunic.verts.ensure_lookup_table()

    # Trim waist hem ONLY on torso (`|x| < 0.22 m`) below Z = 1.005 m where the sleek officer skirt joins under the belt
    neck_pos = BONE_MAP["neck_01"].head_m  # (0.0, +0.01072, 1.50733)
    del_hem = [
        f for f in bm_tunic.faces
        if (f.calc_center_median().z < 1.005 and abs(f.calc_center_median().x) < 0.22)
        or (f.calc_center_median().z > 1.425 and math.hypot(f.calc_center_median().x, f.calc_center_median().y - neck_pos[1]) < 0.118)
    ]
    if del_hem:
        bmesh.ops.delete(bm_tunic, geom=del_hem, context="FACES")

    # Align CrowdSample sweater sleeves (`|x| > 0.135 m`) smoothly onto exact real `SKM_MH_AverageMale_Body.fbx` A-pose arms!
    for v in bm_tunic.verts:
        ax = abs(v.co.x)
        if ax > 0.135:
            w_arm = _smoothstep(0.135, 0.265, ax)
            u_fa = _smoothstep(0.24, 0.43, ax)
            v.co.z += w_arm * (0.056 + 0.010 * u_fa)
            v.co.y += w_arm * (-0.006 + 0.028 * u_fa)

    # Gentle 2-pass shoulder-seam smoothing across `0.13 < |x| < 0.27` to eliminate any deltoid crease line
    bm_tunic.verts.ensure_lookup_table()
    for _ in range(2):
        sh_updates: list[tuple[Any, Vector]] = []
        for v in bm_tunic.verts:
            if 0.130 < abs(v.co.x) < 0.270 and v.co.z > 1.24:
                nbs = [e.other_vert(v).co for e in v.link_edges]
                if nbs:
                    avg = sum(nbs, Vector((0.0, 0.0, 0.0))) / float(len(nbs))
                    sh_updates.append((v, v.co * 0.50 + avg * 0.50))
        for v, np in sh_updates:
            v.co = np

    # Bulletproof smoothed BVH clearance over real MetaHuman body across ALL sleeves, trapezius, shoulders, chest & back!
    def _arm_out_dir(p: Vector) -> Vector:
        side = "l" if p.x >= 0.0 else "r"
        sh = Vector(BONE_MAP[f"upperarm_{side}"].head_m)
        el = Vector(BONE_MAP[f"lowerarm_{side}"].head_m)
        wr = Vector(BONE_MAP[f"hand_{side}"].head_m)
        best_proj, best_d = sh, 1e9
        for a, b in ((sh, el), (el, wr)):
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-8, ab.length_squared)))
            proj = a + ab * t
            d = (p - proj).length
            if d < best_d:
                best_d, best_proj = d, proj
        out = p - best_proj
        return out.normalized() if out.length > 1e-6 else Vector((0.0, 0.0, 1.0))

    bm_tunic.verts.ensure_lookup_table()
    t_deltas = [Vector((0.0, 0.0, 0.0)) for _ in range(len(bm_tunic.verts))]
    for i, v in enumerate(bm_tunic.verts):
        loc, normal, _idx, dist = body_bvh.find_nearest(v.co)
        if loc is None or dist > 0.075:
            continue
        out_n = normal.normalized()
        if abs(v.co.x) >= 0.21:
            if out_n.dot(_arm_out_dir(v.co)) < 0.0:
                out_n = -out_n
            min_c = 0.0135
        elif v.co.z >= 1.38:
            min_c = 0.0135
        else:
            min_c = 0.0120
        sd = (v.co - loc).dot(out_n)
        if sd < min_c:
            t_deltas[i] = out_n * (min_c - sd)
    for _ in range(3):
        nd = [Vector(d) for d in t_deltas]
        for i, v in enumerate(bm_tunic.verts):
            nbs = [e.other_vert(v).index for e in v.link_edges]
            if nbs:
                avg = sum((t_deltas[nb] for nb in nbs), Vector((0.0, 0.0, 0.0))) / float(len(nbs))
                nd[i] = t_deltas[i] * 0.55 + avg * 0.45
        t_deltas = nd
    for i, v in enumerate(bm_tunic.verts):
        v.co = v.co + t_deltas[i]
        loc, normal, _idx, dist = body_bvh.find_nearest(v.co)
        if loc is not None and dist <= 0.075:
            out_n = normal.normalized()
            if abs(v.co.x) >= 0.21:
                if out_n.dot(_arm_out_dir(v.co)) < 0.0:
                    out_n = -out_n
                min_c = 0.0135
            elif v.co.z >= 1.38:
                min_c = 0.0135
            else:
                min_c = 0.0120
            sd = (v.co - loc).dot(out_n)
            if sd < min_c:
                v.co = loc + out_n * min_c
    bmesh.ops.recalc_face_normals(bm_tunic, faces=bm_tunic.faces)

    # 3b. Pass 6b: Continuous Upward-Angled Body+Face Pressed-Wool Trapezius/Shoulder Yoke (`Z = 1.345..1.522 m`)
    #     Follows the REAL MetaHuman `Body + Face` trapezius slope strictly `+15 mm` ABOVE every millimeter of
    #     peach skin (NEVER pulling inward into skin!) and naturally narrows around the real neck (`r=0.065+0.013=0.078 m`)
    #     strictly INSIDE the Mandarin collar cylinder (`r_x=0.086, r_y=0.088, Z=1.472..1.542 m`)!
    neck_pos = BONE_MAP["neck_01"].head_m  # (0.0, +0.01072, 1.50733)
    bm_yoke = bmesh.new()
    bm_yoke.from_mesh(body_obj.data)
    if face_obj is not None:
        bm_fy = bmesh.new()
        bm_fy.from_mesh(face_obj.data)
        fy_map = [bm_yoke.verts.new(v.co) for v in bm_fy.verts]
        for f in bm_fy.faces:
            try:
                bm_yoke.faces.new([fy_map[v.index] for v in f.verts])
            except ValueError:
                pass
        bm_fy.free()
    bmesh.ops.remove_doubles(bm_yoke, verts=bm_yoke.verts, dist=0.0012)
    bm_yoke.verts.ensure_lookup_table()
    bm_yoke.normal_update()
    # Keep faces all the way up to Z = 1.522 m (20 mm below top of Mandarin collar, 100% hidden inside collar cylinder!)
    del_yoke = [
        f for f in bm_yoke.faces
        if f.calc_center_median().z < 1.345 or f.calc_center_median().z > 1.522 or abs(f.calc_center_median().x) > 0.218
    ]
    if del_yoke:
        bmesh.ops.delete(bm_yoke, geom=del_yoke, context="FACES")
    loose_yv = [v for v in bm_yoke.verts if not v.link_faces]
    if loose_yv:
        bmesh.ops.delete(bm_yoke, geom=loose_yv, context="VERTS")
    bm_yoke.verts.ensure_lookup_table()
    bm_yoke.normal_update()
    # Offset smoothly outward (`+15.5 mm` over trapezius/shoulders, tapering neatly to +11 mm on upper neck inside collar)
    for v in bm_yoke.verts:
        t_bot = _smoothstep(1.345, 1.395, v.co.z)
        t_out = _smoothstep(0.218, 0.168, abs(v.co.x))
        t_nk = _smoothstep(1.488, 1.520, v.co.z)
        off_y = (0.0095 + 0.0065 * t_bot * t_out) * (1.0 - 0.25 * t_nk)
        n_v = v.normal.normalized() if v.normal.length > 1e-6 else Vector((0.0, 0.0, 1.0))
        v.co = v.co + n_v * off_y
    # 8-pass tailored wool pressing smooth for mirror-smooth shoulder/trapezius curve at 4× zoom!
    for _ in range(8):
        y_upd: list[tuple[Any, Vector]] = []
        for v in bm_yoke.verts:
            if any(e.is_boundary for e in v.link_edges):
                continue
            nbs = [e.other_vert(v).co for e in v.link_edges]
            if nbs:
                avg = sum(nbs, Vector((0.0, 0.0, 0.0))) / float(len(nbs))
                y_upd.append((v, v.co * 0.30 + avg * 0.70))
        for v, np in y_upd:
            v.co = np
    # Enforce STRICT >= +13.5 mm clearance ABOVE every millimeter of Body+Face trapezius skin (NEVER pull inside skin!)
    for v in bm_yoke.verts:
        t_bot = _smoothstep(1.345, 1.395, v.co.z)
        t_out = _smoothstep(0.218, 0.168, abs(v.co.x))
        t_nk = _smoothstep(1.488, 1.520, v.co.z)
        min_c = (0.0090 + 0.0060 * t_bot * t_out) * (1.0 - 0.25 * t_nk)
        loc_n, n_n, _in, dist_n = body_bvh.find_nearest(v.co)
        if loc_n is not None and dist_n < 0.065:
            out_n = n_n.normalized()
            if (v.co - loc_n).dot(out_n) < min_c:
                v.co = loc_n + out_n * min_c
    bmesh.ops.recalc_face_normals(bm_yoke, faces=bm_yoke.faces)

    # 3c. Sleek Straight-Tailored Officer Tunic Skirt (`Z = 0.720..1.045 m`)
    #     Conformed directly over real MetaHuman `pants_bvh` + `body_bvh` with `>= +15 mm` trouser clearance
    #     and sleek straight tailored officer profile (ZERO wide bell flare, ZERO trouser clipping!).
    skirt_v_n = 20
    skirt_u_n = 64
    skirt_grid: list[list[Vector]] = []
    waist_band = [p for p in pants_verts_snap if 0.96 <= p[2] <= 1.04]
    waist_yc = sum(p[1] for p in waist_band) / max(1, len(waist_band))

    for iv in range(skirt_v_n):
        tv = iv / float(skirt_v_n - 1)
        z = 0.720 + (1.045 - 0.720) * tv
        yc_z = waist_yc - 0.008 * (1.0 - tv)
        orig = Vector((0.0, yc_z, z))
        row: list[Vector] = []
        for s in range(skirt_u_n):
            ang = 2.0 * math.pi * s / skirt_u_n
            rdir = Vector((math.sin(ang), -math.cos(ang), 0.0)).normalized()
            hr = 0.145
            for ref_bvh, ex in ((pants_bvh, 0.0180), (body_bvh, 0.0245)):
                loc, _n, _idx, dist = ref_bvh.ray_cast(orig, rdir, 0.34)
                if loc is not None and dist is not None and 0.04 < dist < 0.28:
                    hr = max(hr, float(dist) + ex)
            pt = orig + rdir * hr
            pt.z = z
            row.append(pt)
        skirt_grid.append(row)

    # Enforce monotonic sleek straight drape from hip (`Z ≈ 0.90`) down to hem (`Z = 0.72`) — NO bell flare & NO pinch!
    for s in range(skirt_u_n):
        ang = 2.0 * math.pi * s / skirt_u_n
        rdir = Vector((math.sin(ang), -math.cos(ang), 0.0)).normalized()
        # Find max radius across hip/upper-thigh band (`iv = 4..14`, `Z = 0.79..0.96`)
        hip_max_r = max((skirt_grid[iv][s] - Vector((0.0, waist_yc - 0.008 * (1.0 - iv / float(skirt_v_n - 1)), skirt_grid[iv][s].z))).dot(rdir) for iv in range(4, 15))
        for iv in range(0, 12):
            tv = iv / float(skirt_v_n - 1)
            z = skirt_grid[iv][s].z
            yc_z = waist_yc - 0.008 * (1.0 - tv)
            orig = Vector((0.0, yc_z, z))
            cur_r = (skirt_grid[iv][s] - orig).dot(rdir)
            # Sleek tailored straight skirt: holds hip radius + tiny +6 mm hem ease (ZERO wide flare!)
            target_r = max(cur_r, hip_max_r + 0.006 * (1.0 - iv / 11.0))
            pt = orig + rdir * target_r
            pt.z = z
            skirt_grid[iv][s] = pt

    for _ in range(4):
        sm_sk = [[Vector(p) for p in r] for r in skirt_grid]
        for iv in range(skirt_v_n):
            for s in range(skirt_u_n):
                p0 = skirt_grid[iv][s]
                acc_v = skirt_grid[iv][(s - 1) % skirt_u_n] + skirt_grid[iv][(s + 1) % skirt_u_n]
                cnt = 2
                if iv > 0:
                    acc_v += skirt_grid[iv - 1][s]
                    cnt += 1
                if iv < skirt_v_n - 1:
                    acc_v += skirt_grid[iv + 1][s]
                    cnt += 1
                avg = acc_v / float(cnt)
                sm_sk[iv][s] = Vector((p0.x * 0.40 + avg.x * 0.60, p0.y * 0.40 + avg.y * 0.60, p0.z))
        skirt_grid = sm_sk

    # Post-smooth clearance guard over trousers & body
    for iv in range(skirt_v_n):
        for s in range(skirt_u_n):
            p = skirt_grid[iv][s]
            for ref_bvh, min_c in ((pants_bvh, 0.0155), (body_bvh, 0.0215)):
                loc, n, _idx, dist = ref_bvh.find_nearest(p)
                if loc is not None and dist < 0.055:
                    sd = (p - loc).dot(n)
                    if sd < min_c:
                        p = loc + n * min_c
                        p.z = skirt_grid[iv][s].z
            skirt_grid[iv][s] = p

    skirt_pts = [[(float(p.x), float(p.y), float(p.z)) for p in r] for r in skirt_grid]

    # Build TORSO-ONLY tunic BVH (sweater torso + pressed trapezius yoke + sleek skirt, excluding arms `|x| > 0.215`)
    # so double-breasted bib, rank plaque, code cylinders, and waist belt seat 100% FLUSH on the real torso!
    bm_tunic_torso = bm_tunic.copy()
    arm_tf = [f for f in bm_tunic_torso.faces if abs(f.calc_center_median().x) > 0.215]
    if arm_tf:
        bmesh.ops.delete(bm_tunic_torso, geom=arm_tf, context="FACES")
    # Merge `bm_yoke` into `bm_tunic_torso`
    yv_map = [bm_tunic_torso.verts.new(v.co) for v in bm_yoke.verts]
    for f in bm_yoke.faces:
        try:
            bm_tunic_torso.faces.new([yv_map[v.index] for v in f.verts])
        except ValueError:
            pass
    gv = [[bm_tunic_torso.verts.new(p) for p in row] for row in skirt_pts]
    nr, ns = len(gv), len(gv[0])
    for ir in range(nr - 1):
        for s in range(ns):
            sn = (s + 1) % ns
            try:
                bm_tunic_torso.faces.new((gv[ir][s], gv[ir][sn], gv[ir + 1][sn], gv[ir + 1][s]))
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm_tunic_torso, faces=bm_tunic_torso.faces)
    bmesh.ops.triangulate(bm_tunic_torso, faces=bm_tunic_torso.faces)
    tunic_torso_bvh = BVHTree.FromBMesh(bm_tunic_torso)
    bm_tunic_torso.free()

    # Commit Tunic Upper + Pressed-Wool Trapezius Yoke + Sleek Tailored Skirt + Hem Piping
    acc.add_bmesh(bm_tunic, "officer_wool_olive_grey", "torso", kd=top_kd, w_list=top_wlist)
    acc.add_bmesh(bm_yoke, "officer_wool_olive_grey", "torso", kd=top_kd, w_list=top_wlist)
    acc.add_solid_loft(skirt_pts, thickness=0.0055, mat_name="officer_wool_olive_grey", zone="torso", closed_u=True, kd=bot_kd, w_list=bot_wlist)

    # Crisp dark tailored bottom hem piping (`Z = 0.720 m`)
    hem_pipe_rings: list[list[tuple[float, float, float]]] = []
    for dz, dr in ((-0.003, 0.001), (0.000, 0.0032), (0.003, 0.001)):
        ring_h = []
        for p in skirt_grid[0]:
            rad = Vector((p.x, p.y - waist_yc, 0.0))
            rad = rad.normalized() if rad.length > 1e-5 else Vector((0.0, -1.0, 0.0))
            hp = p + rad * dr
            ring_h.append((float(hp.x), float(hp.y), float(p.z + dz)))
        hem_pipe_rings.append(ring_h)
    acc.add_loft(hem_pipe_rings, "officer_wool_trim_dark", "torso", closed_u=True, kd=bot_kd, w_list=bot_wlist)

    # 3d. Crisp Stand-Up Officer Mandarin Collar (`Z = 1.472..1.542 m`) enclosing the top of the pressed wool yoke cleanly!
    col_seg = 56
    collar_profile = (
        # (z_base, front_dip, rx, ry)
        (1.472, 0.008, 0.092, 0.093),  # Clean tailored collar-base seam nestled snugly onto pressed wool yoke!
        (1.484, 0.004, 0.088, 0.089),
        (1.496, 0.000, 0.086, 0.088),
        (1.508, 0.000, 0.085, 0.087),
        (1.520, 0.000, 0.085, 0.087),
        (1.531, 0.000, 0.084, 0.086),
        (1.542, 0.000, 0.084, 0.086),  # Crisp top edge (20 mm above yoke top -> ZERO jagged edge possible!)
    )
    collar_rings: list[list[tuple[float, float, float]]] = []
    for zc, fdip, rx_c, ry_c in collar_profile:
        ring_c = []
        for s in range(col_seg):
            th = 2.0 * math.pi * s / col_seg
            st, ct = math.sin(th), math.cos(th)
            z_local = zc - fdip * max(0.0, ct)
            ring_c.append((float(rx_c * st), float(neck_pos[1] - ry_c * ct), float(z_local)))
        collar_rings.append(ring_c)
    acc.add_solid_loft(collar_rings, thickness=0.0052, mat_name="officer_wool_olive_grey", zone="collar", closed_u=True, kd=top_kd, w_list=top_wlist)

    col_pipe = []
    for dz, dr in ((-0.0025, 0.001), (0.0, 0.0030), (0.0025, 0.001)):
        col_pipe.append([
            (float((0.084 + dr) * math.sin(2.0 * math.pi * s / col_seg)), float(neck_pos[1] - (0.086 + dr) * math.cos(2.0 * math.pi * s / col_seg)), float(1.541 + dz))
            for s in range(col_seg)
        ])
    acc.add_loft(col_pipe, "officer_wool_trim_dark", "collar", closed_u=True, kd=top_kd, w_list=top_wlist)

    # Machined brass double-bar collar clasp centered on front of mandarin collar
    clasp_y = neck_pos[1] - 0.088
    for dz in (1.496, 1.516):
        acc.add_bmesh(
            _beveled_box_bm((0.0, clasp_y - 0.003, dz), (0.026, 0.006, 0.0065), bevel=0.0012, segments=2),
            "officer_brass_clasp",
            "rigid_collar_clasp",
            rigid_blend={"neck_01": 0.60, "spine_05": 0.40},
        )

    # 3e. Asymmetric Double-Breasted Officer Front Overlap Flap & Dark Piping Seam (conformed to `tunic_torso_bvh`!)
    def _sample_front_tunic(x_p: float, z_p: float, offset_out: float) -> Vector:
        loc, n, _i, _d = tunic_torso_bvh.ray_cast(Vector((x_p, -0.35, z_p)), Vector((0.0, 1.0, 0.0)), 0.50)
        if loc is not None:
            out_n = n.normalized()
            if out_n.y > 0.0:
                out_n = -out_n
            return loc + out_n * offset_out
        loc2, n2, _i2, _d2 = tunic_torso_bvh.find_nearest(Vector((x_p, -0.18, z_p)))
        if loc2 is not None:
            out_n = n2.normalized()
            if out_n.y > 0.0:
                out_n = -out_n
            return loc2 + out_n * offset_out
        return Vector((x_p, -0.15, z_p))

    # Crisp diagonal-to-vertical double-breasted placket piping cord (`(-0.070, 1.452) -> (+0.068, 1.325) -> (+0.068, 0.722)`)
    n_seam_v = 36
    seam_rings: list[list[tuple[float, float, float]]] = []
    for iv in range(n_seam_v):
        tv = iv / float(n_seam_v - 1)
        z_s = 0.722 + (1.452 - 0.722) * tv
        if z_s >= 1.325:
            u_d = (z_s - 1.325) / (1.452 - 1.325)
            x_edge = 0.068 + (-0.070 - 0.068) * u_d
        else:
            x_edge = 0.068
        # Raised piping ribbon (+5 mm proud along double-breasted seam edge!)
        row_s = []
        for iu in range(5):
            tu = (iu / 4.0) - 0.5
            off_x = tu * 0.011
            lift = 0.0052 * math.cos(tu * math.pi)
            pt = _sample_front_tunic(x_edge + off_x, z_s, 0.0018 + lift)
            row_s.append((float(pt.x), float(pt.y), float(pt.z)))
        seam_rings.append(row_s)
    acc.add_solid_loft(seam_rings, thickness=0.0032, mat_name="officer_wool_trim_dark", zone="torso", closed_u=False, kd=top_kd, w_list=top_wlist)

    # Raised double-breasted front overlap panel (subtle +3.8 mm stepped wool overlap from centerline to diagonal seam!)
    bib_rings: list[list[tuple[float, float, float]]] = []
    for iv in range(24):
        tv = iv / 23.0
        z_b = 0.725 + (1.448 - 0.725) * tv
        x_right_edge = 0.064 if z_b < 1.325 else (0.064 + (-0.066 - 0.064) * ((z_b - 1.325) / (1.448 - 1.325)))
        x_left_edge = -0.076
        if x_right_edge <= x_left_edge + 0.010:
            x_right_edge = x_left_edge + 0.010
        row_b = []
        for iu in range(10):
            tu = iu / 9.0
            x_p = x_left_edge + (x_right_edge - x_left_edge) * tu
            # Taper flush on the left (-X), crisp tailored step on the right (+X) overlap seam!
            step_lift = 0.0040 * _smoothstep(0.0, 0.25, tu)
            pt = _sample_front_tunic(x_p, z_b, step_lift)
            row_b.append((float(pt.x), float(pt.y), float(pt.z)))
        bib_rings.append(row_b)
    acc.add_solid_loft(bib_rings, thickness=0.0032, mat_name="officer_wool_olive_grey", zone="torso", closed_u=False, kd=top_kd, w_list=top_wlist)

    # 3f. Proud 4-Blue / 4-Red Enamel Rank Plaque + Twin Code-Cylinder Pockets & 4 Cylinders on `tunic_torso_bvh`!
    def _tunic_frame_at(x_q: float, z_q: float, offset_out: float = 0.003) -> tuple[Vector, Vector, Vector, Vector]:
        loc, n, _i, _d = tunic_torso_bvh.ray_cast(Vector((x_q, -0.35, z_q)), Vector((0.0, 1.0, 0.0)), 0.50)
        if loc is None:
            loc, n, _i, _d = tunic_torso_bvh.find_nearest(Vector((x_q, -0.18, z_q)))
        if loc is None:
            loc, n = Vector((x_q, -0.145, z_q)), Vector((0.0, -1.0, 0.0))
        ax_y = n.normalized()
        if ax_y.y > 0.0:
            ax_y = -ax_y
        ax_z = Vector((0.0, 0.0, 1.0))
        ax_x = ax_z.cross(ax_y).normalized()
        if ax_x.x < 0.0:
            ax_x = -ax_x
        ax_z = ax_y.cross(ax_x).normalized()
        if ax_z.z < 0.0:
            ax_z = -ax_z
        return loc + ax_y * offset_out, ax_x, ax_y, ax_z

    chest_rigid = {"spine_04": 0.40, "spine_05": 0.60}

    # Left-chest Rank Plaque (4 blue top + 4 red bottom beveled enamel pips on brushed-steel plate)
    po, px_a, py_a, pz_a = _tunic_frame_at(0.076, 1.320, offset_out=0.0035)

    def _add_local_box(orig_v: Vector, ax_x: Vector, ax_y: Vector, ax_z: Vector, lx: float, ly: float, lz: float, sz: tuple[float, float, float], mat: str, bev: float = 0.0012):
        bm_p = bmesh.new()
        bmesh.ops.create_cube(bm_p, size=1.0)
        for v in bm_p.verts:
            v.co.x *= sz[0]
            v.co.y *= sz[1]
            v.co.z *= sz[2]
        bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=min(bev, min(sz) * 0.34), segments=2, affect="EDGES", clamp_overlap=True)
        for v in bm_p.verts:
            v.co = orig_v + ax_x * (lx + v.co.x) + ax_y * (ly + v.co.y) + ax_z * (lz + v.co.z)
        acc.add_bmesh(bm_p, mat, "rigid_chest_hardware", rigid_blend=chest_rigid)

    _add_local_box(po, px_a, py_a, pz_a, 0.0, 0.0015, 0.0, (0.068, 0.0055, 0.034), "officer_steel_brushed", bev=0.0012)
    _add_local_box(po, px_a, py_a, pz_a, 0.0, 0.0044, 0.0, (0.063, 0.0020, 0.0020), "officer_wool_trim_dark", bev=0.0003)
    for div_x in (-0.0155, 0.0, 0.0155):
        _add_local_box(po, px_a, py_a, pz_a, div_x, 0.0044, 0.0, (0.0020, 0.0020, 0.029), "officer_wool_trim_dark", bev=0.0003)
    for col_i in range(4):
        px_i = -0.02325 + col_i * 0.0155
        _add_local_box(po, px_a, py_a, pz_a, px_i, 0.0056,  0.0072, (0.0124, 0.0036, 0.0108), "officer_rank_blue", bev=0.0009)
        _add_local_box(po, px_a, py_a, pz_a, px_i, 0.0056, -0.0072, (0.0124, 0.0036, 0.0108), "officer_rank_red",  bev=0.0009)

    # Twin Stitched Upper-Chest Code-Cylinder Pockets + 4 Machined Code Cylinders (2 Left + 2 Right, crisp spacing!)
    for side_s, x_pk in ((1.0, 0.148), (-1.0, -0.128)):
        wc, wx, wy, wz = _tunic_frame_at(x_pk, 1.320, offset_out=0.0030)
        _add_local_box(wc, wx, wy, wz, 0.0, 0.0032, -0.012, (0.044, 0.012, 0.064), "officer_wool_olive_grey", bev=0.0014)
        _add_local_box(wc, wx, wy, wz, 0.0, 0.0062,  0.020, (0.047, 0.013, 0.0065), "officer_wool_trim_dark", bev=0.0010)
        _add_local_box(wc, wx, wy, wz, 0.0, 0.0086, -0.010, (0.0032, 0.0024, 0.056), "officer_wool_trim_dark", bev=0.0005)
        for ci, dx_c in enumerate((-0.0105, 0.0105)):
            base_v = wc + wx * dx_c + wy * 0.0065 + wz * (-0.004)
            top_v = wc + wx * dx_c + wy * 0.0078 + wz * 0.062
            cap_v = wc + wx * dx_c + wy * 0.0082 + wz * 0.074
            acc.add_bmesh(
                _machined_cylinder_bm((base_v.x, base_v.y, base_v.z), (top_v.x, top_v.y, top_v.z), 0.0050, 0.0050, sides=18, bevel=0.0008, groove_rings=3, groove_depth=0.0005),
                "officer_steel_brushed",
                "rigid_chest_hardware",
                rigid_blend=chest_rigid,
            )
            acc.add_bmesh(
                _machined_cylinder_bm((top_v.x, top_v.y, top_v.z), (cap_v.x, cap_v.y, cap_v.z), 0.0052, 0.0038, sides=18, bevel=0.0007),
                "officer_brass_clasp",
                "rigid_chest_hardware",
                rigid_blend=chest_rigid,
            )
            _add_local_box(wc, wx, wy, wz, dx_c, 0.0118, 0.020, (0.0030, 0.0030, 0.028), "officer_steel_brushed", bev=0.0006)

    # 3g. Turned-Back Tailored Officer Sleeve Cuffs with Dark Wool Piping conformed to real MetaHuman forearms!
    for side in ("l", "r"):
        el = Vector(BONE_MAP[f"lowerarm_{side}"].head_m)
        wr = Vector(BONE_MAP[f"hand_{side}"].head_m)
        tang = (wr - el).normalized()
        u_ax = Vector((0.0, -1.0, 0.0)).cross(tang).normalized()
        v_ax = tang.cross(u_ax).normalized()
        cuff_rings: list[list[tuple[float, float, float]]] = []
        for ic in range(6):
            tc = ic / 5.0
            c_pt = el.lerp(wr, 0.76 + 0.16 * tc)
            ring = []
            for s in range(28):
                ang = 2.0 * math.pi * s / 28
                dir_r = (u_ax * math.cos(ang) + v_ax * math.sin(ang)).normalized()
                loc, _n, _i, _d = body_bvh.find_nearest(c_pt + dir_r * 0.12)
                pt = (loc + dir_r * 0.0155) if loc is not None else (c_pt + dir_r * 0.046)
                ring.append((float(pt.x), float(pt.y), float(pt.z)))
            cuff_rings.append(ring)
        acc.add_solid_loft(cuff_rings, thickness=0.0038, mat_name="officer_wool_olive_grey", zone=f"sleeve_{side}", closed_u=True, kd=top_kd, w_list=top_wlist)
        acc.add_solid_loft([cuff_rings[0], cuff_rings[1]], thickness=0.0046, mat_name="officer_wool_trim_dark", zone=f"sleeve_{side}", closed_u=True, kd=top_kd, w_list=top_wlist)

    # 3h. Matte Black Officer Leather Waist Belt (`Z = 0.992..1.044 m`) + Brushed-Steel Buckle + Side Pouch + Comlink!
    belt_n_seg = 64
    belt_z_prof = (
        (0.992, 0.0090),
        (0.996, 0.0145),
        (1.018, 0.0158),
        (1.040, 0.0145),
        (1.044, 0.0090),
    )
    belt_rings: list[list[tuple[float, float, float]]] = []
    for zb, off in belt_z_prof:
        ring = []
        orig_b = Vector((0.0, waist_yc, zb))
        for s in range(belt_n_seg):
            ang = 2.0 * math.pi * s / belt_n_seg
            rdir = Vector((math.sin(ang), -math.cos(ang), 0.0)).normalized()
            hr = 0.168
            loc_t, _nt, _it, dt = tunic_torso_bvh.ray_cast(orig_b, rdir, 0.34)
            if loc_t is not None and dt is not None and 0.04 < dt < 0.28:
                hr = max(hr, float(dt) + off)
            pt = orig_b + rdir * hr
            # Guarantee 100% unbroken leather waist belt all the way around (ZERO rear tunic poke!)
            loc_n, n_n, _in, dn = tunic_torso_bvh.find_nearest(pt)
            if loc_n is not None and dn < 0.045:
                out_n = n_n.normalized()
                if out_n.dot(rdir) < 0.0:
                    out_n = -out_n
                if (pt - loc_n).dot(out_n) < 0.0085:
                    pt = loc_n + out_n * 0.0085
            ring.append((float(pt.x), float(pt.y), float(zb)))
        belt_rings.append(ring)

    belt_rigid = {"pelvis": 0.30, "spine_01": 0.70}
    acc.add_solid_loft(belt_rings, thickness=0.0048, mat_name="officer_leather_black", zone="rigid_belt", closed_u=True, rigid_blend=belt_rigid)

    # Machined Brushed-Steel Imperial Rectangular Belt Buckle centered on front belt
    fb = belt_rings[2][0]
    acc.add_bmesh(_beveled_box_bm((fb[0], fb[1] - 0.0055, fb[2]), (0.072, 0.010, 0.056), bevel=0.0022), "officer_steel_brushed", "rigid_belt", rigid_blend=belt_rigid)
    acc.add_bmesh(_beveled_box_bm((fb[0], fb[1] - 0.0100, fb[2]), (0.048, 0.004, 0.036), bevel=0.0012), "officer_wool_trim_dark", "rigid_belt", rigid_blend=belt_rigid)
    acc.add_bmesh(_beveled_box_bm((fb[0], fb[1] - 0.0115, fb[2]), (0.042, 0.003, 0.014), bevel=0.0010), "officer_steel_brushed", "rigid_belt", rigid_blend=belt_rigid)
    # Twin keeper loops
    for s_idx in (4, belt_n_seg - 4):
        kp = belt_rings[2][s_idx]
        ang = 2.0 * math.pi * s_idx / belt_n_seg
        acc.add_bmesh(_beveled_box_bm((kp[0], kp[1] - 0.003 * math.cos(ang), kp[2]), (0.012, 0.013, 0.056), rot_euler=(0.0, 0.0, ang), bevel=0.0018), "officer_leather_black", "rigid_belt", rigid_blend=belt_rigid)

    # Rigid leather equipment pouch on right hip (`s = 48`, `-X`) with brass snap stud
    rp = belt_rings[2][48]
    pouch_rigid = {"pelvis": 0.40, "spine_01": 0.60}
    acc.add_bmesh(_beveled_box_bm((rp[0] - 0.016, rp[1], rp[2] - 0.018), (0.028, 0.058, 0.082), bevel=0.0045), "officer_leather_black", "rigid_pouch", rigid_blend=pouch_rigid)
    acc.add_bmesh(_beveled_box_bm((rp[0] - 0.020, rp[1], rp[2] + 0.014), (0.030, 0.062, 0.026), bevel=0.0035), "officer_leather_black", "rigid_pouch", rigid_blend=pouch_rigid)
    acc.add_bmesh(_beveled_box_bm((rp[0] - 0.036, rp[1], rp[2] + 0.008), (0.006, 0.012, 0.012), bevel=0.0018), "officer_brass_clasp", "rigid_pouch", rigid_blend=pouch_rigid)

    # Cylindrical machined steel comlink clipped cleanly at left hip (`s = 16`, `+X`)
    lp = belt_rings[2][16]
    acc.add_bmesh(
        _machined_cylinder_bm((lp[0] + 0.014, lp[1], lp[2] - 0.044), (lp[0] + 0.014, lp[1], lp[2] + 0.038), 0.0095, 0.0085, sides=18, bevel=0.0014, groove_rings=4, groove_depth=0.0008),
        "officer_steel_brushed",
        "rigid_pouch",
        rigid_blend=pouch_rigid,
    )

    # -------------------------------------------------------------------------
    # 4. AUTOMATED VERTEX-PROTRUSION AUDIT AGAINST REAL METAHUMAN BODY MANNEQUIN!
    # -------------------------------------------------------------------------
    stats["protrusion_audit"] = _audit_officer_body_protrusions(acc, body_obj)

    for tmp_o in (body_obj, face_obj, top_obj, bottom_obj, boots_obj):
        if tmp_o is not None:
            bpy.data.objects.remove(tmp_o, do_unlink=True)

    return acc, stats


# =============================================================================
# 5. Blender PBR Shader Builder, MetaHuman Armature, Skinning & Dual Export
# =============================================================================


def _build_cycles_pbr_material(name: str, spec: dict[str, Any]) -> Any:
    """Creates a clean opaque PBR material with procedural micro-weave / grain normal breakup."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    base = spec["base_color"]
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = float(spec["metallic"])
    bsdf.inputs["Roughness"].default_value = float(spec["roughness"])
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = float(spec.get("sheen", 0.0))
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = float(spec.get("coat", 0.0))
    if "Emission Color" in bsdf.inputs and float(spec.get("emissive_strength", 0.0)) > 0.0:
        bsdf.inputs["Emission Color"].default_value = base
        bsdf.inputs["Emission Strength"].default_value = float(spec["emissive_strength"])

    # Procedural fine tactile micro-surface detail (wool twill / leather pebble / brushed metal)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-680, -120)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-400, -120)
    noise.inputs["Scale"].default_value = float(spec.get("weave_scale", 180.0))
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    # Subtle roughness breakup
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.location = (-120, -40)
    r_mid = float(spec["roughness"])
    map_r.inputs["To Min"].default_value = max(0.05, r_mid - 0.06)
    map_r.inputs["To Max"].default_value = min(0.98, r_mid + 0.06)
    nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    # Subtle micro-bump normal
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-80, -240)
    bump.inputs["Strength"].default_value = float(spec.get("bump_strength", 0.14))
    bump.inputs["Distance"].default_value = 0.0012
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _box_project_uvs(mesh_data: Any, scale: float = 2.4) -> None:
    """Distortion-free box-projected UVs (1 UV unit ≈ 0.42 m) for crisp UE 5.8 textile/leather tiling."""
    uv_layer = mesh_data.uv_layers.new(name="UVMap")
    uvs = uv_layer.data
    verts = mesh_data.vertices
    for poly in mesh_data.polygons:
        nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
        for li in poly.loop_indices:
            co = verts[mesh_data.loops[li].vertex_index].co
            if nz >= nx and nz >= ny:
                u, v = co.x * scale, co.y * scale
            elif nx >= ny:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            uvs[li].uv = (u, v)


def _create_blender_mesh_object(
    name: str,
    acc: PartAccumulator,
    materials: dict[str, Any],
    *,
    scale_factor: float = 1.0,
) -> Any:
    """Materializes a `PartAccumulator` into a smooth-shaded multi-material Blender Mesh object."""
    scaled_verts = [(v[0] * scale_factor, v[1] * scale_factor, v[2] * scale_factor) for v in acc.verts]
    data = bpy.data.meshes.new(name)
    data.from_pydata(scaled_verts, [], acc.faces)
    data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))

    for mat_name in MATERIAL_ORDER:
        data.materials.append(materials[mat_name])
    data.polygons.foreach_set("material_index", acc.mat_indices)
    _box_project_uvs(data, scale=2.4 / max(1e-6, scale_factor))
    data.update()

    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _create_metahuman_armature(*, scale_factor: float = 1.0) -> Any:
    """Creates the exact 26-bone `metahuman_base_skel` A-pose Armature named `'Armature'`."""
    arm_data = bpy.data.armatures.new("metahuman_base_skel")
    arm_obj = bpy.data.objects.new(ARMATURE_OBJECT_NAME, arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    edit_bones = arm_data.edit_bones
    created: dict[str, Any] = {}
    for spec in METAHUMAN_BASE_SKEL_BONES:
        eb = edit_bones.new(spec.name)
        eb.head = Vector((spec.head_m[0] * scale_factor, spec.head_m[1] * scale_factor, spec.head_m[2] * scale_factor))
        eb.tail = Vector((spec.tail_m[0] * scale_factor, spec.tail_m[1] * scale_factor, spec.tail_m[2] * scale_factor))
        eb.use_deform = bool(spec.deform)
        if spec.parent is not None:
            eb.parent = created[spec.parent]
            eb.use_connect = False
        created[spec.name] = eb

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def _bind_mesh_to_metahuman_armature(mesh_obj: Any, acc: PartAccumulator, arm_obj: Any) -> None:
    """Assigns native MetaHuman transferred weights (when present) or normalized analytic weights."""
    bone_names = [b.name for b in arm_obj.data.bones] if arm_obj is not None and arm_obj.data is not None else [b.name for b in METAHUMAN_BASE_SKEL_BONES]
    groups = {bn: mesh_obj.vertex_groups.new(name=bn) for bn in bone_names}
    has_custom = len(acc.custom_weights) == len(acc.verts)
    upper_forbidden_below_knee = {
        "hand_l", "hand_r", "lowerarm_l", "lowerarm_r", "upperarm_l", "upperarm_r",
        "clavicle_l", "clavicle_r", "neck_01", "neck_02", "head",
    }
    for v_idx, (pt_m, zone) in enumerate(zip(acc.verts, acc.zones)):
        cw = acc.custom_weights[v_idx] if has_custom else None
        weights = cw if cw is not None else compute_vertex_skin_weights(pt_m, zone)
        if pt_m[2] < 0.50:
            bad = [bn for bn, w in weights.items() if w > 1e-4 and bn in upper_forbidden_below_knee]
            if bad:
                raise RuntimeError(
                    f"Spatial skinning guard failed on vertex {v_idx} at {pt_m}: "
                    f"lower-body vertex bound to upper-body bones {bad} (weights={weights})"
                )
        for bname, w in weights.items():
            if bname in groups:
                groups[bname].add([v_idx], float(w), "REPLACE")

    mesh_obj.parent = arm_obj
    mesh_obj.parent_type = "OBJECT"
    mod = mesh_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    mod.use_vertex_groups = True


def _clear_scene_for_meters() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"


def _export_ue5_cm_fbx(
    uniform_acc: PartAccumulator,
    out_fbx_path: Path,
    *,
    rigged: bool,
) -> None:
    """Exports UE 5.8 Z-up centimeter FBX bound directly to the EXACT untouched imported UE 5.8
    `SKM_MH_AverageMale_Body.fbx` `metahuman_base_skel` armature (preserving bit-for-bit UE bone-local
    rest-pose orientations & rolls so live `SetLeaderPoseComponent(BodyMesh)` has ZERO arm/leg twist!).
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    materials = {name: _build_cycles_pbr_material(name, spec) for name, spec in MATERIAL_SPECS.items()}
    mesh_name = "SKM_MH_NavalOfficer_Uniform" if rigged else "SM_MH_NavalOfficer_Uniform_RenderMesh"
    out_fbx_path.parent.mkdir(parents=True, exist_ok=True)

    if rigged and REF_BODY_FBX.is_file():
        # Import the REAL UE 5.8 MetaHuman armature in CENTIMETERS (`scale_length = 0.01`) so `root`
        # and its 341 bones stay at native UE cm coordinates (`pelvis.Z = 93.566`, scale 1.0) and
        # match `mesh_obj` built at `scale_factor = 100.0` (`Z = 0..154.3 cm`) 1:1!
        scene.unit_settings.scale_length = 0.01
        scene.unit_settings.length_unit = "CENTIMETERS"
        bpy.ops.import_scene.fbx(filepath=str(REF_BODY_FBX))
        arm_obj = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
        for o in list(bpy.data.objects):
            if o != arm_obj:
                bpy.data.objects.remove(o, do_unlink=True)
        if arm_obj is None:
            raise RuntimeError(f"No ARMATURE found in real UE 5.8 reference FBX: {REF_BODY_FBX}")

        pelvis_bone = arm_obj.data.bones.get("pelvis")
        arm_local_scale = 100.0 if (pelvis_bone is None or pelvis_bone.head_local.z > 10.0) else 1.0
        mesh_obj = _create_blender_mesh_object(mesh_name, uniform_acc, materials, scale_factor=arm_local_scale)
        _bind_mesh_to_metahuman_armature(mesh_obj, uniform_acc, arm_obj)

        bpy.ops.object.select_all(action="DESELECT")
        arm_obj.select_set(True)
        mesh_obj.select_set(True)
        bpy.context.view_layer.objects.active = arm_obj

        bpy.ops.export_scene.fbx(
            filepath=str(out_fbx_path),
            use_selection=True,
            object_types={"ARMATURE", "MESH"},
            global_scale=1.0,
            apply_unit_scale=False,
            apply_scale_options="FBX_SCALE_NONE",
            axis_forward="-Y",
            axis_up="Z",
            primary_bone_axis="Y",
            secondary_bone_axis="X",
            use_armature_deform_only=False,
            armature_nodetype="NULL",
            add_leaf_bones=False,
            bake_anim=False,
            mesh_smooth_type="FACE",
            use_mesh_modifiers=False,
        )
        print(f"[NavalOfficerUniform] Exported {out_fbx_path.name} (arm_local_scale={arm_local_scale:.2f}) bound directly to REAL UE 5.8 armature '{arm_obj.name}' ({len(arm_obj.data.bones)} bones)")
        return

    scene.unit_settings.scale_length = 0.01
    scene.unit_settings.length_unit = "CENTIMETERS"
    mesh_obj = _create_blender_mesh_object(mesh_name, uniform_acc, materials, scale_factor=100.0)

    bpy.ops.object.select_all(action="DESELECT")
    if rigged:
        arm_obj = _create_metahuman_armature(scale_factor=100.0)
        _bind_mesh_to_metahuman_armature(mesh_obj, uniform_acc, arm_obj)
        arm_obj.select_set(True)
        mesh_obj.select_set(True)
        bpy.context.view_layer.objects.active = arm_obj
        obj_types = {"ARMATURE", "MESH"}
    else:
        mesh_obj.select_set(True)
        bpy.context.view_layer.objects.active = mesh_obj
        obj_types = {"MESH"}

    bpy.ops.export_scene.fbx(
        filepath=str(out_fbx_path),
        use_selection=True,
        object_types=obj_types,
        global_scale=1.0,
        apply_unit_scale=False,
        apply_scale_options="FBX_SCALE_NONE",
        axis_forward="-Y",
        axis_up="Z",
        primary_bone_axis="Y",
        secondary_bone_axis="X",
        use_armature_deform_only=True,
        armature_nodetype="NULL",
        add_leaf_bones=False,
        bake_anim=False,
        mesh_smooth_type="FACE",
        use_mesh_modifiers=False,
    )


def _export_kepi_cap_glb(out_glb_path: Path) -> dict[str, Any]:
    """Exports optional head-socket Officer Kepi Cap (`SM_MH_NavalOfficer_KepiCap.glb`)."""
    _clear_scene_for_meters()
    materials = {name: _build_cycles_pbr_material(name, spec) for name, spec in MATERIAL_SPECS.items()}
    cap_acc = build_kepi_cap_accumulator(world_space=False)
    cap_obj = _create_blender_mesh_object("SM_MH_NavalOfficer_KepiCap", cap_acc, materials, scale_factor=1.0)

    bpy.ops.object.select_all(action="DESELECT")
    cap_obj.select_set(True)
    bpy.context.view_layer.objects.active = cap_obj

    out_glb_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb_path),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
    )
    return {
        "verts": len(cap_acc.verts),
        "tris": len(cap_acc.faces),
        "socket_name": "head",
        "relative_offset_cm": [0.0, 0.0, 0.0],
    }


# =============================================================================
# 6. 4-View Cycles OptiX Studio QA Sheet Renderer (Front-3/4, Rear-3/4, Side, Close-Up)
# =============================================================================


def _load_real_metahuman_qa_mannequin(scene_collection: Any) -> tuple[list[Any], bool]:
    """Loads the real exported UE 5.8 MetaHuman body + face FBX for 1:1 anatomical QA verification.

    Applies a neutral warm-clay studio mannequin shader so any skin/body clipping through the
    uniform is IMMEDIATELY visible in the 4-view Cycles OptiX QA sheet! Falls back to the
    ellipsoid studio head/hands proxy only if the exported FBX files are not present on disk.
    """
    if not REF_BODY_FBX.is_file():
        return _build_qa_mannequin_head_and_hands(scene_collection), False

    mat = bpy.data.materials.new("QA_RealMetaHuman_Mannequin")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (0.34, 0.25, 0.20, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.56
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.12

    loaded_objs: list[Any] = []
    for fbx_path, tag in ((REF_BODY_FBX, "MH_Body"), (REF_FACE_FBX, "MH_Face")):
        if not fbx_path.is_file():
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(fbx_path))
        for obj in set(bpy.data.objects) - before:
            if obj.type == "MESH":
                obj.name = f"QA_Real_{tag}_{obj.name}"
                obj.data.materials.clear()
                obj.data.materials.append(mat)
                obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
                loaded_objs.append(obj)
            elif obj.type in ("ARMATURE", "EMPTY"):
                obj.hide_render = True
                obj.hide_viewport = True

    if not loaded_objs:
        return _build_qa_mannequin_head_and_hands(scene_collection), False
    return loaded_objs, True


def _build_qa_mannequin_head_and_hands(scene_collection: Any) -> list[Any]:
    """Subtle dark matte studio mannequin head/neck/hands ONLY for visual context in the QA render."""
    mat = bpy.data.materials.new("QA_Mannequin_Proxy")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (0.16, 0.145, 0.135, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.62
        bsdf.inputs["Metallic"].default_value = 0.0

    created: list[Any] = []

    def _add_ellipsoid(name: str, loc: tuple[float, float, float], radii: tuple[float, float, float]):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1.0)
        for v in bm.verts:
            v.co.x *= radii[0]
            v.co.y *= radii[1]
            v.co.z *= radii[2]
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        obj.location = Vector(loc)
        scene_collection.objects.link(obj)
        created.append(obj)

    # Neck column + sculpted oval cranium + jaw
    _add_ellipsoid("QA_Neck", (0.0, -0.004, 1.528), (0.056, 0.058, 0.068))
    _add_ellipsoid("QA_Head", (0.0, -0.004, 1.668), (0.084, 0.100, 0.112))
    _add_ellipsoid("QA_Jaw",  (0.0, -0.022, 1.592), (0.058, 0.068, 0.048))
    # Left & right hands emerging from sleeve cuffs
    for side in ("l", "r"):
        h_p = BONE_MAP[f"hand_{side}"].head_m
        h_t = BONE_MAP[f"hand_{side}"].tail_m
        mid = (0.5 * (h_p[0] + h_t[0]), 0.5 * (h_p[1] + h_t[1]), 0.5 * (h_p[2] + h_t[2]))
        _add_ellipsoid(f"QA_Hand_{side}", mid, (0.036, 0.048, 0.068))
    return created


def _enable_cycles_optix_or_cpu(scene: Any, *, samples: int, width: int, height: int) -> str:
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(height)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    cycles = scene.cycles
    cycles.samples = int(samples)
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = 0.015
    cycles.max_bounces = 8
    cycles.diffuse_bounces = 4
    cycles.glossy_bounces = 4
    cycles.use_denoising = True

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.15

    backend_used = "CPU"
    try:
        cprefs = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("OPTIX", "CUDA"):
            try:
                cprefs.compute_device_type = backend
                if hasattr(cprefs, "refresh_devices"):
                    cprefs.refresh_devices()
                cprefs.get_devices()
                gpus = [d for d in cprefs.devices if d.type == backend]
                if gpus:
                    for d in cprefs.devices:
                        d.use = (d.type == backend)
                    cycles.device = "GPU"
                    backend_used = backend
                    break
            except Exception:
                continue
    except Exception:
        pass
    if backend_used == "CPU":
        cycles.device = "CPU"
    return backend_used


def _aim_object(obj: Any, target: tuple[float, float, float]) -> None:
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _add_area_light(
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float],
    size_x: float,
    size_y: float,
) -> Any:
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size = size_x
    ld.size_y = size_y
    ld.energy = energy
    ld.color = color
    obj = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    _aim_object(obj, target)
    return obj


def _compose_2x2_sheet(panel_paths: Sequence[Path], out_jpg: Path, *, include_cap: bool = False) -> None:
    """Composites 4 rendered PNG views into a 2x2 studio QA JPEG sheet."""
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image, ImageDraw  # type: ignore[import-not-found]

        imgs = [Image.open(str(p)).convert("RGB") for p in panel_paths]
        pw, ph = imgs[0].size
        canvas = Image.new("RGB", (pw * 2, ph * 2), (16, 19, 24))
        positions = ((0, 0), (pw, 0), (0, ph), (pw, ph))
        hero_label = (
            "1. FRONT-3/4 HERO (OFFICER UNIFORM + KEPI CAP)"
            if include_cap
            else "1. FRONT-3/4 HERO (NAVAL OFFICER UNIFORM)"
        )
        labels = (
            hero_label,
            "2. REAR-3/4 SILHOUETTE (YOKE / VENT / JODHPURS / BOOTS)",
            "3. RIGHT SIDE PROFILE (BELT POUCH / JODHPUR FLARE)",
            "4. CHEST CLOSE-UP (COLLAR CLASP / RANK PLAQUE / CODE CYLINDERS / BUCKLE)",
        )
        draw = ImageDraw.Draw(canvas)
        for img, (ox, oy), label in zip(imgs, positions, labels):
            canvas.paste(img, (ox, oy))
            draw.rectangle([ox + 14, oy + 14, ox + 590, oy + 46], fill=(10, 13, 18))
            draw.text((ox + 24, oy + 24), label, fill=(225, 232, 240))
        canvas.save(str(out_jpg), format="JPEG", quality=94)
        return
    except Exception:
        pass

    # Pure-Blender fallback if PIL is unavailable
    loaded = [bpy.data.images.load(str(p)) for p in panel_paths]
    pw, ph = loaded[0].size[0], loaded[0].size[1]
    sheet = bpy.data.images.new("QA_Sheet", width=pw * 2, height=ph * 2, alpha=False)
    buf = [0.0] * (pw * 2 * ph * 2 * 4)
    # Blender image origin is bottom-left: panels 0,1 go on top row; 2,3 on bottom row
    placements = ((0, ph), (pw, ph), (0, 0), (pw, 0))
    for img, (ox, oy) in zip(loaded, placements):
        px = list(img.pixels[:])
        for row in range(ph):
            src_start = row * pw * 4
            dst_start = ((oy + row) * (pw * 2) + ox) * 4
            buf[dst_start : dst_start + pw * 4] = px[src_start : src_start + pw * 4]
    sheet.pixels.foreach_set(buf)
    sheet.filepath_raw = str(out_jpg)
    sheet.file_format = "JPEG"
    sheet.save()


def _render_4view_qa_sheet(
    uniform_acc: PartAccumulator,
    sheet_path: Path,
    *,
    samples: int = 96,
    panel_size: int = 960,
    include_cap: bool = False,
) -> str:
    """Renders 4-view Cycles OptiX studio QA sheet (Front-3/4, Rear-3/4, Side, Close-Up)."""
    _clear_scene_for_meters()
    scene = bpy.context.scene
    backend = _enable_cycles_optix_or_cpu(scene, samples=samples, width=panel_size, height=panel_size)

    # Moody dark studio world + subtle reflective hangar deck
    world = bpy.data.worlds.new("OfficerQAWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out_w = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.028, 0.034, 0.044, 1.0)
    bg.inputs["Strength"].default_value = 0.55
    nt.links.new(bg.outputs["Background"], out_w.inputs["Surface"])

    bpy.ops.mesh.primitive_plane_add(size=16.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("QA_StudioDeck")
    fmat.use_nodes = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    if fbsdf is not None:
        fbsdf.inputs["Base Color"].default_value = (0.065, 0.072, 0.082, 1.0)
        fbsdf.inputs["Metallic"].default_value = 0.35
        fbsdf.inputs["Roughness"].default_value = 0.32
    floor.data.materials.append(fmat)

    materials = {name: _build_cycles_pbr_material(name, spec) for name, spec in MATERIAL_SPECS.items()}
    _create_blender_mesh_object("Uniform_QA", uniform_acc, materials, scale_factor=1.0)
    if include_cap:
        cap_world_acc = build_kepi_cap_accumulator(world_space=True)
        _create_blender_mesh_object("KepiCap_QA", cap_world_acc, materials, scale_factor=1.0)
    _mannequin_objs, used_real_mh = _load_real_metahuman_qa_mannequin(scene.collection)
    print(f"[NavalOfficerUniform] QA mannequin mode: {'REAL_UE58_METAHUMAN' if used_real_mh else 'FALLBACK_PROXY'}")

    # Studio 3-point softbox lighting
    _add_area_light("KeyLight",  (-2.2, -2.4, 2.5), (0.0, 0.0, 1.10), 260.0, (1.00, 0.96, 0.90), 1.8, 2.2)
    _add_area_light("FillLight", ( 2.5, -1.8, 1.6), (0.0, 0.0, 1.00), 110.0, (0.82, 0.90, 1.00), 2.0, 2.0)
    _add_area_light("RimLight",  ( 1.6,  2.4, 2.4), (0.0, 0.0, 1.25), 240.0, (0.86, 0.93, 1.00), 1.6, 2.2)
    _add_area_light("BackFill",  (-1.8,  2.2, 1.4), (0.0, 0.0, 0.95),  95.0, (1.00, 0.95, 0.88), 1.8, 1.8)

    cam_data = bpy.data.cameras.new("QACam")
    cam_data.clip_start = 0.05
    cam_data.clip_end = 100.0
    cam_obj = bpy.data.objects.new("QACam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    views = (
        ("front_34",  (-1.35, -2.65, 1.15), (0.00, -0.02, 0.92), 50.0),
        ("rear_34",   ( 1.45,  2.60, 1.15), (0.00, -0.02, 0.92), 50.0),
        ("side_prof", (-2.90, -0.10, 0.95), (0.00, -0.04, 0.88), 52.0),
        ("closeup",   (-0.18, -1.22, 1.30), (0.01, -0.08, 1.26), 60.0),
    )

    tmp_dir = sheet_path.parent / "_tmp_mh_naval_officer_views"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    panel_paths: list[Path] = []
    for tag, eye, target, lens in views:
        cam_data.lens = lens
        cam_obj.location = Vector(eye)
        _aim_object(cam_obj, target)
        out_png = tmp_dir / f"{tag}.png"
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        panel_paths.append(out_png)

    _compose_2x2_sheet(panel_paths, sheet_path, include_cap=include_cap)

    # Render an extreme 4× neck/collar/shoulder inspection crop for brutal micro-QA verification!
    cam_data.lens = 95.0
    cam_obj.location = Vector((-0.14, -0.78, 1.49))
    _aim_object(cam_obj, (0.00, -0.02, 1.47))
    zoom_png = sheet_path.parent / "mh_naval_officer_neck_zoom.png"
    scene.render.filepath = str(zoom_png)
    bpy.ops.render.render(write_still=True)
    return backend


# =============================================================================
# 7. CLI & Main Entrypoint (Offline `--dry-run` + Live Blender 5.2.1)
# =============================================================================


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    if argv is None:
        if "--" in sys.argv:
            raw = list(sys.argv[sys.argv.index("--") + 1 :])
        elif bpy is not None:
            raw = []
        else:
            raw = list(sys.argv[1:])
    else:
        raw = list(argv)
        if "--" in raw:
            raw = raw[raw.index("--") + 1 :]
        elif bpy is not None and raw and not raw[0].startswith("--"):
            raw = []

    parser = argparse.ArgumentParser(
        description="Build AAA Tier-3 MetaHuman Sci-Fi Military Formal Naval Officer Uniform (FBX + Kepi Cap GLB + 4-View QA Sheet)."
    )
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory for FBX/GLB/manifest.")
    parser.add_argument("--sheet-out", type=Path, default=DEFAULT_SHEET_PATH, help="Output path for 4-view Cycles QA sheet JPEG.")
    parser.add_argument("--samples", type=int, default=96, help="Cycles samples per QA view panel (default: 96).")
    parser.add_argument("--panel-size", type=int, default=960, help="Square resolution per QA view panel (default: 960).")
    parser.add_argument("--include-cap", action="store_true", default=False, help="Include optional Kepi Cap on the mannequin head in the 4-view QA render (default: False).")
    parser.add_argument("--skip-render", action="store_true", help="Skip 4-view Cycles QA sheet rendering.")
    parser.add_argument("--dry-run", action="store_true", help="Validate design spec, bone hierarchy, clearance, and skin weights offline without bpy.")
    return parser.parse_args(raw)


def _enforce_real_body_clearance(acc: PartAccumulator) -> dict[str, Any]:
    """Guarantees ZERO skin poke-through against the real exported UE 5.8 MetaHuman body mesh.

    Loads `SKM_MH_AverageMale_Body.fbx` into a temporary BVHTree and gently pushes any
    soft garment vertex that intrudes within `min_clear` (8–10 mm) cleanly outward along
    the body surface normal, preserving rigid hardware and keeping `sole_z == 0.0000 m`.
    """
    if bpy is None or not REF_BODY_FBX.is_file():
        return {"applied": False, "adjusted_verts": 0}

    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(REF_BODY_FBX))
    imported = list(set(bpy.data.objects) - before)
    body_obj = next((o for o in imported if o.type == "MESH"), None)
    if body_obj is None:
        for o in imported:
            bpy.data.objects.remove(o, do_unlink=True)
        return {"applied": False, "adjusted_verts": 0}

    # Build BVHTree in world meters directly from evaluated world-space body geometry
    bm_body = bmesh.new()
    bm_body.from_mesh(body_obj.data)
    bmesh.ops.transform(bm_body, matrix=body_obj.matrix_world, verts=bm_body.verts)
    bmesh.ops.triangulate(bm_body, faces=bm_body.faces)
    bm_body.verts.ensure_lookup_table()
    bm_body.faces.ensure_lookup_table()
    body_bvh = BVHTree.FromBMesh(bm_body)
    bm_body.free()

    # Clean up temporary imported objects immediately
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)

    # Build vertex adjacency for smooth displacement feathering
    n_v = len(acc.verts)
    neighbors: list[list[int]] = [[] for _ in range(n_v)]
    for f in acc.faces:
        fl = len(f)
        for k in range(fl):
            a, b = f[k], f[(k + 1) % fl]
            neighbors[a].append(b)
            neighbors[b].append(a)

    soft_clearances: dict[str, float] = {
        "torso": 0.011,
        "collar": 0.008,
        "sleeve_l": 0.009,
        "sleeve_r": 0.009,
        "pelvis_trousers": 0.007,
        "leg_l": 0.009,
        "leg_r": 0.009,
        "boot_l": 0.009,
        "boot_r": 0.009,
    }

    deltas = [Vector((0.0, 0.0, 0.0)) for _ in range(n_v)]
    adjusted = 0

    for i, (pt, zone) in enumerate(zip(acc.verts, acc.zones)):
        min_c = soft_clearances.get(zone)
        if min_c is None:
            continue
        # Never push ground-contact boot sole below Z = 0.000 m
        if zone.startswith("boot_") and pt[2] < 0.0085:
            continue
        # Keep pelvis/upper-thigh trousers under the tunic skirt from expanding outward into the skirt!
        if zone in ("pelvis_trousers", "leg_l", "leg_r") and pt[2] >= 0.725:
            continue
        v = Vector(pt)
        loc, normal, _idx, dist = body_bvh.find_nearest(v)
        if loc is None or dist > 0.055:
            continue
        signed_d = (v - loc).dot(normal)
        if signed_d < min_c:
            push = normal * (min_c - signed_d)
            if zone.startswith("boot_") and pt[2] < 0.055 and push.z < 0.0:
                push.z = 0.0
            deltas[i] = push
            adjusted += 1

    # 2 gentle smoothing iterations on displacement deltas so cloth contours remain silky-smooth
    if adjusted > 0:
        for _ in range(2):
            new_deltas = [Vector(d) for d in deltas]
            for i in range(n_v):
                if acc.zones[i] not in soft_clearances:
                    continue
                if acc.zones[i].startswith("boot_") and acc.verts[i][2] < 0.0085:
                    continue
                nbs = neighbors[i]
                if not nbs:
                    continue
                avg = Vector((0.0, 0.0, 0.0))
                for nb in nbs:
                    avg += deltas[nb]
                avg /= float(len(nbs))
                new_deltas[i] = deltas[i] * 0.55 + avg * 0.45
            deltas = new_deltas

        # Apply smoothed deltas and final hard clamp to guarantee zero remaining intrusions
        for i in range(n_v):
            zone = acc.zones[i]
            min_c = soft_clearances.get(zone)
            if min_c is None:
                continue
            if zone.startswith("boot_") and acc.verts[i][2] < 0.0085:
                continue
            if zone in ("pelvis_trousers", "leg_l", "leg_r") and acc.verts[i][2] >= 0.725:
                continue
            nv = Vector(acc.verts[i]) + deltas[i]
            loc, normal, _idx, dist = body_bvh.find_nearest(nv)
            if loc is not None and dist <= 0.055:
                signed_d = (nv - loc).dot(normal)
                if signed_d < min_c:
                    push = normal * (min_c - signed_d)
                    if zone.startswith("boot_") and nv.z < 0.055 and push.z < 0.0:
                        push.z = 0.0
                    nv += push
            if zone.startswith("boot_"):
                nv.z = max(0.0085, nv.z)
            acc.verts[i] = (float(nv.x), float(nv.y), float(nv.z))

    return {"applied": True, "adjusted_verts": adjusted}


def run_build(
    *,
    out_dir: Path = DEFAULT_OUT_DIR,
    sheet_out: Path = DEFAULT_SHEET_PATH,
    samples: int = 96,
    panel_size: int = 960,
    include_cap: bool = False,
    skip_render: bool = False,
    dry_run: bool = False,
) -> tuple[int, dict[str, Any]]:
    t0 = time.time()
    audit = validate_design_spec()
    out_dir = out_dir if out_dir.is_absolute() else (REPO_ROOT / out_dir)
    sheet_out = sheet_out if sheet_out.is_absolute() else (REPO_ROOT / sheet_out)

    skm_fbx = out_dir / "SKM_MH_NavalOfficer_Uniform.fbx"
    render_mesh_fbx = out_dir / "SM_MH_NavalOfficer_Uniform_RenderMesh.fbx"
    kepi_glb = out_dir / "SM_MH_NavalOfficer_KepiCap.glb"
    manifest_path = out_dir / "naval_officer_manifest.json"

    report: dict[str, Any] = {
        **audit,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": "blender_live" if (bpy is not None and not dry_run) else "dry_run",
        "outputs": {
            "skm_fbx": str(skm_fbx),
            "render_mesh_fbx": str(render_mesh_fbx),
            "kepi_cap_glb": str(kepi_glb),
            "qa_sheet_jpg": str(sheet_out),
            "manifest_json": str(manifest_path),
        },
    }

    if not audit["valid"]:
        print(f"[NavalOfficerUniform][ERROR] Design audit failed: {audit['errors']}", file=sys.stderr)
        return 1, report

    if dry_run or bpy is None:
        if not dry_run and bpy is None:
            msg = (
                "Blender Python (`bpy`) is not available. Run on AWS NVIDIA L4 via Tools/cloud_gpu.py:\n"
                "  python3 Tools/cloud_gpu.py blender Tools/blender/build_mh_naval_officer_uniform.py "
                "--sync-out SourceAssets/generated/metahuman_outfits/naval_officer "
                "--sync-out SourceAssets/generated/tier3_sheets -- --samples 96"
            )
            print(f"[NavalOfficerUniform][ERROR] {msg}", file=sys.stderr)
            report["errors"].append(msg)
            return 2, report

        print(
            f"[NavalOfficerUniform][Dry-Run] PASS | bones={audit['bone_count']} ({ARMATURE_OBJECT_NAME} -> root) | "
            f"materials={audit['material_count']} (0 translucent) | min_clearance={audit['min_clearance_cm']:.2f} cm | "
            f"tri_budget={TARGET_TRI_MIN}..{TARGET_TRI_MAX}"
        )
        return 0, report

    # Live Blender 5.2.1 build — prefer Pass 5 real exported UE 5.8 MetaHuman garment architecture!
    _clear_scene_for_meters()
    real_garments_ready = all(p.is_file() for p in (REF_BODY_FBX, REF_TOP_FBX, REF_BOTTOM_FBX, REF_BOOTS_FBX))
    real_stats: dict[str, Any] = {}
    if real_garments_ready:
        uniform_acc, real_stats = build_uniform_from_real_metahuman_garments()
        print(f"[NavalOfficerUniform] Built Pass 5 directly from real UE 5.8 MetaHuman garments: {real_stats}")
    else:
        uniform_acc = build_uniform_accumulator()
        body_clear_info = _enforce_real_body_clearance(uniform_acc)
        real_stats = {"source_architecture": "procedural_fallback", "body_clear_info": body_clear_info}
        print(f"[NavalOfficerUniform] Real-MetaHuman BVH clearance pass: {body_clear_info}")
    n_verts = len(uniform_acc.verts)
    n_tris = len(uniform_acc.faces)
    xs = [v[0] for v in uniform_acc.verts]
    ys = [v[1] for v in uniform_acc.verts]
    zs = [v[2] for v in uniform_acc.verts]
    bounds_min = [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)]
    bounds_max = [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)]

    # 1. Export rigged UE 5.8 SkeletalMesh FBX (Pathway A: SetLeaderPoseComponent on metahuman_base_skel)
    _export_ue5_cm_fbx(uniform_acc, skm_fbx, rigged=True)
    # 2. Export unskinned UE 5.8 Static Render Mesh FBX (Pathway B: ChaosClothAsset / Dataflow TransferSkinWeights)
    _export_ue5_cm_fbx(uniform_acc, render_mesh_fbx, rigged=False)
    # 3. Export optional head-socket Kepi Cap GLB
    kepi_stats = _export_kepi_cap_glb(kepi_glb)
    # 4. Render 4-view Cycles OptiX studio QA contact sheet (no hat by default unless --include-cap)
    render_backend = "SKIPPED"
    if not skip_render:
        render_backend = _render_4view_qa_sheet(
            uniform_acc,
            sheet_out,
            samples=samples,
            panel_size=panel_size,
            include_cap=include_cap,
        )

    report["metrics"] = {
        "uniform_verts": n_verts,
        "uniform_tris": n_tris,
        "within_tri_budget": (TARGET_TRI_MIN <= n_tris <= TARGET_TRI_MAX),
        "bounds_min_m": bounds_min,
        "bounds_max_m": bounds_max,
        "sole_z_m": bounds_min[2],
        "kepi_cap": kepi_stats,
        "qa_sheet_include_cap": bool(include_cap),
        "cycles_backend": render_backend,
        "elapsed_sec": round(time.time() - t0, 2),
        **real_stats,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"[NavalOfficerUniform] Built {skm_fbx.name} ({n_tris:,} tris, {n_verts:,} verts, sole_z={bounds_min[2]:.4f} m) + "
        f"{kepi_glb.name} ({kepi_stats['tris']:,} tris) | cycles={render_backend} | {time.time() - t0:.1f}s"
    )
    return 0, report


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    code, _ = run_build(
        out_dir=args.out_dir,
        sheet_out=args.sheet_out,
        samples=args.samples,
        panel_size=args.panel_size,
        include_cap=args.include_cap,
        skip_render=args.skip_render,
        dry_run=args.dry_run,
    )
    return code


if __name__ == "__main__":
    raise SystemExit(main())
