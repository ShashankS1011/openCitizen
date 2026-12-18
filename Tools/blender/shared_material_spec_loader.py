#!/usr/bin/env python3
"""Canonical Single-Source-of-Truth Material Spec Loader for Blender Cycles <-> UE 5.8 Parity.

`Tools/blender/shared_material_spec_loader.py`

Reads the EXACT same canonical data files consumed by UE 5.8 (`Tools/unreal/tiered_materials.py`
and `Source/SpaceGame/Private/SpaceSite.cpp`):
  1. `Content/Data/material_spec.json` (`spacegame_material_spec_v1`)
  2. `Content/Data/World/weathering_profiles.json` (`spacegame_procedural_weathering_v2`)
  3. `SourceAssets/pbr_library/manifest.json` (CC0 Poly Haven 2K PBR scans + `aerospace_panel` 2K suite)

Provides:
  - Pure-Python canonical catalog & resolver (zero `bpy` required -> 100% unit-testable on Mac):
      * Resolves every base PBR, forged_gunmetal, culture override, Culture x Climate x Wealth (72 MIs),
        specialized_pbr, sc_ship_interior_pbr, semantic_interior_pbr, emissive, and glass instance.
      * Maps interior floor tokens, interior structural detail tokens, room palette slots, street
        part IDs + palettes, and GLB material slot names to the exact UE 5.8 `MI_*` entry.
      * Computes exact UE-matched albedo calibration (`calScale`), roughness bounds (`rmin`, `rmax`,
        `rbias`), metallic values, normal strengths (`normal_str * normal_scale_triplanar`), and
        wet-puddle mirror calibration (`puddle_mirror_roughness = 0.016`).
  - Cycles Principled BSDF builder (`build_cycles_material`, `build_cycles_material_for_street_part`,
    `build_room_palette_mats_from_spec`, `upgrade_scene_materials_from_spec`):
      * Wires real Poly Haven 2K textures (and `ship_hull_composite_*.png` for `aerospace_panel`,
        with DirectX green-channel flip) using Object-space Box Projection scaled by `1 / physical_size_m`
        (matching UE `UseTriplanar=1.0`, `tileScale = 1 / PhysicalSizeM`).
      * Generates & binds the exact same diamond-medallion woven rug PNGs (`T_PBR_KilimRug_Col.png`,
        `T_PBR_EmeraldGoldRug_Col.png`) as `Tools/unreal/tiered_materials.py`.
      * Splices our canonical `SG_SpecParityWeathering` Cycles node group reading `shader_calibration`
        directly from `material_spec.json` (wet-puddle roughness `0.016`, `puddle_halo_albedo_darken=0.58`,
        `puddle_normal_flatten=0.98`, 82% rooftop weathering suppression, and exact biome tints).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import struct
import sys
import tempfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
UNREAL_DIR = REPO_ROOT / "Tools" / "unreal"
if str(UNREAL_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_DIR))

import upgrade_master_pbr_weathering as uwp  # noqa: E402

try:
    import bpy  # type: ignore
except ImportError:  # pragma: no cover - pure-Python mode on Mac / CI
    bpy = None

MATERIAL_SPEC_PATH = REPO_ROOT / "Content" / "Data" / "material_spec.json"
WEATHERING_PROFILES_PATH = REPO_ROOT / "Content" / "Data" / "World" / "weathering_profiles.json"
PBR_LIB_DIR = REPO_ROOT / "SourceAssets" / "pbr_library"
PBR_MANIFEST_PATH = PBR_LIB_DIR / "manifest.json"
SHIP_TEX_DIR = REPO_ROOT / "SourceAssets" / "generated" / "ship_textures"
PROC_TEX_CACHE_DIR = Path(tempfile.gettempdir()) / "sg_pbr_procedural_blender"

CLIMATE_PRESETS: dict[str, dict[str, Any]] = {
    "Arid": {"SnowAmount": 0.0, "DustAmount": 0.35, "MossAmount": 0.0, "Wetness": 0.0, "DustColor": (0.62, 0.46, 0.30, 1.0)},
    "Arctic": {"SnowAmount": 0.62, "DustAmount": 0.0, "MossAmount": 0.0, "Wetness": 0.0, "DustColor": (0.82, 0.86, 0.92, 1.0)},
    "Volcanic": {"SnowAmount": 0.0, "DustAmount": 0.45, "MossAmount": 0.0, "Wetness": 0.0, "DustColor": (0.06, 0.058, 0.055, 1.0)},
    "Temperate": {"SnowAmount": 0.0, "DustAmount": 0.0, "MossAmount": 0.32, "Wetness": 0.12, "DustColor": (0.35, 0.34, 0.30, 1.0)},
}

WEALTH_PRESETS: dict[str, dict[str, float]] = {
    "Derelict": {"Wealth": 0.12, "Wear": 0.80},
    "Frontier": {"Wealth": 0.55, "Wear": 0.38},
    "Pristine": {"Wealth": 0.92, "Wear": 0.12},
}

# Exact 1:1 Floor Token -> Canonical UE Material Instance Name (Content/Data/material_spec.json)
FLOOR_TOKEN_TO_SPEC_MI: dict[str, str] = {
    "travertine_marble": "MI_PBR_TravertineMarble",
    "walnut_herringbone": "MI_PBR_WalnutPolished",
    "woven_office_carpet": "MI_PBR_OfficeCarpet",
    "ceramic_slate_tile": "MI_PBR_CeramicSlateTile",
    "terrazzo_shop_tile": "MI_PBR_TerrazzoTile",
    "warm_oak_plank": "MI_PBR_OakPlank",
    "ceramic_bath_tile": "MI_PBR_CeramicBathTile",
    "checker_kitchen_tile": "MI_PBR_TerrazzoTile",
    "corridor_slate_tile": "MI_PBR_CeramicSlateTile",
    "sealed_concrete": "MI_PBR_SealedConcrete",
    "stained_grime_concrete": "MI_PBR_StainedConcrete",
    "ribbed_steel_grate": "MI_PBR_RustyGrate",
    "worn_linoleum_tile": "MI_PBR_WornLinoleum",
    "kharis_sandstone_flag": "MI_PBR_KharisSandstoneFlag",
    "kharis_damp_flagstone": "MI_PBR_KharisDampFlagstone",
    "elevator_shaft_steel": "MI_PBR_ForgedGunmetal",
}

# Exact 1:1 Structural Detail Token -> Canonical UE Material Instance Name (mirrors SpaceSite.cpp::ResolveArchDetailMaterialPath)
DETAIL_TOKEN_TO_SPEC_MI: dict[str, str] = {
    # Beams, shelves, baseboards, wainscoting
    "desert_cedar_beam": "MI_PBR_DesertCedar",
    "cedar_beam": "MI_PBR_DesertCedar",
    "cedar_wall_shelf": "MI_PBR_DesertCedar",
    "walnut_coffer_beam": "MI_PBR_WalnutPolished",
    "walnut_baseboard": "MI_PBR_WalnutPolished",
    "wainscot_walnut": "MI_PBR_WalnutPolished",
    "walnut_wall_shelf": "MI_PBR_SCInt_TableWarm",
    "oak_wall_shelf": "MI_PBR_OakPlank",
    "oak_baseboard": "MI_PBR_OakPlank",
    "baseboard_wood": "MI_PBR_WarmWood",
    "steel_wall_shelf": "MI_PBR_ForgedGunmetal",
    "wainscot_steel": "MI_PBR_ForgedGunmetal",
    "conduit_pipe_steel": "MI_PBR_ForgedGunmetal",
    "adobe_plinth_trim": "MI_FrontierAdobe_Arid_Derelict",
    "wainscot_adobe_plaster": "MI_FrontierAdobe_Arid_Frontier",
    "wainscot_slate": "MI_PBR_SCInt_WallSlate",
    "steel_kickplate": "MI_PBR_DarkSlateMetal",
    "slate_art_frame": "MI_PBR_DarkSlateMetal",
    # Columns & piers
    "plastered_adobe_pier": "MI_PBR_AdobePlaster",
    "travertine_column": "MI_PBR_LimestoneClad",
    "plaster_pilaster": "MI_PBR_WarmPlaster",
    "painted_steel_ibeam": "MI_PBR_PaintedSteel",
    # Ducts & pipes
    "rusted_steel_duct": "MI_PBR_CorrugatedRust",
    "galvanized_duct": "MI_PBR_GalvanizedDuct",
    "conduit_pipe_copper": "MI_PBR_CopperBrass",
    "brass_art_frame": "MI_PBR_CopperBrass",
    "clutter_brass_tray": "MI_PBR_CopperBrass",
    # Rugs & inlays
    "terracotta_kilim_rug": "MI_PBR_KilimRug",
    "wall_tapestry_kilim": "MI_PBR_KilimRug",
    "emerald_gold_rug": "MI_PBR_EmeraldGoldRug",
    "woven_wool_rug": "MI_PBR_WovenWoolRug",
    "grime_corridor_mat": "MI_PBR_AsphaltPad",
    "hazard_stripe_lane": "MI_PBR_HazardYellow",
    "tile_runner_inlay": "MI_PBR_SCInt_FloorDeckMatte",
    # Emissive luminaires & signage
    "hanging_brass_lantern_2400k": "MI_Emissive_WarmLantern",
    "pendant_brass_warm": "MI_Emissive_WarmWindow",
    "pendant_clinic_white": "MI_Emissive_ClinicWhite4800K",
    "warm_linear_cove": "MI_Emissive_WarmWindow",
    "industrial_highbay_led": "MI_Emissive_ClinicWhite4800K",
    "pendant_cage_amber": "MI_Emissive_Amber",
    "sodium_highbay_2600k": "MI_Emissive_Sodium2600K",
    "sodium_cage_tube": "MI_Emissive_Sodium2600K",
    "amber_2600k_task_pool": "MI_Emissive_Amber",
    "wall_neon_sign_amber": "MI_Emissive_Amber",
    "fluorescent_5200k_tube": "MI_Emissive_Fluorescent5200K",
    "clutter_datapad_screen": "MI_Emissive_Cyan",
    "wall_neon_sign_magenta": "MI_Emissive_Magenta",
    "wall_monitor_cyan": "MI_Emissive_Cyan",
    "wall_monitor_amber": "MI_Emissive_Amber",
    # Artwork & clutter
    "art_canvas_crimson": "MI_PBR_VelvetCrimson",
    "art_canvas_teal": "MI_PBR_AccentTeal",
    "art_canvas_ochre": "MI_PBR_IndustrialAmber",
    "wall_poster_civic": "MI_PBR_AccentTeal",
    "wall_poster_grunge": "MI_PBR_IndustrialAmber",
    "clutter_ceramic_mug": "MI_PBR_GlazedCeramicWhite",
    "clutter_bottle_amber": "MI_PBR_IndustrialAmber",
    "clutter_bottle_green": "MI_PBR_OliveArmor",
    "clutter_spice_bowl": "MI_PBR_TerracottaPot",
    "clutter_med_kit": "MI_PBR_SCInt_WallMatteLight",
    "clutter_toolbox_red": "MI_PBR_AccentRed",
}

_SPEC_CACHE: dict[str, Any] | None = None
_WEATHER_CACHE: dict[str, Any] | None = None
_MANIFEST_CACHE: dict[str, Any] | None = None
_CATALOG_CACHE: dict[str, "ResolvedMaterialRecipe"] | None = None


def _pascal(snake: str) -> str:
    return "".join(part.capitalize() for part in snake.split("_") if part)


def _rgba4(vals: list[float] | tuple[float, ...]) -> tuple[float, float, float, float]:
    return (
        float(vals[0]),
        float(vals[1]),
        float(vals[2]),
        float(vals[3] if len(vals) > 3 else 1.0),
    )


def compute_ue_albedo_cal_scale(albedo_cal: float, metallic: float) -> float:
    """Exact mirror of UE `TIERED_MASTER_HLSL` line 318:
    `calScale = lerp(max(AlbedoCalibration, 0.10), lerp(max(AlbedoCalibration, 0.10), 0.92, 0.55), step(0.45, baseMetal))`."""
    c = max(float(albedo_cal), 0.10)
    if float(metallic) >= 0.45:
        return c + (0.92 - c) * 0.55
    return c


@dataclass(frozen=True)
class ResolvedMaterialRecipe:
    """Single canonical material definition shared 1:1 between UE 5.8 and Blender Cycles."""

    name: str
    kind: str  # "pbr" | "emissive" | "glass"
    section: str  # "base_pbr" | "forged_gunmetal" | "culture_override" | "culture_climate_wealth" | "specialized_pbr" | "sc_ship_interior_pbr" | "semantic_interior_pbr" | "emissive" | "glass"
    source_texture_set: str
    tint: tuple[float, float, float, float]
    albedo_cal: float = 0.76
    physical_size_m: float = 2.0
    normal_str: float = 0.28
    effective_normal_str: float = 0.182
    rmin: float = 0.35
    rmax: float = 0.92
    rbias: float = 0.0
    roughness_target: float = 0.60
    metallic: float = 0.0
    wealth: float = 0.65
    wear: float = 0.20
    dust: float = 0.0
    moss: float = 0.0
    emission_color: tuple[float, float, float, float] | None = None
    emission_strength: float = 0.0
    base_color_scale: float = 1.0
    opacity: float = 1.0
    ior: float = 1.48
    procedural_col_texture: str = ""
    texture_paths: dict[str, str] = field(default_factory=dict)
    is_normal_dx: bool = False
    default_weathering: dict[str, float] = field(default_factory=dict)

    @property
    def ue_cal_scale(self) -> float:
        return compute_ue_albedo_cal_scale(self.albedo_cal, self.metallic)

    @property
    def effective_linear_rgb(self) -> tuple[float, float, float]:
        s = self.ue_cal_scale if self.kind == "pbr" else self.base_color_scale
        return (self.tint[0] * s, self.tint[1] * s, self.tint[2] * s)


# ===========================================================================
# 1. Pure-Python Canonical Loaders & Catalog Builder
# ===========================================================================
def load_material_spec(path: Path = MATERIAL_SPEC_PATH, *, force_reload: bool = False) -> dict[str, Any]:
    global _SPEC_CACHE
    if _SPEC_CACHE is None or force_reload or path != MATERIAL_SPEC_PATH:
        if not path.is_file():
            raise FileNotFoundError(f"Missing canonical material spec: {path}")
        data = json.loads(path.read_text(encoding="utf-8"))
        if path == MATERIAL_SPEC_PATH:
            _SPEC_CACHE = data
        return data
    return _SPEC_CACHE


def load_weathering_profiles(path: Path = WEATHERING_PROFILES_PATH, *, force_reload: bool = False) -> dict[str, Any]:
    global _WEATHER_CACHE
    if _WEATHER_CACHE is None or force_reload or path != WEATHERING_PROFILES_PATH:
        data = uwp.load_weathering_profiles(path)
        if path == WEATHERING_PROFILES_PATH:
            _WEATHER_CACHE = data
        return data
    return _WEATHER_CACHE


def load_pbr_manifest(path: Path = PBR_MANIFEST_PATH, *, force_reload: bool = False) -> dict[str, Any]:
    global _MANIFEST_CACHE
    if _MANIFEST_CACHE is None or force_reload or path != PBR_MANIFEST_PATH:
        if not path.is_file():
            return {"materials": {}, "decals": {}}
        data = json.loads(path.read_text(encoding="utf-8"))
        if path == PBR_MANIFEST_PATH:
            _MANIFEST_CACHE = data
        return data
    return _MANIFEST_CACHE


def get_shader_calibration(spec: dict[str, Any] | None = None) -> dict[str, Any]:
    doc = spec if spec is not None else load_material_spec()
    return dict(doc["shader_calibration"])


def resolve_texture_set_paths(source_id: str, manifest: dict[str, Any] | None = None) -> tuple[dict[str, str], bool]:
    """Resolves absolute on-disk texture paths for a canonical PBR texture set ID.

    Returns `(paths_dict, is_normal_dx)`:
      - `aerospace_panel` / `brushed_titanium` (when `ship_hull_composite_*.png` exists):
        matches `tiered_materials.py` lines 1169-1194 & 1949 (DirectX normal map!).
      - Standard Poly Haven 2K scanned sets under `SourceAssets/pbr_library/<id>/`:
        OpenGL normal map (`nor_gl.jpg`, native to Blender!).
    """
    man = manifest if manifest is not None else load_pbr_manifest()

    if source_id in ("aerospace_panel", "brushed_titanium"):
        hull_col = SHIP_TEX_DIR / "ship_hull_composite_col.png"
        hull_nor = SHIP_TEX_DIR / "ship_hull_composite_nor.png"
        hull_orm = SHIP_TEX_DIR / "ship_hull_composite_orm.png"
        if hull_col.is_file() and hull_nor.is_file() and hull_orm.is_file():
            return (
                {
                    "col": str(hull_col),
                    "nor": str(hull_nor),
                    "orm": str(hull_orm),
                },
                True,
            )

    entry = man.get("materials", {}).get(source_id)
    if entry is None and source_id == "aerospace_panel":
        entry = man.get("materials", {}).get("brushed_titanium")
    if entry is None:
        return {}, False

    out: dict[str, str] = {}
    for k, rel in entry.get("maps", {}).items():
        fp = PBR_LIB_DIR / rel
        if fp.is_file():
            if k == "nor_gl":
                out["nor"] = str(fp)
            else:
                out[k] = str(fp)
    return out, False


# ---------------------------------------------------------------------------
# Procedural Rug PNG Generators (Byte-for-Byte Formula Match with tiered_materials.py)
# ---------------------------------------------------------------------------
def ensure_procedural_rug_png(proc_key: str, *, out_dir: Path = PROC_TEX_CACHE_DIR, size: int = 512) -> Path | None:
    """Delegates directly to `Tools/unreal/tiered_materials.py` so Blender and UE 5.8 ALWAYS
    sample byte-for-byte identical procedural woven rug PNGs (true single source of truth!)."""
    import tiered_materials as _tm  # noqa: E402

    if proc_key == "kilim_rug":
        dst = out_dir / f"T_PBR_KilimRug_Col_{size}.png"
        if not dst.is_file():
            _tm.generate_kilim_rug_png(dst, size=size)
        return dst

    if proc_key == "emerald_gold_rug":
        dst = out_dir / f"T_PBR_EmeraldGoldRug_Col_{size}.png"
        if not dst.is_file():
            _tm.generate_emerald_gold_rug_png(dst, size=size)
        return dst

    return None


def build_material_catalog(
    *,
    spec: dict[str, Any] | None = None,
    weather_doc: dict[str, Any] | None = None,
    manifest: dict[str, Any] | None = None,
    force_reload: bool = False,
) -> dict[str, ResolvedMaterialRecipe]:
    """Builds the complete canonical material catalog matching `Tools/unreal/tiered_materials.py` 1:1."""
    global _CATALOG_CACHE
    use_cache = (spec is None and weather_doc is None and manifest is None)
    if use_cache and _CATALOG_CACHE is not None and not force_reload:
        return _CATALOG_CACHE

    spec_doc = spec if spec is not None else load_material_spec(force_reload=force_reload)
    w_doc = weather_doc if weather_doc is not None else load_weathering_profiles(force_reload=force_reload)
    man = manifest if manifest is not None else load_pbr_manifest(force_reload=force_reload)

    sc = spec_doc["shader_calibration"]
    nor_scale = float(sc.get("normal_scale_triplanar", 0.65))
    catalog: dict[str, ResolvedMaterialRecipe] = {}

    def _register(recipe: ResolvedMaterialRecipe, *aliases: str) -> None:
        catalog[recipe.name] = recipe
        catalog[recipe.name.lower()] = recipe
        for al in aliases:
            if al:
                catalog[al] = recipe
                catalog[al.lower()] = recipe

    # 1. Base PBR Calibration (16 canonical sets)
    for mid, m in spec_doc["base_pbr_calibration"].items():
        tex_paths, is_dx = resolve_texture_set_paths(mid, man)
        rmin = float(m["rmin"])
        rmax = float(m["rmax"])
        rbias = float(m.get("rbias", 0.0))
        r_tgt = max(rmin, min(rmax, 0.5 * (rmin + rmax) + rbias))
        nstr = float(m["normal_str"])
        mi_name = f"MI_PBR_{_pascal(mid)}"
        rec = ResolvedMaterialRecipe(
            name=mi_name,
            kind="pbr",
            section="base_pbr",
            source_texture_set=mid,
            tint=_rgba4(m["tint"]),
            albedo_cal=float(m["albedo_cal"]),
            physical_size_m=min(float(m["physical_size_m"]), 2.0),
            normal_str=nstr,
            effective_normal_str=round(nstr * nor_scale, 4),
            rmin=rmin,
            rmax=rmax,
            rbias=rbias,
            roughness_target=round(r_tgt, 4),
            metallic=float(m["metallic"]),
            wealth=float(m.get("wealth", 0.64)),
            wear=float(m.get("wear", 0.24)),
            texture_paths=tex_paths,
            is_normal_dx=is_dx,
        )
        _register(rec, mid)

    # 2. Forged Gunmetal
    fg = spec_doc["forged_gunmetal"]
    fg_src = str(fg["source_base_id"])
    tex_paths, is_dx = resolve_texture_set_paths(fg_src, man)
    if not tex_paths:
        tex_paths, is_dx = resolve_texture_set_paths(str(fg.get("fallback_source_id", "brushed_titanium")), man)
    fg_nstr = float(fg["normal_strength"])
    fg_rec = ResolvedMaterialRecipe(
        name=str(fg["mi_name"]),
        kind="pbr",
        section="forged_gunmetal",
        source_texture_set=fg_src,
        tint=_rgba4(fg["tint"]),
        albedo_cal=float(fg["albedo_cal"]),
        physical_size_m=float(fg["physical_size_m"]),
        normal_str=fg_nstr,
        effective_normal_str=round(fg_nstr * nor_scale, 4),
        rmin=float(fg["rough_min"]),
        rmax=float(fg["rough_max"]),
        rbias=float(fg["rough_bias"]),
        roughness_target=float(fg.get("roughness_target", 0.40)),
        metallic=float(fg["metallic_override"]),
        wealth=float(fg.get("wealth", 0.78)),
        wear=float(fg.get("wear", 0.18)),
        texture_paths=tex_paths,
        is_normal_dx=is_dx,
    )
    _register(fg_rec, str(fg.get("alias_id", "forged_gunmetal")))

    # 3. Culture Overrides + all 72 Culture x Climate x Wealth MIs
    for cname, cdata in spec_doc["culture_overrides"].items():
        csrc = str(cdata["source"])
        tex_paths, is_dx = resolve_texture_set_paths(csrc, man)
        nstr = float(cdata["NormalStrength"])
        rmin = float(cdata["RoughMin"])
        rmax = float(cdata["RoughMax"])
        rbias = float(cdata.get("RoughBias", 0.0))
        r_tgt = max(rmin, min(rmax, 0.5 * (rmin + rmax) + rbias))
        c_rec = ResolvedMaterialRecipe(
            name=f"MI_{cname}",
            kind="pbr",
            section="culture_override",
            source_texture_set=csrc,
            tint=_rgba4(cdata["tint"]),
            albedo_cal=float(cdata["AlbedoCalibration"]),
            physical_size_m=float(cdata["PhysicalSizeM"]),
            normal_str=nstr,
            effective_normal_str=round(nstr * nor_scale, 4),
            rmin=rmin,
            rmax=rmax,
            rbias=rbias,
            roughness_target=round(r_tgt, 4),
            metallic=float(cdata["MetallicOverride"]),
            texture_paths=tex_paths,
            is_normal_dx=is_dx,
        )
        _register(c_rec, cname)

        for clim_name, clim_cfg in CLIMATE_PRESETS.items():
            for wealth_name, w_cfg in WEALTH_PRESETS.items():
                mi_ccw = f"MI_{cname}_{clim_name}_{wealth_name}"
                w_scalars, _w_vecs = uwp.compute_culture_climate_wealth_scalars(cname, clim_name, wealth_name, w_doc)
                ccw_rec = ResolvedMaterialRecipe(
                    name=mi_ccw,
                    kind="pbr",
                    section="culture_climate_wealth",
                    source_texture_set=csrc,
                    tint=_rgba4(cdata["tint"]),
                    albedo_cal=float(cdata["AlbedoCalibration"]),
                    physical_size_m=float(cdata["PhysicalSizeM"]),
                    normal_str=nstr,
                    effective_normal_str=round(nstr * nor_scale, 4),
                    rmin=rmin,
                    rmax=rmax,
                    rbias=rbias,
                    roughness_target=round(r_tgt, 4),
                    metallic=float(cdata["MetallicOverride"]),
                    wealth=float(w_cfg["Wealth"]),
                    wear=float(w_cfg["Wear"]),
                    dust=float(clim_cfg["DustAmount"]),
                    moss=float(clim_cfg["MossAmount"]),
                    texture_paths=tex_paths,
                    is_normal_dx=is_dx,
                    default_weathering={k: float(v) for k, v in w_scalars.items()},
                )
                _register(ccw_rec)

    # 4. Specialized PBR, SC Ship Interior PBR, Semantic Interior PBR
    for sec_name in ("specialized_pbr", "sc_ship_interior_pbr", "semantic_interior_pbr"):
        for r in spec_doc[sec_name]:
            rsrc = str(r["source"])
            tex_paths, is_dx = resolve_texture_set_paths(rsrc, man)
            if not tex_paths and r.get("fallback_source"):
                tex_paths, is_dx = resolve_texture_set_paths(str(r["fallback_source"]), man)
            nstr = float(r["normal_str"])
            rmin = float(r["rmin"])
            rmax = float(r["rmax"])
            rbias = float(r.get("rbias", 0.0))
            r_tgt = float(r.get("roughness_target", max(rmin, min(rmax, 0.5 * (rmin + rmax) + rbias))))
            rec = ResolvedMaterialRecipe(
                name=str(r["name"]),
                kind="pbr",
                section=sec_name,
                source_texture_set=rsrc,
                tint=_rgba4(r["tint"]),
                albedo_cal=float(r["albedo_cal"]),
                physical_size_m=float(r["physical_size_m"]),
                normal_str=nstr,
                effective_normal_str=round(nstr * nor_scale, 4),
                rmin=rmin,
                rmax=rmax,
                rbias=rbias,
                roughness_target=round(r_tgt, 4),
                metallic=float(r["metallic"]),
                wealth=float(r.get("wealth", 0.72)),
                wear=float(r.get("wear", 0.14)),
                dust=float(r.get("dust", 0.0)),
                moss=float(r.get("moss", 0.0)),
                procedural_col_texture=str(r.get("procedural_col_texture", "")),
                texture_paths=tex_paths,
                is_normal_dx=is_dx,
            )
            _register(rec)

    # 5. Emissive Instances
    for e in spec_doc["emissive_instances"]:
        col = _rgba4(e["color"])
        rec = ResolvedMaterialRecipe(
            name=str(e["name"]),
            kind="emissive",
            section="emissive",
            source_texture_set="",
            tint=col,
            albedo_cal=1.0,
            physical_size_m=1.0,
            normal_str=0.0,
            effective_normal_str=0.0,
            rmin=float(e["roughness"]),
            rmax=float(e["roughness"]),
            roughness_target=float(e["roughness"]),
            metallic=float(e["metallic"]),
            emission_color=col,
            emission_strength=float(e["strength"]),
            base_color_scale=float(e.get("base_color_scale", 1.0)),
        )
        _register(rec)

    # 6. Glass & Water Instances
    for g in spec_doc["glass_instances"]:
        tint = _rgba4(g["tint"])
        rec = ResolvedMaterialRecipe(
            name=str(g["name"]),
            kind="glass",
            section="glass",
            source_texture_set="",
            tint=tint,
            albedo_cal=1.0,
            physical_size_m=1.0,
            normal_str=0.0,
            effective_normal_str=0.0,
            rmin=float(g["roughness"]),
            rmax=float(g["roughness"]),
            roughness_target=float(g["roughness"]),
            metallic=0.12,
            opacity=float(g["opacity"]),
            ior=float(g["ior"]),
        )
        _register(rec)

    if use_cache:
        _CATALOG_CACHE = catalog
    return catalog


def get_material_recipe(name_or_alias: str, *, catalog: dict[str, ResolvedMaterialRecipe] | None = None) -> ResolvedMaterialRecipe:
    cat = catalog if catalog is not None else build_material_catalog()
    key = name_or_alias.strip()
    if key in cat:
        return cat[key]
    if key.lower() in cat:
        return cat[key.lower()]
    # Strip Unreal package path prefix if passed `/Game/Materials/PBR/Instances/MI_Foo.MI_Foo`
    if "/" in key:
        tail = key.rsplit("/", 1)[-1].split(".", 1)[0]
        if tail in cat:
            return cat[tail]
        if tail.lower() in cat:
            return cat[tail.lower()]
    raise KeyError(f"Unknown material_spec entry: {name_or_alias!r}")


# ===========================================================================
# 2. Canonical UE 5.8 Token / Palette / Slot Mappers (Pure Python)
# ===========================================================================
def resolve_spec_name_for_floor_token(token: str) -> str:
    key = (token or "").strip().lower()
    if key in FLOOR_TOKEN_TO_SPEC_MI:
        return FLOOR_TOKEN_TO_SPEC_MI[key]
    if "sandstone" in key or "flag" in key:
        return "MI_PBR_KharisSandstoneFlag"
    if "marble" in key or "travertine" in key:
        return "MI_PBR_TravertineMarble"
    if "walnut" in key:
        return "MI_PBR_WalnutPolished"
    if "oak" in key or "wood" in key:
        return "MI_PBR_OakPlank"
    if "carpet" in key or "rug" in key:
        return "MI_PBR_OfficeCarpet"
    if "grate" in key or "steel" in key:
        return "MI_PBR_RustyGrate"
    if "concrete" in key or "grime" in key:
        return "MI_PBR_SealedConcrete"
    return "MI_PBR_TerrazzoTile"


def resolve_spec_name_for_detail_token(token: str, *, pbr_theme: str = "market", kind: str = "") -> str:
    key = (token or "").strip().lower()
    knd = (kind or "").strip().lower()
    if key in DETAIL_TOKEN_TO_SPEC_MI:
        return DETAIL_TOKEN_TO_SPEC_MI[key]
    if key == "clerestory_window":
        return "MI_PBR_DesertCedar" if pbr_theme == "kharis" else "MI_Emissive_WarmWindow"
    if any(t in key or t in knd for t in ("neon", "lantern", "pendant", "cove", "tube", "strip_light", "sconce", "highbay")):
        if "magenta" in key:
            return "MI_Emissive_Magenta"
        if "cyan" in key:
            return "MI_Emissive_Cyan"
        if "fluor" in key:
            return "MI_Emissive_Fluorescent5200K"
        if "clinic" in key:
            return "MI_Emissive_ClinicWhite4800K"
        if "sodium" in key:
            return "MI_Emissive_Sodium2600K"
        if "amber" in key or "lantern" in key:
            return "MI_Emissive_WarmLantern" if pbr_theme == "kharis" else "MI_Emissive_Amber"
        return "MI_Emissive_WarmWindow"
    if any(t in key for t in ("kilim", "tapestry")):
        return "MI_PBR_KilimRug"
    if "emerald" in key and "rug" in key:
        return "MI_PBR_EmeraldGoldRug"
    if "rug" in key or "carpet" in key:
        return "MI_PBR_WovenWoolRug"
    if any(t in key for t in ("cedar",)):
        return "MI_PBR_DesertCedar"
    if any(t in key for t in ("walnut",)):
        return "MI_PBR_WalnutPolished"
    if any(t in key for t in ("oak", "wood", "timber")):
        return "MI_PBR_OakPlank"
    if any(t in key for t in ("brass", "copper")):
        return "MI_PBR_CopperBrass"
    if any(t in key for t in ("rust", "shanty")):
        return "MI_PBR_CorrugatedRust"
    if any(t in key for t in ("steel", "metal", "pipe", "duct", "conduit")):
        return "MI_PBR_ForgedGunmetal"
    if any(t in key for t in ("adobe", "sandstone")):
        return "MI_PBR_AdobePlaster"
    if pbr_theme == "kharis":
        return "MI_PBR_AdobePlaster"
    if pbr_theme == "underworld":
        return "MI_BrutalistConcrete_Temperate_Derelict"
    return "MI_PBR_LimestoneClad"


def resolve_room_palette_spec_names(
    pbr_theme: str,
    palette: str,
    is_subterranean: bool,
) -> dict[str, str | None]:
    """Exact 1:1 mirror of `SpaceSite.cpp::SpawnStreamedBuildingInterior` lines 5290-5347."""
    pal = (palette or "").lower()
    is_kharis_poor = pbr_theme == "kharis" and any(t in pal for t in ("slum", "rust", "poor"))
    is_industrial = "industrial" in pal or "foundry" in pal

    if pbr_theme == "kharis":
        return {
            "wall": "MI_FrontierAdobe_Arid_Frontier" if (is_kharis_poor or is_subterranean) else "MI_PBR_AdobePlaster",
            "ceil": "MI_FrontierAdobe_Arid_Derelict",
            "frame": "MI_PBR_DesertCedar",
            "door": "MI_PBR_WeatheredWood",
            "glass": None,
            "glow": "MI_Emissive_WarmLantern",
            "ext_wall": "MI_FrontierAdobe_Arid_Frontier",
            "wainscot": "MI_FrontierAdobe_Arid_Derelict",
            "floor": "MI_PBR_KharisDampFlagstone" if is_subterranean else "MI_PBR_KharisSandstoneFlag",
        }
    if pbr_theme == "luxury":
        return {
            "wall": "MI_PBR_LimestoneClad",
            "ceil": "MI_PBR_WarmPlaster",
            "frame": "MI_PBR_CopperBrass",
            "door": "MI_PBR_WalnutPolished",
            "glass": "MI_Glass_Architectural",
            "glow": "MI_Emissive_WarmWindow",
            "ext_wall": "MI_PBR_LimestoneClad",
            "wainscot": "MI_PBR_WalnutPolished",
            "floor": "MI_PBR_TravertineMarble",
        }
    if pbr_theme == "underworld":
        return {
            "wall": "MI_BrutalistConcrete_Temperate_Derelict",
            "ceil": "MI_PBR_SCInt_WallSlate",
            "frame": "MI_PBR_ForgedGunmetal",
            "door": "MI_PBR_DarkSlateMetal",
            "glass": None if is_subterranean else "MI_PBR_Glass_Tinted",
            "glow": "MI_Emissive_Amber" if is_industrial else "MI_Emissive_Cyan",
            "ext_wall": "MI_IndustrialSteel_Temperate_Derelict" if is_industrial else "MI_BrutalistConcrete_Temperate_Derelict",
            "wainscot": "MI_IndustrialSteel_Temperate_Derelict" if is_industrial else "MI_PBR_CorrugatedRust",
            "floor": "MI_PBR_StainedConcrete",
        }
    return {
        "wall": "MI_PBR_InteriorPlaster",
        "ceil": "MI_PBR_WarmPlaster",
        "frame": "MI_PBR_DarkSlateMetal",
        "door": "MI_PBR_OakPlank",
        "glass": None if is_subterranean else "MI_Glass_Architectural",
        "glow": "MI_Emissive_WarmWindow",
        "ext_wall": "MI_PBR_LimestoneClad",
        "wainscot": "MI_PBR_SCInt_WallSlate",
        "floor": "MI_PBR_TerrazzoTile",
    }


def resolve_spec_name_for_street_part(pid: str, palette_name: str, mood: str) -> str:
    """Maps any `mats=0` street/exterior part + site palette to the exact canonical UE `MI_*` name."""
    pl = (pid or "").lower()
    pal = (palette_name or "").lower()
    is_desert = mood == "desert_golden" or pl.startswith(("fs_", "sh2_", "sh3_", "jv_")) or "kharis" in pal or "mos_karran" in pal

    # Emissive fixtures
    if any(t in pl for t in ("neon_blade", "flicker_noodle_sign", "holo_art_pedestal", "holo_banner", "holo_directory")):
        if "noodle" in pl:
            return "MI_Emissive_Amber"
        h = int(hashlib.md5(pl.encode("utf-8")).hexdigest()[:6], 16)
        return ("MI_Emissive_Cyan", "MI_Emissive_Amber", "MI_Emissive_Magenta", "MI_Emissive_BioTeal")[h % 4]
    if any(t in pl for t in ("cage_floodlight", "street_lantern", "lantern_post", "streetlamp", "sconce")):
        return "MI_Emissive_WarmLantern" if is_desert else "MI_Emissive_WarmWindow"
    if any(t in pl for t in ("planter_tree", "palm_planter", "foliage", "olive", "flowerbed")):
        return "MI_PBR_FoliageGreen"
    if any(t in pl for t in ("marble_fountain", "banner_pylon", "travertine")):
        return "MI_PBR_LimestoneClad"
    if any(t in pl for t in ("asphalt", "road", "street_segment", "boulevard", "alley_floor", "pad_surface")):
        return "MI_PBR_AsphaltPad"

    if is_desert:
        if any(t in pl for t in ("awning", "canopy", "stall", "cloth", "tarp", "tent", "sack", "burlap")):
            return "MI_PBR_CanvasTarp"
        if any(t in pl for t in ("corrugated", "pipe", "cistern", "tank", "fuel", "generator", "vaporator", "dish", "scrap", "drum", "barrel", "rib", "crane", "silo", "workbench")):
            return "MI_ShantyMetal_Arid_Derelict"
        if any(t in pl for t in ("plaza", "floor", "track", "boardwalk", "stair", "pad", "skirt", "blast_wall")):
            return "MI_PBR_WarmSandstone"
        if "rust" in pal or "salvage" in pal:
            return "MI_ShantyMetal_Arid_Derelict"
        if "slum" in pal or "shanty" in pal:
            return "MI_FrontierAdobe_Arid_Derelict"
        return "MI_FrontierAdobe_Arid_Frontier"

    # Temperate / Meridian
    if any(t in pl for t in ("pipe", "manifold", "condenser", "fire_escape", "scrubber", "chimney", "festoon", "cable", "vent_grate", "roll_shutter", "magrail", "cradle", "mast")):
        return "MI_PBR_ForgedGunmetal"
    if any(t in pl for t in ("dumpster", "vending", "kiosk", "breaker", "generator", "noodle_bar", "cargo", "fuel_cart", "bollard", "canopy", "awning")):
        return "MI_IndustrialSteel_Temperate_Frontier"
    if "limestone" in pal or "civic_plaza" in pal:
        return "MI_PBR_LimestoneClad"
    if "slate_tower" in pal or "alpine" in pal:
        return "MI_CivicTitanium_Temperate_Pristine"
    if "citadel" in pal or "military" in pal:
        return "MI_MilitaryArmor_Temperate_Frontier"
    if "industrial" in pal or "harbor" in pal or "foundry" in pl or "garage" in pl:
        return "MI_IndustrialSteel_Temperate_Derelict"
    if "shanty" in pal or "tenement" in pl or "diner" in pl:
        return "MI_BrutalistConcrete_Temperate_Derelict"
    if "oldtown" in pal:
        return "MI_PBR_WarmSandstone"
    return "MI_BrutalistConcrete_Temperate_Frontier"


def resolve_spec_name_for_slot_name(slot_name: str, *, pbr_theme: str = "market") -> str | None:
    """Maps a GLB material slot name (e.g. `ARCH_wood_walnut`, `MKF_fabric_crimson`, `MI_PBR_*`)
    to its canonical `material_spec.json` entry so Cycles parity rendering and hero ORM baking
    match UE 5.8's material assignment 1:1."""
    if not slot_name:
        return None
    raw = slot_name.strip()
    cat = build_material_catalog()
    if raw in cat:
        return cat[raw].name
    if raw.lower() in cat:
        return cat[raw.lower()].name

    sl = raw.lower()
    # Emissives first
    if any(t in sl for t in ("emi_", "_emi", "emissive", "neon", "glow", "holo", "led", "bulb", "beacon", "marquee")):
        if "magenta" in sl or "pink" in sl:
            return "MI_Emissive_Magenta"
        if "cyan" in sl or "blue" in sl or "screen" in sl or "display" in sl or "monitor" in sl:
            return "MI_Emissive_Cyan"
        if "red" in sl or "alert" in sl:
            return "MI_Emissive_RedAlert"
        if "green" in sl or "bio" in sl or "teal" in sl:
            return "MI_Emissive_BioTeal"
        if "fluor" in sl or "clinic" in sl or "white" in sl:
            return "MI_Emissive_Fluorescent5200K"
        if "lantern" in sl:
            return "MI_Emissive_WarmLantern"
        if "amber" in sl or "sodium" in sl or "orange" in sl:
            return "MI_Emissive_Amber"
        return "MI_Emissive_WarmWindow"
    # Glass & Water
    if "water" in sl or "basin_liquid" in sl or "pool" in sl:
        return "MI_PBR_WaterBasin"
    if any(t in sl for t in ("glass", "glaze", "window_pane", "pane", "crystal", "visor")):
        if "clear" in sl:
            return "MI_Glass_Clear"
        if "tinted" in sl or "frosted" in sl:
            return "MI_PBR_Glass_Tinted"
        return "MI_Glass_Architectural"
    # Rugs, fabrics, leathers
    if "kilim" in sl:
        return "MI_PBR_KilimRug"
    if "emerald" in sl and "rug" in sl:
        return "MI_PBR_EmeraldGoldRug"
    if "carpet" in sl:
        return "MI_PBR_OfficeCarpet"
    if "rug" in sl:
        return "MI_PBR_WovenWoolRug"
    if "velvet" in sl:
        if "emerald" in sl or "green" in sl:
            return "MI_PBR_VelvetEmerald"
        if "navy" in sl or "blue" in sl:
            return "MI_PBR_VelvetNavy"
        return "MI_PBR_VelvetCrimson"
    if "burlap" in sl or "sack" in sl:
        return "MI_PBR_BurlapSack"
    if "linen" in sl or "sheet" in sl or "pillow" in sl or "bedding" in sl:
        return "MI_PBR_LinenCream"
    if "vinyl" in sl or "booth" in sl:
        return "MI_PBR_BoothVinylCrimson"
    if "leather" in sl or "cushion" in sl or "upholster" in sl:
        if "espresso" in sl or "dark" in sl:
            return "MI_PBR_LeatherEspresso"
        if "charcoal" in sl or "black" in sl:
            return "MI_PBR_LeatherCharcoal"
        if "tan" in sl or "worn" in sl:
            return "MI_PBR_LeatherWornTan"
        return "MI_PBR_LeatherCognac"
    if any(t in sl for t in ("tarp", "canvas", "cloth", "fabric", "awning", "curtain")):
        return "MI_PBR_CanvasTarp"
    # Woods
    if "walnut" in sl:
        return "MI_PBR_WalnutPolished"
    if "cedar" in sl:
        return "MI_PBR_DesertCedar"
    if "teak" in sl:
        return "MI_PBR_TeakMarine"
    if "charred" in sl:
        return "MI_PBR_CharredTimber"
    if "oak" in sl:
        return "MI_PBR_OakPlank"
    if any(t in sl for t in ("wood", "timber", "plank")):
        return "MI_PBR_DesertCedar" if pbr_theme == "kharis" else "MI_PBR_WarmWood"
    # Ceramics / Stone / Masonry
    if "terracotta" in sl or "amphora" in sl or "pottery" in sl:
        return "MI_PBR_TerracottaPot"
    if "ceramic" in sl or "porcelain" in sl:
        return "MI_PBR_GlazedCeramicWhite"
    if "marble" in sl or "travertine" in sl:
        return "MI_PBR_TravertineMarble"
    if "terrazzo" in sl:
        return "MI_PBR_TerrazzoTile"
    if "sandstone" in sl or "adobe" in sl:
        return "MI_PBR_AdobePlaster"
    if "plaster" in sl or "stucco" in sl:
        return "MI_PBR_WarmPlaster"
    if "limestone" in sl:
        return "MI_PBR_LimestoneClad"
    if "asphalt" in sl or "tarmac" in sl or "road" in sl:
        return "MI_PBR_AsphaltPad"
    if "concrete" in sl:
        return "MI_PBR_StainedConcrete" if pbr_theme == "underworld" else "MI_PBR_ConcreteBrutalist"
    # Metals
    if "chrome" in sl or "mirror" in sl:
        return "MI_PBR_ChromePolished"
    if "bronze" in sl:
        return "MI_PBR_AnodizedBronze"
    if "brass" in sl or "copper" in sl or "gold" in sl:
        return "MI_PBR_CopperBrass"
    if "rust" in sl or "corrugated" in sl:
        return "MI_PBR_CorrugatedRust"
    if "iron" in sl or "cast" in sl:
        return "MI_PBR_CastIronDark"
    if "duct" in sl or "galvan" in sl:
        return "MI_PBR_GalvanizedDuct"
    if "titanium" in sl or "brushed" in sl or "stainless" in sl:
        return "MI_PBR_BrushedSteel"
    if "gunmetal" in sl or "dark_metal" in sl or "frame" in sl:
        return "MI_PBR_ForgedGunmetal"
    if "slate" in sl:
        return "MI_PBR_DarkSlateMetal"
    if "hazard" in sl or "yellow" in sl:
        return "MI_PBR_HazardYellow"
    if "amber" in sl or "orange" in sl:
        return "MI_PBR_IndustrialAmber"
    if "teal" in sl:
        return "MI_PBR_AccentTeal"
    if "red" in sl or "crimson" in sl:
        return "MI_PBR_AccentRed"
    if "foliage" in sl or "leaf" in sl or "plant" in sl or "olive" in sl:
        return "MI_PBR_FoliageGreen"
    if "steel" in sl or "metal" in sl or "panel" in sl:
        return "MI_PBR_PaintedSteel"
    return None


