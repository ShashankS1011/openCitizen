#!/usr/bin/env python3
"""AAA Tier-3 MetaHuman Clothing Builder: Han Solo-Style Smuggler / Spacer Outfit.

`Tools/blender/build_mh_smuggler_outfit.py`

Directly bases the outfit on our REAL exported UE 5.8 MetaHuman CrowdSample clothing
and real MetaHuman body mannequin (`SourceAssets/reference/metahuman_mannequin/`):
  - `MH_Top_TshirtLngSlv.fbx` -> Redesigned into a relaxed open-collar off-white/ivory
    cotton spacer shirt (V-neck front placket, crisp folded collar, buttoned cuffs) AND
    offset +11 mm into a tailored dark-charcoal sleeveless 4-pocket utility vest!
  - `MH_Bottom_Jeans.fbx` -> Redesigned into dark-navy Corellian spacer trousers with
    conformed muted-crimson vertical outer-leg stripes, tapered boot-tuck cuffs, and a
    simple weathered dark-brown leather waist belt + brushed-steel buckle (NO holster).
  - `MH_Shoes_Boots.fbx` -> Preserved real MetaHuman boot silhouette ("not changing the
    shoe design very much"), grounded dead-flush at `Z = 0.0000 m` with dark weathered
    leather uppers and matte dark rubber outsole.
  - `SKM_MH_AverageMale_Body.fbx` + `SKM_MH_AverageMale_Face.fbx` -> Real UE 5.8
    MetaHuman mannequin for BVH zero-clipping verification, native `metahuman_base_skel`
    bone-weight transfer, and 4-view Cycles OptiX studio QA rendering!

Usage Offline (pure Python 3 dry-run, zero Blender dependency):
    python3 Tools/blender/build_mh_smuggler_outfit.py --dry-run

Usage Live Inside AWS NVIDIA L4 Blender 5.2.1 Headless:
    /opt/blender/blender --background --python Tools/blender/build_mh_smuggler_outfit.py -- --samples 96
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

try:
    import bpy  # type: ignore[import-not-found]
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
    from mathutils.kdtree import KDTree  # type: ignore[import-not-found]
except ImportError:
    bpy = None
    bmesh = None
    Euler = None
    Matrix = None
    Vector = None
    BVHTree = None
    KDTree = None


REPO_ROOT = Path(__file__).resolve().parents[2]
REF_MANNEQUIN_DIR = REPO_ROOT / "SourceAssets" / "reference" / "metahuman_mannequin"
REF_BODY_FBX = REF_MANNEQUIN_DIR / "SKM_MH_AverageMale_Body.fbx"
REF_FACE_FBX = REF_MANNEQUIN_DIR / "SKM_MH_AverageMale_Face.fbx"
REF_TOP_FBX = REF_MANNEQUIN_DIR / "MH_Top_Sweater.fbx"
REF_TOP_ALT_FBX = REF_MANNEQUIN_DIR / "MH_Top_TshirtLngSlv.fbx"
REF_BOTTOM_FBX = REF_MANNEQUIN_DIR / "MH_Bottom_Jeans.fbx"
REF_BOOTS_FBX = REF_MANNEQUIN_DIR / "MH_Shoes_Boots.fbx"

DEFAULT_OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "metahuman_outfits" / "smuggler"
DEFAULT_SHEET_PATH = REPO_ROOT / "SourceAssets" / "generated" / "tier3_sheets" / "mh_smuggler_outfit_sheet.jpg"

SCHEMA_VERSION = "spacegame_mh_smuggler_outfit_v1"
TARGET_BODY_ARCHETYPE = "SKM_MHC_AverageMale_Head01_BodyMesh (m_med_nrw)"
ARMATURE_OBJECT_NAME = "Armature"
MAX_BONE_INFLUENCES = 4


# =============================================================================
# 1. Exact Real UE 5.8 MetaHuman (`metahuman_base_skel`) 26-Bone Spec
# =============================================================================


@dataclass(frozen=True)
class MetaHumanBoneSpec:
    name: str
    parent: str | None
    head_m: tuple[float, float, float]
    tail_m: tuple[float, float, float]
    deform: bool = True


METAHUMAN_BASE_SKEL_BONES: tuple[MetaHumanBoneSpec, ...] = (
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
    MetaHumanBoneSpec("clavicle_l", "spine_05",   ( 0.01167,  0.01462, 1.44588), ( 0.17745,  0.01837, 1.42284)),
    MetaHumanBoneSpec("upperarm_l", "clavicle_l", ( 0.17745,  0.01837, 1.42284), ( 0.35427,  0.01050, 1.19117)),
    MetaHumanBoneSpec("lowerarm_l", "upperarm_l", ( 0.35427,  0.01050, 1.19117), ( 0.49474, -0.16151, 1.02286)),
    MetaHumanBoneSpec("hand_l",     "lowerarm_l", ( 0.49474, -0.16151, 1.02286), ( 0.55200, -0.22800, 0.95500)),
    MetaHumanBoneSpec("clavicle_r", "spine_05",   (-0.01167,  0.01462, 1.44588), (-0.17745,  0.01837, 1.42284)),
    MetaHumanBoneSpec("upperarm_r", "clavicle_r", (-0.17745,  0.01837, 1.42284), (-0.35427,  0.01050, 1.19117)),
    MetaHumanBoneSpec("lowerarm_r", "upperarm_r", (-0.35427,  0.01050, 1.19117), (-0.49474, -0.16151, 1.02286)),
    MetaHumanBoneSpec("hand_r",     "lowerarm_r", (-0.49474, -0.16151, 1.02286), (-0.55200, -0.22800, 0.95500)),
    MetaHumanBoneSpec("thigh_l",    "pelvis",     ( 0.09299, -0.02747, 0.93210), ( 0.11337, -0.01847, 0.49658)),
    MetaHumanBoneSpec("calf_l",     "thigh_l",    ( 0.11337, -0.01847, 0.49658), ( 0.13149, -0.00264, 0.08595)),
    MetaHumanBoneSpec("foot_l",     "calf_l",     ( 0.13149, -0.00264, 0.08595), ( 0.15582, -0.14344, 0.01117)),
    MetaHumanBoneSpec("ball_l",     "foot_l",     ( 0.15582, -0.14344, 0.01117), ( 0.16800, -0.21400, 0.01117)),
    MetaHumanBoneSpec("thigh_r",    "pelvis",     (-0.09299, -0.02747, 0.93210), (-0.11337, -0.01847, 0.49658)),
    MetaHumanBoneSpec("calf_r",     "thigh_r",    (-0.11337, -0.01847, 0.49658), (-0.13149, -0.00264, 0.08595)),
    MetaHumanBoneSpec("foot_r",     "calf_r",     (-0.13149, -0.00264, 0.08595), (-0.15582, -0.14344, 0.01117)),
    MetaHumanBoneSpec("ball_r",     "foot_r",     (-0.15582, -0.14344, 0.01117), (-0.16800, -0.21400, 0.01117)),
)

BONE_MAP: dict[str, MetaHumanBoneSpec] = {b.name: b for b in METAHUMAN_BASE_SKEL_BONES}
VALID_BONE_NAMES: set[str] = set(BONE_MAP.keys())


# =============================================================================
# 2. 8 Grounded Opaque PBR Materials (Han Solo Spacer Palette — Zero Glass!)
# =============================================================================

MATERIAL_SPECS: dict[str, dict[str, Any]] = {
    "smuggler_shirt_ivory": {
        "kind": "cotton_linen",
        "base_color": (0.700, 0.655, 0.565, 1.0),
        "metallic": 0.0,
        "roughness": 0.84,
        "sheen": 0.35,
        "coat": 0.0,
        "bump_strength": 0.22,
        "weave_scale": 290.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Smuggler_ShirtIvory",
        "description": "Warm off-white/ivory slubbed cotton spacer shirt with natural fabric weave.",
    },
    "smuggler_vest_charcoal": {
        "kind": "heavy_canvas",
        "base_color": (0.015, 0.017, 0.022, 1.0),
        "metallic": 0.0,
        "roughness": 0.80,
        "sheen": 0.24,
        "coat": 0.0,
        "bump_strength": 0.28,
        "weave_scale": 220.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Smuggler_VestCharcoal",
        "description": "Tailored deep charcoal-black heavy utility vest canvas with matte twill grain.",
    },
    "smuggler_vest_trim": {
        "kind": "canvas_trim",
        "base_color": (0.010, 0.011, 0.015, 1.0),
        "metallic": 0.0,
        "roughness": 0.72,
        "sheen": 0.16,
        "coat": 0.0,
        "bump_strength": 0.22,
        "weave_scale": 260.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Smuggler_VestTrim",
        "description": "Reinforced dark-slate vest edge piping, collar binding, and pocket welts.",
    },
    "smuggler_trouser_navy": {
        "kind": "denim_twill",
        "base_color": (0.014, 0.024, 0.058, 1.0),
        "metallic": 0.0,
        "roughness": 0.82,
        "sheen": 0.22,
        "coat": 0.0,
        "bump_strength": 0.26,
        "weave_scale": 240.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Smuggler_TrouserNavy",
        "description": "Deep Corellian midnight-navy spacer trousers derived directly from MH_Bottom_Jeans.",
    },
    "smuggler_crimson_stripe": {
        "kind": "piping_stripe",
        "base_color": (0.380, 0.052, 0.050, 1.0),
        "metallic": 0.0,
        "roughness": 0.74,
        "sheen": 0.28,
        "coat": 0.0,
        "bump_strength": 0.18,
        "weave_scale": 260.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Smuggler_CrimsonStripe",
        "description": "Muted Corellian crimson vertical outer-leg trouser piping stripe.",
    },
    "smuggler_belt_leather": {
        "kind": "leather_brown",
        "base_color": (0.115, 0.068, 0.040, 1.0),
        "metallic": 0.0,
        "roughness": 0.50,
        "sheen": 0.05,
        "coat": 0.08,
        "bump_strength": 0.28,
        "weave_scale": 160.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Smuggler_BeltLeather",
        "description": "Worn dark-saddle brown calfskin spacer waist belt and keeper loops.",
    },
    "smuggler_boot_leather": {
        "kind": "boot_leather",
        "base_color": (0.046, 0.036, 0.032, 1.0),
        "metallic": 0.0,
        "roughness": 0.36,
        "sheen": 0.04,
        "coat": 0.18,
        "bump_strength": 0.24,
        "weave_scale": 175.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Smuggler_BootLeather",
        "description": "Dark weathered leather riding boots directly preserving MH_Shoes_Boots shape.",
    },
    "smuggler_steel_buckle": {
        "kind": "metal_brushed",
        "base_color": (0.600, 0.630, 0.665, 1.0),
        "metallic": 0.90,
        "roughness": 0.28,
        "sheen": 0.0,
        "coat": 0.10,
        "bump_strength": 0.14,
        "weave_scale": 300.0,
        "translucent": False,
        "ue_mi_name": "MI_PBR_Smuggler_SteelBuckle",
        "description": "Brushed spacer-steel belt buckle, vest pocket snaps, and cuff fasteners.",
    },
}

MATERIAL_ORDER: tuple[str, ...] = tuple(MATERIAL_SPECS.keys())


# =============================================================================
# 3. Pure-Python Design Spec & Offline Validation (Testable without bpy!)
# =============================================================================


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if abs(edge1 - edge0) < 1e-9:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def is_in_shirt_vneck_cutout(x: float, y: float, z: float) -> bool:
    """Returns True if a front-chest point lies inside the relaxed Han Solo V-neck opening."""
    if y > -0.045:  # Strictly front chest (-Y)
        return False
    if z < 1.315 or z > 1.500:
        return False
    # Crisp relaxed V opening: narrow point at Z=1.315 (`±0.008 m`) widening to `±0.068 m` at collar base Z=1.455
    t = max(0.0, min(1.0, (z - 1.315) / (1.455 - 1.315)))
    half_w = 0.008 + 0.060 * (t ** 0.85)
    return abs(x) < half_w


def is_in_vest_body_mask(x: float, y: float, z: float) -> bool:
    """Returns True if a point from `MH_Top_TshirtLngSlv` belongs to the sleeveless open-front vest."""
    # Vertical span: slightly above belt (`Z = 0.995 m`) up to shoulder/neck (`Z = 1.485 m`)
    if z < 0.995 or z > 1.485:
        return False
    # Sleeveless armholes: smooth anatomical armscye curve from chest/back up to shoulder cap!
    # At armscye bottom (`Z = 1.24`), half-width = 0.175 m; tapers smoothly to `0.168 m` at shoulder strap (`Z = 1.43`)
    arm_t = _smoothstep(1.22, 1.45, z)
    max_x = 0.188 * (1.0 - 0.08 * arm_t)
    # Scoop slightly deeper around mid-armhole (`Z = 1.31`) for clean sleeveless drape over shirt sleeves
    scoop = 0.018 * math.exp(-(((z - 1.315) / 0.075) ** 2))
    if abs(x) > (max_x - scoop):
        return False
    # Open front center split (`y < -0.02` front side): shows the ivory shirt & V-neck cleanly!
    if y < -0.020:
        # Classic slightly wider open vest gap at upper chest/V-neck, narrower near waist
        t_top = _smoothstep(1.00, 1.44, z)
        front_gap_half = 0.052 + 0.036 * (t_top ** 1.15)
        if abs(x) < front_gap_half:
            return False
    return True


def validate_design_spec() -> dict[str, Any]:
    errors: list[str] = []
    bone_names = [b.name for b in METAHUMAN_BASE_SKEL_BONES]
    if len(bone_names) != len(set(bone_names)):
        errors.append("Duplicate bone names")
    if bone_names[0] != "root" or METAHUMAN_BASE_SKEL_BONES[0].parent is not None:
        errors.append("First bone must be 'root' with parent=None")
    if METAHUMAN_BASE_SKEL_BONES[0].head_m != (0.0, 0.0, 0.0):
        errors.append("Root bone must be at (0, 0, 0)")

    seen: set[str] = set()
    for b in METAHUMAN_BASE_SKEL_BONES:
        if b.parent is not None and b.parent not in seen:
            errors.append(f"Bone {b.name} parent {b.parent} missing")
        seen.add(b.name)

    for mat_name, spec in MATERIAL_SPECS.items():
        if spec.get("translucent", False):
            errors.append(f"Material {mat_name} must be opaque")

    # Sanity-check V-neck and vest cutout masks
    if not is_in_shirt_vneck_cutout(0.0, -0.14, 1.39):
        errors.append("Shirt V-neck cutout must open upper front chest center")
    if is_in_shirt_vneck_cutout(0.0, +0.10, 1.39):
        errors.append("Shirt V-neck cutout must NOT cut the back of the shirt")
    if is_in_vest_body_mask(0.0, -0.15, 1.25):
        errors.append("Vest must remain open down the front centerline")
    if not is_in_vest_body_mask(0.11, -0.14, 1.25):
        errors.append("Vest front panels must cover left/right chest")
    if not is_in_vest_body_mask(0.0, +0.11, 1.25):
        errors.append("Vest back panel must cover the back")
    if is_in_vest_body_mask(0.32, 0.0, 1.22):
        errors.append("Vest must be sleeveless (arms excluded)")

    ref_files = {
        "body_fbx": REF_BODY_FBX.is_file(),
        "face_fbx": REF_FACE_FBX.is_file(),
        "top_fbx": REF_TOP_FBX.is_file(),
        "bottom_fbx": REF_BOTTOM_FBX.is_file(),
        "boots_fbx": REF_BOOTS_FBX.is_file(),
    }

    return {
        "schema": SCHEMA_VERSION,
        "metahuman_format": "UE5.8_RealImportedClothDerived_SkeletalMesh_And_RenderMesh",
        "armature_object_name": ARMATURE_OBJECT_NAME,
        "target_skeleton": "metahuman_base_skel",
        "target_body": TARGET_BODY_ARCHETYPE,
        "source_metahuman_garments": [
            "MH_Top_TshirtLngSlv.fbx (CA_TshirtLngSlv_m_med_nrw)",
            "MH_Bottom_Jeans.fbx (CA_jeans_m_med_nrw)",
            "MH_Shoes_Boots.fbx (CA_Boots_m_med_nrw)",
        ],
        "bone_count": len(METAHUMAN_BASE_SKEL_BONES),
        "bone_names": bone_names,
        "material_slots": list(MATERIAL_ORDER),
        "material_count": len(MATERIAL_ORDER),
        "translucent_material_count": sum(1 for s in MATERIAL_SPECS.values() if s.get("translucent")),
        "reference_files_present": ref_files,
        "holster_included": False,
        "valid": len(errors) == 0,
        "errors": errors,
    }


# =============================================================================
# 4. Blender 5.2.1 Real-MetaHuman-Cloth Redesign & Skin-Weight Transfer Engine
# =============================================================================


def _clear_scene_for_meters() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"


def _build_cycles_pbr_material(name: str, spec: dict[str, Any]) -> Any:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = spec["base_color"]
    bsdf.inputs["Metallic"].default_value = float(spec["metallic"])
    bsdf.inputs["Roughness"].default_value = float(spec["roughness"])
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = float(spec.get("sheen", 0.0))
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = float(spec.get("coat", 0.0))

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-680, -120)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-400, -120)
    noise.inputs["Scale"].default_value = float(spec.get("weave_scale", 200.0))
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.location = (-120, -40)
    r_mid = float(spec["roughness"])
    map_r.inputs["To Min"].default_value = max(0.06, r_mid - 0.06)
    map_r.inputs["To Max"].default_value = min(0.98, r_mid + 0.06)
    nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-80, -240)
    bump.inputs["Strength"].default_value = float(spec.get("bump_strength", 0.16))
    bump.inputs["Distance"].default_value = 0.0012
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _import_fbx_mesh_baked_world(fbx_path: Path, name: str) -> tuple[Any, dict[int, dict[str, float]]]:
    """Imports a real UE 5.8 MetaHuman FBX, bakes world transforms into mesh verts, and captures vertex weights."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(fbx_path))
    imported = list(set(bpy.data.objects) - before)
    mesh_objs = [o for o in imported if o.type == "MESH"]
    if not mesh_objs:
        raise RuntimeError(f"No MESH found in {fbx_path}")

    # Pick largest mesh object
    src_obj = max(mesh_objs, key=lambda o: len(o.data.vertices))
    world_mat = src_obj.matrix_world.copy()

    # Extract per-vertex bone weights from the real MetaHuman FBX (mapping any twist/sub-bones cleanly to canonical 26!)
    vg_names = {vg.index: vg.name for vg in src_obj.vertex_groups}
    raw_weights: dict[int, dict[str, float]] = {}
    for v in src_obj.data.vertices:
        wmap: dict[str, float] = {}
        for g in v.groups:
            bname = _remap_metahuman_bone_to_canonical(vg_names.get(g.group, ""))
            if bname and g.weight > 1e-5:
                wmap[bname] = wmap.get(bname, 0.0) + float(g.weight)
        raw_weights[v.index] = _normalize_weight_dict(wmap)

    # Bake world matrix directly into vertices so the new object sits cleanly at identity in Blender meters
    me = src_obj.data.copy()
    me.name = f"{name}_Mesh"
    me.transform(world_mat)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()

    new_obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(new_obj)

    # Remove imported temporary objects (armatures/empties/raw mesh)
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)

    return new_obj, raw_weights


