"""Install portable service items from build_fieldware.py in the UE editor.

Each static mesh uses a single section and a surface selector on UV0. No
physics or distance fields. Interactions use the owner's character capsule.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "Tools"), str(Path(__file__).resolve().parent)]
from orbital_fabrics import linear

SRC = ROOT / "SourceAssets/generated/fieldware"
TARGET = "/Game/Art/Fieldware"


def shade(surfaces):
    code = [
        "int cell = clamp((int)floor(Key.x*32.), 0, 31);",
        "float3 Pigment = float3(.18,.18,.18);",
        "float3 Surface = float3(.48,.05,0);",
    ]
    for index, (colour, roughness, metal, light) in enumerate(surfaces.values()):
        rgb = "float3(%.6f,%.6f,%.6f)" % linear(colour)
        code.append(f"if (cell == {index}) {{ Pigment={rgb}; Surface=float3({roughness},{metal},{light}); }}")
    # Fine machining lines and tiny cork flecks in item space. Fade out high
    # frequencies before they can shimmer across a moving four-pixel object.
    code.append("""
float2 mm = float2(frac(Key.x * 32.) - .5, Key.y - .5) * 555.55556;
float distanceFilter = 1. - smoothstep(.38,1.6,max(length(ddx(mm)),length(ddy(mm))));
float2 lattice = floor(mm * .93);
float3 v = frac(lattice.xyx * float3(.1071,.1267,.2383));
v += dot(v,v.zxy+33.33);
float fleck = frac((v.x+v.y)*v.z)-.5;
float lath = sin(mm.y*4.1 + .5*sin(mm.x*.08));
float bump = (fleck*.63 + .37*lath)*distanceFilter;
float cork = (cell==CORK_ID || cell==LINEN_ID) ? 1. : 0.;
float amplitude = .031 + .087*Surface.y + .24*cork;
float3 paint = Pigment * (1. + amplitude*bump);
RoughnessOut = clamp(Surface.x + .068*bump, .12, .96);
MetalOut = Surface.y;
LightOut = Pigment * Surface.z;
return paint;
""".replace("CORK_ID", str(list(surfaces).index("Cork")))
      .replace("LINEN_ID", str(list(surfaces).index("Linen"))))
    return "\n".join(code)


def material(ue, surfaces):
    from build_content import material_asset, expr, custom_node, connect_property, finish
    parent, path = material_asset(TARGET, "M_Fieldware")
    parent.set_editor_property("used_with_nanite", True)
    parent.set_editor_property("used_with_instanced_static_meshes", True)
    key = expr(parent, ue.MaterialExpressionTextureCoordinate, -810, -280)
    key.set_editor_property("coordinate_index", 0)
    typ, prop = ue.CustomMaterialOutputType, ue.MaterialProperty
    outputs = [("RoughnessOut", typ.CMOT_FLOAT1, prop.MP_ROUGHNESS),
               ("MetalOut", typ.CMOT_FLOAT1, prop.MP_METALLIC),
               ("LightOut", typ.CMOT_FLOAT3, prop.MP_EMISSIVE_COLOR)]
    node = custom_node(parent, shade(surfaces), typ.CMOT_FLOAT3, [("Key",key,"")], -520, -230,
                       extra_outputs=[(name, kind) for name, kind, _ in outputs])
    connect_property(node, "", prop.MP_BASE_COLOR)
    for name, _, usage in outputs:
        connect_property(node, name, usage)
    return finish(parent, path)


def main():
    import unreal as ue
    import import_v7_articulated_ships as kit
    from build_content import without_distance_field
    assets = ue.EditorAssetLibrary
    assets.make_directory(TARGET)
    spec = json.loads((SRC/"manifest.json").read_text(encoding="utf-8"))
    if "--receiver-only" in sys.argv:
        parent = assets.load_asset(TARGET+"/M_Fieldware")
        if not parent:
            raise RuntimeError("Install the Fieldware master before importing the receiver")
        spec["items"] = []
    else:
        parent = material(ue, spec["surfaces"])
    receiver = SRC/"receiver.json"
    if receiver.exists() or "--receiver-only" in sys.argv:
        extra = json.loads(receiver.read_text(encoding="utf-8"))
        if list(spec["surfaces"].items()) != list(extra["surfaces"].items()):
            raise ValueError("Rebuild receiver and Fieldware together after changing surface slots")
        spec["items"].extend(extra["items"])
    if "--material-only" in sys.argv:
        ue.log("[Fieldware] saved master with Nanite support")
        return
    for record in spec["items"]:
        tag = record["item"]
        asset = TARGET+"/SM_"+tag
        mesh = kit.imk._import_glb_static_mesh(SRC/(tag+".glb"), TARGET+"/_Staging", asset)
        if len(mesh.get_editor_property("static_materials")) != 1:
            raise ValueError(f"{tag} needs exactly one slot")
        mesh.set_material(0, parent)
        kit._strip_all_mesh_collision(mesh)
        without_distance_field(mesh)
        if not assets.save_loaded_asset(mesh, only_if_is_dirty=False):
            raise RuntimeError(asset)
        box = mesh.get_bounding_box()
        size = [(getattr(box.max,a)-getattr(box.min,a))*10. for a in "xyz"]
        if any(abs(dim-ref) > .75 for dim,ref in zip(size,record["size_mm"])):
            raise ValueError(f"{tag} scaled or rotated on import, got {size} mm")
        if abs(box.min.z*10.-record["bottom_mm"]) > .75:
            raise ValueError(f"{tag} grip origin moved")
        ue.log(f"[Fieldware] {tag} {[round(v,1) for v in size]} mm")
    ue.log(f"[Fieldware] validated {len(spec['items'])} portable items")


if __name__ == "__main__":
    main()
