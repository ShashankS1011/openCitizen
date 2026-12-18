#!/usr/bin/env python3
"""Re-imports ONLY the 4 Tier-3 upgraded hero eye-level street prop GLBs into UE 5.8.4.

`Tools/unreal/import_tier3_eye_level_props.py`

Uses the canonical `import_modular_kits` multi-material + Nanite + collision pipeline
(`_import_kit_ue` with `parts` filtered strictly to the 4 upgraded hero props and `force=True`)
plus `polish_city_pbr_materials.fix_city_nanite_translucent_meshes` if any glass slot exists.

Usage:
  python3 Tools/cloud_ue.py script Tools/unreal/import_tier3_eye_level_props.py \
    --sync-in SourceAssets/generated/loc_kit/micro_kit_frontier/mkf_civic_planter_bench_4m.glb \
    --sync-in SourceAssets/generated/loc_kit/micro_kit/mk_deck_strobe_bollard.glb \
    --sync-in SourceAssets/generated/loc_kit/micro_kit_hangar_armory/mkh_deployable_cover_barricade.glb \
    --sync-in SourceAssets/generated/loc_kit/micro_kit_underworld_grunge/mku_battered_concrete_bollard_row_4m.glb \
    --pull-content Content/Art/Modular/MicroKitFrontier \
    --pull-content Content/Art/Modular/MicroKit \
    --pull-content Content/Art/Modular/MicroKitHangarArmory \
    --pull-content Content/Art/Modular/MicroKitUnderworldGrunge
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    import unreal
except ImportError:
    unreal = None

TARGET_PART_IDS = {
    "mkf_civic_planter_bench_4m",
    "mk_deck_strobe_bollard",
    "mkh_deployable_cover_barricade",
    "mku_battered_concrete_bollard_row_4m",
}


def main() -> None:
    if unreal is None:
        raise RuntimeError("Run import_tier3_eye_level_props.py inside Unreal Editor 5.8 Python.")

    import import_modular_kits as imk
    import polish_city_pbr_materials as pcpm

    reg = imk.load_registry()
    imported_kits = []
    imported_total = 0

    for kit in reg.get("modular_kits", []):
        matching = [p for p in kit.get("parts", []) if p.get("id") in TARGET_PART_IDS]
        if not matching:
            continue
        sub_kit = dict(kit)
        sub_kit["parts"] = matching
        res = imk._import_kit_ue(sub_kit, fallback_pct=imk.DEFAULT_NANITE_FALLBACK_PCT, force=True)
        imported_kits.append(res)
        imported_total += int(res.get("imported", 0))

    # Ensure none of the 4 Nanite Tier-3 meshes hold translucent MI_PBR_Glass_Tinted (remap to Nanite-native opaque glazing!)
    curtain_mi = unreal.EditorAssetLibrary.load_asset(pcpm.MI_ARCH_GLASS_CURTAINWALL)
    if curtain_mi is not None:
        remapped_glass = 0
        for kit in reg.get("modular_kits", []):
            ue_folder = kit.get("ue_content_folder", "")
            for p in kit.get("parts", []):
                pid = p.get("id", "")
                if pid not in TARGET_PART_IDS:
                    continue
                mesh_path = f"{ue_folder}/SM_{pid}"
                mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
                if not isinstance(mesh, unreal.StaticMesh):
                    continue
                mats = mesh.get_editor_property("static_materials")
                changed = False
                for idx, sm in enumerate(mats):
                    mi = sm.get_editor_property("material_interface")
                    if mi is not None and mi.get_name() in pcpm.TRANSLUCENT_GLASS_MI_NAMES:
                        mesh.set_material(idx, curtain_mi)
                        changed = True
                        remapped_glass += 1
                if changed:
                    unreal.EditorAssetLibrary.save_asset(mesh_path, only_if_is_dirty=False)
        unreal.log(f"[Tier3Import] Remapped {remapped_glass} translucent glass slot(s) to Nanite-native MI_PBR_ArchGlass_CurtainWall.")

    print(json.dumps({"ok": imported_total == len(TARGET_PART_IDS), "imported": imported_total, "kits": imported_kits}, indent=2))
    unreal.log(f"[Tier3Import] Re-imported {imported_total}/{len(TARGET_PART_IDS)} Tier-3 hero eye-level props!")
    unreal.log("[script] done")


if __name__ == "__main__":
    main()
