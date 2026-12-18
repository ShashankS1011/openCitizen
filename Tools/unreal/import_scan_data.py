"""Install measured optical and distant grass textures into an existing project."""
import json
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_downloaded_megascans as library
from repair_shared_materials import backup


def sources():
    data = library.REPO_ROOT / "SourceAssets/generated"
    table = data / "surface_optics" / "manifest.json"
    for key, spec in json.loads(table.read_text()).items():
        raw = library.extra_optics(key)
        yield raw, spec["folder"], spec["name"], "masks", tuple(spec["size_px"])
    for kind in ("Meadow", "Pasture"):
        name = "T_ArdenGrassCanopy_" + kind
        yield data / "grass_canopy" / (name+".png"), "/Game/Planet/Ground", name, "ormh", (1024, 1024)


def main():
    assets = unreal.EditorAssetLibrary
    work = list(sources())
    for raw, folder, name, _, _ in work:
        if not (raw and raw.is_file() and raw.stem == name):
            raise RuntimeError("Missing calibrated map for " + name)
        if assets.does_asset_exist(folder + "/" + name):
            backup(folder + "/" + name)
    checks = []
    for raw, folder, name, kind, size in work:
        tex = library.import_scan_texture(raw, folder, name, kind, 0)
        path = folder + "/" + name
        actual = tex.get_path_name().split(".", 1)[0]
        if actual != path or tex.get_editor_property("srgb") or tex.get_editor_property("virtual_texture_streaming"):
            raise RuntimeError("Incorrect import " + actual)
        if kind == "ormh" and tex.get_editor_property("compression_no_alpha"):
            raise RuntimeError("Canopy needs four channels " + path)
        if (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) != size:
            raise RuntimeError("Bad size for " + path)
        checks.append(dict(package=path, width=size[0], height=size[1], alpha=kind == "ormh"))
        unreal.log(f"[ScanData] {name} {size} linear {kind}")
    out = Path(unreal.Paths.project_saved_dir()) / "Review"/"calibrated_optics.json"
    out.write_text(json.dumps(checks, indent=2) + "\n")


if __name__ == "__main__":
    main()
