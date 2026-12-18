"""Build the Arden flight materials after install_sward.py.

GroundFlight.h bounds each choice using the live perspective projection and
the full terrain patch. The fixed optical test uses only the first two.
"""
import hashlib
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install_air_ground as air
import install_flight_ground as flight
import install_sward as sward

one = flight.sg.replace_once
WIDE = "_SwardPlateauWide28"
BENCH = "_SwardPlateauBench28"
MEADOW = "_SwardMeadow30"
EXTRA = ("BroadSky", "BroadSoil")


def part(original,begin,end):
    assert original.count(begin)==1
    start=original.index(begin)
    return original[start:original.index(end,start)]


def terrain(code):
    t=part(code,'struct FPlanetTone','struct FGroundProjection')
    p=part(code,'float3 patchM = PatchOffsetM','float2 UVX = patchM.zy;')
    return t+p


def weather_body(code):
    t=terrain(code)
    return t + part(code,'    float3 km = surfaceM * .001;','    float grove = lerp(').replace('    float height = UV2.y;','') + """
    float grove = Tone.Noise(arc * 3.69 + 1.29 * ridge + 32.);
    return float4(weather,basin,ridge,grove);
"""


def field_body(code):
    t=terrain(code)
    return t + """
    return float4(Tone.At(P,1400.,3.), Tone.At(P,34000.,18.),
                  Tone.At(P,6200.,13.), Tone.At(P,6200.,52.));
"""


def weather_pixel(code):
    for var in (('weather','x'),('basin','y'),('ridge','z')):
        before=re.findall('    float '+var[0]+' = Tone.Noise.*?;',code)
        assert len(before)==1
        code=one(code,before[0],'    float '+var[0]+' = BroadSky.'+var[1]+';')
    code=one(code,'float grove = lerp(Tone.Noise(arc * 3.69 + 1.29 * ridge + 32.),','float grove = lerp(BroadSky.w,')
    return code


def field_pixel(code):
    code=one(code,'float3 Field(float3 tiled, float dVal)','float3 Field(float3 tiled, float dVal, float4 broad)')
    code=one(code,'At(tiled, 34000.0, 18.0);','broad.y;')
    code=one(code,'At(tiled, 6200.0, 13.0);','broad.z;')
    code=one(code,'Tone.Field(P,driftN);','Tone.Field(P,driftN,BroadSoil);')
    code=one(code,'float mid=Tone.At(P,6200.,52.);','float mid=BroadSoil.w;')
    return code


def bench(code):
    # Suppress only the second, kilometer-scale rock synthesis on certified
    # lowland. Preserve all bed, stone and soil maps in the field pass.
    text=part(code,'    [branch] if (outcrop > .001 && Dist < 8.2e6)','    float strataFar =')
    code=one(code,text,'')
    return code


def guard_survey(code):
    return one(code,'if (outcrop > .001 && Dist < 8.2e6)','if (outcrop > .001 && Dist < 8.2e6 && (outcrop * survey > .0008 || snowCover > .004))')


def prehash(code):
    # Explicitly share the independent XYZ wrap before each 8-corner gather.
    begin='    float Hash(float3 p)'
    head=part(code,begin,'    float Noise(float3 x)')
    helper=head.replace('float Hash(', 'float MixPhase(').replace('        p = frac(p * 0.1031);\n','')
    code=one(code,head,head+helper)
    a=part(code,'    float At(float3 tiled,','    float4 WindBed(')
    assert a.count('i0 += salt;')==2
    b=a.replace('i0 += salt;', 'i0=frac((i0+salt)*.1031);').replace('i1 += salt;', 'i1=frac((i1+salt)*.1031);').replace('Hash(', 'MixPhase(')
    return one(code,a,b)


def route(code):
    code=one(code,'[branch] if (dry>.275) arid=Tone.At(P,1400.,3.);','if (dry>.275) arid=BroadSoil.x;')
    code=one(code,'float woven=(Tone.At(P,174.,5.)-.5)*(1.-smoothstep(.42,1.94,groundPixelM));',
        'float woven=0.; [branch] if(groundPixelM<1.94) woven=(Tone.At(P,174.,5.)-.5)*(1.-smoothstep(.42,1.94,groundPixelM));')
    return code


