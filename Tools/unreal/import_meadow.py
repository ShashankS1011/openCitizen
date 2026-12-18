"""Install the independent Arden meadow projections without replacing the A/B reference.

Run in the editor before the next Linux cook. Both CPU projections must have
completed and come from the same sampling plan. No runtime image processing.
"""
import hashlib
import json
from pathlib import Path
import struct
import sys

NAMES = ("Meadow", "Pasture")
DESTINATION = "/Game/Planet/Ground"


def masks(folder):
    plan = json.loads((folder / "manifest.json").read_text())
    fit = json.loads((folder / "shader_inputs.json").read_text())
    if (plan["version"], plan["period_m"], plan["pixels"], plan["jitter"],
            plan["sink_m"], plan["samples_per_pixel"], plan["sky_rays"]) != (
            "independent-1", 28.8, 1024, .40, .02, 64, 16):
        raise ValueError("Expected independently scattered 8 x 8 subpixels per texel")
    rows = []
    for name in NAMES:
        layer = plan[name]
        path = folder / f"T_ArdenGrassCanopy_{name}.png"
        counts = [(b["band"], b["pitch_m"], b["count"]) for b in layer["distribution"]]
        if counts != [("near", .30, 9216), ("mid", .48, 3600), ("far", .85, 1148)]:
            raise ValueError(f"Unexpected root distribution in {name}")
        raw = path.read_bytes()
        if (path.name != layer["file"] or hashlib.sha256(raw).hexdigest() != layer["sha256"]
                or raw[:8] != b"\x89PNG\r\n\x1a\n"
                or struct.unpack(">IIBB", raw[16:26]) != (1024, 1024, 8, 6)):
            raise ValueError(f"Expected matching RGBA projection for {name}")
        if (layer["coverage"] != fit[name]["mean"] or not 0. < layer["coverage"] < 1.
                or fit[name]["average"] != [layer["visible_height_m"] / layer["max_height_m"],
                                            layer["occlusion"], layer["luma"]]):
            raise ValueError(f"Inconsistent first-hit statistics for {name}")
        rows.append((path, f"T_ArdenField_{name}", layer["coverage"]))
    return rows


def main():
    import unreal
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from import_downloaded_megascans import import_scan_texture
    project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
    folder = project / "SourceAssets/generated/meadow"
    for path, name, coverage in masks(folder):
        tex = import_scan_texture(path, DESTINATION, name, "ormh", 1024)
        if tex.get_path_name().split(".")[0] != f"{DESTINATION}/{name}":
            raise RuntimeError(f"Unexpected destination for {name}")
        # Unreal's sharpen kernels and alpha-coverage preservation are meant for
        # visible colour or cutouts. These are linear coverage-weighted moments.
        for key, value in (
                ("srgb", False), ("compression_no_alpha", False),
                ("compression_settings", unreal.TextureCompressionSettings.TC_BC7),
                ("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE),
                ("never_stream", True), ("lod_bias", 0), ("max_texture_size", 1024),
                ("address_x", unreal.TextureAddress.TA_WRAP), ("address_y", unreal.TextureAddress.TA_WRAP)):
            tex.set_editor_property(key, value)
            if tex.get_editor_property(key) != value:
                raise RuntimeError(f"{name} did not retain {key}")
        if not unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save {name}")
        unreal.log(f"[Meadow] {name} 1024 RGBA linear BC7 mean={coverage:.6f}")


if __name__ == "__main__":
    main()
