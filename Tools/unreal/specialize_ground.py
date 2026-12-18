"""Compile the existing ground graph for a living, mode-zero world.

Run on the editor worker AFTER each refresh_planet_surface.py ground pass.
The universal master remains the fallback and reference for direct A/Bs.
"""
from hashlib import sha256
from pathlib import Path
import re
import sys

UNIVERSAL = "/Game/Planet/M_PlanetGround"
ARDEN = UNIVERSAL + "_Arden"
TAG = "// Arden living surface from "
DROP = {"Bare", "BareDark", "BareTint", "BiomeMode", "LavaLevelM", "LavaGlow",
        "ErgStrength", "WayLocal", "WayAcross", "WayForward", "TBareA", "TWayfield", "TTrackBed"}
OUTPUTS = {"BASE_COLOR": "return", "NORMAL": "Normal", "ROUGHNESS": "Rough",
           "AMBIENT_OCCLUSION": "AO", "EMISSIVE_COLOR": "Emissive", "SPECULAR": "SpecularLevel"}


def replace_once(code, old, new):
    if code.count(old) != 1:
        raise ValueError("Unexpected surface expression near " + old[:66])
    return code.replace(old, new)


def drop_block(code, guard, replacement=""):
    if code.count(guard) != 1:
        raise ValueError("Unexpected surface block near " + guard)
    start = code.index(guard)
    depth = 0
    for brace in re.finditer(r"[{}]", code[start:]):
        depth += 1 if brace[0] == "{" else -1
        if depth == 0:
            return code[:start] + replacement + code[start + brace.end():]
    raise ValueError("Unclosed surface block " + guard)