def weather_mixed(code):
    # The two original wetness/dusting masks can disagree locally. Keep
    # the 3.9 m/68 cm analytic fields where the weight is not exactly one.
    code=one(code,'float patch=.5+.28*(driftN-.5);',r'''
        float3 exposedColor=fieldAlbedo;
        float exposedRough=matRough;
        float3 exposedNormal=surfaceNormal;
        float patch=.5+.28*(driftN-.5);''')
    return one(code,'matRough=lerp(matRough,.74,dusting);',r'''matRough=lerp(matRough,.74,dusting);
        [branch] if (fieldFade<1.)
        {
            float exposedPatch=Tone.At(P,390.,13.)*.71 + Tone.At(P,68.,52.)*.29;
            float exposedHollow=saturate(.92*exposedPatch+.22*eFlowW+.49*(1.-matOcclusion)-.15*eWear);
            float thin=SurfaceWater.x*weather*(.7+.30*exposedHollow);
            float pools=smoothstep(.973,.999,upDot)*smoothstep(.63,.81,exposedHollow+.12*thin)*thin*(.33-.11*grove);
            float frost=SurfaceWater.y*weather*smoothstep(.32,.76,exposedHollow+.27*SurfaceWater.y);
            exposedColor*=lerp(1.,float3(.59,.635,.666),thin);
            exposedRough=lerp(lerp(exposedRough,min(exposedRough,.446+.034*grove),thin),.104,pools);
            exposedNormal=normalize(lerp(exposedNormal,N,.20*thin+.74*pools));
            exposedColor=lerp(exposedColor,float3(.562,.647,.731)*(.67+.34*exposedPatch),frost*.69);
            exposedRough=lerp(exposedRough,.74,frost);
            fieldAlbedo=lerp(exposedColor,fieldAlbedo,fieldFade);
            surfaceNormal=normalize(lerp(exposedNormal,surfaceNormal,fieldFade));
            matRough=lerp(exposedRough,matRough,fieldFade);
        }''')


def plan(arden, suffix):
    if suffix not in (WIDE, BENCH, MEADOW):
        raise ValueError("Unknown Sward projection")
    original = sward.transform(arden, "_SwardInland27")
    # Extract optics before specialization so changing the blade calibration
    # later is unambiguous. Keep the two measured canopy maps, crown detail,
    # field angle, exposure, soil occlusion and weather transfer together.
    stub = one(original, sward.TRANSFER, "SWARD_OPTICS")
    if suffix == MEADOW:
        # A lowland triangle with a >=.047 m footprint is inside the
        # fully blended field region. At less than 489 m the distant
        # geological survey is identically zero. Preserve the variable
        # 36–220 m normals, paths, erosion and weighted scan layers.
        body = one(stub, "survey = max(survey,room*smoothstep(.115,.28,pixelMetres)*(1.-plain));",
                   "survey = 0.;")
        body = air.fold(bench(body), 3600., 48900.)
    else:
        body = air.fold(stub, 22000., 1.e30)
    if body.count(flight.FULL) != 1:
        raise ValueError("Unexpected mixed fallback")
    body = body[:body.index(flight.FULL)]
    body = one(body, "[branch] if (fieldFade > 0.)", "")
    body = one(body, "[branch] if (fieldFade >= 1.)", "")

    # The CPU bounds cover the physical footprint of the full triangle.
    # Only the *soil transition* can reach these minima. Keep both detail
    # and erosion filters, source texels, and all explicit gradients intact.
    # Coarse helper lanes on a grazing silhouette can cross the eye plane.
    threshold = ".28" if suffix == WIDE else ".044"
    body = one(body, flight.FIELD_WEIGHT, "pixelMetres=max(pixelMetres," + threshold + ");\n" + flight.FIELD_WEIGHT)

    body = route(field_pixel(weather_pixel(body)))
    if suffix == WIDE:
        body = weather_mixed(guard_survey(body))
    elif suffix == BENCH:
        body = bench(body)
    body = prehash(body)
    body = one(body, "SWARD_OPTICS", sward.TRANSFER)
    signature = flight.TAG + suffix[1:] + " from " + hashlib.sha256(original.encode()).hexdigest()
    return signature + "\n" + body, (weather_body(original), field_body(original))


