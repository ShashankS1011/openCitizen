"""Install the residents' eyewear after importing Fieldware."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]/"SourceAssets/generated/optics"
TARGET = "/Game/Art/Fieldware/Optics"
sys.path[:0] = [str(HERE), str(HERE.parent)]


def coated_glass(ue):
    from build_content import material_asset, expr, custom_node, connect_property, finish, constant
    m, path = material_asset(TARGET, "M_CoatedOptic")
    m.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", False)
    mode = ue.TranslucencyLightingMode
    m.set_editor_property("translucency_lighting_mode", getattr(mode,"TLM_SURFACE_PER_PIXEL_LIGHTING",mode.TLM_SURFACE))
    # No screen-space refraction. Refraction samples behind a fast moving
    # face can double the iris. The shallow curved normals catch the sky.
    angle = expr(m,ue.MaterialExpressionFresnel,-810,-370)
    angle.set_editor_property("exponent", 2.15)
    angle.set_editor_property("base_reflect_fraction", .012)
    uv = expr(m,ue.MaterialExpressionTextureCoordinate,-810,-170)
    kind, prop = ue.CustomMaterialOutputType, ue.MaterialProperty
    coating = custom_node(m,"""
float radial = saturate(length(TexCoord - .5)*2.);
float rim = smoothstep(.81,1.,radial);
float glancing = saturate(Facing + .08*rim);
Coverage = min(.42,.053 + .066*rim + glancing*.36);
return lerp(float3(.082,.149,.183),float3(.34,.235,.139),glancing);
""",kind.CMOT_FLOAT3,[("Facing",angle,""),("TexCoord",uv,"")],-436,-310,
        extra_outputs=[("Coverage", kind.CMOT_FLOAT1)])
    connect_property(coating,"",prop.MP_BASE_COLOR)
    connect_property(coating,"Coverage",prop.MP_OPACITY)
    connect_property(constant(m,.125,162),"",prop.MP_ROUGHNESS)
    connect_property(constant(m,.36,53),"",prop.MP_SPECULAR)
    return finish(m,path)


def build():
    import unreal as ue
    import import_v7_articulated_ships as kit
    from build_content import without_distance_field
    assets = ue.EditorAssetLibrary
    assets.make_directory(TARGET)
    metal = assets.load_asset("/Game/Art/Fieldware/M_Fieldware")
    if not metal:
        raise RuntimeError("Import Fieldware before the frame assembly")
    glass = coated_glass(ue)
    records = json.loads((SRC/"manifest.json").read_text())
    for record in records:
        tag = record["item"]
        key = TARGET+"/SM_"+tag
        mesh = kit.imk._import_glb_static_mesh(SRC/(tag+".glb"), TARGET+"/_Staging", key)
        walls = mesh.get_editor_property("static_materials")
        slots = [str(w.get_editor_property("material_slot_name")) for w in walls]
        panes = [i for i, name in enumerate(slots) if "clearoptic" in name.lower()]
        if len(slots)!=2 or len(panes)!=1:
            raise ValueError(f"{key} unexpected sections {slots}")
        mesh.set_material(panes[0], glass)
        mesh.set_material(1-panes[0], metal)
        kit.imk._configure_glass_overlay_mesh(mesh)
        kit._strip_all_mesh_collision(mesh)
        without_distance_field(mesh)
        if mesh.get_editor_property("nanite_settings").get_editor_property("enabled"):
            raise ValueError(f"{key} cannot be a Nanite mesh with translucent lenses")
        box = mesh.get_bounding_box()
        size = [(getattr(box.max,k)-getattr(box.min,k))*10. for k in "xyz"]
        if (any(abs(v-w)>.65 for v,w in zip(size,record["size_mm"])) or
                abs(box.min.z*10.-record["bottom_mm"])>.65 or not 1. < box.max.y*10. < 8.):
            raise ValueError(f"{key} bridge orientation or size changed {box}")
        if not assets.save_loaded_asset(mesh, only_if_is_dirty=False):
            raise RuntimeError(key)
        ue.log(f"[Optics] {tag} verified {slots} {size} mm")
    ue.log(f"[Optics] Saved {len(records)} frames")


if __name__=="__main__":
    build()
