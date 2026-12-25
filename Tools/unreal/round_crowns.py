"""Import job `crowns`: gives the older generated broadleaf trees a crown that is lit as a body.

Their leaves came without normals, so a whole crown takes the light like a sheet of paper and stands pale beside the scanned
trees. Here the leaves of a crown lean outward from its middle, grow darker and less lit through toward the inside and the
underside, and differ a little from spray to spray and from tree to tree. Only the leaves of the kinds named below; running it
twice changes nothing more. (To go when the new trees stand.)"""
import unreal

EDIT, LIB = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
MP, OUT = unreal.MaterialProperty, unreal.CustomMaterialOutputType
KINDS, NAME = ("aspen", "birch", "maple", "oak", "poplar", "willow"), "crown light 1"
# How far out in the crown a leaf sits: 0 in the middle, 1 at the rim (the bounds hold the trunk too, so the middle lies above theirs).
# (The bounds are those of the tree's meshes, written in: the engine's own node gives those of a whole group of trees.)
WHERE = """float3 Lo = float3(LOW), Hi = float3(HIGH);
float3 q = (P-lerp(Lo,Hi,float3(.5,.5,.58)))/max((Hi-Lo)*float3(.5,.5,.46),1.);
float out_ = saturate(length(q)), up = saturate(.5+.5*q.z);
"""
SHADE = WHERE + """float3 cell = floor(P/55.); float spray = frac(sin(dot(cell,float3(12.9898,78.233,37.719)))*43758.5453);
float deep = lerp(DEEP,1.,smoothstep(.30,.95,out_))*lerp(.72,1.,up);
return C*deep*lerp(.80,1.16,spray)*lerp(float3(.90,.94,.96),float3(1.10,1.04,.92),R);"""
LEAN = WHERE + """float3 body = normalize(q/max(Hi-Lo,1.)*(Hi.z-Lo.z)+float3(0,0,.25));
return normalize(lerp(L,body,.62)+1e-4);"""


def custom(material, name, code, inputs, x, y):
    # (inputs: name -> node and its output)
    node = EDIT.create_material_expression(material, unreal.MaterialExpressionCustom, x, y)
    node.set_editor_property("description", name)
    node.set_editor_property("output_type", OUT.CMOT_FLOAT3)
    pins = []
    for pin in inputs:
        entry = unreal.CustomInput()
        entry.set_editor_property("input_name", pin)
        pins.append(entry)
    node.set_editor_property("inputs", pins)
    node.set_editor_property("code", code)
    for pin, (source, output) in inputs.items():
        if not EDIT.connect_material_expressions(source, output, node, pin):
            raise RuntimeError("[crowns] cannot connect %s in %s" % (pin, material.get_name()))
    return node


def crown(material, low, high):
    fit = lambda code: code.replace("LOW", "%.1f,%.1f,%.1f" % low).replace("HIGH", "%.1f,%.1f,%.1f" % high)
    new = lambda kind, x, y: EDIT.create_material_expression(material, kind, x, y)
    # (Another job may have put its node behind this one: look through all that feeds the colour.)
    line, seen = [EDIT.get_material_property_input_node(material, MP.MP_BASE_COLOR)], []
    while line:
        node = line.pop(0)
        if node.get_editor_property("desc") == NAME:
            return False
        seen.append(node)
        line += [one for one in EDIT.get_inputs_for_material_expression(material, node) if one is not None and one not in seen]
    place, luck = new(unreal.MaterialExpressionLocalPosition, -300, 1200), new(unreal.MaterialExpressionPerInstanceRandom, -300, 1500)
    body = {"P": (place, "")}
    for prop, deep, y in ((MP.MP_BASE_COLOR, .42, 0), (MP.MP_SUBSURFACE_COLOR, .16, 700)):
        source = EDIT.get_material_property_input_node(material, prop)
        if source is None:
            continue
        node = custom(material, NAME, fit(SHADE).replace("DEEP", "%.2f" % deep), {"C": (source, str(EDIT.get_material_property_input_node_output_name(material, prop))), **body, "R": (luck, "")}, 400, y)
        node.set_editor_property("desc", NAME)
        if not EDIT.connect_material_property(node, "", prop):
            raise RuntimeError("[crowns] cannot set a colour in " + material.get_name())
    # (The leaf's own normal in the tree's space, bent, and back to the world.)
    face = new(unreal.MaterialExpressionVertexNormalWS, -300, 1650)
    own = new(unreal.MaterialExpressionTransform, -100, 1650)
    own.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
    own.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_INSTANCE)
    EDIT.connect_material_expressions(face, "", own, "")
    bent = custom(material, "crown lean", fit(LEAN), {**body, "L": (own, "")}, 100, 1500)
    world = new(unreal.MaterialExpressionTransform, 400, 1500)
    world.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE)
    world.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    EDIT.connect_material_expressions(bent, "", world, "")
    material.set_editor_property("tangent_space_normal", False)
    if not EDIT.connect_material_property(world, "", MP.MP_NORMAL):
        raise RuntimeError("[crowns] cannot set the normal in " + material.get_name())
    return True


def run():
    changed = 0
    for kind in KINDS:
        path = "/Game/Planet/Trees/M_%s_leaves" % kind
        material = LIB.load_asset(path)
        if not isinstance(material, unreal.Material) or EDIT.get_material_property_input_node(material, MP.MP_NORMAL):
            unreal.log_warning("[crowns] %s left alone: not there, or it has normals of its own" % path)
            continue
        boxes = [m.get_bounding_box() for m in (LIB.load_asset("/Game/Planet/Trees/SM_%s_%s" % (kind, which)) for which in "ab") if m]
        if not boxes:
            raise RuntimeError("[crowns] no tree wears " + path)
        low = tuple(sum(getattr(b.min, axis) for b in boxes) / len(boxes) for axis in "xyz")
        high = tuple(sum(getattr(b.max, axis) for b in boxes) / len(boxes) for axis in "xyz")
        done = crown(material, low, high)
        if done:
            EDIT.recompile_material(material)
            if not LIB.save_asset(path, only_if_is_dirty=False):
                raise RuntimeError("[crowns] cannot save " + path)
            changed += 1
        unreal.log("[crowns] %s %s" % (kind, "lit as a body" if done else "as it was"))
    unreal.log("[crowns] %d materials changed" % changed)


run()