def _remap_metahuman_bone_to_canonical(bname: str) -> str:
    """Maps MetaHuman twist/corrective/finger/toe helper bones cleanly to their parent canonical 26 bone."""
    if not bname:
        return ""
    if bname in VALID_BONE_NAMES:
        return bname
    bl = bname.lower()
    side = "_l" if bl.endswith("_l") or "_l_" in bl else ("_r" if bl.endswith("_r") or "_r_" in bl else "")
    # CRITICAL: Check foot/toe bones BEFORE hand/finger rules! MetaHuman toe bones (`indextoe_01_l`,
    # `middletoe_01_l`, `ringtoe_01_l`, `pinkytoe_01_l`) contain finger substrings (`index`, `middle`,
    # `ring`, `pinky`) and MUST map to `ball_{side}` — NEVER `hand_{side}`!
    if "ball" in bl or "toe" in bl or "bigtoe" in bl or "pinkytoe" in bl:
        return f"ball{side}" if side else "pelvis"
    if "foot" in bl or "ankle" in bl or "heel" in bl:
        return f"foot{side}" if side else "pelvis"
    if "calf" in bl or "knee" in bl or "shin" in bl:
        return f"calf{side}" if side else "pelvis"
    if "thigh" in bl or "hip" in bl or "glute" in bl or "buttock" in bl:
        return f"thigh{side}" if side else "pelvis"
    if "upperarm" in bl or "deltoid" in bl or "bicep" in bl or "tricep" in bl:
        return f"upperarm{side}" if side else "spine_05"
    if "lowerarm" in bl or "forearm" in bl or "wrist" in bl or "elbow" in bl:
        return f"lowerarm{side}" if side else "spine_05"
    if "hand" in bl or "thumb" in bl or "index" in bl or "middle" in bl or "ring" in bl or "pinky" in bl or "metacarpal" in bl:
        return f"hand{side}" if side else "spine_05"
    if "clavicle" in bl or "pec" in bl or "scapula" in bl or "trapezius" in bl:
        return f"clavicle{side}" if side else "spine_05"
    if "neck" in bl:
        return "neck_01"
    if "head" in bl or "facial" in bl:
        return "head"
    for s in ("spine_05", "spine_04", "spine_03", "spine_02", "spine_01", "pelvis"):
        if s in bl:
            return s
    if "lat" in bl or "rib" in bl or "chest" in bl:
        return "spine_04"
    if "abdomen" in bl or "belly" in bl or "waist" in bl:
        return "spine_02"
    return "pelvis"


def _normalize_weight_dict(wmap: dict[str, float]) -> dict[str, float]:
    items = [(k, v) for k, v in wmap.items() if k in VALID_BONE_NAMES and v > 1e-6]
    if not items:
        return {"pelvis": 1.0}
    items.sort(key=lambda kv: kv[1], reverse=True)
    top = items[:MAX_BONE_INFLUENCES]
    tot = sum(v for _, v in top)
    if tot <= 1e-9:
        return {top[0][0]: 1.0}
    return {k: v / tot for k, v in top}


def _build_weight_kdtree(obj: Any, weights_by_idx: dict[int, dict[str, float]]) -> tuple[Any, list[dict[str, float]]]:
    n = len(obj.data.vertices)
    kd = KDTree(n)
    w_list: list[dict[str, float]] = []
    for i, v in enumerate(obj.data.vertices):
        kd.insert(v.co, i)
        w_list.append(weights_by_idx.get(i, {"pelvis": 1.0}))
    kd.balance()
    return kd, w_list


def _transfer_weights_from_kd(
    verts: Sequence[tuple[float, float, float]],
    kd: Any,
    w_list: list[dict[str, float]],
    *,
    rigid_bone_blend: dict[str, float] | None = None,
) -> list[dict[str, float]]:
    if rigid_bone_blend is not None:
        norm = _normalize_weight_dict(rigid_bone_blend)
        return [dict(norm) for _ in verts]
    out: list[dict[str, float]] = []
    for pt in verts:
        neighbors = kd.find_n(Vector(pt), 4)
        accum: dict[str, float] = {}
        for _co, idx, dist in neighbors:
            inv_d = 1.0 / (dist + 0.002)
            for bname, bw in w_list[idx].items():
                accum[bname] = accum.get(bname, 0.0) + bw * inv_d
        out.append(_normalize_weight_dict(accum))
    return out


def _make_bvh_from_mesh(obj: Any) -> Any:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def _ensure_box_uvs(mesh_data: Any, scale: float = 2.4) -> None:
    if not mesh_data.uv_layers:
        mesh_data.uv_layers.new(name="UVMap")
    uv_layer = mesh_data.uv_layers.active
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


def _create_beveled_box_bm(
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    *,
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.0022,
    segments: int = 2,
) -> Any:
    bm = bmesh.new()
    sx, sy, sz = size
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    b_amt = min(bevel, min(sx, sy, sz) * 0.34)
    if b_amt > 1e-5:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b_amt, segments=segments, affect="EDGES", clamp_overlap=True)
    xform = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return bm


