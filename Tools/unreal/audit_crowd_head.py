"""UE 5.8 Python commandlet, -nullrhi. No assembly or editor mutations.
Stage the unmodified source under its original /MetaHumanCrowdContent mount.
Use -FaceSource=<assembled head name> to select one of the sixteen crowd heads.
"""

import json
from pathlib import Path
import re

import unreal


def asset_path(obj):
    return str(obj.get_path_name()).split(".", 1)[0] if obj else None


def prop(obj, *keys):
    for key in keys:
        try:
            return obj.get_editor_property(key)
        except Exception:
            pass
    return None


def texture(obj):
    if not obj:
        return None
    data = {"path": asset_path(obj)}
    for key in (
        "lod_bias",
        "max_texture_size",
        "srgb",
        "flip_green_channel",
        "virtual_texture_streaming",
        "compression_settings",
        "lod_group",
        "mip_gen_settings",
        "never_stream",
    ):
        v = prop(obj, key)
        data[key] = v if isinstance(v, (str, bool, int, float)) or v is None else str(v)
    if hasattr(obj, "blueprint_get_size_x"):
        data["size"] = [obj.blueprint_get_size_x(), obj.blueprint_get_size_y()]
    return data


def describe(mat):
    lib = unreal.MaterialEditingLibrary
    info = {"path": asset_path(mat), "parent": asset_path(prop(mat, "parent"))}
    for kind in ("scalar", "static_switch", "texture"):
        values = {}
        getkeys = getattr(lib, "get_" + kind + "_parameter_names", None)
        getval = getattr(lib, "get_material_instance_" + kind + "_parameter_value", None)
        if not getkeys or not getval:
            continue
        for name in getkeys(mat):
            key = str(name)
            if kind == "scalar" and not re.search(
                "bake|rough|micro|normal|detail|specul|cavity|melanin|skin|pore", key, re.I
            ):
                continue
            if kind == "texture" and not re.search(
                "bake|animat|micro|scalable|wrinkle|cavity", key, re.I
            ):
                continue
            value = getval(mat, name)
            values[key] = texture(value) if kind == "texture" else value
        info[kind] = values
    return info


def main():
    match = re.search(
        r"(?:^|\s)-FaceSource=([A-Za-z0-9_]+)(?:\s|$)", unreal.SystemLibrary.get_command_line()
    )
    name = match.group(1) if match else "HeavysetFemale_Head02"
    # Some TallFemale source package names spell "_head" in lowercase.
    project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
    plugin = project / "Plugins/MetaHumanCrowdContent/Content/Characters"
    authors = [
        f
        for f in (plugin / "Heads").glob("MHC_*.uasset")
        if f.stem.casefold() == ("MHC_" + name).casefold()
    ]
    if len(authors) != 1:
        raise RuntimeError(f"Expected one unmodified author MHC_{name} under {plugin}/Heads")
    src = authors[0]
    before = (src.stat().st_size, src.stat().st_mtime_ns)
    mount = "/MetaHumanCrowdContent/Characters/"
    author = mount + "Heads/" + src.stem
    current = mount + "Assembled/" + name + "/Face"
    editor = unreal.EditorAssetLibrary
    character = editor.load_asset(author)
    if not character or character.get_class().get_name() != "MetaHumanCharacter":
        raise RuntimeError("Could not load MetaHumanCharacter " + author)
    result = {
        "author": asset_path(character),
        "source_bytes": before[0],
        "high_resolution": prop(
            character, "has_high_resolution_textures", "bHasHighResolutionTextures"
        ),
        "has_blendshapes": prop(character, "has_face_dna_blendshapes", "bHasFaceDNABlendshapes"),
    }
    textures = prop(character, "synthesized_face_textures_info", "SynthesizedFaceTexturesInfo")
    info = {}
    if textures is not None:
        for key in textures:
            v = textures[key]
            info[str(key)] = {
                p: prop(v, p, c)
                for p, c in (
                    ("size_x", "SizeX"),
                    ("size_y", "SizeY"),
                    ("format", "Format"),
                    ("gamma_space", "GammaSpace"),
                    ("num_slices", "NumSlices"),
                )
            }
    result["synthesized_face_textures_info"] = info
    existing = prop(character, "synthesized_face_textures", "SynthesizedFaceTextures")
    result["transient_raw_maps"] = (
        {} if existing is None else {str(k): texture(existing[k]) for k in existing}
    )
    assemblies = {}
    for lod in ("0", "1", "2", "3"):
        mat = editor.load_asset(current + "/Materials/MI_Face_Skin_Baked_LOD" + lod + "_VT")
        if not mat:
            raise RuntimeError("No baked LOD" + lod + " material at " + current)
        assemblies[lod] = describe(mat)
    result["assembled_materials"] = assemblies
    result["baked_maps"] = {
        key: texture(editor.load_asset(current + "/Baked/T_Head_" + key + "_VT"))
        for key in ("BC", "N", "SRMF", "Scatter")
    }
    if before != (src.stat().st_size, src.stat().st_mtime_ns):
        raise RuntimeError("Source header changed during inspection")
    out = project / "Saved/PortraitTests" / ("face_source_" + name + ".json")
    out.parent.mkdir(exist_ok=True, parents=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    sizes = sorted(set(str(v["size_x"]) + "x" + str(v["size_y"]) for v in info.values()))
    bakes = {k: v.get("size") if v else None for k, v in result["baked_maps"].items()}
    flags = {
        k: v
        for k, v in assemblies["0"].get("static_switch", {}).items()
        if re.search("scalable|micro|virtual|baked", k, re.I)
    }
    unreal.log(
        f"[face-source] {author} high={result['high_resolution']} maps={len(info)} sizes={sizes} baked={bakes} LOD0={flags} report={out}"
    )
    if (
        result["high_resolution"] is not True
        or len(info) != 9
        or any(v["size_x"] != 2048 or v["size_y"] != 2048 for v in info.values())
    ):
        raise RuntimeError(
            "Inspect source metadata before use, expected all nine 2048-square source maps"
        )
    if any(v is None for v in result["baked_maps"].values()):
        raise RuntimeError("Missing a current baked map, see JSON report")


if __name__ == "__main__":
    main()
