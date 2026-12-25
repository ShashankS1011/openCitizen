"""Import the people seen at a distance (Tools/blender/build_street_wear.py): one section, painted, on the mannequin's skeleton.

SPACEGAME_STREET_ROLES can restrict the import to a comma separated list.
"""
import json
import os
from pathlib import Path
import sys

import unreal

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(ROOT/"Tools")]
from import_skeletal_source import import_skeletal_source
from orbital_fabrics import CIVILIAN, DYE_DEPTH, PROFILES, linear, palette

SRC = ROOT/"SourceAssets/generated/street_wear"
TARGET = "/Game/Characters/People/StreetWear"
SKELETON = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"


# Every haircut is on the head, and a beard and a moustache. Worn: the number of the cut, and 16 more for a beard, 32 for a moustache.
# (import_far_crowd.py has the same words for the instanced crowd.)
FOLD = """float2 of = round(float2(Cuts.x, 1. - Cuts.y));
float worn = round(Worn), lip = step(31.5, worn), chin = step(15.5, worn - 32. * lip), cut = worn - 32. * lip - 16. * chin;
bool off = of.x > 8.5 && of.x < 10.5 ? (of.x < 9.5 ? chin : lip) < .5 : (of.x > .5 && abs(of.x - cut) > .5 && abs(of.y - cut) > .5);
if (cut > 10.5 && of.x == 6. && of.y == 7.) { off = false; }
return off ? Away : float3(0., 0., 0.);"""


# Up close the caps of hair looked like helmets: smooth, shining, with an even outline. The outline is eaten away lock by lock where the
# hair is seen edge-on, long hair ends in locks of unlike length, and the locks differ in shade. Worked out in Tools/blender (hair.osl in
# the desk's look_agent/cap): keep the two alike. At is the point before the bones move it, in cm.
LOCKS = """struct FLocks
{
    float Hash(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
    float Noise(float x, float y, float wrap)
    {
        float2 i = floor(float2(x, y)), f = float2(x, y) - i; f = f * f * (3. - 2. * f);
        float a = i.x - wrap * floor(i.x / wrap), b = i.x + 1. - wrap * floor((i.x + 1.) / wrap);
        return lerp(lerp(Hash(float2(a, i.y)), Hash(float2(b, i.y)), f.x), lerp(Hash(float2(a, i.y + 1.)), Hash(float2(b, i.y + 1.)), f.x), f.y);
    }
} Of;
if (abs(What - .5) > .05 || Broken < .5) { return float2(1., .5); }
float turn = atan2(At.x, At.y) / 6.2831853 + .5, along = At.z * .16 - length(At.xy) * .10;
turn += .035 * (Of.Noise(turn * 7., along * 1.3, 7.) - .5);
float shade = .55 * Of.Noise(turn * 44., along * 1.1, 44.) + .45 * Of.Noise(turn * 150., along * 2.2 + 7., 150.);
float keep = step(.02, abs(dot(Out, Eye)) * 2.3 - 1.3 * shade);
float2 of = round(float2(Cuts.x, 1. - Cuts.y));
float lock = .65 * Of.Noise(turn * 30., 3., 30.) + .35 * Of.Noise(turn * 110., 5., 110.);
if (Hem > 1. && of.x == 5. && of.y == 8. && At.z < Hem + 5.5 * lock * lock + .8 * lock) { keep = 0.; }
return float2(keep, shade);"""


