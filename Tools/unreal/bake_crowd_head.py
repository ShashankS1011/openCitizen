"""Staged UE 5.8 editor probe for one *exact* high quality Crowd Sample source.
Default mode reads a staging assembly and exports comparison data to Saved.
-CreateFaceStudy21 explicitly allows creating a new isolated High assembly.
No plugin saves, material edits, rebinding, production asset creation, or downloads.
"""

from hashlib import sha256
import json
from pathlib import Path
import re

import unreal


def package(asset):
    return str(asset.get_path_name()).split(".", 1)[0]


def file_digest(path):
    h = sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def get(obj, key):
    try:
        return obj.get_editor_property(key)
    except Exception:
        return None


def source_png(texture, outpath):
    # UE's exporter uses the uncooked source texture, no viewport or resampling.
    task = unreal.AssetExportTask()
    task.object = texture
    task.filename = str(outpath)
    task.automated = True
    task.prompt = False
    task.replace_identical = True
    task.exporter = unreal.TextureExporterPNG()
    if not unreal.Exporter.run_asset_export_task(task) or not outpath.is_file():
        raise RuntimeError(f"Cannot inspect pixels of {package(texture)}")
    return {"file": outpath.name, "sha256": file_digest(outpath)}


def export(slot, prefix, folder):
    shader = unreal.MaterialEditingLibrary
    switches = {
        str(k): shader.get_material_instance_static_switch_parameter_value(slot, k)
        for k in shader.get_static_switch_parameter_names(slot)
        if re.search(r"micro|scalable|baked|virtual|animat", str(k), re.I)
    }
    keys = {str(k).casefold(): k for k in shader.get_texture_parameter_names(slot)}
    maps = {}
    for key, label in [("BC", "Basecolor"), ("N", "Normal"), ("SRMF", "SRMF"), ("Scatter", "Scatter")]:
        candidates = []
        for suffix in [" VT", ""]:
            param = keys.get((label + " Baked" + suffix).casefold())
            if not param:
                continue
            tex = shader.get_material_instance_texture_parameter_value(slot, param)
            if tex and package(tex).startswith(prefix + "/Face/"):
                candidates.append((str(param), tex))
        if len(candidates) != 1:
            raise RuntimeError(f"{prefix}: ambiguous skin {label} candidates {candidates}")
        name, texture = candidates[0]
        data = {
            "package": package(texture),
            "parameter": name,
            "size": [texture.blueprint_get_size_x(), texture.blueprint_get_size_y()],
        }
        for attr in (
            "compression_settings",
            "lod_group",
            "lod_bias",
            "max_texture_size",
            "srgb",
            "flip_green_channel",
            "virtual_texture_streaming",
        ):
            v = get(texture, attr)
            data[attr] = v if isinstance(v, (int, float, bool)) or v is None else str(v)
        data.update(source_png(texture, folder / (key + ".png")))
        maps[key] = data
    return {"slot": package(slot), "static_switch": switches, "maps": maps}


def source_slot(prefix):
    asset = unreal.EditorAssetLibrary
    # Crowd legacy names the highest assembled face 0. High uses 1.
    # Resolve only the expected top material in the donor assembly.
    skin_lod = "1" if prefix.startswith("/Game/FaceStudy21/") else "0"
    names = [
        p
        for p in asset.list_assets(prefix + "/Face", recursive=True, include_folder=False)
        if re.fullmatch(
            rf"MI_Face_Skin_Baked_LOD{skin_lod}(?:_VT)?", p.rsplit("/", 1)[-1].split(".", 1)[0], re.I
        )
    ]
    if len(names) != 1:
        raise RuntimeError(f"Need one LOD{skin_lod} skin for {prefix}, found {names}")
    mat = asset.load_asset(names[0])
    if not isinstance(mat, unreal.MaterialInstanceConstant):
        raise RuntimeError(f"No baked skin for {prefix}")
    return mat


