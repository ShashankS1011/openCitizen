"""The floor of a wood with thickness: litter of leaves and of needles, moss mats, windfall twigs (Tools/assets/build_wood_beds.py) for /Game/Planet/Growth."""
import sys

from import_woodland import SRC, WOODLAND_CODE

# The leaves are the scans of import_woodland.py. Two strips on (4, 5) lie the same ones that rot under them; 1 is the duff below, 6 moss, 7 the bark of twigs.
BED_CODE = WOODLAND_CODE
for before, after in (
    ("float3 tissue = float3(.114,.057,.019);", "float rotted = (stripIndex==4.||stripIndex==5.) ? 1. : 0.; float strip = stripIndex-2.*rotted;\nfloat3 tissue = float3(.114,.057,.019);"),
    ("if (stripIndex == 0.)", "if (strip == 0.)"),
    ("else if (stripIndex == 1.)", "else if (strip == 1.)"),
    ("    tissue = lerp(float3(.025,.012,.007),float3(.189,.083,.031),smoothstep(.12,.83,uv.y));\n    tissue *= .72+.22*ridge+.31*rim+.25*uv.y;", """    // The scan of a real floor, laid flat by the plan of the bed (SPAN in build_wood_beds.py), as brown as the ground about it.
    float2 floorUV = uv*float2(4.4,3.2)/1.9, fdu = ddx(floorUV), fdv = ddy(floorUV);
    float3 crumb = Texture2DSampleGrad(TFloor,TFloorSampler,floorUV,fdu,fdv).rgb;
    tissue = clamp(crumb/float3(.155,.127,.088),.10,3.)*lerp(float3(.040,.028,.017),float3(.060,.042,.026),age);
    dryGloss = .92;"""),
    ("    tissue = lerp(float3(.058,.063,.021),float3(.222,.110,.032),age*.78+.21*uv.y);", """    // (Needles: each its own brown, a few still straw. They were all pale straw and read as mown hay.)
    tissue = lerp(float3(.034,.021,.011),float3(.135,.072,.030),saturate(.45*age+.55*uv.y));"""),
    ("else if (stripIndex == 2. || stripIndex == 3.)", "else if (strip == 2. || strip == 3.)"),
    ("float maple = stripIndex == 3. ? 1. : 0.;", "float maple = strip == 3. ? 1. : 0.;"),
    ("float3 col = stripIndex == 3. ?", "float3 col = strip == 3. ?"),
    ("    transmission = .16;\n    dryGloss = .65;", "    // (Under the fresh ones they are dark and matted, and hold the wet.)\n    tissue *= lerp(.92,.27,rotted);\n    transmission = lerp(.12,.02,rotted);\n    dryGloss = lerp(.68,.80,rotted);"),
    ("else if (stripIndex == 4.)", "else if (strip == 6.)"),
    ("    tissue = lerp(float3(.019,.081,.012),float3(.103,.215,.041),.37*age+.52*uv.y);\n    tissue *= .84+.25*ridge+.157*vein+.23*rim;\n    dryGloss = .51;\n    transmission = .32;\n    foot = .50+.50*smoothstep(0.,.48,h);",
     "    tissue = lerp(float3(.020,.036,.007),float3(.082,.112,.022),saturate(.30*age+.62*uv.y));\n    dryGloss = .90;\n    transmission = .22;\n    foot = .55+.45*uv.y;"),
    ("    tissue = lerp(float3(.102,.081,.031),float3(.34,.254,.139),uv.y);\n    tissue *= .62+.38*smoothstep(.06,.6,h);\n    transmission = .16;", "    tissue = lerp(float3(.040,.029,.020),float3(.105,.084,.062),saturate(.4*age+.5*uv.y));\n    transmission = 0.;"),
):
    if BED_CODE.count(before) != 1:
        raise ValueError("import_woodland.py has changed: " + before[:60])
    BED_CODE = BED_CODE.replace(before, after)


def main():
    import unreal as ue
    from import_bank_plants import growth_material, import_growth, TARGET
    assets = ue.EditorAssetLibrary
    scans = []
    for pin, key in (("TOak", "LeafSet016"), ("TMaple", "LeafSet027")):
        path = TARGET + "/T_Woodland_" + key
        if not assets.does_asset_exist(path):
            raise RuntimeError(path + " is missing: run import_woodland.py first")
        scans.append((pin, assets.load_asset(path)))
    floor = "/Game/Materials/Megascans/Surfaces/Arden/Textures/T_ForestFloorVmcjadofw_BC"
    if not assets.does_asset_exist(floor):
        raise RuntimeError(floor + " is missing")
    scans.append(("TFloor", assets.load_asset(floor)))
    import_growth(ue, growth_material(ue, "M_WoodBed", BED_CODE, (.8, .123, .063), scans, still=True), SRC / "generated/wood_beds", "WoodBeds")


if __name__ == "__main__":
    main()
