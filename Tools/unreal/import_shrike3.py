"""Import the Shrike in fitted plates (Tools/blender/ships_v7/build_shrike3.py) beside the rebuilt one.

As for the armoured Kestrel (import_kestrel3.py): the outer paints ("TYA_...") get the material that reads the wear in the vertex
colours, everything else goes the way of the rebuilt ship. The folder is her own, the names are the same: SpaceShrike.h picks the folder.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import import_shrike_refit as yard
import ship_armour_material as armour

FOLDER = "/Game/Art/Ships/V7/Shrike/Third"
METALS = {"Steel", "Worn", "Gun", "Fastener", "Straw", "Blued", "Scorched"}


def take():
    yard.STAMP, yard.FOLDER, yard.SOLID = "shrike-third-v1", FOLDER, FOLDER+"/SM_shrike_refit_c"
    yard.SOURCE = yard.v7.SHIPS_V7_SRC_ROOT/"shrike_mk3"
    yard.BOX = ((-9., -7.8, -.7), (-8.7, -7.6, -.1)), ((5.9, 7.6, 1.9), (6.05, 7.8, 2.1))      # (her blunt bow ends 5 cm sooner)
    yard.LIGHTS = {**yard.LIGHTS, "Faint": ((1., .87, .70), 170.)}      # (the light lines inside: warm white, as in the Wyvern)
    usual, others = yard.material_path, yard._materials

    def material_path(slot):
        if not slot.lower().startswith("tya_"):
            return usual(slot)
        name = next((k for k in yard.PALETTE if k.lower() == slot[4:].lower()), None)
        if name is None:
            raise ValueError(f"Unknown paint {slot}")
        # (The lamps are those of the cockpit: the game switches them by one name.)
        return f"{FOLDER}/{yard.INSTANCE}{name}" if name in yard.LIGHTS else f"{FOLDER}/MI_Sh3_{name}"

    def materials(items):
        yard.unreal.EditorAssetLibrary.make_directory(FOLDER)
        parent = armour.build() or yard._load(f"{armour.FOLDER}/{armour.NAME}")
        for name in sorted({p.rsplit("/MI_Sh3_", 1)[1] for rec in items for p in rec["materials"].values() if "/MI_Sh3_" in p}):
            text, rough, metal = yard.PALETTE[name]
            yard.v7.sc_mats._create_mi(FOLDER, "MI_Sh3_"+name, parent, {"Rough": rough, "Metal": metal, "Polished": 1. if name in METALS else 0.}, {"Tint": (*yard._linear(text), 1.)}, {})
        return others(items)

    yard.material_path, yard._materials = material_path, materials


if __name__ == "__main__":
    take()
    yard.main()