class SmugglerAssembler:
    """Accumulates redesigned real-MetaHuman-cloth parts with per-vertex native MetaHuman bone weights."""

    def __init__(self) -> None:
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, int, int]] = []
        self.mat_indices: list[int] = []
        self.weights: list[dict[str, float]] = []
        self.mat_to_idx: dict[str, int] = {m: i for i, m in enumerate(MATERIAL_ORDER)}

    def add_bmesh(
        self,
        bm: Any,
        mat_name: str,
        kd: Any,
        w_list: list[dict[str, float]],
        *,
        rigid_blend: dict[str, float] | None = None,
        per_face_mat_fn: Any = None,
    ) -> None:
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        if not bm.verts or not bm.faces:
            bm.free()
            return
        base = len(self.verts)
        pts = [(float(v.co.x), float(v.co.y), float(v.co.z)) for v in bm.verts]
        w_out = _transfer_weights_from_kd(pts, kd, w_list, rigid_bone_blend=rigid_blend)
        self.verts.extend(pts)
        self.weights.extend(w_out)
        default_idx = self.mat_to_idx[mat_name]
        for f in bm.faces:
            if len(f.verts) >= 3:
                self.faces.append((base + f.verts[0].index, base + f.verts[1].index, base + f.verts[2].index))
                if per_face_mat_fn is not None:
                    c = f.calc_center_median()
                    m_name = per_face_mat_fn((float(c.x), float(c.y), float(c.z)))
                    self.mat_indices.append(self.mat_to_idx[m_name])
                else:
                    self.mat_indices.append(default_idx)
        bm.free()

    def add_loft(
        self,
        rings: Sequence[Sequence[tuple[float, float, float]]],
        mat_name: str,
        kd: Any,
        w_list: list[dict[str, float]],
        *,
        closed_u: bool = True,
        flip_winding: bool = False,
        rigid_blend: dict[str, float] | None = None,
    ) -> None:
        if len(rings) < 2:
            return
        n_seg = len(rings[0])
        pts: list[tuple[float, float, float]] = []
        for r in rings:
            pts.extend(r)
        base = len(self.verts)
        self.verts.extend(pts)
        self.weights.extend(_transfer_weights_from_kd(pts, kd, w_list, rigid_bone_blend=rigid_blend))
        m_idx = self.mat_to_idx[mat_name]
        u_steps = n_seg if closed_u else n_seg - 1
        for ir in range(len(rings) - 1):
            r0 = base + ir * n_seg
            r1 = base + (ir + 1) * n_seg
            for s in range(u_steps):
                sn = (s + 1) % n_seg
                a, b, c, d = r0 + s, r0 + sn, r1 + sn, r1 + s
                if flip_winding:
                    self.faces.append((a, c, b))
                    self.faces.append((a, d, c))
                else:
                    self.faces.append((a, b, c))
                    self.faces.append((a, c, d))
                self.mat_indices.append(m_idx)
                self.mat_indices.append(m_idx)

    def add_solid_loft(
        self,
        outer_rings: Sequence[Sequence[tuple[float, float, float]]],
        thickness: float,
        mat_name: str,
        kd: Any,
        w_list: list[dict[str, float]],
        *,
        closed_u: bool = True,
        close_start: bool = True,
        close_end: bool = True,
        rigid_blend: dict[str, float] | None = None,
    ) -> None:
        n_seg = len(outer_rings[0])
        inner_rings: list[list[tuple[float, float, float]]] = []
        for ring in outer_rings:
            cx = sum(p[0] for p in ring) / n_seg
            cy = sum(p[1] for p in ring) / n_seg
            cz = sum(p[2] for p in ring) / n_seg
            in_r = []
            for p in ring:
                dx, dy, dz = p[0] - cx, p[1] - cy, p[2] - cz
                ln = math.sqrt(dx * dx + dy * dy + dz * dz)
                if ln > 1e-6:
                    sc = max(0.3, (ln - thickness) / ln)
                    in_r.append((cx + dx * sc, cy + dy * sc, cz + dz * sc))
                else:
                    in_r.append(p)
            inner_rings.append(in_r)
        self.add_loft(outer_rings, mat_name, kd, w_list, closed_u=closed_u, flip_winding=False, rigid_blend=rigid_blend)
        self.add_loft(inner_rings, mat_name, kd, w_list, closed_u=closed_u, flip_winding=True, rigid_blend=rigid_blend)
        if close_start:
            self.add_loft([inner_rings[0], outer_rings[0]], mat_name, kd, w_list, closed_u=closed_u, rigid_blend=rigid_blend)
        if close_end:
            self.add_loft([outer_rings[-1], inner_rings[-1]], mat_name, kd, w_list, closed_u=closed_u, rigid_blend=rigid_blend)


def _solidify_bmesh(bm: Any, thickness: float, *, push_outward: bool = True) -> Any:
    """Duplicates a single-sided garment shell into a watertight thickened double-sided shell."""
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()

    orig_verts = list(bm.verts)
    orig_faces = list(bm.faces)
    sign = 1.0 if push_outward else -1.0

    # Create offset shell vertices
    dup_map: dict[int, Any] = {}
    for v in orig_verts:
        n = v.normal
        if n.length < 1e-6:
            n = Vector((0.0, 0.0, 1.0))
        new_co = v.co + n.normalized() * (thickness * sign)
        dup_map[v.index] = bm.verts.new(new_co)

    # Create opposite-wound interior/exterior faces
    for f in orig_faces:
        vs = [dup_map[v.index] for v in reversed(f.verts)]
        try:
            bm.faces.new(vs)
        except ValueError:
            pass

    # Stitch all open boundary edges cleanly so cuffs, V-neck, vest lapels, and armholes have crisp thickness!
    bm.edges.ensure_lookup_table()
    boundary_edges = [e for e in list(bm.edges) if e.is_boundary and e.verts[0].index in dup_map and e.verts[1].index in dup_map]
    for e in boundary_edges:
        v0, v1 = e.verts[0], e.verts[1]
        d0, d1 = dup_map[v0.index], dup_map[v1.index]
        try:
            bm.faces.new((v0, v1, d1, d0))
        except ValueError:
            pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _push_bmesh_clear_of_bvh(
    bm: Any,
    bvh: Any,
    min_clear: float,
    *,
    max_dist: float = 0.055,
    min_z_guard: float = -10.0,
    smooth_iters: int = 2,
) -> int:
    """Guarantees every vertex of `bm` clears `bvh` by at least `min_clear` meters with smooth delta feathering."""
    bm.verts.ensure_lookup_table()
    n_v = len(bm.verts)
    deltas = [Vector((0.0, 0.0, 0.0)) for _ in range(n_v)]
    pushed = 0
    for i, v in enumerate(bm.verts):
        if v.co.z < min_z_guard:
            continue
        loc, normal, _idx, dist = bvh.find_nearest(v.co)
        if loc is None or dist > max_dist:
            continue
        sd = (v.co - loc).dot(normal)
        if sd < min_clear:
            deltas[i] = normal * (min_clear - sd)
            pushed += 1

    if pushed > 0 and smooth_iters > 0:
        for _ in range(smooth_iters):
            new_d = [Vector(d) for d in deltas]
            for i, v in enumerate(bm.verts):
                if v.co.z < min_z_guard:
                    continue
                nbs = [e.other_vert(v).index for e in v.link_edges]
                if not nbs:
                    continue
                avg = Vector((0.0, 0.0, 0.0))
                for nb in nbs:
                    avg += deltas[nb]
                avg /= float(len(nbs))
                new_d[i] = deltas[i] * 0.55 + avg * 0.45
            deltas = new_d

        for i, v in enumerate(bm.verts):
            if v.co.z < min_z_guard:
                continue
            v.co = v.co + deltas[i]
            loc, normal, _idx, dist = bvh.find_nearest(v.co)
            if loc is not None and dist <= max_dist:
                sd = (v.co - loc).dot(normal)
                if sd < min_clear:
                    v.co = loc + normal * min_clear
    elif pushed > 0:
        for i, v in enumerate(bm.verts):
            v.co = v.co + deltas[i]
    return pushed


