"""Identity, channel conventions and the two-sided response of scanned plants.

Importing is CPU-only until the graph functions receive an Unreal module.
Names ending in _N are ambiguous. Only the measured file hashes can trigger
a conversion. The original PNG bytes and tangent-space material remain intact.
"""
import hashlib
import json
from pathlib import Path
import re

TABLE = Path(__file__).resolve().parents[1] / "assets" / "foliage_normals.json"
OPAQUE = "/Game/Materials/Megascans/M_MS_FoliageOpaque"
GROWTH = "/Game/Planet/Growth/M_Groundcover"
SWITCH = "UsePlantORT"
# The existing input is tinted albedo times SubsurfaceIntensity (0.32).
# For an identified ORT, replace the constant transmission by the measured
# fraction, retaining any per-instance multiplier relative to that default.
RESPONSE = "return PlantScatter * lerp(1., saturate(PlantMasks.b) / .32, saturate(ActiveORT));"
PINS = ("PlantScatter", "PlantMasks", "ActiveORT")


def records():
    data = json.loads(TABLE.read_text(encoding="utf-8"))
    if data.get("convention") != "OpenGL" or not data.get("assets"):
        raise ValueError("Invalid plant normal convention table")
    for key, row in data["assets"].items():
        planet = row["source"].split("/")[3]
        label = "".join(w.capitalize() for w in key.split("_"))
        prefix = f"/Game/Art/Megascans/Plants/{planet.capitalize()}/{label}"
        expected = [f"{prefix}/MI_MS_{label}"]
        if planet == "arden":
            expected.append(f"/Game/Planet/Growth/MI_MS_{label}")
        source = f"SourceAssets/megascans_downloaded/plants/{planet}/{key}/Textures/"
        if (planet not in ("arden", "kharis") or row["group"] not in ("confirmed", "review_only")
                or not re.fullmatch(re.escape(source) + r"T_[A-Za-z0-9]+_4K_N\.png", row["source"])
                or row["texture"] != f"{prefix}/Textures/T_{label}_N" or row["bindings"] != expected
                or any(not re.fullmatch("[0-9a-f]{64}", row[k]) for k in ("sha256", "ort_sha256"))
                or any(not re.fullmatch("[0-9a-f]{32}", row[k]) for k in ("normal_md5", "ort_md5"))):
            raise ValueError(f"Review plant map identity for {key}")
    return data["assets"]


def ort_file(row):
    return row["source"].removesuffix("_N.png") + "_ORT.png"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def policy(asset, root):
    """Return only decisions affecting the import stamp, after matching both source files."""
    if asset.get("category") != "plants":
        return None
    key = asset["asset_id"]
    row = records().get(key)
    if row is None:
        return None
    maps = asset["texture_maps"]
    if maps.get("orm"):
        raise ValueError(f"{key} now has a separate ORM. Review the source channels")
    for role, path, expected in (("normal", row["source"], row["sha256"]),
                                  ("ort", ort_file(row), row["ort_sha256"])):
        if (root / maps.get(role, "")).resolve() != (root / path).resolve() or sha256(root / path) != expected:
            raise ValueError(f"Recheck {key} {role} source and channel convention")
    return {"kind": "normal_gl" if row["group"] == "confirmed" else "normal",
            "normal": row["sha256"], "ort": row["ort_sha256"], "version": 1}


def package(obj):
    return str(obj.get_path_name()).split(".", 1)[0] if obj else ""


def validate_pair(ue, row, normal, packed):
    """Before binding either plant material, verify the installed pair and its interpretation."""
    for obj, path, name, kind in (
            (normal, row["texture"], row["source"], ue.TextureCompressionSettings.TC_NORMALMAP),
            (packed, row["texture"][:-2] + "_ORM", ort_file(row), ue.TextureCompressionSettings.TC_MASKS)):
        get = obj.get_editor_property
        source = str(get("asset_import_data").get_first_filename()).replace("\\", "/")
        if (package(obj) != path or get("srgb") or get("compression_settings") != kind
                or get("virtual_texture_streaming") or Path(source).name != Path(name).name):
            raise RuntimeError("Unexpected plant texture or source at " + path)
    if row["group"] == "confirmed" and not normal.get_editor_property("flip_green_channel"):
        raise RuntimeError("Run repair_plant_maps.py before rebuilding " + row["texture"])


def property_input(ue, mat, name):
    prop = getattr(ue.MaterialProperty, "MP_" + name)
    return ue.MaterialEditingLibrary.get_material_property_input_node(mat, prop)


def linked(ue, mat, node):
    return list(ue.MaterialEditingLibrary.get_inputs_for_material_expression(mat, node))


def require_parameter(ue, node, name, kind):
    if not isinstance(node, kind) or str(node.get_editor_property("parameter_name")) != name:
        raise RuntimeError("Unexpected input instead of " + name)


