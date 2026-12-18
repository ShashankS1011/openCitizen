"""Build a separate close-range head from an existing local character.

Run one role per Editor process with -PortraitRole=pilot [-PortraitQuality=High].
All products and common resources are separate from the wardrobe, standard
cast and editable source. No external service is used. The report in
Saved/PortraitTests describes the actual output, including the groom bindings.
"""

import json
from pathlib import Path
import re
import time

import unreal


def option(key, default):
    match = re.search(rf"(?:^|\s)-{key}=(\w+)\b", unreal.SystemLibrary.get_command_line(), re.I)
    return match.group(1) if match else default


def log(text):
    unreal.log("[portrait] " + text)


def mesh_info(pkg):
    mesh = unreal.EditorAssetLibrary.load_asset(pkg)
    if not mesh:
        raise RuntimeError(f"No skeletal mesh at {pkg}")
    editor = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    counts = [editor.get_num_verts(mesh, i) for i in range(editor.get_lod_count(mesh))]
    slots = []
    for slot in mesh.get_editor_property("materials"):
        mat = slot.get_editor_property("material_interface")
        slots.append({
            "slot": str(slot.get_editor_property("material_slot_name")),
            "material": mat.get_path_name() if mat else None,
        })
    log(f"{mesh.get_name()} vertices {counts} materials {len(slots)}")
    return {"vertices": counts, "materials": slots}


def build():
    role = option("PortraitRole", "pilot")
    quality = option("PortraitQuality", "High")
    if quality not in {"High", "Cinematic"}:
        raise ValueError(f"Unknown portrait quality {quality}")
    content = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()))
    standard = json.loads((content/"MetaHumans/cast.json").read_text())["roles"][role]
    if not standard.get("built"):
        raise ValueError(f"{role} needs an assembled base for comparison")
    editor = unreal.EditorAssetLibrary
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    subsystem = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
    name = f"MHC_{role}"
    author = f"/Game/Characters/MetaHumans/{name}"
    source = content/"Characters"/"MetaHumans"/f"{name}.uasset"
    root = f"/Game/Portraits/{quality}"
    target = f"{root}/{name}"
    bp = f"{target}/BP_{name}"
    log(f"{role} {quality} source {author} output {target}")
    mtime = source.stat().st_mtime_ns
    if not editor.does_asset_exist(bp):
        character = editor.load_asset(author)
        if not character or not subsystem.try_add_object_to_edit(character):
            raise RuntimeError(f"Unavailable character {author}")
        start = time.monotonic()
        try:
            try:
                unreal.SpaceMetaHumanBuilder.assemble_local_meta_human(
                    character, root, name, f"{root}/Common", quality)
            except RuntimeError as exc:
                # The Python bridge also reports graph migration warnings.
                # Only accept a complete saved blueprint, face and hair below.
                log(f"Build diagnostic {exc!s}"[:360])
            for folder in (target, f"{root}/Common"):
                if editor.does_directory_exist(folder):
                    try:
                        editor.save_directory(folder, only_if_is_dirty=True, recursive=True)
                    except RuntimeError as exc:
                        log(f"Asset save diagnostic {exc!s}"[:360])
        finally:
            if subsystem.is_object_added_for_editing(character):
                subsystem.remove_object_to_edit(character)
        log(f"Assembly took {time.monotonic()-start:.2f}s")
    if source.stat().st_mtime_ns != mtime:
        raise RuntimeError("Author timestamp changed")
    registry.scan_paths_synchronous([target])
    if not editor.does_asset_exist(bp):
        raise RuntimeError(f"Missing {bp}")
    parts = json.loads(unreal.SpaceMetaHumanBuilder.describe_blueprint_parts_json(bp))
    for key in ("face", "body"):
        if not parts[key].startswith(target+"/") or not editor.does_asset_exist(parts[key]):
            raise RuntimeError(f"No separate {key} in {target}")
    for groom in parts["grooms"]:
        if not all(groom.get(k) and editor.does_asset_exist(groom[k]) for k in ("groom", "binding")):
            raise RuntimeError(f"Unbound groom {groom['name']}")
    report = {
        "role": role, "quality": quality, "blueprint": bp,
        "standard": mesh_info(standard["face"]), "portrait": mesh_info(parts["face"]),
        "body": mesh_info(parts["body"]), "parts": parts,
    }
    directory = content.parent/"Saved"/"PortraitTests"
    directory.mkdir(parents=True, exist_ok=True)
    output = directory/f"{role}_{quality}.json"
    output.write_text(json.dumps(report, indent=2) + "\n")
    log(f"Validated {role} {quality} with {len(parts['grooms'])} bound grooms, saved {output.name}")


if __name__ == "__main__":
    build()
