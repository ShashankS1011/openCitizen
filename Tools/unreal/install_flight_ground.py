"""Profile Arden's visible terrain detail at a fixed native resolution.

The close treatment, the survey treatment and the grass overlay come from
the same calibrated source. No duplicate graph uses a lower texture limit.
"""
import sys
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import specialize_ground as sg
import living_lowland as low
import install_arden_inland as inland

SURVEY = "_Survey24"
FOOTPRINT = "_Footprint24"
FIELD = "_Field24"
ISOLATE = "_PlainOnly24"
INTERIOR = "_FieldInterior24"
FOOTHILLS = "_FieldLow24"
MODES = (SURVEY, FOOTPRINT, FIELD, ISOLATE, INTERIOR, FOOTHILLS)
TAG = "// Arden projected detail "
START = "float survey = isLivingWorld * smoothstep(49000., 197000., Dist);"
SAFETY = "if (survey > .999 && Tier2DebugMask <= .004)"
FULL = "float ragged = 0.5;"
FINAL = "float fromSpace = smoothstep("
# Start with the area covered by a pixel on the actual triangle. Limit the
# effect of silhouette slivers using the minor axis. Keep 20 m around the
# viewer at full quality and respect high resolutions and zoom optics.
SCALE = """
float3 pDx = ddx(patchM);
float3 pDy = ddy(patchM);
float pxArea = length(cross(pDx,pDy));
float pxMinor = pxArea / max(.00001,groundPixelM);
float pixelMetres = min(sqrt(max(.0,pxArea)),2.5*pxMinor);
float room = smoothstep(2100.,3600.,Dist)*(Tier2DebugMask <= .004 ? 1. : 0.);
"""
# An isolated copy of the real survey is a diagnostic. It is never chosen
# for a walking camera in the game.
END_SURVEY = """
Normal = surveyNormal;
Rough = lerp(surveyRoughness,leafOptics.x,litLeaves);
SpecularLevel = lerp(SpecularLevel,leafOptics.y,litLeaves);
Emissive = 0.;
AO = lerp(reliefAO,canopyShade,canopyBlend);
return lerp(terrainFar,canopyColour,canopyBlend);
"""

# The near, transition and fully simplified paths share the same illumination
# model, specular, roughness and normals. Snow, sand and fresh water must
# not inherit the compact pasture response at the edges of an inland cell.
FIELD_WEIGHT = """
float plain = (1.-smoothstep(.006,.045,rockCover))
             *(1.-smoothstep(.002,.033,snowCover))
             *(1.-smoothstep(.002,.032,W.b))
             *(1.-smoothstep(.016,.047,slopeVal))
             *(1.-smoothstep(.50,.58,dry))
             *smoothstep(.817,.966,WA);
float fieldFade = room*plain*smoothstep(.025,.044,pixelMetres);
"""
FLIGHT_RETURN = """
    [branch] if (fieldFade >= 1.)
    {
        Normal = normalize(lerp(fieldNormal - grassyNormal*fieldGrass, surveyNormal, survey));
        Rough = lerp(lerp(fieldRough,surveyRoughness,survey),leafOptics.x,litLeaves);
        SpecularLevel = lerp(fieldSpecular,leafOptics.y,litLeaves);
        AO = lerp(lerp(fieldAO,reliefAO,survey),canopyShade,canopyBlend);
        Emissive = fieldEmissive;
        return lerp(lerp(fieldColor,terrainFar,survey),canopyColour,canopyBlend);
    }
"""
BLEND = """
[branch] if (fieldFade > 0.)
{
    color = lerp(color,fieldColor,fieldFade);
    wGrass = lerp(wGrass,fieldGrass,fieldFade);
    Normal = normalize(lerp(Normal,fieldNormal,fieldFade));
    Rough = lerp(Rough,fieldRough,fieldFade);
    SpecularLevel = lerp(SpecularLevel,fieldSpecular,fieldFade);
    AO = lerp(AO,fieldAO,fieldFade);
    Emissive = lerp(Emissive,fieldEmissive,fieldFade);
}
"""


def transform(code, suffix):
    if not code.startswith(sg.TAG) or suffix not in MODES:
        raise ValueError("Unknown Arden shading treatment")
    tag = TAG + suffix[1:] + " from " + sha256(code.encode()).hexdigest() + "\n"
    if suffix == ISOLATE:
        # This control strips the near code altogether on eligible cells.
        # It is limited to automated captures and measures register pressure.
        return tag + low.apply(code)
    if suffix in (INTERIOR, FOOTHILLS):
        code = inland.transform(code, inland.INLAND if suffix == INTERIOR else inland.LOWLAND)
    if suffix == SURVEY:
        head = sg.replace_once(code, START, "float survey = 1.;")
        if head.count(SAFETY) != 1:
            raise ValueError("Missing Arden survey exit")
        return tag + head[:head.index(SAFETY)] + "}\n" + END_SURVEY
    if suffix == FOOTPRINT:
        # A single early exit to measure the cost of the original survey
        # shader when reached by dynamic control flow.
        start = SCALE + START + """
survey = max(survey,room*smoothstep(.052,.127,pixelMetres));
"""
    else:
        # Keep the calibrated field until the grass canopy is well below
        # screen resolution. Delay the new survey for cliffs and shorelines.
        start = SCALE + FIELD_WEIGHT + START + """
survey = max(survey,room*smoothstep(.115,.28,pixelMetres)*(1.-plain));
"""
        first = low.declarations() + "[branch] if (fieldFade > 0.)\n{\n" + low.body() + FLIGHT_RETURN + "}\n"
        code = sg.replace_once(code, FULL, first + FULL)
        code = sg.replace_once(code, FINAL, BLEND + FINAL)
    code = sg.replace_once(code, START, start)
    return tag + sg.replace_once(code, SAFETY, "[branch] " + SAFETY)


def install(ue, modes=MODES, derivative=transform):
    assets = ue.EditorAssetLibrary
    _, _, base = sg.graph(ue, sg.UNIVERSAL)
    parent, pins, arden = sg.graph(ue, sg.ARDEN)
    if arden != sg.specialize(base):
        raise RuntimeError("Refresh the current Arden ground material first")
    for suffix in modes:
        path = sg.ARDEN + suffix
        result = derivative(arden, suffix)
        exists = assets.does_asset_exist(path)
        if not exists and not assets.duplicate_asset(sg.ARDEN, path):
            raise RuntimeError("Cannot create " + path)
        node, links, previous = sg.graph(ue, path)
        if (node == parent or node.get_path_name().split(".",1)[0] != path
                or (exists and not previous.startswith(TAG + suffix[1:] + " from "))
                or (not exists and previous != arden)
                or list(links) != list(pins)
                or any(sg.signature(ue, pins[k]) != sg.signature(ue, links[k]) for k in pins)):
            raise RuntimeError("Unknown derivative or altered connections at " + path)
        if previous == result:
            ue.log("[FlightGround] Current " + path)
            continue
        if exists:
            from pbr_snapshot import editor_snapshot
            editor_snapshot(ue, [path], "flight_ground" + suffix.lower())
        node.set_editor_property("code", result)
        _, after, installed = sg.graph(ue, path)
        if after != links or installed != result:
            raise RuntimeError("Flight material lost a binding at " + path)
        ue.MaterialEditingLibrary.recompile_material(assets.load_asset(path))
        if not assets.save_asset(path, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + path)
        ue.log("[FlightGround] Saved " + path + " (" + str(len(result)) + " chars)")


if __name__ == "__main__":
    import unreal
    install(unreal)
