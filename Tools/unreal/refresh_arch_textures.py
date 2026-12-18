"""Restore the shared architectural triplets in place, retaining material references.

Without Unreal, validate the eight generated source directories. In the editor
the default is an audit. SPACEGAME_ARCH_APPLY=1 upgrades only known neutral
placeholders. No generation, material rebuild or deletion runs here.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import pbr_snapshot

FOLDER = "/Game/Textures/Arch"
ROOT = HERE.parents[1] / "SourceAssets/generated/textures"
NAMES = ("armor_plate", "brushed_metal", "corrugated_clad", "concrete_slab",
         "tarmac_deck", "interior_panel", "deck_grate", "fabric_weave")
KINDS = {"D": ("diff", "TC_DEFAULT"), "N": ("nor", "TC_NORMALMAP"), "A": ("arm", "TC_MASKS")}


def sources(root=ROOT):
    result = {}
    for name in NAMES:
        for letter, (suffix, compression) in KINDS.items():
            path = root / name / f"{name}_{suffix}.png"
            with path.open("rb") as file:
                header = file.read(26)
            if (len(header) != 26 or header[:8] != b"\x89PNG\r\n\x1a\n"
                    or header[12:16] != b"IHDR" or header[24:26] != b"\x08\x02"):
                raise ValueError("Expected generated RGB8 PNG at " + str(path))
            size = list(struct.unpack(">2I", header[16:24]))
            if size[0] != size[1] or size[0] < 1024 or size[0] & (size[0] - 1):
                raise ValueError("Expected square 1K or larger power of two at " + str(path))
            result[f"{FOLDER}/T_{name}_{letter}"] = {
                "filename": str(path.resolve()), "size": size, "sha256": pbr_snapshot.digest(path),
                "srgb": letter == "D", "compression": compression, "fallback": f"neutral_{suffix}.png",
            }
    if len(set(tuple(v["size"]) for v in result.values())) != 1:
        raise ValueError("Architectural texture resolutions differ")
    return result


def inspect(texture):
    get = texture.get_editor_property
    return {
        "src": str(get("asset_import_data").get_first_filename()),
        "size": [texture.blueprint_get_size_x(), texture.blueprint_get_size_y()],
        "srgb": get("srgb"), "flip": get("flip_green_channel"),
        "compression": str(get("compression_settings")).split(".")[-1].split(":")[0],
        "vt": get("virtual_texture_streaming"), "bias": get("lod_bias"),
        "cap": get("max_texture_size"), "resident": get("never_stream"),
    }


def action(item, installed):
    name = Path(installed["src"].replace("\\", "/")).name
    if installed["size"] == [4, 4] and name in ("", item["fallback"]):
        return "replace"
    if (installed["size"] != item["size"] or name != Path(item["filename"]).name):
        raise ValueError("Refusing to replace unrecognised texture " + repr(installed))
    if (installed["srgb"] != item["srgb"] or installed["compression"] != item["compression"]
            or installed["flip"] or installed["vt"] or installed["bias"] != 0
            or installed["cap"] not in (0, item["size"][0]) or not installed["resident"]):
        return "settings"
    return "keep"


def install(ue, path, item, mode):
    if mode == "replace":
        task = ue.AssetImportTask()
        task.set_editor_property("filename", item["filename"])
        task.set_editor_property("destination_path", FOLDER)
        task.set_editor_property("destination_name", path.rsplit("/", 1)[1])
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("automated", True)
        task.set_editor_property("save", False)
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = ue.EditorAssetLibrary.load_asset(path)
    if texture.get_path_name().split(".", 1)[0] != path:
        raise RuntimeError("Wrong package after import of " + path)
    put = texture.set_editor_property
    put("compression_settings", getattr(ue.TextureCompressionSettings, item["compression"]))
    put("srgb", item["srgb"])
    put("flip_green_channel", False)
    put("compression_no_alpha", True)
    put("mip_gen_settings", ue.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
    put("lod_bias", 0)
    put("max_texture_size", 0)
    # The custom UV calculation is invisible to the texture streamer. All
    # eight compressed 1K triplets with their mips total roughly 22 MiB.
    put("never_stream", True)
    put("virtual_texture_streaming", False)
    if not ue.EditorAssetLibrary.save_loaded_asset(texture, only_if_is_dirty=False):
        raise RuntimeError("Cannot save " + path)
    saved = inspect(texture)
    if action(item, saved) != "keep":
        raise RuntimeError("Failed texture verification " + str(saved))
    return saved


def editor(ue, items, apply=False):
    results = {}
    for path, item in items.items():
        texture = ue.EditorAssetLibrary.load_asset(path)
        if not isinstance(texture, ue.Texture2D):
            raise RuntimeError("Expected an existing Texture2D at " + path)
        before = inspect(texture)
        results[path] = dict(source=item, before=before, action=action(item, before))
    changes = [k for k, row in results.items() if row["action"] != "keep"]
    review = Path(ue.Paths.project_saved_dir()) / "Review"
    review.mkdir(parents=True, exist_ok=True)
    report = review / ("arch_refreshed.json" if apply else "arch_preflight.json")
    record = {"apply": apply, "textures": results}
    if changes and apply:
        record["backup"] = str(pbr_snapshot.editor_snapshot(ue, changes, "architecture"))
        report.write_text(json.dumps(record, indent=2))
        for path in changes:
            row = results[path]
            row["after"] = install(ue, path, items[path], row["action"])
            ue.log("[Arch] {} verified {}".format(path, row["after"]["size"]))
    report.write_text(json.dumps(record, indent=2))
    ue.log("[Arch] {} shared textures, {} changes, apply={} report={}".format(
        len(items), len(changes), apply, report))


if __name__ == "__main__":
    data = sources()
    try:
        import unreal
    except ImportError:
        print("Validated {} architectural sources under {}".format(len(data), ROOT))
    else:
        editor(unreal, data, os.environ.get("SPACEGAME_ARCH_APPLY") == "1")