# ===========================================================================
# 3. Cycles Shader Builders (1:1 UE Material Spec + Shader Calibration)
# ===========================================================================
def _load_image_cached(filepath: str, colorspace: str = "sRGB"):
    if bpy is None:
        raise RuntimeError("Blender (`bpy`) required to load images.")
    key = os.path.abspath(filepath)
    for img in bpy.data.images:
        if os.path.abspath(bpy.path.abspath(img.filepath)) == key:
            try:
                img.colorspace_settings.name = colorspace
            except Exception:
                pass
            return img
    img = bpy.data.images.load(key, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def get_or_create_spec_weathering_node_group(name: str = "SG_SpecParityWeathering"):
    """Builds the canonical Cycles weathering node group driven directly by `material_spec.json`'s
    `shader_calibration` (`puddle_mirror_roughness=0.016`, `puddle_wet_enable_slope=2.5`,
    `puddle_thresh_dry=0.76`, `puddle_thresh_wet=0.44`, `puddle_halo_albedo_darken=0.58`,
    `puddle_normal_flatten=0.98`) + 82% rooftop weathering suppression matching UE `TIERED_MASTER_HLSL`."""
    if bpy is None:
        raise RuntimeError("Cycles node group builder requires Blender (`bpy`).")

    existing = bpy.data.node_groups.get(name)
    if existing is not None:
        return existing

    sc = get_shader_calibration()
    puddle_mirror_r = float(sc.get("puddle_mirror_roughness", 0.016))
    puddle_slope = float(sc.get("puddle_wet_enable_slope", 2.5))
    puddle_halo_darken = float(sc.get("puddle_halo_albedo_darken", 0.58))
    puddle_normal_flat = float(sc.get("puddle_normal_flatten", 0.98))
    puddle_thresh_dry = float(sc.get("puddle_thresh_dry", 0.76))
    puddle_thresh_wet = float(sc.get("puddle_thresh_wet", 0.44))

    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")

    def _sock(sname: str, in_out: str, stype: str, default=None, lo=None, hi=None):
        s = ng.interface.new_socket(name=sname, in_out=in_out, socket_type=stype)
        if default is not None and hasattr(s, "default_value"):
            s.default_value = default
        if lo is not None and hasattr(s, "min_value"):
            s.min_value = lo
        if hi is not None and hasattr(s, "max_value"):
            s.max_value = hi
        return s

    def _math(op: str, clamp: bool = False):
        n = ng.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        return n

    def _mix_rgba(blend_type: str = "MIX"):
        n = ng.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = blend_type
        n.clamp_factor = True
        return n

    def _mix_float():
        n = ng.nodes.new("ShaderNodeMix")
        n.data_type = "FLOAT"
        n.clamp_factor = True
        return n

    _sock("Base Color", "INPUT", "NodeSocketColor", (0.5, 0.5, 0.5, 1.0))
    _sock("Roughness", "INPUT", "NodeSocketFloat", 0.65, 0.0, 1.0)
    _sock("Metallic", "INPUT", "NodeSocketFloat", 0.0, 0.0, 1.0)
    _sock("Normal", "INPUT", "NodeSocketVector")
    _sock("DirtGrime", "INPUT", "NodeSocketFloat", 0.0, 0.0, 1.0)
    _sock("SandblastWear", "INPUT", "NodeSocketFloat", 0.0, 0.0, 1.0)
    _sock("OilRustStreaks", "INPUT", "NodeSocketFloat", 0.0, 0.0, 1.0)
    _sock("WetPuddleSheen", "INPUT", "NodeSocketFloat", 0.0, 0.0, 1.0)
    _sock("FloorScuffDust", "INPUT", "NodeSocketFloat", 0.0, 0.0, 1.0)
    _sock("GroundZ", "INPUT", "NodeSocketFloat", 0.0)
    _sock("GrimeColor", "INPUT", "NodeSocketColor", (0.028, 0.027, 0.026, 1.0))
    _sock("DustColor", "INPUT", "NodeSocketColor", (0.64, 0.45, 0.27, 1.0))
    _sock("RustColor", "INPUT", "NodeSocketColor", (0.18, 0.058, 0.020, 1.0))
    _sock("SubstrateColor", "INPUT", "NodeSocketColor", (0.10, 0.105, 0.112, 1.0))

    _sock("Base Color", "OUTPUT", "NodeSocketColor")
    _sock("Roughness", "OUTPUT", "NodeSocketFloat")
    _sock("Metallic", "OUTPUT", "NodeSocketFloat")
    _sock("Normal", "OUTPUT", "NodeSocketVector")
    _sock("Coat Weight", "OUTPUT", "NodeSocketFloat")

    gin = ng.nodes.new("NodeGroupInput")
    gout = ng.nodes.new("NodeGroupOutput")
    geom = ng.nodes.new("ShaderNodeNewGeometry")
    oinfo = ng.nodes.new("ShaderNodeObjectInfo")

    # Per-object seeded world coordinate
    rx = _math("MULTIPLY")
    rx.inputs[1].default_value = 17.3
    ry = _math("MULTIPLY")
    ry.inputs[1].default_value = 9.7
    rz = _math("MULTIPLY")
    rz.inputs[1].default_value = 5.1
    ng.links.new(oinfo.outputs["Random"], rx.inputs[0])
    ng.links.new(oinfo.outputs["Random"], ry.inputs[0])
    ng.links.new(oinfo.outputs["Random"], rz.inputs[0])
    rvec = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(rx.outputs["Value"], rvec.inputs["X"])
    ng.links.new(ry.outputs["Value"], rvec.inputs["Y"])
    ng.links.new(rz.outputs["Value"], rvec.inputs["Z"])
    pseed = ng.nodes.new("ShaderNodeVectorMath")
    pseed.operation = "ADD"
    ng.links.new(geom.outputs["Position"], pseed.inputs[0])
    ng.links.new(rvec.outputs["Vector"], pseed.inputs[1])

    sep_p = ng.nodes.new("ShaderNodeSeparateXYZ")
    ng.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
    sep_n = ng.nodes.new("ShaderNodeSeparateXYZ")
    ng.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    # Height above ground, vertical wall mask, upward top face mask, upper rooftop 82% suppression
    gh_sub = _math("SUBTRACT")
    ng.links.new(sep_p.outputs["Z"], gh_sub.inputs[0])
    ng.links.new(gin.outputs["GroundZ"], gh_sub.inputs[1])
    gh = _math("MAXIMUM")
    gh.inputs[1].default_value = 0.0
    ng.links.new(gh_sub.outputs["Value"], gh.inputs[0])

    abs_nz = _math("ABSOLUTE")
    ng.links.new(sep_n.outputs["Z"], abs_nz.inputs[0])
    vert_wall = ng.nodes.new("ShaderNodeMapRange")
    vert_wall.clamp = True
    vert_wall.inputs["From Min"].default_value = 0.45
    vert_wall.inputs["From Max"].default_value = 0.78
    vert_wall.inputs["To Min"].default_value = 1.0
    vert_wall.inputs["To Max"].default_value = 0.0
    ng.links.new(abs_nz.outputs["Value"], vert_wall.inputs["Value"])

    top_strict = ng.nodes.new("ShaderNodeMapRange")
    top_strict.clamp = True
    top_strict.inputs["From Min"].default_value = 0.78
    top_strict.inputs["From Max"].default_value = 0.90
    top_strict.inputs["To Min"].default_value = 0.0
    top_strict.inputs["To Max"].default_value = 1.0
    ng.links.new(sep_n.outputs["Z"], top_strict.inputs["Value"])

    roof_h = ng.nodes.new("ShaderNodeMapRange")
    roof_h.clamp = True
    roof_h.inputs["From Min"].default_value = 2.6
    roof_h.inputs["From Max"].default_value = 3.4
    roof_h.inputs["To Min"].default_value = 0.0
    roof_h.inputs["To Max"].default_value = 1.0
    ng.links.new(gh.outputs["Value"], roof_h.inputs["Value"])

    upper_roof = _math("MULTIPLY", clamp=True)
    ng.links.new(top_strict.outputs["Result"], upper_roof.inputs[0])
    ng.links.new(roof_h.outputs["Result"], upper_roof.inputs[1])

    non_roof = _math("MULTIPLY_ADD", clamp=True)
    non_roof.inputs[1].default_value = -0.82
    non_roof.inputs[2].default_value = 1.0
    ng.links.new(upper_roof.outputs["Value"], non_roof.inputs[0])

    # Procedural noise fields matching UE TIERED_MASTER_HLSL frequencies
    n_drift = ng.nodes.new("ShaderNodeTexNoise")
    n_drift.inputs["Scale"].default_value = 0.65
    n_drift.inputs["Detail"].default_value = 6.0
    n_drift.inputs["Roughness"].default_value = 0.62
    ng.links.new(pseed.outputs["Vector"], n_drift.inputs["Vector"])

    st_sc = ng.nodes.new("ShaderNodeVectorMath")
    st_sc.operation = "MULTIPLY"
    st_sc.inputs[1].default_value = (2.15, 2.15, 0.15)
    ng.links.new(pseed.outputs["Vector"], st_sc.inputs[0])
    n_streak = ng.nodes.new("ShaderNodeTexNoise")
    n_streak.inputs["Scale"].default_value = 1.0
    n_streak.inputs["Detail"].default_value = 6.0
    ng.links.new(st_sc.outputs["Vector"], n_streak.inputs["Vector"])

    n_erode = ng.nodes.new("ShaderNodeTexNoise")
    n_erode.inputs["Scale"].default_value = 1.25
    n_erode.inputs["Detail"].default_value = 8.0
    n_erode.inputs["Roughness"].default_value = 0.72
    ng.links.new(pseed.outputs["Vector"], n_erode.inputs["Vector"])

    pud_sc = ng.nodes.new("ShaderNodeVectorMath")
    pud_sc.operation = "MULTIPLY"
    pud_sc.inputs[1].default_value = (0.22, 0.22, 0.04)
    ng.links.new(pseed.outputs["Vector"], pud_sc.inputs[0])
    n_puddle = ng.nodes.new("ShaderNodeTexNoise")
    n_puddle.inputs["Scale"].default_value = 1.0
    n_puddle.inputs["Detail"].default_value = 4.0
    n_puddle.inputs["Roughness"].default_value = 0.52
    ng.links.new(pud_sc.outputs["Vector"], n_puddle.inputs["Vector"])

    # 1. DirtGrime (baseboard splash Z=0..1.48m + ambient patina, suppressed on upper roofs)
    splash_h = ng.nodes.new("ShaderNodeMapRange")
    splash_h.clamp = True
    splash_h.inputs["From Min"].default_value = 0.04
    splash_h.inputs["From Max"].default_value = 1.48
    splash_h.inputs["To Min"].default_value = 1.0
    splash_h.inputs["To Max"].default_value = 0.0
    ng.links.new(gh.outputs["Value"], splash_h.inputs["Value"])

    splash_v = _math("MULTIPLY", clamp=True)
    ng.links.new(splash_h.outputs["Result"], splash_v.inputs[0])
    ng.links.new(vert_wall.outputs["Result"], splash_v.inputs[1])

    amb_g = _math("MULTIPLY", clamp=True)
    ng.links.new(n_drift.outputs["Fac"], amb_g.inputs[0])
    amb_g.inputs[1].default_value = 0.36
    amb_nr = _math("MULTIPLY", clamp=True)
    ng.links.new(amb_g.outputs["Value"], amb_nr.inputs[0])
    ng.links.new(non_roof.outputs["Value"], amb_nr.inputs[1])

    dirt_sum = _math("ADD", clamp=True)
    ng.links.new(splash_v.outputs["Value"], dirt_sum.inputs[0])
    ng.links.new(amb_nr.outputs["Value"], dirt_sum.inputs[1])
    dirt_m1 = _math("MULTIPLY", clamp=True)
    ng.links.new(dirt_sum.outputs["Value"], dirt_m1.inputs[0])
    ng.links.new(gin.outputs["DirtGrime"], dirt_m1.inputs[1])
    dirt_blend = _math("MULTIPLY", clamp=True)
    ng.links.new(dirt_m1.outputs["Value"], dirt_blend.inputs[0])
    dirt_blend.inputs[1].default_value = 0.50

    col_1 = _mix_rgba("MIX")
    ng.links.new(dirt_blend.outputs["Value"], col_1.inputs["Factor"])
    ng.links.new(gin.outputs["Base Color"], col_1.inputs["A"])
    ng.links.new(gin.outputs["GrimeColor"], col_1.inputs["B"])

    rgh_1 = _mix_float()
    ng.links.new(dirt_blend.outputs["Value"], rgh_1.inputs["Factor"])
    ng.links.new(gin.outputs["Roughness"], rgh_1.inputs["A"])
    rgh_1.inputs["B"].default_value = 0.92

    # 2. OilRustStreaks (vertical walls, non-roof)
    st_r = ng.nodes.new("ShaderNodeMapRange")
    st_r.clamp = True
    st_r.inputs["From Min"].default_value = 0.48
    st_r.inputs["From Max"].default_value = 0.72
    st_r.inputs["To Min"].default_value = 0.0
    st_r.inputs["To Max"].default_value = 0.50
    ng.links.new(n_streak.outputs["Fac"], st_r.inputs["Value"])
    st_v = _math("MULTIPLY", clamp=True)
    ng.links.new(st_r.outputs["Result"], st_v.inputs[0])
    ng.links.new(vert_wall.outputs["Result"], st_v.inputs[1])
    st_nr = _math("MULTIPLY", clamp=True)
    ng.links.new(st_v.outputs["Value"], st_nr.inputs[0])
    ng.links.new(non_roof.outputs["Value"], st_nr.inputs[1])
    streak_mask = _math("MULTIPLY", clamp=True)
    ng.links.new(st_nr.outputs["Value"], streak_mask.inputs[0])
    ng.links.new(gin.outputs["OilRustStreaks"], streak_mask.inputs[1])

    col_2 = _mix_rgba("MIX")
    ng.links.new(streak_mask.outputs["Value"], col_2.inputs["Factor"])
    ng.links.new(col_1.outputs["Result"], col_2.inputs["A"])
    ng.links.new(gin.outputs["RustColor"], col_2.inputs["B"])

    rgh_2 = _mix_float()
    ng.links.new(streak_mask.outputs["Value"], rgh_2.inputs["Factor"])
    ng.links.new(rgh_1.outputs["Result"], rgh_2.inputs["A"])
    rgh_2.inputs["B"].default_value = 0.86

    # 3. SandblastWear (substrate reveal + wall-base sand drift)
    sb_r = ng.nodes.new("ShaderNodeMapRange")
    sb_r.clamp = True
    sb_r.inputs["From Min"].default_value = 0.46
    sb_r.inputs["From Max"].default_value = 0.70
    sb_r.inputs["To Min"].default_value = 0.0
    sb_r.inputs["To Max"].default_value = 0.46
    ng.links.new(n_erode.outputs["Fac"], sb_r.inputs["Value"])
    sb_nr = _math("MULTIPLY", clamp=True)
    ng.links.new(sb_r.outputs["Result"], sb_nr.inputs[0])
    ng.links.new(non_roof.outputs["Value"], sb_nr.inputs[1])
    sb_mask = _math("MULTIPLY", clamp=True)
    ng.links.new(sb_nr.outputs["Value"], sb_mask.inputs[0])
    ng.links.new(gin.outputs["SandblastWear"], sb_mask.inputs[1])

    col_3 = _mix_rgba("MIX")
    ng.links.new(sb_mask.outputs["Value"], col_3.inputs["Factor"])
    ng.links.new(col_2.outputs["Result"], col_3.inputs["A"])
    ng.links.new(gin.outputs["SubstrateColor"], col_3.inputs["B"])

    rgh_3 = _mix_float()
    ng.links.new(sb_mask.outputs["Value"], rgh_3.inputs["Factor"])
    ng.links.new(rgh_2.outputs["Result"], rgh_3.inputs["A"])
    rgh_3.inputs["B"].default_value = 0.94

    # 4. FloorScuffDust (horizontal non-roof surfaces)
    sc_r = ng.nodes.new("ShaderNodeMapRange")
    sc_r.clamp = True
    sc_r.inputs["From Min"].default_value = 0.36
    sc_r.inputs["From Max"].default_value = 0.68
    sc_r.inputs["To Min"].default_value = 0.0
    sc_r.inputs["To Max"].default_value = 0.45
    ng.links.new(n_drift.outputs["Fac"], sc_r.inputs["Value"])
    sc_top = _math("MULTIPLY", clamp=True)
    ng.links.new(sc_r.outputs["Result"], sc_top.inputs[0])
    ng.links.new(top_strict.outputs["Result"], sc_top.inputs[1])
    sc_nr = _math("MULTIPLY", clamp=True)
    ng.links.new(sc_top.outputs["Value"], sc_nr.inputs[0])
    ng.links.new(non_roof.outputs["Value"], sc_nr.inputs[1])
    scuff_mask = _math("MULTIPLY", clamp=True)
    ng.links.new(sc_nr.outputs["Value"], scuff_mask.inputs[0])
    ng.links.new(gin.outputs["FloorScuffDust"], scuff_mask.inputs[1])

    scuff_tint = _mix_rgba("MIX")
    ng.links.new(gin.outputs["SandblastWear"], scuff_tint.inputs["Factor"])
    ng.links.new(gin.outputs["GrimeColor"], scuff_tint.inputs["A"])
    ng.links.new(gin.outputs["DustColor"], scuff_tint.inputs["B"])

    col_4 = _mix_rgba("MIX")
    ng.links.new(scuff_mask.outputs["Value"], col_4.inputs["Factor"])
    ng.links.new(col_3.outputs["Result"], col_4.inputs["A"])
    ng.links.new(scuff_tint.outputs["Result"], col_4.inputs["B"])

    rgh_4 = _mix_float()
    ng.links.new(scuff_mask.outputs["Value"], rgh_4.inputs["Factor"])
    ng.links.new(rgh_3.outputs["Result"], rgh_4.inputs["A"])
    rgh_4.inputs["B"].default_value = 0.90

    # 5. Pure Shader-Level Wet Puddles (1:1 material_spec.json shader_calibration!)
    wet_enable = _math("MULTIPLY", clamp=True)
    ng.links.new(gin.outputs["WetPuddleSheen"], wet_enable.inputs[0])
    wet_enable.inputs[1].default_value = puddle_slope

    # Dynamic puddle threshold lerp(puddle_thresh_dry=0.76, puddle_thresh_wet=0.44, WetPuddleSheen)
    p_thresh = _mix_float()
    ng.links.new(gin.outputs["WetPuddleSheen"], p_thresh.inputs["Factor"])
    p_thresh.inputs["A"].default_value = puddle_thresh_dry
    p_thresh.inputs["B"].default_value = puddle_thresh_wet

    halo_min = _math("SUBTRACT")
    ng.links.new(p_thresh.outputs["Result"], halo_min.inputs[0])
    halo_min.inputs[1].default_value = 0.14
    halo_max = _math("ADD")
    ng.links.new(p_thresh.outputs["Result"], halo_max.inputs[0])
    halo_max.inputs[1].default_value = 0.02
    core_max = _math("ADD")
    ng.links.new(p_thresh.outputs["Result"], core_max.inputs[0])
    core_max.inputs[1].default_value = 0.06

    halo_r = ng.nodes.new("ShaderNodeMapRange")
    halo_r.clamp = True
    ng.links.new(n_puddle.outputs["Fac"], halo_r.inputs["Value"])
    ng.links.new(halo_min.outputs["Value"], halo_r.inputs["From Min"])
    ng.links.new(halo_max.outputs["Value"], halo_r.inputs["From Max"])

    core_r = ng.nodes.new("ShaderNodeMapRange")
    core_r.clamp = True
    ng.links.new(n_puddle.outputs["Fac"], core_r.inputs["Value"])
    ng.links.new(p_thresh.outputs["Result"], core_r.inputs["From Min"])
    ng.links.new(core_max.outputs["Value"], core_r.inputs["From Max"])

    halo_t = _math("MULTIPLY", clamp=True)
    ng.links.new(halo_r.outputs["Result"], halo_t.inputs[0])
    ng.links.new(top_strict.outputs["Result"], halo_t.inputs[1])
    puddle_halo = _math("MULTIPLY", clamp=True)
    ng.links.new(halo_t.outputs["Value"], puddle_halo.inputs[0])
    ng.links.new(wet_enable.outputs["Value"], puddle_halo.inputs[1])

    core_t = _math("MULTIPLY", clamp=True)
    ng.links.new(core_r.outputs["Result"], core_t.inputs[0])
    ng.links.new(top_strict.outputs["Result"], core_t.inputs[1])
    puddle_core = _math("MULTIPLY", clamp=True)
    ng.links.new(core_t.outputs["Value"], puddle_core.inputs[0])
    ng.links.new(wet_enable.outputs["Value"], puddle_core.inputs[1])

    halo_dark = _mix_rgba("MULTIPLY")
    ng.links.new(puddle_halo.outputs["Value"], halo_dark.inputs["Factor"])
    ng.links.new(col_4.outputs["Result"], halo_dark.inputs["A"])
    halo_dark.inputs["B"].default_value = (puddle_halo_darken, puddle_halo_darken, puddle_halo_darken, 1.0)

    core_dark = _mix_rgba("MULTIPLY")
    ng.links.new(puddle_core.outputs["Value"], core_dark.inputs["Factor"])
    ng.links.new(halo_dark.outputs["Result"], core_dark.inputs["A"])
    core_dark.inputs["B"].default_value = (0.72, 0.72, 0.72, 1.0)

    rgh_halo = _mix_float()
    ng.links.new(puddle_halo.outputs["Value"], rgh_halo.inputs["Factor"])
    ng.links.new(rgh_4.outputs["Result"], rgh_halo.inputs["A"])
    rgh_halo.inputs["B"].default_value = 0.28

    rgh_core = _mix_float()
    ng.links.new(puddle_core.outputs["Value"], rgh_core.inputs["Factor"])
    ng.links.new(rgh_halo.outputs["Result"], rgh_core.inputs["A"])
    rgh_core.inputs["B"].default_value = puddle_mirror_r  # Exact 0.016 from material_spec.json!

    # Metallic damp under grime/sandblast/streaks
    cov1 = _math("ADD", clamp=True)
    ng.links.new(dirt_blend.outputs["Value"], cov1.inputs[0])
    ng.links.new(sb_mask.outputs["Value"], cov1.inputs[1])
    cov2 = _math("ADD", clamp=True)
    ng.links.new(cov1.outputs["Value"], cov2.inputs[0])
    ng.links.new(streak_mask.outputs["Value"], cov2.inputs[1])
    met_out = _mix_float()
    ng.links.new(cov2.outputs["Value"], met_out.inputs["Factor"])
    ng.links.new(gin.outputs["Metallic"], met_out.inputs["A"])
    met_out.inputs["B"].default_value = 0.04

    # Normal flattening inside standing mirror puddles (`puddle_normal_flatten = 0.98`)
    nrm_fac = _math("MULTIPLY", clamp=True)
    ng.links.new(puddle_core.outputs["Value"], nrm_fac.inputs[0])
    nrm_fac.inputs[1].default_value = puddle_normal_flat
    nrm_flat = ng.nodes.new("ShaderNodeMix")
    nrm_flat.data_type = "VECTOR"
    nrm_flat.clamp_factor = True
    ng.links.new(nrm_fac.outputs["Value"], nrm_flat.inputs["Factor"])
    ng.links.new(gin.outputs["Normal"], nrm_flat.inputs["A"])
    ng.links.new(geom.outputs["Normal"], nrm_flat.inputs["B"])

    ng.links.new(core_dark.outputs["Result"], gout.inputs["Base Color"])
    ng.links.new(rgh_core.outputs["Result"], gout.inputs["Roughness"])
    ng.links.new(met_out.outputs["Result"], gout.inputs["Metallic"])
    ng.links.new(nrm_flat.outputs["Result"], gout.inputs["Normal"])
    ng.links.new(puddle_core.outputs["Value"], gout.inputs["Coat Weight"])
    return ng


def _splice_spec_weathering(
    mat,
    weathering_profile: dict[str, Any],
    *,
    ground_z: float = 0.0,
) -> bool:
    if bpy is None or not mat or not mat.use_nodes or not mat.node_tree:
        return False
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return False

    ng = get_or_create_spec_weathering_node_group()
    w_node = next(
        (n for n in nt.nodes if n.type == "GROUP" and n.node_tree and n.node_tree.name == ng.name),
        None,
    )
    if w_node is None:
        w_node = nt.nodes.new("ShaderNodeGroup")
        w_node.node_tree = ng
        w_node.name = ng.name
        w_node.location = (bsdf.location.x - 240, bsdf.location.y)

        for sock_name in ("Base Color", "Roughness", "Metallic", "Normal"):
            inp = bsdf.inputs.get(sock_name)
            w_inp = w_node.inputs.get(sock_name)
            w_out = w_node.outputs.get(sock_name)
            if inp is None or w_inp is None or w_out is None:
                continue
            if inp.is_linked:
                src_sock = inp.links[0].from_socket
                nt.links.remove(inp.links[0])
                nt.links.new(src_sock, w_inp)
            elif sock_name != "Normal":
                w_inp.default_value = inp.default_value
            nt.links.new(w_out, inp)

        coat_inp = bsdf.inputs.get("Coat Weight")
        if coat_inp is not None and not coat_inp.is_linked:
            nt.links.new(w_node.outputs["Coat Weight"], coat_inp)

    for k in ("DirtGrime", "SandblastWear", "OilRustStreaks", "WetPuddleSheen", "FloorScuffDust"):
        if k in w_node.inputs:
            w_node.inputs[k].default_value = float(weathering_profile.get(k, 0.0))
    if "GroundZ" in w_node.inputs:
        w_node.inputs["GroundZ"].default_value = float(ground_z)

    for sock, key, fallback in (
        ("GrimeColor", "grime_tint", (0.028, 0.027, 0.026)),
        ("DustColor", "dust_tint", (0.64, 0.45, 0.27)),
        ("RustColor", "rust_tint", (0.18, 0.058, 0.020)),
        ("SubstrateColor", "substrate_tint", (0.10, 0.105, 0.112)),
    ):
        if sock in w_node.inputs:
            rgb = weathering_profile.get(key, fallback)
            w_node.inputs[sock].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    return True


def populate_cycles_material_from_recipe(
    mat,
    recipe: ResolvedMaterialRecipe,
    *,
    weathering_profile: dict[str, Any] | None = None,
    ground_z: float = 0.0,
    use_uv_coords: bool = False,
) -> Any:
    """Rebuilds `mat`'s Cycles Principled BSDF node tree to match `recipe` from `material_spec.json` 1:1."""
    if bpy is None:
        raise RuntimeError("Cycles shader population requires Blender (`bpy`).")

    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # --- Emissive ---
    if recipe.kind == "emissive":
        ec = recipe.emission_color or recipe.tint
        sc_b = recipe.base_color_scale
        bsdf.inputs["Base Color"].default_value = (ec[0] * sc_b, ec[1] * sc_b, ec[2] * sc_b, 1.0)
        bsdf.inputs["Metallic"].default_value = recipe.metallic
        bsdf.inputs["Roughness"].default_value = recipe.roughness_target
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = ec
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = recipe.emission_strength
        mat["sg_spec_mi"] = recipe.name
        return mat

    # --- Translucent Glass / Water ---
    if recipe.kind == "glass":
        bsdf.inputs["Base Color"].default_value = recipe.tint
        bsdf.inputs["Metallic"].default_value = recipe.metallic
        bsdf.inputs["Roughness"].default_value = recipe.roughness_target
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = recipe.ior
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = recipe.opacity
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = max(0.0, 1.0 - recipe.opacity)
        mat["sg_spec_mi"] = recipe.name
        return mat

    # --- Standard Scanned PBR (Poly Haven 2K or Aerospace Panel 2K) ---
    cal_scale = recipe.ue_cal_scale
    tint_cal = (
        recipe.tint[0] * cal_scale,
        recipe.tint[1] * cal_scale,
        recipe.tint[2] * cal_scale,
        1.0,
    )
    bsdf.inputs["Base Color"].default_value = tint_cal
    bsdf.inputs["Metallic"].default_value = max(0.0, recipe.metallic)
    bsdf.inputs["Roughness"].default_value = recipe.roughness_target

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1040, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-840, 0)
    tile = 1.0 / max(recipe.physical_size_m, 0.05)
    mp.inputs["Scale"].default_value = (tile, tile, tile if not use_uv_coords else 1.0)
    nt.links.new(tc.outputs["UV" if use_uv_coords else "Object"], mp.inputs["Vector"])

    def _make_tex(path_str: str, colorspace: str, y_loc: int):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.location = (-560, y_loc)
        node.image = _load_image_cached(path_str, colorspace)
        if not use_uv_coords:
            node.projection = "BOX"
            node.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], node.inputs["Vector"])
        return node

    tpaths = recipe.texture_paths
    col_path = tpaths.get("col")
    if recipe.procedural_col_texture:
        rug_png = ensure_procedural_rug_png(recipe.procedural_col_texture)
        if rug_png is not None and rug_png.is_file():
            col_path = str(rug_png)

    # Color + AO + Calibrated Tint (matching UE: colTex * PrimaryTint * lerp(1, aoTex, 0.45) * calScale)
    col_socket = None
    if col_path and os.path.isfile(col_path):
        n_col = _make_tex(col_path, "sRGB", 320)
        mix_t = nt.nodes.new("ShaderNodeMix")
        mix_t.data_type = "RGBA"
        mix_t.blend_type = "MULTIPLY"
        mix_t.location = (-240, 320)
        mix_t.inputs["Factor"].default_value = 1.0
        mix_t.inputs["B"].default_value = tint_cal
        nt.links.new(n_col.outputs["Color"], mix_t.inputs["A"])
        col_socket = mix_t.outputs["Result"]

    # AO / Roughness / Metallic (either separate Poly Haven maps OR packed ORM for aerospace_panel)
    ao_socket = None
    rough_socket = None
    metal_socket = None
    if "orm" in tpaths and os.path.isfile(tpaths["orm"]):
        n_orm = _make_tex(tpaths["orm"], "Non-Color", 20)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-280, 20)
        nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])
        ao_socket = sep.outputs["Red"]
        rough_socket = sep.outputs["Green"]
        metal_socket = sep.outputs["Blue"]
    else:
        if "ao" in tpaths and os.path.isfile(tpaths["ao"]):
            ao_socket = _make_tex(tpaths["ao"], "Non-Color", 80).outputs["Color"]
        if "rough" in tpaths and os.path.isfile(tpaths["rough"]):
            rough_socket = _make_tex(tpaths["rough"], "Non-Color", -120).outputs["Color"]
        if "metal" in tpaths and os.path.isfile(tpaths["metal"]):
            metal_socket = _make_tex(tpaths["metal"], "Non-Color", -320).outputs["Color"]

    if col_socket is not None and ao_socket is not None:
        ao_mix = nt.nodes.new("ShaderNodeMix")
        ao_mix.data_type = "RGBA"
        ao_mix.blend_type = "MULTIPLY"
        ao_mix.location = (-40, 320)
        ao_mix.inputs["Factor"].default_value = 0.45
        nt.links.new(col_socket, ao_mix.inputs["A"])
        nt.links.new(ao_socket, ao_mix.inputs["B"])
        nt.links.new(ao_mix.outputs["Result"], bsdf.inputs["Base Color"])
    elif col_socket is not None:
        nt.links.new(col_socket, bsdf.inputs["Base Color"])

    if rough_socket is not None:
        # Exact UE roughness math: clamp(roughTex + RoughBias + (0.5 - Wealth) * 0.14, RoughMin, RoughMax)
        r_add = nt.nodes.new("ShaderNodeMath")
        r_add.operation = "ADD"
        r_add.location = (-180, -120)
        r_add.inputs[1].default_value = recipe.rbias + (0.5 - recipe.wealth) * 0.14
        nt.links.new(rough_socket, r_add.inputs[0])

        r_clamp = nt.nodes.new("ShaderNodeClamp")
        r_clamp.location = (0, -120)
        r_clamp.inputs["Min"].default_value = recipe.rmin
        r_clamp.inputs["Max"].default_value = recipe.rmax
        nt.links.new(r_add.outputs["Value"], r_clamp.inputs["Value"])
        nt.links.new(r_clamp.outputs["Result"], bsdf.inputs["Roughness"])

    if recipe.metallic < 0.0 and metal_socket is not None:
        nt.links.new(metal_socket, bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = max(0.0, min(1.0, recipe.metallic))

    # Normal map (with DX green flip ONLY when source normal is DirectX e.g. aerospace_panel)
    if "nor" in tpaths and os.path.isfile(tpaths["nor"]):
        n_nor = _make_tex(tpaths["nor"], "Non-Color", -520)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (20, -520)
        nmap.inputs["Strength"].default_value = recipe.effective_normal_str
        if recipe.is_normal_dx:
            sep_n = nt.nodes.new("ShaderNodeSeparateColor")
            sep_n.location = (-320, -520)
            nt.links.new(n_nor.outputs["Color"], sep_n.inputs["Color"])
            inv_g = nt.nodes.new("ShaderNodeMath")
            inv_g.operation = "SUBTRACT"
            inv_g.location = (-180, -560)
            inv_g.inputs[0].default_value = 1.0
            nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
            comb_n = nt.nodes.new("ShaderNodeCombineColor")
            comb_n.location = (-60, -520)
            nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
            nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
            nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
            nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
        else:
            nt.links.new(n_nor.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if weathering_profile is not None:
        _splice_spec_weathering(mat, weathering_profile, ground_z=ground_z)

    mat["sg_spec_mi"] = recipe.name
    return mat


def build_cycles_material(
    spec_name_or_alias: str,
    *,
    mat_name: str | None = None,
    weathering_profile: dict[str, Any] | None = None,
    ground_z: float = 0.0,
    use_uv_coords: bool = False,
) -> Any:
    """Creates or returns a cached Cycles Principled BSDF material built directly from `material_spec.json`."""
    if bpy is None:
        raise RuntimeError("build_cycles_material requires Blender (`bpy`).")
    recipe = get_material_recipe(spec_name_or_alias)
    w_tag = ""
    if weathering_profile is not None:
        w_tag = f"_w{int(round(float(weathering_profile.get('DirtGrime', 0.0)) * 100)):02d}_{int(round(float(weathering_profile.get('WetPuddleSheen', 0.0)) * 100)):02d}"
    final_name = mat_name or f"SGSpec_{recipe.name}{w_tag}"
    existing = bpy.data.materials.get(final_name)
    if existing is not None and existing.get("sg_spec_mi") == recipe.name:
        return existing
    mat = existing if existing is not None else bpy.data.materials.new(final_name)
    return populate_cycles_material_from_recipe(
        mat,
        recipe,
        weathering_profile=weathering_profile,
        ground_z=ground_z,
        use_uv_coords=use_uv_coords,
    )


def build_cycles_material_for_street_part(
    pid: str,
    palette_name: str,
    mood: str,
    *,
    weathering_profile: dict[str, Any] | None = None,
    ground_z: float = 0.0,
) -> Any:
    spec_mi = resolve_spec_name_for_street_part(pid, palette_name, mood)
    return build_cycles_material(
        spec_mi,
        weathering_profile=weathering_profile,
        ground_z=ground_z,
    )


def build_room_palette_mats_from_spec(
    pbr_theme: str,
    palette: str,
    is_subterranean: bool,
    *,
    weathering_profile: dict[str, Any] | None = None,
    ground_z: float = 0.0,
) -> dict[str, Any]:
    """Builds the full room material dict (`wall`, `ceil`, `frame`, `door`, `glass`, `glow`,
    `ext_wall`, `wainscot`, `floor`) strictly from `Content/Data/material_spec.json`."""
    spec_map = resolve_room_palette_spec_names(pbr_theme, palette, is_subterranean)
    out: dict[str, Any] = {}
    for role, mi_name in spec_map.items():
        if mi_name is None:
            out[role] = None
        else:
            apply_w = weathering_profile if role not in ("glass", "glow") else None
            out[role] = build_cycles_material(
                mi_name,
                weathering_profile=apply_w,
                ground_z=ground_z,
            )
    return out


def upgrade_scene_materials_from_spec(
    weathering_profile: dict[str, Any],
    *,
    pbr_theme: str = "market",
    mood: str = "meridian_dusk",
    shot_id: str = "",
    ground_z: float = 0.0,
) -> dict[str, int]:
    """Parity-mode material pass: maps every untextured glTF slot in `bpy.data.materials`
    to its exact canonical `material_spec.json` Principled BSDF (with Poly Haven 2K textures!)
    and splices `SG_SpecParityWeathering` with `puddle_mirror_roughness=0.016`.
    Leaves already-baked glTF image-textured PBR materials intact (only splicing weathering)."""
    if bpy is None:
        return {"upgraded_spec": 0, "weathered": 0, "skipped_emissive_glass": 0}

    upgraded = 0
    weathered = 0
    skipped = 0

    for mat in list(bpy.data.materials):
        if mat is None or not mat.use_nodes or not mat.node_tree:
            continue
        if mat.get("sg_spec_mi"):
            rec = get_material_recipe(str(mat["sg_spec_mi"]))
            if rec.kind in ("emissive", "glass"):
                skipped += 1
            elif _splice_spec_weathering(mat, weathering_profile, ground_z=ground_z):
                weathered += 1
            continue

        nt = mat.node_tree
        has_img_tex = any(n.type == "TEX_IMAGE" and getattr(n, "image", None) is not None for n in nt.nodes)
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue

        spec_mi = resolve_spec_name_for_slot_name(mat.name, pbr_theme=pbr_theme)
        if not has_img_tex and spec_mi is not None:
            rec = get_material_recipe(spec_mi)
            apply_w = weathering_profile if rec.kind == "pbr" else None
            populate_cycles_material_from_recipe(mat, rec, weathering_profile=apply_w, ground_z=ground_z)
            upgraded += 1
            if rec.kind == "pbr":
                weathered += 1
            else:
                skipped += 1
            continue

        # Already has real baked image textures (e.g. glTF 2.0 BaseColor + ORM + Normal) -> keep textures, apply weathering if opaque non-emissive
        em_inp = bsdf.inputs.get("Emission Strength")
        is_em = bool(em_inp and not em_inp.is_linked and float(em_inp.default_value) > 0.05)
        alpha_inp = bsdf.inputs.get("Alpha")
        is_trans = bool(alpha_inp and not alpha_inp.is_linked and float(alpha_inp.default_value) < 0.95)
        if is_em or is_trans:
            skipped += 1
            continue

        if _splice_spec_weathering(mat, weathering_profile, ground_z=ground_z):
            weathered += 1

    return {
        "upgraded_spec": upgraded,
        "upgraded_flat": upgraded,
        "weathered": weathered,
        "skipped_emissive_glass": skipped,
    }


def summarize_spec_parity() -> dict[str, Any]:
    """Pure-Python diagnostic summary of the loaded single-source material spec."""
    spec = load_material_spec()
    wdoc = load_weathering_profiles()
    cat = build_material_catalog(spec=spec, weather_doc=wdoc)
    unique_names = sorted({r.name for r in cat.values()})
    by_section: dict[str, int] = {}
    with_textures = 0
    for nm in unique_names:
        r = cat[nm]
        by_section[r.section] = by_section.get(r.section, 0) + 1
        if r.kind == "pbr" and r.texture_paths:
            with_textures += 1
    return {
        "schema": spec["schema"],
        "weathering_schema": wdoc["schema"],
        "puddle_mirror_roughness": float(spec["shader_calibration"]["puddle_mirror_roughness"]),
        "normal_scale_triplanar": float(spec["shader_calibration"]["normal_scale_triplanar"]),
        "total_unique_materials": len(unique_names),
        "pbr_with_resolved_textures": with_textures,
        "by_section": by_section,
    }


if __name__ == "__main__":
    print(json.dumps(summarize_spec_parity(), indent=2))
