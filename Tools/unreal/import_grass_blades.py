"""Restore Vesper's 17 original cover slots from the grass_medium_01 scan.

Run --dry-run with ordinary Python or use Unreal's Python commandlet to
install. Source preparation lives in Tools/assets/prepare_vesper_clumps.py,
restore_vesper_near.py and prepare_grass_blade_maps.py.
"""
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "SourceAssets/generated/grass_blades"
TARGET = "/Game/Planet/Cover"
EXPECTED = {
    "near": {"grass_near_" + suffix for suffix in
             ("tall_a", "tall_b", "tall_c", "mid_b", "mid_c", "small_a", "small_b")},
    "crowns": {f"grass_{band}_{letter}" for band in ("mid", "far") for letter in "abcde"},
}
CHANNELS = {"D": "color", "Dry": "color", "ARM": "masks", "N": "normal"}
SOURCE_HASH = "f4587cabdb96a2e96d8be644923dc954a248edfaaa717a0ff224cacb898bee1f"


def read_mesh(path, rec):
    data = path.read_bytes()
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, kind) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError("Not a complete glTF " + str(path))
    doc = json.loads(data[20:20+length])
    primitive, = doc["meshes"][0]["primitives"]
    attrs = primitive["attributes"]
    access = doc["accessors"]
    pos = access[attrs["POSITION"]]
    size_m = [pos["max"][i] - pos["min"][i] for i in (0, 2, 1)]
    if (doc["nodes"] != [{"name": path.stem, "mesh": 0}] or len(doc["meshes"]) != 1
            or set(attrs) != {"POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0"}
            or not access[attrs["COLOR_0"]].get("normalized")
            or any(access[i]["count"] != pos["count"] for i in attrs.values())
            or access[primitive["indices"]]["count"] != 3 * rec["triangles"]
            or any(abs(a-b) > 1.e-5 for a,b in zip(size_m,rec["size_m"],strict=True))):
        raise ValueError("Unexpected mesh layout or scale " + str(path))
    return dict(target=TARGET + "/" + rec["mesh"], src=path, triangles=rec["triangles"],
                bottom_m=pos["min"][1], size_m=size_m,
                stamp=hashlib.sha256(b"grass-blade-1" + data).hexdigest())


def validate(root=SOURCE, clip=.35):
    """Verify every input before opening an existing Unreal package."""
    doc = json.loads((root / "maps/manifest.json").read_text())
    if (doc["asset"] != "grass_medium_01" or doc["normal"] != "DirectX"
            or doc["cutout"] != clip or doc["coverage_iou_1k"] < .99
            or set(doc["maps"]) != set(CHANNELS)):
        raise ValueError("Mismatched grass atlas")
    for key, kind in CHANNELS.items():
        item = doc["maps"][key]
        name = "T_GrassBlades_" + key + ".png"
        data = (root / "maps" / name).read_bytes()
        if (item["file"] != name or item["srgb"] != (kind == "color")
                or hashlib.sha256(data).hexdigest() != item["sha256"]
                or data[:8] != b"\x89PNG\r\n\x1a\n"
                or struct.unpack_from(">2I2B", data, 16) != (4096,4096,8,6 if key == "D" else 2)):
            raise ValueError("Invalid grass scan " + name)
    records = []
    for folder,names in EXPECTED.items():
        report = json.loads((root / folder / "report.json").read_text())
        entries = report["variants"]
        if (report["buffer_sha256"] != SOURCE_HASH or len(entries) != len(names)
                or {v["name"] for v in entries} != names):
            raise ValueError("Unexpected variants for " + folder)
        for v in entries:
            if v["file"] != v["name"]+".glb" or v["mesh"] != "SM_"+v["name"]:
                raise ValueError("Unexpected asset name " + v["file"])
            records.append(read_mesh(root / folder / v["file"], v))
    return records


