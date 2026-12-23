"""Import job `leaves`: takes the shrill green out of the older trees until the new ones stand.

Their leaves were pulled toward one bright green when they were imported, and the light through them doubled it. A small node
before the base colour and before the light that comes through draws both toward the olive of real foliage and darkens them.
Changes only the materials of /Game/Planet/Trees that are leaves; running it twice changes nothing more."""
import unreal

EDIT, LIB = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
MP = unreal.MaterialProperty
NAME = "calm leaf 1"
# Real leaves reflect 1.2 to 1.5 times as much green as red; what comes through is yellower, not greener.
CODE = """float light = dot(C,float3(.2126,.7152,.0722));
float3 olive = float3(.92,1.09,.36)*light;
return lerp(C,olive,%.2f)*%.2f;"""


def calm(material, prop, share, gain, y):
    node = EDIT.get_material_property_input_node(material, prop)
    if node is None:
        return False
    if isinstance(node, unreal.MaterialExpressionCustom) and node.get_editor_property("description") == NAME:
        return False
    pin = str(EDIT.get_material_property_input_node_output_name(material, prop))
    new = EDIT.create_material_expression(material, unreal.MaterialExpressionCustom, 150, y)
    new.set_editor_property("description", NAME)
    new.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    entry = unreal.CustomInput()
    entry.set_editor_property("input_name", "C")
    new.set_editor_property("inputs", [entry])
    new.set_editor_property("code", CODE % (share, gain))
    if not EDIT.connect_material_expressions(node, pin, new, "C") or not EDIT.connect_material_property(new, "", prop):
        raise RuntimeError("[leaves] cannot connect in " + material.get_name())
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
        if done:
            EDIT.recompile_material(asset)
            if not LIB.save_asset(path, only_if_is_dirty=False):
                raise RuntimeError("[leaves] cannot save " + path)
            changed += 1
        unreal.log("[leaves] %s %s" % (asset.get_name(), "calmed" if done else "as it was"))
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
