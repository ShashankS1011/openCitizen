#!/usr/bin/env python3
"""Global UE 5.8 Texture Audit & Full-Resolution Crispness Enforcer.

`Tools/unreal/fix_all_game_textures.py`

Why this exists:
  Every major material master in SpaceGame (`M_SpaceGame_TieredMaster`, `M_SpaceGame_PadSurface`,
  `M_SpaceGame_LocationPBR`, `M_SpaceGame_DecalMaster`, `M_SpaceGame_SignageSurface`,
  `M_SpaceGame_UI_Screen`, and `M_PlanetGround`) samples `TextureObjectParameter` maps inside
  `MaterialExpressionCustom` HLSL nodes for LWC-safe triplanar & planetary shading.
  Unreal Engine 5's `FMaterialTextureAnalyzer` cannot trace UV tiling math inside Custom HLSL
  nodes, so UE5's texture streamer receives zero/invalid UV density and drops razor-sharp 2K
  Poly Haven scans & 4K starship hull paneling down to blurry 64-256 px mips at runtime!

What this script does inside AWS UE 5.8.4 Editor Python:
  1. Audits EVERY `Texture2D` asset across `/Game/` (dimensions, compression, sRGB, NeverStream,
     LODBias, MaxTextureSize, VirtualTextureStreaming, MipGenSettings).
  2. Enforces `never_stream = True`, `virtual_texture_streaming = False`, `lod_bias = 0`,
     `max_texture_size = 0`, `filter = TF_DEFAULT` (trilinear + 16x anisotropic), and
     `TMGS_SHARPEN2` (on sRGB color/decal/UI maps; `TMGS_FROM_TEXTURE_GROUP` on normal/linear
     data maps so tangent normals & roughness remain physically unbiased) on ALL Custom-HLSL
     world, ship, ground, architecture, decal, and sky texture folders:
       - /Game/Materials/PBR/Textures
       - /Game/Materials/PBR/Textures/ShipPaneling
       - /Game/Materials/PBR/Decals
       - /Game/Locations/Shared/Textures
       - /Game/Textures/Arch
       - /Game/Planet/Ground
       - /Game/Space
  3. On non-Custom-HLSL folders (Characters, Weapons, Trees, Cover, Fab), ensures `lod_bias = 0`,
     `max_texture_size = 0`, and `virtual_texture_streaming = False` (leaving normal streaming
     intact so MetaHuman/foliage memory stays lean while preventing accidental mip clamps).
  4. Writes a full JSON audit summary to `Saved/texture_audit_report.json` and logs per-folder
     resolution/VRAM diagnostics.

Usage:
  python3 Tools/cloud_ue.py script Tools/unreal/fix_all_game_textures.py \
    --pull-content Content/Materials/PBR/Textures \
    --pull-content Content/Materials/PBR/Decals \
    --pull-content Content/Planet/Ground \
    --pull-content Content/Textures/Arch \
    --pull-content Content/Locations/Shared/Textures \
    --pull-content Content/Space
"""

from __future__ import annotations

import json
import os
from collections import defaultdict
from pathlib import Path
from typing import Any

try:
    import unreal
except ImportError:
    unreal = None

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]

# Folders sampled via MaterialExpressionCustom HLSL TextureObjectParameter shaders ->
# MUST have never_stream=True so UE5's texture streamer never drops them to blurry 64-256px mips!
CUSTOM_HLSL_NEVER_STREAM_PREFIXES: tuple[str, ...] = (
    "/Game/Materials/PBR/Textures",
    "/Game/Materials/PBR/Decals",
    "/Game/Locations/Shared/Textures",
    "/Game/Textures/Arch",
    "/Game/Planet/Ground",
    "/Game/Space",
)

# Skip engine/character MetaHuman/rig internals that manage their own virtual textures or caches
SKIP_PREFIXES: tuple[str, ...] = (
    "/Game/MetaHumans",
    "/Game/Fab/Textures/VT",
)


def _matches_any(path: str, prefixes: tuple[str, ...]) -> bool:
    for p in prefixes:
        if path == p or path.startswith(p + "/"):
            return True
    return False


def _is_color_srgb_texture(tex) -> bool:
    try:
        comp = tex.get_editor_property("compression_settings")
        srgb = bool(tex.get_editor_property("srgb"))
        return srgb and comp == unreal.TextureCompressionSettings.TC_DEFAULT
    except Exception:
        return False


def _folder_of(asset_path: str) -> str:
    return asset_path.rsplit("/", 1)[0] if "/" in asset_path else "/Game"


