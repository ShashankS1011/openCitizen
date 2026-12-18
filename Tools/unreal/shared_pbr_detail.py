"""Height and material response for the two installed opaque PBR graphs.

The old custom expressions remain the canonical climate, wear and livery code.
Only a known graph is upgraded. A new SurfaceDetail scalar at 0 selects the old
shading without changing the installed parameters, UVs or texture overrides.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import textwrap


TIER = "/Game/Materials/PBR/M_SpaceGame_TieredMaster"
WYVERN = "/Game/Art/Ships/V7/Wyvern/Refit/Finish/M_WyvernFinish"
PANEL = "/Game/Materials/PBR/Textures/ShipPaneling/T_ScHullPanelLight4k"
MASK = "/Game/Textures/Arch/T_fabric_weave_A"
SCAN_MANIFEST = Path(__file__).resolve().parents[2] / "SourceAssets/generated/surface_scans/manifest.json"
OLD_HIGH = "b92620756448ac258abd18dce2459202aaa37d4b104e4300f591f789da80e4df"
OLD_LOW = "ed056310d9ae8852d569a5aa62ab4750e73a0bfc56a62b89b2faf0d3caeb20a2"
OLD_COAT = "de06cb4ec99a265d91c6bb6a8f19f9a28ec62c537d630c7a23590dd63d2732fa"

# Reference tile width in metres, *additional* shading relief in mm across
# a full 0..1 height ramp and measured mean metal fraction. Added amplitudes
# deliberately cover only a fraction of the normal map's slopes. Smaller
# hardware using the same stock gets proportionally shallower indentations.
# A negative mean reserves the scan's lustre for a non-metallic weave.
STOCK = {
    "T_PBR_AdobePlaster":       (2., 2.65, 0.),
    "T_PBR_InteriorPlaster":    (2., 1.7, 0.),
    "T_PBR_ConcreteBrutalist":  (2., 2.5, 0.),
    "T_PBR_CorrugatedRust":     (2., .93, 0.),
    "T_PBR_PaintedSteel":       (2., 2.34, 0.),
    "T_PBR_SandstoneBlock":     (2., 4.6, 0.),
    "T_PBR_DarkMetal":          (1., .84, .38564),
    "T_PBR_RustyGrate":         (.75, 2.2, .08515),
    "T_PBR_AsphaltPad":         (2., 1.44, 0.),
    "T_PBR_WeatheredWood":      (1.5, 1.48, 0.),
    "T_PBR_CanvasTarp":         (.45, .097, -.24813),
    "T_PBR_DesertDirt":         (2., 3.1, 0.),
    "T_PBR_CliffRock":          (2., 5.5, 0.),
    "T_PBR_RedCliffRock":       (2., 6., 0.),
    "T_PBR_AerospacePanel":     (2., 0., .06821),  # no height, AO is aliased
    "T_ScHullPanelLight4k":     (4., 1.65, .27782),
    "T_ScHullPanelDark4k":      (4., 1.65, .53469),
    "T_ScHullGreebleTrim4k":    (4., 1.40, .54297),
}

OUTFITS = ("/Game/MetaHumans/CustomOutfits/NavalOfficer/Materials/MI_PBR_Officer_",
           "/Game/MetaHumans/CustomOutfits/Smuggler/Materials/MI_PBR_Smuggler_")


def cloth_scans(manifest):
    """Match full package names, never a similar-looking fabric."""
    return {row["folder"] + "/" + row["texture"]: row for row in manifest["assets"].values()
            if row["kind"] == "cloth"}


def response(package, textures, scalars, scans):
    """Return RGB=(relief millimetres, measured metal mean, uses ORMH), packed map, reason."""
    disabled = (0., 0., 0.)
    col = textures.get("ColTex", "")
    if package.startswith(OUTFITS):
        if col.endswith("_BC") and textures.get("NorTex") == col[:-3] + "_N":
            prefix = col[:-3]
            if prefix not in scans:
                raise ValueError("Missing calibrated fabric " + prefix)
            scale = float(scans[prefix]["scale_m"])
            if not 0. < scale <= .01:
                raise ValueError("Invalid textile height in metres for " + prefix)
            # True UV weave and old garment scale are preserved. Add only
            # the residual relief over the paired high-frequency normal.
            return (.38 * scale * 1000., 0., 1.), prefix + "_ORM", "packed"
        return disabled, None, "outfit coating"
    if (not col.startswith("/Game/Materials/PBR/Textures/") or not col.endswith("_Col")
            or not package.startswith(("/Game/Materials/PBR/", "/Game/Art/Ships/"))):
        return disabled, None, "outside library"
    prefix = col[:-4]
    stock = STOCK.get(prefix.rsplit("/", 1)[-1])
    if not stock or any(textures.get(k + "Tex") != prefix + "_" + k for k in ("Nor", "Rough", "AO")):
        return disabled, None, "unmatched set"
    width, mm, mean = stock
    if textures.get("DispTex") != prefix + "_Disp":
        mm = 0.
    if textures.get("MetalTex") != prefix + "_Metal":
        mean = 0.
    if scalars.get("UseTriplanar", 1.) > .5:
        tile = scalars.get("PhysicalSizeM", width) / max(.01, abs(scalars.get("UVScale", 1.)))
        mm *= max(0., min(1.35, tile / width))
    # Seals, painted carbon and the dark console inserts are not bare metal.
    if package.endswith(("_Seal", "_HabSeal", "_Carbon", "_Nitrile")):
        mm, mean = min(.08, mm), 0.
    return (mm, mean, 0.), None, "matched" if mm else "no matching height"


def sha(code):
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def once(code, before, after):
    if code.count(before) != 1:
        raise ValueError("Unexpected shader anchor " + before[:56])
    return code.replace(before, after)


# For local position P in metres and height h in metres, invert the 2 x 2
# differential on the surface. The determinant sign matters for mirrored
# meshes / negative projection faces. Never divide by a raw screen gradient.
# Take all quad derivatives outside view-dependent branches, then fade when
# the two projected axes are nearly collinear. Smoothly bound added slope.
GRADIENT = r"""
float3 pbrDx = ddx(pbrPoint);
float3 pbrDy = ddy(pbrPoint);
float3 pbrRowX = cross(pbrDy, pbrFace);
float3 pbrRowY = cross(pbrFace, pbrDx);
float pbrDet = dot(pbrDx, pbrRowX);
float pbrArea = max(dot(pbrDx,pbrDx)*dot(pbrDy,pbrDy),1.e-24);
float pbrAngle = smoothstep(.025,.17,abs(pbrDet)*rsqrt(pbrArea));
float3 pbrRise = -(pbrRowX*ddx(pbrHeight)+pbrRowY*ddy(pbrHeight))
                 * (sign(pbrDet)/max(abs(pbrDet),1.e-12));