def material():
    from build_content import material_asset, expr, custom_node, connect_property, finish
    mat, path = material_asset(TARGET, "M_StreetPeople")
    unreal.MaterialEditingLibrary.set_base_material_usage(mat, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
    # Hems and collars are single sheets here.
    mat.set_editor_property("two_sided", True)
    paint = expr(mat, unreal.MaterialExpressionVertexColor, -720, -320)
    params = []
    # What a point is comes in the alpha: 0 cloth, a half hair, 1 skin. Skin and hair are painted as shading only (SKIN and
    # HAIR in build_street_wear.py are the brightest values), the colours are those of the person.
    for k, (name, usual) in enumerate((("Dye", (1., 1., 1.)), ("SkinTone", (.236, .105, .068)), ("HairTone", (.022, .013, .009)),
                                      ("OwnDrill", (1., 1., 1.)), ("OwnSecond", (1., 1., 1.)), ("OwnAccent", (1., 1., 1.)),
                                      ("BaseDrill", (0., 0., 0.)), ("BaseSecond", (0., 0., 0.)), ("BaseAccent", (0., 0., 0.)))):
        p = expr(mat, unreal.MaterialExpressionVectorParameter, -720, -40+190*k)
        p.set_editor_property("parameter_name", name)
        p.set_editor_property("default_value", unreal.LinearColor(*usual, 1.))
        params.append((name, p, ""))
    depth = expr(mat, unreal.MaterialExpressionScalarParameter, -720, -480)
    depth.set_editor_property("parameter_name", "DyeDepth")
    depth.set_editor_property("default_value", DYE_DEPTH)
    cuts = expr(mat, unreal.MaterialExpressionTextureCoordinate, -720, 560)
    # What a cloth is dyed with stands where the hair has its cuts: DYED in build_street_wear.py. The importer turns V over.
    base = custom_node(mat, """float hair = saturate(What * 2.), skin = saturate(What * 2. - 1.);
float second = 1. - Which.y;
float3 one = float3(1., 1., 1.);
float3 own = lerp(one, OwnDrill.rgb, saturate(-Which.x)) * lerp(one, OwnSecond.rgb, saturate(second)) * lerp(one, OwnAccent.rgb, saturate(-second));
own = lerp(own, one, saturate(What * 8.));
// Dust, rubbed edges and bare thread lie on the cloth and do not change with its dye: multiplied like the cloth, the seams, pockets and
// cuffs of a brown coat dyed teal glowed bright blue. What the dye of the outfit alone explains is dyed, the rest is added as it is.
float3 seen = pow(saturate(Paint.rgb), 2.2);
float3 woven = BaseDrill.rgb * saturate(-Which.x) + BaseSecond.rgb * saturate(second) + BaseAccent.rgb * saturate(-second);
float3 share = seen / max(woven, .0007);
float cloth = min(share.r, min(share.g, share.b));
float3 dyed = woven * pow(max(own, 1.e-4), 1. / Depth) * cloth + seen - woven * cloth;
float known = step(.0005, max(woven.r, max(woven.g, woven.b))) * (1. - saturate(What * 8.));
float3 worn = lerp(pow(seen, lerp(Depth, 1., hair)) * own, pow(max(dyed, 0.), Depth), known);
return saturate(worn * lerp(lerp(Dye.rgb, HairTone.rgb / .70, hair), SkinTone.rgb / .80, skin));""",
                       unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                       [("Paint", paint, ""), ("What", paint, "A"), ("Depth", depth, ""), ("Which", cuts, ""), *params], -300, -300)
    rough = custom_node(mat, "return What < .75 ? lerp(.80, .56, saturate(What * 2.)) : .52;", unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                        [("What", paint, "A")], -300, 60)
    # All haircuts are on the head. The ones this person does not wear shrink to one point and are never drawn.
    worn = expr(mat, unreal.MaterialExpressionScalarParameter, -720, 660)
    worn.set_editor_property("parameter_name", "Cut")
    worn.set_editor_property("default_value", 1.)
    place = expr(mat, unreal.MaterialExpressionWorldPosition, -720, 760)
    middle = expr(mat, unreal.MaterialExpressionObjectPositionWS, -720, 860)
    away = expr(mat, unreal.MaterialExpressionSubtract, -500, 800)
    unreal.MaterialEditingLibrary.connect_material_expressions(middle, "", away, "A")
    unreal.MaterialEditingLibrary.connect_material_expressions(place, "", away, "B")
    # A difference of two world positions is still a large-world number, which custom code cannot take.
    near = expr(mat, unreal.MaterialExpressionTruncateLWC, -400, 800)
    unreal.MaterialEditingLibrary.connect_material_expressions(away, "", near, "")
    fold = custom_node(mat, FOLD,
                       unreal.CustomMaterialOutputType.CMOT_FLOAT3, [("Cuts", cuts, ""), ("Worn", worn, ""), ("Away", near, "")], -300, 640)
    # By this the game knows that the number may carry a beard (older figures would lose all their hair by it),
    # and from two on that there is a knot with a fringe, cut 11. It changes nothing.
    bearded = expr(mat, unreal.MaterialExpressionScalarParameter, -720, 960)
    bearded.set_editor_property("parameter_name", "Bearded")
    bearded.set_editor_property("default_value", 2.)
    fold = custom_node(mat, "return Fold * saturate(Bearded + 1.);", unreal.CustomMaterialOutputType.CMOT_FLOAT3, [("Fold", fold, ""), ("Bearded", bearded, "")], -120, 640)
    # The hair broken up (LOCKS); the game sets Broken to one for it, at nought they are smooth caps.
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    broken, hem, here = (expr(mat, unreal.MaterialExpressionScalarParameter, -720, y) for y in (1060, 1160, 1660))
    for node, name, usual in ((broken, "Broken", 0.), (hem, "Hem", 0.), (here, "Here", 1.)):
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", usual)
    rest = expr(mat, unreal.MaterialExpressionPreSkinnedPosition, -720, 1260)
    at = expr(mat, unreal.MaterialExpressionVertexInterpolator, -500, 1260)
    unreal.MaterialEditingLibrary.connect_material_expressions(rest, "", at, "VS")
    out = expr(mat, unreal.MaterialExpressionPixelNormalWS, -720, 1360)
    eye = expr(mat, unreal.MaterialExpressionCameraVectorWS, -720, 1460)
    locks = custom_node(mat, LOCKS, unreal.CustomMaterialOutputType.CMOT_FLOAT2,
                        [("At", at, ""), ("What", paint, "A"), ("Broken", broken, ""), ("Hem", hem, ""), ("Cuts", cuts, ""), ("Out", out, ""), ("Eye", eye, "")], -300, 1160)
    base = custom_node(mat, """float s = Locks.y;
return Base * (abs(What - .5) > .05 || Broken < .5 ? 1. : lerp(.5, 1.5, s * s * (3. - 2. * s)));""", unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                       [("Base", base, ""), ("Locks", locks, ""), ("What", paint, "A"), ("Broken", broken, "")], -100, -300)
    rough = custom_node(mat, "return abs(What - .5) > .05 ? Rough : lerp(Rough, .74, saturate(Broken));", unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                        [("Rough", rough, ""), ("What", paint, "A"), ("Broken", broken, "")], -100, 60)
    # What is eaten away is laid on first, or heads would shrink.
    normal = expr(mat, unreal.MaterialExpressionVertexNormalWS, -720, 1560)
    fold = custom_node(mat, "return Fold + (dot(Fold, Fold) > 0. || abs(What - .5) > .05 ? 0. : .45 * saturate(Broken)) * Out;", unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                       [("Fold", fold, ""), ("What", paint, "A"), ("Broken", broken, ""), ("Out", normal, "")], 40, 640)
    # Here: how much of the figure is left while the full body takes over (SpaceChangeOver.cpp), another grain in each frame.
    keep = custom_node(mat, """if (Here > .999) { return Locks.x; }
float grain = frac(52.9829189 * frac(dot(Parameters.SvPosition.xy + 5.588238 * float(View.StateFrameIndexMod8), float2(.06711056, .00583715))));
return grain < Here ? Locks.x : 0.;""", unreal.CustomMaterialOutputType.CMOT_FLOAT1, [("Locks", locks, ""), ("Here", here, "")], -100, 1160)
    prop = unreal.MaterialProperty
    connect_property(keep, "", prop.MP_OPACITY_MASK)
    connect_property(base, "", prop.MP_BASE_COLOR)
    connect_property(rough, "", prop.MP_ROUGHNESS)
    connect_property(fold, "", prop.MP_WORLD_POSITION_OFFSET)
    # Hair at a tenth: with the sheen of cloth the sky lay on every dark head as grey.
    shine = custom_node(mat, "return What < .75 ? lerp(.24, .10, saturate(What * 2.)) : .24;", unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                        [("What", paint, "A")], -300, 210)
    connect_property(shine, "", prop.MP_SPECULAR)
    return finish(mat, path)


def dressed(look, role):
    """The material with the dyes of this outfit, which SpaceMetaHuman.cpp needs to work out what a person's own dye does to them.
    Sealed suits and uniforms keep their livery close up, so they get none here."""
    role = role.removesuffix("_head02")      # (the same clothes on the other person with this body)
    name = f"MI_StreetWear_{role}"
    path = f"{TARGET}/{name}"
    assets = unreal.EditorAssetLibrary
    mi = assets.load_asset(path) if assets.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, TARGET, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    edit = unreal.MaterialEditingLibrary
    edit.set_material_instance_parent(mi, look)
    colours = palette(role) if PROFILES[role][0] in CIVILIAN else {}
    for cloth in ("Drill", "Second", "Accent") if colours else ():
        edit.set_material_instance_vector_parameter_value(mi, f"Base{cloth}", unreal.LinearColor(*linear(colours[cloth][0]), 1.))
    # How low its long hair hangs, in cm from the ground (street_hair_ends.json, measured on the figures).
    ends = json.loads((HERE.parent/"street_hair_ends.json").read_text(encoding="utf8"))
    edit.set_material_instance_scalar_parameter_value(mi, "Hem", float(ends.get(role, 0.)))
    if not assets.save_loaded_asset(mi, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {name}")
    return mi


def main():
    assets = unreal.EditorAssetLibrary
    asked = [r for r in os.environ.get("SPACEGAME_STREET_ROLES", "").split(",") if r]
    roles = asked or sorted(p.stem for p in SRC.glob("*.json"))
    if not roles:
        raise RuntimeError(f"Nothing in {SRC}")
    for role in roles:
        spec = json.loads((SRC/f"{role}.json").read_text(encoding="utf8"))
        if spec["bones"] != 79 or spec["sections"] != 1 or not 9000 < spec["triangles"] < 24000 or not 140. < spec["height_cm"] < 205.:
            raise ValueError(f"Check the figure for {role}: {spec}")
    assets.make_directory(TARGET)
    skeleton = assets.load_asset(SKELETON)
    if not isinstance(skeleton, unreal.Skeleton):
        raise RuntimeError("The mannequin's skeleton is missing")
    look = material()
    if "--look" in sys.argv:      # (only the material and the dyes: the figures stay as they are)
        for role in {r.removesuffix("_head02") for r in roles}:
            dressed(look, role)
        unreal.log(f"[StreetWear] the look of {len(roles)} people")
        return
    for role in roles:
        name = f"SK_StreetWear_{role}"
        body = import_skeletal_source(name, SRC/f"{name}.fbx", TARGET, skeleton=skeleton, paint=True)
        if body.get_editor_property("skeleton") != skeleton:
            raise RuntimeError(f"{name} came in on another skeleton")
        slots = list(body.get_editor_property("materials"))
        if len(slots) != 1:
            raise ValueError(f"{name} has {len(slots)} materials")
        slots[0].set_editor_property("material_interface", dressed(look, role))
        body.set_editor_property("materials", slots)
        if not assets.save_loaded_asset(body, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save {name}")
    unreal.log(f"[StreetWear] {len(roles)} people for the distance")


main()
