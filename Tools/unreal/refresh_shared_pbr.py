"""Audit or refresh saved opaque Tiered and Wyvern material graphs.

Run after the architecture and scan updates. SPACEGAME_SHARED_PBR defaults
to 'audit'. Use 'apply' to install, 'legacy' to turn off the new response
on an upgraded master, and 'apply' again to enable it. No asset is created
or deleted. The untouched Low/Medium shader is checked on every pass.
"""
from __future__ import annotations

from collections import Counter
import json
import math
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import pbr_snapshot
import shared_pbr_detail as detail

SCALARS = ("UseTriplanar", "PhysicalSizeM", "UVScale", "NormalStrength", "MetallicOverride",
           "MetallicScale", "DisplacementStrength")
CHANNELS = ("ColTex", "NorTex", "AOTex", "RoughTex", "MetalTex", "DispTex")
FOLDERS = ("/Game/Materials/PBR", "/Game/Art/Ships", "/Game/MetaHumans/CustomOutfits/NavalOfficer",
           "/Game/MetaHumans/CustomOutfits/Smuggler")
PINS = {
    detail.TIER: ("SurfaceDetail", "ScanResponse", "TPacked"),
    detail.WYVERN: ("SurfaceDetail", "TDisp", "TMetal"),
}
TEXTURES = {
    "TPacked": (detail.MASK, "MASKS"),
    "TDisp": (detail.PANEL + "_Disp", "GRAYSCALE"),
    "TMetal": (detail.PANEL + "_Metal", "GRAYSCALE"),
}


def package(obj):
    return str(obj.get_path_name()).split(".", 1)[0] if obj else ""


def read_rgb(edit, mi):
    v = edit.get_material_instance_vector_parameter_value(mi, "ScanResponse")
    return v.r, v.g, v.b


def same(a, b):
    return len(a) == len(b) and all(abs(x - y) <= 1.e-5 for x, y in zip(a, b))


def expressions(ue, material):
    """Visit only reachable expressions. Check the five existing PBR roots."""
    seen = {}
    edit = ue.MaterialEditingLibrary

    def visit(node):
        if node and node.get_name() not in seen:
            seen[node.get_name()] = node
            for source in edit.get_inputs_for_material_expression(material, node):
                visit(source)

    for port in ("BASE_COLOR", "NORMAL", "AMBIENT_OCCLUSION", "ROUGHNESS", "METALLIC"):
        prop = getattr(ue.MaterialProperty, "MP_" + port)
        expr = edit.get_material_property_input_node(material, prop)
        if not expr:
            raise RuntimeError(f"Missing {port} on {package(material)}")
        visit(expr)
    return list(seen.values())


def check_material(ue, path, target_code):
    """Abort on unrecognised saved code. Do not rebuild or reset the master."""
    mat = ue.EditorAssetLibrary.load_asset(path)
    tier = path == detail.TIER
    if (not isinstance(mat, ue.Material)
            or mat.get_editor_property("blend_mode") != ue.BlendMode.BLEND_OPAQUE
            or bool(mat.get_editor_property("tangent_space_normal")) != tier):
        raise RuntimeError("Unexpected graph, normal space or blend mode at " + path)
    nodes = expressions(ue, mat)
    custom = [n for n in nodes if isinstance(n, ue.MaterialExpressionCustom)]
    hashes = {detail.sha(str(n.get_editor_property("code"))): n for n in custom}
    if tier and (detail.OLD_LOW not in hashes or len(custom) != 2):
        raise RuntimeError("Tiered legacy quality path changed")
    if not tier and len(custom) != 1:
        raise RuntimeError("Unexpected Wyvern expression count")
    saved = next(h for h in hashes if h != detail.OLD_LOW)
    original = detail.OLD_HIGH if tier else detail.OLD_COAT
    if saved not in (original, detail.sha(target_code)):
        raise RuntimeError(f"Unknown saved {path} shader {saved}. Review before modifying.")
    node = hashes[saved]
    pins = [str(p.get_editor_property("input_name")) for p in node.get_editor_property("inputs")]
    installed = saved != original
    expected = (56 if tier else 21) + (len(PINS[path]) if installed else 0)
    linked = list(ue.MaterialEditingLibrary.get_inputs_for_material_expression(mat, node))
    if (len(pins) != expected or len(linked) != expected or not all(linked)
            or len(set(pins)) != expected or (installed and tuple(pins[-3:]) != PINS[path])):
        raise RuntimeError("Unknown or disconnected pin layout on " + path)
    params = [n for n in nodes if isinstance(n, ue.MaterialExpressionScalarParameter)
              and str(n.get_editor_property("parameter_name")) == "SurfaceDetail"]
    if len(params) != int(installed):
        raise RuntimeError("Missing or conflicting SurfaceDetail switch at " + path)
    if installed:
        for pin, source in zip(PINS[path], linked[-3:]):
            if str(source.get_editor_property("parameter_name")) != pin:
                raise RuntimeError("Unexpected binding on " + pin)
            if pin in TEXTURES and package(source.get_editor_property("texture")) != TEXTURES[pin][0]:
                raise RuntimeError("Wrong texture on " + pin)
    return mat, node, (params[0] if installed else None), saved