pbrRise *= pbrAngle * rsqrt(1. + dot(pbrRise,pbrRise)*30.8642);
"""


def gradient(point, face, height):
    return (f"float3 pbrPoint = {point};\nfloat3 pbrFace = {face};\nfloat pbrHeight = {height};\n"
            + GRADIENT)


def packed_path(code, start, end, sample):
    """A packed outfit replaces the inherited wall rough/AO/metal/height reads."""
    a = code.index(start)
    b = code.index(end, a)
    fallback = textwrap.indent(code[a:b].rstrip(), "    ")
    return (code[:a] + """
    [branch] if (useFabric)
    {
        float4 fabric = """ + sample + """;
        aoTex = fabric.r;
        roughTex = fabric.g;
        metalTex = fabric.b;
        dispTex = fabric.a;
    }
    else
    {
""" + fallback + """
    }

""" + code[b:])


def high_shader(code):
    """Patch the full quality path. Leave Medium/Low and all material roots alone."""
    if sha(code) != OLD_HIGH:
        raise ValueError("Unrecognised Tiered high shader")
    code = once(code, "float3 norTS;", """float3 norTS;
float detailMix = saturate(SurfaceDetail);
bool useFabric = (ScanResponse.z > .5) && (detailMix > .5);
float3 faceRise = float3(0.,0.,0.);""")
    code = packed_path(code, "    float roughFine =", "    float nStr =",
                       """Texture2DSampleGrad(TPacked,TPackedSampler,uvX,duvX_dx,duvX_dy)*triW.x
                      + Texture2DSampleGrad(TPacked,TPackedSampler,uvY,duvY_dx,duvY_dy)*triW.y
                      + Texture2DSampleGrad(TPacked,TPackedSampler,uvZ,duvZ_dx,duvZ_dy)*triW.z""")
    code = packed_path(code, "    roughTex = Texture2DSample(TRough, TRoughSampler, uvFlat)",
                       "    norTS    =", "Texture2DSampleGrad(TPacked,TPackedSampler,uvFlat,duvF_dx,duvF_dy)")
    # No high-frequency fake plaster AO or roughness in a real weave.
    # Keep the authentic fine normal, which comes from the same BC/N pair.
    for coord in ("uvMicroX", "uvFlatMicro"):
        anchor = "        float roughMicro = Texture2DSampleGrad(TRough, TRoughSampler, " + coord
        a = code.index(anchor)
        b = code.index("        norTS = ", a)
        c = code.index("        roughTex = saturate", b)
        d = code.index("\n    }", c)
        micro = textwrap.indent(code[a:b].rstrip() + "\n" + code[c:d], "    ")
        code = code[:a] + code[b:c] + "        if (!useFabric)\n        {\n" + micro + "\n        }" + code[d:]
    # Map XY into the actual continuous yz, xz, xy projection coordinates,
    # including macro and micro samples. Never flip a face to hide a seam.
    code = once(code, "};\n\nFSGTiered SG;", """    float3 ProjectRise(float3 x, float3 y, float3 z, float3 w)
    {
        return float3(y.x*w.y+z.x*w.z, x.x*w.x+z.y*w.z, x.y*w.x+y.y*w.y);
    }
};