def vertex_code(ue, mat, pins, extras):
    """Verify both custom vertex expressions and every input source."""
    edit = ue.MaterialEditingLibrary
    inputs = ("WP", "PatchOffsetM")
    if not extras:
        raise ValueError("Empty vertex payload")
    for key, code in zip(EXTRA, extras):
        vertex = pins[key]
        if not isinstance(vertex, ue.MaterialExpressionVertexInterpolator):
            raise ValueError("Unexpected connection at " + key)
        previous = list(edit.get_inputs_for_material_expression(mat, vertex))
        if len(previous) != 1 or not isinstance(previous[0], ue.MaterialExpressionCustom):
            raise ValueError("Unexpected vertex expression at " + key)
        node = previous[0]
        links = list(edit.get_inputs_for_material_expression(mat, node))
        if (links != [pins[k] for k in inputs] or
                node.get_editor_property("output_type") != ue.CustomMaterialOutputType.CMOT_FLOAT4 or
                str(node.get_editor_property("code")) != code):
            raise ValueError("Unexpected vertex source or pins at " + key)


def attach(ue, mat, node, pins, extra):
    # UE 5.8 reserves sixteen scalar coordinates. The parent uses four
    # float2 UVs. Each new float4 occupies two of the remaining pairs.
    from build_content import connect, custom_node, expr
    slots = list(node.get_editor_property("inputs"))
    for name in EXTRA:
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", name)
        slots.append(pin)
    node.set_editor_property("inputs", slots)
    source = [(key, pins[key], "") for key in ("WP", "PatchOffsetM")]
    for i, (key, code) in enumerate(zip(EXTRA, extra)):
        y = 8040 + i * 390
        vert = custom_node(mat, code, ue.CustomMaterialOutputType.CMOT_FLOAT4, source, -1710, y)
        value = expr(mat, ue.MaterialExpressionVertexInterpolator, -1090, y)
        connect(vert, "", value, "VS")
        connect(value, "", node, key)


def install(ue):
    sg = flight.sg
    assets = ue.EditorAssetLibrary
    _, _, base = sg.graph(ue, sg.UNIVERSAL)
    parent, pins, arden = sg.graph(ue, sg.ARDEN)
    if arden != sg.specialize(base):
        raise RuntimeError("Refresh Arden ground first")
    for name in sward.FAMILY:
        _, _, source = sg.graph(ue, sg.ARDEN + name)
        if sward.transform(arden, name) != source:
            raise RuntimeError("Refresh with install_sward.py first")
    if any(key in pins for key in EXTRA):
        raise RuntimeError("Unexpected parent vertex payload")
    for suffix in (WIDE, BENCH, MEADOW):
        path = sg.ARDEN + suffix
        code, extra = plan(arden, suffix)
        exists = assets.does_asset_exist(path)
        if not exists and not assets.duplicate_asset(sg.ARDEN, path):
            raise RuntimeError("Cannot duplicate Arden for " + path)
        mat = assets.load_asset(path)
        node, links, previous = sg.graph(ue, path)
        order = list(pins) + (list(EXTRA) if exists else [])
        if (node == parent or node.get_path_name().split(".", 1)[0] != path or
                (exists and not previous.startswith(flight.TAG + suffix[1:] + " from ")) or
                (not exists and previous != arden) or list(links) != order or
                any(sg.signature(ue, links[k]) != sg.signature(ue, pins[k]) for k in pins)):
            raise RuntimeError("Unknown derivative or altered input at " + path)
        if exists:
            vertex_code(ue, mat, links, extra)
            if previous == code:
                ue.log("[SwardPlateau] Current " + path)
                continue
            from pbr_snapshot import editor_snapshot
            editor_snapshot(ue, [path], "sward_plateau" + suffix.lower())
        else:
            attach(ue, mat, node, links, extra)
        node.set_editor_property("code", code)
        _, checked, installed = sg.graph(ue, path)
        if (installed != code or list(checked) != list(pins) + list(EXTRA) or
                any(checked[k] != links[k] for k in pins)):
            raise RuntimeError("Material links changed " + path)
        vertex_code(ue, mat, checked, extra)
        ue.MaterialEditingLibrary.recompile_material(mat)
        if not assets.save_asset(path, only_if_is_dirty=False):
            raise RuntimeError("Failed to save " + path)
        ue.log("[SwardPlateau] Saved " + path)
    ue.log("[SwardPlateau] SUCCESS")


if __name__ == "__main__":
    import unreal
    install(unreal)