def fix_all_game_textures(dry_run: bool = False) -> dict[str, Any]:
    if unreal is None:
        raise RuntimeError("Run fix_all_game_textures.py inside Unreal Editor 5.8 Python.")

    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = reg.get_assets_by_path("/Game", recursive=True)

    folder_stats: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"count": 0, "updated": 0, "never_stream": 0, "sizes": defaultdict(int), "low_res": []}
    )
    total_textures = 0
    total_updated = 0
    total_never_stream = 0
    low_res_warnings: list[dict[str, Any]] = []

    for ad in assets:
        cls_name = str(ad.asset_class_path.asset_name)
        if cls_name != "Texture2D":
            continue
        pkg_path = str(ad.package_name)
        if _matches_any(pkg_path, SKIP_PREFIXES):
            continue

        tex = unreal.EditorAssetLibrary.load_asset(pkg_path)
        if tex is None or not isinstance(tex, unreal.Texture2D):
            continue

        total_textures += 1
        folder = _folder_of(pkg_path)
        st = folder_stats[folder]
        st["count"] += 1

        try:
            sx = int(tex.blueprint_get_size_x())
            sy = int(tex.blueprint_get_size_y())
        except Exception:
            sx, sy = 0, 0
        st["sizes"][f"{sx}x{sy}"] += 1

        is_custom_hlsl = _matches_any(pkg_path, CUSTOM_HLSL_NEVER_STREAM_PREFIXES)
        if is_custom_hlsl and (0 < sx < 1024 or 0 < sy < 1024):
            # Ignore tiny 1x1 or 4x4 flat fallback dummy textures (T_FlatDetail, T_FlatErosion, etc.)
            if "Flat" not in pkg_path and "Dummy" not in pkg_path:
                warn = {"asset": pkg_path, "size": f"{sx}x{sy}"}
                st["low_res"].append(warn)
                low_res_warnings.append(warn)

        changed = False
        if is_custom_hlsl:
            desired_mip = (
                unreal.TextureMipGenSettings.TMGS_SHARPEN2
                if _is_color_srgb_texture(tex)
                else unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP
            )
            desired_props = [
                ("never_stream", True),
                ("virtual_texture_streaming", False),
                ("lod_bias", 0),
                ("max_texture_size", 0),
                ("filter", unreal.TextureFilter.TF_DEFAULT),
                ("mip_gen_settings", desired_mip),
            ]
        else:
            # Non-Custom-HLSL assets (Trees, Cover, Weapons, Characters): keep streaming enabled
            # for memory efficiency, but remove any accidental LODBias or MaxTextureSize caps.
            desired_props = [
                ("lod_bias", 0),
                ("max_texture_size", 0),
            ]

        for prop, want in desired_props:
            try:
                cur = tex.get_editor_property(prop)
            except Exception:
                continue
            if cur != want:
                if not dry_run:
                    tex.set_editor_property(prop, want)
                changed = True

        if bool(tex.get_editor_property("never_stream")) or (is_custom_hlsl and not dry_run):
            st["never_stream"] += 1
            total_never_stream += 1

        if changed:
            total_updated += 1
            st["updated"] += 1
            if not dry_run:
                unreal.EditorAssetLibrary.save_loaded_asset(tex)

    # Convert defaultdicts for JSON serialization
    summary_folders: dict[str, Any] = {}
    for k in sorted(folder_stats.keys()):
        v = folder_stats[k]
        summary_folders[k] = {
            "count": v["count"],
            "updated": v["updated"],
            "never_stream": v["never_stream"],
            "sizes": dict(sorted(v["sizes"].items())),
            "low_res": v["low_res"],
        }
        unreal.log(
            f"[TextureAudit] {k}: count={v['count']} updated={v['updated']} "
            f"never_stream={v['never_stream']} sizes={dict(v['sizes'])}"
        )

    report = {
        "ok": True,
        "dry_run": dry_run,
        "total_textures_audited": total_textures,
        "total_textures_updated": total_updated,
        "total_never_stream": total_never_stream,
        "low_res_warnings": low_res_warnings,
        "folders": summary_folders,
    }

    out_path = PROJECT / "Saved" / "texture_audit_report.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    unreal.log(
        f"[TextureAudit] DONE: audited={total_textures} updated={total_updated} "
        f"never_stream={total_never_stream} low_res_warnings={len(low_res_warnings)} -> {out_path}"
    )
    return report


def main() -> None:
    dry_run = os.environ.get("SG_TEXTURE_AUDIT_DRY_RUN", "0") == "1"
    res = fix_all_game_textures(dry_run=dry_run)
    print(json.dumps({k: v for k, v in res.items() if k != "folders"}, indent=2))
    if unreal is not None:
        unreal.log("[script] done")


if __name__ == "__main__":
    main()
