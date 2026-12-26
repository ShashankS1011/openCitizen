"""Import job `wildmasters`: M_WildLeaf and M_WildBark anew from Tools/planet/wild_plant.hlsl, and then the table of kinds (tint_wild_plants.py).
No mesh is touched; every plant's own material keeps its pictures, since only the parent changes."""
from pathlib import Path
import runpy
import sys

import unreal

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_wild_plants as wild

lib, edit = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
kept = {}
for leafy, name in ((True, "M_WildLeaf"), (False, "M_WildBark")):
    old = lib.load_asset(f"{wild.HOME}/{name}")
    if not old:
        raise RuntimeError("[wildmasters] missing " + name)
    kept[leafy] = [edit.get_material_default_texture_parameter_value(old, pin) for pin in ("Colour", "Packed")]
    if not all(kept[leafy]):
        raise RuntimeError("[wildmasters] no pictures in " + name)
saved = 0
for leafy, pictures in kept.items():
    made = wild.master(leafy, *pictures)
    if not lib.save_asset(made.get_path_name().split(".")[0], only_if_is_dirty=False):
        raise RuntimeError("[wildmasters] cannot save " + made.get_name())
    if "TallHere" not in [str(n) for n in edit.get_scalar_parameter_names(made)]:
        raise RuntimeError("[wildmasters] the new master has no height of its own")
    saved += 1
runpy.run_path(str(HERE / "tint_wild_plants.py"))
unreal.log(f"[wildmasters] ok, {saved} assets saved")
