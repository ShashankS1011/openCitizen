"""Gives the blades of grass the dry colour written in build_groundcover.py, in the material that is there already.
Nothing else of it is touched; run it again after any change of LEAF_CODE there."""
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_groundcover import LEAF_CODE, ROOT

PATH = ROOT + "/M_Groundcover"
EDIT, ASSETS = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
material = ASSETS.load_asset(PATH)
if not material:
    raise RuntimeError("There is no " + PATH)
squeeze = lambda code: "".join(code.split())
START, ENDS = squeeze("float h = saturate(Life.x);"), "returnleaf;"
found = [node for node in unreal.ObjectIterator(unreal.MaterialExpressionCustom)
         if node.get_outer() == material and squeeze(node.get_editor_property("code")).startswith(START)
         and squeeze(node.get_editor_property("code")).endswith(ENDS)]
if len(found) != 1:
    raise RuntimeError(f"Expected one leaf expression in {PATH}, found {len(found)}")
if squeeze(found[0].get_editor_property("code")) == squeeze(LEAF_CODE):
    unreal.log("[Grass] the colour is up to date")
else:
    found[0].set_editor_property("code", LEAF_CODE)
    EDIT.recompile_material(material)
    if not ASSETS.save_loaded_asset(material, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + PATH)
    unreal.log("[Grass] dry colour renewed")
