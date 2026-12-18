#!/usr/bin/env python3
"""UE 5.8 Blender-Parity Material & Texture Calibrator (Single-Source `material_spec.json`).

Fast, idempotent Unreal Editor Python script that synchronizes ALL SpaceGame PBR,
semantic interior, rug/textile, metal, wood, stone, culture, emissive, and glass
Material Instances directly from `Content/Data/material_spec.json` (the exact same
canonical table consumed by `Tools/unreal/tiered_materials.py`):

  1. Guarantees 100% parameter parity between full `tiered_materials.build_all()` runs
     and fast standalone `polish_blender_parity_materials.py` runs (zero drift, zero
     clobbering!).
  2. Synthesizes & imports seamless woven rug textures (`T_PBR_KilimRug_Col`,
     `T_PBR_EmeraldGoldRug_Col`) and ensures `MI_PBR_KilimRug` (`Metallic = 0.0`,
     `Roughness ~ 0.88`), `MI_PBR_EmeraldGoldRug`, `MI_PBR_WovenWoolRug`, and all
     35+ semantic interior MIs exist with calm Cycles-matched normals (`0.14..0.38`)
     and non-crushed albedos (`0.68..0.85`).
  3. Restores physically accurate metallic values on true metals (`BrushedTitanium`,
     `AerospacePanel`, `ForgedGunmetal`, `DarkSlateMetal`, `DarkMetal`, `CivicTitanium`,
     `MilitaryArmor` in `0.76..0.88`).
  4. Syncs all emissive MIs including crisp 5200K `MI_Emissive_Fluorescent5200K`.
  5. Enables `bUsedWithNanite` and `bUsedWithInstancedStaticMeshes` on the 2 remaining
     Megascans parent materials (`MI_wgqsedi`, `MI_xdntdfz`).
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    import unreal  # type: ignore
except ImportError:
    unreal = None

import tiered_materials as tm  # noqa: E402

TEX_FOLDER = tm.TEX_FOLDER
MI_FOLDER = tm.MI_FOLDER
MASTER_TIERED = f"{tm.ROOT_FOLDER}/M_SpaceGame_TieredMaster"
MASTER_EMISSIVE = f"{tm.ROOT_FOLDER}/M_SpaceGame_Emissive"
MASTER_GLASS = f"{tm.ROOT_FOLDER}/M_SpaceGame_Glass"


def _import_color_texture(png_path: Path, dest_folder: str, asset_name: str):
    return tm.import_texture(png_path, dest_folder, asset_name, "color", force=True)


def _load_tex_set(mat_id: str) -> dict[str, Any]:
    al = unreal.EditorAssetLibrary
    prefix = f"T_PBR_{tm._pascal(mat_id)}"

    def _load(suffix: str):
        p = f"{TEX_FOLDER}/{prefix}_{suffix}"
        return al.load_asset(p) if al.does_asset_exist(p) else None

    return {
        "ColTex": _load("Col"),
        "NorTex": _load("Nor"),
        "RoughTex": _load("Rough"),
        "AOTex": _load("AO"),
        "MetalTex": _load("Metal"),
        "DispTex": _load("Disp"),
    }


def _update_mi(
    mi_name: str,
    *,
    scalars: dict[str, float] | None = None,
    vectors: dict[str, tuple[float, float, float, float]] | None = None,
    textures: dict[str, Any] | None = None,
    parent_path: str | None = None,
) -> bool:
    al = unreal.EditorAssetLibrary
    ed = unreal.MaterialEditingLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    path = f"{MI_FOLDER}/{mi_name}"
    if al.does_asset_exist(path):
        mi = al.load_asset(path)
    elif parent_path:
        mi = tools.create_asset(
            mi_name,
            MI_FOLDER,
            unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew(),
        )
        parent = al.load_asset(parent_path)
        if mi and parent:
            ed.set_material_instance_parent(mi, parent)
    else:
        return False
    if mi is None:
        return False
    for k, v in (scalars or {}).items():
        ed.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, rgba in (vectors or {}).items():
        ed.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*rgba))
    for k, tex in (textures or {}).items():
        if tex is not None:
            ed.set_material_instance_texture_parameter_value(mi, k, tex)
    ed.update_material_instance(mi)
    al.save_asset(path, only_if_is_dirty=False)
    return True


def _fix_megascans_usage_flags() -> int:
    """Enables Nanite + ISM usage flags on the 2 Arden Megascans rock/ground materials."""
    al = unreal.EditorAssetLibrary
    targets = [
        "/Game/Fab/Megascans/3D/Forest_American_Rock_Boulder_Stone_Small_02_wgqsedi/Raw/SM_wgqsedi_tier_0/Materials/MI_wgqsedi",
        "/Game/Fab/Megascans/3D/Forest_American_Ground_Swamp_Mixed_Medium_03_xdntdfz/Medium/SM_xdntdfz_tier_2/Materials/MI_xdntdfz",
    ]
    fixed_parents: set[str] = set()
    for tp in targets:
        if not al.does_asset_exist(tp):
            continue
        mi = al.load_asset(tp)
        if not mi:
            continue
        cur = mi
        while isinstance(cur, unreal.MaterialInstance):
            cur = cur.get_editor_property("parent")
        if isinstance(cur, unreal.Material):
            pp = cur.get_path_name().split(".")[0]
            if pp not in fixed_parents:
                cur.set_editor_property("used_with_nanite", True)
                cur.set_editor_property("used_with_instanced_static_meshes", True)
                unreal.MaterialEditingLibrary.recompile_material(cur)
                al.save_asset(pp, only_if_is_dirty=False)
                fixed_parents.add(pp)
                unreal.log(f"[parity_mat] Enabled Nanite + ISM usage flags on Megascans master {pp}")
    return len(fixed_parents)


def main() -> None:
    if unreal is None:
        spec = tm.load_material_spec()
        print(
            f"[parity_mat] Dry check outside UE5: loaded {tm.MATERIAL_SPEC_PATH} "
            f"(base={len(spec['base_pbr_calibration'])}, specialized={len(spec['specialized_pbr'])}, "
            f"sc_int={len(spec['sc_ship_interior_pbr'])}, semantic_int={len(spec['semantic_interior_pbr'])}, "
            f"cultures={len(spec['culture_overrides'])}, emissive={len(spec['emissive_instances'])})"
        )
        return

    tables = tm._load_spec_tables()
    tex_cache: dict[str, dict[str, Any]] = {}

    def _get_tex(mat_id: str, fallback_id: str = "") -> dict[str, Any]:
        if mat_id not in tex_cache:
            tex_cache[mat_id] = _load_tex_set(mat_id)
        t = tex_cache[mat_id]
        if t.get("ColTex") is None and fallback_id:
            return _get_tex(fallback_id)
        return t

    # Procedural woven rug color textures (identical to tiered_materials.import_pbr_library)
    proc_dir = Path(tempfile.gettempdir()) / "sg_pbr_procedural"
    proc_textures = {
        "kilim_rug": _import_color_texture(
            tm.generate_kilim_rug_png(proc_dir / "T_PBR_KilimRug_Col.png", size=512),
            TEX_FOLDER,
            "T_PBR_KilimRug_Col",
        ),
        "emerald_gold_rug": _import_color_texture(
            tm.generate_emerald_gold_rug_png(proc_dir / "T_PBR_EmeraldGoldRug_Col.png", size=512),
            TEX_FOLDER,
            "T_PBR_EmeraldGoldRug_Col",
        ),
    }

    updated = 0

    # 1. Base canonical PBR instances (from material_spec.json)
    for mat_id, bspec in tables["base_specs"].items():
        eff_id = "aerospace_panel" if mat_id == "brushed_titanium" else mat_id
        tset = _get_tex(eff_id, mat_id)
        mi_name = f"MI_PBR_{tm._pascal(mat_id)}"
        if _update_mi(
            mi_name,
            parent_path=MASTER_TIERED,
            scalars={
                "UseTriplanar": 1.0,
                "UVScale": 1.0,
                "AlbedoCalibration": float(bspec["albedo_cal"]),
                "PhysicalSizeM": min(float(bspec["physical_size_m"]), 2.0),
                "NormalStrength": float(bspec["normal_str"]),
                "RoughBias": float(bspec["rbias"]),
                "RoughMin": float(bspec["rmin"]),
                "RoughMax": float(bspec["rmax"]),
                "MetallicScale": 1.0,
                "MetallicOverride": float(bspec["metallic"]),
                "Wealth": float(bspec["wealth"]),
                "Wear": float(bspec["wear"]),
            },
            vectors={"PrimaryTint": bspec["tint"]},
            textures=tset,
        ):
            updated += 1

    # 2. ForgedGunmetal
    fg = tables["forged_gunmetal"]
    fg_tset = _get_tex(fg["source_base_id"], fg.get("fallback_source_id", "brushed_titanium"))
    if _update_mi(
        fg["mi_name"],
        parent_path=MASTER_TIERED,
        scalars={
            "UseTriplanar": 1.0,
            "UVScale": 1.0,
            "AlbedoCalibration": float(fg["albedo_cal"]),
            "PhysicalSizeM": min(float(fg["physical_size_m"]), 2.0),
            "NormalStrength": float(fg["normal_strength"]),
            "RoughBias": float(fg["rough_bias"]),
            "RoughMin": float(fg["rough_min"]),
            "RoughMax": float(fg["rough_max"]),
            "MetallicScale": 1.0,
            "MetallicOverride": float(fg["metallic_override"]),
            "Wealth": float(fg["wealth"]),
            "Wear": float(fg["wear"]),
        },
        vectors={"PrimaryTint": fg["tint"]},
        textures=fg_tset,
    ):
        updated += 1

    # 3. Specialized architectural + SC ship interior + semantic interior/rug/fabric/leather/wood/stone MIs
    for rec in (*tables["specialized"], *tables["sc_ship_interior"], *tables["semantic_interior"]):
        tset = dict(_get_tex(rec["source"], rec.get("fallback_source", "")))
        proc_key = rec.get("procedural_col_texture")
        if proc_key and proc_textures.get(proc_key) is not None:
            tset["ColTex"] = proc_textures[proc_key]
        if _update_mi(
            rec["name"],
            parent_path=MASTER_TIERED,
            scalars={
                "UseTriplanar": 1.0,
                "UVScale": 1.0,
                "AlbedoCalibration": float(rec["albedo_cal"]),
                "PhysicalSizeM": min(float(rec.get("physical_size_m", 2.0)), 2.0),
                "NormalStrength": float(rec["normal_str"]),
                "RoughBias": float(rec["rbias"]),
                "RoughMin": float(rec["rmin"]),
                "RoughMax": float(rec["rmax"]),
                "MetallicScale": 1.0,
                "MetallicOverride": float(rec["metallic"]),
                "Wealth": float(rec["wealth"]),
                "Wear": float(rec["wear"]),
                "DustAmount": float(rec.get("dust", 0.05)),
                "MossAmount": float(rec.get("moss", 0.0)),
            },
            vectors={"PrimaryTint": rec["tint"]},
            textures=tset,
        ):
            updated += 1

    # 4. All 72 Culture x Climate x Wealth instances
    try:
        import upgrade_master_pbr_weathering as _weather_mod
        _weather_doc = _weather_mod.load_weathering_profiles()
    except Exception:
        _weather_mod = None
        _weather_doc = None

    for culture_name, (base_id, tint) in tables["culture_base"].items():
        tset = _get_tex(base_id, "brushed_titanium")
        c_over = tables["culture_overrides"].get(culture_name, {})
        for clim_name, cdata in tm.CLIMATE_PRESETS.items():
            for wealth_name, wdata in tm.WEALTH_PRESETS.items():
                mi_name = f"MI_{culture_name}_{clim_name}_{wealth_name}"
                w_scalars: dict[str, float] = {}
                w_vectors: dict[str, tuple[float, float, float, float]] = {}
                if _weather_mod is not None and _weather_doc is not None:
                    w_scalars, w_vectors = _weather_mod.compute_culture_climate_wealth_scalars(
                        culture_name, clim_name, wealth_name, _weather_doc
                    )
                scalars = {
                    "UseTriplanar": 1.0,
                    "UVScale": 1.0,
                    "MetallicScale": 1.0,
                    **c_over,
                    **cdata["scalars"],
                    **wdata,
                    **w_scalars,
                }
                vectors = {"PrimaryTint": tint, **cdata["vectors"], **w_vectors}
                if _update_mi(mi_name, parent_path=MASTER_TIERED, scalars=scalars, vectors=vectors, textures=tset):
                    updated += 1

    # 5. Emissive instances (including MI_Emissive_Fluorescent5200K!)
    for ename, rgba, strength, rough, metal, base_scale in tables["emissives"]:
        if _update_mi(
            ename,
            parent_path=MASTER_EMISSIVE,
            scalars={
                "EmissiveStrength": strength,
                "Roughness": rough,
                "Metallic": metal,
                "BaseColorScale": base_scale,
            },
            vectors={"EmissiveColor": rgba},
        ):
            updated += 1

    # 6. Glass instances
    for gname, tint, rough, op, ior in tables["glasses"]:
        if _update_mi(
            gname,
            parent_path=MASTER_GLASS,
            scalars={"Roughness": rough, "Specular": 0.95, "Metallic": 0.12, "BaseOpacity": op, "RefractionIOR": ior},
            vectors={"GlassTint": tint},
        ):
            updated += 1

    # 7. Fix the 2 remaining Megascans material usage warnings
    n_mega = _fix_megascans_usage_flags()

    unreal.log(f"[parity_mat] Synced {updated} MIs from Content/Data/material_spec.json, fixed {n_mega} Megascans parent materials")
    unreal.log("[script] done")


if __name__ == "__main__":
    main()
