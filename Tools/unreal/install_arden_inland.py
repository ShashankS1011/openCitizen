"""Optionally specialize the settled interior of the Arden terrain.

Run in the editor after specialize_ground.py. Add -InstallInlandNoise if
install_arden_noise.py has already generated the matched direct/page pair.
The gameplay switches are -ArdenGround -ArdenInland. Existing noise switches
choose the corresponding family and keep their own fallbacks.
"""
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import specialize_ground as sg

INLAND = "_Inland24"
LOWLAND = "_Lowland24"
TAG = "// Arden dry interior v24 "

# The original statements are also the preconditions. A changed shore ramp,
# exposure weight or role of a texture channel requires rechecking the proof
# in GroundInland.h before the derived materials may be generated.
_DRY_ZERO = (
    "float rawSandFrac = min(W.b / under, 1.0);",
    "float freshBed = isLivingWorld * (1.-smoothstep(.6,1.88,bankHeightM)) * (1.-wSnow);",
    "float gentleRiparian = isLivingWorld * (1.0 - smoothstep(0.032, 0.115, slopeVal)) * (1.0 - smoothstep(0.36, 0.68, dry)) * (1.0 - wSnow);",
    "float riverRimHint = gentleRiparian * noSeaSand * smoothstep(0.02, 0.20, rockCover) * (1.0 - smoothstep(0.62, 0.78, rockCover));",
    "float riverEarthHint = gentleRiparian * noSeaSand * saturate(bankEarthOnly / 0.32);",
    "float riverBankMask = saturate(riverRimHint * 1.15 + riverEarthHint * 0.85 + freshBed*.48);",
    "float sandGrassZone = saturate(4.0 * wSand * wGrass) * isLivingWorld;",
    """float wetMineral = saturate(BedStrength)*freshBed*(1.-smoothstep(.015,.238,bankHeightM))
                 * (1.-smoothstep(.075,.235,slopeVal))*(1.-smoothstep(9700.,13550.,Dist))
                 * (1.-step(.004,Tier2DebugMask));""",
)
_LOW_ZERO = (
    "float face = smoothstep(0.16, 0.42, slopeVal);",
    "float steepCliff = saturate(smoothstep(0.073, 0.26, slopeVal) * (0.42 + 0.58 * smoothstep(0.152, 0.34, slopeVal)));",
    "float cliffGateE = smoothstep(0.034, 0.16, slopeVal);",
    "float snowCover = finer.a * (1.0 - 0.);",
    "float rockCover = finer.b;",
    "float wSnow = smoothstep(edgeSoft, 1.0 - edgeSoft, snowCover + (ragged - 0.5) * ragAmp);",
    "float rockShare = smoothstep(edgeSoft, 1.0 - edgeSoft, rockCover + (0.5 - ragged) * ragAmp);",
    "float wRock = rockShare * (1.0 - wSnow);",
    "float facetMask = saturate(steepCliff * 0.94 + wRock * 0.24);",
    "float facetEdge = saturate(ultraEdge * 0.64 + macroEdge * 0.54 + midEdge * 0.44) * facetMask;",
    "float strataBand = eStrataW * cliffGateE * (1.0 - wSnow * 0.78);",
)


