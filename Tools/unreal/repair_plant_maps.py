"""Audit, update or verify the installed scanned plants. No mesh or image import.

Default is read-only on Content. Set SPACEGAME_PLANT_MAPS=apply to make a
verified package backup and apply changes, then run verify in a fresh editor.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_groundcover
import plant_maps as maps
import pbr_snapshot

OLD_LEAF = "d32c147401edc35dcd1480819f000860ed9b0d2038a0e5e6bb27bae0d46dd9f4"
LEAF_PINS = ("Albedo", "Packed", "Life", "Chlorophyll", "SurfaceWater")


def check_source(ue, package, obj, source, md5):
    """Compare UE's file-at-import identity. There is no need for a second raw atlas upload."""
    tags = {str(k): str(v) for k, v in ue.EditorAssetLibrary.get_tag_values(package).items()}
    sources = json.loads(tags.get("AssetImportData", "[]"))
    filename = obj.get_editor_property("asset_import_data").get_first_filename()
    name = Path(source).name
    if (len(sources) != 1 or Path(str(filename).replace("\\", "/")).name != name
            or Path(sources[0].get("RelativeFilename", "").replace("\\", "/")).name != name
            or sources[0].get("FileMD5", "").lower() != md5):
        raise RuntimeError(f"Unverified import {package}, expected {name} {md5}, found {sources}")


def texture(ue, path, kind):
    obj = ue.EditorAssetLibrary.load_asset(path)
    if not isinstance(obj, ue.Texture2D) or maps.package(obj) != path:
        raise RuntimeError("Missing texture " + path)
    get = obj.get_editor_property
    if (get("compression_settings") != getattr(ue.TextureCompressionSettings, "TC_" + kind)
            or bool(get("srgb")) != (kind == "DEFAULT") or get("virtual_texture_streaming")
            or (obj.blueprint_get_size_x(), obj.blueprint_get_size_y()) != (4096, 4096)):
        raise RuntimeError("Unexpected texture type, size or color space at " + path)
    return obj


def ground_state(ue, mat):
    maps.validate_master(ue, mat, maps.GROWTH)
    edit = ue.MaterialEditingLibrary
    leaf = maps.property_input(ue, mat, "BASE_COLOR")
    if not isinstance(leaf, ue.MaterialExpressionCustom):
        raise RuntimeError("Unknown groundcover surface")
    for key, name in (("ROUGHNESS", "Gloss"), ("AMBIENT_OCCLUSION", "Ambient"), ("SUBSURFACE_COLOR", "Diffusion")):
        prop = getattr(ue.MaterialProperty, "MP_" + key)
        if (maps.property_input(ue, mat, key) != leaf
                or str(edit.get_material_property_input_node_output_name(mat, prop)) != name):
            raise RuntimeError("Unexpected groundcover pin " + key)
    pins = tuple(str(pin.get_editor_property("input_name")) for pin in leaf.get_editor_property("inputs"))
    linked = maps.linked(ue, mat, leaf)
    if pins != LEAF_PINS or len(linked) != len(LEAF_PINS) or not all(linked):
        raise RuntimeError("Unknown groundcover input layout")
    maps.require_parameter(ue, linked[0], "BaseColorMap", ue.MaterialExpressionTextureSampleParameter2D)
    maps.require_parameter(ue, linked[1], "ORMMap", ue.MaterialExpressionTextureSampleParameter2D)
    if linked[1].get_editor_property("sampler_type") != ue.MaterialSamplerType.SAMPLERTYPE_MASKS:
        raise RuntimeError("Expected linear groundcover ORT")
    code = str(leaf.get_editor_property("code"))
    if "saturate(Packed.b)" not in build_groundcover.LEAF_CODE:
        raise RuntimeError("Deploy matching build_groundcover.py before applying")
    installed = code == build_groundcover.LEAF_CODE
    if not installed and hashlib.sha256(code.encode()).hexdigest() != OLD_LEAF:
        raise RuntimeError("Review unrecognized groundcover shader before changing it")
    return installed, leaf