def speed(code):
    """Reuse an identical field for every dry, wet and moss tint in a pixel."""
    # One meadow grain feeds Drift and every Grass call. The first three
    # tints are independent of dryness. Keep the original order of
    # the subsequent lush and straw mixes.
    def edit(old, new):
        nonlocal code
        code = replace_once(code, old, new)

    edit("float3 Grass(float3 tiled, float dryness)", "float3 Field(float3 tiled, float dVal)")
    edit("float drySat = saturate(dryness);\n        float dVal = At(tiled, 2400.0, 0.0);", "")
    edit("float lush = 1.0 - smoothstep(0.06, 0.32, drySat);",
         """return c;
    }
    float3 Grass(float3 c, float dVal, float arid, float dryness)
    {
        float drySat = saturate(dryness);
        float lush = 1.0 - smoothstep(0.06, 0.32, drySat);""")
    edit("At(tiled, 1400.0, 3.0)", "arid")
    # All five Grass consumers use P. Except for marram all dryness
    # arguments are <= dry or <= .03. For dryness <= .275 the steppe
    # smoothstep is exactly zero even at the maximum noise (.275+.14<.42).
    if code.count("Tone.Grass(") != 6 or code.count("Tone.Grass(P, ") != 6:
        raise ValueError("Audit additional grass consumers before sharing fields")
    code = code.replace("Tone.Grass(P, ", "Tone.Grass(sharedTurf, sharedDrift, sharedArid, ")
    decisions = re.findall(r"^(?:bool (?:hasActiveErosion|needRock)|float sandGrassZone) = .*?;$", code, re.M)
    if len(decisions) != 3:
        raise ValueError("Unknown ground coverage decisions")
    for line in decisions:
        edit(line, "")
    edit("float drift = Tone.Drift(P);", "\n".join(decisions) + """
float sharedDrift = Tone.At(P,2400.,0.);
float drift = .76 + .48*sharedDrift;
float3 sharedTurf = 0.;
float sharedArid = .5;
[branch] if (wGrass>.015 || sandGrassZone>.01 || riverBankMask>.01 ||
             (needRock && wSnow<.75) || (hasActiveErosion && eFlowW>.004))
{
    sharedTurf = Tone.Field(P,sharedDrift);
    [branch] if (dry>.275 || sandGrassZone>.01) { sharedArid = Tone.At(P,1400.,3.); }
}""")

    # Reuse the folded rock coordinate when processing the erosion map.
    # strataBand>.004 implies eStrataW>.004, cliffGateE>0 and needRock.
    edit("float strataLedge = 0.0;", "float strataLedge = 0.0;\nfloat foldedBed = 0.;")
    edit("if (eStrataW > 0.004)", "[branch] if (eStrataW > 0.004 && cliffGateE > 0.)")
    edit("float foldWarp = 26.0 * midNoise", "foldedBed = 26.0 * midNoise")
    edit("+ foldWarp;", "+ foldedBed;")
    edit("float sFoldWarp = 26.0 * Tone.At(P, 6200.0, 52.0) + 5.2 * Tone.At(P, 3800.0, 204.0) + 1.15 * Tone.At(P, 420.0, 205.0);",
         "float sFoldWarp = foldedBed;")
    edit("if (midFacetFade > 0.005)", "if (midFacetFade > 0.005 && facetMask > 0.)")
    edit("if (fineFacetFade > 0.005)", "if (fineFacetFade > 0.005 && facetMask > 0.)")
    edit("float eNoiseBroad = Tone.At(P, 1800.0, 203.0);", "")
    edit("if (eFlowW > 0.004)\n    {", "[branch] if (eFlowW > 0.004)\n    {\n        float eNoiseBroad = Tone.At(P, 1800.0, 203.0);")

    # Zero contribution on meadow footpaths, surf, wet soil and tall cliffs.
    edit("[branch] if (Dist > 2000.0)", "[branch] if (Dist > 2000.0 && groundPixelM < 1.94)")
    edit("[branch] if (rawSandFrac > 0.001)",
         "[branch] if (rawSandFrac >= .95) { wSand = rest; }\nelse if (rawSandFrac > .001 && rest > 0.)")
    edit("float driftPatch = Tone.At(P,682.,264.);", """float loose=0.;
    [branch] if (wGrass>0. && LooseProfile.x>=.01 && slopeVal<.205)
    {
    float driftPatch = Tone.At(P,682.,264.);""")
    edit("float loose=smoothstep(.29,.69,driftField)*onFlat;", "loose=smoothstep(.29,.69,driftField)*onFlat;")
    edit("loose*=step(.01,LooseProfile.x);", "}")
    # With range at zero the original relief branch cannot run. Keep the
    # physical tile, UV, gradient, horizon, centre and reference mip setup.
    edit("float2 sx=dxUV*resolution;", "[branch] if (range<=.00024) return;\n        float2 sx=dxUV*resolution;")
    edit("if (range>.00024 && dot(run,run)>1.e-8)", "if (dot(run,run)>1.e-8)")

    # A ternary sample in the legacy HLSL language can issue on both
    # arms. Use explicit gradients and a branch as in TRI_NORMAL_PAIR.
    pair = code[code.index("#define TRI_COLOR_PAIR("):code.index("#define TRI_COLOR(T, S)")]
    if pair.count("TRI_TAP(") != 2 or "secBlend > 0.0 ?" not in pair:
        raise ValueError("Unexpected secondary triplanar expression")
    edit(pair, """struct FGroundRead
{
    float3 Pair(Texture2D t, SamplerState smp, FGroundProjection primary, float2 dx, float2 dy,
                FGroundProjection secondary, float2 sx, float2 sy, float sizeM, float ratio)
    {
        float2 span=float2(sizeM,sizeM);
        float3 a=Texture2DSampleGrad(t,smp,primary.Address(span),dx/sizeM,dy/sizeM).rgb * (1.-ratio);
        [branch] if (ratio>0.)
        {
            a += Texture2DSampleGrad(t,smp,secondary.Address(span),sx/sizeM,sy/sizeM).rgb * ratio;
        }
        return a;
    }
};
FGroundRead readAxis;
#define TRI_COLOR_PAIR(T, UD, GXD, GYD, US, GXS, GYS, S) readAxis.Pair(T,TGrassDSampler,UD,GXD,GYD,US,GXS,GYS,S,secBlend)
""")
    return code


