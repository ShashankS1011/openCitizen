"""Import the far view of Port Meridian: tiles of one simple skin, coloured per corner.

Run in the editor with -ExecutePythonScript. Outside the editor it only checks the tiles against their list.
"""

from __future__ import annotations

import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = HERE.parents[1] / "SourceAssets/generated/loc_kit"      # meridian_far*: one folder of tiles for each layout
FOLDER = "/Game/Art/Modular/MeridianFar"      # the material; each city has its tiles in a folder of its own below it
MASTER = "M_MeridianFar"
STAMP = "meridian-far-4"

# Corner colour holds the square root of the base colour; alpha the square root of the strength of the light the face gives itself
# (of LightLimit, mean over the face, from the lamps and signs that are really seen there). The hue is one of eight.
# On walls the light gathers in two rooms of five, chosen by their place, in blocks of a storey; the mean stays what it is.
# Surface holds metal and roughness of what is really seen there: most of what makes a tower blue-grey is the sky it mirrors.
# Vary says how much the tones differ within the face: a darker, smoother band in every storey, where the windows light up too.
SHADE = """
float3 cell = floor(Place / float3(420., 420., 360.));
float pick = frac(sin(dot(cell, float3(12.9898, 78.233, 37.719))) * 43758.5453);
float share = saturate(frac(Vary.y + .0005) / .9);
const float3 hues[8] = {float3(1., .55, .2), float3(1., .74, .46), float3(.8, .92, 1.), float3(.1, .8, 1.), float3(.1, 1., .6), float3(1., .2, .8), float3(1., .12, .06), float3(1., .4, .05)};
float3 hue = hues[clamp((int)floor(Vary.y + .0005), 0, 7)];
hue /= dot(hue, float3(.2126, .7152, .0722));
float wall = step(abs(Up.z), .7);
float high = frac(Place.z / 360.);
// Smaller than two points on the screen the rooms run together to their mean, so nothing flickers.
float size = max(length(fwidth(Place)), 1.);
float room = lerp(step(.6, pick), .4, saturate(size / 420. - .5));
// The band fills 45 of 100 parts of a storey and turns into its mean when a storey is smaller than two points.
float band = lerp(step(.3, high) * step(high, .75), .45, saturate(size / 180. - .5));
float dark = Vary.x * (band - .45);
Glow = hue * Tint.a * Tint.a * LightLimit * lerp(1., room / .4 * band / .45, wall);
Metal = Surface.x;
// The city's glass mirrors twice as much as paint or stone.
Mirror = lerp(.5, .92, share);
Rough = clamp(Surface.y - .5 * dark, .08, 1.);
// Fades in between two distances. The noise moves from frame to frame, so the eye sees a smooth change.
float shown = saturate((Away - Fade.x) / max(Fade.y, 1.));
float noise = frac(52.9829189 * frac(dot(Parameters.SvPosition.xy + 5.588238 * View.StateFrameIndexMod8, float2(.06711056, .00583715))));
Mask = shown >= 1. ? 1. : step(noise + .002, shown);
return Tint.rgb * Tint.rgb * (1. - dark);
"""


def validate(source):
    doc = json.loads((source / "meridian_far.json").read_text())
    if doc.get("schema") != "meridian-far-3" or not doc["tiles"]:
        raise ValueError("Not a list of far tiles")
    for tile in doc["tiles"]:
        raw = (source / (tile["id"] + ".glb")).read_bytes()
        if sha256(raw).hexdigest() != tile["sha256"]:
            raise ValueError("Changed tile " + tile["id"])
    return doc


