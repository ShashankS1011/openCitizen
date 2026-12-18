"""Build the local precipitation shader and its shared terrain response.

The single collection belongs to the active view. It lets thousands of
terrain sections respond without re-registering their material proxies.
"""
from pathlib import Path
import sys

FOLDER = "/Game/Planet/Weather"
NAME = "MPC_Precipitation"
PARAM = "SurfaceWater"

FALL_CODE = r"""
float2 p = 2.*UV-1.;
float d = dot(p,p);
float mask, sheen;
float3 tint;
if (Payload.x < .5)
{
    // Shutter streak. The leading meniscus catches a short highlight.
    // The short exposure has a soft tail. Only the meniscus can
    // carry a sharp catch light, even when wind stretches the streak.
    float tail = smoothstep(-1.,-.06,p.y)*(1.-smoothstep(.47,1.,p.y));
    float w = .28+.57*tail;
    float glint = smoothstep(.25,.69,p.y)*(1.-smoothstep(.68,.91,p.y));
    mask = tail*(1.-smoothstep(.025,w,abs(p.x)));
    sheen = .61 + .42*tail + .55*glint;
    tint = float3(.78,.89,1.);
}
else if (Payload.x < 1.5)
{
    // Irregular rim and soft translucent core for tumbling ice.
    float corners = abs(p.x*p.x*p.x - 3.*p.x*p.y*p.y);
    mask = 1.-smoothstep(.025,.94,d+corners*.54);
    sheen = 1.07 - .29*p.x + .12*p.y;
    tint = float3(.87,.94,1.);
}
else
{
    // Thin, broken lip of a rain impact spreading across the ground.
    float radius = length(p);
    float arc = smoothstep(.55,.78,radius)*(1.-smoothstep(.78,.96,radius));
    mask = arc*(.47+.53*smoothstep(-.73,.28,p.x*p.y*2.+.12*p.y));
    sheen = 1.26;
    tint = float3(.66,.82,.94);
}
Alpha = saturate(mask * Payload.y);
float sun = saturate(SurfaceWater.z);
return tint * (4.8 + 12100.*sun) * sheen;
"""


def collection():
    import unreal
    from build_content import ASSETS, TOOLS
    ASSETS.make_directory(FOLDER)
    path = f"{FOLDER}/{NAME}"
    if ASSETS.does_asset_exist(path):
        asset = ASSETS.load_asset(path)
    else:
        asset = TOOLS.create_asset(NAME, FOLDER, unreal.MaterialParameterCollection,
                                   unreal.MaterialParameterCollectionFactoryNew())
    if not asset:
        raise RuntimeError(f"Failed to load {path}")
    vectors = list(asset.get_editor_property("vector_parameters"))
    if not any(str(v.get_editor_property("parameter_name")) == PARAM for v in vectors):
        param = unreal.CollectionVectorParameter()
        param.set_editor_property("parameter_name", PARAM)
        param.set_editor_property("default_value", unreal.LinearColor(0., 0., .75, 0.))
        asset.set_editor_property("vector_parameters", vectors + [param])
        if not ASSETS.save_loaded_asset(asset, only_if_is_dirty=False):
            raise RuntimeError(f"Failed to save {path}")
    return asset


def water_node(material, y, existing=None):
    import unreal
    from build_content import expr
    node = existing or expr(material, unreal.MaterialExpressionCollectionParameter, -900, y)
    node.set_editor_property("collection", collection())
    node.set_editor_property("parameter_name", PARAM)
    return node


def fall_material():
    import unreal
    from build_content import material_asset, expr, custom_node, connect_property, finish
    m, path = material_asset(FOLDER, "M_Precipitation")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("enable_responsive_aa", True)
    uv = expr(m, unreal.MaterialExpressionTextureCoordinate, -900, -375)
    params = expr(m, unreal.MaterialExpressionTextureCoordinate, -900, -130)
    params.set_editor_property("coordinate_index", 1)
    output = unreal.CustomMaterialOutputType
    shader = custom_node(m, FALL_CODE, output.CMOT_FLOAT3,
                         [("UV", uv, ""), ("Payload", params, ""), ("SurfaceWater", water_node(m, 55), "")],
                         -440, -260, extra_outputs=[("Alpha", output.CMOT_FLOAT1)])
    connect_property(shader, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    connect_property(shader, "Alpha", unreal.MaterialProperty.MP_OPACITY)
    finish(m, path)
    unreal.log(f"[Weather] Local precipitation saved to {path}")


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    collection()
    fall_material()


if __name__ == "__main__":
    main()