FSGTiered SG;""")
    code = once(code, "    float3 norMacro = norFine;",
                "    faceRise = SG.ProjectRise(nx,ny,nz,triW);\n    float3 norMacro = norFine;")
    code = once(code, "        norMacro = normalize(mnx",
                """        faceRise = lerp(faceRise, SG.ProjectRise(mnx,mny,mnz,triW), norMacroMix);
        norMacro = normalize(mnx""")
    code = once(code, "        float3 norMicro = normalize(dnx",
                """        faceRise += (.14*microFade)*SG.ProjectRise(dnx,dny,dnz,triW);
        float3 norMicro = normalize(dnx""")
    code = once(code, "float baseMetal = (MetallicOverride", """
// The legacy material supplies a DarkMetal fallback texture even to
// plaster. A missing, unmatched or nonmetal weave map is dielectric.
float scanMetal = (useFabric || ScanResponse.y > 0.) ? metalTex : 0.;
float fallbackFreeMetal = lerp(metalTex,scanMetal,detailMix);
float baseMetal = (MetallicOverride""")
    code = once(code, "saturate(metalTex * MetallicScale)", "saturate(fallbackFreeMetal * MetallicScale)")
    layer = "float3 baseNor = norTS;"
    # Pixel-local metres retain precision at interplanetary coordinates.
    # Transform the additive slopes back into the tangent basis expected
    # by the existing material. The flat UV option already uses that basis.
    code = once(code, layer, gradient("lpMeters", "nLS",
                "dispTex * (.001 * max(0.,ScanResponse.x)) * clamp(1.+DisplacementStrength,0.,2.)") + """
float reliefFade = (1.-smoothstep(5.,19.,camDistM))*saturate(NormalStrength*2.5);
float3 deltaLS = faceRise + pbrRise*reliefFade;
deltaLS -= nLS*dot(deltaLS,nLS);
float3 riseWS = AxisXWS*(deltaLS.x/objScale.x)
              + AxisYWS*(deltaLS.y/objScale.y)
              + AxisZWS*(deltaLS.z/objScale.z);
float2 deltaTS = float2(dot(riseWS,Parameters.TangentToWorld[0]),
                        dot(riseWS,Parameters.TangentToWorld[1]));
float2 planted = (UseTriplanar > .5) ? deltaTS : norTS.xy + deltaTS;
float3 oriented = normalize(float3(planted,max(norTS.z,.18)));
float3 baseNor = normalize(lerp(norTS,oriented,detailMix));""")
    # Preserve calibrated substrate colour, scuffs and the metal override.
    # Mix a zero-centred mask only into exposed non-dielectric material.
    code = once(code, "Metallic = saturate(baseMetal);", """
float cleanArea = (1.-snowMask)*(1.-dustMask)*(1.-mossMask)*(1.-puddleCore)*(1.-totalDirt);
float metalAccent = 0.;
if (useFabric)
    metalAccent = .52*(metalTex-baseMetal);
else if ((ScanResponse.y > 0.) && (MetallicOverride >= 0.))
    metalAccent = clamp((metalTex-ScanResponse.y)*.46,-.16,.24)*saturate(MetallicOverride*6.);
Metallic = saturate(baseMetal+detailMix*metalAccent*cleanArea);
// Yarn catches light along raised threads without acquiring a metallic F0.
if (ScanResponse.y < 0.)
    baseRough -= clamp((metalTex+ScanResponse.y)*.084,-.023,.024)*cleanArea*detailMix;""")
    return code


def finish_shader(code):
    if sha(code) != OLD_COAT:
        raise ValueError("Unrecognised Wyvern finish shader")
    # Two real panel maps. Zero extra distant or rubber reads. The falloff
    # finishes ahead of the branch edge so an empty quad neighbour cannot
    # introduce a specular seam. No screen-space UVs or depth offsets.
    insert = """
float2 panelDxX = ddx(uvX), panelDyX = ddy(uvX);
float2 panelDxY = ddx(uvY), panelDyY = ddy(uvY);
float2 panelDxZ = ddx(uvZ), panelDyZ = ddy(uvZ);
float emboss = .5;
float sheetMetal = .27782;
[branch] if (cam < 23. && SurfaceDetail > .001 && Rubber < .5)
{
    emboss = Texture2DSampleGrad(TDisp,TDispSampler,uvX,panelDxX,panelDyX).r*weights.x
           + Texture2DSampleGrad(TDisp,TDispSampler,uvY,panelDxY,panelDyY).r*weights.y
           + Texture2DSampleGrad(TDisp,TDispSampler,uvZ,panelDxZ,panelDyZ).r*weights.z;
    sheetMetal = Texture2DSampleGrad(TMetal,TMetalSampler,uvX,panelDxX,panelDyX).r*weights.x
               + Texture2DSampleGrad(TMetal,TMetalSampler,uvY,panelDxY,panelDyY).r*weights.y
               + Texture2DSampleGrad(TMetal,TMetalSampler,uvZ,panelDxZ,panelDyZ).r*weights.z;
}
""" + gradient("p", "n", "emboss * (.00165 * saturate(PanelM*.25))")
    code = once(code, "// Six depth tests", insert + "\n// Six depth tests")
    code = once(code, "metal = lerp(metal,.78,scrape);", """
float reliefWeight = saturate(SurfaceDetail)*nearView*printStrength*(1.-Rubber);
metal = saturate(metal+clamp((sheetMetal-.27782)*.62,-.15,.23)*reliefWeight);
metal = lerp(metal,.78,scrape);""")
    code = once(code, "float3 gradient = rise*strength+bead*(water*.276*nearView);", """
float3 gradient = rise*strength + bead*(water*.276*nearView)
                + pbrRise*reliefWeight*(1.-.64*deck)*(1.-.72*trimWeight);""")
    return code