def material(ue, tm):
    assets = ue.EditorAssetLibrary
    if not assets.does_directory_exist(FOLDER):
        assets.make_directory(FOLDER)
    mat, path = tm._material_asset(FOLDER, MASTER, fresh=False)
    tm._enable_mesh_usages(mat, include_nanite=True)
    local = tm._expr(mat, ue.MaterialExpressionLocalPosition, -900, 200)
    tint = tm._expr(mat, ue.MaterialExpressionVertexColor, -900, 0)
    both = tm._expr(mat, ue.MaterialExpressionAppendVector, -700, 0)
    tm._connect(tint, "", both, "A")
    tm._connect(tint, "A", both, "B")
    away = tm._expr(mat, ue.MaterialExpressionDistance, -700, 600)
    tm._connect(tm._expr(mat, ue.MaterialExpressionWorldPosition, -900, 560), "", away, "A")
    tm._connect(tm._expr(mat, ue.MaterialExpressionCameraPositionWS, -900, 680), "", away, "B")
    fade = tm._expr(mat, ue.MaterialExpressionAppendVector, -700, 800)
    for index, (name, usual, pin) in enumerate((("FadeFrom", 600000.0, "A"), ("FadeOver", 200000.0, "B"))):
        value = tm._scalar_param(mat, name, usual, -900, 800 + 120 * index)
        value.set_editor_property("use_custom_primitive_data", True)
        value.set_editor_property("primitive_data_index", index)
        tm._connect(value, "", fade, pin)
    uvs = []
    for index in (0, 1):
        uv = tm._expr(mat, ue.MaterialExpressionTextureCoordinate, -900, 1100 + 120 * index)
        uv.set_editor_property("coordinate_index", index)
        uvs.append(uv)
    kind = ue.CustomMaterialOutputType
    node = tm._custom_node(
        mat,
        SHADE,
        kind.CMOT_FLOAT3,
        [("Tint", both, ""), ("Place", local, ""), ("LightLimit", tm._scalar_param(mat, "LightLimit", 24.0, -900, 400), ""), ("Up", tm._expr(mat, ue.MaterialExpressionVertexNormalWS, -900, 480), ""), ("Away", away, ""), ("Fade", fade, ""), ("Surface", uvs[0], ""), ("Vary", uvs[1], "")],
        -450,
        0,
        extra_outputs=[("Glow", kind.CMOT_FLOAT3), ("Rough", kind.CMOT_FLOAT1), ("Metal", kind.CMOT_FLOAT1), ("Mirror", kind.CMOT_FLOAT1), ("Mask", kind.CMOT_FLOAT1)],
    )
    out = ue.MaterialProperty
    for pin, key in (("return", out.MP_BASE_COLOR), ("Glow", out.MP_EMISSIVE_COLOR), ("Rough", out.MP_ROUGHNESS), ("Metal", out.MP_METALLIC), ("Mirror", out.MP_SPECULAR)):
        if not ue.MaterialEditingLibrary.connect_material_property(node, pin, key):
            raise RuntimeError("Unwired output " + pin)
    # The sun sees the whole tile while the eye sees it fading: a dithered shadow would crawl.
    solid = tm._expr(mat, ue.MaterialExpressionShadowReplace, -150, 300)
    tm._connect(node, "Mask", solid, "Default")
    whole = tm._expr(mat, ue.MaterialExpressionConstant, -300, 420)
    whole.set_editor_property("r", 1.0)
    tm._connect(whole, "", solid, "Shadow")
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_MASKED)
    mat.set_editor_property("opacity_mask_clip_value", 0.5)
    if not ue.MaterialEditingLibrary.connect_material_property(solid, "", out.MP_OPACITY_MASK):
        raise RuntimeError("Unwired mask")
    return tm._finish_material(mat, path)


def run_editor(ue):
    sys.path.insert(0, str(HERE))
    import import_modular_kits as mk
    import tiered_materials as tm

    sources = sorted(p.parent for p in SOURCES.glob("meridian_far*/meridian_far.json"))
    if not sources:
        raise RuntimeError("No tiles below " + str(SOURCES))
    lists = [(source, validate(source)) for source in sources]
    assets = ue.EditorAssetLibrary
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    paint = material(ue, tm)
    for source, tile in ((source, tile) for source, doc in lists for tile in doc["tiles"]):
        final = f"{FOLDER}/{source.name.removeprefix('meridian_')}/SM_{tile['id']}"
        stamp = STAMP + "-" + tile["sha256"][:16]
        if mk._is_up_to_date([final], stamp):
            continue
        mesh = mk._import_glb_static_mesh(source / (tile["id"] + ".glb"), FOLDER + "/_Staging", final)
        if not editor.has_vertex_colors(mesh):
            raise RuntimeError("No corner colours on " + final)
        if editor.get_num_uv_channels(mesh, 0) < 2:
            raise RuntimeError("No surface values on " + final)
        box = mesh.get_bounding_box()
        settings = mesh.get_editor_property("nanite_settings")
        settings.set_editor_property("enabled", True)
        settings.set_editor_property("position_precision", -3)
        settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.PERCENT_TRIANGLES)
        settings.set_editor_property("fallback_percent_triangles", 0.02)
        # Every applied change builds the mesh again: the paint, last, does it once for all of them.
        editor.set_nanite_settings(mesh, settings, False)
        for slot in range(len(mesh.get_editor_property("static_materials"))):
            mesh.set_material(slot, paint)
        assets.set_metadata_tag(mesh, "SourceStamp", stamp)
        if not assets.save_asset(final, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + final)
        ue.log(f"[meridian-far] saved {tile['id']} triangles={tile['triangles']} box={box.min} {box.max}")
    for source, doc in lists:
        ue.log(f"[meridian-far] verified {source.name}: {len(doc['tiles'])} tiles")


def main():
    try:
        import unreal
    except ImportError:
        tiles = validate(Path(sys.argv[1]))["tiles"]
        print(f"checked {len(tiles)} tiles, {sum(t['triangles'] for t in tiles):,} triangles")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
