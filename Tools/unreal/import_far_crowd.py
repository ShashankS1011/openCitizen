"""The material of the far crowd (-FarCrowd) and, when they are there, the reduced figures that wear it.

M_StreetPeopleFar has the maths of M_StreetPeople (import_street_wear.py: keep the two alike), but the colours and the haircut
of a person come with each instance, because all instances of a figure share one material. The order of the sixteen numbers is
FIELDS below; SpaceFarCrowd.cpp fills them. Today's figures keep their own material.

Figures: SourceAssets/generated/far_crowd/{mid,far}/SK_Far*.fbx with a .json beside each. None there is no fault.
"""
import json
from pathlib import Path
import sys

import unreal

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(ROOT/"Tools")]
from import_skeletal_source import import_skeletal_source
from orbital_fabrics import DYE_DEPTH

SRC = ROOT/"SourceAssets/generated/far_crowd"
TARGET = "/Game/Characters/People/FarCrowd"      # (inside People, which is always cooked)
SKELETON = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"
NAME = "M_StreetPeopleFar"
FIELDS = (("SkinTone", 0, (.236, .105, .068)), ("HairTone", 3, (.022, .013, .009)), ("OwnDrill", 6, (1., 1., 1.)),
          ("OwnSecond", 9, (1., 1., 1.)), ("OwnAccent", 12, (1., 1., 1.)))
CUT = 15
LIMIT = {"mid": 7500, "far": 2200}


def usage(wanted):
    """The engine's flag by its name without case or underscores: the spelling in Python is generated."""
    plain = wanted.replace("_", "").lower()
    found = [n for n in dir(unreal.MaterialUsage) if n.replace("_", "").lower() == plain]
    if len(found) != 1:
        raise RuntimeError(f"No material usage {wanted}: {[n for n in dir(unreal.MaterialUsage) if n.startswith('MATUSAGE')]}")
    return getattr(unreal.MaterialUsage, found[0])


def flagged(mat):
    edit = unreal.MaterialEditingLibrary
    return [n for n in ("MATUSAGE_SkeletalMesh", "MATUSAGE_InstancedSkinnedMesh") if not edit.has_material_usage(mat, usage(n))]


