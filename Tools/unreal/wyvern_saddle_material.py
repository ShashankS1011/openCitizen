"""Seat leather for the Wyvern's two flight chairs.

The cushions had fallen back to a tan tarpaulin with a weave several
centimetres wide. This is a full-grain hide from the scanned fabric set,
laid on in the chair's own space so it turns with the swivel: perforated
down the middle, with a double row of copper stitching at each side.
"""
from __future__ import annotations

FABRIC = "/Game/Materials/Megascans/Cloth/UniformFabrics/Textures/T_FabricGenericLeatherFullGrainBlackXjghdaf_"
SLOT = "wyv7_ty_fabric_seat"
NAME = "M_WyvernSaddle"
GRAIN_CM = 26.  # width of one repeat of the scan

# Local position is in centimetres: X forward, Y starboard, Z up.
SADDLE = r"""
float3 n = normalize(Face);
float3 w = pow(abs(n), 6.);
w /= max(w.x+w.y+w.z, 1e-4);
float3 mask = MaskX*w.x + MaskY*w.y + MaskZ*w.z;
// Scan relief added to the real surface on whichever plane faces it.
float3 bump = float3(0.,NormX.xy)*w.x + float3(NormY.x,0.,NormY.y)*w.y + float3(NormZ.xy,0.)*w.z;
bump *= .62;

float3 hide = Hide.rgb;
float grain = mask.g;
float cavity = saturate(mask.r);
float soft = sin(P.x*.31+1.7*sin(P.z*.17))*sin(P.y*.27+P.z*.13);
hide *= .86 + .2*cavity + .07*soft;
float rough = lerp(.43,.66,grain) - .04*soft;

// Flat coordinates on the cushion: across it, then up or along it.
float2 q = float2(P.y, w.x > w.z ? P.z : P.x);
float facing = saturate(1.-2.6*w.y);
float texel = max(length(fwidth(P)), 1e-3);

// Breathing holes on a staggered 8 mm grid, gone before they can shimmer.
float inside = (1.-smoothstep(9.4,9.9,abs(q.x)))*facing;
float2 cell = q/float2(.8,.69);
cell.x += .5*fmod(abs(floor(cell.y)),2.);
float2 off = (frac(cell)-.5)*float2(.8,.69);
float hole = 1.-smoothstep(.095,.135+.5*texel,length(off));
hole *= inside*(1.-smoothstep(.12,.3,texel));
float veil = inside*smoothstep(.12,.3,texel)*.07;
hide *= 1.-.86*hole-veil;
rough = lerp(rough,.9,hole);

// Two rows of thread lying in a pressed seam.
float side = abs(q.x);
float pressed = exp(-pow((side-10.9)/.42,2.))*facing;
float row = min(abs(side-10.45),abs(side-11.35));
float along = abs(frac(q.y/.62)-.5)*.62;
float thread = (1.-smoothstep(.045,.075+.5*texel,row))*(1.-smoothstep(.2,.235+.4*texel,along))*facing;
thread *= 1.-smoothstep(.1,.24,texel);
hide *= 1.-.33*pressed;
hide = lerp(hide,Thread.rgb,thread);
rough = lerp(rough,.58,thread);
bump.y -= sign(q.x)*(side-10.9)*pressed*.5;

// Worn a little smoother where a back and shoulders rub.
float rub = saturate(.5+.7*soft)*saturate(w.x*1.4-.2);
rough -= .07*rub;
hide *= 1.+.12*rub;

Local = normalize(n + bump);
Rough = clamp(rough,.3,.92);
Occlusion = saturate(lerp(1.,cavity,.55)*(1.-.6*hole)*(1.-.25*pressed));
return saturate(hide);
"""