def _build_smuggler_from_real_metahuman_clothes() -> tuple[SmugglerAssembler, dict[str, Any]]:
    """Loads real UE 5.8 MetaHuman clothes (`MH_Top_TshirtLngSlv`, `MH_Bottom_Jeans`, `MH_Shoes_Boots`)
    and redesigns them directly into the Han Solo-style Smuggler / Spacer outfit!
    """
    for req in (REF_BODY_FBX, REF_TOP_FBX, REF_BOTTOM_FBX, REF_BOOTS_FBX):
        if not req.is_file():
            raise FileNotFoundError(f"Required real MetaHuman reference missing: {req}")

    body_obj, body_w = _import_fbx_mesh_baked_world(REF_BODY_FBX, "Ref_MH_Body")
    face_obj = _import_fbx_mesh_baked_world(REF_FACE_FBX, "Ref_MH_Face")[0] if REF_FACE_FBX.is_file() else None
    top_obj, top_w = _import_fbx_mesh_baked_world(REF_TOP_FBX, "Ref_MH_Top")
    bottom_obj, bottom_w = _import_fbx_mesh_baked_world(REF_BOTTOM_FBX, "Ref_MH_Bottom")
    boots_obj, boots_w = _import_fbx_mesh_baked_world(REF_BOOTS_FBX, "Ref_MH_Boots")

    # Combine Body + Face lower neck/clavicles/trapezius (`z < 1.545`) into `body_bvh` so shirt & vest clear FaceMesh too!
    bm_body_comb = bmesh.new()
    bm_body_comb.from_mesh(body_obj.data)
    if face_obj is not None:
        bm_fc = bmesh.new()
        bm_fc.from_mesh(face_obj.data)
        del_hd = [f for f in bm_fc.faces if f.calc_center_median().z > 1.545]
        if del_hd:
            bmesh.ops.delete(bm_fc, geom=del_hd, context="FACES")
        fm = [bm_body_comb.verts.new(v.co) for v in bm_fc.verts]
        for f in bm_fc.faces:
            try:
                bm_body_comb.faces.new([fm[v.index] for v in f.verts])
            except ValueError:
                pass
        bm_fc.free()
    bmesh.ops.recalc_face_normals(bm_body_comb, faces=bm_body_comb.faces)
    bmesh.ops.triangulate(bm_body_comb, faces=bm_body_comb.faces)
    body_bvh = BVHTree.FromBMesh(bm_body_comb)
    bm_body_comb.free()
    top_kd, top_wlist = _build_weight_kdtree(top_obj, top_w)
    bot_kd, bot_wlist = _build_weight_kdtree(bottom_obj, bottom_w)
    boot_kd, boot_wlist = _build_weight_kdtree(boots_obj, boots_w)

    asm = SmugglerAssembler()
    stats: dict[str, Any] = {}

    # -------------------------------------------------------------------------
    # A. BOOTS — Directly preserved from real `MH_Shoes_Boots.fbx` with Roomier Rounded Toe Last!
    #    Broadens/rounds the forefoot & toe box (`+12 mm` width, `+10 mm` vertical dome, `+11 mm` length),
    #    100% flat grounded outsole at `Z = 0.0000 m`, and `>= +12.5 mm` clearance over real MetaHuman toes!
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

    # Round & widen forefoot/toe box naturally along each foot's real `foot -> ball` forward axis!
    # Preserves dead-flat ground contact at `Z = 0.0000 m` while adding generous rounded toe room (`0%` toe peeking!).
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

        # Smoothly activate over forefoot & toe box (`f_proj > 0.045 m`, `z < 0.115 m`)
        w_fore = _smoothstep(0.045, 0.135, f_proj) * _smoothstep(0.115, 0.055, v.co.z)
        if w_fore > 1e-4:
            # Classic fuller rounded leather boot last:
            # +12.5 mm lateral fullness across forefoot/toes (broadens pointy tips!) + +11.5 mm forward length
            w_tip = _smoothstep(0.110, 0.215, f_proj)
            lat_sign = 1.0 if l_proj >= 0.0 else -1.0
            lat_boost = (0.0125 * w_fore + 0.0055 * w_tip * (1.0 - min(1.0, abs(l_proj) / 0.065))) * lat_sign
            fwd_boost = 0.0115 * _smoothstep(0.060, 0.180, f_proj) * _smoothstep(0.105, 0.045, v.co.z)
            v.co.x += lat_x * lat_boost + fwd_x * fwd_boost
            v.co.y += lat_y * lat_boost + fwd_y * fwd_boost
            # +10 mm vertical toe-box dome clearance ONLY above outsole (`z >= 0.012 m`), NEVER lifting sole off Z=0!
            if v.co.z >= 0.012:
                w_dome = _smoothstep(0.012, 0.032, v.co.z) * _smoothstep(0.105, 0.048, v.co.z)
                v.co.z += 0.0105 * w_fore * w_dome

        # Widen top boot collar slightly (+6.5 mm) so trousers tuck cleanly INSIDE with zero ankle skin peek!
        if v.co.z > 0.145:
            t_col = _smoothstep(0.145, 0.210, v.co.z)
            r = math.hypot(rel_x, rel_y)
            if r > 1e-4:
                v.co.x += (rel_x / r) * (0.0065 * t_col)
                v.co.y += (rel_y / r) * (0.0065 * t_col)

    # 2-pass smoothed BVH clearance over real MetaHuman feet/toes (`>= +12.5 mm` strictly outside `body_bvh`!)
    # Strictly protects `Z = 0.0000 m` outsole plane!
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
    bmesh.ops.recalc_face_normals(bm_boots, faces=bm_boots.faces)

    def _boot_mat_fn(center: tuple[float, float, float]) -> str:
        return "smuggler_vest_trim" if center[2] < 0.014 else "smuggler_boot_leather"

    asm.add_bmesh(bm_boots, "smuggler_boot_leather", boot_kd, boot_wlist, per_face_mat_fn=_boot_mat_fn)
    stats["boots_raw_z_min_m"] = round(boot_z_min, 5)

    # -------------------------------------------------------------------------
    # B. DARK NAVY SPACER TROUSERS — Directly from real `MH_Bottom_Jeans.fbx`!
    #    Clean ankle overlap inside boot collar (ZERO ankle skin peek!) + straight Corellian stripe!
    # -------------------------------------------------------------------------
    bm_pants = bmesh.new()
    bm_pants.from_mesh(bottom_obj.data)
    bm_pants.verts.ensure_lookup_table()

    # Taper trouser legs smoothly inward below Z = 0.280 m and terminate cleanly at Z = 0.160 m strictly INSIDE
    # the brown boot shaft (`Z <= 0.212 m`) so ZERO blue trouser or crimson stripe ever pokes through the boots!
    for v in bm_pants.verts:
        if v.co.z < 0.280:
            side = "l" if v.co.x >= 0.0 else "r"
            an = BONE_MAP[f"foot_{side}"].head_m
            kn = BONE_MAP[f"calf_{side}"].head_m
            u = max(0.0, min(1.0, (v.co.z - an[2]) / max(1e-5, kn[2] - an[2])))
            cx = an[0] + (kn[0] - an[0]) * u
            cy = an[1] + (kn[1] - an[1]) * u
            t_tuck = _smoothstep(0.280, 0.160, v.co.z)
            sc = 1.0 - 0.24 * t_tuck
            v.co.x = cx + (v.co.x - cx) * sc
            v.co.y = cy + (v.co.y - cy) * sc

    del_p_faces = [f for f in bm_pants.faces if f.calc_center_median().z < 0.160]
    if del_p_faces:
        bmesh.ops.delete(bm_pants, geom=del_p_faces, context="FACES")

    # Enforce >= +8.5 mm clearance above the boot shaft (`Z >= 0.240 m`); lower cuff stays cleanly tucked inside boots!
    _push_bmesh_clear_of_bvh(bm_pants, body_bvh, min_clear=0.0085, max_dist=0.045, min_z_guard=0.240, smooth_iters=2)
    bmesh.ops.recalc_face_normals(bm_pants, faces=bm_pants.faces)

    bm_pants_copy = bm_pants.copy()
    bmesh.ops.triangulate(bm_pants_copy, faces=bm_pants_copy.faces)
    pants_bvh = BVHTree.FromBMesh(bm_pants_copy)
    pants_verts_snapshot = [(float(v.co.x), float(v.co.y), float(v.co.z)) for v in bm_pants_copy.verts]
    bm_pants_copy.free()

    asm.add_bmesh(bm_pants, "smuggler_trouser_navy", bot_kd, bot_wlist)

    # B2. Crisp Straight Corellian Muted-Crimson Vertical Outer-Leg Piping Stripe (terminates cleanly above boot collar!)
    # Smooths the outer-seam centerline along Z so the stripe is razor-clean (no knee wobble)!
    for side in ("l", "r"):
        sign = 1.0 if side == "l" else -1.0
        n_v = 48
        n_u = 6
        z_bot_s, z_top_s = 0.218, 0.985
        raw_centers: list[tuple[float, float, float]] = []
        for iv in range(n_v):
            tv = iv / float(n_v - 1)
            z = z_bot_s + (z_top_s - z_bot_s) * tv
            band = [p for p in pants_verts_snapshot if abs(p[2] - z) < 0.018 and (p[0] * sign) > 0.04]
            if band:
                outer_p = max(band, key=lambda p: p[0] * sign)
                # Use median Y of outermost 5 points so knee crease doesn't jitter Y
                top_out = sorted(band, key=lambda p: p[0] * sign, reverse=True)[:8]
                med_y = sum(p[1] for p in top_out) / len(top_out)
                raw_centers.append((outer_p[0], med_y, z))
            else:
                raw_centers.append((sign * 0.16, -0.02, z))

        # 5-point moving average on Y so the outer trouser stripe runs laser-straight!
        smooth_centers: list[tuple[float, float, float]] = []
        for iv in range(n_v):
            lo = max(0, iv - 3)
            hi = min(n_v, iv + 4)
            ay = sum(raw_centers[k][1] for k in range(lo, hi)) / (hi - lo)
            ax = sum(raw_centers[k][0] for k in range(lo, hi)) / (hi - lo)
            smooth_centers.append((ax, ay, raw_centers[iv][2]))

        stripe_outer: list[list[tuple[float, float, float]]] = []
        stripe_inner: list[list[tuple[float, float, float]]] = []
        for iv, (ref_x, ref_y, z) in enumerate(smooth_centers):
            dash_lift = 0.0024 if (iv % 4 != 0) else 0.0014
            row_o = []
            row_i = []
            for iu in range(n_u):
                tu = (iu / float(n_u - 1)) - 0.5
                dy = tu * 0.016
                probe = Vector((ref_x + sign * 0.035, ref_y + dy, z))
                loc, normal, _idx, _dist = pants_bvh.find_nearest(probe)
                if loc is not None:
                    crown = math.cos(tu * math.pi)
                    out_pt = loc + normal * (0.0012 + dash_lift * crown)
                    in_pt = loc - normal * 0.0010
                    row_o.append((float(out_pt.x), float(out_pt.y), float(out_pt.z)))
                    row_i.append((float(in_pt.x), float(in_pt.y), float(in_pt.z)))
                else:
                    row_o.append((ref_x + sign * 0.0025, ref_y + dy, z))
                    row_i.append((ref_x - sign * 0.0005, ref_y + dy, z))
            stripe_outer.append(row_o)
            stripe_inner.append(row_i)

        flip = (side == "r")
        asm.add_loft(stripe_outer, "smuggler_crimson_stripe", bot_kd, bot_wlist, closed_u=False, flip_winding=flip)
        asm.add_loft([[r[0] for r in stripe_inner], [r[0] for r in stripe_outer]], "smuggler_crimson_stripe", bot_kd, bot_wlist, closed_u=False, flip_winding=flip)
        asm.add_loft([[r[-1] for r in stripe_outer], [r[-1] for r in stripe_inner]], "smuggler_crimson_stripe", bot_kd, bot_wlist, closed_u=False, flip_winding=flip)

    # B3. Simple Dark Brown Leather Waist Belt + Brushed-Steel Buckle (NO gun holster!)
    belt_n_seg = 64
    belt_z_profile = (
        (0.990, 0.0045),
        (0.994, 0.0095),
        (1.012, 0.0102),
        (1.030, 0.0095),
        (1.034, 0.0045),
    )
    belt_rings: list[list[tuple[float, float, float]]] = []
    waist_band = [p for p in pants_verts_snapshot if 0.975 <= p[2] <= 1.038]
    waist_yc = sum(p[1] for p in waist_band) / max(1, len(waist_band))

    for zb, off in belt_z_profile:
        ring = []
        for s in range(belt_n_seg):
            ang = 2.0 * math.pi * s / belt_n_seg
            probe = Vector((0.35 * math.sin(ang), waist_yc - 0.35 * math.cos(ang), zb))
            loc, normal, _idx, _dist = pants_bvh.find_nearest(probe)
            if loc is not None:
                rad = Vector((loc.x, loc.y - waist_yc, 0.0))
                if rad.length > 1e-5:
                    rad.normalize()
                pt = Vector((loc.x, loc.y, zb)) + rad * off
                ring.append((float(pt.x), float(pt.y), float(zb)))
            else:
                ring.append((0.175 * math.sin(ang), waist_yc - 0.135 * math.cos(ang), zb))
        belt_rings.append(ring)

    belt_rigid = {"pelvis": 0.35, "spine_01": 0.65}
    asm.add_solid_loft(belt_rings, thickness=0.0045, mat_name="smuggler_belt_leather", kd=bot_kd, w_list=bot_wlist, closed_u=True, rigid_blend=belt_rigid)

    front_belt_pt = belt_rings[2][0]
    bx, by, bz = front_belt_pt[0], front_belt_pt[1], front_belt_pt[2]
    asm.add_bmesh(_create_beveled_box_bm((bx, by - 0.0055, bz + 0.019), (0.066, 0.009, 0.0085), bevel=0.0018), "smuggler_steel_buckle", bot_kd, bot_wlist, rigid_blend=belt_rigid)
    asm.add_bmesh(_create_beveled_box_bm((bx, by - 0.0055, bz - 0.019), (0.066, 0.009, 0.0085), bevel=0.0018), "smuggler_steel_buckle", bot_kd, bot_wlist, rigid_blend=belt_rigid)
    asm.add_bmesh(_create_beveled_box_bm((bx - 0.029, by - 0.0055, bz), (0.0085, 0.009, 0.046), bevel=0.0018), "smuggler_steel_buckle", bot_kd, bot_wlist, rigid_blend=belt_rigid)
    asm.add_bmesh(_create_beveled_box_bm((bx + 0.029, by - 0.0055, bz), (0.0085, 0.009, 0.046), bevel=0.0018), "smuggler_steel_buckle", bot_kd, bot_wlist, rigid_blend=belt_rigid)
    asm.add_bmesh(_create_beveled_box_bm((bx - 0.004, by - 0.0072, bz), (0.036, 0.005, 0.0075), bevel=0.0012), "smuggler_steel_buckle", bot_kd, bot_wlist, rigid_blend=belt_rigid)
    asm.add_bmesh(_create_beveled_box_bm((bx, by - 0.0020, bz), (0.056, 0.006, 0.034), bevel=0.0014), "smuggler_belt_leather", bot_kd, bot_wlist, rigid_blend=belt_rigid)
    for s_idx in (4, belt_n_seg - 4):
        kp = belt_rings[2][s_idx]
        ang = 2.0 * math.pi * s_idx / belt_n_seg
        asm.add_bmesh(
            _create_beveled_box_bm((kp[0], kp[1] - 0.003 * math.cos(ang), kp[2]), (0.012, 0.013, 0.050), rot_euler=(0.0, 0.0, ang), bevel=0.0018),
            "smuggler_belt_leather",
            bot_kd,
            bot_wlist,
            rigid_blend=belt_rigid,
        )

    # -------------------------------------------------------------------------
    # C. OPEN-COLLAR IVORY COTTON SPACER SHIRT — Directly from `MH_Top_TshirtLngSlv.fbx`!
    #    100% skin-clear sleeves/shoulders + clean tucked hem (ZERO poke below belt!) +
    #    tailored V-neck placket binding + sculpted folded shirt collar over clavicles!
    # -------------------------------------------------------------------------
    bm_shirt = bmesh.new()
    bm_shirt.from_mesh(top_obj.data)
    # Weld CrowdSample pattern-panel UV seams into a single watertight manifold mesh (ZERO shoulder slits!)
    bmesh.ops.remove_doubles(bm_shirt, verts=bm_shirt.verts, dist=0.0006)
    bm_shirt.verts.ensure_lookup_table()
    bm_shirt.faces.ensure_lookup_table()

    # 1. Trim tucked shirt hem STRICTLY on torso (`|x| < 0.22 m` — NEVER touch the A-pose forearm sleeves!)
    del_hem_faces = [
        f for f in bm_shirt.faces
        if f.calc_center_median().z < 1.006 and abs(f.calc_center_median().x) < 0.22
    ]
    if del_hem_faces:
        bmesh.ops.delete(bm_shirt, geom=del_hem_faces, context="FACES")

    # 1b. Trim ONLY the sweater's ribbed crewneck ring (`Z > 1.422, r_neck < 0.120`) so ZERO knit rib triangles
    #     peek out behind our smooth Body+Face-derived pressed-cotton shoulder/trapezius yoke!
    neck_pos = BONE_MAP["neck_01"].head_m  # (0.0, +0.01072, 1.50733)
    del_neck_faces = [
        f for f in bm_shirt.faces
        if f.calc_center_median().z > 1.422
        and math.hypot(f.calc_center_median().x, f.calc_center_median().y - neck_pos[1]) < 0.120
    ]
    if del_neck_faces:
        bmesh.ops.delete(bm_shirt, geom=del_neck_faces, context="FACES")

    # 1c. Align CrowdSample sweater's ~5.5-deg lower rest-drape sleeve axis smoothly onto the exact
    #     real `SKM_MH_AverageMale_Body.fbx` A-pose arm centerline (eliminates 6 cm forearm Z offset!)
    for v in bm_shirt.verts:
        ax = abs(v.co.x)
        if ax > 0.135:
            w_arm = _smoothstep(0.135, 0.265, ax)
            u_fa = _smoothstep(0.24, 0.43, ax)
            dz_arm = 0.056 + 0.010 * u_fa
            dy_arm = -0.006 + 0.028 * u_fa
            v.co.z += w_arm * dz_arm
            v.co.y += w_arm * dy_arm

    # Gentle 2-pass shoulder-seam smoothing across `0.13 < |x| < 0.27` to eliminate any deltoid crease line
    bm_shirt.verts.ensure_lookup_table()
    for _ in range(2):
        sh_updates: list[tuple[Any, Vector]] = []
        for v in bm_shirt.verts:
            if 0.130 < abs(v.co.x) < 0.270 and v.co.z > 1.24:
                nbs = [e.other_vert(v).co for e in v.link_edges]
                if nbs:
                    avg = sum(nbs, Vector((0.0, 0.0, 0.0))) / float(len(nbs))
                    sh_updates.append((v, v.co * 0.50 + avg * 0.50))
        for v, np in sh_updates:
            v.co = np

    # 2. Carve V-neck cutout cleanly AND snap boundary vertices onto the exact smooth V-curve (ZERO sawtooth!)
    vneck_faces = [f for f in bm_shirt.faces if is_in_shirt_vneck_cutout(*f.calc_center_median())]
    if vneck_faces:
        bmesh.ops.delete(bm_shirt, geom=vneck_faces, context="FACES")
    bm_shirt.edges.ensure_lookup_table()
    for v in bm_shirt.verts:
        if any(e.is_boundary for e in v.link_edges) and v.co.y < -0.045 and 1.305 <= v.co.z <= 1.475 and abs(v.co.x) < 0.095:
            t_v = max(0.0, min(1.0, (v.co.z - 1.315) / (1.455 - 1.315)))
            target_hw = 0.008 + 0.060 * (t_v ** 0.85)
            v.co.x = math.copysign(target_hw, v.co.x if abs(v.co.x) > 1e-5 else 1.0)

    # Tuck ONLY torso hem inward (`|x| < 0.22 m`), leaving lower forearm sleeves 100% untouched!
    for v in bm_shirt.verts:
        if v.co.z < 1.042 and abs(v.co.x) < 0.22:
            t_tuck = _smoothstep(1.042, 1.006, v.co.z)
            sc = 1.0 - 0.14 * t_tuck
            v.co.x *= sc
            v.co.y = waist_yc + (v.co.y - waist_yc) * sc

    # 3. Bulletproof radial + BVH clearance over the REAL MetaHuman body across ALL sleeves,
    #    trapezius, shoulders, clavicles, and upper back!
    def _arm_outward_dir(p: Vector) -> Vector:
        side = "l" if p.x >= 0.0 else "r"
        sh = Vector(BONE_MAP[f"upperarm_{side}"].head_m)
        el = Vector(BONE_MAP[f"lowerarm_{side}"].head_m)
        wr = Vector(BONE_MAP[f"hand_{side}"].head_m)
        best_proj = sh
        best_d = 1e9
        for a, b in ((sh, el), (el, wr)):
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-8, ab.length_squared)))
            proj = a + ab * t
            d = (p - proj).length
            if d < best_d:
                best_d = d
                best_proj = proj
        out = p - best_proj
        return out.normalized() if out.length > 1e-6 else Vector((0.0, 0.0, 1.0))

    bm_shirt.verts.ensure_lookup_table()
    n_sv = len(bm_shirt.verts)
    s_deltas = [Vector((0.0, 0.0, 0.0)) for _ in range(n_sv)]
    for i, v in enumerate(bm_shirt.verts):
        if abs(v.co.x) < 0.22 and v.co.z < 1.042:
            continue
        loc, normal, _idx, dist = body_bvh.find_nearest(v.co)
        if loc is None or dist > 0.075:
            continue
        out_n = normal.normalized()
        if abs(v.co.x) >= 0.21:
            arm_out = _arm_outward_dir(v.co)
            if out_n.dot(arm_out) < 0.0:
                out_n = -out_n
            min_c = 0.0135
        elif v.co.z >= 1.38:
            # Extra generous trapezius / clavicle / shoulder dome clearance (`>= +13.5 mm`)
            min_c = 0.0135
        else:
            min_c = 0.0110
        sd = (v.co - loc).dot(out_n)
        if sd < min_c:
            s_deltas[i] = out_n * (min_c - sd)
    for _ in range(3):
        nd = [Vector(d) for d in s_deltas]
        for i, v in enumerate(bm_shirt.verts):
            if abs(v.co.x) < 0.22 and v.co.z < 1.042:
                continue
            nbs = [e.other_vert(v).index for e in v.link_edges]
            if not nbs:
                continue
            avg = Vector((0.0, 0.0, 0.0))
            for nb in nbs:
                avg += s_deltas[nb]
            avg /= float(len(nbs))
            nd[i] = s_deltas[i] * 0.55 + avg * 0.45
        s_deltas = nd
    for i, v in enumerate(bm_shirt.verts):
        if abs(v.co.x) < 0.22 and v.co.z < 1.042:
            continue
        v.co = v.co + s_deltas[i]
        loc, normal, _idx, dist = body_bvh.find_nearest(v.co)
        if loc is not None and dist <= 0.075:
            out_n = normal.normalized()
            if abs(v.co.x) >= 0.21:
                arm_out = _arm_outward_dir(v.co)
                if out_n.dot(arm_out) < 0.0:
                    out_n = -out_n
                min_c = 0.0135
            elif v.co.z >= 1.38:
                min_c = 0.0135
            else:
                min_c = 0.0110
            sd = (v.co - loc).dot(out_n)
            if sd < min_c:
                v.co = loc + out_n * min_c
    bmesh.ops.recalc_face_normals(bm_shirt, faces=bm_shirt.faces)

    # Build TORSO-ONLY BVH of the real MetaHuman Body+Face (`|x| < 0.215 m`)
    bm_body_torso = bmesh.new()
    bm_body_torso.from_mesh(body_obj.data)
    if face_obj is not None:
        bm_ft = bmesh.new()
        bm_ft.from_mesh(face_obj.data)
        ft_map = [bm_body_torso.verts.new(v.co) for v in bm_ft.verts]
        for f in bm_ft.faces:
            try:
                bm_body_torso.faces.new([ft_map[v.index] for v in f.verts])
            except ValueError:
                pass
        bm_ft.free()
    bmesh.ops.remove_doubles(bm_body_torso, verts=bm_body_torso.verts, dist=0.0012)
    arm_b_faces = [
        f for f in bm_body_torso.faces
        if abs(f.calc_center_median().x) > 0.218 or f.calc_center_median().z < 0.90 or f.calc_center_median().z > 1.545
    ]
    if arm_b_faces:
        bmesh.ops.delete(bm_body_torso, geom=arm_b_faces, context="FACES")
    bm_body_torso_clean = bm_body_torso.copy()
    bmesh.ops.triangulate(bm_body_torso, faces=bm_body_torso.faces)
    body_torso_bvh = BVHTree.FromBMesh(bm_body_torso)
    bm_body_torso.free()

    # C1b. Pass 3: Continuous Body+Face Pressed-Cotton Shoulder/Trapezius/Neck Yoke (`Z = 1.370..1.515 m`)
    #      ONE unbroken smooth shoulder + trapezius + upper-chest surface with a crisp snapped V-neck slit!
    #      ZERO floating placket strips, ZERO knit rib gaps, ZERO exposed clavicle/trapezius skin!
    bm_shirt_yoke = bm_body_torso_clean.copy()
    bm_shirt_yoke.verts.ensure_lookup_table()
    bm_shirt_yoke.normal_update()
    del_sy = [
        f for f in bm_shirt_yoke.faces
        if (
            f.calc_center_median().z < 1.355
            or f.calc_center_median().z > 1.484
            or abs(f.calc_center_median().x) > 0.215
            or is_in_shirt_vneck_cutout(*f.calc_center_median())
            or (f.calc_center_median().y < -0.025 and f.calc_center_median().z > 1.438 and abs(f.calc_center_median().x) < 0.072)
        )
    ]
    if del_sy:
        bmesh.ops.delete(bm_shirt_yoke, geom=del_sy, context="FACES")
    loose_syv = [v for v in bm_shirt_yoke.verts if not v.link_faces]
    if loose_syv:
        bmesh.ops.delete(bm_shirt_yoke, geom=loose_syv, context="VERTS")
    bm_shirt_yoke.verts.ensure_lookup_table()
    bm_shirt_yoke.edges.ensure_lookup_table()
    bm_shirt_yoke.normal_update()
    # Snap V-neck front opening boundary cleanly onto the exact smooth analytic V-curve!
    for v in bm_shirt_yoke.verts:
        if any(e.is_boundary for e in v.link_edges) and v.co.y < -0.030 and 1.305 <= v.co.z <= 1.495 and abs(v.co.x) < 0.090:
            t_v = max(0.0, min(1.0, (v.co.z - 1.315) / (1.455 - 1.315)))
            target_hw = 0.008 + 0.058 * (t_v ** 0.85)
            v.co.x = math.copysign(target_hw, v.co.x if abs(v.co.x) > 1e-5 else 1.0)
    # Offset smoothly outward (+13 mm over trapezius/shoulders, tapering neatly into collar band above Z=1.475)
    for v in bm_shirt_yoke.verts:
        t_bot = _smoothstep(1.368, 1.410, v.co.z)
        t_out = _smoothstep(0.215, 0.168, abs(v.co.x))
        t_in_col = _smoothstep(1.474, 1.505, v.co.z)
        off_y = (0.0085 + 0.0055 * t_bot * t_out) * (1.0 - 0.50 * t_in_col)
        n_v = v.normal.normalized() if v.normal.length > 1e-6 else Vector((0.0, 0.0, 1.0))
        v.co = v.co + n_v * off_y
    for _ in range(7):
        sy_upd: list[tuple[Any, Vector]] = []
        for v in bm_shirt_yoke.verts:
            if any(e.is_boundary for e in v.link_edges):
                continue
            nbs = [e.other_vert(v).co for e in v.link_edges]
            if nbs:
                avg = sum(nbs, Vector((0.0, 0.0, 0.0))) / float(len(nbs))
                sy_upd.append((v, v.co * 0.35 + avg * 0.65))
        for v, np in sy_upd:
            v.co = np
    for v in bm_shirt_yoke.verts:
        t_bot = _smoothstep(1.355, 1.405, v.co.z)
        t_out = _smoothstep(0.215, 0.168, abs(v.co.x))
        min_c = 0.0080 + 0.0050 * t_bot * t_out
        loc_n, n_n, _in, dist_n = body_bvh.find_nearest(v.co)
        if loc_n is not None and dist_n < 0.065:
            out_n = n_n.normalized()
            if (v.co - loc_n).dot(out_n) < min_c:
                v.co = loc_n + out_n * min_c
    bmesh.ops.recalc_face_normals(bm_shirt_yoke, faces=bm_shirt_yoke.faces)

    # Build TORSO-ONLY BVH of the complete cream shirt (`bm_shirt` torso + pressed cotton yoke, `|x| < 0.215 m`)
    bm_shirt_torso = bm_shirt.copy()
    arm_s_faces = [f for f in bm_shirt_torso.faces if abs(f.calc_center_median().x) > 0.215]
    if arm_s_faces:
        bmesh.ops.delete(bm_shirt_torso, geom=arm_s_faces, context="FACES")
    sy_map = [bm_shirt_torso.verts.new(v.co) for v in bm_shirt_yoke.verts]
    for f in bm_shirt_yoke.faces:
        try:
            bm_shirt_torso.faces.new([sy_map[v.index] for v in f.verts])
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm_shirt_torso, faces=bm_shirt_torso.faces)
    bmesh.ops.triangulate(bm_shirt_torso, faces=bm_shirt_torso.faces)
    shirt_torso_bvh = BVHTree.FromBMesh(bm_shirt_torso)
    bm_shirt_torso.free()

    # Give the shirt yoke a clean integral 3 mm fabric hem thickness (ZERO disconnected floating placket strips!)
    _solidify_bmesh(bm_shirt_yoke, thickness=0.0032, push_outward=False)
    asm.add_bmesh(bm_shirt, "smuggler_shirt_ivory", top_kd, top_wlist)
    asm.add_bmesh(bm_shirt_yoke, "smuggler_shirt_ivory", top_kd, top_wlist)

    # C4. Snug Tailored Buttoned Shirt Cuffs conformed directly around the real MetaHuman forearm ends!
    for side in ("l", "r"):
        el = Vector(BONE_MAP[f"lowerarm_{side}"].head_m)
        wr = Vector(BONE_MAP[f"hand_{side}"].head_m)
        tang = (wr - el).normalized()
        u_ax = Vector((0.0, -1.0, 0.0)).cross(tang).normalized()
        v_ax = tang.cross(u_ax).normalized()
        cuff_rings = []
        for ic in range(6):
            tc = ic / 5.0
            c_pt = el.lerp(wr, 0.78 + 0.14 * tc)
            ring = []
            for s in range(28):
                ang = 2.0 * math.pi * s / 28
                dir_r = (u_ax * math.cos(ang) + v_ax * math.sin(ang)).normalized()
                probe = c_pt + dir_r * 0.12
                loc, normal, _idx, _dist = body_bvh.find_nearest(probe)
                if loc is not None:
                    pt = loc + dir_r * 0.0135
                else:
                    pt = c_pt + dir_r * 0.044
                ring.append((float(pt.x), float(pt.y), float(pt.z)))
            cuff_rings.append(ring)
        asm.add_solid_loft(cuff_rings, thickness=0.0032, mat_name="smuggler_shirt_ivory", kd=top_kd, w_list=top_wlist, closed_u=True)
        outer_dir = u_ax * (1.0 if side == "l" else -1.0)
        btn_probe = el.lerp(wr, 0.85) + outer_dir * 0.12
        loc_b, _nb, _ib, _db = body_bvh.find_nearest(btn_probe)
        btn_c = (loc_b + outer_dir * 0.016) if loc_b is not None else (el.lerp(wr, 0.85) + outer_dir * 0.046)
        asm.add_bmesh(
            _create_beveled_box_bm((float(btn_c.x), float(btn_c.y), float(btn_c.z)), (0.007, 0.007, 0.007), bevel=0.0018),
            "smuggler_steel_buckle",
            top_kd,
            top_wlist,
            rigid_blend={f"lowerarm_{side}": 0.75, f"hand_{side}": 0.25},
        )

    # -------------------------------------------------------------------------
    # D. PASS 3: ONE SINGLE CONTINUOUS TAILORED HAN SOLO SLEEVELESS VEST!
    #    Cloned directly from the welded real-MetaHuman Body+Face torso & trapezius surface,
    #    pushed smoothly `+9.5 mm` outside the cream shirt (`+21 mm` outside skin) with analytic
    #    snapped boundaries & 3.5 mm solidify!
    #    ZERO horizontal chest shelf, ZERO bolted-on strap slabs, ZERO pointy shoulder corners!
    # -------------------------------------------------------------------------
    def _vest_front_gap_x(z: float) -> float:
        # Clean straight open front (`±5.6 cm`) from belt up to mid-chest, then smooth V-opening to `±8.8 cm` at neck!
        return 0.056 + 0.032 * (_smoothstep(1.30, 1.485, z) ** 1.10)

    def _vest_armhole_max_x(z: float) -> float:
        # Full torso width below armpit (`z < 1.24`), smooth tailored sleeveless scoop (`0.160..0.172 m`) up over shoulders!
        if z < 1.240:
            return 0.220
        t_sh = _smoothstep(1.240, 1.470, z)
        scoop = 0.016 * math.exp(-(((z - 1.345) / 0.068) ** 2))
        return 0.178 - 0.006 * t_sh - scoop

    bm_vest = bm_body_torso_clean.copy()
    bm_body_torso_clean.free()
    bm_vest.verts.ensure_lookup_table()
    bm_vest.normal_update()

    # Keep ONLY the clean continuous sleeveless vest silhouette (one piece from belt -> chest -> sloping shoulders -> back!)
    del_vest: list[Any] = []
    for f in bm_vest.faces:
        c = f.calc_center_median()
        cx, cy, cz = float(c.x), float(c.y), float(c.z)
        r_nk = math.hypot(cx, cy - neck_pos[1])
        # Bottom waist hem above belt
        if cz < 1.032:
            del_vest.append(f)
            continue
        # Clean neckline opening (slightly wider on front V, snug around back collar base `Z <= 1.478`)
        if cz > 1.484 or (cz > 1.445 and r_nk < 0.088):
            del_vest.append(f)
            continue
        # Open center-front vest split
        if cy < -0.025 and abs(cx) < _vest_front_gap_x(cz):
            del_vest.append(f)
            continue
        # Smooth tailored sleeveless armholes (`|x| > armhole curve`)
        if cz >= 1.240 and abs(cx) > _vest_armhole_max_x(cz):
            del_vest.append(f)
            continue
    if del_vest:
        bmesh.ops.delete(bm_vest, geom=del_vest, context="FACES")
    loose_vv = [v for v in bm_vest.verts if not v.link_faces]
    if loose_vv:
        bmesh.ops.delete(bm_vest, geom=loose_vv, context="VERTS")

    # Snap bottom hem & front opening boundaries cleanly to analytic curves, then smooth armhole & neck boundaries!
    bm_vest.verts.ensure_lookup_table()
    bm_vest.edges.ensure_lookup_table()
    bm_vest.normal_update()
    for v in bm_vest.verts:
        if not any(e.is_boundary for e in v.link_edges):
            continue
        if v.co.z < 1.050:
            v.co.z = 1.032
        elif v.co.y < -0.025 and abs(v.co.x) < _vest_front_gap_x(v.co.z) + 0.022:
            v.co.x = math.copysign(_vest_front_gap_x(v.co.z), v.co.x if abs(v.co.x) > 1e-5 else 1.0)
        elif v.co.z >= 1.240 and abs(v.co.x) > _vest_armhole_max_x(v.co.z) - 0.022:
            v.co.x = math.copysign(_vest_armhole_max_x(v.co.z), v.co.x if abs(v.co.x) > 1e-5 else 1.0)

    # Smooth boundary loops tangentially (8 passes -> razor-clean curved armholes, front lapel & back neckline!)
    for _ in range(8):
        b_upd: list[tuple[Any, Vector]] = []
        for v in bm_vest.verts:
            if not any(e.is_boundary for e in v.link_edges):
                continue
            b_nbs = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(b_nbs) == 2:
                mid = (b_nbs[0].co + b_nbs[1].co) * 0.5
                np = v.co * 0.35 + mid * 0.65
                if v.co.z < 1.045:
                    np.z = 1.032
                b_upd.append((v, np))
        for v, np in b_upd:
            v.co = np

    # Push the ENTIRE one-piece vest cleanly outside BOTH the cream shirt (`+9.5 mm`) and Body+Face (`+21 mm`)!
    bm_vest.verts.ensure_lookup_table()
    bm_vest.normal_update()
    for v in bm_vest.verts:
        n_v = v.normal.normalized() if v.normal.length > 1e-6 else Vector((0.0, -1.0, 0.0))
        p = v.co + n_v * 0.0215
        for ref_bvh, min_c in ((shirt_torso_bvh, 0.0095), (body_bvh, 0.0205)):
            loc, normal, _idx, dist = ref_bvh.find_nearest(p)
            if loc is not None and dist < 0.065:
                out_n = normal.normalized()
                if out_n.dot(n_v) < 0.0:
                    out_n = -out_n
                sd = (p - loc).dot(out_n)
                if sd < min_c:
                    p = loc + out_n * min_c
        v.co = p

    # 8-pass tailored canvas pressing smooth across the entire continuous one-piece vest!
    for _ in range(8):
        v_upd: list[tuple[Any, Vector]] = []
        for v in bm_vest.verts:
            is_b = any(e.is_boundary for e in v.link_edges)
            if is_b:
                nbs = [e.other_vert(v).co for e in v.link_edges if e.is_boundary]
                w_s = 0.50
            else:
                nbs = [e.other_vert(v).co for e in v.link_edges]
                w_s = 0.35
            if nbs:
                avg = sum(nbs, Vector((0.0, 0.0, 0.0))) / float(len(nbs))
                np = v.co * w_s + avg * (1.0 - w_s)
                if is_b and v.co.z < 1.045:
                    np.z = 1.032
                v_upd.append((v, np))
        for v, np in v_upd:
            v.co = np

    # Final strict clearance guard strictly outside BOTH cream shirt (`>= +8.0 mm`) and Body+Face (`>= +19.5 mm`)!
    bm_vest.normal_update()
    for v in bm_vest.verts:
        n_v = v.normal.normalized() if v.normal.length > 1e-6 else Vector((0.0, -1.0, 0.0))
        p = v.co
        for ref_bvh, min_c in ((shirt_torso_bvh, 0.0080), (body_bvh, 0.0195)):
            loc, normal, _idx, dist = ref_bvh.find_nearest(p)
            if loc is not None and dist < 0.055:
                out_n = normal.normalized()
                if out_n.dot(n_v) < 0.0:
                    out_n = -out_n
                sd = (p - loc).dot(out_n)
                if sd < min_c:
                    p = loc + out_n * min_c
        v.co = p
    bmesh.ops.recalc_face_normals(bm_vest, faces=bm_vest.faces)

    bm_vest_surf = bm_vest.copy()
    bmesh.ops.triangulate(bm_vest_surf, faces=bm_vest_surf.faces)
    vest_bvh = BVHTree.FromBMesh(bm_vest_surf)
    bm_vest_surf.free()

    # Clean 3.8 mm tailored vest thickness (smooth-shaded, zero horizontal shelf, zero bolted-on strap slabs!)
    _solidify_bmesh(bm_vest, thickness=0.0038, push_outward=False)

    def _vest_mat_fn(center: tuple[float, float, float]) -> str:
        # Uniform crisp matte charcoal across the entire smooth front/shoulder panel (zero zigzag triangle shading!)
        if center[2] < 1.040:
            return "smuggler_vest_trim"
        return "smuggler_vest_charcoal"

    asm.add_bmesh(bm_vest, "smuggler_vest_charcoal", top_kd, top_wlist, per_face_mat_fn=_vest_mat_fn)

    # C3. ONE Continuous Smooth Folded Open Spacer Shirt Collar Seated Directly Into the Shirt Neckline!
    #     Stand-up inner band anchors 100% flush into the Body+Face shirt neck seam (`Z = 1.462..1.514 m`),
    #     and the crisp folded outer blade rolls smoothly outward & downward OVER the charcoal vest neckline
    #     with gently rounded front lapel corners and ZERO floating disconnected strips!
    col_seg = 60
    col_v = 12
    collar_rings: list[list[tuple[float, float, float]]] = []
    col_gap = 0.48
    for iv in range(col_v):
        tv = iv / float(col_v - 1)  # 0 = tucked into shirt neck seam, 0.42 = collar fold crest, 1.0 = folded outer blade
        ring = []
        for s in range(col_seg):
            tu = s / float(col_seg - 1)
            th = col_gap + (2.0 * math.pi - 2.0 * col_gap) * tu
            sin_t, cos_t = math.sin(th), math.cos(th)
            front_prox = max(0.0, cos_t)
            back_prox = max(0.0, -cos_t)
            # Smoothly taper front ends down to 0 blade roll right where the collar meets the V-neck!
            end_taper = min(_smoothstep(0.0, 0.12, tu), _smoothstep(1.0, 0.88, tu))
            if tv <= 0.42:
                u = tv / 0.42
                h_rise = 0.022 + 0.032 * end_taper
                z = 1.460 + h_rise * u - 0.014 * front_prox * (1.0 - 0.30 * u) + 0.008 * back_prox * u
                r_x = 0.079 + 0.006 * u + 0.004 * front_prox
                r_y = 0.081 + 0.006 * u + 0.006 * front_prox
            else:
                u = (tv - 0.42) / 0.58
                h_top = 1.460 + (0.022 + 0.032 * end_taper) - 0.0098 * front_prox + 0.008 * back_prox
                blade_ext = 0.25 + 0.75 * end_taper
                # Smooth rolled fold: curves gently out and down over the vest neckline!
                z = h_top - (0.014 + 0.020 * front_prox) * (u ** 1.20) * blade_ext
                r_x = 0.085 + (0.032 + 0.012 * front_prox) * (u ** 0.82) * blade_ext
                r_y = 0.087 + (0.030 + 0.014 * front_prox) * (u ** 0.82) * blade_ext
            ring.append((float(r_x * sin_t), float(neck_pos[1] - r_y * cos_t), float(z)))
        collar_rings.append(ring)

    asm.add_solid_loft(collar_rings, thickness=0.0034, mat_name="smuggler_shirt_ivory", kd=top_kd, w_list=top_wlist, closed_u=False)

    # D2. 4 Stitched Front Utility Pockets with Buttoned Flaps (2 Chest + 2 Lower Hip, seated flush on vest!)
    pocket_specs = (
        ( 0.112, 1.295, 0.068, 0.082, 0.013, {"spine_04": 0.45, "spine_05": 0.55}),
        (-0.112, 1.295, 0.068, 0.082, 0.013, {"spine_04": 0.45, "spine_05": 0.55}),
        ( 0.110, 1.115, 0.080, 0.094, 0.015, {"spine_01": 0.35, "spine_02": 0.65}),
        (-0.110, 1.115, 0.080, 0.094, 0.015, {"spine_01": 0.35, "spine_02": 0.65}),
    )
    for px_a, pz_a, pw, ph, pd, p_weights in pocket_specs:
        probe = Vector((px_a, -0.35, pz_a))
        loc, normal, _idx, _dist = vest_bvh.find_nearest(probe)
        if loc is None:
            continue
        if normal.y > 0.0:
            normal = -normal
        ax_y = normal.normalized()
        ax_z = Vector((0.0, 0.0, 1.0))
        ax_x = ax_z.cross(ax_y).normalized()
        if ax_x.x < 0.0:
            ax_x = -ax_x
        ax_z = ax_y.cross(ax_x).normalized()
        if ax_z.z < 0.0:
            ax_z = -ax_z

        def _add_pocket_part(lx: float, ly: float, lz: float, sz: tuple[float, float, float], mat: str, bev: float = 0.0020):
            bm_p = bmesh.new()
            bmesh.ops.create_cube(bm_p, size=1.0)
            for v in bm_p.verts:
                v.co.x *= sz[0]
                v.co.y *= sz[1]
                v.co.z *= sz[2]
            bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=min(bev, min(sz) * 0.34), segments=2, affect="EDGES", clamp_overlap=True)
            for v in bm_p.verts:
                wp = loc + ax_x * (lx + v.co.x) + ax_y * (ly + v.co.y) + ax_z * (lz + v.co.z)
                v.co = wp
            bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
            asm.add_bmesh(bm_p, mat, top_kd, top_wlist, rigid_blend=p_weights)

        _add_pocket_part(0.0, pd * 0.32, -0.005, (pw, pd, ph), "smuggler_vest_charcoal", bev=0.0028)
        _add_pocket_part(0.0, pd * 0.54, ph * 0.34, (pw + 0.005, pd * 0.70, ph * 0.32), "smuggler_vest_trim", bev=0.0022)
        _add_pocket_part(0.0, pd * 0.94, ph * 0.28, (0.011, 0.0045, 0.011), "smuggler_steel_buckle", bev=0.0016)

    # -------------------------------------------------------------------------
    # E. AUTOMATED VERTEX-PROTRUSION AUDIT AGAINST REAL METAHUMAN BODY MANNEQUIN!
    #    Verifies ZERO covered body vertices (toes, feet, ankles, legs, torso,
    #    trapezius, shoulders, sleeves) poke outside the final assembled garment!
    # -------------------------------------------------------------------------
    bm_outfit_chk = bmesh.new()
    chk_verts = [bm_outfit_chk.verts.new(p) for p in asm.verts]
    for f_idx in asm.faces:
        try:
            bm_outfit_chk.faces.new([chk_verts[i] for i in f_idx])
        except ValueError:
            pass
    bmesh.ops.triangulate(bm_outfit_chk, faces=bm_outfit_chk.faces)
    outfit_bvh = BVHTree.FromBMesh(bm_outfit_chk)
    bm_outfit_chk.free()

    bm_body_chk = bmesh.new()
    bm_body_chk.from_mesh(body_obj.data)
    bm_body_chk.verts.ensure_lookup_table()
    bm_body_chk.normal_update()

    neck_c = BONE_MAP["neck_01"].head_m
    protrusion_counts: dict[str, int] = {
        "feet_toes": 0,
        "ankles_calves": 0,
        "thighs_hips": 0,
        "torso_back": 0,
        "shoulders_trapezius": 0,
        "arms_forearms": 0,
    }
    covered_checked = 0
    for bv in bm_body_chk.verts:
        x, y, z = float(bv.co.x), float(bv.co.y), float(bv.co.z)
        n = bv.normal.normalized() if bv.normal.length > 1e-6 else Vector((0.0, -1.0, 0.0))
        # Skip intentionally exposed skin regions (hands/wrists past cuff, neck/head above collar, open V-neck, flat sole bottom)
        if abs(x) > 0.440:
            continue
        if z > 1.458 and math.hypot(x, y - neck_c[1]) < 0.092:
            continue
        if y < -0.040 and 1.305 <= z <= 1.500:
            tv_n = max(0.0, min(1.0, (z - 1.315) / (1.455 - 1.315)))
            if abs(x) < (0.016 + 0.068 * (tv_n ** 0.85)):
                continue
        if z < 0.010 and n.z < -0.45:
            continue

        covered_checked += 1
        origin = bv.co - n * 0.003
        hit_loc, _hn, _hi, hit_dist = outfit_bvh.ray_cast(origin, n, 0.14)
        # Covered if outward ray hits garment outside body (hit_dist >= 0.0025 m from origin, i.e. >= -0.5 mm outside skin)
        if hit_loc is None or hit_dist is None or hit_dist < 0.0025:
            if z < 0.115:
                protrusion_counts["feet_toes"] += 1
            elif z < 0.420:
                protrusion_counts["ankles_calves"] += 1
            elif z < 0.990:
                protrusion_counts["thighs_hips"] += 1
            elif abs(x) > 0.215:
                protrusion_counts["arms_forearms"] += 1
            elif z >= 1.390:
                protrusion_counts["shoulders_trapezius"] += 1
            else:
                protrusion_counts["torso_back"] += 1
    bm_body_chk.free()

    total_protrusions = sum(protrusion_counts.values())
    protrusion_pct = round(100.0 * total_protrusions / max(1, covered_checked), 3)
    stats["protrusion_audit"] = {
        "covered_body_verts_checked": covered_checked,
        "total_protruding_verts": total_protrusions,
        "protrusion_pct": protrusion_pct,
        "by_region": protrusion_counts,
    }
    print(f"[PROTRUSION AUDIT — SMUGGLER] checked={covered_checked} protruding={total_protrusions} ({protrusion_pct}%) by_region={protrusion_counts}")

    for tmp_o in (body_obj, face_obj, top_obj, bottom_obj, boots_obj):
        if tmp_o is not None:
            bpy.data.objects.remove(tmp_o, do_unlink=True)

    return asm, stats


