"""Import job `oldtrees`: what the older trees look like at a few metres, until the new ones stand.

The scanned alders wore white flakes: the backs of their leaves mirrored the sky. The trees we once generated had smooth trunks, orange like
clay: they get the grey brown of bark with long furrows, patches of lichen, and moss at the foot. Changes only the materials named below;
running it twice changes nothing more. (To go when the new trees stand.)"""
import unreal

EDIT, LIB = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
MP = unreal.MaterialProperty
KINDS, NAME = {"pine": (1.08, .97, .84), "oak": (1.02, .99, .90), "maple": (1.04, .98, .88), "willow": (1.03, .99, .88), "poplar": (1., 1., .93), "fir": (1.06, .98, .86)}, "old bark 1"
# (P in centimetres of the tree's own space, R a number for each tree. Furrows are drawn out ninefold along the trunk.)
BARK = """float light = dot(C,float3(.2126,.7152,.0722));
float around = atan2(P.y,P.x);
float3 q = float3(cos(around),sin(around),0.)*9.; q.z = P.z*.020;
float2 f = 0.; float gain = .62;
[unroll] for (int k = 0; k < 3; ++k)
{
    float3 c = floor(q), t = frac(q); t = t*t*(3.-2.*t); float n = 0.;
    [unroll] for (int i = 0; i < 8; ++i)
    {
        float3 o = float3(i&1,(i>>1)&1,(i>>2)&1), w = lerp(1.-t,t,o);
        n += w.x*w.y*w.z*frac(sin(dot(c+o,float3(127.1,311.7,74.7)))*43758.5453);
    }
    f.x += gain*n; f.y = k == 0 ? n : f.y; gain *= .55; q = q*2.13+17.;
}
float furrow = smoothstep(.36,.66,f.x/1.15);
float3 bark = float3(HUE)*clamp(light*.9,.045,.15)*lerp(.42,1.18,furrow);
bark = lerp(bark,float3(.150,.158,.128),.42*smoothstep(.60,.78,f.y)*furrow);
float moss = smoothstep(150.+130.*R,10.,P.z+90.*(f.y-.5)+35.*sin(around+6.283*R))*smoothstep(.25,.6,f.x);
return lerp(bark,float3(.050,.068,.018)*lerp(.6,1.3,f.x),.85*moss);"""


def bark(material, hue):
    """True if it changed something."""
    source = EDIT.get_material_property_input_node(material, MP.MP_BASE_COLOR)
    if source is None or source.get_editor_property("desc") == NAME:
        return False
    pin = str(EDIT.get_material_property_input_node_output_name(material, MP.MP_BASE_COLOR))
    place = EDIT.create_material_expression(material, unreal.MaterialExpressionLocalPosition, -300, 1200)
    luck = EDIT.create_material_expression(material, unreal.MaterialExpressionPerInstanceRandom, -300, 1400)
    node = EDIT.create_material_expression(material, unreal.MaterialExpressionCustom, 300, 0)
    node.set_editor_property("description", NAME)
    node.set_editor_property("desc", NAME)
    node.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    pins = []
    for name in "CPR":
        one = unreal.CustomInput()
        one.set_editor_property("input_name", name)
        pins.append(one)
    node.set_editor_property("inputs", pins)
    node.set_editor_property("code", BARK.replace("HUE", "%.2f,%.2f,%.2f" % hue))
    rough = EDIT.create_material_expression(material, unreal.MaterialExpressionConstant, 300, 400)
    rough.set_editor_property("r", .92)
    if not (EDIT.connect_material_expressions(source, pin, node, "C") and EDIT.connect_material_expressions(place, "", node, "P")
            and EDIT.connect_material_expressions(luck, "", node, "R") and EDIT.connect_material_property(node, "", MP.MP_BASE_COLOR)
            and EDIT.connect_material_property(rough, "", MP.MP_ROUGHNESS)):
        raise RuntimeError("cannot connect in " + material.get_name())
    return True


def dull(instance):
    """The alder's leaves: no mirror on their backs, a waxy but broad gloss in front. Says what it found, for the next look."""
    names = [str(n) for n in EDIT.get_scalar_parameter_names(instance)]
    now = {n: EDIT.get_material_instance_scalar_parameter_value(instance, n) for n in names}
    if instance.get_name() == "MI_BlackAlder_TwoSided":
        unreal.log("[oldtrees] alder leaf: " + ", ".join("%s %.3g" % one for one in sorted(now.items())))
        try:
            for n in EDIT.get_vector_parameter_names(instance):
                unreal.log("[oldtrees] alder leaf colour %s %s" % (n, EDIT.get_material_instance_vector_parameter_value(instance, n)))
        except Exception as problem:
            unreal.log_warning("[oldtrees] cannot list the colours: %r" % problem)
    want = {"Leaf Backside Specular": .12, "Backside Specular": .12, "Leaf Backside Roughness": .85, "Backside Roughness": .85, "Specular": .25}
    done = False
    for name, value in want.items():
        if name in now and abs(now[name] - value) > .004:
            EDIT.set_material_instance_scalar_parameter_value(instance, name, value)
            if abs(EDIT.get_material_instance_scalar_parameter_value(instance, name) - value) > .004:
                raise RuntimeError("%s does not take %s" % (instance.get_name(), name))
            done = True
    return done


def run():
    changed = 0
    for kind, hue in KINDS.items():
        for part in ("trunk", "branches"):
            path = "/Game/Planet/Trees/M_%s_%s" % (kind, part)
            material = LIB.load_asset(path) if LIB.does_asset_exist(path) else None
            if not isinstance(material, unreal.Material):
                unreal.log_warning("[oldtrees] no material " + path)
                continue
            if part == "branches" and material.get_editor_property("blend_mode") == unreal.BlendMode.BLEND_MASKED:
                unreal.log("[oldtrees] %s holds twigs with leaves: left alone" % material.get_name())
                continue
            done = bark(material, hue)
            if done:
                EDIT.recompile_material(material)
                if not LIB.save_asset(path, only_if_is_dirty=False):
                    raise RuntimeError("cannot save " + path)
                changed += 1
            unreal.log("[oldtrees] %s %s" % (material.get_name(), "has bark now" if done else "as it was"))
    leaves = [p for p in LIB.list_assets("/Game/BlackAlder/Materials", recursive=True, include_folder=False) if "TwoSided" in p]
    for path in leaves:
        instance = LIB.load_asset(path)
        if isinstance(instance, unreal.MaterialInstanceConstant) and dull(instance):
            EDIT.update_material_instance(instance)
            if not LIB.save_asset(path, only_if_is_dirty=False):
                raise RuntimeError("cannot save " + path)
            changed += 1
    unreal.log("[oldtrees] %d of %d materials changed" % (changed, 2 * len(KINDS) + len(leaves)))
    if not changed:
        unreal.log_warning("[oldtrees] nothing changed")


# (It shares its turn with other people's jobs: an old tree must not stop their build.)
try:
    run()
except Exception as problem:
    unreal.log_warning("[oldtrees] FAILED: %r" % problem)
