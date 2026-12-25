"""Roots of the hair, on the skin under it.

The heads are baked without a scalp of their own, so a parting or a gap between
two locks showed bare forehead skin up to the crown. This is drawn over the head
once more and multiplies what is there by the colour of the hair, inside the
hairline only. The line runs through the face rig's own hairline joints, which
the game reads from each head and passes in.
"""
from __future__ import annotations

FOLDER = "/Game/Materials/Characters"
NAME = "M_ScalpShade"

# Bind-pose position in centimetres, Z up. Front: middle of the forehead at the
# hairline. Over: just above the ear, X its distance from the middle. Nape: where the hair ends behind.
SHADE = r"""
float ahead = sign(Front.y-Nape.y);
float u = (P.y-Over.y)*ahead;
float reach = max((Front.y-Over.y)*ahead, 1.);
float edge = u > 0. ? lerp(Over.z, Front.z, pow(saturate(u/reach), 1.4))
	: lerp(Over.z, Nape.z, smoothstep(0., 1., saturate(-u/3.2)));
// Uneven like a real one, and thin at the front. (Smooth noise: the waves that stood here before ran round the head as stripes.)
float ragged = 0., weight = .30;
float3 at = P*.85;
for (int turn = 0; turn < 3; ++turn)
{
	float3 c = floor(at), f = frac(at); f = f*f*(3.-2.*f);
	float4 low, high;
	for (int k = 0; k < 4; ++k)
	{
		float3 o = float3(k & 1, k >> 1, 0.);
		low[k] = frac(sin(dot(c+o, float3(127.1,311.7,74.7)))*43758.5453);
		high[k] = frac(sin(dot(c+o+float3(0.,0.,1.), float3(127.1,311.7,74.7)))*43758.5453);
	}
	float4 both = lerp(low, high, f.z);
	ragged += weight*2.*(lerp(lerp(both.x, both.y, f.x), lerp(both.z, both.w, f.x), f.y)-.5);
	at = at*2.17+3.7; weight *= .6;
}
// Cuts differ in where they start, and shade below the first hairs reads as a painted band on the forehead. So it
// begins well inside the line in front and comes in slowly.
float front = smoothstep(.25, .85, saturate(u/reach));
float within = P.z-edge+ragged*(1.+front) - 1.7*front;
float cover = smoothstep(.35, lerp(1.5, 4.6, front), within);
// The ear stands out past the side of the head below that line.
cover *= 1.-smoothstep(-.1, .35, abs(P.x)-Over.x)*step(P.z, Over.z+.6);
// An even shade, not dotted roots: the dots stood in rows between the cards.
float dark = cover*Amount*(.92+.25*ragged);
return lerp(float3(1.,1.,1.), Tint.rgb, saturate(dark));
"""


def build():
    import unreal
    import build_content as tools

    material, path = tools.material_asset(FOLDER, NAME)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MODULATE)
    material.set_editor_property("two_sided", False)
    for usage in (unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, unreal.MaterialUsage.MATUSAGE_MORPH_TARGETS):
        unreal.MaterialEditingLibrary.set_base_material_usage(material, usage, True)
    # The bind position is there for vertices only; pixels get it handed down.
    bind = tools.expr(material, unreal.MaterialExpressionPreSkinnedPosition, -1150, -200)
    position = tools.expr(material, unreal.MaterialExpressionVertexInterpolator, -900, -200)
    tools.connect(bind, "", position, "VS")
    sources = [("P", position, "")]
    # (An average head, for a preview only.)
    for row, (label, value) in enumerate((("Front", (0., 10.3, 173.4)), ("Over", (7.3, 0., 168.1)), ("Nape", (0., -4.1, 159.4)), ("Tint", (.12, .08, .06)))):
        node = tools.expr(material, unreal.MaterialExpressionVectorParameter, -900, row*180)
        node.set_editor_property("parameter_name", label)
        node.set_editor_property("default_value", unreal.LinearColor(*value, 1.))
        sources.append((label, node, ""))
    amount = tools.expr(material, unreal.MaterialExpressionScalarParameter, -900, 760)
    amount.set_editor_property("parameter_name", "Amount")
    amount.set_editor_property("default_value", .82)
    sources.append(("Amount", amount, ""))
    node = tools.custom_node(material, SHADE, unreal.CustomMaterialOutputType.CMOT_FLOAT3, sources, -400, 0)
    tools.connect_property(node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    tools.finish(material, path)
    unreal.log(f"[scalp] Saved {path}")


if __name__ == "__main__":
    build()
