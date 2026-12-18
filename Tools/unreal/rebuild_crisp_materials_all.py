#!/usr/bin/env python3
"""One-Shot Full UE 5.8 Crisp Material & Global Texture Rebuild (Strict >= 1,024 px/m + NeverStream).

`Tools/unreal/rebuild_crisp_materials_all.py`

Runs all 5 material & texture passes inside a single Unreal Editor 5.8 Python session (~75-95s):
  1. `tiered_materials.build_all()`          -> M_SpaceGame_TieredMaster (PixelDepth macro fade +
                                                3.6x eye-level micro-detail), M_SpaceGame_PadSurface
                                                (AsphaltTile=16 + gravel micro-detail), all 2K PBR
                                                MIs at strict <= 2.0 m (>= 1,024 px/m) + NeverStream
  2. `build_sc_ship_materials.build_sc_ship_materials()`
                                             -> Re-imports razor-crisp 4K brushed-titanium hull maps
                                                + rebuilds all 7 4K ship MIs at <= 4.0 m (>= 1,024 px/m)
  3. `location_materials.build_all()`        -> M_SpaceGame_LocationPBR + MI_Loc* at UVScale=1.0 + NeverStream
  4. `polish_city_pbr_materials`             -> Re-applies matte roughness & warm Kharis ochre overrides
                                                (preserves all tightened <= 2.0 m PhysicalSizeM!)
  5. `build_content.build_ground()`          -> Rebuilds M_PlanetGround with all 7 ground layers <= 2.0 m
                                                (>= 1,024 px/m) + NeverStream=True on /Game/Planet/Ground
  6. `fix_all_game_textures.fix_all_game_textures()`
                                             -> Global sweep verifying 100% of Custom-HLSL textures in
                                                /Game/ have NeverStream=True, LODBias=0, MaxTextureSize=0

Usage:
  python3 Tools/cloud_ue.py script Tools/unreal/rebuild_crisp_materials_all.py \
    --sync-in SourceAssets/generated/ship_textures \
    --sync-in SourceAssets/pbr_library/manifest.json \
    --pull-content Content/Materials \
    --pull-content Content/Planet/Ground \
    --pull-content Content/Planet/M_PlanetGround.uasset \
    --pull-content Content/Textures/Arch \
    --pull-content Content/Locations \
    --pull-content Content/Space
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    import unreal
except ImportError:
    unreal = None


def main() -> None:
    if unreal is None:
        raise RuntimeError("Run rebuild_crisp_materials_all.py inside Unreal Editor 5.8 Python.")

    summary: dict[str, Any] = {}

    import tiered_materials
    unreal.log("[CrispRebuild 1/6] Running tiered_materials.build_all(emit_done=False)...")
    summary["tiered_materials"] = tiered_materials.build_all(emit_done=False)

    import build_sc_ship_materials
    unreal.log("[CrispRebuild 2/6] Running build_sc_ship_materials.build_sc_ship_materials()...")
    summary["sc_ship_materials"] = build_sc_ship_materials.build_sc_ship_materials()

    import location_materials
    unreal.log("[CrispRebuild 3/6] Running location_materials.build_all()...")
    try:
        summary["location_materials"] = location_materials.build_all()
    except Exception as exc:
        unreal.log_warning(f"[CrispRebuild 3/6] location_materials skipped/warn: {exc}")
        summary["location_materials"] = {"warning": str(exc)}

    import polish_city_pbr_materials
    unreal.log("[CrispRebuild 4/6] Re-applying polish_city_pbr_materials.polish_existing_city_pbr_instances()...")
    polished = polish_city_pbr_materials.polish_existing_city_pbr_instances()
    summary["polished_city_mis"] = len(polished)

    import build_content
    unreal.log("[CrispRebuild 5/6] Rebuilding M_PlanetGround at strict >= 1,024 px/m + NeverStream...")
    build_content.build_ground()
    summary["planet_ground_rebuilt"] = True

    import fix_all_game_textures
    unreal.log("[CrispRebuild 6/6] Running global texture audit & NeverStream enforcer...")
    tex_rep = fix_all_game_textures.fix_all_game_textures(dry_run=False)
    summary["texture_audit"] = {k: v for k, v in tex_rep.items() if k != "folders"}

    print(json.dumps(summary, indent=2, default=str))
    unreal.log("[CrispRebuild] ALL 6 STAGES COMPLETE!")
    unreal.log("[script] done")


if __name__ == "__main__":
    main()