def texture(ue, path, kind, *, flip=None, calibrated=False):
    obj = ue.EditorAssetLibrary.load_asset(path)
    if not isinstance(obj, ue.Texture2D):
        raise RuntimeError("Missing Texture2D " + path)
    get = obj.get_editor_property
    if (get("compression_settings") != getattr(ue.TextureCompressionSettings, "TC_" + kind)
            or get("srgb") or get("virtual_texture_streaming")):
        raise RuntimeError("Expected linear non-VT " + kind + " at " + path)
    if flip is not None and bool(get("flip_green_channel")) != flip:
        raise RuntimeError(f"Normal convention mismatch {path}. Expected flip={flip}")
    if calibrated and (get("compression_no_alpha")
                       or "surface_scans" not in get("asset_import_data").get_first_filename()):
        raise RuntimeError("Run refresh_surface_scans.py before installing calibrated ORMH at " + path)
    return obj


def graph_change(ue, state, path, code, enable):
    edit = ue.MaterialEditingLibrary
    mat, shader, switch, _ = state
    if switch is None:
        # Preserve expression IDs, output names, quality switches and every
        # existing connection. Extend just the known Custom input array.
        inputs = list(shader.get_editor_property("inputs"))
        for label in PINS[path]:
            inp = ue.CustomInput()
            inp.set_editor_property("input_name", label)
            inputs.append(inp)
        shader.set_editor_property("inputs", inputs)
        for i, label in enumerate(PINS[path]):
            if label == "SurfaceDetail":
                kind = ue.MaterialExpressionScalarParameter
            elif label == "ScanResponse":
                kind = ue.MaterialExpressionVectorParameter
            else:
                kind = ue.MaterialExpressionTextureObjectParameter
            node = edit.create_material_expression(mat, kind, -1350, 4200 + 210 * i)
            if not node:
                raise RuntimeError("Cannot create parameter " + label)
            node.set_editor_property("parameter_name", label)
            if label == "SurfaceDetail":
                switch = node
            elif label == "ScanResponse":
                node.set_editor_property("default_value", ue.LinearColor(0., 0., 0., 1.))
            else:
                base, compression = TEXTURES[label]
                node.set_editor_property("texture", texture(ue, base, compression))
                node.set_editor_property("sampler_type",
                                         getattr(ue.MaterialSamplerType, "SAMPLERTYPE_" + compression))
            if not edit.connect_material_expressions(node, "", shader, label):
                raise RuntimeError("Failed to connect " + label)
        shader.set_editor_property("code", code)
    switch.set_editor_property("default_value", float(enable))
    edit.recompile_material(mat)
    # Validate the in-memory graph before it is allowed to hit the disk.
    _, _, control, saved = check_material(ue, path, code)
    if saved != detail.sha(code) or float(control.get_editor_property("default_value")) != float(enable):
        raise RuntimeError("Shader installation failed on " + path)
    if not ue.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False):
        raise RuntimeError("Cannot save " + path)
    ue.log("[SharedPBR] {} {} enabled={}".format(path, saved, enable))


def instances(ue):
    registry = ue.AssetRegistryHelpers.get_asset_registry()
    registry.wait_for_completion()
    for root in FOLDERS:
        paths = sorted(str(a.package_name) for a in registry.get_assets_by_path(root, recursive=True)
                       if str(a.asset_class_path.asset_name) == "MaterialInstanceConstant")
        for path in paths:
            obj = ue.EditorAssetLibrary.load_asset(path)
            if not isinstance(obj, ue.MaterialInstanceConstant):
                raise RuntimeError("Cannot load instance " + path)
            node = obj
            for depth in range(1, 14):
                parent = node.get_editor_property("parent")
                if not isinstance(parent, ue.MaterialInstanceConstant):
                    if package(parent) == detail.TIER:
                        yield path, obj, depth
                    break
                node = parent
            else:
                raise RuntimeError("Unexpected inheritance depth at " + path)


def inspect_instances(ue, installed, scans):
    edit = ue.MaterialEditingLibrary
    rows, checked = {}, set()
    for path, mi, depth in instances(ue):
        scalars = {k: float(edit.get_material_instance_scalar_parameter_value(mi, k)) for k in SCALARS}
        if (not all(math.isfinite(v) for v in scalars.values()) or scalars["PhysicalSizeM"] <= 0.
                or abs(scalars["UVScale"]) < 1.e-5):
            raise RuntimeError("Invalid material scale " + path + " " + repr(scalars))
        maps = {k: package(edit.get_material_instance_texture_parameter_value(mi, k)) for k in CHANNELS}
        xyz, packed, reason = detail.response(path, maps, scalars, scans)
        if packed and packed not in checked:
            meta = scans[packed[:-4]]
            texture(ue, packed, "MASKS", calibrated=True)
            texture(ue, maps["NorTex"], "NORMALMAP", flip=bool(meta["flip_green"]))
            checked.add(packed)
        if not packed and reason in ("matched", "no matching height") and maps["ColTex"] not in checked:
            # Poly Haven normals are OpenGL imports, generated panels are
            # native DirectX. Never invert either a second time in HLSL.
            is_dx = ("T_ScHull" in maps["NorTex"] or "T_PBR_AerospacePanel" in maps["NorTex"])
            texture(ue, maps["NorTex"], "NORMALMAP", flip=not is_dx)
            for k in ("AOTex", "RoughTex", "MetalTex", "DispTex"):
                texture(ue, maps[k], "GRAYSCALE")
            checked.add(maps["ColTex"])
        before = read_rgb(edit, mi) if installed else (0., 0., 0.)
        old_pack = package(edit.get_material_instance_texture_parameter_value(mi, "TPacked")) if installed else ""
        rows[path] = dict(scalars=scalars, maps=maps, depth=depth, response=xyz, packed=packed,
                          status=reason, previous=before, previous_packed=old_pack,
                          change=not same(xyz, before) or bool(packed and old_pack != packed))
    if not rows:
        raise RuntimeError("No Tiered instances were discovered")
    return rows


