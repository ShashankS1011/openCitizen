"""Report the saved material graphs and active texture overrides in the game.

Run as an editor Python commandlet with -nullrhi. Only the JSON report under
Saved is written. An input graph can contain static branches or custom HLSL,
so this tests connectivity, not the final pixel contribution. Compare with
the packaged surface_detail cameras after changing the shader or textures.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import unreal

edit = unreal.MaterialEditingLibrary
roots = ("Planet", "Materials", "Art", "Places", "Blocks", "Space", "Ships",
         "Vehicles", "Characters/People", "Characters/Armor", "MetaHumans")
properties = ("BASE_COLOR", "NORMAL", "ROUGHNESS", "METALLIC", "AMBIENT_OCCLUSION",
              "SPECULAR", "EMISSIVE_COLOR", "PIXEL_DEPTH_OFFSET", "WORLD_POSITION_OFFSET",
              "OPACITY_MASK", "SUBSURFACE_COLOR", "MATERIAL_ATTRIBUTES")
textures = {}
masters = {}


def path(obj):
    return str(obj.get_path_name()).split(".", 1)[0] if obj else ""


def prop(obj, key, default=None):
    try:
        return obj.get_editor_property(key)
    except Exception:
        return default


def name(obj):
    return obj.get_class().get_name().removeprefix("MaterialExpression")


def texture(tex):
    package = path(tex)
    if tex and package not in textures:
        meta = {k: prop(tex, k) for k in ("srgb", "flip_green_channel", "max_texture_size",
                                          "never_stream", "lod_bias", "virtual_texture_streaming")}
        meta["compression"] = str(prop(tex, "compression_settings")).split(".")[-1].split(":")[0]
        meta["group"] = str(prop(tex, "lod_group")).split(".")[-1].split(":")[0]
        if hasattr(tex, "blueprint_get_size_x"):
            meta["size"] = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
        textures[package] = meta
    return package


def graph(mat):
    root = path(mat)
    if root in masters:
        return
    nodes = {}

    def encode(obj):
        if obj is None:
            return None
        key = obj.get_name()
        if key in nodes:
            return key
        cls = name(obj)
        item = {"type": cls}
        nodes[key] = item
        if cls.startswith("Texture"):
            item["texture"] = texture(prop(obj, "texture"))
            item["sampler"] = str(prop(obj, "sampler_type")).split(".")[-1].split(":")[0]
        if "Parameter" in cls:
            item["parameter"] = str(prop(obj, "parameter_name", ""))
        if cls in ("Constant", "ScalarParameter"):
            item["value"] = prop(obj, "r" if cls == "Constant" else "default_value")
        if cls == "Custom":
            code = str(prop(obj, "code"))
            item["sha256"] = sha256(code.encode()).hexdigest()
            item["chars"] = len(code)
            item["ports"] = [str(pin.get_editor_property("input_name")) for pin in prop(obj, "inputs", [])]
        if "FunctionCall" in cls:
            item["function"] = path(prop(obj, "material_function"))
        inputs = [encode(i) for i in edit.get_inputs_for_material_expression(mat, obj)]
        if inputs:
            item["inputs"] = inputs
        return key

    ports = {}
    for key in properties:
        kind = getattr(unreal.MaterialProperty, "MP_" + key, None)
        if kind is None:
            continue
        expression = edit.get_material_property_input_node(mat, kind)
        if expression:
            ports[key] = [encode(expression), str(edit.get_material_property_input_node_output_name(mat, kind))]
    masters[root] = dict(ports=ports, graph=nodes, tangent=bool(prop(mat, "tangent_space_normal")),
                         blend=str(prop(mat, "blend_mode")), shading=str(prop(mat, "shading_model")))


def inspect(mat):
    if isinstance(mat, unreal.Material):
        graph(mat)
        return dict(master=path(mat))
    parent = mat
    for _ in range(12):
        parent = prop(parent, "parent")
        if not parent or isinstance(parent, unreal.Material):
            break
    if not isinstance(parent, unreal.Material):
        return {"master": "", "missing_parent": True}
    graph(parent)
    effective = {}
    for key in edit.get_texture_parameter_names(mat):
        effective[str(key)] = texture(edit.get_material_instance_texture_parameter_value(mat, key))
    return dict(master=path(parent), textures=effective)


def main():
    tag = os.environ.get("SPACEGAME_SCAN_REPORT", "material-audit")
    dest = Path(unreal.Paths.project_saved_dir()) / "Review" / (tag + ".json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    targets = os.environ.get("SPACEGAME_SCAN_ROOTS", ",".join(roots)).split(",")
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    registry.wait_for_completion()
    rows, errors = {}, {}
    for folder in targets:
        assets = sorted(str(a.package_name) for a in registry.get_assets_by_path("/Game/"+folder, recursive=True)
                        if str(a.asset_class_path.asset_name) in ("Material", "MaterialInstanceConstant"))
        unreal.log("[surfaces] {} materials in {}".format(len(assets), folder))
        for i, obj in enumerate(assets):
            mat = unreal.EditorAssetLibrary.load_asset(obj)
            try:
                if not mat:
                    raise ValueError("load failed")
                rows[obj] = inspect(mat)
            except Exception as exc:
                errors[obj] = repr(exc)
                if len(errors) <= 5:
                    unreal.log_warning("[surfaces] {} {}".format(obj, repr(exc)))
            if i % 75 == 74:
                unreal.SystemLibrary.collect_garbage()
        dest.write_text(json.dumps(dict(materials=rows, textures=textures, masters=masters, errors=errors),
                                   separators=(",", ":"), sort_keys=True), encoding="utf-8")
        unreal.SystemLibrary.collect_garbage()
    unreal.log("[surfaces] {} materials, {} masters, {} textures, {} errors at {}".format(
        len(rows), len(masters), len(textures), len(errors), dest.as_posix()))
    if not rows or errors:
        raise RuntimeError("Incomplete material inventory. See " + dest.as_posix())


if __name__ == "__main__":
    main()