def specialize(master):
    # Make aliases compile-time constants, including in helpers. No
    # world-dependent texture, displacement, debug or weather substitutes.
    code = re.sub(r"//[^\n]*", "", master.replace("\r\n", "\n"))
    code = re.sub(r"(?m)^[ \t]*\n", "", code)
    code = drop_block(code, "[branch] if (WayLocal.z > .5 && isDesertWorld > .5)")
    code = drop_block(code, "float erg = isDesertWorld * saturate(ErgStrength) * smoothstep(36000.,125000.,Dist);\n"
                            "[branch] if (erg > .0001)")
    code = drop_block(code, "[branch] if (Bare > 0.01 || (BiomeMode > 0.5 && BiomeMode < 1.5) || BiomeMode > 3.5)",
                      "#undef READ_BED")
    # The flow-layer volcanic fork is the sole remaining use of LavaGlow.
    code = drop_block(code, "\n        if (isVolcanicWorld > 0.5)\n        {\n            float crustBreak",
                      "\n        if (false) {}")
    code = re.sub(r"\b(Bare|BiomeMode)\b", "0.", code)
    for pin in DROP:
        if re.search(r"\b" + pin + r"(?:Sampler)?\b", code):
            raise ValueError("Still used in Arden surface: " + pin)
    code = speed(code)
    return TAG + sha256(master.encode()).hexdigest() + "\n" + code


def graph(ue, path):
    mat = ue.EditorAssetLibrary.load_asset(path)
    if not isinstance(mat, ue.Material) or mat.get_editor_property("tangent_space_normal"):
        raise RuntimeError("Expected a world-space ground material at " + path)
    edit = ue.MaterialEditingLibrary
    shader = edit.get_material_property_input_node(mat, ue.MaterialProperty.MP_BASE_COLOR)
    if not isinstance(shader, ue.MaterialExpressionCustom):
        raise RuntimeError("Expected custom ground node at " + path)
    for channel, expected in OUTPUTS.items():
        output = getattr(ue.MaterialProperty, "MP_" + channel)
        if (edit.get_material_property_input_node(mat, output) != shader
                or str(edit.get_material_property_input_node_output_name(mat, output)) != expected):
            raise RuntimeError(f"Unexpected {channel} at {path}")
    names = [str(i.get_editor_property("input_name")) for i in shader.get_editor_property("inputs")]
    linked = list(edit.get_inputs_for_material_expression(mat, shader))
    if not (len(set(names)) == len(names) == len(linked) and all(linked)):
        raise RuntimeError("Unexpected, duplicate or disconnected pins at " + path)
    required = {"TDetail", "TErosion", "PatchOffsetM", "SurfaceWater", "TGrassD", "TRockN", "Tier2DebugMask",
                "TBiomeSurfD", "TBiomeSurfN", "TBiomeSurfORM", "TScanOptics", "TLooseOptics", "ParallaxAmount",
                "TCanopyPasture", "TCanopyMeadow", "CanopyStrength"}
    if not required <= set(names):
        raise RuntimeError("Refresh ground first. Missing " + str(required - set(names)))
    return shader, dict(zip(names, linked)), str(shader.get_editor_property("code"))


def signature(ue, node):
    # The input layout and parameter defaults must agree across the
    # duplicate and the original, including regenerated scan bindings.
    values = [node.get_class().get_name()]
    if isinstance(node, (ue.MaterialExpressionTextureObject, ue.MaterialExpressionTextureObjectParameter)):
        values.append(node.get_editor_property("texture").get_path_name())
        values.append(str(node.get_editor_property("sampler_type")))
    if isinstance(node, (ue.MaterialExpressionTextureObjectParameter, ue.MaterialExpressionScalarParameter,
                         ue.MaterialExpressionVectorParameter, ue.MaterialExpressionCollectionParameter)):
        values.append(str(node.get_editor_property("parameter_name")))
    if isinstance(node, (ue.MaterialExpressionScalarParameter, ue.MaterialExpressionVectorParameter)):
        value = node.get_editor_property("default_value")
        values.append(tuple(value.get_editor_property(c) for c in "rgba") if isinstance(value, ue.LinearColor) else value)
    if isinstance(node, ue.MaterialExpressionTextureCoordinate):
        values.append(node.get_editor_property("coordinate_index"))
    return values


GRID_PINS = ("TMeadowLive", "MeadowGrid")


