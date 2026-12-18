"""Exports Epic's mannequin (mesh and skeleton) to FBX, for fitting other bodies to its skeleton
in Blender, and reports what the bundled animation blueprints expect of the character that
owns them. Runs inside the editor, without a window:

    UnrealEditor SpaceGame.uproject -Unattended -NullRHI -ExecutePythonScript=Tools/unreal/export_mannequin.py

Writes Intermediate/mannequin/SKM_Manny_Simple.fbx and logs "[mannequin] done" as its last act.
"""

import os

import unreal

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Intermediate", "mannequin")


def export_mesh(asset_path):
    mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
    if mesh is None:
        raise RuntimeError(f"{asset_path} is missing; copy the engine's template Characters content into Content/")
    os.makedirs(OUT, exist_ok=True)
    task = unreal.AssetExportTask()
    task.set_editor_property("object", mesh)
    task.set_editor_property("filename", os.path.join(OUT, asset_path.split("/")[-1] + ".fbx"))
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_identical", True)
    task.set_editor_property("prompt", False)
    options = unreal.FbxExportOption()
    options.set_editor_property("level_of_detail", False)
    options.set_editor_property("vertex_color", False)
    task.set_editor_property("options", options)
    if not unreal.Exporter.run_asset_export_task(task):
        raise RuntimeError(f"could not export {asset_path}")
    skeleton = mesh.get_editor_property("skeleton")
    unreal.log(f"[mannequin] exported {asset_path} (skeleton {skeleton.get_path_name()}) to {task.get_editor_property('filename')}")


def describe_blueprint(asset_path):
    blueprint = unreal.EditorAssetLibrary.load_asset(asset_path)
    if blueprint is None:
        unreal.log(f"[mannequin] {asset_path}: does not load")
        return
    generated = blueprint.generated_class() if hasattr(blueprint, "generated_class") else None
    parent = unreal.BlueprintEditorLibrary.get_blueprint_parent_class(blueprint) if hasattr(unreal, "BlueprintEditorLibrary") else None
    unreal.log(f"[mannequin] {asset_path}: class {generated.get_name() if generated else '?'}, parent {parent.get_name() if parent else '?'}")
    if generated:
        default = unreal.get_default_object(generated)
        names = [name for name in dir(default) if not name.startswith("_") and name[0].islower()]
        own = [name for name in names if name not in dir(unreal.AnimInstance)]
        unreal.log(f"[mannequin]     variables: {', '.join(own[:40])}")


def main():
    export_mesh("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
    for path in ("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed",
                 "/Game/Variant_Shooter/Anims/ABP_TP_Rifle", "/Game/Variant_Shooter/Anims/ABP_TP_Pistol",
                 "/Game/Variant_Shooter/Anims/ABP_FP_Weapon", "/Game/Variant_Shooter/Anims/ABP_FP_Pistol"):
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            describe_blueprint(path)
        else:
            unreal.log(f"[mannequin] {path}: not in the project")
    for path in unreal.EditorAssetLibrary.list_assets("/Game/Weapons", recursive=True):
        asset = unreal.EditorAssetLibrary.load_asset(path.split(".")[0])
        unreal.log(f"[mannequin] weapon asset {path.split('.')[0]}: {type(asset).__name__}")
    unreal.log("[mannequin] done")


try:
    main()
except Exception as error:
    unreal.log_error(f"[mannequin] failed: {error}")
    raise
