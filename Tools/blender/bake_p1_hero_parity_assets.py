#!/usr/bin/env python3
"""AWS Machine #1 GPU Hero Asset glTF 2.0 ORM + BaseColor + Normal Baker (Phase P1A).

`Tools/blender/bake_p1_hero_parity_assets.py`

Produces 100% UE 5.8 Interchange-ready glTF 2.0 `.glb` hero assets with baked 1K PBR textures
(`BaseColor` sRGB + packed `ORM` [R=AO, G=Roughness, B=Metallic] Non-Color + tangent-space `Normal`
Non-Color + optional `Emissive`), `COLOR_0` vertex AO/pointiness, `TANGENT`, and paired `_c.glb`
convex collision hulls — ZERO procedural shader translation needed in UE 5.8!

Catalog Coverage (~80 hero assets, ~15 min total on AWS NVIDIA L4 GPU):
  1. Sculpted Interior Luminaires (reuses `Tools/blender/export_interior_luminaires.py` — ZERO duplication!):
       - `arch_hanging_lantern_kharis`
       - `arch_pendant_dome_industrial`
  2. All 29 `SourceAssets/generated/arch_interior_furniture/arch_*.glb` Tier-3 Interior Furniture Hero Props
  3. ~46 Eye-Level Patterned Signage, Lanterns, Stalls, Kiosks, Chandeliers, Booths & Plaques from
     `SourceAssets/generated/loc_kit/` (`micro_kit_underworld_grunge`, `micro_kit_urban_streetscape`,
     `micro_kit_high_society`, `micro_kit_living_civic`, `micro_kit_frontier`, `micro_kit_vertical_and_maritime`,
     `jakku_village_kit`, `shanty_modular`, `shanty_v2`)
  4. 4 Patterned Eye-Level Rug & Tile Inlay Hero Meshes (`hero_rug_kilim_diamond_3m`,
     `hero_rug_emerald_gold_3m`, `hero_tile_travertine_inlay_4m`, `hero_tile_ceramic_slate_4m`)
     built directly from `Content/Data/material_spec.json` via `shared_material_spec_loader.py`!

Usage (AWS Machine #1 GPU — NEVER run Blender locally on Mac!):
    flock /tmp/blender_gpu.lock /opt/blender/blender --background --python \
      Tools/blender/bake_p1_hero_parity_assets.py -- \
      --size 1024 --samples 24 --out-dir SourceAssets/generated/baked_p1_hero_glbs

Pure-Python Catalog / Dry-Run (safe on Mac & CI):
    python3 Tools/blender/bake_p1_hero_parity_assets.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import math
import os
import struct
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
LOC_KIT_PY_DIR = HERE / "loc_kit"
for _p in (str(HERE), str(LOC_KIT_PY_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import shared_material_spec_loader as smsl  # noqa: E402

if "--dry-run" not in sys.argv:
    try:
        import bpy  # type: ignore
        import bmesh  # type: ignore
        import numpy as np  # type: ignore
    except ImportError:
        bpy = None  # type: ignore
        bmesh = None  # type: ignore
        np = None  # type: ignore
else:
    bpy = None  # type: ignore
    bmesh = None  # type: ignore
    np = None  # type: ignore

GEN_DIR = REPO_ROOT / "SourceAssets" / "generated"
ARCH_FURN_DIR = GEN_DIR / "arch_interior_furniture"
LOC_KIT_DIR = GEN_DIR / "loc_kit"
DEFAULT_OUT_DIR = GEN_DIR / "baked_p1_hero_glbs"
DEFAULT_TEX_DIR = GEN_DIR / "baked_p1_hero_pbr"
LUMINAIRE_EXPORTER_SCRIPT = HERE / "export_interior_luminaires.py"

# Sculpted luminaires authored in `Tools/blender/export_interior_luminaires.py` (reused, never duplicated!)
LUMINAIRE_IDS: tuple[str, ...] = (
    "arch_hanging_lantern_kharis",
    "arch_pendant_dome_industrial",
)

# Curated Eye-Level Patterned Signage, Lanterns, Stalls, Kiosks, Chandeliers, Booths & Plaques (~46 real GLBs)
EYE_LEVEL_SIGNAGE_LANTERN_PATTERN_RELPATHS: tuple[tuple[str, str, str], ...] = (
    # (part_id, category, relative path under SourceAssets/generated/loc_kit/)
    # --- Underworld Signage, Lanterns & Eye-Level Stalls ---
    ("mku_vertical_neon_blade_sign_3m", "eye_level_signage", "micro_kit_underworld_grunge/mku_vertical_neon_blade_sign_3m.glb"),
    ("mku_flicker_noodle_sign_2m", "eye_level_signage", "micro_kit_underworld_grunge/mku_flicker_noodle_sign_2m.glb"),
    ("mku_worn_holo_menu_board_2m", "eye_level_signage", "micro_kit_underworld_grunge/mku_worn_holo_menu_board_2m.glb"),
    ("mku_hanging_cage_floodlight_2m", "eye_level_lantern", "micro_kit_underworld_grunge/mku_hanging_cage_floodlight_2m.glb"),
    ("mku_noodle_bar_counter_4m", "eye_level_stall", "micro_kit_underworld_grunge/mku_noodle_bar_counter_4m.glb"),
    ("mku_grimy_vending_kiosk_2m", "eye_level_signage", "micro_kit_underworld_grunge/mku_grimy_vending_kiosk_2m.glb"),
    ("mku_blackmarket_stall_canopy_4m", "eye_level_pattern", "micro_kit_underworld_grunge/mku_blackmarket_stall_canopy_4m.glb"),
    ("mku_corrugated_alley_awning_4m", "eye_level_pattern", "micro_kit_underworld_grunge/mku_corrugated_alley_awning_4m.glb"),
    # --- Urban Streetscape Signage, Lamps & Patios ---
    ("mkst_neighborhood_holo_map_kiosk_3m", "eye_level_signage", "micro_kit_urban_streetscape/mkst_neighborhood_holo_map_kiosk_3m.glb"),
    ("mkst_pedestrian_overhead_wayfinding_arch_8m", "eye_level_signage", "micro_kit_urban_streetscape/mkst_pedestrian_overhead_wayfinding_arch_8m.glb"),
    ("mkst_street_food_synth_cart_3m", "eye_level_stall", "micro_kit_urban_streetscape/mkst_street_food_synth_cart_3m.glb"),
    ("mkst_tall_civic_streetlamp_7m", "eye_level_lantern", "micro_kit_urban_streetscape/mkst_tall_civic_streetlamp_7m.glb"),
    ("mkst_wall_alley_sconce_pair_2m", "eye_level_lantern", "micro_kit_urban_streetscape/mkst_wall_alley_sconce_pair_2m.glb"),
    ("mkst_cafe_bistro_patio_set_3m", "eye_level_pattern", "micro_kit_urban_streetscape/mkst_cafe_bistro_patio_set_3m.glb"),
    ("mkst_parcel_drop_locker_bank_4m", "eye_level_signage", "micro_kit_urban_streetscape/mkst_parcel_drop_locker_bank_4m.glb"),
    ("mkst_public_comm_booth_pod_3m", "eye_level_signage", "micro_kit_urban_streetscape/mkst_public_comm_booth_pod_3m.glb"),
    # --- High Society Chandeliers, Pendants, Banners & Luxury Seating ---
    ("mkhs_brass_wayfinding_monolith_3m", "eye_level_signage", "micro_kit_high_society/mkhs_brass_wayfinding_monolith_3m.glb"),
    ("mkhs_ceremonial_banner_pylon_6m", "eye_level_pattern", "micro_kit_high_society/mkhs_ceremonial_banner_pylon_6m.glb"),
    ("mkhs_ornate_halo_chandelier_4m", "eye_level_lantern", "micro_kit_high_society/mkhs_ornate_halo_chandelier_4m.glb"),
    ("mkhs_sculptural_pendant_lamp_2m", "eye_level_lantern", "micro_kit_high_society/mkhs_sculptural_pendant_lamp_2m.glb"),
    ("mkhs_holo_art_pedestal_2m", "eye_level_signage", "micro_kit_high_society/mkhs_holo_art_pedestal_2m.glb"),
    ("mkhs_concierge_reception_desk_4m", "eye_level_pattern", "micro_kit_high_society/mkhs_concierge_reception_desk_4m.glb"),
    ("mkhs_curved_velvet_lounge_sofa_4m", "eye_level_pattern", "micro_kit_high_society/mkhs_curved_velvet_lounge_sofa_4m.glb"),
    ("mkhs_champagne_vip_booth_4m", "eye_level_pattern", "micro_kit_high_society/mkhs_champagne_vip_booth_4m.glb"),
    ("mkhs_upscale_cocktail_bar_4m", "eye_level_stall", "micro_kit_high_society/mkhs_upscale_cocktail_bar_4m.glb"),
    # --- Living Civic Signage, Lamps & Hero Fixtures ---
    ("mkl_holo_directory_kiosk", "eye_level_signage", "micro_kit_living_civic/mkl_holo_directory_kiosk.glb"),
    ("mkl_hologram_ad_pylon_6m", "eye_level_signage", "micro_kit_living_civic/mkl_hologram_ad_pylon_6m.glb"),
    ("mkl_ring_chandelier_4m", "eye_level_lantern", "micro_kit_living_civic/mkl_ring_chandelier_4m.glb"),
    ("mkl_crosswalk_beacon_post", "eye_level_lantern", "micro_kit_living_civic/mkl_crosswalk_beacon_post.glb"),
    ("mkl_curved_reception_counter_4m", "eye_level_pattern", "micro_kit_living_civic/mkl_curved_reception_counter_4m.glb"),
    ("mkl_lounge_sofa_curved", "eye_level_pattern", "micro_kit_living_civic/mkl_lounge_sofa_curved.glb"),
    ("mkl_vending_dispenser_unit", "eye_level_signage", "micro_kit_living_civic/mkl_vending_dispenser_unit.glb"),
    # --- Frontier & Kharis Bazaar Lanterns, Awnings, Booths & Signage ---
    ("mkf_neon_blade_sign_unit", "eye_level_signage", "micro_kit_frontier/mkf_neon_blade_sign_unit.glb"),
    ("mkf_transit_totem_holo", "eye_level_signage", "micro_kit_frontier/mkf_transit_totem_holo.glb"),
    ("mkf_holo_bounty_jukebox", "eye_level_signage", "micro_kit_frontier/mkf_holo_bounty_jukebox.glb"),
    ("mkf_street_lamp_arch_4m", "eye_level_lantern", "micro_kit_frontier/mkf_street_lamp_arch_4m.glb"),
    ("mkf_padded_booth_table_4m", "eye_level_pattern", "micro_kit_frontier/mkf_padded_booth_table_4m.glb"),
    ("mkf_catenary_awning_4m", "eye_level_pattern", "micro_kit_frontier/mkf_catenary_awning_4m.glb"),
    ("mkf_cantina_bar_module_4m", "eye_level_stall", "micro_kit_frontier/mkf_cantina_bar_module_4m.glb"),
    ("mkvm_alley_overhead_lantern_span_6m", "eye_level_lantern", "micro_kit_vertical_and_maritime/mkvm_alley_overhead_lantern_span_6m.glb"),
    ("mkvm_holo_alley_directory_wall_3m", "eye_level_signage", "micro_kit_vertical_and_maritime/mkvm_holo_alley_directory_wall_3m.glb"),
    ("mkvm_vertical_district_address_pylon_5m", "eye_level_signage", "micro_kit_vertical_and_maritime/mkvm_vertical_district_address_pylon_5m.glb"),
    ("fs_street_lantern_post", "eye_level_lantern", "shanty_modular/fs_street_lantern_post.glb"),
    ("fs_bazaar_plaza_tile_8m", "eye_level_tile", "shanty_modular/fs_bazaar_plaza_tile_8m.glb"),
    ("fs_market_stall_4m", "eye_level_stall", "shanty_modular/fs_market_stall_4m.glb"),
    ("sh2_holo_banner_pylon", "eye_level_signage", "shanty_v2/sh2_holo_banner_pylon.glb"),
    ("jv_pole_lantern_and_pennant_6m", "eye_level_lantern", "jakku_village_kit/jv_pole_lantern_and_pennant_6m.glb"),
    ("jv_tarp_pavilion_market_8m", "eye_level_pattern", "jakku_village_kit/jv_tarp_pavilion_market_8m.glb"),
)

# Procedural Eye-Level Patterned Rug & Tile Hero Cards (baked directly from material_spec.json!)
PROCEDURAL_PATTERN_HERO_SPECS: tuple[dict[str, Any], ...] = (
    {
        "part_id": "hero_rug_kilim_diamond_3m",
        "category": "eye_level_rug",
        "spec_mi": "MI_PBR_KilimRug",
        "size_m": (3.2, 2.2, 0.024),
        "pbr_theme": "kharis",
    },
    {
        "part_id": "hero_rug_emerald_gold_3m",
        "category": "eye_level_rug",
        "spec_mi": "MI_PBR_EmeraldGoldRug",
        "size_m": (3.4, 2.4, 0.024),
        "pbr_theme": "luxury",
    },
    {
        "part_id": "hero_tile_travertine_inlay_4m",
        "category": "eye_level_tile",
        "spec_mi": "MI_PBR_TravertineMarble",
        "size_m": (4.0, 4.0, 0.040),
        "pbr_theme": "luxury",
    },
    {
        "part_id": "hero_tile_ceramic_slate_4m",
        "category": "eye_level_tile",
        "spec_mi": "MI_PBR_CeramicSlateTile",
        "size_m": (4.0, 4.0, 0.040),
        "pbr_theme": "market",
    },
)


@dataclass(frozen=True)
class BakeAssetEntry:
    part_id: str
    category: str
    source_kind: str  # "arch_glb" | "luminaire_reused" | "loc_kit_glb" | "procedural_pattern_card"
    source_glb: str   # relative to REPO_ROOT (or "" for procedural card)
    pbr_theme: str
    spec_mi: str = ""
    size_m: tuple[float, float, float] = (1.0, 1.0, 1.0)
    source_exists: bool = True


# ===========================================================================
# 1. Pure-Python Catalog Discovery & glTF 2.0 ORM Validation Helpers
# ===========================================================================
def discover_p1_hero_bake_catalog(
    repo_root: Path = REPO_ROOT,
    *,
    category_filter: str = "all",
    parts_filter: list[str] | None = None,
) -> list[BakeAssetEntry]:
    """Deterministically enumerates all Phase P1A hero assets to bake to glTF 2.0 BaseColor+ORM+Normal."""
    arch_dir = repo_root / "SourceAssets" / "generated" / "arch_interior_furniture"
    loc_dir = repo_root / "SourceAssets" / "generated" / "loc_kit"
    entries: list[BakeAssetEntry] = []
    seen: set[str] = set()

    # 1. Reused sculpted luminaires (Tools/blender/export_interior_luminaires.py)
    for lid in LUMINAIRE_IDS:
        glb = arch_dir / f"{lid}.glb"
        entries.append(
            BakeAssetEntry(
                part_id=lid,
                category="interior_luminaire",
                source_kind="luminaire_reused",
                source_glb=str(glb.relative_to(repo_root)),
                pbr_theme="kharis" if "kharis" in lid else "underworld",
                source_exists=glb.is_file(),
            )
        )
        seen.add(lid)

    # 2. All 29 existing arch_interior_furniture hero props
    if arch_dir.is_dir():
        for glb in sorted(arch_dir.glob("arch_*.glb")):
            pid = glb.stem
            if pid.endswith("_c") or pid in seen:
                continue
            entries.append(
                BakeAssetEntry(
                    part_id=pid,
                    category="arch_interior_furniture",
                    source_kind="arch_glb",
                    source_glb=str(glb.relative_to(repo_root)),
                    pbr_theme="kharis" if "kharis" in pid else "market",
                    source_exists=True,
                )
            )
            seen.add(pid)

    # 3. Eye-level patterned signage, lanterns, stalls, kiosks, chandeliers & tiles from loc_kit
    for pid, cat, rel in EYE_LEVEL_SIGNAGE_LANTERN_PATTERN_RELPATHS:
        if pid in seen:
            continue
        glb = loc_dir / rel
        theme = "kharis" if pid.startswith(("fs_", "jv_", "sh2_")) else (
            "underworld" if pid.startswith("mku_") else ("luxury" if pid.startswith("mkhs_") else "market")
        )
        entries.append(
            BakeAssetEntry(
                part_id=pid,
                category=cat,
                source_kind="loc_kit_glb",
                source_glb=str((Path("SourceAssets/generated/loc_kit") / rel)),
                pbr_theme=theme,
                source_exists=glb.is_file(),
            )
        )
        seen.add(pid)

    # 4. Procedural patterned eye-level rug & tile inlays from material_spec.json
    for pspec in PROCEDURAL_PATTERN_HERO_SPECS:
        pid = str(pspec["part_id"])
        if pid in seen:
            continue
        entries.append(
            BakeAssetEntry(
                part_id=pid,
                category=str(pspec["category"]),
                source_kind="procedural_pattern_card",
                source_glb="",
                pbr_theme=str(pspec["pbr_theme"]),
                spec_mi=str(pspec["spec_mi"]),
                size_m=tuple(float(v) for v in pspec["size_m"]),
                source_exists=True,
            )
        )
        seen.add(pid)

    if category_filter and category_filter != "all":
        entries = [e for e in entries if e.category == category_filter]
    if parts_filter:
        allow = {p.strip() for p in parts_filter if p.strip()}
        entries = [e for e in entries if e.part_id in allow]
    return entries


def pack_orm_rgba_buffers(
    ao_rgba: list[float] | Any,
    rough_rgba: list[float] | Any,
    metal_rgba: list[float] | Any,
) -> list[float]:
    """Packs 3 flat RGBA [0..1] buffers into a single standard glTF 2.0 ORM RGBA buffer:
      R = Ambient Occlusion (from ao_rgba R)
      G = Roughness         (from rough_rgba R)
      B = Metallic          (from metal_rgba R)
      A = 1.0
    Pure-Python compatible (works with lists OR NumPy float arrays)."""
    n = len(ao_rgba)
    if len(rough_rgba) != n or len(metal_rgba) != n or n % 4 != 0:
        raise ValueError(f"Mismatched RGBA buffer sizes: ao={n}, rough={len(rough_rgba)}, metal={len(metal_rgba)}")
    if np is not None and hasattr(ao_rgba, "reshape"):
        ao_arr = np.asarray(ao_rgba, dtype=np.float32).reshape(-1, 4)
        rg_arr = np.asarray(rough_rgba, dtype=np.float32).reshape(-1, 4)
        mt_arr = np.asarray(metal_rgba, dtype=np.float32).reshape(-1, 4)
        out = np.ones_like(ao_arr)
        out[:, 0] = np.clip(ao_arr[:, 0], 0.0, 1.0)
        out[:, 1] = np.clip(rg_arr[:, 0], 0.0, 1.0)
        out[:, 2] = np.clip(mt_arr[:, 0], 0.0, 1.0)
        return out.reshape(-1).tolist()

    out_list = [1.0] * n
    for i in range(0, n, 4):
        out_list[i] = max(0.0, min(1.0, float(ao_rgba[i])))
        out_list[i + 1] = max(0.0, min(1.0, float(rough_rgba[i])))
        out_list[i + 2] = max(0.0, min(1.0, float(metal_rgba[i])))
        out_list[i + 3] = 1.0
    return out_list


def read_glb_json(glb_path: Path | str) -> dict[str, Any]:
    with open(glb_path, "rb") as fh:
        hdr = fh.read(20)
        if len(hdr) < 20 or hdr[:4] != b"glTF":
            raise ValueError(f"Invalid GLB header: {glb_path}")
        jlen, jtype = struct.unpack_from("<II", hdr, 12)
        if jtype != 0x4E4F534A:
            raise ValueError(f"Missing JSON chunk in GLB: {glb_path}")
        return json.loads(fh.read(jlen).decode("utf-8"))


def validate_baked_glb_orm_contract(glb_path: Path | str) -> dict[str, Any]:
    """Audits a baked glTF 2.0 `.glb` for strict UE 5.8 Interchange ORM + BaseColor + Normal compliance."""
    doc = read_glb_json(glb_path)
    errors: list[str] = []

    meshes = doc.get("meshes", [])
    if not meshes:
        errors.append("No meshes in GLB")

    has_uv = False
    has_color0 = False
    has_tangent = False
    for m in meshes:
        for prim in m.get("primitives", []):
            attrs = prim.get("attributes", {})
            if "TEXCOORD_0" in attrs:
                has_uv = True
            if "COLOR_0" in attrs:
                has_color0 = True
            if "TANGENT" in attrs:
                has_tangent = True

    if not has_uv:
        errors.append("Missing TEXCOORD_0")
    if not has_color0:
        errors.append("Missing COLOR_0 vertex AO/pointiness")
    if not has_tangent:
        errors.append("Missing TANGENT attribute")

    mats = doc.get("materials", [])
    if not mats:
        errors.append("Zero materials in baked GLB")

    textures = doc.get("textures", [])
    orm_shared_ok = False
    has_base_col = False
    has_normal = False
    has_mr = False
    has_occ = False

    for mat in mats:
        pbr = mat.get("pbrMetallicRoughness", {})
        if "baseColorTexture" in pbr:
            has_base_col = True
        mr_tex = pbr.get("metallicRoughnessTexture")
        occ_tex = mat.get("occlusionTexture")
        if mr_tex is not None:
            has_mr = True
        if occ_tex is not None:
            has_occ = True
        if mr_tex is not None and occ_tex is not None:
            mr_src = textures[mr_tex["index"]].get("source") if mr_tex["index"] < len(textures) else -1
            occ_src = textures[occ_tex["index"]].get("source") if occ_tex["index"] < len(textures) else -2
            if mr_src == occ_src and mr_src >= 0:
                orm_shared_ok = True
        if "normalTexture" in mat:
            has_normal = True

    if not has_base_col:
        errors.append("Missing pbrMetallicRoughness.baseColorTexture")
    if not has_mr:
        errors.append("Missing pbrMetallicRoughness.metallicRoughnessTexture")
    if not has_occ:
        errors.append("Missing occlusionTexture")
    if not orm_shared_ok:
        errors.append("occlusionTexture and metallicRoughnessTexture do NOT share the same packed ORM image!")
    if not has_normal:
        errors.append("Missing normalTexture")

    return {
        "passed": len(errors) == 0,
        "glb": str(glb_path),
        "has_texcoord_0": has_uv,
        "has_color_0": has_color0,
        "has_tangent": has_tangent,
        "has_base_color_texture": has_base_col,
        "has_packed_orm_texture": orm_shared_ok,
        "has_normal_texture": has_normal,
        "image_count": len(doc.get("images", [])),
        "errors": errors,
    }


# ===========================================================================
# 2. Blender 5.2 Cycles GPU Baking Engine (AWS Machine #1 ONLY!)
# ===========================================================================
def _require_blender() -> None:
    if bpy is None:
        raise RuntimeError(
            "Baking requires headless Blender on AWS Machine #1 (`blender --background --python ...`). "
            "Use `--dry-run` locally on Mac!"
        )


def ensure_luminaires_exported() -> list[Path]:
    """Reuses `Tools/blender/export_interior_luminaires.py` so sculpted luminaires are NEVER duplicated."""
    _require_blender()
    import export_interior_luminaires as eil

    exported: list[Path] = []
    targets = (
        (ARCH_FURN_DIR / "arch_hanging_lantern_kharis.glb", eil.export_kharis_lantern),
        (ARCH_FURN_DIR / "arch_pendant_dome_industrial.glb", eil.export_industrial_pendant),
    )
    for glb_path, fn in targets:
        if not glb_path.is_file():
            fn()
        if glb_path.is_file():
            exported.append(glb_path)
    return exported


def _configure_cycles_bake(samples: int = 24) -> None:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = max(8, int(samples))
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.render.bake.margin = 8
    sc.render.bake.use_clear = True
    sc.render.bake.use_selected_to_active = False

    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA", "METAL"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                if any(d.type == dev_type for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = (d.type == dev_type)
                    sc.cycles.device = "GPU"
                    return
            except Exception:
                continue
    except Exception:
        pass
    sc.cycles.device = "CPU"


def _create_procedural_pattern_card(entry: BakeAssetEntry) -> Any:
    """Builds a beveled eye-level rug or tile inlay hero mesh wired to its canonical `material_spec.json` shader."""
    sx, sy, sz = entry.size_m
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.5 * sz))
    obj = bpy.context.active_object
    obj.name = entry.part_id
    obj.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    # Subtle chamfered perimeter edge so rugs & inlays catch grazing light realistically
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(0.008, sz * 0.35), segments=2, affect="EDGES")
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

    mat = smsl.build_cycles_material(entry.spec_mi, mat_name=f"BakeSrc_{entry.part_id}")
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def _import_and_merge_glb(glb_path: Path, part_id: str, pbr_theme: str) -> Any:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    bpy.context.view_layer.update()
    added = [o for o in bpy.data.objects if o not in before]
    mesh_objs = [o for o in added if o.type == "MESH" and o.data is not None and len(o.data.polygons) > 0]
    if not mesh_objs:
        raise RuntimeError(f"No mesh geometry imported from {glb_path}")

    # Bake transforms and join into a single clean hero mesh for unified 1K UV atlas baking
    bpy.ops.object.select_all(action="DESELECT")
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(mesh_objs) > 1:
        bpy.ops.object.join()
    hero = bpy.context.active_object
    hero.name = part_id

    # Clean up empty parent nodes left over from glTF import
    for o in list(bpy.data.objects):
        if o != hero:
            bpy.data.objects.remove(o, do_unlink=True)

    # Upgrade every untextured slot on the hero mesh to its canonical material_spec.json Principled BSDF!
    for sl in hero.material_slots:
        if sl.material is None:
            continue
        nt = sl.material.node_tree if sl.material.use_nodes else None
        has_img = bool(nt and any(n.type == "TEX_IMAGE" and getattr(n, "image", None) is not None for n in nt.nodes))
        if not has_img:
            spec_mi = smsl.resolve_spec_name_for_slot_name(sl.material.name, pbr_theme=pbr_theme)
            if spec_mi is not None:
                rec = smsl.get_material_recipe(spec_mi)
                smsl.populate_cycles_material_from_recipe(sl.material, rec, weathering_profile=None)

    if len(hero.data.materials) == 0:
        fallback = smsl.build_cycles_material("MI_PBR_PaintedSteel", mat_name=f"BakeSrc_{part_id}_Default")
        hero.data.materials.append(fallback)
    return hero


def _ensure_bake_uv_map(obj: Any, uv_name: str = "UVMap") -> None:
    mesh = obj.data
    uv = mesh.uv_layers.get(uv_name) or mesh.uv_layers.new(name=uv_name)
    mesh.uv_layers.active = uv
    uv.active_render = True

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.025, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def _attach_bake_target_image(obj: Any, img: Any) -> list[tuple[Any, Any]]:
    """Adds an active unconnected Image Texture node pointing to `img` in every material on `obj`."""
    created: list[tuple[Any, Any]] = []
    seen = set()
    for sl in obj.material_slots:
        m = sl.material
        if m is None or id(m) in seen:
            continue
        seen.add(id(m))
        m.use_nodes = True
        nt = m.node_tree
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.image = img
        for n in nt.nodes:
            n.select = False
        tex_node.select = True
        nt.nodes.active = tex_node
        created.append((nt, tex_node))
    return created


def _remove_temp_nodes(nodes: list[tuple[Any, Any]]) -> None:
    for nt, n in nodes:
        try:
            nt.nodes.remove(n)
        except Exception:
            pass


def _bake_metallic_via_emit(obj: Any, img_metal: Any) -> None:
    """Bakes Principled BSDF Metallic values via temporary Emission shader routing (standard Cycles technique)."""
    saved_links: list[tuple[Any, Any, Any, Any]] = []
    temp_nodes: list[tuple[Any, Any]] = []
    seen = set()

    try:
        for sl in obj.material_slots:
            m = sl.material
            if m is None or id(m) in seen or not m.use_nodes or not m.node_tree:
                continue
            seen.add(id(m))
            nt = m.node_tree
            out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if out is None or bsdf is None:
                continue
            surf_inp = out.inputs.get("Surface")
            orig_src = surf_inp.links[0].from_socket if (surf_inp and surf_inp.is_linked) else None

            emi = nt.nodes.new("ShaderNodeEmission")
            temp_nodes.append((nt, emi))
            met_inp = bsdf.inputs.get("Metallic")
            if met_inp and met_inp.is_linked:
                nt.links.new(met_inp.links[0].from_socket, emi.inputs["Color"])
            else:
                mv = float(met_inp.default_value) if met_inp else 0.0
                emi.inputs["Color"].default_value = (mv, mv, mv, 1.0)
            emi.inputs["Strength"].default_value = 1.0
            if surf_inp and surf_inp.is_linked:
                nt.links.remove(surf_inp.links[0])
            nt.links.new(emi.outputs["Emission"], surf_inp)
            saved_links.append((nt, surf_inp, orig_src, emi))

        tgt_nodes = _attach_bake_target_image(obj, img_metal)
        try:
            bpy.ops.object.bake(type="EMIT")
        finally:
            _remove_temp_nodes(tgt_nodes)
    finally:
        for nt, surf_inp, orig_src, _emi in saved_links:
            if surf_inp and surf_inp.is_linked:
                nt.links.remove(surf_inp.links[0])
            if orig_src is not None:
                nt.links.new(orig_src, surf_inp)
        _remove_temp_nodes(temp_nodes)


def _has_any_emission(obj: Any) -> bool:
    for sl in obj.material_slots:
        m = sl.material
        if not m or not m.use_nodes or not m.node_tree:
            continue
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                es = n.inputs.get("Emission Strength")
                if es is not None and (es.is_linked or float(es.default_value) > 0.05):
                    return True
            elif n.type == "EMISSION":
                st = n.inputs.get("Strength")
                if st is not None and (st.is_linked or float(st.default_value) > 0.05):
                    return True
    return False


def _build_gltf_orm_material(
    part_id: str,
    basecol_path: Path,
    orm_path: Path,
    normal_path: Path,
    emissive_path: Path | None = None,
) -> Any:
    """Creates a strictly glTF 2.0-compliant Principled BSDF material with:
      - BaseColor (sRGB) -> Base Color
      - Packed ORM (Non-Color) -> SeparateColor:
          R -> glTF Material Output.Occlusion  (triggers shared ORM occlusionTexture + metallicRoughnessTexture!)
          G -> Principled BSDF.Roughness
          B -> Principled BSDF.Metallic
      - Normal (Non-Color) -> Normal Map -> Principled BSDF.Normal
      - Optional Emissive (sRGB) -> Emission Color (Strength = 6.0)"""
    mat = bpy.data.materials.new(name=f"M_BakedORM_{part_id}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Standard Blender glTF 2.0 Occlusion socket node group (`glTF Material Output`)
    gltf_ng = bpy.data.node_groups.get("glTF Material Output")
    if gltf_ng is None:
        gltf_ng = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        gltf_ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    gltf_out = nt.nodes.new("ShaderNodeGroup")
    gltf_out.node_tree = gltf_ng
    gltf_out.name = "glTF Material Output"
    gltf_out.location = (200, -340)

    def _img_node(fp: Path, cs: str, loc: tuple[int, int]):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.location = loc
        img = bpy.data.images.load(str(fp), check_existing=False)
        img.colorspace_settings.name = cs
        node.image = img
        return node

    n_col = _img_node(basecol_path, "sRGB", (-420, 260))
    nt.links.new(n_col.outputs["Color"], bsdf.inputs["Base Color"])

    n_orm = _img_node(orm_path, "Non-Color", (-420, -20))
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-120, -20)
    nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Red"], gltf_out.inputs["Occlusion"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    n_nor = _img_node(normal_path, "Non-Color", (-420, -300))
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (-80, -300)
    nmap.inputs["Strength"].default_value = 1.0
    nt.links.new(n_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if emissive_path is not None and emissive_path.is_file():
        n_emi = _img_node(emissive_path, "sRGB", (-420, -560))
        if "Emission Color" in bsdf.inputs:
            nt.links.new(n_emi.outputs["Color"], bsdf.inputs["Emission Color"])
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 6.0
    return mat


def _export_convex_collision_glb(obj: Any, out_c_glb: Path) -> None:
    """Exports a clean simplified convex-hull `_c.glb` collision mesh paired 1:1 with the hero `.glb`."""
    from mathutils import Vector

    corners = [obj.matrix_world @ Vector(b) for b in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    cx, cy, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))
    sx = max(0.05, max(xs) - min(xs))
    sy = max(0.05, max(ys) - min(ys))
    sz = max(0.05, max(zs) - min(zs))

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, cz))
    col_obj = bpy.context.active_object
    col_obj.name = f"{obj.name}_c"
    col_obj.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    bpy.ops.object.select_all(action="DESELECT")
    col_obj.select_set(True)
    bpy.context.view_layer.objects.active = col_obj
    out_c_glb.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_c_glb),
        export_format="GLB",
        use_selection=True,
        export_materials="NONE",
        export_normals=True,
        export_texcoords=False,
        export_yup=True,
    )
    bpy.data.objects.remove(col_obj, do_unlink=True)


def bake_single_hero_asset(
    entry: BakeAssetEntry,
    *,
    out_dir: Path,
    tex_dir: Path,
    size: int = 1024,
    samples: int = 24,
) -> dict[str, Any]:
    """Bakes 1K BaseColor + packed ORM (R=AO, G=Roughness, B=Metallic) + Normal (+ optional Emissive)
    and exports standard glTF 2.0 `.glb` + `_c.glb` with `COLOR_0` + `TANGENT`."""
    _require_blender()
    import geom as loc_geom

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _configure_cycles_bake(samples=samples)

    if entry.source_kind == "procedural_pattern_card":
        hero = _create_procedural_pattern_card(entry)
    else:
        src_path = REPO_ROOT / entry.source_glb
        if not src_path.is_file():
            raise FileNotFoundError(f"Missing source GLB for {entry.part_id}: {src_path}")
        hero = _import_and_merge_glb(src_path, entry.part_id, entry.pbr_theme)

    _ensure_bake_uv_map(hero)
    has_emi = _has_any_emission(hero)

    asset_tex_dir = tex_dir / entry.part_id
    asset_tex_dir.mkdir(parents=True, exist_ok=True)
    basecol_path = asset_tex_dir / f"{entry.part_id}_basecolor.png"
    orm_path = asset_tex_dir / f"{entry.part_id}_orm.png"
    normal_path = asset_tex_dir / f"{entry.part_id}_normal.png"
    emissive_path = asset_tex_dir / f"{entry.part_id}_emissive.png"

    def _new_img(name: str, cs: str):
        im = bpy.data.images.new(name, width=size, height=size, alpha=False, float_buffer=False)
        im.colorspace_settings.name = cs
        return im

    img_col = _new_img(f"{entry.part_id}_col", "sRGB")
    img_ao = _new_img(f"{entry.part_id}_ao", "Non-Color")
    img_rgh = _new_img(f"{entry.part_id}_rgh", "Non-Color")
    img_met = _new_img(f"{entry.part_id}_met", "Non-Color")
    img_nor = _new_img(f"{entry.part_id}_nor", "Non-Color")

    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    bpy.context.view_layer.objects.active = hero

    # 1. Pure BaseColor albedo (zero direct/indirect lighting!)
    bpy.context.scene.render.bake.use_pass_direct = False
    bpy.context.scene.render.bake.use_pass_indirect = False
    bpy.context.scene.render.bake.use_pass_color = True
    tmp = _attach_bake_target_image(hero, img_col)
    try:
        bpy.ops.object.bake(type="DIFFUSE")
    finally:
        _remove_temp_nodes(tmp)
    img_col.filepath_raw = str(basecol_path)
    img_col.file_format = "PNG"
    img_col.save()

    # 2. Ambient Occlusion (R channel of ORM)
    tmp = _attach_bake_target_image(hero, img_ao)
    try:
        bpy.ops.object.bake(type="AO")
    finally:
        _remove_temp_nodes(tmp)

    # 3. Roughness (G channel of ORM)
    tmp = _attach_bake_target_image(hero, img_rgh)
    try:
        bpy.ops.object.bake(type="ROUGHNESS")
    finally:
        _remove_temp_nodes(tmp)

    # 4. Metallic (B channel of ORM via temporary Emit pass)
    _bake_metallic_via_emit(hero, img_met)

    # Pack ORM -> R=AO, G=Roughness, B=Metallic
    ao_px = np.empty(size * size * 4, dtype=np.float32)
    rgh_px = np.empty(size * size * 4, dtype=np.float32)
    met_px = np.empty(size * size * 4, dtype=np.float32)
    img_ao.pixels.foreach_get(ao_px)
    img_rgh.pixels.foreach_get(rgh_px)
    img_met.pixels.foreach_get(met_px)

    orm_img = _new_img(f"{entry.part_id}_orm", "Non-Color")
    orm_packed = np.ones((size * size, 4), dtype=np.float32)
    orm_packed[:, 0] = np.clip(ao_px.reshape(-1, 4)[:, 0], 0.0, 1.0)
    orm_packed[:, 1] = np.clip(rgh_px.reshape(-1, 4)[:, 0], 0.0, 1.0)
    orm_packed[:, 2] = np.clip(met_px.reshape(-1, 4)[:, 0], 0.0, 1.0)
    orm_img.pixels.foreach_set(orm_packed.reshape(-1))
    orm_img.filepath_raw = str(orm_path)
    orm_img.file_format = "PNG"
    orm_img.save()

    # 5. Tangent-Space Normal Map (glTF 2.0 OpenGL +Y)
    bpy.context.scene.render.bake.normal_space = "TANGENT"
    tmp = _attach_bake_target_image(hero, img_nor)
    try:
        bpy.ops.object.bake(type="NORMAL")
    finally:
        _remove_temp_nodes(tmp)
    img_nor.filepath_raw = str(normal_path)
    img_nor.file_format = "PNG"
    img_nor.save()

    # 6. Optional Emissive pass
    saved_emi_path: Path | None = None
    if has_emi:
        img_emi = _new_img(f"{entry.part_id}_emi", "sRGB")
        tmp = _attach_bake_target_image(hero, img_emi)
        try:
            bpy.ops.object.bake(type="EMIT")
        finally:
            _remove_temp_nodes(tmp)
        img_emi.filepath_raw = str(emissive_path)
        img_emi.file_format = "PNG"
        img_emi.save()
        saved_emi_path = emissive_path

    # Rewire hero mesh to single clean glTF 2.0 ORM Principled BSDF material + COLOR_0!
    baked_mat = _build_gltf_orm_material(entry.part_id, basecol_path, orm_path, normal_path, saved_emi_path)
    hero.data.materials.clear()
    hero.data.materials.append(baked_mat)
    loc_geom.ensure_vertex_ao_pointiness_color_attribute([hero])

    out_glb = out_dir / f"{entry.part_id}.glb"
    out_c_glb = out_dir / f"{entry.part_id}_c.glb"
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    bpy.context.view_layer.objects.active = hero
    export_kw = loc_geom._build_gltf_export_kwargs(str(out_glb), export_materials="EXPORT")
    export_kw["export_image_format"] = "AUTO"
    bpy.ops.export_scene.gltf(**export_kw)

    _export_convex_collision_glb(hero, out_c_glb)

    val = validate_baked_glb_orm_contract(out_glb)
    elapsed = round(time.time() - t0, 2)
    print(
        f"[BakeP1Hero] {entry.part_id:42s} | {size}px ORM | "
        f"glb={out_glb.stat().st_size // 1024:4d}KB | orm_ok={val['passed']} | {elapsed:.1f}s",
        flush=True,
    )
    return {
        "part_id": entry.part_id,
        "category": entry.category,
        "source_kind": entry.source_kind,
        "out_glb": str(out_glb.relative_to(REPO_ROOT)) if out_glb.is_relative_to(REPO_ROOT) else str(out_glb),
        "out_c_glb": str(out_c_glb.relative_to(REPO_ROOT)) if out_c_glb.is_relative_to(REPO_ROOT) else str(out_c_glb),
        "maps": {
            "basecolor": str(basecol_path),
            "orm": str(orm_path),
            "normal": str(normal_path),
            "emissive": str(saved_emi_path) if saved_emi_path else None,
        },
        "size": size,
        "elapsed_sec": elapsed,
        "validation": val,
    }


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    if argv is None:
        raw = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    else:
        raw = list(argv)
    p = argparse.ArgumentParser(description="Bake Phase P1A Hero Parity Assets to glTF 2.0 BaseColor + ORM + Normal")
    p.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    p.add_argument("--tex-dir", default=str(DEFAULT_TEX_DIR))
    p.add_argument("--size", type=int, default=1024, help="Bake texture resolution (default 1024 = 1K)")
    p.add_argument("--samples", type=int, default=24, help="Cycles AO bake samples")
    p.add_argument("--category", default="all", help="Filter by category (or 'all')")
    p.add_argument("--parts", default="", help="Comma-separated list of specific part_ids to bake")
    p.add_argument("--skip-luminaires", action="store_true", help="Do not invoke export_interior_luminaires.py first")
    p.add_argument("--skip-existing", action="store_true", help="Skip part_ids whose baked .glb already exists")
    p.add_argument("--dry-run", action="store_true", help="Print catalog audit JSON without running Blender")
    return p.parse_args(raw)


def run_dry_check(*, category: str = "all", parts: list[str] | None = None) -> dict[str, Any]:
    cat = discover_p1_hero_bake_catalog(category_filter=category, parts_filter=parts)
    by_cat: dict[str, int] = {}
    missing_sources: list[str] = []
    for e in cat:
        by_cat[e.category] = by_cat.get(e.category, 0) + 1
        if not e.source_exists and e.source_kind != "luminaire_reused":
            missing_sources.append(f"{e.part_id} ({e.source_glb})")
    return {
        "schema": "spacegame_p1_hero_orm_bake_v1",
        "total_assets": len(cat),
        "by_category": by_cat,
        "luminaire_exporter_exists": LUMINAIRE_EXPORTER_SCRIPT.is_file(),
        "luminaire_ids": list(LUMINAIRE_IDS),
        "missing_non_luminaire_sources": missing_sources,
        "orm_channel_layout": {"R": "AmbientOcclusion", "G": "Roughness", "B": "Metallic"},
        "spec_summary": smsl.summarize_spec_parity(),
        "assets": [asdict(e) for e in cat],
    }


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    parts_list = [p.strip() for p in args.parts.split(",") if p.strip()] if args.parts else None

    if args.dry_run:
        print(json.dumps(run_dry_check(category=args.category, parts=parts_list), indent=2))
        return 0

    _require_blender()
    out_dir = Path(args.out_dir)
    tex_dir = Path(args.tex_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tex_dir.mkdir(parents=True, exist_ok=True)

    if not args.skip_luminaires:
        ensure_luminaires_exported()

    catalog = discover_p1_hero_bake_catalog(category_filter=args.category, parts_filter=parts_list)
    results: list[dict[str, Any]] = []
    t_all = time.time()

    for entry in catalog:
        out_glb = out_dir / f"{entry.part_id}.glb"
        if args.skip_existing and out_glb.is_file():
            print(f"[BakeP1Hero] Skipping existing {entry.part_id}", flush=True)
            continue
        rec = bake_single_hero_asset(
            entry,
            out_dir=out_dir,
            tex_dir=tex_dir,
            size=args.size,
            samples=args.samples,
        )
        results.append(rec)

    manifest = {
        "schema": "spacegame_p1_hero_orm_bake_v1",
        "baked_count": len(results),
        "passed_validation": sum(1 for r in results if r["validation"]["passed"]),
        "size": args.size,
        "samples": args.samples,
        "elapsed_total_sec": round(time.time() - t_all, 1),
        "results": results,
    }
    man_path = out_dir / "p1_hero_bake_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[BakeP1Hero] DONE: {len(results)} assets baked in {manifest['elapsed_total_sec']}s -> {man_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
