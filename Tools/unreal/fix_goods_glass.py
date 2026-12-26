"""Shop goods of Port Meridian: the city's opaque glass in place of the clear ship glass, which Nanite cannot draw.

Only the material of that slot changes; shape and collision are not touched. The packages are
copied to GOODS_GLASS_KEEP (default ~/city_keep/goods_before) before the first change.
"""
import os
import shutil
from pathlib import Path

import unreal as ue

NAMES = ("SM_ub49_streetgoods_way_weather", "SM_ub49_streetgoods_way_bottles")
FOLDER = "/Game/Art/Modular/MeridianWorks"
WRONG, RIGHT = "MI_Glass_CanopyClear", "/Game/Materials/PBR/Instances/MI_PBR_ArchGlass_CurtainWall"

lib = ue.EditorAssetLibrary
content = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_content_dir()))
keep = Path(os.environ.get("GOODS_GLASS_KEEP", "~/city_keep/goods_before")).expanduser()
glass = lib.load_asset(RIGHT)
if not glass or glass.get_blend_mode() != ue.BlendMode.BLEND_OPAQUE:
    raise RuntimeError("No opaque glass at " + RIGHT)
found = 0
for name in NAMES:
    path = f"{FOLDER}/{name}"
    mesh = lib.load_asset(path) if lib.does_asset_exist(path) else None
    if not mesh:
        ue.log_warning("[goods-glass] missing " + path)
        continue
    found += 1
    slots = [i for i, s in enumerate(mesh.static_materials) if s.material_interface and s.material_interface.get_name() == WRONG]
    if not slots:
        ue.log(f"[goods-glass] current {name}")
        continue
    file = (content / path.replace("/Game/", "")).with_suffix(".uasset")
    keep.mkdir(parents=True, exist_ok=True)
    if not (keep / file.name).exists():
        shutil.copy2(file, keep / file.name)
    for i in slots:
        mesh.set_material(i, glass)
    if not lib.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + path)
    if any(s.material_interface.get_name() == WRONG for s in lib.load_asset(path).static_materials):
        raise RuntimeError("The old glass is still on " + name)
    ue.log(f"[goods-glass] {name}: {len(slots)} slot(s) changed")
if not found:
    raise RuntimeError("None of the goods is installed")
