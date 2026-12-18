"""Import distance-only civilian meshes on the game's existing mannequin skeleton.

Build with Tools/blender/build_street_lods.py first. One section, one shared
material and dye mask, no clothing components, morphs or physics assets.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from import_skeletal_source import import_skeletal_source

SRC = ROOT / "SourceAssets/generated/street_lods"
TARGET = "/Game/Characters/People/Street"
SKELETON = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"


def plan():
    report = json.loads((SRC / "report.json").read_text(encoding="utf8"))
    roles = {"pilot", "trader", "traveller", "bartender", "mechanic", "dock_master"}
    if set(report) != roles:
        raise ValueError(f"Expected the six street casts, found {sorted(report)}")
    for role, spec in sorted(report.items()):
        if (spec["bones"] != 88 or spec["sections"] != 1 or spec["triangles"] > 5800
                or spec["max_bone_error_cm"] > .01 or spec["max_bounds_error_cm"] > 1.5):
            raise ValueError(f"Street import failed geometry validation for {role}")
        name = f"SK_Street_{role}"
        source = SRC / (name + ".fbx")
        if not source.is_file():
            raise FileNotFoundError(str(source))
        yield name, source


def material():
    from build_content import material_asset, expr, constant, custom_node, connect_property, finish
    mesh, path = material_asset(TARGET, "M_StreetWear")
    unreal.MaterialEditingLibrary.set_base_material_usage(mesh, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
    vc = expr(mesh, unreal.MaterialExpressionVertexColor, -720, -320)
    dye = expr(mesh, unreal.MaterialExpressionVectorParameter, -720, -40)
    dye.set_editor_property("parameter_name", "Tint")
    dye.set_editor_property("default_value", unreal.LinearColor(1., 1., 1., 1.))
    # Colours are exported in sRGB. The alpha mask keeps skin and eyes neutral.
    shader = """return pow(saturate(Paint.rgb), 2.2) * lerp(float3(1., 1., 1.), Dye.rgb, saturate(Cloth));"""
    base = custom_node(mesh, shader, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                       [("Paint", vc, ""), ("Cloth", vc, "A"), ("Dye", dye, "")], -300, -300)
    prop = unreal.MaterialProperty
    connect_property(base, "", prop.MP_BASE_COLOR)
    connect_property(constant(mesh, .68, 110), "", prop.MP_ROUGHNESS)
    connect_property(constant(mesh, .24, 210), "", prop.MP_SPECULAR)
    return finish(mesh, path)


def main():
    jobs = list(plan())
    assets = unreal.EditorAssetLibrary
    assets.make_directory(TARGET)
    skeleton = assets.load_asset(SKELETON)
    if not isinstance(skeleton, unreal.Skeleton):
        raise RuntimeError("The people must be imported before street LODs")
    wear = material()
    for name, path in jobs:
        body = import_skeletal_source(name, path, TARGET, skeleton=skeleton, paint=True)
        if body.get_editor_property("skeleton") != skeleton:
            raise RuntimeError("Unexpected imported skeleton for " + name)
        slots = list(body.get_editor_property("materials"))
        if len(slots) != 1:
            raise ValueError(f"Expected a single material in {name}, got {len(slots)}")
        slots[0].set_editor_property("material_interface", wear)
        body.set_editor_property("materials", slots)
        if hasattr(body, "get_bounds"):
            height = body.get_bounds().box_extent.z * 2.
            if not 135. < height < 220.:
                raise ValueError(f"Bad figure height for {name}, {height:.3f}cm")
        if not assets.save_loaded_asset(body, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save {name}")
        unreal.log(f"[Street] Imported {name}")
    unreal.log(f"[Street] Finished {len(jobs)} characters")


if __name__ == "__main__":
    import unreal
    main()