def inspect(ue):
    """Fully validate the target set before the first save, including on resumption."""
    assets, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
    opaque = assets.load_asset(maps.OPAQUE)
    ground = assets.load_asset(maps.GROWTH)
    has_ort = maps.opaque_state(ue, opaque)[0]
    has_leaf, _ = ground_state(ue, ground)
    pending = []
    if not has_ort:
        pending.append(maps.OPAQUE)
    if not has_leaf:
        pending.append(maps.GROWTH)
    rows = {}
    for key, row in maps.records().items():
        prefix = row["texture"][:-2]
        bound = {"NormalMap": row["texture"], "ORMMap": prefix + "_ORM", "BaseColorMap": prefix + "_BC"}
        normal = texture(ue, bound["NormalMap"], "NORMALMAP")
        packed = texture(ue, bound["ORMMap"], "MASKS")
        texture(ue, bound["BaseColorMap"], "DEFAULT")
        check_source(ue, bound["NormalMap"], normal, row["source"], row["normal_md5"])
        check_source(ue, bound["ORMMap"], packed, maps.ort_file(row), row["ort_md5"])
        flip = bool(normal.get_editor_property("flip_green_channel"))
        if row["group"] == "confirmed" and not flip:
            pending.append(bound["NormalMap"])
        for i, path in enumerate(row["bindings"]):
            mi = assets.load_asset(path)
            if (not isinstance(mi, ue.MaterialInstanceConstant) or maps.package(mi) != path
                    or mi.get_editor_property("parent") != (ground if i else opaque)):
                raise RuntimeError("Unexpected plant instance or parent at " + path)
            for name, target in bound.items():
                if maps.package(edit.get_material_instance_texture_parameter_value(mi, name)) != target:
                    raise RuntimeError("Wrong " + name + " at " + path)
            if i == 0:
                value = float(edit.get_material_instance_scalar_parameter_value(mi, maps.SWITCH)) if has_ort else 0.
                if value not in (0., 1.):
                    raise RuntimeError("Review custom transmission setting at " + path)
                if value != 1.:
                    pending.append(path)
        rows[key] = dict(normal=bound["NormalMap"], flip=flip, status=row["group"], ort=value,
                         bindings=row["bindings"], max_size=normal.get_editor_property("max_texture_size"),
                         bias=normal.get_editor_property("lod_bias"), stream=not normal.get_editor_property("never_stream"))
    if (len(rows) != 9 or sum(len(row["bindings"]) for row in rows.values()) != 14
            or len(pending) != len(set(pending))):
        raise RuntimeError("Unexpected set of scanned plant packages")
    return dict(plants=rows, opaque_ort=has_ort, ground_ort=has_leaf, pending=pending)


def apply(ue, state):
    assets, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
    changes = state["pending"]
    normals = {row["normal"] for row in state["plants"].values() if row["status"] == "confirmed"}
    instances = {row["bindings"][0] for row in state["plants"].values()}
    for path in changes:
        obj = assets.load_asset(path)
        if path == maps.OPAQUE:
            maps.install_opaque(ue, obj)
            edit.recompile_material(obj)
        elif path == maps.GROWTH:
            _, leaf = ground_state(ue, obj)
            leaf.set_editor_property("code", build_groundcover.LEAF_CODE)
            edit.recompile_material(obj)
        elif path in normals:
            obj.set_editor_property("flip_green_channel", True)
        elif path in instances:
            maps.set_packed(ue, obj, True)
        else:
            raise RuntimeError("Refusing unrecognized change at " + path)
        if not assets.save_loaded_asset(obj, only_if_is_dirty=False):
            raise RuntimeError("Save failed at " + path)
        ue.log("[plant maps] Saved " + path)


def run(ue, mode):
    if mode not in ("audit", "apply", "verify"):
        raise ValueError("Use SPACEGAME_PLANT_MAPS=audit, apply or verify")
    report = {"mode": mode}
    try:
        state = inspect(ue)
        report["before"] = state
        result = state
        if mode == "apply" and state["pending"]:
            report["backup"] = str(pbr_snapshot.editor_snapshot(ue, state["pending"], "plant_maps"))
            apply(ue, state)
            result = inspect(ue)
            report["after"] = result
            for key, before in state["plants"].items():
                expected = dict(before, flip=True, ort=1.) if before["status"] == "confirmed" else dict(before, ort=1.)
                if result["plants"][key] != expected:
                    raise RuntimeError("Unexpected change at " + key)
        if mode != "audit" and result["pending"]:
            raise RuntimeError("Unfinished plant corrections " + str(result["pending"]))
        ue.log(f"[plant maps] {mode}, validated 9 scans and 14 bindings, {len(result['pending'])} changes pending")
        return report
    except Exception as exc:
        report["error"] = str(exc)
        raise
    finally:
        path = Path(ue.Paths.project_saved_dir()) / "Review" / f"plant_maps_{mode}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import unreal
    run(unreal, os.environ.get("SPACEGAME_PLANT_MAPS", "audit"))