def build(folder):
    import unreal
    import build_content as tools

    material, path = tools.material_asset(folder, NAME)
    material.set_editor_property("two_sided", False)
    material.set_editor_property("tangent_space_normal", False)
    unreal.MaterialEditingLibrary.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_NANITE, True)
    # The bind position is there for vertices only; pixels get it handed down.
    bind = tools.expr(material, unreal.MaterialExpressionPreSkinnedPosition, -2300, -200)
    position = tools.expr(material, unreal.MaterialExpressionVertexInterpolator, -2050, -200)
    tools.connect(bind, "", position, "VS")
    normal = tools.expr(material, unreal.MaterialExpressionVertexNormalWS, -1500, 700)
    face = tools.expr(material, unreal.MaterialExpressionTransform, -1250, 700)
    face.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
    face.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    tools.connect(normal, "", face, "")
    scale = tools.expr(material, unreal.MaterialExpressionConstant, -1900, 0)
    scale.set_editor_property("r", 1./GRAIN_CM)
    grain = tools.expr(material, unreal.MaterialExpressionMultiply, -1700, -100)
    tools.connect(position, "", grain, "A")
    tools.connect(scale, "", grain, "B")

    sources = [("P", position, ""), ("Face", face, "")]
    kinds = unreal.MaterialSamplerType
    for column, (axis, keep) in enumerate((("X", "gb"), ("Y", "rb"), ("Z", "rg"))):
        plane = tools.expr(material, unreal.MaterialExpressionComponentMask, -1500, -500+column*300)
        for channel in "rgba":
            plane.set_editor_property(channel, channel in keep)
        tools.connect(grain, "", plane, "")
        for row, (label, suffix) in enumerate((("Norm", "N"), ("Mask", "ORM"))):
            texture = unreal.EditorAssetLibrary.load_asset(FABRIC + suffix)
            if texture is None:
                raise RuntimeError(f"Missing {FABRIC}{suffix}")
            setting = str(texture.get_editor_property("compression_settings"))
            if "NORMALMAP" in setting:
                kind = kinds.SAMPLERTYPE_NORMAL
            elif "MASKS" in setting:
                kind = kinds.SAMPLERTYPE_MASKS
            else:
                kind = kinds.SAMPLERTYPE_COLOR if texture.get_editor_property("srgb") else kinds.SAMPLERTYPE_LINEAR_COLOR
            if texture.get_editor_property("virtual_texture_streaming"):
                kind = {kinds.SAMPLERTYPE_NORMAL: kinds.SAMPLERTYPE_VIRTUAL_NORMAL, kinds.SAMPLERTYPE_MASKS: kinds.SAMPLERTYPE_VIRTUAL_MASKS,
                        kinds.SAMPLERTYPE_COLOR: kinds.SAMPLERTYPE_VIRTUAL_COLOR,
                        kinds.SAMPLERTYPE_LINEAR_COLOR: kinds.SAMPLERTYPE_VIRTUAL_LINEAR_COLOR}[kind]
            node = tools.expr(material, unreal.MaterialExpressionTextureSample, -1200, -700+column*300+row*140)
            node.set_editor_property("texture", texture)
            node.set_editor_property("sampler_type", kind)
            tools.connect(plane, "", node, "UVs")
            sources.append((label+axis, node, "RGB"))
    for index, (label, rgb) in enumerate((("Hide", (.128, .058, .029)), ("Thread", (.62, .2, .066)))):
        shade = tools.expr(material, unreal.MaterialExpressionVectorParameter, -900, 500+index*170)
        shade.set_editor_property("parameter_name", label)
        shade.set_editor_property("default_value", unreal.LinearColor(*rgb, 1.))
        sources.append((label, shade, ""))

    kind = unreal.CustomMaterialOutputType
    prop = unreal.MaterialProperty
    node = tools.custom_node(material, SADDLE, kind.CMOT_FLOAT3, sources, -500, 0,
                             extra_outputs=[("Local", kind.CMOT_FLOAT3), ("Rough", kind.CMOT_FLOAT1), ("Occlusion", kind.CMOT_FLOAT1)])
    world = tools.expr(material, unreal.MaterialExpressionTransform, -200, 220)
    world.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
    world.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    tools.connect(node, "Local", world, "")
    tools.connect_property(node, "", prop.MP_BASE_COLOR)
    tools.connect_property(world, "", prop.MP_NORMAL)
    tools.connect_property(node, "Rough", prop.MP_ROUGHNESS)
    tools.connect_property(node, "Occlusion", prop.MP_AMBIENT_OCCLUSION)
    tools.finish(material, path)
    unreal.log(f"[Wyvern Refit] Saved {path}")
    return path


def fit(folder, mesh_path):
    """Put the leather on a chair that is already imported, leaving its geometry alone."""
    import unreal

    path = build(folder)
    leather = unreal.EditorAssetLibrary.load_asset(path)
    mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
    if mesh is None:
        raise RuntimeError(f"Missing {mesh_path}")
    slots = [str(s.get_editor_property("material_slot_name")).lower() for s in mesh.get_editor_property("static_materials")]
    if slots.count(SLOT) != 1:
        raise ValueError(f"Expected one {SLOT} in {slots}")
    mesh.set_material(slots.index(SLOT), leather)
    if not unreal.EditorAssetLibrary.save_asset(mesh_path, only_if_is_dirty=False):
        raise RuntimeError(f"Unable to save {mesh_path}")
    unreal.log(f"[Wyvern Refit] Leather fitted to {mesh_path}")
