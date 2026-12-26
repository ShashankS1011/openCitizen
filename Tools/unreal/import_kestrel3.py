"""Import the armoured Kestrel (Tools/blender/ships_v7/build_kestrel3.py) beside the square one.

Her outer paints ("TYA_...") get the material that reads the wear in the vertex colours (ship_armour_material.py), everything else
goes the way of the square Kestrel. The folder is her own, the names are the same: SpaceShrike.h picks the folder.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import import_kestrel_square as square
import import_shrike_refit as yard
import ship_armour_material as armour

FOLDER = "/Game/Art/Ships/V7/Kestrel/Third"
METALS = {"Steel", "Worn", "Gun", "Fastener", "Straw", "Blued", "Scorched"}


def take():
    square.take()
    yard.STAMP, yard.FOLDER, yard.SOLID = "kestrel-third-v1", FOLDER, FOLDER+"/SM_kestrel_refit_c"
    yard.SOURCE = yard.v7.SHIPS_V7_SRC_ROOT/"kestrel_mk3"
    yard.MESHES = {"glass": "kestrel_mk3_glass.glb", "hull_static": "kestrel_mk3.glb"}
    yard.SOLID_FILE = "kestrel_mk3_c.glb"
    yard.LIGHTS = {**yard.LIGHTS, "Faint": ((1., .87, .70), 170.)}      # (the light lines inside: warm white, as in the Wyvern)
    usual, others = yard.material_path, yard._materials

    def material_path(slot):
        if not slot.lower().startswith("tya_"):
            return usual(slot)
        name = next((k for k in yard.PALETTE if k.lower() == slot[4:].lower()), None)
        if name is None:
            raise ValueError(f"Unknown paint {slot}")
        # (The lamps are those of the cockpit: the game switches them by one name.)
        return f"{FOLDER}/{yard.INSTANCE}{name}" if name in yard.LIGHTS else f"{FOLDER}/MI_Ks3_{name}"

    def materials(items):
        yard.unreal.EditorAssetLibrary.make_directory(FOLDER)
        parent = armour.build() or yard._load(f"{armour.FOLDER}/{armour.NAME}")
        for name in sorted({p.rsplit("/MI_Ks3_", 1)[1] for rec in items for p in rec["materials"].values() if "/MI_Ks3_" in p}):
            text, rough, metal = yard.PALETTE[name]
            yard.v7.sc_mats._create_mi(FOLDER, "MI_Ks3_"+name, parent, {"Rough": rough, "Metal": metal, "Polished": 1. if name in METALS else 0.}, {"Tint": (*yard._linear(text), 1.)}, {})
        return others(items)

    yard.material_path, yard._materials = material_path, materials


if __name__ == "__main__":
    take()
    yard.main()
