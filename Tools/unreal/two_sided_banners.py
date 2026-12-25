"""The banners of Port Meridian's pylons are one sheet of cloth and vanished from behind: their cloth is drawn from both sides now.

    Check without an editor: python3 Tools/unreal/two_sided_banners.py
    In the editor:           -ExecutePythonScript=.../Tools/unreal/two_sided_banners.py

Only the cloth's slot changes. The old package is copied to Saved/BannersBefore first; copy it back to undo.
"""
from pathlib import Path
import shutil

MESH = "/Game/Art/Modular/MicroKitHighSociety/SM_mkhs_ceremonial_banner_pylon_6m"
CLOTH = "/Game/Materials/PBR/Instances/MI_PBR_CanvasTarp"
BOTH = CLOTH + "_BothSides"


def run_editor(ue):
    lib = ue.EditorAssetLibrary
    mesh, cloth = lib.load_asset(MESH), lib.load_asset(CLOTH)
    if not mesh or not cloth:
        raise RuntimeError("Not installed: " + (MESH if not mesh else CLOTH))
    if lib.does_asset_exist(BOTH):
        both = lib.load_asset(BOTH)
    else:
        folder, name = BOTH.rsplit("/", 1)
        both = ue.AssetToolsHelpers.get_asset_tools().create_asset(
            name, folder, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    ue.MaterialEditingLibrary.set_material_instance_parent(both, cloth)
    over = both.get_editor_property("base_property_overrides")
    over.set_editor_property("override_two_sided", True)
    over.set_editor_property("two_sided", True)
    both.set_editor_property("base_property_overrides", over)
    ue.MaterialEditingLibrary.update_material_instance(both)
    if not both.get_editor_property("base_property_overrides").get_editor_property("two_sided"):
        raise RuntimeError("The cloth stayed one-sided")
    if not lib.save_asset(BOTH, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + BOTH)
    slots = [i for i, s in enumerate(mesh.get_editor_property("static_materials"))
             if s.get_editor_property("material_interface") in (cloth, both)]
    if len(slots) != 1:
        raise RuntimeError(f"Expected one slot of cloth, found {len(slots)}")
    if mesh.get_material(slots[0]) == both:
        ue.log("[banners] current")
        return
    full = ue.Paths.convert_relative_path_to_full
    package = (Path(full(ue.Paths.project_content_dir())) / MESH.replace("/Game/", "")).with_suffix(".uasset")
    before = Path(full(ue.Paths.project_saved_dir())) / "BannersBefore"
    before.mkdir(parents=True, exist_ok=True)
    if not (before / package.name).exists():
        shutil.copy2(package, before / package.name)
    mesh.set_material(slots[0], both)
    if not lib.save_asset(MESH, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + MESH)
    ue.log(f"[banners] slot {slots[0]} is drawn from both sides")


if __name__ == "__main__":
    try:
        import unreal
    except ImportError:
        print("ok", MESH.rsplit("/", 1)[1])
    else:
        run_editor(unreal)