def material():
    from build_content import material_asset, expr, custom_node, connect_property, finish
    mat, path = material_asset(TARGET, NAME)
    edit = unreal.MaterialEditingLibrary
    for name in ("MATUSAGE_SkeletalMesh", "MATUSAGE_InstancedSkinnedMesh"):
        edit.set_base_material_usage(mat, usage(name), True)
    mat.set_editor_property("two_sided", True)
    paint = expr(mat, unreal.MaterialExpressionVertexColor, -720, -320)
    cuts = expr(mat, unreal.MaterialExpressionTextureCoordinate, -720, 560)
    own = []
    for k, (name, at, usual) in enumerate(FIELDS):
        p = expr(mat, unreal.MaterialExpressionPerInstanceCustomData3Vector, -720, -40+190*k)
        p.set_editor_property("data_index", at)
        p.set_editor_property("const_default_value", unreal.LinearColor(*usual, 1.))
        own.append((name, p, ""))
    base = custom_node(mat, f"""float hair = saturate(What * 2.), skin = saturate(What * 2. - 1.);
float second = 1. - Which.y;
float3 one = float3(1., 1., 1.);
float3 own = lerp(one, OwnDrill, saturate(-Which.x)) * lerp(one, OwnSecond, saturate(second)) * lerp(one, OwnAccent, saturate(-second));
own = lerp(own, one, saturate(What * 8.));
return saturate(pow(saturate(Paint.rgb), 2.2 * lerp({DYE_DEPTH:.5f}, 1., hair)) * own * lerp(lerp(one, HairTone / .70, hair), SkinTone / .80, skin));""",
                       unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                       [("Paint", paint, ""), ("What", paint, "A"), ("Which", cuts, ""), *own], -300, -300)
    one = unreal.CustomMaterialOutputType.CMOT_FLOAT1
    rough = custom_node(mat, "return What < .75 ? lerp(.80, .56, saturate(What * 2.)) : .52;", one, [("What", paint, "A")], -300, 60)
    shine = custom_node(mat, "return What < .75 ? lerp(.24, .10, saturate(What * 2.)) : .24;", one, [("What", paint, "A")], -300, 210)
    # The haircuts this person does not wear shrink to one point. In the vertex shader the object's position is that of the instance.
    worn = expr(mat, unreal.MaterialExpressionPerInstanceCustomData, -720, 660)
    worn.set_editor_property("data_index", CUT)
    worn.set_editor_property("const_default_value", 1.)
    place = expr(mat, unreal.MaterialExpressionWorldPosition, -720, 760)
    middle = expr(mat, unreal.MaterialExpressionObjectPositionWS, -720, 860)
    away = expr(mat, unreal.MaterialExpressionSubtract, -500, 800)
    near = expr(mat, unreal.MaterialExpressionTruncateLWC, -400, 800)
    for a, b, pin in ((middle, away, "A"), (place, away, "B"), (away, near, "")):
        if not edit.connect_material_expressions(a, "", b, pin):
            raise RuntimeError("The fold of the haircuts is not connected")
    fold = custom_node(mat, "float2 of = round(float2(Cuts.x, 1. - Cuts.y)); return (of.x > .5 && abs(of.x - Worn) > .5 && abs(of.y - Worn) > .5) ? Away : float3(0., 0., 0.);",
                       unreal.CustomMaterialOutputType.CMOT_FLOAT3, [("Cuts", cuts, ""), ("Worn", worn, ""), ("Away", near, "")], -300, 640)
    prop = unreal.MaterialProperty
    for node, pin in ((base, prop.MP_BASE_COLOR), (rough, prop.MP_ROUGHNESS), (shine, prop.MP_SPECULAR), (fold, prop.MP_WORLD_POSITION_OFFSET)):
        connect_property(node, "", pin)
    finish(mat, path)
    # A packaged game cannot add the flag afterwards: without it the crowd would stand there in the grey default material.
    missing = flagged(unreal.EditorAssetLibrary.load_asset(path))
    if missing:
        raise RuntimeError(f"{NAME} was saved without {missing}")
    return mat


def figures(look):
    assets = unreal.EditorAssetLibrary
    skeleton = assets.load_asset(SKELETON)
    if not isinstance(skeleton, unreal.Skeleton):
        raise RuntimeError("The mannequin's skeleton is missing")
    made = 0
    for size, limit in LIMIT.items():
        for source in sorted((SRC/size).glob("SK_Far*.fbx")):
            role = source.stem.split("_", 2)[2]
            spec = json.loads((SRC/size/f"{role}.json").read_text(encoding="utf8"))
            # 79 bones in the order of the big figures: all share the same poses.
            if spec["bones"] != 79 or spec["sections"] != 1 or not 300 < spec["triangles"] <= limit:
                raise ValueError(f"Check {source.name}: {spec}")
            body = import_skeletal_source(source.stem, source, TARGET, skeleton=skeleton, paint=True)
            slots = list(body.get_editor_property("materials"))
            if body.get_editor_property("skeleton") != skeleton or len(slots) != 1:
                raise RuntimeError(f"{source.name} came in with another skeleton or {len(slots)} materials")
            slots[0].set_editor_property("material_interface", look)
            body.set_editor_property("materials", slots)
            if not assets.save_loaded_asset(body, only_if_is_dirty=False):
                raise RuntimeError(f"Could not save {source.stem}")
            made += 1
    return made


def main():
    unreal.EditorAssetLibrary.make_directory(TARGET)
    look = material()
    unreal.log(f"[FarCrowd] {NAME} with both usage flags, {figures(look)} reduced figures")


if __name__ == "__main__":
    main()