def needs_grid(order, linked):
    """Allow the one known two-input migration. Never silently change a binding."""
    order, linked = list(order), list(linked)
    if order == linked:
        return False
    if (all(key in order for key in GRID_PINS)
            and [key for key in order if key not in GRID_PINS] == linked):
        return True
    raise RuntimeError("Unknown change to surface input order or bindings")


def add_grid(ue, path, shader, pins, order):
    """Mirror the two live-coverage defaults after the existing graph is backed up."""
    entries = {str(pin.get_editor_property("input_name")): pin for pin in shader.get_editor_property("inputs")}
    if not needs_grid(order, entries):
        return
    for key in GRID_PINS:
        slot = ue.CustomInput()
        slot.set_editor_property("input_name", key)
        entries[key] = slot
    shader.set_editor_property("inputs", [entries[key] for key in order])
    mat = ue.EditorAssetLibrary.load_asset(path)
    edit = ue.MaterialEditingLibrary
    for key, kind, props, y in (
            ("TMeadowLive", ue.MaterialExpressionTextureObjectParameter, ("texture", "sampler_type"), 7460),
            ("MeadowGrid", ue.MaterialExpressionVectorParameter, ("default_value",), 7620)):
        if not isinstance(pins[key], kind):
            raise RuntimeError("Unexpected parameter class for " + key)
        binding = edit.create_material_expression(mat, kind, -1490, y)
        for prop in ("parameter_name", *props):
            binding.set_editor_property(prop, pins[key].get_editor_property(prop))
        if not edit.connect_material_expressions(binding, "", shader, key):
            raise RuntimeError("Cannot connect " + key)
    _, verified, _ = graph(ue, path)
    if list(verified) != order or any(signature(ue, verified[k]) != signature(ue, pins[k]) for k in GRID_PINS):
        raise RuntimeError("Could not verify new live field connections")


def install(ue):
    assets = ue.EditorAssetLibrary
    parent, pins, original = graph(ue, UNIVERSAL)
    if not DROP <= set(pins):
        raise RuntimeError("Unexpected stock terrain graph. Missing " + str(DROP - set(pins)))
    result = specialize(original)
    existed = assets.does_asset_exist(ARDEN)
    if not existed and not assets.duplicate_asset(UNIVERSAL, ARDEN):
        raise RuntimeError("Unable to duplicate ground")
    node, links, old = graph(ue, ARDEN)
    if (node == parent or (existed and not old.startswith(TAG)) or (not existed and old != original)
            or node.get_path_name().split('.', 1)[0] != ARDEN):
        raise RuntimeError("Refusing to replace an unknown graph at " + ARDEN)
    keep = [pin for pin in pins if pin not in DROP]
    upgrade = needs_grid(keep if existed else pins, links)
    if any(signature(ue, pins[k]) != signature(ue, links[k]) for k in keep if k in links):
        raise RuntimeError("Bindings changed. Move the previous Arden derivative aside before rebuilding it.")
    if existed and old == result and not upgrade:
        ue.log("[ArdenGround] Up to date")
        return
    if existed:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from pbr_snapshot import editor_snapshot
        editor_snapshot(ue, [ARDEN], "arden_ground")
        if upgrade:
            add_grid(ue, ARDEN, node, pins, keep)
            _, links, _ = graph(ue, ARDEN)
    else:
        retained = [p for p in node.get_editor_property("inputs") if str(p.get_editor_property("input_name")) in keep]
        node.set_editor_property("inputs", retained)
    node.set_editor_property("code", result)
    _, live, installed = graph(ue, ARDEN)
    if installed != result or set(live) != set(keep) or any(live[k] != links[k] for k in keep):
        raise RuntimeError("Failed to preserve terrain shader inputs")
    mat = assets.load_asset(ARDEN)
    ue.MaterialEditingLibrary.recompile_material(mat)
    if not assets.save_asset(ARDEN, only_if_is_dirty=False):
        raise RuntimeError("Failed saving " + ARDEN)
    ue.log(f"[ArdenGround] Saved {ARDEN}, {len(pins)} -> {len(keep)} pins, {len(original)} -> {len(result)} chars. "
           f"Source SHA256 {sha256(original.encode()).hexdigest()}")


if __name__ == "__main__":
    import unreal
    install(unreal)
