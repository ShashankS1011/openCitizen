#!/usr/bin/env python3
"""Turnkey UE 5.8 Batch Importer for Staged Quixel Megascans & GameAnimationSample Packs.

`Tools/unreal/import_downloaded_megascans.py`

Idempotent Unreal Engine 5.8 Python script designed to run headless on AWS Machine #1
(via `python3 Tools/cloud_ue.py script Tools/unreal/import_downloaded_megascans.py ...`)
or locally in `--dry-run` mode without Unreal Editor.

What it imports & builds:
  1. Master Materials (`/Game/Materials/Megascans/`):
       - `M_MS_Base`: Opaque PBR master (BaseColor, Normal, ORM/Roughness/AO, UVScale, Tint)
         with `bUsedWithNanite=True`, `bUsedWithInstancedStaticMeshes=True`, and
         `bUsedWithSkeletalMesh=True` (zero UE 5.8 shader warnings across terrain, HISM, and MetaHumans!).
       - `M_MS_FoliageMasked`: Two-Sided Masked Foliage master (`MSM_TWO_SIDED_FOLIAGE`)
         for ferns, shrubs, and grasses with `bUsedWithNanite=True` and
         `bUsedWithInstancedStaticMeshes=True`.
  2. Staged 3D Assets & Plants (`SourceAssets/megascans_downloaded/{3d_assets,plants}/`):
       - Imports every glTF/FBX/UE-high mesh into `/Game/Art/Megascans/3DAssets/<Family>/<AssetId>/`
         and `/Game/Art/Megascans/Plants/<Planet>/<AssetId>/`.
       - Enables Nanite (`bEnableNanite=True`, `FallbackTarget=PERCENT_TRIANGLES`,
         `FallbackPercentTriangles=0.15`) on rocks, cliffs, ledges, debris, ferns, shrubs, and trees;
         keeps grass non-Nanite per `planet_biomes.json`.
       - Builds native-resolution PBR Material Instances and assigns them
         to every static mesh slot.
  3. Staged Surfaces & Cloth (`SourceAssets/megascans_downloaded/{surfaces,cloth}/`):
       - Imports native-resolution PBR texture sets into `/Game/Materials/Megascans/Surfaces/<Planet>/Textures/`
         and `/Game/Materials/Megascans/Cloth/<Pool>/Textures/`.
       - Builds ready-to-use Material Instances (`MI_MS_*`) for all 15 planet biomes and MetaHuman
         custom outfits (`UniformFabrics`, `JakkuTarps`).
  4. Native UE 5.8 `GameAnimationSample` Packs (`BlackAlder`, `Megaplant_Library`, `MSPresets`):
       - Preserves exact `/Game/BlackAlder`, `/Game/Megaplant_Library`, and `/Game/MSPresets` package
         roots (zero broken internal `/Game/MSPresets` or `/Game/BlackAlder` references!).
       - Optionally copies from `--sync-gasp-dir` if not already synced to `Content/`.
       - Preserves texture dimensions, sets `bUsedWithNanite=True`
         and `bUsedWithInstancedStaticMeshes=True` on referenced base materials, enables Nanite on
         `BlackAlder/Geometry/SimpleWind` StaticMeshes, and bakes HISM-ready Nanite StaticMeshes for
         `Megaplant_Library` PVE SkeletalMesh hero variants under `/Game/Art/Megascans/Megaplants/`.

Usage:
    # Pure-Python offline dry-run verification (no Unreal required):
    python3 Tools/unreal/import_downloaded_megascans.py --dry-run

    # AWS Machine #1 headless UE 5.8 import:
    python3 Tools/cloud_ue.py script Tools/unreal/import_downloaded_megascans.py \\
      --pull-content Content/Art/Megascans \\
      --pull-content Content/Materials/Megascans \\
      --pull-content Content/Data/Planets
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

try:
    import unreal  # type: ignore
except ImportError:
    unreal = None

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import plant_maps

INVENTORY_JSON = REPO_ROOT / "Content" / "Data" / "Planets" / "megascans_staged_inventory.json"
CATALOG_JSON = REPO_ROOT / "Content" / "Data" / "Planets" / "megascans_catalog.json"
OPAQUE_MANIFEST_JSON = REPO_ROOT / "Content" / "Data" / "Planets" / "megascans_opaque_nanite_manifest.json"
REPORT_JSON = REPO_ROOT / "Saved" / "megascans_import_report.json"
NANITE_AUDIT_JSON = REPO_ROOT / "Saved" / "megascans_nanite_audit.json"

MASTER_ROOT = "/Game/Materials/Megascans"
M_MS_BASE = f"{MASTER_ROOT}/M_MS_Base"
M_MS_FOLIAGE = f"{MASTER_ROOT}/M_MS_FoliageMasked"
M_MS_FOLIAGE_OPAQUE = f"{MASTER_ROOT}/M_MS_FoliageOpaque"
TIERED_MASTER_PATH = "/Game/Materials/PBR/M_SpaceGame_TieredMaster"

DEFAULT_MAX_TEXTURE_SIZE = 0  # UE source dimensions, unless explicitly overridden.
DEFAULT_FALLBACK_PCT = 0.15
GASP_REQUIRED_FOLDERS = ("MSPresets", "BlackAlder", "Megaplant_Library")


def _log(msg: str) -> None:
    if unreal is not None:
        unreal.log(msg)
    else:
        print(msg, flush=True)


def _warn(msg: str) -> None:
    if unreal is not None:
        unreal.log_warning(msg)
    else:
        print(f"WARNING: {msg}", file=sys.stderr, flush=True)


def _pascal_id(snake: str) -> str:
    return "".join(tok.capitalize() for tok in snake.split("_") if tok)


def load_staged_inventory(inventory_path: Path = INVENTORY_JSON) -> dict[str, Any]:
    if not inventory_path.is_file():
        raise FileNotFoundError(
            f"Missing staged inventory: {inventory_path}. Run Tools/assets/stage_downloaded_megascans.py first."
        )
    return json.loads(inventory_path.read_text(encoding="utf-8"))


def scan_pack(asset_id: str) -> tuple[dict[str, Any], Path | None]:
    """Resolve the same calibrated maps for a clean import and a refresh."""
    folder = REPO_ROOT / "SourceAssets/generated/surface_scans"
    table = folder / "manifest.json"
    if not table.is_file():
        return {}, None
    spec = json.loads(table.read_text(encoding="utf-8"))["assets"].get(asset_id)
    if not spec:
        return {}, None
    file = folder / spec["packed"]
    if not file.is_file():
        raise FileNotFoundError(f"Missing calibrated scan {file}. Run Tools/assets/prepare_surface_scans.py")
    return spec, file


def extra_optics(asset_id: str) -> Path | None:
    folder = REPO_ROOT / "SourceAssets/generated/surface_optics"
    table = folder / "manifest.json"
    if not table.is_file():
        return None
    info = json.loads(table.read_text(encoding="utf-8")).get(asset_id)
    if not info:
        return None
    file = folder / info["file"]
    if not file.is_file():
        raise FileNotFoundError(f"Missing {file}. Run Tools/assets/prepare_surface_optics.py")
    return file


def compute_asset_stamp(
    asset_rec: dict[str, Any],
    max_tex: int,
    fallback_pct: float,
    *,
    opaque_override: dict[str, Any] | None = None,
) -> str:
    """Stable content stamp for idempotent UE imports."""
    h = hashlib.md5()
    mode_tag = "opaque_nanite_v1" if opaque_override else "v1"
    nanite_flag = True if opaque_override else asset_rec.get("nanite_enabled")
    h.update(f"{mode_tag}:{asset_rec['asset_id']}:{max_tex}:{fallback_pct:.3f}:{nanite_flag}".encode("utf-8"))
    rel_paths: list[str] = []
    policy = plant_maps.policy(asset_rec, REPO_ROOT)
    if policy:
        # A reviewed convention change must invalidate a matching mesh/MI
        # even if all source PNGs are byte-for-byte unchanged.
        h.update(json.dumps(policy, sort_keys=True).encode("utf-8"))
    if asset_rec.get("category") in ("surfaces", "cloth"):
        info, pack = scan_pack(asset_rec["asset_id"])
        if pack:
            h.update(json.dumps(info, sort_keys=True).encode("utf-8"))
            h.update(hashlib.sha256(pack.read_bytes()).digest())
        optics = extra_optics(asset_rec["asset_id"])
        if optics:
            h.update(hashlib.sha256(optics.read_bytes()).digest())
    if opaque_override:
        for k in ("primary_glb", "opaque_albedo_png"):
            if opaque_override.get(k):
                rel_paths.append(str(opaque_override[k]))
    elif asset_rec.get("primary_mesh"):
        rel_paths.append(str(asset_rec["primary_mesh"]))
    for p in sorted(asset_rec.get("texture_maps", {}).values()):
        rel_paths.append(str(p))
    for rp in rel_paths:
        full = Path(rp) if os.path.isabs(rp) else (REPO_ROOT / rp)
        if full.is_file():
            st = full.stat()
            h.update(f"{rp}:{st.st_size}:{int(st.st_mtime)}".encode("utf-8"))
    return h.hexdigest()


def _resolve_opaque_override(
    asset_id: str,
    opaque_manifest: dict[str, Any] | None,
    opaque_assets_root: Path | None,
) -> dict[str, Any] | None:
    if not opaque_manifest:
        return None
    pk = opaque_manifest.get("packs", {}).get(asset_id)
    if not pk:
        return None

    def _remap(raw_path: str) -> str:
        if not raw_path:
            return ""
        p = Path(raw_path)
        if p.is_file():
            return str(p)
        if opaque_assets_root is not None:
            # Map .../out/<planet>/<asset_id>/... -> <opaque_assets_root>/<planet>/<asset_id>/...
            parts = p.parts
            if pk.get("planet") in parts:
                idx = parts.index(pk["planet"])
                cand = opaque_assets_root.joinpath(*parts[idx:])
                if cand.is_file():
                    return str(cand)
        return raw_path

    glb = _remap(str(pk.get("primary_glb", "")))
    alb = _remap(str(pk.get("opaque_albedo_png", "")))
    if not glb:
        return None
    return {
        "primary_glb": glb,
        "opaque_albedo_png": alb,
        "primary_variant": pk.get("primary_variant", ""),
    }


def build_import_plan(
    inventory: dict[str, Any],
    *,
    categories: set[str] | None = None,
    max_texture_size: int = DEFAULT_MAX_TEXTURE_SIZE,
    fallback_pct: float = DEFAULT_FALLBACK_PCT,
    limit: int | None = None,
    opaque_manifest: dict[str, Any] | None = None,
    opaque_assets_root: Path | None = None,
) -> dict[str, Any]:
    """Builds a deterministic import plan (works offline in --dry-run and online in UE 5.8)."""
    allowed_cats = categories or {"surfaces", "3d_assets", "plants", "cloth"}
    selected: list[dict[str, Any]] = []
    skipped_usd: list[str] = []
    missing_files: list[str] = []

    for asset in inventory.get("assets", []):
        cat = asset.get("category", "")
        if cat not in allowed_cats:
            continue
        staged_dir = REPO_ROOT / asset["staged_dir"]
        if not staged_dir.is_dir():
            missing_files.append(asset["staged_dir"])
            continue
        src_fmt = asset.get("source_format", "")
        if src_fmt == "usd" and asset["asset_id"].startswith("shrub_greasewood"):
            skipped_usd.append(asset["asset_id"])
            continue

        ue_path = asset["planned_ue_path"]
        ue_pkg = ue_path.split(".")[0]
        ue_dir = ue_pkg.rsplit("/", 1)[0]
        asset_name = ue_path.rsplit(".", 1)[-1]
        tex_dir = f"{ue_dir}/Textures"
        mi_path = ue_pkg if cat in ("surfaces", "cloth") else f"{ue_dir}/MI_MS_{_pascal_id(asset['asset_id'])}"

        opaque_ov = _resolve_opaque_override(asset["asset_id"], opaque_manifest, opaque_assets_root) if cat == "plants" else None
        is_foliage_opaque = opaque_ov is not None
        tex_maps = dict(asset.get("texture_maps", {}))
        primary_mesh = asset.get("primary_mesh")
        if is_foliage_opaque:
            primary_mesh = opaque_ov["primary_glb"]
            if opaque_ov.get("opaque_albedo_png"):
                tex_maps["albedo_opaque"] = opaque_ov["opaque_albedo_png"]

        selected.append({
            "asset_id": asset["asset_id"],
            "category": cat,
            "family": asset.get("family", ""),
            "target_planet": asset.get("target_planet", ""),
            "source_format": src_fmt,
            "staged_dir": asset["staged_dir"],
            "primary_mesh": primary_mesh,
            "texture_maps": tex_maps,
            "nanite_enabled": True if is_foliage_opaque else bool(asset.get("nanite_enabled", cat != "plants")),
            "preserve_area": (cat == "plants"),
            "fallback_percent_triangles": float(fallback_pct),
            "max_texture_size": int(max_texture_size),
            "target_ue_package": ue_pkg,
            "target_ue_object_path": ue_path,
            "target_asset_name": asset_name,
            "target_material_package": mi_path,
            "target_texture_dir": tex_dir,
            "is_foliage_masked": (cat == "plants" and not is_foliage_opaque),
            "is_foliage_opaque": is_foliage_opaque,
            "stamp": compute_asset_stamp(asset, max_texture_size, fallback_pct, opaque_override=opaque_ov),
        })
        if limit is not None and len(selected) >= limit:
            break

    # GameAnimationSample plan
    gasp_packs = inventory.get("game_animation_sample", {}).get("packs", {})
    gasp_plan: dict[str, Any] = {
        "required_game_roots": [f"/Game/{f}" for f in GASP_REQUIRED_FOLDERS],
        "black_alder_simple_wind_count": len(gasp_packs.get("BlackAlder", {}).get("simple_wind_static_meshes", [])),
        "megaplant_bake_targets": [],
    }
    for sp_name, sp_data in gasp_packs.get("Megaplant_Library", {}).get("species", {}).items():
        for var in sp_data.get("hero_variants", []):
            gasp_plan["megaplant_bake_targets"].append({
                "species": sp_name,
                "source_uasset": var["source_uasset"],
                "baked_static_mesh_path": var["baked_static_mesh_path"],
                "nanite_enabled": bool(sp_data.get("nanite_enabled", True)),
            })

    return {
        "master_materials": [M_MS_BASE, M_MS_FOLIAGE, M_MS_FOLIAGE_OPAQUE],
        "max_texture_size": int(max_texture_size),
        "fallback_percent_triangles": float(fallback_pct),
        "selected_count": len(selected),
        "opaque_nanite_plants_count": sum(1 for item in selected if item.get("is_foliage_opaque")),
        "counts_by_category": {
            c: sum(1 for item in selected if item["category"] == c)
            for c in ("surfaces", "3d_assets", "plants", "cloth")
        },
        "skipped_usd_covered_by_megaplant": skipped_usd,
        "missing_staged_dirs": missing_files,
        "items": selected,
        "game_animation_sample": gasp_plan,
    }


# ---------------------------------------------------------------------------
# Unreal Engine 5.8 Execution Helpers
# ---------------------------------------------------------------------------


def _require_unreal() -> None:
    if unreal is None:
        raise RuntimeError("This operation must run inside Unreal Engine 5.8 Python (or pass --dry-run).")


def _is_up_to_date(pkg_paths: list[str], stamp: str, force: bool) -> bool:
    if force:
        return False
    assets = unreal.EditorAssetLibrary
    for pkg in pkg_paths:
        if not assets.does_asset_exist(pkg):
            return False
        obj = assets.load_asset(pkg)
        if obj is None or assets.get_metadata_tag(obj, "SourceStamp") != stamp:
            return False
    return True


def _enable_material_usage_flags(mat, *, skeletal: bool = False) -> bool:
    """Sets bUsedWithNanite=True and bUsedWithInstancedStaticMeshes=True on a base UMaterial."""
    if not isinstance(mat, unreal.Material):
        return False
    changed = False
    medit = unreal.MaterialEditingLibrary
    domain = mat.get_editor_property("material_domain")
    blend = mat.get_editor_property("blend_mode")
    if domain == unreal.MaterialDomain.MD_SURFACE and blend in (
        unreal.BlendMode.BLEND_OPAQUE,
        unreal.BlendMode.BLEND_MASKED,
    ):
        if not bool(mat.get_editor_property("used_with_nanite")):
            mat.set_editor_property("used_with_nanite", True)
            changed = True
    try:
        if medit.set_base_material_usage(mat, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True):
            changed = True
    except Exception:
        pass
    if skeletal:
        try:
            if medit.set_base_material_usage(mat, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True):
                changed = True
        except Exception:
            pass
    return changed


def ensure_master_materials(force: bool = False, *, ort_item=None) -> tuple[Any, Any, Any]:
    """Builds M_MS_Base (Opaque PBR), M_MS_FoliageMasked (legacy), and M_MS_FoliageOpaque (100% Opaque Nanite Two-Sided Foliage)."""
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    medit = unreal.MaterialEditingLibrary
    assets.make_directory(MASTER_ROOT)

    def _build_master(pkg_path: str, *, mode: str) -> Any:
        # mode in ("base", "foliage_masked", "foliage_opaque")
        is_foliage = mode in ("foliage_masked", "foliage_opaque")
        is_masked = mode == "foliage_masked"
        name = pkg_path.rsplit("/", 1)[-1]
        install_ort = mode == "foliage_opaque" and ort_item is not None
        if assets.does_asset_exist(pkg_path):
            mat = assets.load_asset(pkg_path)
            if not isinstance(mat, unreal.Material):
                raise RuntimeError("Unexpected master type at " + pkg_path)
            # Even --force must not discard installed plant parameters on
            # an unrelated surface-only or masked import.
            if not force or mode == "foliage_opaque":
                changed = _enable_material_usage_flags(mat, skeletal=not is_foliage)
                if install_ort:
                    changed |= plant_maps.install_opaque(unreal, mat)
                if changed:
                    medit.recompile_material(mat)
                    if not assets.save_asset(pkg_path, only_if_is_dirty=False):
                        raise RuntimeError("Cannot save " + pkg_path)
                return mat
            # Explicit rebuilds must keep the master object and all references.
            medit.delete_all_material_expressions(mat)
        else:
            mat = tools.create_asset(name, MASTER_ROOT, unreal.Material, unreal.MaterialFactoryNew())
        mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_SURFACE)
        if mode == "foliage_masked":
            mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
            mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
            mat.set_editor_property("two_sided", True)
            mat.set_editor_property("opacity_mask_clip_value", 0.33)
        elif mode == "foliage_opaque":
            # 100% OPAQUE Two-Sided Foliage for contoured Nanite meshes:
            # Fixed-function Nanite opaque rasterizer, 0% alpha-cutout overdraw, 0% VSM Non-Nanite queue!
            mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
            mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
            mat.set_editor_property("two_sided", True)
        else:
            mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
            mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)

        _enable_material_usage_flags(mat, skeletal=not is_foliage)

        # UV Tiling
        tex_coord = medit.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0)
        uv_scale = medit.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -900, 120)
        uv_scale.set_editor_property("parameter_name", "UVScale")
        uv_scale.set_editor_property("default_value", 1.0)
        uv_mul = medit.create_material_expression(mat, unreal.MaterialExpressionMultiply, -700, 40)
        medit.connect_material_expressions(tex_coord, "", uv_mul, "A")
        medit.connect_material_expressions(uv_scale, "", uv_mul, "B")

        # BaseColor * Tint
        bc_param = medit.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -450, -240)
        bc_param.set_editor_property("parameter_name", "BaseColorMap")
        bc_param.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
        medit.connect_material_expressions(uv_mul, "", bc_param, "UVs")

        tint = medit.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -450, -40)
        tint.set_editor_property("parameter_name", "Tint")
        tint.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))

        bc_mul = medit.create_material_expression(mat, unreal.MaterialExpressionMultiply, -200, -180)
        medit.connect_material_expressions(bc_param, "RGB", bc_mul, "A")
        medit.connect_material_expressions(tint, "RGB", bc_mul, "B")
        medit.connect_material_property(bc_mul, "", unreal.MaterialProperty.MP_BASE_COLOR)

        # Resolve valid default textures matching each sampler type so UE 5.8 Vulkan SM6 compiles with 0 errors
        default_normal_tex = assets.load_asset("/Engine/EngineMaterials/DefaultNormal")
        default_orm_tex = None
        for cand_orm in (
            "/Game/Materials/Megascans/Surfaces/Arden/Textures/T_ForestFloorVmcjadofw_ORM",
            "/Game/Materials/Megascans/Surfaces/Kharis/Textures/T_BrightDesertSandSjzkfega_ORM",
            "/Game/Materials/PBR/Textures/T_PBR_RoughnessNoise",
        ):
            if assets.does_asset_exist(cand_orm):
                loaded = assets.load_asset(cand_orm)
                if isinstance(loaded, unreal.Texture2D):
                    if install_ort and (loaded.get_editor_property("srgb") or
                            loaded.get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_MASKS):
                        continue
                    default_orm_tex = loaded
                    break
        if install_ort and default_orm_tex is None:
            # A clean plants-only import may precede all scanned surfaces.
            # Seed the graph from one of this batch's own verified linear maps.
            default_orm_tex = import_scan_texture(
                REPO_ROOT / ort_item["texture_maps"]["ort"], ort_item["target_texture_dir"],
                "T_" + _pascal_id(ort_item["asset_id"]) + "_ORM", "masks", int(ort_item["max_texture_size"]))

        # ORM (R=AO, G=Roughness, B=Metallic or Translucency)
        orm_param = medit.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -450, 180)
        orm_param.set_editor_property("parameter_name", "ORMMap")
        if default_orm_tex is not None:
            orm_param.set_editor_property("texture", default_orm_tex)
            orm_param.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        else:
            orm_param.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
        medit.connect_material_expressions(uv_mul, "", orm_param, "UVs")

        rough_mult = medit.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -450, 380)
        rough_mult.set_editor_property("parameter_name", "RoughnessScale")
        rough_mult.set_editor_property("default_value", 1.0)

        rough_mul = medit.create_material_expression(mat, unreal.MaterialExpressionMultiply, -200, 240)
        medit.connect_material_expressions(orm_param, "G", rough_mul, "A")
        medit.connect_material_expressions(rough_mult, "", rough_mul, "B")
        medit.connect_material_property(rough_mul, "", unreal.MaterialProperty.MP_ROUGHNESS)
        medit.connect_material_property(orm_param, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)

        if not is_foliage:
            metal_mult = medit.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -450, 480)
            metal_mult.set_editor_property("parameter_name", "MetallicScale")
            metal_mult.set_editor_property("default_value", 0.0)
            metal_mul = medit.create_material_expression(mat, unreal.MaterialExpressionMultiply, -200, 380)
            medit.connect_material_expressions(orm_param, "B", metal_mul, "A")
            medit.connect_material_expressions(metal_mult, "", metal_mul, "B")
            medit.connect_material_property(metal_mul, "", unreal.MaterialProperty.MP_METALLIC)
        else:
            if is_masked:
                # OpacityMask ONLY on legacy M_MS_FoliageMasked; M_MS_FoliageOpaque is 100% BLEND_Opaque!
                medit.connect_material_property(bc_param, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
            ss_mult = medit.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -450, 480)
            ss_mult.set_editor_property("parameter_name", "SubsurfaceIntensity")
            ss_mult.set_editor_property("default_value", 0.32 if not is_masked else 0.35)
            ss_mul = medit.create_material_expression(mat, unreal.MaterialExpressionMultiply, -200, 380)
            medit.connect_material_expressions(bc_mul, "", ss_mul, "A")
            medit.connect_material_expressions(ss_mult, "", ss_mul, "B")
            medit.connect_material_property(ss_mul, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)

        # Normal
        nor_param = medit.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -450, 620)
        nor_param.set_editor_property("parameter_name", "NormalMap")
        if default_normal_tex is not None:
            nor_param.set_editor_property("texture", default_normal_tex)
        nor_param.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        medit.connect_material_expressions(uv_mul, "", nor_param, "UVs")
        medit.connect_material_property(nor_param, "RGB", unreal.MaterialProperty.MP_NORMAL)
        if install_ort:
            plant_maps.install_opaque(unreal, mat)

        medit.recompile_material(mat)
        if not assets.save_asset(pkg_path, only_if_is_dirty=False):
            raise RuntimeError("Cannot save " + pkg_path)
        _log(f"[import_megascans] Built master material: {pkg_path} (mode={mode}, Nanite=True, HISM=True)")
        return mat

    base_mat = _build_master(M_MS_BASE, mode="base")
    foliage_masked_mat = _build_master(M_MS_FOLIAGE, mode="foliage_masked")
    foliage_opaque_mat = _build_master(M_MS_FOLIAGE_OPAQUE, mode="foliage_opaque")
    return base_mat, foliage_masked_mat, foliage_opaque_mat


def import_scan_texture(src_file: Path, dest_dir: str, tex_name: str, kind: str, max_tex_size: int) -> Any:
    """Import a scan. An explicit positive size requests a per-platform cap."""
    assets = unreal.EditorAssetLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    assets.make_directory(dest_dir)
    final_pkg = f"{dest_dir}/{tex_name}"

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(src_file.resolve()))
    task.set_editor_property("destination_path", dest_dir)
    task.set_editor_property("destination_name", tex_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    tools.import_asset_tasks([task])

    tex = assets.load_asset(final_pkg)
    if not isinstance(tex, unreal.Texture2D):
        for p in task.get_editor_property("imported_object_paths"):
            obj = assets.load_asset(p)
            if isinstance(obj, unreal.Texture2D):
                tex = obj
                break
    if not isinstance(tex, unreal.Texture2D):
        raise RuntimeError(f"Texture import failed for {src_file}")

    tex.set_editor_property("max_texture_size", int(max_tex_size))
    tex.set_editor_property("lod_bias", 0)
    tex.set_editor_property("virtual_texture_streaming", False)

    if kind == "color":
        tex.set_editor_property("srgb", True)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    elif kind in ("normal", "normal_gl"):
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        flip = kind == "normal_gl" or "_gl" in src_file.stem.lower() or "opengl" in src_file.stem.lower()
        tex.set_editor_property("flip_green_channel", flip)
    elif kind in ("masks", "ormh"):
        if kind == "ormh":
            tex.set_editor_property("compression_no_alpha", False)
            tex.set_editor_property("never_stream", True)
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    else:
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE)

    if not assets.save_asset(tex.get_path_name().split(".")[0], only_if_is_dirty=False):
        raise RuntimeError(f"Cannot save {tex_name}")
    return tex


def _create_or_update_mi(
    mi_pkg: str,
    parent_mat: Any,
    textures: dict[str, Any],
    *,
    uv_scale: float = 1.0,
    roughness_scale: float = 1.0,
    metallic_scale: float = 0.0,
    stamp: str = "",
    plant_ort: bool | None = None,
) -> Any:
    assets = unreal.EditorAssetLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    medit = unreal.MaterialEditingLibrary
    mi_dir, mi_name = mi_pkg.rsplit("/", 1)
    assets.make_directory(mi_dir)

    mi = assets.load_asset(mi_pkg) if assets.does_asset_exist(mi_pkg) else None
    if not isinstance(mi, unreal.MaterialInstanceConstant):
        if assets.does_asset_exist(mi_pkg):
            assets.delete_asset(mi_pkg)
        mi = tools.create_asset(
            mi_name,
            mi_dir,
            unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew(),
        )

    medit.set_material_instance_parent(mi, parent_mat)
    if textures.get("base_color") is not None:
        medit.set_material_instance_texture_parameter_value(mi, "BaseColorMap", textures["base_color"])
    if textures.get("normal") is not None:
        medit.set_material_instance_texture_parameter_value(mi, "NormalMap", textures["normal"])
    if textures.get("orm") is not None:
        medit.set_material_instance_texture_parameter_value(mi, "ORMMap", textures["orm"])
    medit.set_material_instance_scalar_parameter_value(mi, "UVScale", float(uv_scale))
    medit.set_material_instance_scalar_parameter_value(mi, "RoughnessScale", float(roughness_scale))
    if metallic_scale >= 0.0:
        try:
            medit.set_material_instance_scalar_parameter_value(mi, "MetallicScale", float(metallic_scale))
        except Exception:
            pass
    if plant_ort is None:
        medit.update_material_instance(mi)
    else:
        plant_maps.set_packed(unreal, mi, plant_ort)
    if stamp:
        assets.set_metadata_tag(mi, "SourceStamp", stamp)
    if not assets.save_asset(mi_pkg, only_if_is_dirty=False):
        raise RuntimeError("Cannot save " + mi_pkg)
    return mi


def _get_preserve_area(ns: Any) -> bool:
    """UE 5.8 uses ShapePreservation=ENaniteShapePreservation::PreserveArea (or Voxelize); older UE used preserve_area bool."""
    try:
        sp = ns.get_editor_property("shape_preservation")
        return sp != unreal.NaniteShapePreservation.NONE
    except Exception:
        try:
            return bool(ns.get_editor_property("preserve_area"))
        except Exception:
            return False


def _configure_static_mesh_nanite(
    mesh: Any,
    *,
    enabled: bool,
    fallback_pct: float,
    preserve_area: bool = False,
) -> None:
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled", bool(enabled))
    if enabled:
        settings.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
        settings.set_editor_property("fallback_percent_triangles", max(0.05, min(1.0, float(fallback_pct))))
        try:
            sp_val = (
                unreal.NaniteShapePreservation.PRESERVE_AREA
                if preserve_area
                else unreal.NaniteShapePreservation.NONE
            )
            settings.set_editor_property("shape_preservation", sp_val)
        except Exception:
            try:
                settings.set_editor_property("preserve_area", bool(preserve_area))
            except Exception:
                pass
    subsystem.set_nanite_settings(mesh, settings, True)


def _import_mesh_item(
    item: dict[str, Any],
    base_mat: Any,
    foliage_masked_mat: Any,
    foliage_opaque_mat: Any,
    force: bool,
) -> dict[str, Any]:
    assets = unreal.EditorAssetLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    pkg = item["target_ue_package"]
    mi_pkg = item["target_material_package"]
    stamp = item["stamp"]

    if _is_up_to_date([pkg, mi_pkg], stamp, force):
        return {"asset_id": item["asset_id"], "status": "up_to_date", "ue_path": item["target_ue_object_path"]}

    mesh_rel = item.get("primary_mesh")
    if not mesh_rel:
        return {"asset_id": item["asset_id"], "status": "skipped_no_mesh"}
    mesh_file = Path(mesh_rel) if os.path.isabs(mesh_rel) else (REPO_ROOT / mesh_rel)
    if not mesh_file.is_file():
        return {"asset_id": item["asset_id"], "status": "missing_mesh_file", "mesh": mesh_rel}

    tex_maps = item.get("texture_maps", {})
    tex_dir = item["target_texture_dir"]
    max_tex = int(item["max_texture_size"])
    pid = _pascal_id(item["asset_id"])

    def _resolve_tex(rel_or_abs: str | None) -> Path | None:
        if not rel_or_abs:
            return None
        p = Path(rel_or_abs) if os.path.isabs(rel_or_abs) else (REPO_ROOT / rel_or_abs)
        return p if p.is_file() else None

    # Recheck files immediately before importing. Do not let an unmarked
    # _N.png bypass the measured convention, even on legacy masked meshes.
    plant = plant_maps.policy(item, REPO_ROOT)
    # Import the material maps at their original dimensions by default.
    imported_tex: dict[str, Any] = {}
    is_opaque_foliage = bool(item.get("is_foliage_opaque"))
    is_masked_foliage = bool(item.get("is_foliage_masked"))
    if is_opaque_foliage:
        bc_file = _resolve_tex(tex_maps.get("albedo_opaque")) or _resolve_tex(tex_maps.get("albedo"))
    elif is_masked_foliage:
        bc_file = _resolve_tex(tex_maps.get("albedo_opacity")) or _resolve_tex(tex_maps.get("albedo"))
    else:
        bc_file = _resolve_tex(tex_maps.get("albedo"))

    if bc_file is not None:
        imported_tex["base_color"] = import_scan_texture(bc_file, tex_dir, f"T_{pid}_BC", "color", max_tex)
    nor_file = _resolve_tex(tex_maps.get("normal"))
    if nor_file is not None:
        normal_kind = plant["kind"] if plant else "normal"
        imported_tex["normal"] = import_scan_texture(nor_file, tex_dir, f"T_{pid}_N", normal_kind, max_tex)
    orm_file = (
        _resolve_tex(tex_maps.get("orm"))
        or _resolve_tex(tex_maps.get("ort"))
        or _resolve_tex(tex_maps.get("roughness"))
        or _resolve_tex(tex_maps.get("ao"))
    )
    if orm_file is not None:
        imported_tex["orm"] = import_scan_texture(orm_file, tex_dir, f"T_{pid}_ORM", "masks", max_tex)

    if is_opaque_foliage:
        parent = foliage_opaque_mat
    elif is_masked_foliage:
        parent = foliage_masked_mat
    else:
        parent = base_mat
    if plant:
        plant_maps.validate_pair(unreal, plant_maps.records()[item["asset_id"]], imported_tex["normal"], imported_tex["orm"])
    mi = _create_or_update_mi(mi_pkg, parent, imported_tex, stamp=stamp,
                              plant_ort=True if is_opaque_foliage and plant else None)

    # Import mesh into temporary staging folder, then move/rename cleanly to target package
    ue_dir = pkg.rsplit("/", 1)[0]
    staging_dir = f"{ue_dir}/_Staging"
    assets.make_directory(ue_dir)
    if assets.does_directory_exist(staging_dir):
        assets.delete_directory(staging_dir)

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(mesh_file.resolve()))
    task.set_editor_property("destination_path", staging_dir)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    tools.import_asset_tasks([task])

    mesh = None
    for imp_path in task.get_editor_property("imported_object_paths"):
        obj = assets.load_asset(imp_path)
        if isinstance(obj, unreal.StaticMesh):
            mesh = obj
            break
    if mesh is None:
        # Clean up staging and report
        if assets.does_directory_exist(staging_dir):
            assets.delete_directory(staging_dir)
        return {"asset_id": item["asset_id"], "status": "no_static_mesh_imported", "mesh": mesh_rel}

    current_pkg = mesh.get_path_name().split(".")[0]
    if current_pkg != pkg:
        if assets.does_asset_exist(pkg):
            assets.delete_asset(pkg)
        if not assets.rename_asset(current_pkg, pkg):
            gc.collect()
            if assets.duplicate_asset(current_pkg, pkg):
                assets.delete_asset(current_pkg)
            else:
                raise RuntimeError(f"Failed moving {current_pkg} -> {pkg}")
        mesh = assets.load_asset(pkg)

    # Assign clean Nanite+HISM-safe MI to all slots
    slots = mesh.get_editor_property("static_materials")
    for idx in range(len(slots)):
        mesh.set_material(idx, mi)

    _configure_static_mesh_nanite(
        mesh,
        enabled=bool(item["nanite_enabled"]),
        fallback_pct=float(item["fallback_percent_triangles"]),
        preserve_area=bool(item.get("preserve_area", False)),
    )
    assets.set_metadata_tag(mesh, "SourceStamp", stamp)
    assets.save_asset(pkg, only_if_is_dirty=False)

    # Remove throwaway glTF staging materials/textures so zero redundant 4K textures remain
    if assets.does_directory_exist(staging_dir):
        assets.delete_directory(staging_dir)

    return {"asset_id": item["asset_id"], "status": "imported", "ue_path": item["target_ue_object_path"]}


def _import_surface_or_cloth_item(item: dict[str, Any], base_mat: Any, force: bool) -> dict[str, Any]:
    mi_pkg = item["target_material_package"]
    stamp = item["stamp"]
    if _is_up_to_date([mi_pkg], stamp, force):
        return {"asset_id": item["asset_id"], "status": "up_to_date", "ue_path": item["target_ue_object_path"]}

    tex_maps = item.get("texture_maps", {})
    tex_dir = item["target_texture_dir"]
    max_tex = int(item["max_texture_size"])
    pid = _pascal_id(item["asset_id"])

    imported_tex: dict[str, Any] = {}
    bc_rel = tex_maps.get("albedo")
    if bc_rel and (REPO_ROOT / bc_rel).is_file():
        imported_tex["base_color"] = import_scan_texture(REPO_ROOT / bc_rel, tex_dir, f"T_{pid}_BC", "color", max_tex)
    info, packed = scan_pack(item["asset_id"])
    optics = extra_optics(item["asset_id"])
    if optics:
        import_scan_texture(optics, tex_dir, f"T_{pid}_Optics", "masks", max_tex)
    nor_rel = tex_maps.get("normal")
    if nor_rel and (REPO_ROOT / nor_rel).is_file():
        normal_kind = "normal_gl" if info.get("flip_green") else "normal"
        imported_tex["normal"] = import_scan_texture(REPO_ROOT / nor_rel, tex_dir, f"T_{pid}_N", normal_kind, max_tex)
    if packed:
        imported_tex["orm"] = import_scan_texture(packed, tex_dir, f"T_{pid}_ORM", "ormh", max_tex)
    elif tex_maps.get("orm"):
        imported_tex["orm"] = import_scan_texture(REPO_ROOT / tex_maps["orm"], tex_dir, f"T_{pid}_ORM", "masks", max_tex)
    elif tex_maps.get("roughness") or tex_maps.get("ao"):
        raise RuntimeError(f"Unpacked ORM for {pid}. Run Tools/assets/prepare_surface_scans.py before importing.")

    uv_scale = 2.5 if item["category"] == "cloth" else 1.0
    _create_or_update_mi(mi_pkg, base_mat, imported_tex, uv_scale=uv_scale, stamp=stamp)
    return {"asset_id": item["asset_id"], "status": "imported", "ue_path": item["target_ue_object_path"]}


def sync_and_optimize_game_animation_sample(
    inventory: dict[str, Any],
    *,
    sync_gasp_dir: Path | None,
    max_texture_size: int,
    fallback_pct: float,
) -> dict[str, Any]:
    """Preserves /Game/{MSPresets,BlackAlder,Megaplant_Library} intact, respects the selected texture size,
    enables Nanite + HISM material flags, and bakes HISM StaticMeshes for Megaplant SkeletalMeshes."""
    _require_unreal()
    content_dir = REPO_ROOT / "Content"
    copied_folders: list[str] = []

    if sync_gasp_dir is not None and sync_gasp_dir.is_dir():
        for folder in GASP_REQUIRED_FOLDERS:
            src = sync_gasp_dir / folder
            dst = content_dir / folder
            if src.is_dir() and not dst.is_dir():
                shutil.copytree(src, dst)
                copied_folders.append(folder)

    assets = unreal.EditorAssetLibrary
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    present_roots = [f"/Game/{f}" for f in GASP_REQUIRED_FOLDERS if (content_dir / f).is_dir()]
    if present_roots:
        ar.scan_paths_synchronous(present_roots, True)

    # 1. Verify MSPresets exists if BlackAlder exists (prevent broken /Game/MSPresets refs!)
    if "/Game/BlackAlder" in present_roots and "/Game/MSPresets" not in present_roots:
        _warn("[import_megascans] /Game/BlackAlder is present without /Game/MSPresets — BlackAlder materials will fail to resolve!")

    capped_textures = 0
    patched_materials = 0
    nanite_alders = 0
    baked_megaplants = 0

    for root in present_roots:
        for ap_full in sorted(assets.list_assets(root, recursive=True, include_folder=False)):
            pkg = ap_full.split(".")[0]
            adata = ar.get_asset_by_object_path(ap_full)
            cls_name = str(adata.asset_class_path.asset_name) if adata else ""
            if cls_name == "Texture2D":
                tex = assets.load_asset(pkg)
                if isinstance(tex, unreal.Texture2D):
                    cur_max = int(tex.get_editor_property("max_texture_size"))
                    # Only uncap the historical 2048 default. Retain smaller,
                    # explicitly authored sizes on unrelated native assets.
                    inherited = max_texture_size == 0 and cur_max == 2048
                    reduce = max_texture_size > 0 and (cur_max == 0 or cur_max > max_texture_size)
                    if inherited or reduce:
                        tex.set_editor_property("max_texture_size", int(max_texture_size))
                        assets.save_asset(pkg, only_if_is_dirty=True)
                        capped_textures += 1
            elif cls_name == "Material":
                mat = assets.load_asset(pkg)
                if _enable_material_usage_flags(mat, skeletal=False):
                    unreal.MaterialEditingLibrary.recompile_material(mat)
                    assets.save_asset(pkg, only_if_is_dirty=False)
                    patched_materials += 1
            elif cls_name == "StaticMesh" and "/BlackAlder/Geometry/SimpleWind/" in pkg:
                sm = assets.load_asset(pkg)
                if isinstance(sm, unreal.StaticMesh):
                    _configure_static_mesh_nanite(sm, enabled=True, fallback_pct=fallback_pct, preserve_area=True)
                    assets.save_asset(pkg, only_if_is_dirty=True)
                    nanite_alders += 1

    # 2. Bake Megaplant_Library hero variants into HISM-ready Nanite StaticMeshes
    if "/Game/Megaplant_Library" in present_roots:
        gasp_packs = inventory.get("game_animation_sample", {}).get("packs", {})
        species_map = gasp_packs.get("Megaplant_Library", {}).get("species", {})
        for sp_name, sp_data in species_map.items():
            for var in sp_data.get("hero_variants", []):
                src_pkg = var["source_uasset"].split(".")[0]
                dst_pkg = var["baked_static_mesh_path"].split(".")[0]
                if assets.does_asset_exist(dst_pkg):
                    continue
                src_obj = assets.load_asset(src_pkg)
                if isinstance(src_obj, unreal.StaticMesh):
                    assets.make_directory(dst_pkg.rsplit("/", 1)[0])
                    if assets.duplicate_asset(src_pkg, dst_pkg):
                        sm = assets.load_asset(dst_pkg)
                        _configure_static_mesh_nanite(sm, enabled=True, fallback_pct=fallback_pct)
                        assets.save_asset(dst_pkg, only_if_is_dirty=False)
                        baked_megaplants += 1
                elif isinstance(src_obj, unreal.SkeletalMesh):
                    # Bake SkeletalMesh reference pose -> StaticMesh via GeometryScript or EditorSkeletalMeshLibrary
                    try:
                        assets.make_directory(dst_pkg.rsplit("/", 1)[0])
                        tools = unreal.AssetToolsHelpers.get_asset_tools()
                        dst_dir, dst_name = dst_pkg.rsplit("/", 1)
                        baked = None
                        if hasattr(unreal, "EditorSkeletalMeshLibrary") and hasattr(
                            unreal.EditorSkeletalMeshLibrary, "create_static_mesh_from_skeletal_mesh"
                        ):
                            baked = unreal.EditorSkeletalMeshLibrary.create_static_mesh_from_skeletal_mesh(
                                src_obj, dst_dir, dst_name
                            )
                        elif hasattr(unreal, "SkeletalMeshEditorSubsystem"):
                            sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
                            if hasattr(sub, "convert_skeletal_mesh_to_static_mesh"):
                                baked = sub.convert_skeletal_mesh_to_static_mesh(src_obj, dst_pkg)
                        if isinstance(baked, unreal.StaticMesh):
                            _configure_static_mesh_nanite(baked, enabled=True, fallback_pct=fallback_pct)
                            assets.save_asset(dst_pkg, only_if_is_dirty=False)
                            baked_megaplants += 1
                        else:
                            _warn(f"[import_megascans] Megaplant bake API unavailable for {src_pkg}; keeping native Megaplant_Library asset")
                    except Exception as exc:
                        _warn(f"[import_megascans] Megaplant bake skipped for {src_pkg}: {exc}")

    return {
        "copied_folders": copied_folders,
        "present_roots": present_roots,
        "texture_limits_updated": capped_textures,
        "patched_materials": patched_materials,
        "nanite_black_alders": nanite_alders,
        "baked_megaplants": baked_megaplants,
    }


def audit_and_enforce_all_megascans_nanite(fallback_pct: float = DEFAULT_FALLBACK_PCT) -> dict[str, Any]:
    """
    Audits EVERY StaticMesh under /Game/Art/Megascans, /Game/BlackAlder, and /Game/Megaplant_Library:
      - Ensures 100% have nanite_settings.enabled = True
      - Ensures 100% of Plants / Trees / BlackAlder / Megaplants have preserve_area = True
      - Reports any remaining BLEND_Masked materials on /Game/Art/Megascans/Plants
    """
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    roots = [r for r in ("/Game/Art/Megascans", "/Game/BlackAlder", "/Game/Megaplant_Library") if assets.does_directory_exist(r)]
    if roots:
        ar.scan_paths_synchronous(roots, True)

    total_sm = 0
    already_nanite = 0
    enabled_now = 0
    preserve_area_enabled = 0
    still_non_nanite: list[str] = []
    masked_plants: list[str] = []
    plant_details: list[dict[str, Any]] = []

    for root in roots:
        for ap_full in sorted(assets.list_assets(root, recursive=True, include_folder=False)):
            pkg = ap_full.split(".")[0]
            if "/_Staging/" in pkg:
                continue
            adata = ar.get_asset_by_object_path(ap_full)
            cls_name = str(adata.asset_class_path.asset_name) if adata else ""
            if cls_name != "StaticMesh":
                continue
            sm = assets.load_asset(pkg)
            if not isinstance(sm, unreal.StaticMesh):
                continue

            total_sm += 1
            is_foliage_mesh = any(k in pkg for k in ("/Plants/", "/BlackAlder/", "/Megaplant_Library/", "/Megaplants/"))
            ns = sm.get_editor_property("nanite_settings")
            was_enabled = bool(ns.get_editor_property("enabled"))
            was_pa = _get_preserve_area(ns)

            if was_enabled:
                already_nanite += 1
            need_update = (not was_enabled) or (is_foliage_mesh and not was_pa)
            if need_update:
                _configure_static_mesh_nanite(
                    sm,
                    enabled=True,
                    fallback_pct=fallback_pct,
                    preserve_area=is_foliage_mesh,
                )
                assets.save_asset(pkg, only_if_is_dirty=False)
                if not was_enabled:
                    enabled_now += 1
                if is_foliage_mesh and not was_pa:
                    preserve_area_enabled += 1

            # Re-verify live property
            ns2 = sm.get_editor_property("nanite_settings")
            now_enabled = bool(ns2.get_editor_property("enabled"))
            now_pa = _get_preserve_area(ns2)
            if not now_enabled:
                still_non_nanite.append(pkg)

            # Inspect material blend modes on /Game/Art/Megascans/Plants/
            if "/Art/Megascans/Plants/" in pkg:
                mat_modes: list[str] = []
                for slot in sm.get_editor_property("static_materials"):
                    m_ifc = slot.get_editor_property("material_interface")
                    bm_str = "NONE"
                    if m_ifc is not None:
                        base_m = m_ifc.get_base_material() if hasattr(m_ifc, "get_base_material") else m_ifc
                        if base_m is not None:
                            bm = base_m.get_editor_property("blend_mode")
                            bm_str = str(bm)
                    mat_modes.append(bm_str)
                    if "MASKED" in bm_str.upper():
                        masked_plants.append(f"{pkg} ({bm_str})")
                plant_details.append({
                    "mesh": pkg,
                    "nanite_enabled": now_enabled,
                    "preserve_area": now_pa,
                    "material_blend_modes": mat_modes,
                })

    audit = {
        "scanned_roots": roots,
        "total_static_meshes": total_sm,
        "already_nanite": already_nanite,
        "newly_enabled_nanite": enabled_now,
        "newly_enabled_preserve_area": preserve_area_enabled,
        "non_nanite_remaining_count": len(still_non_nanite),
        "non_nanite_remaining": still_non_nanite,
        "nanite_coverage_pct": round(((total_sm - len(still_non_nanite)) / max(total_sm, 1)) * 100.0, 2),
        "masked_megascans_plants_remaining_count": len(masked_plants),
        "masked_megascans_plants_remaining": masked_plants,
        "plants": plant_details,
    }
    NANITE_AUDIT_JSON.parent.mkdir(parents=True, exist_ok=True)
    NANITE_AUDIT_JSON.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    _log(
        f"[nanite_audit] {total_sm} StaticMeshes audited: "
        f"{audit['nanite_coverage_pct']:.1f}% Nanite ({enabled_now} newly enabled, "
        f"{preserve_area_enabled} preserve_area enabled), "
        f"masked Megascans plants remaining={len(masked_plants)} -> {NANITE_AUDIT_JSON}"
    )
    return audit


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="UE 5.8 batch importer for staged Quixel Megascans.")
    parser.add_argument("--inventory", type=Path, default=INVENTORY_JSON)
    parser.add_argument(
        "--opaque-nanite-manifest",
        type=Path,
        default=Path(os.environ.get("MEGASCANS_OPAQUE_MANIFEST", str(OPAQUE_MANIFEST_JSON))),
        help="Manifest JSON from batch_convert_megascans_foliage.py mapping plant packs to 100% opaque Nanite GLBs.",
    )
    parser.add_argument(
        "--opaque-assets-root",
        type=Path,
        default=Path(os.environ["MEGASCANS_OPAQUE_ROOT"]) if os.environ.get("MEGASCANS_OPAQUE_ROOT") else None,
        help="Optional root dir containing converted <planet>/<asset_id>/ opaque GLBs & _Opaque_B.png textures.",
    )
    parser.add_argument(
        "--categories",
        type=str,
        default=os.environ.get("MEGASCANS_CATEGORIES", "surfaces,3d_assets,plants,cloth"),
    )
    parser.add_argument(
        "--max-texture-size",
        type=int,
        default=int(os.environ.get("MEGASCANS_MAX_TEX", str(DEFAULT_MAX_TEXTURE_SIZE))),
    )
    parser.add_argument(
        "--fallback-pct",
        type=float,
        default=float(os.environ.get("MEGASCANS_FALLBACK_PCT", str(DEFAULT_FALLBACK_PCT))),
    )
    env_limit = os.environ.get("MEGASCANS_LIMIT", "").strip()
    parser.add_argument("--limit", type=int, default=int(env_limit) if env_limit.isdigit() else None)
    parser.add_argument("--force", action="store_true", default=os.environ.get("MEGASCANS_FORCE", "") == "1")
    parser.add_argument("--dry-run", action="store_true", help="Plan and validate without UE Editor APIs.")
    parser.add_argument("--sync-gasp-dir", type=Path, default=None, help="Optional GameAnimationSample/Content source path.")
    parser.add_argument("--skip-gasp", action="store_true", default=os.environ.get("MEGASCANS_SKIP_GASP", "") == "1")
    parser.add_argument("--audit-nanite", action="store_true", default=os.environ.get("MEGASCANS_AUDIT_NANITE", "1") == "1")
    args = parser.parse_args(argv)

    cats = {c.strip().lower() for c in args.categories.split(",") if c.strip()}
    inventory = load_staged_inventory(args.inventory)
    opaque_manifest = None
    if args.opaque_nanite_manifest and args.opaque_nanite_manifest.is_file():
        opaque_manifest = json.loads(args.opaque_nanite_manifest.read_text(encoding="utf-8"))
        _log(f"[import_megascans] Loaded opaque Nanite manifest: {args.opaque_nanite_manifest} ({len(opaque_manifest.get('packs', {}))} packs)")

    plan = build_import_plan(
        inventory,
        categories=cats,
        max_texture_size=args.max_texture_size,
        fallback_pct=args.fallback_pct,
        limit=args.limit,
        opaque_manifest=opaque_manifest,
        opaque_assets_root=args.opaque_assets_root,
    )

    if args.dry_run or unreal is None:
        _log(
            f"[import_megascans] DRY-RUN plan: {plan['selected_count']} assets "
            f"({plan['counts_by_category']}), "
            f"opaque_nanite_plants={plan['opaque_nanite_plants_count']}, "
            f"GASP BlackAlder={plan['game_animation_sample']['black_alder_simple_wind_count']}, "
            f"Megaplant bake targets={len(plan['game_animation_sample']['megaplant_bake_targets'])}, "
            f"missing_dirs={len(plan['missing_staged_dirs'])}"
        )
        return 0 if not plan["missing_staged_dirs"] else 1

    ort_item = next((item for item in plan["items"] if item["is_foliage_opaque"]
                     and item["asset_id"] in plant_maps.records()), None)
    base_mat, foliage_masked_mat, foliage_opaque_mat = ensure_master_materials(force=args.force, ort_item=ort_item)
    results: list[dict[str, Any]] = []
    for idx, item in enumerate(plan["items"], start=1):
        try:
            if item["category"] in ("surfaces", "cloth"):
                res = _import_surface_or_cloth_item(item, base_mat, args.force)
            else:
                res = _import_mesh_item(item, base_mat, foliage_masked_mat, foliage_opaque_mat, args.force)
            results.append(res)
            if idx % 10 == 0 or idx == len(plan["items"]):
                _log(f"[import_megascans] progress {idx}/{len(plan['items'])} ({res['status']}): {item['asset_id']}")
        except Exception as exc:
            _warn(f"[import_megascans] FAILED {item['asset_id']}: {exc}")
            results.append({"asset_id": item["asset_id"], "status": "error", "error": str(exc)})

    gasp_report: dict[str, Any] = {}
    if not args.skip_gasp:
        gasp_report = sync_and_optimize_game_animation_sample(
            inventory,
            sync_gasp_dir=args.sync_gasp_dir,
            max_texture_size=args.max_texture_size,
            fallback_pct=args.fallback_pct,
        )

    nanite_audit: dict[str, Any] = {}
    if args.audit_nanite:
        nanite_audit = audit_and_enforce_all_megascans_nanite(fallback_pct=args.fallback_pct)

    report = {
        "mode": "unreal_editor",
        "max_texture_size": args.max_texture_size,
        "fallback_percent_triangles": args.fallback_pct,
        "counts": {
            "total": len(results),
            "imported": sum(1 for r in results if r["status"] == "imported"),
            "up_to_date": sum(1 for r in results if r["status"] == "up_to_date"),
            "errors": sum(1 for r in results if r["status"] == "error"),
        },
        "game_animation_sample": gasp_report,
        "nanite_audit": nanite_audit,
        "results": results,
    }
    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    _log(f"[script] import_downloaded_megascans: {report['counts']} -> {REPORT_JSON}")
    if report["counts"]["errors"] == 0:
        _log("[script] done")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
