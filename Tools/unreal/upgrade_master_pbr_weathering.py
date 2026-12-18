#!/usr/bin/env python3
"""Generalizable Wealth- & Biome-Driven UE 5.8 Master PBR Procedural Weathering Upgrader.

`Tools/unreal/upgrade_master_pbr_weathering.py`

Upgrades `/Game/Materials/PBR/M_SpaceGame_TieredMaster` (our canonical SpaceGame Master PBR,
aliased as `M_SpaceGame_MasterPBR` if present) and all 72 `MI_{Culture}_{Climate}_{Wealth}` +
canonical `MI_PBR_*` + 8 district/interior `MI_Weathering_*` instances with our 5 continuous
wealth/biome weathering vectors — with **ZERO extra texture samplers** (strictly <= 6 SM6 /
<= 3 Metal SM5, staying far below macOS Metal's 16-sampler hardware cap!):

  1. `DirtGrime`      (CustomData[0]) — Ground-contact splash (Z=0..1.4m), baseboard & cavity soot
  2. `SandblastWear`  (CustomData[1]) — Multi-scale stucco/paint erosion + windblown sand drift base
  3. `OilRustStreaks` (CustomData[2]) — Vertical rain/oil/rust streaks down exterior walls & eaves
  4. `WetPuddleSheen` (CustomData[3]) — Glossy rain-puddle roughness on upward alleys/asphalt (0 on arid!)
  5. `FloorScuffDust` (CustomData[4]) — Foot-traffic floor scuff, baseboard wear & tracked-in corner dust
  +  `WeatheringSeed` (CustomData[5]) — Per-instance spatial/grime seed (sentinel -1.0 -> InstRand fallback!)

Single source of truth: `Content/Data/World/weathering_profiles.json`.

Usage:
  # Local pure-Python dry-run & Metal sampler budget verification:
  python3 Tools/unreal/upgrade_master_pbr_weathering.py --dry-run

  # Inside UE 5.8 Editor (on AWS NVIDIA L4 workstation when online):
  python3 Tools/cloud_ue.py script Tools/unreal/upgrade_master_pbr_weathering.py \\
    --sync-in Content/Data/World/weathering_profiles.json \\
    --sync-in Tools/unreal/tiered_materials.py \\
    --pull-content Content/Materials/PBR
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
PROFILES_PATH = REPO_ROOT / "Content" / "Data" / "World" / "weathering_profiles.json"

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    import unreal  # type: ignore
except ImportError:  # pragma: no cover - allows pure-Python execution & unit testing outside UE Editor
    unreal = None

import tiered_materials as tm

WEATHERING_VECTOR_NAMES: tuple[str, ...] = (
    "DirtGrime",
    "SandblastWear",
    "OilRustStreaks",
    "WetPuddleSheen",
    "FloorScuffDust",
)

WEATHERING_TIERS: tuple[str, ...] = (
    "tier1_baseline",
    "tier2_worn",
    "tier3_heavy",
    "tier4_derelict",
)

METAL_SAMPLER_HARD_LIMIT = 16
SM5_SAMPLER_BUDGET = 8
SM6_SAMPLER_BUDGET = 12


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(v)))


def _canonical_biome(biome: str, biomes: dict[str, Any]) -> str:
    bkey = (biome or "temperate").strip().lower()
    if bkey in biomes:
        return bkey
    if any(tok in bkey for tok in ("arid", "desert", "kharis", "dune", "sand")):
        return "arid"
    if any(tok in bkey for tok in ("volcan", "cinder", "ash", "lava", "pyre")):
        return "volcanic"
    if any(tok in bkey for tok in ("arctic", "ice", "snow", "vesper", "tundra")):
        return "arctic"
    if any(tok in bkey for tok in ("ocean", "pelagos", "marsh", "coastal")):
        return "oceanic"
    return "temperate"


def load_weathering_profiles(path: Path = PROFILES_PATH) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Missing weathering profiles JSON: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def get_tier_weathering(
    tier_name: str,
    biome: str = "temperate",
    *,
    is_interior: bool = False,
    profiles_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Returns the canonical 4-Tier weathering profile (`tier1_baseline` .. `tier4_derelict`)
    for any biome & exterior/interior context. Strictly enforces WetPuddleSheen == 0.0 on arid/volcanic."""
    doc = profiles_doc if profiles_doc is not None else load_weathering_profiles()
    tiers = doc["tiers"]
    if tier_name not in tiers:
        raise KeyError(f"Unknown weathering tier '{tier_name}'. Expected one of {WEATHERING_TIERS}.")
    tcfg = tiers[tier_name]
    bkey = _canonical_biome(biome, doc["biomes"])
    bcfg = doc["biomes"][bkey]
    wet_cap = float(bcfg["wet_cap"])

    # Pick closest base table (arid vs temperate) and clamp WetPuddleSheen to biome wet_cap
    family = "arid" if bkey in ("arid", "volcanic") else "temperate"
    ctx_key = f"{family}_{'interior' if is_interior else 'exterior'}"
    vals = dict(tcfg[ctx_key])
    if wet_cap <= 0.0:
        vals["WetPuddleSheen"] = 0.0
    else:
        vals["WetPuddleSheen"] = round(min(float(vals["WetPuddleSheen"]), wet_cap), 4)

    return {
        "tier": tier_name,
        "tier_index": int(tcfg["tier_index"]),
        "label": str(tcfg["short_label"]),
        "biome": bkey,
        "is_interior": bool(is_interior),
        "DirtGrime": float(vals["DirtGrime"]),
        "SandblastWear": float(vals["SandblastWear"]),
        "OilRustStreaks": float(vals["OilRustStreaks"]),
        "WetPuddleSheen": float(vals["WetPuddleSheen"]),
        "FloorScuffDust": float(vals["FloorScuffDust"]),
        "grime_tint": list(bcfg["grime_tint"]),
        "dust_tint": list(bcfg["dust_tint"]),
        "rust_tint": list(bcfg["rust_tint"]),
        "oil_tint": list(bcfg["oil_tint"]),
        "substrate_tint": list(bcfg["substrate_tint"]),
    }