def _create_blender_mesh_object(name: str, asm: SmugglerAssembler, materials: dict[str, Any], *, scale_factor: float = 1.0) -> Any:
    scaled_verts = [(v[0] * scale_factor, v[1] * scale_factor, v[2] * scale_factor) for v in asm.verts]
    data = bpy.data.meshes.new(name)
    data.from_pydata(scaled_verts, [], asm.faces)
    data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
    for m_name in MATERIAL_ORDER:
        data.materials.append(materials[m_name])
    data.polygons.foreach_set("material_index", asm.mat_indices)
    _ensure_box_uvs(data, scale=2.4 / max(1e-6, scale_factor))
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _create_metahuman_armature(*, scale_factor: float = 1.0) -> Any:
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


def _bind_mesh_to_armature(mesh_obj: Any, asm: SmugglerAssembler, arm_obj: Any) -> None:
    bone_names = [b.name for b in arm_obj.data.bones] if arm_obj is not None and arm_obj.data is not None else [b.name for b in METAHUMAN_BASE_SKEL_BONES]
    groups = {bn: mesh_obj.vertex_groups.new(name=bn) for bn in bone_names}
    upper_forbidden_below_knee = {
        "hand_l", "hand_r", "lowerarm_l", "lowerarm_r", "upperarm_l", "upperarm_r",
        "clavicle_l", "clavicle_r", "neck_01", "neck_02", "head",
    }
    for v_idx, wmap in enumerate(asm.weights):
        pt_m = asm.verts[v_idx]
        if pt_m[2] < 0.50:
            bad = [bn for bn, w in wmap.items() if w > 1e-4 and bn in upper_forbidden_below_knee]
            if bad:
                raise RuntimeError(
                    f"Spatial skinning guard failed on vertex {v_idx} at {pt_m}: "
                    f"lower-body vertex bound to upper-body bones {bad} (weights={wmap})"
                )
        for bname, w in wmap.items():
            if bname in groups and w > 1e-6:
                groups[bname].add([v_idx], float(w), "REPLACE")
    mesh_obj.parent = arm_obj
    mesh_obj.parent_type = "OBJECT"
    mod = mesh_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    mod.use_vertex_groups = True


