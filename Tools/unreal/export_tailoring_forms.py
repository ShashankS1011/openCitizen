"""Export the project's existing MetaHuman bind poses for made-to-measure garments.

Run with UnrealEditor -vulkan -RenderOffScreen -ExecutePythonScript. FBX in UE 5.8
allocates a skin buffer even with materials disabled, so do not use -nullrhi.
This reads the assembled
characters without modifying them. The FBX files stay in the art workspace.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import unreal


HERE = Path(__file__).resolve().parent
FORMS = HERE.parents[1] / "SourceAssets/reference/tailoring"
HEROES = ("pilot", "guard", "dock_master", "engineer", "colonist", "medbay_medic",
          "merchant", "trader", "meridian_citizen_a", "officer", "senate_aide", "mechanic")
CROWD = ("AverageMale", "AverageFemale", "HeavysetMale", "HeavysetFemale",
         "ShortMale", "ShortFemale", "TallMale", "TallFemale")


def materials(mesh):
    result = {}
    for slot in mesh.get_editor_property("materials"):
        asset = slot.get_editor_property("material_interface")
        ancestry = []
        while asset:
            ancestry.append(asset.get_path_name())
            if not isinstance(asset, unreal.MaterialInstance):
                break
            asset = asset.get_editor_property("parent")
        result[str(slot.get_editor_property("material_slot_name"))] = ancestry
    return result


def main():
    spec = importlib.util.spec_from_file_location("mannequin_export", HERE / "export_metahuman_mannequin_and_cloth.py")
    mannequin = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mannequin)
    FORMS.mkdir(parents=True, exist_ok=True)
    manifest = {}
    paths = [(name, f"/Game/MetaHumans/MHC_{name}", name) for name in HEROES]
    paths += [(name, f"/MetaHumanCrowdContent/Characters/Assembled/{name}_Head01", f"{name}_Head01") for name in CROWD]
    # Plugin assets can be loaded before the Asset Registry has indexed them
    # in an unattended session. The game and this exporter resolve the same
    # assembled mesh by its fully qualified object path.
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(
        ["/MetaHumanCrowdContent/Characters/Assembled"], force_rescan=True)
    for label, folder, character in paths:
        form = {}
        for part in ("Body", "Face"):
            package = f"{folder}/{part}/SKM_MHC_{character}_{part}Mesh"
            if label == "TallFemale":
                package = package.replace(f"/SKM_MHC_{character}_", "/SKM_MHC_TallFemale_head01_")
            mesh = unreal.load_object(None, package + "." + package.rsplit("/", 1)[-1])
            if not mesh:
                unreal.log_warning(f"[Tailor] Skipping unavailable {package}")
                continue
            dst = FORMS / f"{label}_{part}.fbx"
            if not (dst.is_file() and dst.stat().st_size > 20000) and not mannequin._export_asset_task(mesh, dst):
                raise RuntimeError(f"Failed to export {package}")
            form[part] = {"package": package, "skeleton": mesh.get_editor_property("skeleton").get_path_name(),
                          "fbx": dst.name, "materials": materials(mesh)}
            unreal.log(f"[Tailor] {label} {part} exported {dst.stat().st_size} bytes")
        if len(form) == 2:
            manifest[label] = form
    (FORMS / "forms.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")
    if not all(name in manifest for name in ("pilot", "guard", "mechanic")):
        raise RuntimeError("Incomplete tailoring references")
    unreal.log(f"[Tailor] Exported {len(manifest)} bind poses")


if __name__ == "__main__":
    main()
