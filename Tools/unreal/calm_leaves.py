"""Import job `leaves`: takes the shrill green out of the older trees until the new ones stand.

Their leaves were pulled toward one bright green when they were imported, and the light through them doubled it. A small node
before the base colour and before the light that comes through draws both toward the olive of real foliage and darkens them.
The low plants of the same import (a mint-green weed stood in every meadow) get the same, but only where the picture is green, so that
blossoms and dry stalks keep their colour. Changes only leaves in /Game/Planet/Trees and the plants named below; running it twice changes
nothing more."""
import unreal

EDIT, LIB = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
MP = unreal.MaterialProperty
NAME = "calm leaf 1"
# Real leaves reflect 1.2 to 1.5 times as much green as red; what comes through is yellower, not greener.
CODE = """float light = dot(C,float3(.2126,.7152,.0722));
float3 olive = float3(.92,1.09,.36)*light;
return lerp(C,olive,%.2f)*%.2f;"""
GREEN = """float light = dot(C,float3(.2126,.7152,.0722));
float3 olive = float3(.86,1.10,.34)*light;
float green = smoothstep(.02,.16,(C.g-max(C.r,C.b))/max(C.g,.001));
return lerp(C,lerp(C,olive,%.2f)*%.2f,green);"""
LOW = ("M_weed_plant_02", "M_periwinkle_plant", "M_shrub_02", "M_shrub_03", "M_fern_02", "M_searsia_lucida", "M_wild_rooibos_bush")


def is_calm(node):
    return isinstance(node, unreal.MaterialExpressionCustom) and node.get_editor_property("description") == NAME


def before(material, node):
    """The nodes that feed this one, near ones first."""
    seen, line = [], [node]
    while line:
        for one in EDIT.get_inputs_for_material_expression(material, line.pop(0)) or []:
            if one is not None and one not in seen:
                seen.append(one)
                line.append(one)
    return seen


def calm(material, prop, share, gain, y, code=CODE):
    """True if it changed something. The crowns' node (round_crowns.py) may stand after the calmed colour: then nothing is to do, and where
    an earlier run calmed it a second time behind the crowns, that second time is taken out again."""
    node = EDIT.get_material_property_input_node(material, prop)
    if node is None:
        return False
    if any(is_calm(one) for one in before(material, node)):
        if not is_calm(node):
            return False
        inner = [one for one in EDIT.get_inputs_for_material_expression(material, node) if one is not None]
        if len(inner) != 1 or not EDIT.connect_material_property(inner[0], "", prop):
            raise RuntimeError("[leaves] cannot take the second calming out of " + material.get_name())
        EDIT.delete_material_expression(material, node)
        unreal.log("[leaves] %s: calmed twice, one taken out" % material.get_name())
        return True
    if is_calm(node):
        return False
    pin = str(EDIT.get_material_property_input_node_output_name(material, prop))
    new = EDIT.create_material_expression(material, unreal.MaterialExpressionCustom, 150, y)
    new.set_editor_property("description", NAME)
    new.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    entry = unreal.CustomInput()
    entry.set_editor_property("input_name", "C")
    new.set_editor_property("inputs", [entry])
    new.set_editor_property("code", code % (share, gain))
    if not EDIT.connect_material_expressions(node, pin, new, "C") or not EDIT.connect_material_property(new, "", prop):
        raise RuntimeError("[leaves] cannot connect in " + material.get_name())
    return True


def matte(material):
    """The crowns of round_crowns.py have normals that lean outward, so along a crown's whole rim they stand edge-on to the eye, where a surface
    mirrors the sky most: the tree tops turned white. A crown of single leaves has no such rim, so its gloss goes. True if it changed something."""
    colour, gloss = (EDIT.get_material_property_input_node(material, p) for p in (MP.MP_BASE_COLOR, MP.MP_SPECULAR))
    if colour is None or not any(n.get_editor_property("desc") == "crown light 1" for n in [colour] + before(material, colour)):
        return False
    if gloss is not None and gloss.get_editor_property("desc") == "crown gloss 1":
        return False
    new = EDIT.create_material_expression(material, unreal.MaterialExpressionConstant, 400, 350)
    new.set_editor_property("r", .05)
    new.set_editor_property("desc", "crown gloss 1")
    if not EDIT.connect_material_property(new, "", MP.MP_SPECULAR):
        raise RuntimeError("[leaves] cannot set the gloss in " + material.get_name())
    unreal.log("[leaves] %s: gloss of the crown taken out" % material.get_name())
    return True


def run():
    changed = 0
    for path in LIB.list_assets("/Game/Planet/Trees", recursive=True, include_folder=False):
        asset = LIB.load_asset(path)
        if not isinstance(asset, unreal.Material) or not asset.get_editor_property("two_sided"):
            continue
        done = calm(asset, MP.MP_BASE_COLOR, .75, .80, 0)
        if EDIT.get_material_property_input_node(asset, MP.MP_SUBSURFACE_COLOR):
            done = calm(asset, MP.MP_SUBSURFACE_COLOR, .60, .60, 700) or done
        done = matte(asset) or done
        if done:
            EDIT.recompile_material(asset)
            if not LIB.save_asset(path, only_if_is_dirty=False):
                raise RuntimeError("[leaves] cannot save " + path)
            changed += 1
        unreal.log("[leaves] %s %s" % (asset.get_name(), "calmed" if done else "as it was"))
    for name in LOW:
        path = "/Game/Planet/Cover/" + name
        asset = LIB.load_asset(path) if LIB.does_asset_exist(path) else None
        if not isinstance(asset, unreal.Material):
            unreal.log_warning("[leaves] no material " + path)
            continue
        done = calm(asset, MP.MP_BASE_COLOR, .85, .72, 0, GREEN)
        if EDIT.get_material_property_input_node(asset, MP.MP_SUBSURFACE_COLOR):
            done = calm(asset, MP.MP_SUBSURFACE_COLOR, .70, .60, 700, GREEN) or done
        if done:
            EDIT.recompile_material(asset)
            if not LIB.save_asset(path, only_if_is_dirty=False):
                raise RuntimeError("[leaves] cannot save " + path)
            changed += 1
        unreal.log("[leaves] %s %s" % (name, "calmed" if done else "as it was"))
    # Which leaves the woods really wear, for the next look.
    for path in LIB.list_assets("/Game/Planet/Trees", recursive=True, include_folder=False):
        mesh = LIB.load_asset(path)
        if isinstance(mesh, unreal.StaticMesh):
            unreal.log("[leaves] tree %s: %s" % (mesh.get_name(), ", ".join(s.material_interface.get_name() for s in mesh.static_materials if s.material_interface)))
    unreal.log("[leaves] %d materials changed" % changed)
    if not changed:
        unreal.log_warning("[leaves] nothing changed")


# (It shares its turn with other people's jobs: a leaf that will not be calmed must not stop their build.)
try:
    run()
except Exception as problem:
    unreal.log_warning("[leaves] FAILED: %r" % problem)
