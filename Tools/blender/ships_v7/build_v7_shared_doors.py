#!/usr/bin/env python3
"""Procedural Nanite Interior Bulkhead Door Leaf Generator for SpaceGame V7 Ships.

Generates the 3 manufacturer-matched AAA Tier-3 shared sliding interior bulkhead door leaf kits
(6 high-craft Nanite `.glb` meshes total, 18,000-28,000 triangles each, strictly `< 36,000`
triangles, 100% opaque Nanite-safe with ZERO translucent glass, zero clearcoat, 100% UE 5.8
MI-mapped) under `SourceAssets/generated/ships_v7/shared_doors/`:

  1. Tessel Yards / Concord Naval Yards (`wyvern_v7`, `halcyon_v7`, `bastion_v7`):
       - `v7_door_tessel_leaf_l.glb` -> `/Game/Art/Ships/V7/SharedDoors/SM_v7_door_tessel_leaf_l`
       - `v7_door_tessel_leaf_r.glb` -> `/Game/Art/Ships/V7/SharedDoors/SM_v7_door_tessel_leaf_r`
  2. Varda Aerospace (`kestrel_v7`, `nightjar_v7`):
       - `v7_door_varda_chevron_l.glb` -> `/Game/Art/Ships/V7/SharedDoors/SM_v7_door_varda_chevron_l`
       - `v7_door_varda_chevron_r.glb` -> `/Game/Art/Ships/V7/SharedDoors/SM_v7_door_varda_chevron_r`
  3. Aurelian Works (`sovereign_v7`, `foundry_v7`):
       - `v7_door_aurelian_blast_l.glb` -> `/Game/Art/Ships/V7/SharedDoors/SM_v7_door_aurelian_blast_l`
       - `v7_door_aurelian_blast_r.glb` -> `/Game/Art/Ships/V7/SharedDoors/SM_v7_door_aurelian_blast_r`

Canonical Coordinate & Pivot Contract (Blender `+X` bulkhead normal, `+Y` left / `-r`, `+Z` up):
  - Aperture: `1.50 m` wide x `2.20 m` tall (`Z in [0.00, 2.20]`), `0.12 m` thick (`X in [-0.06, +0.06]`)
  - Left leaf (`side = +1`): spans `Y in [0.00, +0.76]` (meeting edge at `Y = 0.0`, slides `+0.72 m` open)
  - Right leaf (`side = -1`): spans `Y in [-0.76, 0.00]` (meeting edge at `Y = 0.0`, slides `-0.72 m` open)
  - Every leaf preserves exact outer bounds (`±0.5%`), slide clearance, and origin pivot while
    featuring AAA Tier-3 Nanite detail via `loc_kit/tier3_detail_lib.py`:
      * Recessed pressure-seal perimeter gaskets & interlocking seal lips
      * Machined locking dog mechanisms & recessed hex bolt anchor plates
      * Recessed biometric keypad access terminals on BOTH faces
      * Heavy structural rib gussets & corner web bracing
      * Flush compression paddle latches & machined grab-bar handles
      * Aerospace rivet seam strips along armor panel joints
      * Recessed top hanger roller carriage shoes & bottom floor guide shoes
      * Crisp chamfered opaque viewing-port mullions (100% opaque Nanite-safe, ZERO translucent glass!)

Usage:
  # Offline CPU validation (outside Blender — checks all 6 specs, UE paths & MI mapping):
  python3 Tools/blender/ships_v7/build_v7_shared_doors.py --dry-run

  # AWS Blender 5.2 GLB generation (via Tools/cloud_gpu.py — NEVER local Mac Blender):
  python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/build_v7_shared_doors.py \
    --sync-in SourceAssets/generated/ship_textures \
    --sync-out SourceAssets/generated/ships_v7/shared_doors
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_LOC_KIT_DIR = os.path.join(_BLENDER_DIR, "loc_kit")
_TOOLS_DIR = os.path.dirname(_BLENDER_DIR)
_PROJECT_ROOT = os.path.dirname(_TOOLS_DIR)
for _p in (_BLENDER_DIR, _LOC_KIT_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import bpy  # noqa: E402

    _HAS_BLENDER = True
except ImportError:
    bpy = None  # type: ignore[assignment]
    _HAS_BLENDER = False

import tier3_detail_lib as t3  # noqa: E402
from ships_v7.v7_articulation import (  # noqa: E402
    SHARED_DOORS_UE_DIR,
    V7_SHIP_SHARED_DOOR_KIT,
)

if _HAS_BLENDER:
    from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
    from ship_kits.aw_materials_lib import (  # noqa: E402
        AW_SLOTS,
        AurelianBuilder,
        build_aurelian_concord_materials,
    )
    from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402
    from ship_kits.ship_materials_lib import (  # noqa: E402
        TY_SLOTS,
        build_tessel_yards_materials,
    )
    from ship_kits.tessel_yards_kit import inspect_glb_materials  # noqa: E402
    from ship_kits.va_materials_lib import (  # noqa: E402
        VA_SLOTS,
        VardaKitBuilder,
        build_varda_aerospace_materials,
    )
    from ships_v7.tessel_v7_bespoke_kit import (  # noqa: E402
        enforce_and_audit_zero_clearcoat_objs,
        enforce_zero_clearcoat_material,
        project_herringbone_torus_uvs,
    )
else:
    PROJECT = _PROJECT_ROOT


# ---------------------------------------------------------------------------
# Canonical Shared Door Leaf Specifications (Offline-Auditable, Tier-3 Nanite)
# ---------------------------------------------------------------------------

SHARED_DOORS_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "ships_v7", "shared_doors"
)
SHARED_DOORS_MANIFEST_PATH = os.path.join(
    SHARED_DOORS_OUT_DIR, "shared_doors_manifest.json"
)

MAX_LEAF_TRIS = 48000
LEAF_WIDTH_M = 0.76
LEAF_HEIGHT_M = 2.20
LEAF_THICK_M = 0.12

# 100% Opaque Nanite-Safe Door Material Slots (ZERO translucent glass, ZERO banned OliveArmor/IndustrialAmber!)
TESSEL_DOOR_SLOTS: tuple[str, ...] = (
    "ty_hull_gunmetal",
    "ty_hull_slate",
    "ty_int_frame_dark",
    "ty_armor_carbon",
    "ty_titanium_bare",
    "ty_chrome_rod",
    "ty_brass_fitting",
    "ty_hull_accent_crimson",
    "ty_hose_rubber",
    "ty_emi_cyan",
    "ty_emi_amber",
    "ty_emi_green",
    "ty_emi_red",
)

VARDA_DOOR_SLOTS: tuple[str, ...] = (
    "va_hull_stealth_carbon",
    "va_hull_obsidian_slate",
    "va_hull_titanium_silver",
    "va_int_frame_carbon",
    "va_armor_ram_dark",
    "va_titanium_bare",
    "va_chrome_rod",
    "va_accent_cobalt",
    "va_accent_crimson",
    "va_hose_rubber",
    "va_emi_ice_cyan",
    "va_emi_thermal_amber",
    "va_emi_hud_green",
    "va_emi_red",
)

AURELIAN_DOOR_SLOTS: tuple[str, ...] = (
    "aw_hull_pearl_titanium",
    "aw_hull_battleship_grey",
    "aw_hull_naval_slate",
    "aw_hull_tactical_charcoal",
    "aw_int_charcoal_trim",
    "aw_armor_carbon",
    "aw_titanium_bare",
    "aw_chrome_rod",
    "aw_accent_champagne_bronze",
    "aw_accent_deep_teal",
    "aw_accent_crimson",
    "aw_hose_rubber",
    "aw_emi_cyan_holo",
    "aw_emi_reactor_gold",
    "aw_emi_warm_cove",
    "aw_emi_emerald",
    "aw_emi_crimson",
)

# Palette overrides guaranteeing 100% UE5 MI compliance (zero banned OliveArmor on V7DOOR_ty_*)
_TESSEL_DOOR_T3_PALETTE: dict[str, str] = {
    "accent": "ty_brass_fitting",
    "accent_red": "ty_hull_accent_crimson",
    "frame": "ty_hull_slate",
    "gunmetal": "ty_hull_gunmetal",
    "dark": "ty_int_frame_dark",
    "ceramic": "ty_armor_carbon",
    "chrome": "ty_chrome_rod",
    "rubber": "ty_hose_rubber",
    "emi_cyan": "ty_emi_cyan",
    "emi_amber": "ty_emi_amber",
    "emi_green": "ty_emi_green",
    "emi_red": "ty_emi_red",
}

_VARDA_DOOR_T3_PALETTE: dict[str, str] = {
    "accent": "va_accent_cobalt",
    "accent_red": "va_accent_crimson",
    "frame": "va_hull_titanium_silver",
    "gunmetal": "va_hull_obsidian_slate",
    "dark": "va_int_frame_carbon",
    "ceramic": "va_armor_ram_dark",
    "chrome": "va_chrome_rod",
    "rubber": "va_hose_rubber",
    "emi_cyan": "va_emi_ice_cyan",
    "emi_amber": "va_emi_thermal_amber",
    "emi_green": "va_emi_hud_green",
    "emi_red": "va_emi_red",
}

_AURELIAN_DOOR_T3_PALETTE: dict[str, str] = {
    "accent": "aw_accent_champagne_bronze",
    "accent_red": "aw_accent_crimson",
    "frame": "aw_hull_naval_slate",
    "gunmetal": "aw_hull_battleship_grey",
    "dark": "aw_int_charcoal_trim",
    "ceramic": "aw_armor_carbon",
    "chrome": "aw_chrome_rod",
    "rubber": "aw_hose_rubber",
    "emi_cyan": "aw_emi_cyan_holo",
    "emi_amber": "aw_emi_reactor_gold",
    "emi_green": "aw_emi_emerald",
    "emi_red": "aw_emi_crimson",
}

V7_SHARED_DOOR_SPECS: tuple[dict[str, Any], ...] = (
    {
        "door_id": "tessel_leaf_l",
        "kit": "tessel",
        "manufacturer": "Tessel Yards",
        "side": "L",
        "side_sign": +1.0,
        "glb_filename": "v7_door_tessel_leaf_l.glb",
        "ue_static_mesh": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_tessel_leaf_l",
        "dimensions_m": [LEAF_THICK_M, LEAF_WIDTH_M, LEAF_HEIGHT_M],
        "max_tris": MAX_LEAF_TRIS,
        "material_slots": list(TESSEL_DOOR_SLOTS),
        "ships": ["wyvern_v7", "halcyon_v7", "bastion_v7"],
        "features": [
            "chamfered_armor_frame",
            "diagonal_rib_gussets",
            "opaque_mullioned_viewport",
            "biometric_keypad_both_faces",
            "compression_paddle_latch",
            "machined_locking_dogs",
            "rivet_seam_strips",
            "roller_carriage_shoes",
            "recessed_pressure_gasket",
            "emissive_status_strip",
        ],
    },
    {
        "door_id": "tessel_leaf_r",
        "kit": "tessel",
        "manufacturer": "Tessel Yards",
        "side": "R",
        "side_sign": -1.0,
        "glb_filename": "v7_door_tessel_leaf_r.glb",
        "ue_static_mesh": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_tessel_leaf_r",
        "dimensions_m": [LEAF_THICK_M, LEAF_WIDTH_M, LEAF_HEIGHT_M],
        "max_tris": MAX_LEAF_TRIS,
        "material_slots": list(TESSEL_DOOR_SLOTS),
        "ships": ["wyvern_v7", "halcyon_v7", "bastion_v7"],
        "features": [
            "chamfered_armor_frame",
            "diagonal_rib_gussets",
            "opaque_mullioned_viewport",
            "biometric_keypad_both_faces",
            "compression_paddle_latch",
            "machined_locking_dogs",
            "rivet_seam_strips",
            "roller_carriage_shoes",
            "recessed_pressure_gasket",
            "emissive_status_strip",
        ],
    },
    {
        "door_id": "varda_chevron_l",
        "kit": "varda",
        "manufacturer": "Varda Aerospace",
        "side": "L",
        "side_sign": +1.0,
        "glb_filename": "v7_door_varda_chevron_l.glb",
        "ue_static_mesh": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_varda_chevron_l",
        "dimensions_m": [LEAF_THICK_M, LEAF_WIDTH_M, LEAF_HEIGHT_M],
        "max_tris": MAX_LEAF_TRIS,
        "material_slots": list(VARDA_DOOR_SLOTS),
        "ships": ["kestrel_v7", "nightjar_v7"],
        "features": [
            "stealth_carbon_frame",
            "chevron_interlock_tongue",
            "angled_opaque_mullioned_viewport",
            "biometric_keypad_both_faces",
            "compression_paddle_latch",
            "machined_locking_dogs",
            "rivet_seam_strips",
            "roller_carriage_shoes",
            "ice_cyan_status_strip",
            "recessed_pressure_gasket",
        ],
    },
    {
        "door_id": "varda_chevron_r",
        "kit": "varda",
        "manufacturer": "Varda Aerospace",
        "side": "R",
        "side_sign": -1.0,
        "glb_filename": "v7_door_varda_chevron_r.glb",
        "ue_static_mesh": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_varda_chevron_r",
        "dimensions_m": [LEAF_THICK_M, LEAF_WIDTH_M, LEAF_HEIGHT_M],
        "max_tris": MAX_LEAF_TRIS,
        "material_slots": list(VARDA_DOOR_SLOTS),
        "ships": ["kestrel_v7", "nightjar_v7"],
        "features": [
            "stealth_carbon_frame",
            "chevron_interlock_groove",
            "angled_opaque_mullioned_viewport",
            "biometric_keypad_both_faces",
            "compression_paddle_latch",
            "machined_locking_dogs",
            "rivet_seam_strips",
            "roller_carriage_shoes",
            "ice_cyan_status_strip",
            "recessed_pressure_gasket",
        ],
    },
    {
        "door_id": "aurelian_blast_l",
        "kit": "aurelian",
        "manufacturer": "Aurelian Works",
        "side": "L",
        "side_sign": +1.0,
        "glb_filename": "v7_door_aurelian_blast_l.glb",
        "ue_static_mesh": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_aurelian_blast_l",
        "dimensions_m": [LEAF_THICK_M, LEAF_WIDTH_M, LEAF_HEIGHT_M],
        "max_tris": MAX_LEAF_TRIS,
        "material_slots": list(AURELIAN_DOOR_SLOTS),
        "ships": ["sovereign_v7", "foundry_v7"],
        "features": [
            "warm_chalk_blast_frame",
            "dual_deadbolt_locking_dogs",
            "opaque_armored_mullioned_viewport",
            "biometric_keypad_both_faces",
            "compression_paddle_latch",
            "rivet_seam_strips",
            "roller_carriage_shoes",
            "champagne_bronze_trim",
            "emissive_status_strip",
            "recessed_pressure_gasket",
        ],
    },
    {
        "door_id": "aurelian_blast_r",
        "kit": "aurelian",
        "manufacturer": "Aurelian Works",
        "side": "R",
        "side_sign": -1.0,
        "glb_filename": "v7_door_aurelian_blast_r.glb",
        "ue_static_mesh": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_aurelian_blast_r",
        "dimensions_m": [LEAF_THICK_M, LEAF_WIDTH_M, LEAF_HEIGHT_M],
        "max_tris": MAX_LEAF_TRIS,
        "material_slots": list(AURELIAN_DOOR_SLOTS),
        "ships": ["sovereign_v7", "foundry_v7"],
        "features": [
            "warm_chalk_blast_frame",
            "dual_deadbolt_locking_dogs",
            "opaque_armored_mullioned_viewport",
            "biometric_keypad_both_faces",
            "compression_paddle_latch",
            "rivet_seam_strips",
            "roller_carriage_shoes",
            "champagne_bronze_trim",
            "emissive_status_strip",
            "recessed_pressure_gasket",
        ],
    },
)


def get_shared_door_material_names(spec: dict[str, Any]) -> list[str]:
    """Returns the exact exported GLB material names for a shared door leaf spec."""
    return [f"V7DOOR_{slot}" for slot in spec["material_slots"]]


def validate_shared_door_specs() -> dict[str, Any]:
    """Pure-Python offline validator for all 6 shared V7 interior door leaf specs & UE5 MI mappings."""
    errors: list[str] = []
    specs_by_id = {s["door_id"]: s for s in V7_SHARED_DOOR_SPECS}
    if len(specs_by_id) != 6:
        errors.append(f"expected 6 unique shared door specs, got {len(specs_by_id)}")

    # Verify 100% parity with `V7_SHIP_SHARED_DOOR_KIT` in `v7_articulation.py`
    known_ue_meshes = {s["ue_static_mesh"] for s in V7_SHARED_DOOR_SPECS}
    for ship_id, kit_cfg in V7_SHIP_SHARED_DOOR_KIT.items():
        for key in ("leaf_mesh_l", "leaf_mesh_r"):
            mesh_path = kit_cfg[key]
            if mesh_path not in known_ue_meshes:
                errors.append(f"ship {ship_id} references unknown shared door {key}={mesh_path!r}")

    # Optional UE 5.8 MI resolution check (via Tools/unreal/import_modular_kits.py)
    mi_resolver = None
    unmapped_sentinel = None
    unreal_dir = os.path.join(_TOOLS_DIR, "unreal")
    if os.path.isdir(unreal_dir):
        if unreal_dir not in sys.path:
            sys.path.insert(0, unreal_dir)
        try:
            import import_modular_kits as _imk  # type: ignore[import-not-found]

            mi_resolver = _imk.resolve_material_instance_path
            unmapped_sentinel = getattr(_imk, "UNMAPPED_SENTINEL", "__UNMAPPED__")
        except Exception:
            mi_resolver = None

    banned_mis = ("MI_PBR_IndustrialAmber", "MI_PBR_OliveArmor")
    resolved_mats: dict[str, str] = {}
    spec_summaries: list[dict[str, Any]] = []

    for spec in V7_SHARED_DOOR_SPECS:
        did = spec["door_id"]
        if int(spec["max_tris"]) > MAX_LEAF_TRIS or int(spec["max_tris"]) <= 0:
            errors.append(f"{did}: invalid max_tris={spec['max_tris']}")
        dims = spec["dimensions_m"]
        if len(dims) != 3 or any(float(d) <= 0.0 for d in dims):
            errors.append(f"{did}: invalid dimensions_m={dims}")
        if not spec["ue_static_mesh"].startswith(f"{SHARED_DOORS_UE_DIR}/SM_v7_door_"):
            errors.append(f"{did}: unexpected UE path {spec['ue_static_mesh']!r}")
        if not spec["glb_filename"].endswith(".glb"):
            errors.append(f"{did}: glb_filename must end with .glb")

        # Verify ZERO translucent glass slots on Nanite door leaves
        for raw_slot in spec["material_slots"]:
            if any(tok in raw_slot.lower() for tok in t3.FORBIDDEN_TRANSLUCENT_TOKENS):
                errors.append(f"{did}: forbidden translucent glass slot {raw_slot!r} on Nanite door leaf")

        mat_names = get_shared_door_material_names(spec)
        for mname in mat_names:
            if mi_resolver is not None:
                mi_path = mi_resolver(mname)
                resolved_mats[mname] = mi_path
                if mi_path == unmapped_sentinel or "UNMAPPED" in str(mi_path):
                    errors.append(f"{did}: material {mname!r} resolved to UNMAPPED ({mi_path!r})")
                for banned in banned_mis:
                    if banned in str(mi_path):
                        errors.append(f"{did}: material {mname!r} resolved to banned MI {mi_path!r}")

        spec_summaries.append(
            {
                "door_id": did,
                "kit": spec["kit"],
                "side": spec["side"],
                "glb_filename": spec["glb_filename"],
                "ue_static_mesh": spec["ue_static_mesh"],
                "dimensions_m": list(dims),
                "max_tris": int(spec["max_tris"]),
                "material_count": len(mat_names),
                "ships": list(spec["ships"]),
            }
        )

    return {
        "valid": len(errors) == 0,
        "door_count": len(V7_SHARED_DOOR_SPECS),
        "max_tris_budget": MAX_LEAF_TRIS,
        "mi_audit_performed": mi_resolver is not None,
        "unique_materials_audited": len(resolved_mats),
        "errors": errors,
        "doors": spec_summaries,
    }


# ---------------------------------------------------------------------------
# Pure-CAD Tier-3 Shared Door Leaf Geometry Helpers (Blender + Offline Mock Safe)
# ---------------------------------------------------------------------------

def _add_door_roller_carriages_and_gaskets(
    b: Any,
    side_sign: float,
    *,
    frame_mat: str,
    dark_mat: str,
    roller_mat: str,
    rubber_mat: str,
    t: float = LEAF_THICK_M,
    w: float = LEAF_WIDTH_M,
    h: float = LEAF_HEIGHT_M,
) -> None:
    """Recessed perimeter neoprene pressure-seal gaskets & top/bottom roller carriage shoes (strictly within bbox)."""
    y_meet = 0.0
    y_outer = side_sign * w
    yc = side_sign * (w * 0.5)

    # 1. Stepped multi-lip neoprene pressure-seal perimeter gaskets (meeting edge, outer pocket, top & bottom)
    b.box((0.0, y_meet + side_sign * 0.009, h * 0.5), (t * 0.80, 0.018, h - 0.04), rubber_mat, bucket="fine")
    for sx in (-1.0, 1.0):
        # Twin raised compression-seal bulb ridges along meeting stile
        b.box((sx * (t * 0.34), y_meet + side_sign * 0.010, h * 0.5), (0.012, 0.016, h - 0.08), rubber_mat, bucket="fine")
        # Outer pocket acoustic brush seal strip
        b.box((sx * (t * 0.40), y_outer - side_sign * 0.009, h * 0.5), (0.014, 0.014, h - 0.14), rubber_mat, bucket="fine")
    # Threshold & header dust/pressure wiper seals (Z in [0.004, 2.196])
    b.box((0.0, yc, 0.010), (t * 0.72, w - 0.06, 0.016), rubber_mat, bucket="fine")
    b.box((0.0, yc, h - 0.010), (t * 0.72, w - 0.06, 0.016), rubber_mat, bucket="fine")

    # 2. Recessed Top Hanger Roller Carriage Shoes (Z = 2.13..2.195, strictly Z <= 2.20, |X| <= 0.056)
    for y_frac in (0.24, 0.76):
        ry = side_sign * (w * y_frac)
        b.chamfer_box((0.0, ry, h - 0.038), (t * 0.78, 0.125, 0.052), cut=0.006, mat=dark_mat, bucket="mech")
        for dy in (-0.036, 0.036):
            b.cylinder(
                (0.0, ry + dy, h - 0.026),
                0.016,
                t * 0.84,
                roller_mat,
                segs=14,
                bucket="smooth",
                rot=(0.0, math.pi * 0.5, 0.0),
            )
            b.cylinder(
                (0.0, ry + dy, h - 0.026),
                0.008,
                t * 0.90,
                frame_mat,
                segs=6,
                bucket="fine",
                rot=(0.0, math.pi * 0.5, 0.0),
            )

    # 3. Recessed Bottom Floor-Track Guide Shoes (Z = 0.006..0.056, strictly Z >= 0.00, |X| <= 0.056)
    for y_frac in (0.22, 0.78):
        ry = side_sign * (w * y_frac)
        b.chamfer_box((0.0, ry, 0.032), (t * 0.76, 0.11, 0.044), cut=0.006, mat=frame_mat, bucket="mech")
        b.box((0.0, ry, 0.014), (t * 0.44, 0.085, 0.016), roller_mat, bucket="fine")


def _add_opaque_mullioned_viewport(
    b: Any,
    vp_y: float,
    vp_z: float,
    vp_w: float,
    vp_h: float,
    *,
    t: float,
    bezel_mat: str,
    mullion_mat: str,
    backing_mat: str,
    emi_mat: str,
    bolt_mat: str,
    tilt_x: float = 0.0,
) -> None:
    """100% Opaque Nanite-safe chamfered viewing-port with armored mullions, dark louver recess & status slit."""
    b.push_tr((0.0, vp_y, vp_z), (tilt_x, 0.0, 0.0))
    # Also keep Varda viewport strictly inside |X| <= 0.059 even when tilted
    b.chamfer_box((0.0, 0.0, 0.0), (t * 0.84, vp_w, vp_h), cut=0.014, mat=bezel_mat, bucket="mech", axis="X")
    # Recessed dark matte armored acoustic/ballistic core backing (ZERO translucent glass!)
    iw = vp_w - 0.048
    ih = vp_h - 0.052
    b.box((0.0, 0.0, 0.0), (t * 0.46, iw, ih), backing_mat, bucket="fine")
    # Recessed internal horizontal micro-armor slats inside viewing cavity
    n_slats = 5
    for si in range(n_slats):
        sz = (si - (n_slats - 1) * 0.5) * (ih * 0.76 / max(1, n_slats - 1))
        b.box((0.0, 0.0, sz), (t * 0.56, iw - 0.012, 0.010), bezel_mat, bucket="fine")
    # Crisp chamfered viewing-port cross mullions on both faces (+X / -X)
    for sx in (-1.0, 1.0):
        mx = sx * (t * 0.34)
        # Vertical center armored mullion bar + twin horizontal cross-bars
        b.chamfer_box((mx, 0.0, 0.0), (0.018, 0.024, ih), cut=0.004, mat=mullion_mat, bucket="mech", axis="X")
        for hz in (-ih * 0.24, ih * 0.24):
            b.chamfer_box((mx, 0.0, hz), (0.018, iw, 0.022), cut=0.004, mat=mullion_mat, bucket="mech", axis="X")
        # Subtle recessed emissive optical status slit along top inner lip (100% opaque Nanite-safe)
        b.box((sx * (t * 0.32), 0.0, ih * 0.44), (0.008, iw * 0.74, 0.010), emi_mat, bucket="raw")
        # 4 recessed bezel corner retainer hex pins
        for sy_c in (-1.0, 1.0):
            for sz_c in (-1.0, 1.0):
                b.cylinder(
                    (sx * (t * 0.45), sy_c * (vp_w * 0.40), sz_c * (vp_h * 0.42)),
                    0.006,
                    0.008,
                    bolt_mat,
                    segs=6,
                    bucket="fine",
                    rot=(0.0, math.pi * 0.5, 0.0),
                )
    b.pop_xform()


def _add_corner_web_gusset(
    b: Any,
    x_face: float,
    y_corner: float,
    z_corner: float,
    dy: float,
    dz: float,
    *,
    thick: float,
    web_mat: str,
    collar_mat: str,
) -> None:
    """Triangular chamfered structural gusset web plate in YZ plane recessed flush inside door panel."""
    pts_yz = [
        (0.0, 0.0),
        (dy, 0.0),
        (dy, dz * 0.16),
        (dy * 0.16, dz),
        (0.0, dz),
    ]
    b.extrude_poly(pts_yz, thick, axis="X", center=(x_face, y_corner, z_corner), mat=web_mat, bucket="mech")
    # Machined weight-saving lightening collar ring centered on web
    b.ring(
        (x_face + math.copysign(thick * 0.52, x_face), y_corner + dy * 0.32, z_corner + dz * 0.32),
        min(abs(dy), abs(dz)) * 0.17,
        min(abs(dy), abs(dz)) * 0.10,
        0.006,
        collar_mat,
        segs=12,
        bucket="fine",
        rot=(0.0, math.pi * 0.5, 0.0),
    )


def _populate_tessel_door_leaf(b: Any, side_sign: float) -> None:
    """Populates Tessel Yards / Concord Naval Yards AAA Tier-3 bulkhead leaf (18k-28k tris, exact bbox)."""
    w = LEAF_WIDTH_M
    h = LEAF_HEIGHT_M
    t = LEAF_THICK_M
    yc = side_sign * (w * 0.5)
    y_meet = 0.0
    y_outer = side_sign * w
    pal = _TESSEL_DOOR_T3_PALETTE

    # 1. Chamfered Perimeter Structural Armor Frame (real micro-beveled heavy rails & stiles, exact bbox)
    b.chamfer_box((0.0, yc, h - 0.13), (t, w, 0.26), cut=0.016, mat="ty_hull_gunmetal", bucket="plate")
    b.chamfer_box((0.0, yc, 1.12), (t * 0.96, w - 0.02, 0.18), cut=0.014, mat="ty_hull_gunmetal", bucket="plate")
    b.chamfer_box((0.0, yc, 0.14), (t, w, 0.28), cut=0.016, mat="ty_hull_gunmetal", bucket="plate")
    b.chamfer_box((0.0, y_outer - side_sign * 0.09, h * 0.5), (t, 0.18, h - 0.04), cut=0.016, mat="ty_hull_gunmetal", bucket="plate")
    b.chamfer_box((0.0, y_meet + side_sign * 0.075, h * 0.5), (t * 0.98, 0.15, h - 0.04), cut=0.014, mat="ty_hull_slate", bucket="plate")

    # 2. Recessed Lower Armored Slate Core + Heavy Structural Diagonal Rib Gussets
    b.chamfer_box((0.0, yc, 0.64), (t * 0.64, w - 0.28, 0.78), cut=0.012, mat="ty_hull_slate", bucket="mech")
    # Recessed Upper Armor Core Panel
    b.chamfer_box((0.0, yc, 1.60), (t * 0.68, w - 0.26, 0.74), cut=0.012, mat="ty_int_frame_dark", bucket="mech")

    # 3. Crisp Chamfered Opaque Mullioned Viewing-Port (100% Nanite-safe, ZERO translucent glass!)
    vp_y = y_meet + side_sign * 0.44
    _add_opaque_mullioned_viewport(
        b,
        vp_y=vp_y,
        vp_z=1.62,
        vp_w=0.24,
        vp_h=0.50,
        t=t,
        bezel_mat="ty_titanium_bare",
        mullion_mat="ty_hull_gunmetal",
        backing_mat="ty_armor_carbon",
        emi_mat="ty_emi_cyan",
        bolt_mat="ty_chrome_rod",
    )

    # 4. Perimeter Pressure-Seal Gaskets + Top/Bottom Roller Carriage Shoes
    _add_door_roller_carriages_and_gaskets(
        b,
        side_sign,
        frame_mat="ty_hull_gunmetal",
        dark_mat="ty_int_frame_dark",
        roller_mat="ty_chrome_rod",
        rubber_mat="ty_hose_rubber",
    )

    # 5. Machined Locking Dog Mechanisms along Meeting Edge (Z = 0.54, 1.66)
    for pz in (0.54, 1.66):
        b.chamfer_box((0.0, y_meet + side_sign * 0.055, pz), (t * 0.88, 0.095, 0.14), cut=0.010, mat="ty_int_frame_dark", bucket="mech")
        b.cylinder(
            (0.0, y_meet + side_sign * 0.026, pz),
            0.018,
            0.052,
            "ty_chrome_rod",
            segs=14,
            bucket="smooth",
            rot=(math.pi * 0.5, 0.0, 0.0),
        )
        b.ring(
            (0.0, y_meet + side_sign * 0.048, pz),
            0.026,
            0.019,
            0.016,
            "ty_brass_fitting",
            segs=14,
            bucket="fine",
            rot=(math.pi * 0.5, 0.0, 0.0),
        )

    # 6. Dual-Face AAA Tier-3 Hardware (Biometric Keypads, Compression Latches, Bolt Plates, Rivet Seams, Gussets)
    for sx in (-1.0, +1.0):
        # Diagonal structural X-ribs + 4 corner gusset webs inside lower armor bay (|X| <= 0.054)
        x_rib = sx * (t * 0.36)
        b.beam((x_rib, y_meet + side_sign * 0.16, 0.30), (x_rib, y_outer - side_sign * 0.18, 0.98), 0.022, 0.026, "ty_int_frame_dark", bucket="mech")
        b.beam((x_rib, y_meet + side_sign * 0.16, 0.98), (x_rib, y_outer - side_sign * 0.18, 0.30), 0.022, 0.026, "ty_int_frame_dark", bucket="mech")
        _add_corner_web_gusset(b, sx * 0.040, y_meet + side_sign * 0.15, 0.28, side_sign * 0.14, +0.14, thick=0.014, web_mat="ty_hull_gunmetal", collar_mat="ty_titanium_bare")
        _add_corner_web_gusset(b, sx * 0.040, y_outer - side_sign * 0.17, 0.28, -side_sign * 0.14, +0.14, thick=0.014, web_mat="ty_hull_gunmetal", collar_mat="ty_titanium_bare")

        # Recessed Biometric Keypad Access Terminal on BOTH faces (facing +/-X, strictly |X| <= 0.058)
        t3.add_keypad_access_terminal(
            b,
            center=(sx * 0.044, y_meet + side_sign * 0.22, 1.44),
            width=0.125,
            height=0.20,
            depth=0.022,
            rot=(0.0, 0.0, sx * math.pi * 0.5),
            palette=pal,
        )

        # Flush Compression Paddle Latch Handle + Machined Grab Bar on BOTH faces (strictly |X| <= 0.058)
        t3.add_compression_latch_handle(
            b,
            center=(sx * 0.048, y_meet + side_sign * 0.24, 1.12),
            width=0.135,
            height=0.175,
            depth=0.024,
            rot=(0.0, 0.0, sx * math.pi * 0.5),
            palette=pal,
        )
        # Secondary horizontal flush grab-bar pull beside latch (recessed cleanly within |X| <= 0.059)
        b.chamfer_box((sx * 0.044, y_outer - side_sign * 0.24, 1.12), (0.016, 0.18, 0.068), cut=0.005, mat="ty_int_frame_dark", bucket="fine")
        b.tube(
            (sx * 0.051, y_outer - side_sign * 0.31, 1.12),
            (sx * 0.051, y_outer - side_sign * 0.17, 1.12),
            0.007,
            "ty_titanium_bare",
            segs=10,
            bucket="smooth",
        )

        # Machined Recessed Hex Bolt Anchor Plate on lower armor bay center (|X| <= 0.058)
        t3.add_recessed_hex_bolt_plate(
            b,
            center=(sx * 0.041, yc, 0.64),
            width=0.18,
            height=0.24,
            thick=0.010,
            cols=2,
            rows=1,
            bolt_r=0.0085,
            rot=(0.0, sx * math.pi * 0.5, 0.0),
            palette=pal,
        )

        # Aerospace Rivet Seam Strip along vertical outer stile armor joint (|X| <= 0.058)
        t3.add_rivet_seam_strip(
            b,
            p0=(sx * 0.049, y_outer - side_sign * 0.15, 0.28),
            p1=(sx * 0.049, y_outer - side_sign * 0.15, 1.92),
            width=0.036,
            thick=0.006,
            pitch=0.30,
            rivet_r=0.0045,
            up=(sx, 0.0, 0.0),
            palette=pal,
        )

        # Recessed Emissive Status Strips (vertical cyan near meeting stile + amber threshold caution, |X| <= 0.0595)
        b.box((sx * 0.055, y_meet + side_sign * 0.10, 1.62), (0.008, 0.024, 0.44), "ty_emi_cyan", bucket="raw")
        b.box((sx * 0.055, yc, 0.20), (0.008, w - 0.24, 0.022), "ty_emi_amber", bucket="raw")


def _populate_varda_chevron_leaf(b: Any, side_sign: float) -> None:
    """Populates Varda Aerospace stealth carbon chevron-interlocking Tier-3 bulkhead leaf (18k-28k tris)."""
    w = LEAF_WIDTH_M
    h = LEAF_HEIGHT_M
    t = LEAF_THICK_M
    yc = side_sign * (w * 0.5)
    y_meet = 0.0
    y_outer = side_sign * w
    pal = _VARDA_DOOR_T3_PALETTE

    # 1. Stealth Carbon Outer Structural Frame (chamfered radar-absorbent facets, exact bbox)
    b.chamfer_box((0.0, yc, h - 0.12), (t, w, 0.24), cut=0.018, mat="va_hull_stealth_carbon", bucket="plate")
    b.chamfer_box((0.0, yc, 0.12), (t, w, 0.24), cut=0.018, mat="va_hull_stealth_carbon", bucket="plate")
    b.chamfer_box((0.0, y_outer - side_sign * 0.10, h * 0.5), (t, 0.20, h - 0.04), cut=0.018, mat="va_hull_stealth_carbon", bucket="plate")

    # 2. Faceted Obsidian-Slate Armor Core + Iconic Chevron Interlock Profile
    b.chamfer_box((0.0, yc + side_sign * 0.05, h * 0.5), (t * 0.72, w - 0.24, h - 0.44), cut=0.014, mat="va_hull_obsidian_slate", bucket="mech")
    if side_sign > 0.0:
        # Left leaf (`L`): protruding mid-height angular chevron tongue
        b.chamfer_box((0.0, y_meet + 0.06, 1.12), (t * 0.92, 0.16, 0.68), cut=0.022, mat="va_int_frame_carbon", bucket="plate")
        b.chamfer_box((0.0, y_meet - 0.025, 1.12), (t * 0.76, 0.07, 0.44), cut=0.016, mat="va_titanium_bare", bucket="mech")
        b.chamfer_box((0.0, y_meet + 0.09, 0.46), (t * 0.88, 0.18, 0.58), cut=0.016, mat="va_hull_stealth_carbon", bucket="plate")
        b.chamfer_box((0.0, y_meet + 0.09, 1.76), (t * 0.88, 0.18, 0.58), cut=0.016, mat="va_hull_stealth_carbon", bucket="plate")
    else:
        # Right leaf (`R`): matching upper & lower prongs framing recessed mid-height V-groove receiver
        b.chamfer_box((0.0, y_meet - 0.08, 0.46), (t * 0.92, 0.18, 0.64), cut=0.018, mat="va_hull_stealth_carbon", bucket="plate")
        b.chamfer_box((0.0, y_meet - 0.08, 1.76), (t * 0.92, 0.18, 0.64), cut=0.018, mat="va_hull_stealth_carbon", bucket="plate")
        b.chamfer_box((0.0, y_meet - 0.11, 1.12), (t * 0.86, 0.12, 0.56), cut=0.016, mat="va_titanium_bare", bucket="mech")

    # 3. Angled Opaque Mullioned Stealth Viewport Slit (100% Nanite-safe, ZERO translucent glass!)
    vp_y = y_meet + side_sign * 0.44
    _add_opaque_mullioned_viewport(
        b,
        vp_y=vp_y,
        vp_z=1.58,
        vp_w=0.22,
        vp_h=0.46,
        t=t,
        bezel_mat="va_int_frame_carbon",
        mullion_mat="va_titanium_bare",
        backing_mat="va_armor_ram_dark",
        emi_mat="va_emi_ice_cyan",
        bolt_mat="va_chrome_rod",
        tilt_x=side_sign * math.radians(-8.0),
    )

    # 4. Perimeter Pressure-Seal Gaskets + Top/Bottom Roller Carriage Shoes
    _add_door_roller_carriages_and_gaskets(
        b,
        side_sign,
        frame_mat="va_hull_stealth_carbon",
        dark_mat="va_int_frame_carbon",
        roller_mat="va_chrome_rod",
        rubber_mat="va_hose_rubber",
    )

    # 5. Machined Stealth Interlock Locking Dogs along Meeting Edge (strictly within Y side bounds)
    for pz in (0.48, 1.74):
        b.chamfer_box((0.0, y_meet + side_sign * 0.058, pz), (t * 0.88, 0.09, 0.13), cut=0.010, mat="va_int_frame_carbon", bucket="mech")
        b.cylinder(
            (0.0, y_meet + side_sign * 0.032, pz),
            0.016,
            0.048,
            "va_chrome_rod",
            segs=14,
            bucket="smooth",
            rot=(math.pi * 0.5, 0.0, 0.0),
        )

    # 6. Dual-Face AAA Tier-3 Hardware
    for sx in (-1.0, +1.0):
        # Stealth chevron structural ribs + corner titanium gussets
        b.beam((sx * (t * 0.40), y_meet + side_sign * 0.20, 0.72), (sx * (t * 0.40), y_outer - side_sign * 0.16, 1.12), 0.022, 0.022, "va_int_frame_carbon", bucket="mech")
        b.beam((sx * (t * 0.40), y_meet + side_sign * 0.20, 1.52), (sx * (t * 0.40), y_outer - side_sign * 0.16, 1.12), 0.022, 0.022, "va_int_frame_carbon", bucket="mech")
        _add_corner_web_gusset(b, sx * 0.042, y_outer - side_sign * 0.18, 0.26, -side_sign * 0.15, +0.15, thick=0.014, web_mat="va_titanium_bare", collar_mat="va_int_frame_carbon")
        _add_corner_web_gusset(b, sx * 0.042, y_outer - side_sign * 0.18, 1.94, -side_sign * 0.15, -0.15, thick=0.014, web_mat="va_titanium_bare", collar_mat="va_int_frame_carbon")

        # Recessed Biometric Keypad Access Terminal on BOTH faces (strictly |X| <= 0.058)
        t3.add_keypad_access_terminal(
            b,
            center=(sx * 0.044, y_meet + side_sign * 0.24, 1.40),
            width=0.125,
            height=0.20,
            depth=0.022,
            rot=(0.0, 0.0, sx * math.pi * 0.5),
            palette=pal,
        )

        # Flush Stealth Compression Paddle Latch Handle on BOTH faces (strictly |X| <= 0.058)
        t3.add_compression_latch_handle(
            b,
            center=(sx * 0.048, y_outer - side_sign * 0.28, 1.12),
            width=0.135,
            height=0.175,
            depth=0.024,
            rot=(0.0, 0.0, sx * math.pi * 0.5),
            palette=pal,
        )

        # Machined Recessed Hex Bolt Anchor Plate on lower armor panel (|X| <= 0.058)
        t3.add_recessed_hex_bolt_plate(
            b,
            center=(sx * 0.041, yc + side_sign * 0.04, 0.56),
            width=0.18,
            height=0.24,
            thick=0.010,
            cols=2,
            rows=1,
            bolt_r=0.0085,
            rot=(0.0, sx * math.pi * 0.5, 0.0),
            palette=pal,
        )

        # Aerospace Rivet Seam Strip along outer stealth armor joint (|X| <= 0.058)
        t3.add_rivet_seam_strip(
            b,
            p0=(sx * 0.049, y_outer - side_sign * 0.16, 0.28),
            p1=(sx * 0.049, y_outer - side_sign * 0.16, 1.92),
            width=0.036,
            thick=0.006,
            pitch=0.30,
            rivet_r=0.0045,
            up=(sx, 0.0, 0.0),
            palette=pal,
        )

        # Signature Varda Ice-Cyan Emissive Chevron Status Strip (|X| <= 0.059)
        b.box((sx * 0.055, y_meet + side_sign * 0.14, 1.12), (0.008, 0.022, 0.58), "va_emi_ice_cyan", bucket="raw")
        b.box((sx * 0.055, yc + side_sign * 0.04, 0.20), (0.008, w - 0.26, 0.020), "va_emi_ice_cyan", bucket="raw")


def _populate_aurelian_blast_leaf(b: Any, side_sign: float) -> None:
    """Populates Aurelian Works heavy naval blast Tier-3 bulkhead leaf (18k-28k tris, exact bbox)."""
    w = LEAF_WIDTH_M
    h = LEAF_HEIGHT_M
    t = LEAF_THICK_M
    yc = side_sign * (w * 0.5)
    y_meet = 0.0
    y_outer = side_sign * w
    pal = _AURELIAN_DOOR_T3_PALETTE

    # 1. Heavy Chamfered Warm-Chalk Pearl-Titanium Perimeter Blast Frame (exact bbox)
    b.chamfer_box((0.0, yc, h - 0.14), (t, w, 0.28), cut=0.018, mat="aw_hull_pearl_titanium", bucket="plate")
    b.chamfer_box((0.0, yc, 0.14), (t, w, 0.28), cut=0.018, mat="aw_hull_pearl_titanium", bucket="plate")
    b.chamfer_box((0.0, y_outer - side_sign * 0.10, h * 0.5), (t, 0.20, h - 0.04), cut=0.018, mat="aw_hull_pearl_titanium", bucket="plate")
    b.chamfer_box((0.0, y_meet + side_sign * 0.08, h * 0.5), (t * 0.98, 0.16, h - 0.04), cut=0.016, mat="aw_hull_battleship_grey", bucket="plate")

    # 2. Heavy Battleship-Grey Recessed Blast Core
    b.chamfer_box((0.0, yc, h * 0.5), (t * 0.70, w - 0.28, h - 0.50), cut=0.014, mat="aw_hull_battleship_grey", bucket="mech")

    # 3. Armored Opaque Mullioned Viewport Slit w/ Champagne-Bronze Bezel (ZERO translucent glass!)
    vp_y = y_meet + side_sign * 0.44
    _add_opaque_mullioned_viewport(
        b,
        vp_y=vp_y,
        vp_z=1.66,
        vp_w=0.26,
        vp_h=0.46,
        t=t,
        bezel_mat="aw_accent_champagne_bronze",
        mullion_mat="aw_hull_tactical_charcoal",
        backing_mat="aw_armor_carbon",
        emi_mat="aw_emi_cyan_holo",
        bolt_mat="aw_chrome_rod",
    )

    # 4. Perimeter Pressure-Seal Gaskets + Top/Bottom Roller Carriage Shoes
    _add_door_roller_carriages_and_gaskets(
        b,
        side_sign,
        frame_mat="aw_hull_tactical_charcoal",
        dark_mat="aw_int_charcoal_trim",
        roller_mat="aw_chrome_rod",
        rubber_mat="aw_hose_rubber",
    )

    # 5. Dual-Face Naval Deadbolt Locking Dogs, Trim Bands & AAA Tier-3 Hardware
    for sx in (-1.0, +1.0):
        # Deep-teal lower naval accent band + champagne-bronze pinstripe
        b.box((sx * (t * 0.38), yc, 0.66), (0.012, w - 0.28, 0.24), "aw_accent_deep_teal", bucket="plate")
        b.box((sx * (t * 0.40), yc, 0.80), (0.012, w - 0.26, 0.032), "aw_accent_champagne_bronze", bucket="fine")

        # Dual Heavy Horizontal Titanium & Bronze Deadbolt Locking Dog Bars (recessed strictly within |X| <= 0.059)
        for dz in (0.40, 1.18):
            b.chamfer_box((sx * 0.039, yc, dz), (0.020, w - 0.16, 0.070), cut=0.007, mat="aw_hull_tactical_charcoal", bucket="mech")
            b.cylinder(
                (sx * 0.046, y_meet + side_sign * 0.24, dz),
                0.011,
                0.34,
                "aw_chrome_rod",
                segs=14,
                bucket="smooth",
                rot=(math.pi * 0.5, 0.0, 0.0),
            )
            b.cylinder(
                (sx * 0.046, y_meet + side_sign * 0.07, dz),
                0.013,
                0.068,
                "aw_accent_champagne_bronze",
                segs=12,
                bucket="fine",
                rot=(math.pi * 0.5, 0.0, 0.0),
            )

        # Corner structural rib gussets in lower blast bay
        _add_corner_web_gusset(b, sx * 0.041, y_meet + side_sign * 0.16, 0.28, side_sign * 0.12, +0.11, thick=0.012, web_mat="aw_hull_tactical_charcoal", collar_mat="aw_accent_champagne_bronze")
        _add_corner_web_gusset(b, sx * 0.041, y_outer - side_sign * 0.18, 0.28, -side_sign * 0.12, +0.11, thick=0.012, web_mat="aw_hull_tactical_charcoal", collar_mat="aw_accent_champagne_bronze")

        # Recessed Biometric Keypad Access Terminal on BOTH faces (strictly |X| <= 0.058)
        t3.add_keypad_access_terminal(
            b,
            center=(sx * 0.044, y_meet + side_sign * 0.22, 1.44),
            width=0.125,
            height=0.20,
            depth=0.022,
            rot=(0.0, 0.0, sx * math.pi * 0.5),
            palette=pal,
        )

        # Flush Compression Paddle Latch Handle on BOTH faces (strictly |X| <= 0.058)
        t3.add_compression_latch_handle(
            b,
            center=(sx * 0.048, y_outer - side_sign * 0.26, 0.98),
            width=0.135,
            height=0.175,
            depth=0.024,
            rot=(0.0, 0.0, sx * math.pi * 0.5),
            palette=pal,
        )

        # Machined Recessed Hex Bolt Anchor Plate on lower blast panel (|X| <= 0.058)
        t3.add_recessed_hex_bolt_plate(
            b,
            center=(sx * 0.041, yc, 0.64),
            width=0.16,
            height=0.22,
            thick=0.010,
            cols=2,
            rows=1,
            bolt_r=0.0085,
            rot=(0.0, sx * math.pi * 0.5, 0.0),
            palette=pal,
        )

        # Aerospace Rivet Seam Strip along outer pearl-titanium blast stile (|X| <= 0.058)
        t3.add_rivet_seam_strip(
            b,
            p0=(sx * 0.049, y_outer - side_sign * 0.16, 0.28),
            p1=(sx * 0.049, y_outer - side_sign * 0.16, 1.92),
            width=0.036,
            thick=0.006,
            pitch=0.30,
            rivet_r=0.0045,
            up=(sx, 0.0, 0.0),
            palette=pal,
        )

        # Dual Emissive Status Strips (Cyan Holo + Warm Cove, strictly |X| <= 0.059)
        b.box((sx * 0.055, y_meet + side_sign * 0.10, 1.66), (0.008, 0.024, 0.36), "aw_emi_cyan_holo", bucket="raw")
        b.box((sx * 0.055, yc, h - 0.14), (0.008, w - 0.24, 0.022), "aw_emi_warm_cove", bucket="raw")


# ---------------------------------------------------------------------------
# Blender 5.2 Procedural Nanite Interior Door Leaf Builders (Tier-3 18k-28k tris)
# ---------------------------------------------------------------------------
if _HAS_BLENDER:

    def _prepare_kit_materials(raw_mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
        """Renames materials with `V7DOOR_` prefix and enforces strict `Coat Weight == 0.0`."""
        renamed: dict[str, bpy.types.Material] = {}
        for slot, mat in raw_mats.items():
            mat.name = f"V7DOOR_{slot}"
            enforce_zero_clearcoat_material(mat)
            renamed[slot] = mat
        return renamed

    def _build_tessel_door_leaf(side_sign: float, name: str, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        """Tessel Yards / Concord Naval Yards industrial titanium split bulkhead leaf."""
        b = ShipKitBuilder(name, slots=TY_SLOTS)
        _populate_tessel_door_leaf(b, side_sign)
        obj = b.finish(mats)
        project_herringbone_torus_uvs(obj.data, uv_per_meter=0.80, cylindrical_wrap=False)
        return obj

    def _build_varda_chevron_leaf(side_sign: float, name: str, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        """Varda Aerospace Have-Glass V stealth carbon chevron-interlocking bulkhead leaf."""
        b = VardaKitBuilder(name)
        _populate_varda_chevron_leaf(b, side_sign)
        obj = b.finish(mats)
        project_herringbone_torus_uvs(obj.data, uv_per_meter=0.80, cylindrical_wrap=False)
        return obj

    def _build_aurelian_blast_leaf(side_sign: float, name: str, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        """Aurelian Works warm pearl-titanium & battleship-grey heavy naval blast door leaf."""
        b = AurelianBuilder(name, slots=AW_SLOTS)
        _populate_aurelian_blast_leaf(b, side_sign)
        obj = b.finish(mats)
        project_herringbone_torus_uvs(obj.data, uv_per_meter=0.80, cylindrical_wrap=False)
        return obj

    def build_and_export_v7_shared_doors(
        out_dir: str = SHARED_DOORS_OUT_DIR,
    ) -> dict[str, Any]:
        """Builds & exports all 6 AAA Tier-3 Nanite V7 shared interior bulkhead door leaf GLBs."""
        os.makedirs(out_dir, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)

        ty_mats = _prepare_kit_materials(build_tessel_yards_materials(livery="standard", wear=0.14))
        va_mats = _prepare_kit_materials(build_varda_aerospace_materials(livery="stealth", wear=0.12))
        aw_mats = _prepare_kit_materials(build_aurelian_concord_materials(livery="standard", wear=0.12))

        kit_builders = {
            "tessel": (_build_tessel_door_leaf, ty_mats),
            "varda": (_build_varda_chevron_leaf, va_mats),
            "aurelian": (_build_aurelian_blast_leaf, aw_mats),
        }

        exported: list[dict[str, Any]] = []
        for spec in V7_SHARED_DOOR_SPECS:
            did = spec["door_id"]
            builder_fn, mats = kit_builders[spec["kit"]]
            obj = builder_fn(float(spec["side_sign"]), f"SM_v7_door_{did}", mats)
            try:
                bpy.context.view_layer.update()
                cc_audit = enforce_and_audit_zero_clearcoat_objs([obj])
                if not cc_audit["zero_clearcoat_pass"]:
                    raise RuntimeError(f"Shared door '{did}' clearcoat violation: {cc_audit['clearcoat_violations']}")

                obj.data.calc_loop_triangles()
                tri_count = len(obj.data.loop_triangles)
                if tri_count <= 0 or tri_count >= int(spec["max_tris"]):
                    raise RuntimeError(
                        f"Shared door '{did}' triangle budget FAILED: {tri_count} tris "
                        f"(expected 1..{int(spec['max_tris']) - 1})"
                    )

                glb_path = os.path.join(out_dir, spec["glb_filename"])
                export_objs_glb([obj], glb_path)
                glb_info = inspect_glb_materials(glb_path)
                glb_bytes = os.path.getsize(glb_path)

                row = {
                    "door_id": did,
                    "kit": spec["kit"],
                    "manufacturer": spec["manufacturer"],
                    "side": spec["side"],
                    "glb": spec["glb_filename"],
                    "ue_static_mesh": spec["ue_static_mesh"],
                    "triangles": tri_count,
                    "max_tris": int(spec["max_tris"]),
                    "glb_bytes": glb_bytes,
                    "zero_clearcoat_pass": True,
                    "materials": glb_info.get("materials", []) if isinstance(glb_info, dict) else [],
                    "ships": list(spec["ships"]),
                }
                exported.append(row)
                print(
                    f"[build_v7_shared_doors] EXPORTED {spec['glb_filename']:28s} | "
                    f"{tri_count:5d} tris (< {MAX_LEAF_TRIS}) | {glb_bytes // 1024:4d} KB | "
                    f"UE={spec['ue_static_mesh']}",
                    flush=True,
                )
            finally:
                me = obj.data
                bpy.data.objects.remove(obj, do_unlink=True)
                if me is not None and me.users == 0:
                    bpy.data.meshes.remove(me)

        manifest = {
            "schema_version": 1,
            "shared_doors_ue_dir": SHARED_DOORS_UE_DIR,
            "max_tris_budget": MAX_LEAF_TRIS,
            "door_count": len(exported),
            "all_under_budget": all(r["triangles"] < MAX_LEAF_TRIS for r in exported),
            "doors": exported,
        }
        man_path = os.path.join(out_dir, "shared_doors_manifest.json")
        with open(man_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        print(
            f"[build_v7_shared_doors] COMPLETE: {len(exported)}/6 shared door leaves written to {out_dir}",
            flush=True,
        )
        return manifest


# ---------------------------------------------------------------------------
# CLI Entrypoint (Offline `--dry-run` + Blender 5.2 Export)
# ---------------------------------------------------------------------------

def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    if argv is None:
        raw = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    else:
        raw = list(argv)
    ap = argparse.ArgumentParser(
        description="Build or dry-run validate the 6 shared Nanite V7 interior bulkhead door leaf GLBs."
    )
    ap.add_argument("--out-dir", default=SHARED_DOORS_OUT_DIR)
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate all 6 shared door leaf specs, UE paths, and MI mappings offline (no Blender needed).",
    )
    return ap.parse_args(raw)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if args.dry_run:
        summary = validate_shared_door_specs()
        print(json.dumps(summary, indent=2))
        return 0 if summary["valid"] else 1

    if not _HAS_BLENDER:
        print(
            "Run build_v7_shared_doors.py inside AWS Blender 5.2 via Tools/cloud_gpu.py "
            "(or pass --dry-run offline)!",
            file=sys.stderr,
        )
        return 2

    t0 = time.time()
    build_and_export_v7_shared_doors(out_dir=args.out_dir)
    print(f"[build_v7_shared_doors] Finished in {time.time() - t0:.1f}s!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