def validate_master(ue, mat, path):
    if (not isinstance(mat, ue.Material) or package(mat) != path
            or mat.get_editor_property("blend_mode") != ue.BlendMode.BLEND_OPAQUE
            or mat.get_editor_property("shading_model") != ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE
            or not mat.get_editor_property("two_sided") or not mat.get_editor_property("tangent_space_normal")):
        raise RuntimeError("Expected two-sided opaque foliage at " + path)
    require_parameter(ue, property_input(ue, mat, "NORMAL"), "NormalMap", ue.MaterialExpressionTextureSampleParameter2D)


def opaque_state(ue, mat):
    """Recognize the installed graph and the upgraded version before editing in place."""
    validate_master(ue, mat, OPAQUE)
    packed = property_input(ue, mat, "AMBIENT_OCCLUSION")
    require_parameter(ue, packed, "ORMMap", ue.MaterialExpressionTextureSampleParameter2D)
    if packed.get_editor_property("sampler_type") != ue.MaterialSamplerType.SAMPLERTYPE_MASKS:
        raise RuntimeError("Foliage ORT needs a linear sampler")
    color = property_input(ue, mat, "BASE_COLOR")
    if not isinstance(color, ue.MaterialExpressionMultiply):
        raise RuntimeError("Unexpected foliage color node")
    rgb, tint = linked(ue, mat, color)
    require_parameter(ue, rgb, "BaseColorMap", ue.MaterialExpressionTextureSampleParameter2D)
    require_parameter(ue, tint, "Tint", ue.MaterialExpressionVectorParameter)
    rough = property_input(ue, mat, "ROUGHNESS")
    if not isinstance(rough, ue.MaterialExpressionMultiply) or linked(ue, mat, rough)[0] != packed:
        raise RuntimeError("Missing foliage roughness")
    node = property_input(ue, mat, "SUBSURFACE_COLOR")
    installed = isinstance(node, ue.MaterialExpressionCustom)
    if installed:
        labels = tuple(str(pin.get_editor_property("input_name")) for pin in node.get_editor_property("inputs"))
        if labels != PINS or str(node.get_editor_property("code")) != RESPONSE:
            raise RuntimeError("Unknown foliage transmission shader")
        node, atlas, switch = linked(ue, mat, node)
        require_parameter(ue, switch, SWITCH, ue.MaterialExpressionScalarParameter)
        if atlas != packed or float(switch.get_editor_property("default_value")) != 0.:
            raise RuntimeError("Unexpected ORT binding or default")
    if not isinstance(node, ue.MaterialExpressionMultiply):
        raise RuntimeError("Unexpected foliage transmission node")
    tinted, intensity = linked(ue, mat, node)
    require_parameter(ue, intensity, "SubsurfaceIntensity", ue.MaterialExpressionScalarParameter)
    if tinted != color or abs(float(intensity.get_editor_property("default_value")) - .32) > .00001:
        raise RuntimeError("Unexpected foliage diffusion calibration")
    return installed, node, packed


def install_opaque(ue, mat):
    """Change only the transmission output. Keep the old product and its parameter GUIDs."""
    installed, product, packed = opaque_state(ue, mat)
    if installed:
        return False
    edit = ue.MaterialEditingLibrary
    switch = edit.create_material_expression(mat, ue.MaterialExpressionScalarParameter, -210, 565)
    switch.set_editor_property("parameter_name", SWITCH)
    switch.set_editor_property("default_value", 0.)
    response = edit.create_material_expression(mat, ue.MaterialExpressionCustom, 10, 345)
    inputs = []
    for key in PINS:
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", key)
        inputs.append(pin)
    response.set_editor_property("inputs", inputs)
    response.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    response.set_editor_property("code", RESPONSE)
    for key, (source, output) in zip(PINS, ((product, ""), (packed, "RGB"), (switch, ""))):
        if not edit.connect_material_expressions(source, output, response, key):
            raise RuntimeError("Cannot connect " + key)
    if not edit.connect_material_property(response, "", ue.MaterialProperty.MP_SUBSURFACE_COLOR):
        raise RuntimeError("Cannot connect foliage transmission")
    if not opaque_state(ue, mat)[0]:
        raise RuntimeError("Foliage transmission did not connect")
    return True


def set_packed(ue, mi, active):
    edit = ue.MaterialEditingLibrary
    value = float(active)
    # In 5.8 the set helper can return false after a successful write.
    edit.set_material_instance_scalar_parameter_value(mi, SWITCH, value)
    edit.update_material_instance(mi)
    if float(edit.get_material_instance_scalar_parameter_value(mi, SWITCH)) != value:
        raise RuntimeError("Cannot set plant transmission on " + package(mi))
