"""Duplicate verified face maps into the existing People cook directory.

Use -FaceSource=HeavysetFemale_Head02 or a comma-separated list of assembled
names. The original crowd and the editor's High assembly are read-only.
Run compare_crowd_skin.py on each exported folder first, writing validation.json.
"""

from hashlib import sha256
import json
from pathlib import Path
import re

import unreal


CHANNELS = {
    "BC": ("Basecolor Baked VT", 2048, True, "TC_DEFAULT"),
    "N": ("Normal Baked VT", 4096, False, "TC_NORMALMAP"),
    "SRMF": ("SRMF Baked VT", 4096, False, "TC_MASKS"),
}
MOUNT = "/Game/Characters/People/FaceScans/"
HEAD = r"(Average|Heavyset|Short|Tall)(Female|Male)_Head0[12]"


def verify_source(folder, name):
    if not re.fullmatch(HEAD, name):
        raise ValueError(name)
    source = (folder / "maps.json").read_bytes()
    manifest = json.loads(source)
    validation = json.loads((folder / "validation.json").read_bytes())
    if validation["manifest_sha256"] != sha256(source).hexdigest():
        raise ValueError("Revalidate the exported maps after changing the assembly")
    if name != manifest["head"] or validation["head"] != name or manifest["quality"] != "High":
        raise ValueError("Wrong head or assembly")
    if validation["source_sha256"] != manifest["source_sha256"]:
        raise ValueError("Author has changed")
    root = f"/Game/FaceStudy21/{name}/MHC_{name}/Face/Baked/"
    for key, (parameter, width, srgb, _) in CHANNELS.items():
        info = manifest["high"]["maps"][key]
        verified = validation["maps"][key]
        if not verified["candidate"] or verified["problems"]:
            raise ValueError(f"Rejected {name} {key} {verified['problems']}")
        if (
            info["parameter"] != parameter
            or info["size"] != [width, width]
            or info["srgb"] != srgb
            or not info["virtual_texture_streaming"]
            or info["package"] != root + f"T_Head_LOD1_{key}_VT"
        ):
            raise ValueError(f"Unexpected texture format for {name} {key}")
    return manifest["high"]["maps"]


def check(texture, key):
    _, size, gamma, compression = CHANNELS[key]
    if not isinstance(texture, unreal.Texture2D):
        raise TypeError(f"No matching texture for {key}")
    if (texture.blueprint_get_size_x(), texture.blueprint_get_size_y()) != (size, size):
        raise ValueError(f"Native dimension mismatch on {texture.get_path_name()}")
    expected = dict(
        srgb=gamma,
        virtual_texture_streaming=True,
        lod_bias=0,
        compression_settings=getattr(unreal.TextureCompressionSettings, compression),
    )
    for field, value in expected.items():
        if texture.get_editor_property(field) != value:
            raise ValueError(f"Unexpected {field} on {texture.get_path_name()}")
    if 0 < texture.get_editor_property("max_texture_size") < size:
        raise ValueError(f"Resolution limit on {texture.get_path_name()}")
    if key == "N" and texture.get_editor_property("flip_green_channel"):
        raise ValueError("This assembly should use DirectX normals")


def install(folder, name):
    assets = unreal.EditorAssetLibrary
    maps = verify_source(folder, name)
    todo = []
    for key in CHANNELS:
        src = maps[key]["package"]
        target = MOUNT + name + "/T_Head_" + key + "_VT"
        stamp = maps[key]["sha256"]
        if assets.does_asset_exist(target):
            existing = assets.load_asset(target)
            check(existing, key)
            if assets.get_metadata_tag(existing, "FaceMapDigest") != stamp:
                raise RuntimeError("Refusing to overwrite a different installed map " + target)
            continue
        donor = assets.load_asset(src)
        check(donor, key)
        todo.append((key, src, target, stamp))
    for key, src, target, stamp in todo:
        product = assets.duplicate_asset(src, target)
        check(product, key)
        if product.get_path_name().split(".", 1)[0] != target:
            raise RuntimeError("Wrong destination for " + target)
        assets.set_metadata_tag(product, "FaceMapDigest", stamp)
        if not assets.save_loaded_asset(product, only_if_is_dirty=False):
            raise RuntimeError(target)
        unreal.log(f"[face-scans] {target} {CHANNELS[key][1]}x{CHANNELS[key][1]}")
    unreal.log(f"[face-scans] {name} all three maps verified")


def main():
    cmd = unreal.SystemLibrary.get_command_line()
    match = re.search(r"(?:^|\s)-FaceSource=([A-Za-z0-9_,]+)(?:\s|$)", cmd)
    if not match:
        raise ValueError("Specify an assembled crowd head with -FaceSource")
    root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()))
    for name in match.group(1).split(","):
        install(root / "PortraitTests" / ("face_bake_" + name), name)


if __name__ == "__main__":
    main()