def main():
    args = unreal.SystemLibrary.get_command_line()
    create = bool(re.search(r"(?:^|\s)-CreateFaceStudy21(?:$|\s)", args, re.I))
    override = re.search(r"(?:^|\s)-FaceSource=([A-Za-z0-9_]+)(?:\s|$)", args, re.I)
    head = override.group(1) if override else "HeavysetFemale_Head02"
    if not re.fullmatch(r"(Average|Heavyset|Short|Tall)(Female|Male)_Head0[12]", head):
        raise RuntimeError("Use the case-sensitive shipped head name")
    project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
    plugin = project / "Plugins/MetaHumanCrowdContent/Content/Characters"
    folder = project / "Saved/PortraitTests" / ("face_bake_" + head)
    baseline = "/MetaHumanCrowdContent/Characters/Assembled/" + head
    stage = "/Game/FaceStudy21/" + head
    stage_disk = project / "Content/FaceStudy21" / head
    name = "MHC_" + head
    output = stage + "/" + name
    source_info = folder.parent / ("face_source_" + head + ".json")
    if create and not source_info.is_file():
        import sys

        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import audit_crowd_head

        audit_crowd_head.main()
    if not source_info.is_file():
        raise RuntimeError("Run audit_crowd_head.py first")
    original = json.loads(source_info.read_text())
    sizes = original["synthesized_face_textures_info"]
    if (
        not original["high_resolution"]
        or len(sizes) != 9
        or not all(x["size_x"] == x["size_y"] == 2048 for x in sizes.values())
    ):
        raise RuntimeError("High-resolution source not verified")
    expected = "/MetaHumanCrowdContent/Characters/Heads/" + name
    if original["author"].casefold() != expected.casefold():
        raise RuntimeError("Source head mismatch")
    asset = unreal.EditorAssetLibrary
    source_slot(baseline)  # Verify mounted material before starting the study.
    if create:
        if re.search(r"(?:^|\s)-nullrhi(?:$|\s)", args, re.I):
            raise RuntimeError("New bake requires editor rendering")
        src = plugin / "Heads" / (original["author"].split("/")[-1] + ".uasset")
        if src.stat().st_size != original["source_bytes"]:
            raise RuntimeError("Staged source size mismatch")
        digest = file_digest(src)
        if (
            head == "HeavysetFemale_Head02"
            and digest != "392f9c76f9fd2db32dd33aa54ed2d136770de77724f590e39b4de15b544ddce1"
        ):
            raise RuntimeError("Source SHA mismatch for HeavysetFemale_Head02")
        if stage_disk.exists() or asset.does_directory_exist(stage):
            raise RuntimeError("A FaceStudy21 already exists for this head")
        author = asset.load_asset(original["author"])
        if not author or author.get_class().get_name() != "MetaHumanCharacter":
            raise RuntimeError("No source MetaHumanCharacter")
        sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
        if not sub.try_add_object_to_edit(author):
            raise RuntimeError("Cannot evaluate authored head")
        try:
            unreal.log(f"[face-study] building {head} High -> {stage}")
            # This wrapper selects EMetaHumanQualityLevel::High, Optimized and
            # an explicit fresh output pipeline, excluding the source's default unpack folder.
            try:
                unreal.SpaceMetaHumanBuilder.assemble_local_meta_human(
                    author, stage, name, stage + "/Common", "High"
                )
            except RuntimeError as exc:
                unreal.log(f"[face-study] checking product after builder diagnostic {str(exc)[:550]}")
            if not asset.does_directory_exist(output):
                raise RuntimeError("No isolated product")
            # Never save dirty project packages or the original author.
            if not asset.save_directory(stage, only_if_is_dirty=True, recursive=True):
                raise RuntimeError("Could not save only the isolated study")
        finally:
            if sub.is_object_added_for_editing(author):
                sub.remove_object_to_edit(author)
        if file_digest(src) != digest:
            raise RuntimeError("Source changed during assembly")
        stage_file = {
            "author": original["author"],
            "source_sha256": digest,
            "head": head,
            "assembly": output,
            "quality": "High",
        }
        # Place provenance in Saved, outside all content roots.
        proof = folder / "verified_source.json"
        folder.mkdir(exist_ok=True, parents=True)
        proof.write_text(json.dumps(stage_file, indent=2) + "\n")
    proof = folder / "verified_source.json"
    if not proof.is_file():
        raise RuntimeError("No completed staged assembly for this head")
    stage_file = json.loads(proof.read_text())
    if (
        stage_file["head"] != head
        or stage_file["assembly"] != output
        or stage_file["quality"] != "High"
    ):
        raise RuntimeError("Study metadata mismatch")
    report = dict(stage_file)
    for tier, root in [("shipped", baseline), ("high", output)]:
        dest = folder / tier
        dest.mkdir(exist_ok=True, parents=True)
        report[tier] = export(source_slot(root), root, dest)
    metadata = folder / "maps.json"
    metadata.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    unreal.log(
        f"[face-study] inspect {metadata} with compare_bake.py before considering a runtime test"
    )
    for key, data in report["high"]["maps"].items():
        ref = report["shipped"]["maps"][key]
        unreal.log(f"[face-study] {key} shipped={ref['size']} high={data['size']} {data['package']}")


if __name__ == "__main__":
    main()