def install():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import unreal
    import build_content as content
    import import_arden_grass_patches as patches
    import import_downloaded_megascans as library
    import import_v7_articulated_ships as kit
    from repair_shared_materials import backup

    records = validate(SOURCE, content.CLIP)
    assets = content.ASSETS
    for package in ([v["target"] for v in records] + [TARGET+"/M_Grass"]
                    + [TARGET+"/T_GrassBlades_"+k for k in CHANNELS]):
        if assets.does_asset_exist(package):
            backup(package)

    textures = {}
    for label,kind in CHANNELS.items():
        name = "T_GrassBlades_" + label
        tex = library.import_scan_texture(SOURCE / "maps" / (name+".png"), TARGET, name, kind, 0)
        if (tex.get_path_name().split(".")[0] != TARGET+"/"+name
                or (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) != (4096,4096)
                or tex.get_editor_property("srgb") != (kind == "color")
                or (label == "N" and tex.get_editor_property("flip_green_channel"))):
            raise RuntimeError("Unexpected grass atlas settings " + name)
        if label == "D":
            # Independent linear opacity in A. Preserve the blade area as texels shrink.
            tex.set_editor_property("compression_no_alpha", False)
            tex.set_editor_property("do_scale_mips_for_alpha_coverage", True)
            tex.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(0.,0.,0.,content.CLIP))
            if not assets.save_loaded_asset(tex, only_if_is_dirty=False):
                raise RuntimeError(name)
        textures[label] = tex
    mat = content.grass_material(TARGET, textures)
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    staged = []

    def verify(mesh, rec):
        settings = subsystem.get_lod_build_settings(mesh, 0)
        nanite = mesh.get_editor_property("nanite_settings")
        if (settings.get_editor_property("recompute_normals")
                or not nanite.get_editor_property("enabled")
                or nanite.get_editor_property("shape_preservation") != unreal.NaniteShapePreservation.PRESERVE_AREA
                or settings.get_editor_property("distance_field_resolution_scale") != 0.
                or subsystem.get_simple_collision_count(mesh)
                or patches.material_slot(mesh) != mat):
            raise RuntimeError("Grass setup failed " + rec["target"])
        bounds = mesh.get_bounding_box()
        dims = [getattr(bounds.max, c) - getattr(bounds.min, c) for c in "xyz"]
        measured = mesh.get_num_triangles(0)
        if (any(abs(a - 100.*b) > .35 for a,b in zip(dims,rec["size_m"]))
                or abs(bounds.min.z - 100.*rec["bottom_m"]) > .25
                or abs(measured-rec["triangles"]) > max(2, .01*rec["triangles"])):
            raise ValueError(f'{rec["target"]} size={dims} base={bounds.min.z} triangles={measured}')

    for rec in records:
        dest = rec["target"]
        if content.up_to_date([dest], rec["stamp"]):
            verify(assets.load_asset(dest), rec)
            continue
        mesh = content.import_mesh(str(rec["src"]), "/Game/_GrassBladeImport")
        kit._strip_all_mesh_collision(mesh)
        patches.configure(unreal, mesh, mat)
        content.exact_fallback(mesh)
        verify(mesh, rec)
        staged.append((mesh,rec))
    for mesh,rec in staged:
        dest = rec["target"]
        content.move_asset(mesh, dest)
        installed = assets.load_asset(dest)
        verify(installed, rec)
        assets.set_metadata_tag(installed, "SourceStamp", rec["stamp"])
        if not assets.save_loaded_asset(installed, only_if_is_dirty=False):
            raise RuntimeError(dest)
        unreal.log(f'[blades] {dest} {rec["triangles"]} triangles, base={100.*rec["bottom_m"]:.2f} cm')
    return {rec["target"] for rec in records}


if __name__ == "__main__":
    if "--dry-run" in sys.argv:
        records = validate()
        print(len(records), "variants,", sum(v["triangles"] for v in records), "triangles, 4 native maps")
    else:
        import unreal
        unreal.log(f"[blades] installed {len(install())} scanned grasses")