def transform(source, suffix):
    if suffix not in (INLAND, LOWLAND):
        raise ValueError("Unknown Arden inland variant")
    if not source.startswith((sg.TAG, "// Arden ground lattice v24 ")):
        raise ValueError("Expected an Arden source graph")
    code = source
    replace = sg.replace_once
    for required in (
        "float bankHeightM = (WA*255.-128.)*.02;",
        "float under = max(1.0 - W.g, 0.001);",
        "float wSand = 0.0;",
        "[branch] if (rawSandFrac >= .95) { wSand = rest; }",
        "else if (rawSandFrac > .001 && rest > 0.)",
        "float3 up = normalize(surfaceM + float3(0.0, 0.0, 1e-5));",
        "float slopeVal = 1.0 - upDot;",
        "float upDot = dot(normalize(N), up);",
        "float ardenFlow = smoothstep(0.14, 0.62, eFlow);",
        "float moistBed = ardenFlow * (1.0 - wSnow * 0.80);",
        "Normal = normalize(lerp(Normal, wetNorm, moistBed * lerp(0.46, 0.84, steepGully)));",
        "float wearExpose = eWearW * smoothstep(0.018, 0.13, slopeVal) * 0.88;",
        "float strataExpose = eStrataW * cliffGateE * 0.94;",
        "float talusExpose = eTalusW * smoothstep(0.040, 0.16, slopeVal) * 0.48;",
        "float ragged = 0.5;",
        "[branch] if (rockCover > 0.015 || snowCover > 0.015)",
        "float edgeSoft = lerp(lerp(0.14, 0.32, crisp), 0.06, hasErosion * 0.78);",
    ):
        if code.count(required) != 1:
            raise ValueError("Revalidate the patch eligibility proof near " + required)
    for old in _DRY_ZERO + (_LOW_ZERO if suffix == LOWLAND else ()):
        code = replace(code, old, old.split(" = ", 1)[0] + " = 0.;")
    code = replace(code, "gentleRiparian *= 1.-smoothstep(.72,2.23,bankHeightM);", "")
    code = replace(code, "riverRimHint = max(riverRimHint,freshBed*(1.-smoothstep(.17,.76,bankHeightM)));", "")
    code = replace(code, "bool needSand = wSand > 0.015 || 0. > 0.01 || 0. > 0.5;", "bool needSand = false;")
    if suffix == LOWLAND:
        for old in (
            "rockCover = saturate(rockCover + (wearExpose + strataExpose + talusExpose) * desertRockOk);",
            "snowCover = saturate(snowCover - eWearW * cliffGateE * 0.42 + eFlowW * smoothstep(0.06, 0.40, snowCover) * 0.38);",
            "rockMicroCrack = saturate(ultraCrevice * 0.58 + macroCrevice * 0.52 + midCrevice * 0.44 + fineCrevice * 0.30) * facetMask;",
            "rockFacetDeltaN = (tangLen > 1e-4 ? tangFacetG * (min(tangLen, 0.94) / tangLen) : float3(0.0, 0.0, 0.0)) * facetMask;",
        ):
            code = replace(code, old, "")
    # Flow below .14 has no colour, normal blend or material response. Keep
    # its original final normalization. The lichen edge still reaches the full
    # end of its fade, independently of the texture sampling threshold.
    code = replace(code, "[branch] if (eFlowW > 0.004)\n    {", """[branch] if (eFlowW > 0.004 && eFlow <= .14)
    {
        Normal = normalize(Normal);
    }
    else if (eFlowW > 0.004)
    {""")
    code = replace(code, """float lichenMask = smoothstep(0.64, 0.90, 0.55 * Tone.At(P, 190.0, 212.0) + 0.45 * Tone.At(P, 48.0, 213.0))
                             * smoothstep(0.42, 0.82, upDot) * wearNearFade;""",
                   """float lichenMask = 0.;
            [branch] if (wearNearFade > 0. && upDot > .42)
            {
                lichenMask = smoothstep(0.64, 0.90, 0.55 * Tone.At(P, 190.0, 212.0) + 0.45 * Tone.At(P, 48.0, 213.0))
                           * smoothstep(0.42, 0.82, upDot) * wearNearFade;
            }""")
    return TAG + suffix[1:] + " from " + sha256(source.encode()).hexdigest() + "\n" + code


def install(ue, include_noise=False):
    assets = ue.EditorAssetLibrary
    _, _, master = sg.graph(ue, sg.UNIVERSAL)
    _, _, arden = sg.graph(ue, sg.ARDEN)
    if sg.specialize(master) != arden:
        raise RuntimeError("Refresh specialize_ground.py before building inland derivatives")
    parents = {sg.ARDEN: arden}
    if include_noise:
        import install_arden_noise as lattice
        parents.update(lattice.compile_pair(arden))

    def validate(path, pins, expected_tag):
        node, links, old = sg.graph(ue, path)
        if (node.get_path_name().split(".", 1)[0] != path or not old.startswith(expected_tag)
                or list(pins) != list(links)
                or any(sg.signature(ue, pins[k]) != sg.signature(ue, links[k]) for k in pins)):
            raise RuntimeError("Unrecognized or stale derivative, preserve and move the old asset at " + path)
        return node, old

    jobs = []
    for parent, expected in parents.items():
        _, pins, original = sg.graph(ue, parent)
        if original != expected:
            raise RuntimeError("Refresh the corresponding source material at " + parent)
        for suffix in (INLAND, LOWLAND):
            path = parent + suffix
            target = transform(original, suffix)
            exists = assets.does_asset_exist(path)
            if exists and validate(path, pins, TAG + suffix[1:] + " from ")[1] == target:
                ue.log("[ArdenInland] Current " + path)
            else:
                jobs.append((parent, path, pins, original, target, exists))
    replaced = [path for _, path, _, _, _, exists in jobs if exists]
    if replaced:
        from pbr_snapshot import editor_snapshot
        editor_snapshot(ue, replaced, "arden_inland")
    for parent, path, pins, original, target, exists in jobs:
        if not exists and not assets.duplicate_asset(parent, path):
            raise RuntimeError("Unable to duplicate " + parent)
        node, old = validate(path, pins, TAG if exists else original)
        if not exists and old != original:
            raise RuntimeError("Unexpected source graph in " + path)
        node.set_editor_property("code", target)
        if validate(path, pins, TAG)[1] != target:
            raise RuntimeError("Shader installation did not preserve source bindings at " + path)
        ue.MaterialEditingLibrary.recompile_material(assets.load_asset(path))
        if not assets.save_asset(path, only_if_is_dirty=False):
            raise RuntimeError("Failed saving " + path)
        ue.log("[ArdenInland] Saved " + path)


if __name__ == "__main__":
    import unreal
    install(unreal, "-installinlandnoise" in unreal.SystemLibrary.get_command_line().lower().split())