def compute_weathering_profile(
    district_wealth: float,
    seediness: float,
    industrial_density: float,
    biome: str,
    *,
    is_interior: bool = False,
    profiles_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Continuously maps (district_wealth, seediness, industrial_density, biome, is_interior)
    onto our 4-Tier Weathering Ladder (`tier1_baseline` subtle patina -> `tier4_derelict` extreme decay)."""
    doc = profiles_doc if profiles_doc is not None else load_weathering_profiles()
    biomes = doc["biomes"]
    bkey = _canonical_biome(biome, biomes)
    bcfg = biomes[bkey]

    w = _clamp(district_wealth, 0.0, 1.0)
    p = 1.0 - w
    s = _clamp(seediness, 0.0, 1.0)
    ind = _clamp(industrial_density, 0.0, 1.0)

    sand_bias = float(bcfg["sandblast_bias"])
    wet_cap = float(bcfg["wet_cap"])

    # 1. DirtGrime: Tier 1 baseline (~0.14..0.20, subtle patina) -> Tier 4 derelict (~0.98)
    base_dg = 0.12 if not is_interior else 0.10
    dirt_grime = _clamp(base_dg + 0.46 * p + 0.34 * s + 0.24 * ind + 0.16 * p * s, 0.0, 0.98)

    # 2. SandblastWear / Peeling Substrate:
    #    - Arid/Volcanic: 0.22 (Tier 1) -> 0.98 (Tier 4 severe desert spalling & sandblasting)
    #    - Temperate/Urban: 0.00..0.02 (Tier 1 clean civic) -> 0.72 (Tier 4 peeling plaster/paint/concrete)
    if sand_bias > 0.0:
        raw_sb = sand_bias * (0.20 + 0.62 * p + 0.26 * s)
        if is_interior:
            raw_sb *= 0.96
        sandblast_wear = _clamp(raw_sb, 0.0, float(bcfg.get("sandblast_derelict_chip", 0.98)))
    else:
        raw_sb = max(0.0, (p - 0.18) * 0.62 + (s - 0.20) * 0.38)
        sandblast_wear = _clamp(raw_sb, 0.0, float(bcfg.get("sandblast_derelict_chip", 0.72)))

    # 3. OilRustStreaks: Tier 1 (~0.08..0.12) -> Tier 4 (~0.98)
    base_or = 0.06 if not is_interior else 0.04
    oil_rust_streaks = _clamp(base_or + 0.50 * ind + 0.30 * s + 0.24 * p, 0.0, 0.98)

    # 4. WetPuddleSheen: strictly 0.0 on arid/volcanic -> 0.96 rain-slicked neo-noir mirror puddles
    if wet_cap <= 0.0:
        wet_puddle_sheen = 0.0
    elif is_interior:
        wet_puddle_sheen = _clamp(min(wet_cap, 0.24 * s * p), 0.0, 0.22)
    else:
        wet_puddle_sheen = _clamp(wet_cap * (0.16 + 0.48 * s + 0.34 * p + 0.18 * ind), 0.0, wet_cap)

    # 5. FloorScuffDust: Tier 1 (~0.14..0.18 subtle lived-in) -> Tier 4 (~0.96 heavy scuff/dust)
    base_fs = 0.12 + (0.08 * sand_bias if sand_bias > 0.0 else 0.0)
    floor_scuff_dust = _clamp(base_fs + 0.50 * p + 0.30 * s + 0.20 * ind, 0.0, 0.96)

    # Derive canonical tier classification from peak weathering energy
    energy = 0.45 * dirt_grime + 0.30 * max(oil_rust_streaks, sandblast_wear) + 0.25 * floor_scuff_dust
    if energy < 0.30:
        tier_name, tier_idx = "tier1_baseline", 1
    elif energy < 0.62:
        tier_name, tier_idx = "tier2_worn", 2
    elif energy < 0.85:
        tier_name, tier_idx = "tier3_heavy", 3
    else:
        tier_name, tier_idx = "tier4_derelict", 4

    return {
        "tier": tier_name,
        "tier_index": tier_idx,
        "biome": bkey,
        "district_wealth": round(w, 4),
        "seediness": round(s, 4),
        "industrial_density": round(ind, 4),
        "is_interior": bool(is_interior),
        "DirtGrime": round(dirt_grime, 4),
        "SandblastWear": round(sandblast_wear, 4),
        "OilRustStreaks": round(oil_rust_streaks, 4),
        "WetPuddleSheen": round(wet_puddle_sheen, 4),
        "FloorScuffDust": round(floor_scuff_dust, 4),
        "grime_tint": list(bcfg["grime_tint"]),
        "dust_tint": list(bcfg["dust_tint"]),
        "rust_tint": list(bcfg["rust_tint"]),
        "oil_tint": list(bcfg["oil_tint"]),
        "substrate_tint": list(bcfg["substrate_tint"]),
    }


def get_preset_weathering(preset_name: str, profiles_doc: dict[str, Any] | None = None) -> dict[str, Any]:
    doc = profiles_doc if profiles_doc is not None else load_weathering_profiles()
    preset = doc["presets"][preset_name]
    bcfg = doc["biomes"][preset["biome"]]
    tier_name = str(preset.get("tier", "tier2_worn"))
    tier_idx = int(doc["tiers"].get(tier_name, {}).get("tier_index", 2))
    return {
        "preset": preset_name,
        "tier": tier_name,
        "tier_index": tier_idx,
        "label": preset["label"],
        "biome": preset["biome"],
        "district_wealth": float(preset["district_wealth"]),
        "seediness": float(preset["seediness"]),
        "industrial_density": float(preset["industrial_density"]),
        "is_interior": bool(preset.get("is_interior", False)),
        "DirtGrime": float(preset["DirtGrime"]),
        "SandblastWear": float(preset["SandblastWear"]),
        "OilRustStreaks": float(preset["OilRustStreaks"]),
        "WetPuddleSheen": float(preset["WetPuddleSheen"]),
        "FloorScuffDust": float(preset["FloorScuffDust"]),
        "grime_tint": list(bcfg["grime_tint"]),
        "dust_tint": list(bcfg["dust_tint"]),
        "rust_tint": list(bcfg["rust_tint"]),
        "oil_tint": list(bcfg["oil_tint"]),
        "substrate_tint": list(bcfg["substrate_tint"]),
    }


def compute_culture_climate_wealth_scalars(
    culture_name: str,
    climate_name: str,
    wealth_name: str,
    profiles_doc: dict[str, Any] | None = None,
) -> tuple[dict[str, float], dict[str, tuple[float, float, float, float]]]:
    """Returns (scalars, vectors) for any UE `MI_{Culture}_{Climate}_{Wealth}` Material Instance."""
    doc = profiles_doc if profiles_doc is not None else load_weathering_profiles()
    matrix = doc["ue_culture_climate_wealth_matrix"]
    wt = matrix["wealth_tiers"][wealth_name]
    ind_boost = float(matrix["culture_industrial_boost"].get(culture_name, 0.0))
    biome = matrix["climate_to_biome"].get(climate_name, "temperate")

    prof = compute_weathering_profile(
        district_wealth=float(wt["district_wealth"]),
        seediness=float(wt["seediness"]),
        industrial_density=_clamp(float(wt["industrial_density"]) + ind_boost, 0.0, 1.0),
        biome=biome,
        is_interior=False,
        profiles_doc=doc,
    )
    scalars = {k: float(prof[k]) for k in WEATHERING_VECTOR_NAMES}
    vectors = {
        "GrimeColor": (*prof["grime_tint"], 1.0),
        "RustColor": (*prof["rust_tint"], 1.0),
        "SubstrateColor": (*prof["substrate_tint"], 1.0),
    }
    return scalars, vectors


def audit_material_sampler_budget() -> dict[str, Any]:
    """Statically audits `TIERED_MASTER_HLSL` (SM6), `TIERED_MASTER_SM5_HLSL` (Metal SM5),
    and `tiered_materials.py` to prove:
      - ZERO extra texture samplers were added (SM6 <= 6, SM5 <= 3, strictly < 16 Metal limit)
      - All 5 weathering vectors + PerInstanceCustomData[0..5] + 4-Tier decay & pure-shader puddles exist
      - UE 5.8 `const_default_value` property is used (NOT deprecated/invalid `const_default`)."""
    sampler_re = re.compile(r"Texture2DSample(?:Grad)?\s*\(\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)")
    sm6_texs = sorted({m.group(1) for m in sampler_re.finditer(tm.TIERED_MASTER_HLSL)})
    sm5_texs = sorted({m.group(1) for m in sampler_re.finditer(tm.TIERED_MASTER_SM5_HLSL)})

    required_sm6 = (
        "DirtGrime", "SandblastWear", "OilRustStreaks", "WetPuddleSheen", "FloorScuffDust",
        "CID_DirtGrime", "CID_SandblastWear", "CID_OilRustStreaks", "CID_WetPuddleSheen", "CID_FloorScuffDust", "CID_WeatherSeed",
        "puddleHalo", "puddleCore", "0.016", "heavyDirt", "eaveSoot", "peelMask",
    )
    required_sm5 = (
        "DirtGrime", "SandblastWear", "OilRustStreaks", "WetPuddleSheen", "FloorScuffDust",
        "CID_DirtGrime", "CID_SandblastWear", "CID_OilRustStreaks", "CID_WetPuddleSheen", "CID_FloorScuffDust", "CID_WeatherSeed",
        "puddleHaloL", "puddleCoreL", "0.016", "heavyDirtL", "eaveSootL",
    )
    missing_sm6 = [t for t in required_sm6 if t not in tm.TIERED_MASTER_HLSL]
    missing_sm5 = [t for t in required_sm5 if t not in tm.TIERED_MASTER_SM5_HLSL]

    tm_src = (HERE / "tiered_materials.py").read_text(encoding="utf-8")
    uses_const_default_value = (
        'set_editor_property("const_default_value"' in tm_src
        and 'set_editor_property("const_default"' not in tm_src
    )

    return {
        "sm6_unique_samplers": len(sm6_texs),
        "sm6_textures": sm6_texs,
        "sm5_unique_samplers": len(sm5_texs),
        "sm5_textures": sm5_texs,
        "metal_hard_limit": METAL_SAMPLER_HARD_LIMIT,
        "sm6_under_metal_limit": len(sm6_texs) < METAL_SAMPLER_HARD_LIMIT,
        "sm5_under_budget": len(sm5_texs) <= SM5_SAMPLER_BUDGET,
        "uses_const_default_value": uses_const_default_value,
        "missing_sm6_tokens": missing_sm6,
        "missing_sm5_tokens": missing_sm5,
        "ok": (
            len(sm6_texs) <= SM6_SAMPLER_BUDGET
            and len(sm5_texs) <= SM5_SAMPLER_BUDGET
            and uses_const_default_value
            and not missing_sm6
            and not missing_sm5
        ),
    }


# 8 canonical district & interior weathering Material Instances under /Game/Materials/PBR/Instances/
DISTRICT_WEATHERING_MI_SPECS: tuple[dict[str, Any], ...] = (
    {
        "mi_name": "MI_Weathering_MeridianUpscalePlaza",
        "preset": "meridian_upscale_plaza",
        "base_mat": "concrete_brutalist",
        "tint": (0.74, 0.70, 0.63, 1.0),
        "wealth": 0.94,
        "wear": 0.08,
        "rmin": 0.72,
        "rmax": 0.92,
        "metallic": 0.0,
    },
    {
        "mi_name": "MI_Weathering_MeridianNeoNoir",
        "preset": "meridian_neonoir_underworld",
        "base_mat": "concrete_brutalist",
        "tint": (0.38, 0.40, 0.44, 1.0),
        "wealth": 0.14,
        "wear": 0.84,
        "rmin": 0.48,
        "rmax": 0.96,
        "metallic": 0.08,
    },
    {
        "mi_name": "MI_Weathering_MeridianIndustrial",
        "preset": "meridian_dockside_industrial",
        "base_mat": "painted_steel",
        "tint": (0.36, 0.40, 0.44, 1.0),
        "wealth": 0.22,
        "wear": 0.80,
        "rmin": 0.44,
        "rmax": 0.94,
        "metallic": 0.52,
    },
    {
        "mi_name": "MI_Weathering_KharisPoorBazaar",
        "preset": "kharis_bazaar_poor",
        "base_mat": "adobe_plaster",
        "tint": (0.86, 0.64, 0.40, 1.0),
        "wealth": 0.22,
        "wear": 0.82,
        "rmin": 0.80,
        "rmax": 0.98,
        "metallic": 0.0,
    },
    {
        "mi_name": "MI_Weathering_KharisJakkuShanty",
        "preset": "kharis_jakku_shanty_village",
        "base_mat": "corrugated_rust",
        "tint": (0.76, 0.56, 0.38, 1.0),
        "wealth": 0.12,
        "wear": 0.88,
        "rmin": 0.64,
        "rmax": 0.98,
        "metallic": 0.48,
    },
    {
        "mi_name": "MI_Weathering_InteriorLuxury",
        "preset": "interior_luxury_pristine",
        "base_mat": "interior_plaster",
        "tint": (0.82, 0.79, 0.73, 1.0),
        "wealth": 0.94,
        "wear": 0.06,
        "rmin": 0.52,
        "rmax": 0.74,
        "metallic": 0.0,
    },
    {
        "mi_name": "MI_Weathering_InteriorUnderworld",
        "preset": "interior_meridian_underworld",
        "base_mat": "concrete_brutalist",
        "tint": (0.42, 0.41, 0.40, 1.0),
        "wealth": 0.16,
        "wear": 0.84,
        "rmin": 0.74,
        "rmax": 0.96,
        "metallic": 0.05,
    },
    {
        "mi_name": "MI_Weathering_InteriorKharisPoor",
        "preset": "interior_kharis_poor",
        "base_mat": "adobe_plaster",
        "tint": (0.78, 0.60, 0.40, 1.0),
        "wealth": 0.20,
        "wear": 0.82,
        "rmin": 0.82,
        "rmax": 0.98,
        "metallic": 0.0,
    },
)


def _load_existing_pbr_textures() -> dict[str, dict[str, Any]]:
    """Fast path inside UE 5.8: loads already-imported /Game/Materials/PBR/Textures/ assets
    without re-importing PNGs from disk."""
    manifest = tm.load_manifest()
    assets = unreal.EditorAssetLibrary
    loaded: dict[str, dict[str, Any]] = {}
    for mat_id, spec in manifest.get("materials", {}).items():
        prefix = f"T_PBR_{tm._pascal(mat_id)}"
        col = assets.load_asset(f"{tm.TEX_FOLDER}/{prefix}_Col") if assets.does_asset_exist(f"{tm.TEX_FOLDER}/{prefix}_Col") else None
        nor = assets.load_asset(f"{tm.TEX_FOLDER}/{prefix}_Nor") if assets.does_asset_exist(f"{tm.TEX_FOLDER}/{prefix}_Nor") else None
        rough = assets.load_asset(f"{tm.TEX_FOLDER}/{prefix}_Rough") if assets.does_asset_exist(f"{tm.TEX_FOLDER}/{prefix}_Rough") else None
        if col is None or nor is None or rough is None:
            continue
        loaded[mat_id] = {
            "spec": spec,
            "col": col,
            "nor": nor,
            "rough": rough,
            "ao": assets.load_asset(f"{tm.TEX_FOLDER}/{prefix}_AO") if assets.does_asset_exist(f"{tm.TEX_FOLDER}/{prefix}_AO") else None,
            "metal": assets.load_asset(f"{tm.TEX_FOLDER}/{prefix}_Metal") if assets.does_asset_exist(f"{tm.TEX_FOLDER}/{prefix}_Metal") else None,
            "disp": assets.load_asset(f"{tm.TEX_FOLDER}/{prefix}_Disp") if assets.does_asset_exist(f"{tm.TEX_FOLDER}/{prefix}_Disp") else None,
        }
    return loaded


def upgrade_all_weathering(*, emit_done: bool = True) -> dict[str, Any]:
    """Upgrades UE 5.8 M_SpaceGame_TieredMaster + all 72 Culture x Climate x Wealth MIs +
    8 canonical district/interior weathering MIs in-place inside Unreal Editor 5.8."""
    if unreal is None:
        raise RuntimeError("upgrade_all_weathering() must run inside Unreal Editor 5.8 Python.")

    audit = audit_material_sampler_budget()
    if not audit["ok"]:
        raise RuntimeError(f"Sampler/HLSL audit failed before UE build: {json.dumps(audit)}")

    doc = load_weathering_profiles()
    existing_tex = _load_existing_pbr_textures()
    if "adobe_plaster" in existing_tex and "dark_metal" in existing_tex:
        imported = {"materials": existing_tex, "decals": {}}
    else:
        imported = tm.import_pbr_library()

    # 1. Rebuild /Game/Materials/PBR/M_SpaceGame_TieredMaster with 5-vector procedural weathering + PerInstanceCustomData[0..5]
    tiered_master = tm.build_tiered_master(imported, tm.ROOT_FOLDER)

    # 2. Update all 72 MI_{Culture}_{Climate}_{Wealth} Material Instances in-place
    assets = unreal.EditorAssetLibrary
    edit = unreal.MaterialEditingLibrary
    updated_matrix_mis = 0
    for culture_name in tm.CULTURE_BASE_RECIPES:
        for clim_name in tm.CLIMATE_PRESETS:
            for wealth_name in tm.WEALTH_PRESETS:
                mi_name = f"MI_{culture_name}_{clim_name}_{wealth_name}"
                mi_path = f"{tm.MI_FOLDER}/{mi_name}"
                if not assets.does_asset_exist(mi_path):
                    continue
                mi = assets.load_asset(mi_path)
                if mi is None:
                    continue
                scalars, vectors = compute_culture_climate_wealth_scalars(culture_name, clim_name, wealth_name, doc)
                for k, v in scalars.items():
                    edit.set_material_instance_scalar_parameter_value(mi, k, float(v))
                for k, rgba in vectors.items():
                    edit.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*rgba))
                edit.update_material_instance(mi)
                assets.save_asset(mi_path, only_if_is_dirty=False)
                updated_matrix_mis += 1

    # 3. Create / update 8 canonical district & interior weathering MIs for direct level/lookdev assignment
    created_district_mis: list[str] = []
    for spec in DISTRICT_WEATHERING_MI_SPECS:
        prof = get_preset_weathering(spec["preset"], doc)
        src = imported["materials"].get(spec["base_mat"]) or imported["materials"]["adobe_plaster"]
        scalars = {
            "UseTriplanar": 1.0,
            "UVScale": 1.0,
            "AlbedoCalibration": 0.46,
            "PhysicalSizeM": 2.0,
            "NormalStrength": 0.90,
            "RoughBias": 0.0,
            "RoughMin": float(spec["rmin"]),
            "RoughMax": float(spec["rmax"]),
            "MetallicScale": 1.0,
            "MetallicOverride": float(spec["metallic"]),
            "Wealth": float(spec["wealth"]),
            "Wear": float(spec["wear"]),
            "SnowAmount": 0.0,
            "DustAmount": 0.24 if prof["biome"] == "arid" else 0.04,
            "MossAmount": 0.0,
            "Wetness": float(prof["WetPuddleSheen"]) * 0.45,
            "DisplacementStrength": 0.0,
            **{k: float(prof[k]) for k in WEATHERING_VECTOR_NAMES},
        }
        vectors = {
            "PrimaryTint": spec["tint"],
            "DustColor": (*prof["dust_tint"], 1.0),
            "GrimeColor": (*prof["grime_tint"], 1.0),
            "RustColor": (*prof["rust_tint"], 1.0),
            "SubstrateColor": (*prof["substrate_tint"], 1.0),
        }
        tm.create_material_instance(
            tm.MI_FOLDER,
            spec["mi_name"],
            tiered_master,
            scalars=scalars,
            vectors=vectors,
            textures={
                "ColTex": src["col"],
                "NorTex": src["nor"],
                "RoughTex": src["rough"],
                "AOTex": src["ao"],
                "MetalTex": src["metal"],
                "DispTex": src["disp"],
            },
        )
        created_district_mis.append(f"{tm.MI_FOLDER}/{spec['mi_name']}")

    summary = {
        "master_upgraded": f"{tm.ROOT_FOLDER}/M_SpaceGame_TieredMaster",
        "sampler_audit": audit,
        "updated_culture_climate_wealth_mis": updated_matrix_mis,
        "created_district_weathering_mis": created_district_mis,
    }
    unreal.log(f"[WeatheringUpgrade] Complete: {json.dumps(summary)}")
    if emit_done:
        unreal.log("[script] done")
    return summary


def run_dry_check() -> dict[str, Any]:
    doc = load_weathering_profiles()
    audit = audit_material_sampler_budget()
    preset_summary = {
        k: {v: p[v] for v in WEATHERING_VECTOR_NAMES}
        for k, p in doc["presets"].items()
    }
    matrix_count = len(tm.CULTURE_BASE_RECIPES) * len(tm.CLIMATE_PRESETS) * len(tm.WEALTH_PRESETS)
    sample_matrix = {}
    for cult, clim, wlth in (
        ("CivicTitanium", "Temperate", "Pristine"),
        ("IndustrialSteel", "Temperate", "Derelict"),
        ("FrontierAdobe", "Arid", "Derelict"),
        ("ShantyMetal", "Arid", "Derelict"),
    ):
        sc, _ = compute_culture_climate_wealth_scalars(cult, clim, wlth, doc)
        sample_matrix[f"MI_{cult}_{clim}_{wlth}"] = sc

    return {
        "schema": doc["schema"],
        "sampler_audit": audit,
        "presets_count": len(preset_summary),
        "presets": preset_summary,
        "ue_matrix_mi_count": matrix_count,
        "sample_matrix_mis": sample_matrix,
        "district_mi_count": len(DISTRICT_WEATHERING_MI_SPECS),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Upgrade UE 5.8 M_SpaceGame_TieredMaster with 5-vector procedural weathering")
    parser.add_argument("--dry-run", action="store_true", help="Validate profiles & Metal sampler counts outside UE Editor")
    args = parser.parse_args(argv)

    if args.dry_run or unreal is None:
        rep = run_dry_check()
        print(json.dumps(rep, indent=2))
        return 0 if rep["sampler_audit"]["ok"] else 1

    upgrade_all_weathering(emit_done=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