def bind_instances(ue, rows):
    edit, assets = ue.MaterialEditingLibrary, ue.EditorAssetLibrary
    changed = []
    # Inherited parameters can change while installing a parent. Compare
    # the effective child values again before writing or skipping a child.
    for path, row in sorted(rows.items(), key=lambda pair: (pair[1]["depth"], pair[0])):
        mi = assets.load_asset(path)
        xyz, packed = row["response"], row["packed"]
        dirty = False
        # UE 5.8 MaterialEditingLibrary.cpp:1507 and :1573 update the
        # instance but always return false. Read the effective values back
        # before committing any asset, including changes inherited above.
        if not same(read_rgb(edit, mi), xyz):
            edit.set_material_instance_vector_parameter_value(mi, "ScanResponse", ue.LinearColor(*xyz, 1.))
            dirty = True
        if packed and package(edit.get_material_instance_texture_parameter_value(mi, "TPacked")) != packed:
            edit.set_material_instance_texture_parameter_value(mi, "TPacked", assets.load_asset(packed))
            dirty = True
        actual = read_rgb(edit, mi)
        bound = package(edit.get_material_instance_texture_parameter_value(mi, "TPacked")) if packed else None
        if not same(actual, xyz) or bound != packed:
            raise RuntimeError(f"Verification failed {path} expected {xyz} {packed}, got {actual} {bound}")
        if dirty:
            if not assets.save_loaded_asset(mi, only_if_is_dirty=False):
                raise RuntimeError("Cannot save " + path)
            changed.append(path)
    return changed


def run(ue, mode):
    import tiered_materials as tiered
    import wyvern_finish_material as finish

    if mode not in ("apply", "legacy", "audit"):
        raise ValueError("Use SPACEGAME_SHARED_PBR=apply, legacy or audit")
    if detail.sha(tiered.TIERED_MASTER_SM5_HLSL) != detail.OLD_LOW:
        raise ValueError("Review changed fallback quality tier")
    shaders = {detail.TIER: detail.high_shader(tiered.TIERED_MASTER_HLSL),
               detail.WYVERN: detail.finish_shader(finish.COAT)}
    current = {p: check_material(ue, p, code) for p, code in shaders.items()}
    enabled = mode != "legacy"
    graphs = []
    for path, (_, _, switch, _) in current.items():
        if (switch is None and enabled) or (
                switch is not None and float(switch.get_editor_property("default_value")) != float(enabled)):
            graphs.append(path)
    rows = {}
    if enabled:
        for base, kind in TEXTURES.values():
            texture(ue, base, kind)
        scans = detail.cloth_scans(json.loads(detail.SCAN_MANIFEST.read_text(encoding="utf-8")))
        rows = inspect_instances(ue, current[detail.TIER][2] is not None, scans)
    count = Counter(row["status"] for row in rows.values())
    update_instances = any(v["change"] for v in rows.values())
    pending = graphs + (list(rows) if update_instances else [])
    report = Path(ue.Paths.project_saved_dir()) / "Review" / f"shared_pbr_{mode}.json"
    report.parent.mkdir(exist_ok=True, parents=True)
    state = dict(mode=mode, before={p: v[-1] for p, v in current.items()},
                 target={p: detail.sha(code) for p, code in shaders.items()},
                 counts=count, instances=rows, graphs=graphs)
    if pending and mode != "audit":
        state["backup"] = str(pbr_snapshot.editor_snapshot(ue, pending, "shared_" + mode))
        report.write_text(json.dumps(state, indent=2), encoding="utf-8")
        for path in graphs:
            graph_change(ue, current[path], path, shaders[path], enabled)
        if enabled and update_instances:
            state["saved_instances"] = bind_instances(ue, rows)
    state["complete"] = True
    report.write_text(json.dumps(state, indent=2), encoding="utf-8")
    ue.log("[SharedPBR] {} graphs={} verified={} changed={} buckets={} report={}".format(
        mode, len(graphs), len(rows), len(state.get("saved_instances", [])), dict(count), report))


if __name__ == "__main__":
    import unreal
    run(unreal, os.environ.get("SPACEGAME_SHARED_PBR", "audit"))

