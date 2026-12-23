"""Import the second Wyvern (Tools/blender/ships_v7/build_wyvern2.py) beside the first one.

The steps are those of the Shrike (import_shrike_refit.py). The rooms keep the materials of the first refit; lamps the game
switches by name (drives, position lights) use its instances too. SpaceWyvernSecond.h finds the meshes by name.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import import_shrike_refit as yard
import import_wyvern_refit as first

SWITCHED = {"Drive": "MI_Wyv_Drive", "Port": "MI_Wyv_Port", "Stbd": "MI_Wyv_Stbd", "Lamp": "MI_Wyv_Lamp", "Lock": "MI_Wyv_Lock", "Amber": "MI_Wyv_Amber", "Cool": "MI_Wyv_Cool"}
FILES = {"glass": "glass.glb", "faceplate": "faceplate.glb", "brow": "brow.glb", "bridge": "bridge.glb", "eyebrow": "eyebrow.glb", "spoiler_port": "spoiler_port.glb", "spoiler_stbd": "spoiler_stbd.glb", "hull_static": "wyvern2.glb"}
_own_path, _own_prepare, _own_materials = yard.material_path, yard.prepare, yard._materials


def material_path(slot):
    if slot.lower().startswith("tyw_"):
        name = next((k for k in yard.PALETTE if k.lower() == slot[4:].lower()), None)
        return f"{first.FOLDER}/{SWITCHED[name]}" if name in SWITCHED else _own_path(slot)
    return first.material_path(slot)


def prepare():
    items = _own_prepare()
    for rec in items:
        rec["asset"] = f"{yard.FOLDER}/SM_wyvern2_{rec['suffix']}"
    return items


def materials(items):
    """The game finds a lamp by the name of its material: those must be the first ship's own, not copies under a new name."""
    made = _own_materials(items)
    for name in SWITCHED.values():
        path = f"{first.FOLDER}/{name}"
        if path in made:
            made[path] = yard._load(path)
    return made


def take():
    yard.SHIP, yard.PREFIX, yard.INSTANCE, yard.STAMP = "wyvern2", "TYW_", "MI_Wy2_", "wyvern-second-v1"
    yard.SOURCE = yard.v7.SHIPS_V7_SRC_ROOT/"wyvern_mk2"
    yard.FOLDER = "/Game/Art/Ships/V7/Wyvern/Second"
    yard.OLD_SOLID, yard.SOLID = "/Game/Art/Ships/V7/Wyvern/SM_wyvern_v7_c", yard.FOLDER+"/SM_wyvern2_c"
    yard.MESHES, yard.OLD_PARTS = FILES, ()
    yard.BOX = ((-9.8, -11.1, -.6), (-9.5, -10.9, -.3)), ((9.95, 10.9, 4.4), (10.15, 11.1, 4.6))
    yard.SOLID_BOW, yard.SOLID_STERN = (996., 1008.), 12.
    yard.material_path, yard.prepare, yard._materials = material_path, prepare, materials
    yard.OWN_GLASS = False


if __name__ == "__main__":
    take()
    yard.main()
    import wyvern2_canopy_material as coat
    coat.canopy()          # (checks that the first ship's code is still the one it changes)
    if "--dry-run" not in sys.argv:
        coat.build(yard.FOLDER)
