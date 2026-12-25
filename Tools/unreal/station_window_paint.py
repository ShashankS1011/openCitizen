"""The paint of Highport's own windows from outside: whole flats and floors dark beside lit ones, a few cooler.

The windows of the flats, the hotel and the tower hang on the light paint of the cities, one brightness for all: turned up, they read as a printed
row. This one decides by the place in the piece and by the piece, so no mesh has to be made anew. SpaceStationNight.cpp puts it on.

    station_window_paint.py --check    (without the editor: how many are lit)
"""
from __future__ import annotations

import sys

FOLDER, NAME = "/Game/Materials/PBR", "M_StationWindow"

# The same sums stand in paint() for the preview. (Whole numbers: a sine of large numbers differs from card to card.)
WINDOWS = r"""
int3 at = int3(floor(P.x/FlatCm), floor(P.y/FlatCm), floor((P.z-FloorBase)/FloorCm));
uint piece = uint(Luck*4095.);
uint3 v = uint3(at+1024)*uint3(1u,1u,1u) + uint3(piece,piece*3u,piece*7u);
v = v*1664525u + 1013904223u;
v.x += v.y*v.z; v.y += v.z*v.x; v.z += v.x*v.y;
v ^= v >> 16u;
v.x += v.y*v.z; v.y += v.z*v.x; v.z += v.x*v.y;
float3 luck = float3(v & 1023u)/1023.;
uint row = (uint(at.z+1024)*7919u + piece*104729u)*2654435761u;
float floorLuck = float((row >> 12u) & 1023u)/1023.;
float lit = floorLuck < DarkFloors || luck.x > LitFlats ? 0. : 1.;
float3 tone = luck.y < CoolFlats ? Cool : luck.y > .86 ? Warm*float3(1.,.84,.66) : Warm;
Base = lerp(float3(.012,.014,.017), tone*.10, lit);
return tone*Strength*SeatLevel*lerp(.004, .42+.95*luck.z*luck.z, lit);
"""
NUMBERS = {"FlatCm": 620., "FloorCm": 393.2, "FloorBase": 0., "DarkFloors": .1, "LitFlats": .8, "CoolFlats": .17, "Strength": 14., "SeatLevel": 1.}
WARM, COOL = (1., .72, .42), (.74, .87, 1.)


def paint(p, luck, flat=620., floor=393.2, base=0., dark_floors=.1, lit_flats=.8, cool_flats=.17):
    """What the shader does, for points p (n x 3, centimetres): brightness 0..1.4 and which tone (0 warm, 1 cool, 2 amber)."""
    import numpy as np
    m = 0xffffffff
    p = np.asarray(p, float)
    at = np.floor(np.c_[p[:, 0]/flat, p[:, 1]/flat, (p[:, 2]-base)/floor]).astype(np.int64)
    piece = int(luck*4095.)
    v = ((at+1024+np.array([piece, piece*3, piece*7])) & m)*1664525+1013904223 & m
    v = [v[:, 0].astype(object), v[:, 1].astype(object), v[:, 2].astype(object)]       # (whole numbers without end: the products pass 64 bits)
    for half in (0, 1):
        v[0] = (v[0]+v[1]*v[2]) & m
        v[1] = (v[1]+v[2]*v[0]) & m
        v[2] = (v[2]+v[0]*v[1]) & m
        if not half:
            v = [x ^ (x >> 16) for x in v]
    lucky = np.stack([(x & 1023).astype(float)/1023. for x in v], 1)
    row = ((at[:, 2]+1024).astype(object)*7919+piece*104729)*2654435761 & m
    floor_luck = ((row >> 12) & 1023).astype(float)/1023.
    lit = ~((floor_luck < dark_floors) | (lucky[:, 0] > lit_flats))
    tone = np.where(lucky[:, 1] < cool_flats, 1, np.where(lucky[:, 1] > .86, 2, 0))
    return np.where(lit, .42+.95*lucky[:, 2]**2, .004), tone


def run():
    import unreal
    import build_content as tools

    material, path = tools.material_asset(FOLDER, NAME)
    for use in (unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, unreal.MaterialUsage.MATUSAGE_NANITE):
        tools.EDIT.set_base_material_usage(material, use, True)

    def number(name, value, y):
        node = tools.expr(material, unreal.MaterialExpressionScalarParameter, -900, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", value)
        return node

    def tone(name, rgb, y):
        node = tools.expr(material, unreal.MaterialExpressionVectorParameter, -900, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", unreal.LinearColor(*rgb, 1.))
        return node

    given = [("P", tools.expr(material, unreal.MaterialExpressionLocalPosition, -900, -300), ""),
             ("Luck", tools.expr(material, unreal.MaterialExpressionPerInstanceRandom, -900, -200), "")]
    given += [(name, number(name, value, 80*i), "") for i, (name, value) in enumerate(NUMBERS.items())]
    given += [("Warm", tone("Warm", WARM, 760), ""), ("Cool", tone("Cool", COOL, 900), "")]
    node = tools.custom_node(material, WINDOWS, unreal.CustomMaterialOutputType.CMOT_FLOAT3, given, -300, 100,
                             [("Base", unreal.CustomMaterialOutputType.CMOT_FLOAT3)])
    rough = number("Roughness", .18, 1060)
    tools.connect_property(node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    tools.connect_property(node, "Base", unreal.MaterialProperty.MP_BASE_COLOR)
    tools.connect_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    tools.finish(material, path)
    unreal.log(f"[station windows] saved {path}")


if __name__ == "__main__":
    if "--check" in sys.argv:
        import numpy as np
        some = np.random.default_rng(3).uniform((-2000, -2000, 0), (2000, 2000, 2000), (4000, 3))
        for piece in (.05, .31, .77):
            level, tone = paint(some, piece)
            print(piece, "lit", round(float((level > .1).mean()), 2), "cool", round(float((tone[level > .1] == 1).mean()), 2))
    else:
        run()
