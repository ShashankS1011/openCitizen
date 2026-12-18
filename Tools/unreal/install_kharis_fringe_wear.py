"""Install the optional Karris yard map on copies of the active ground programs.

Use after building the ground and, if present, the biome derivatives. The master,
the dry shader and the original caravan masks are never edited. This script
requires only the stock Python library in addition to the UE editor API.
"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import specialize_ground as ground  # noqa: E402

UNIVERSAL = ground.UNIVERSAL
DESERT = UNIVERSAL + "_Desert34"
FOLDER = "/Game/Planet/Ground"
ROUTES = FOLDER + "/T_KarrisRoutes"
MAP = FOLDER + "/T_KarrisYards36"
PIN = "TWayfield"
PARAM = "KarrisYards36"
TAG = "KarrisYards36Source"
MAP_TAG = "KarrisYards36Pixels"
MAP_SOURCE = Path("SourceAssets/generated/kharis/Wayfield_Fringe.png")
PLAN = Path("Content/Places/CityInteriors/mos_karran_fringe_v1.json")


def derivative(parent):
    if parent not in (UNIVERSAL, DESERT):
        raise ValueError("Unsupported parent " + parent)
    return parent + "_Yards36"


def stamp(path, plan):
    doc = json.loads(path.with_suffix(".json").read_text())
    data = path.read_bytes()
    digest = sha256(data).hexdigest()
    original = path.with_name("Wayfield.png")
    if (
        data[:8] != b"\x89PNG\r\n\x1a\n"
        or struct.unpack(">IIBB", data[16:26]) != (4096, 4096, 8, 6)
        or doc.get("schema") != "karris_yards_v1"
        or doc.get("metres") != 3584
        or doc.get("side") != 4096
        or doc.get("texture_sha256") != digest
        or doc.get("survey_sha256") != sha256(plan.read_bytes()).hexdigest()
        or (original.exists() and doc.get("parent_sha256") != sha256(original.read_bytes()).hexdigest())
    ):
        raise ValueError("Stale or incompatible Karris yard survey")
    return digest


def package(obj):
    return obj.get_path_name().split(".", 1)[0]


def check_texture(ue, texture, expected):
    if (
        not texture
        or package(texture) != expected
        or texture.get_editor_property("compression_settings") != ue.TextureCompressionSettings.TC_MASKS
        or texture.get_editor_property("srgb")
        or texture.get_editor_property("virtual_texture_streaming")
        or not texture.get_editor_property("never_stream")
    ):
        raise RuntimeError("Expected the original linear, resident masks format at " + expected)


def check_parent(ue, path, source):
    shader, pins, code = source
    if (
        package(shader) != path
        or not {PIN, "TTrackBed", "WayLocal", "WayForward", "WayAcross"} <= set(pins)
        or code.count("Texture2DSampleGrad(TWayfield,") != 1
        or ".5+displaced/3584." not in code
        or (path == DESERT and not code.startswith("// Terrain climate 34 Desert "))
    ):
        raise RuntimeError("Expected the current Wayfield graph at " + path)
    pin = pins[PIN]
    if (
        not isinstance(pin, ue.MaterialExpressionTextureObject)
        or isinstance(pin, ue.MaterialExpressionTextureObjectParameter)
        or pin.get_editor_property("sampler_type") != ue.MaterialSamplerType.SAMPLERTYPE_MASKS
    ):
        raise RuntimeError("Unexpected binding. Keep the master intact at " + path)
    check_texture(ue, pin.get_editor_property("texture"), ROUTES)


def fingerprint(path, code):
    return path + " " + sha256(code.encode()).hexdigest()


def check_derivative(ue, parent, source, installed):
    path = derivative(parent)
    node, links, actual = ground.graph(ue, path)
    base, pins, code = source
    if (
        node == base
        or package(node) != path
        or list(links) != list(pins)
        or any(
            ground.signature(ue, links[k]) != ground.signature(ue, pins[k])
            for k in pins
            if k != PIN or not installed
        )
    ):
        raise RuntimeError("Incompatible pins or source at " + path)
    if not installed:
        if actual != code:
            raise RuntimeError("The ground copy has different code at " + path)
        return
    assets = ue.EditorAssetLibrary
    owned = assets.get_metadata_tag(assets.load_asset(path), TAG)
    pin = links[PIN]
    if (
        owned != fingerprint(parent, actual)
        or not isinstance(pin, ue.MaterialExpressionTextureObjectParameter)
        or str(pin.get_editor_property("parameter_name")) != PARAM
        or pin.get_editor_property("sampler_type") != pins[PIN].get_editor_property("sampler_type")
    ):
        raise RuntimeError("Refusing an unknown material at " + path)
    check_texture(ue, pin.get_editor_property("texture"), MAP)


def install(ue):
    import build_content as content

    root = Path(content.PROJECT)
    source_path = root / MAP_SOURCE
    digest = stamp(source_path, root / PLAN)
    assets = ue.EditorAssetLibrary
    edit = ue.MaterialEditingLibrary
    active = [UNIVERSAL]
    if assets.does_asset_exist(DESERT):
        active.append(DESERT)
    sources = {p: ground.graph(ue, p) for p in active}
    changed = []
    for p, original in sources.items():
        check_parent(ue, p, original)
        path = derivative(p)
        if assets.does_asset_exist(path):
            check_derivative(ue, p, original, True)
            if original[2] != ground.graph(ue, path)[2]:
                changed.append(path)
    image = assets.load_asset(MAP) if assets.does_asset_exist(MAP) else None
    if image:
        check_texture(ue, image, MAP)
        owner = assets.get_metadata_tag(image, MAP_TAG)
        if not owner:
            raise RuntimeError("Unexpected texture at " + MAP)
        if owner != digest:
            changed.append(MAP)
    if changed:
        from pbr_snapshot import editor_snapshot

        editor_snapshot(ue, changed, "kharis_fringe_wear36")
    if not image or MAP in changed:
        image = content.import_texture(str(source_path), FOLDER, MAP.rsplit("/", 1)[1], "data")
        check_texture(ue, image, MAP)
        assets.set_metadata_tag(image, MAP_TAG, digest)
        if not assets.save_asset(MAP, only_if_is_dirty=False):
            raise RuntimeError("Cannot save " + MAP)
    for p, original in sources.items():
        path = derivative(p)
        ref = original[1][PIN].get_editor_property("texture")
        for key in ("lod_bias", "max_texture_size", "filter", "mip_gen_settings", "compression_no_alpha"):
            if ref.get_editor_property(key) != image.get_editor_property(key):
                raise RuntimeError("Mismatched texture settings at " + key)
        fresh = not assets.does_asset_exist(path)
        if fresh and not assets.duplicate_asset(p, path):
            raise RuntimeError("Cannot duplicate " + p)
        check_derivative(ue, p, original, not fresh)
        mat = assets.load_asset(path)
        shader, pins, code = ground.graph(ue, path)
        if fresh:
            binding = edit.create_material_expression(
                mat, ue.MaterialExpressionTextureObjectParameter, -1520, 4410
            )
            binding.set_editor_property("parameter_name", PARAM)
            binding.set_editor_property("texture", image)
            binding.set_editor_property("sampler_type", pins[PIN].get_editor_property("sampler_type"))
            if not edit.connect_material_expressions(binding, "", shader, PIN):
                raise RuntimeError("Cannot connect " + PIN + " in " + path)
        if code != original[2]:
            shader.set_editor_property("code", original[2])
        if fresh or code != original[2] or MAP in changed:
            assets.set_metadata_tag(mat, TAG, fingerprint(p, original[2]))
            check_derivative(ue, p, original, True)
            edit.recompile_material(mat)
            if not assets.save_asset(path, only_if_is_dirty=False):
                raise RuntimeError("Cannot save " + path)
        check_derivative(ue, p, original, True)
        check_parent(ue, p, ground.graph(ue, p))
        if ground.graph(ue, p)[2] != original[2] or ground.graph(ue, path)[2] != original[2]:
            raise RuntimeError("Original or derivative program differs at " + path)
        ue.log(
            f"[KharisFringeWear] Verified {path} HLSL={sha256(original[2].encode()).hexdigest()} mask={digest}"
        )


if __name__ == "__main__":
    import unreal

    install(unreal)
