"""Import job `wildtint`: gives the wild plants that stand in /Game/Planet/Wild already the numbers of build_wild_plants.KINDS (tint, sway,
moss) without making a single mesh again. Seconds instead of a quarter of an hour; import_low_plants.py does the same for new ones."""
import re
from pathlib import Path

import unreal

lib, edit = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
# (Only the table is wanted: the module itself builds both masters when it is asked for a material.)
text = (Path(__file__).resolve().parent / "build_wild_plants.py").read_text()
KINDS = eval(re.search(r"^KINDS = (\{.*?^\})", text, re.S | re.M).group(1), {"dict": dict})
changed = 0
for path in lib.list_assets("/Game/Planet/Wild/Materials", recursive=False, include_folder=False):
    one = lib.load_asset(path)
    if not isinstance(one, unreal.MaterialInstanceConstant):
        continue
    old, moved = edit.get_material_instance_vector_parameter_value(one, "Tint"), False
    for key, value in next(v for k, v in KINDS.items() if k in one.get_name()).items():
        if key == "Tint":
            edit.set_material_instance_vector_parameter_value(one, key, unreal.LinearColor(*value))
        else:
            moved |= abs(edit.get_material_instance_scalar_parameter_value(one, key) - value) > 1e-4
            edit.set_material_instance_scalar_parameter_value(one, key, value)
    new = edit.get_material_instance_vector_parameter_value(one, "Tint")
    if not moved and max(abs(getattr(old, c) - getattr(new, c)) for c in "rgba") < 1e-4:
        continue
    edit.update_material_instance(one)
    if not lib.save_asset(path.split(".")[0], only_if_is_dirty=False):
        raise RuntimeError("[wildtint] cannot save " + path)
    changed += 1
    unreal.log("[wildtint] %s: tint %.2f %.2f %.2f %.2f -> %.2f %.2f %.2f %.2f" % ((one.get_name(),) + tuple(getattr(v, c) for v in (old, new) for c in "rgba")))
unreal.log("[wildtint] %d materials changed" % changed)