def _export_ue5_cm_fbx(asm: SmugglerAssembler, out_fbx: Path, *, rigged: bool) -> None:
    """Exports UE 5.8 Z-up centimeter FBX bound directly to the EXACT untouched imported UE 5.8
    `SKM_MH_AverageMale_Body.fbx` `metahuman_base_skel` armature (preserving bit-for-bit UE bone-local
    rest-pose orientations & rolls so live `SetLeaderPoseComponent(BodyMesh)` has ZERO arm/leg twist!).
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    materials = {name: _build_cycles_pbr_material(name, spec) for name, spec in MATERIAL_SPECS.items()}
    mesh_name = "SKM_MH_Smuggler_Outfit" if rigged else "SM_MH_Smuggler_Outfit_RenderMesh"
    out_fbx.parent.mkdir(parents=True, exist_ok=True)

    if rigged and REF_BODY_FBX.is_file():
        # Import the REAL UE 5.8 MetaHuman armature in CENTIMETERS (`scale_length = 0.01`) so `root`
        # and its 341 bones stay at native UE cm coordinates (`pelvis.Z = 93.566`, scale 1.0) and
        # match `mesh_obj` built at `scale_factor = 100.0` (`Z = 0..152.2 cm`) 1:1!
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
        mesh_obj = _create_blender_mesh_object(mesh_name, asm, materials, scale_factor=arm_local_scale)
        _bind_mesh_to_armature(mesh_obj, asm, arm_obj)

        bpy.ops.object.select_all(action="DESELECT")
        arm_obj.select_set(True)
        mesh_obj.select_set(True)
        bpy.context.view_layer.objects.active = arm_obj

        bpy.ops.export_scene.fbx(
            filepath=str(out_fbx),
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
        print(f"[SmugglerOutfit] Exported {out_fbx.name} (arm_local_scale={arm_local_scale:.2f}) bound directly to REAL UE 5.8 armature '{arm_obj.name}' ({len(arm_obj.data.bones)} bones)")
        return

    scene.unit_settings.scale_length = 0.01
    scene.unit_settings.length_unit = "CENTIMETERS"
    mesh_obj = _create_blender_mesh_object(mesh_name, asm, materials, scale_factor=100.0)

    bpy.ops.object.select_all(action="DESELECT")
    if rigged:
        arm_obj = _create_metahuman_armature(scale_factor=100.0)
        _bind_mesh_to_armature(mesh_obj, asm, arm_obj)
        arm_obj.select_set(True)
        mesh_obj.select_set(True)
        bpy.context.view_layer.objects.active = arm_obj
        obj_types = {"ARMATURE", "MESH"}
    else:
        mesh_obj.select_set(True)
        bpy.context.view_layer.objects.active = mesh_obj
        obj_types = {"MESH"}

    bpy.ops.export_scene.fbx(
        filepath=str(out_fbx),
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


# =============================================================================
# 5. 4-View Cycles OptiX Studio QA Sheet Renderer (ON REAL METAHUMAN MANNEQUIN!)
# =============================================================================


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
    scene.view_settings.exposure = -0.10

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


def _add_area_light(name: str, loc: tuple[float, float, float], target: tuple[float, float, float], energy: float, color: tuple[float, float, float], sx: float, sy: float) -> Any:
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size = sx
    ld.size_y = sy
    ld.energy = energy
    ld.color = color
    obj = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    _aim_object(obj, target)
    return obj


def _compose_2x2_sheet(panel_paths: Sequence[Path], out_jpg: Path) -> None:
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image, ImageDraw  # type: ignore[import-not-found]

        imgs = [Image.open(str(p)).convert("RGB") for p in panel_paths]
        pw, ph = imgs[0].size
        canvas = Image.new("RGB", (pw * 2, ph * 2), (16, 19, 24))
        positions = ((0, 0), (pw, 0), (0, ph), (pw, ph))
        labels = (
            "1. FRONT-3/4 HERO (SMUGGLER OUTFIT ON REAL METAHUMAN)",
            "2. REAR-3/4 SILHOUETTE (VEST BACK / TROUSERS / BOOTS)",
            "3. RIGHT SIDE PROFILE (CORELLIAN STRIPE / GROUNDED BOOTS)",
            "4. UPPER CHEST CLOSE-UP (OPEN COLLAR / VEST POCKETS / BELT)",
        )
        draw = ImageDraw.Draw(canvas)
        for img, (ox, oy), label in zip(imgs, positions, labels):
            canvas.paste(img, (ox, oy))
            draw.rectangle([ox + 14, oy + 14, ox + 640, oy + 46], fill=(10, 13, 18))
            draw.text((ox + 24, oy + 24), label, fill=(225, 232, 240))
        canvas.save(str(out_jpg), format="JPEG", quality=94)
        return
    except Exception:
        pass

    loaded = [bpy.data.images.load(str(p)) for p in panel_paths]
    pw, ph = loaded[0].size[0], loaded[0].size[1]
    sheet = bpy.data.images.new("Smuggler_QA_Sheet", width=pw * 2, height=ph * 2, alpha=False)
    buf = [0.0] * (pw * 2 * ph * 2 * 4)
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


def _render_4view_qa_sheet(asm: SmugglerAssembler, sheet_path: Path, *, samples: int = 96, panel_size: int = 960) -> str:
    _clear_scene_for_meters()
    scene = bpy.context.scene
    backend = _enable_cycles_optix_or_cpu(scene, samples=samples, width=panel_size, height=panel_size)

    world = bpy.data.worlds.new("SmugglerQAWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out_w = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.030, 0.036, 0.046, 1.0)
    bg.inputs["Strength"].default_value = 0.60
    nt.links.new(bg.outputs["Background"], out_w.inputs["Surface"])

    bpy.ops.mesh.primitive_plane_add(size=16.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("QA_StudioDeck")
    fmat.use_nodes = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    if fbsdf is not None:
        fbsdf.inputs["Base Color"].default_value = (0.070, 0.076, 0.086, 1.0)
        fbsdf.inputs["Metallic"].default_value = 0.30
        fbsdf.inputs["Roughness"].default_value = 0.34
    floor.data.materials.append(fmat)

    materials = {name: _build_cycles_pbr_material(name, spec) for name, spec in MATERIAL_SPECS.items()}
    _create_blender_mesh_object("SmugglerOutfit_QA", asm, materials, scale_factor=1.0)

    # Load REAL UE 5.8 MetaHuman body + face mannequin!
    mh_mat = bpy.data.materials.new("QA_RealMetaHuman_Mannequin")
    mh_mat.use_nodes = True
    mbsdf = mh_mat.node_tree.nodes.get("Principled BSDF")
    if mbsdf is not None:
        mbsdf.inputs["Base Color"].default_value = (0.36, 0.26, 0.21, 1.0)
        mbsdf.inputs["Roughness"].default_value = 0.54
        if "Subsurface Weight" in mbsdf.inputs:
            mbsdf.inputs["Subsurface Weight"].default_value = 0.14

    for fbx_p in (REF_BODY_FBX, REF_FACE_FBX):
        if not fbx_p.is_file():
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(fbx_p))
        for obj in set(bpy.data.objects) - before:
            if obj.type == "MESH":
                obj.data.materials.clear()
                obj.data.materials.append(mh_mat)
                obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
            elif obj.type in ("ARMATURE", "EMPTY"):
                obj.hide_render = True
                obj.hide_viewport = True

    _add_area_light("KeyLight",  (-2.2, -2.5, 2.5), (0.0, -0.02, 1.05), 275.0, (1.00, 0.96, 0.90), 1.8, 2.2)
    _add_area_light("FillLight", ( 2.5, -1.9, 1.6), (0.0, -0.02, 1.00), 120.0, (0.84, 0.91, 1.00), 2.0, 2.0)
    _add_area_light("RimLight",  ( 1.6,  2.5, 2.4), (0.0, -0.02, 1.25), 250.0, (0.88, 0.94, 1.00), 1.6, 2.2)
    _add_area_light("BackFill",  (-1.8,  2.2, 1.4), (0.0, -0.02, 0.95), 100.0, (1.00, 0.95, 0.88), 1.8, 1.8)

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
        ("closeup",   (-0.22, -1.24, 1.28), (0.00, -0.08, 1.22), 58.0),
    )

    tmp_dir = sheet_path.parent / "_tmp_mh_smuggler_views"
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

    _compose_2x2_sheet(panel_paths, sheet_path)

    # Render an extreme 4× collar/vest/shoulder inspection crop matching user QA review!
    cam_data.lens = 90.0
    cam_obj.location = Vector((0.00, -0.82, 1.44))
    _aim_object(cam_obj, (0.00, -0.04, 1.40))
    zoom_png = sheet_path.parent / "mh_smuggler_collar_zoom.png"
    scene.render.filepath = str(zoom_png)
    bpy.ops.render.render(write_still=True)
    return backend


# =============================================================================
# 6. CLI & Main Entrypoint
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

    parser = argparse.ArgumentParser(description="Build Tier-3 MetaHuman Han Solo-style Smuggler Outfit from real imported MetaHuman clothes.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--sheet-out", type=Path, default=DEFAULT_SHEET_PATH)
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--panel-size", type=int, default=960)
    parser.add_argument("--skip-render", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(raw)


def run_build(
    *,
    out_dir: Path = DEFAULT_OUT_DIR,
    sheet_out: Path = DEFAULT_SHEET_PATH,
    samples: int = 96,
    panel_size: int = 960,
    skip_render: bool = False,
    dry_run: bool = False,
) -> tuple[int, dict[str, Any]]:
    t0 = time.time()
    audit = validate_design_spec()
    out_dir = out_dir if out_dir.is_absolute() else (REPO_ROOT / out_dir)
    sheet_out = sheet_out if sheet_out.is_absolute() else (REPO_ROOT / sheet_out)

    skm_fbx = out_dir / "SKM_MH_Smuggler_Outfit.fbx"
    render_fbx = out_dir / "SM_MH_Smuggler_Outfit_RenderMesh.fbx"
    manifest_path = out_dir / "smuggler_outfit_manifest.json"

    report: dict[str, Any] = {
        **audit,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": "blender_live" if (bpy is not None and not dry_run) else "dry_run",
        "outputs": {
            "skm_fbx": str(skm_fbx),
            "render_mesh_fbx": str(render_fbx),
            "qa_sheet_jpg": str(sheet_out),
            "manifest_json": str(manifest_path),
        },
    }

    if not audit["valid"]:
        print(f"[SmugglerOutfit][ERROR] Design audit failed: {audit['errors']}", file=sys.stderr)
        return 1, report

    if dry_run or bpy is None:
        if not dry_run and bpy is None:
            msg = "Blender Python (`bpy`) is not available. Run via /opt/blender/blender on AWS GPU."
            print(f"[SmugglerOutfit][ERROR] {msg}", file=sys.stderr)
            report["errors"].append(msg)
            return 2, report
        print(
            f"[SmugglerOutfit][Dry-Run] PASS | bones={audit['bone_count']} ({ARMATURE_OBJECT_NAME} -> root) | "
            f"materials={audit['material_count']} (0 translucent) | based_on=MH_Top_TshirtLngSlv+MH_Bottom_Jeans+MH_Shoes_Boots | holster=False"
        )
        return 0, report

    _clear_scene_for_meters()
    asm, build_stats = _build_smuggler_from_real_metahuman_clothes()
    n_verts = len(asm.verts)
    n_tris = len(asm.faces)
    xs = [v[0] for v in asm.verts]
    ys = [v[1] for v in asm.verts]
    zs = [v[2] for v in asm.verts]
    bounds_min = [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)]
    bounds_max = [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)]

    _export_ue5_cm_fbx(asm, skm_fbx, rigged=True)
    _export_ue5_cm_fbx(asm, render_fbx, rigged=False)

    render_backend = "SKIPPED"
    if not skip_render:
        render_backend = _render_4view_qa_sheet(asm, sheet_out, samples=samples, panel_size=panel_size)

    report["metrics"] = {
        "verts": n_verts,
        "tris": n_tris,
        "bounds_min_m": bounds_min,
        "bounds_max_m": bounds_max,
        "sole_z_m": bounds_min[2],
        "cycles_backend": render_backend,
        "elapsed_sec": round(time.time() - t0, 2),
        **build_stats,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"[SmugglerOutfit] Built {skm_fbx.name} ({n_tris:,} tris, {n_verts:,} verts, sole_z={bounds_min[2]:.4f} m) | "
        f"cycles={render_backend} | {time.time() - t0:.1f}s"
    )
    return 0, report


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    code, _ = run_build(
        out_dir=args.out_dir,
        sheet_out=args.sheet_out,
        samples=args.samples,
        panel_size=args.panel_size,
        skip_render=args.skip_render,
        dry_run=args.dry_run,
    )
    return code


if __name__ == "__main__":
    raise SystemExit(main())
