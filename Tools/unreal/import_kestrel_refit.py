"""Import the rebuilt Kestrel (Tools/blender/ships_v7/build_kestrel_refit.py) beside the first one.

The steps are those of the Shrike (import_shrike_refit.py); here are only her names, sizes and repaints.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import import_shrike_refit as yard

# Cabin, gear and seats in the yard's paints; the walls of the cabin keep theirs. First match counts.
SISTER_PAINT = {"stealth_carbon": "Slate", "obsidian": "Graphite", "armor_light": "Trim", "stripe_blue": "Slate", "greeble_trim": "Carbon", "armor_dark": "Graphite", "armor_slate": "Slate", "recess_iron": "Seal",
                "truss_steel": "Carbon", "titanium_heatblued": "Scorched", "titanium_bare": "Steel", "titanium_machined": "Steel", "chrome": "Steel", "gold_busbar": "Gun", "copper_coil": "Gun", "pipe_power": "Gun",
                "pipe_coolant": "Carbon", "hazard_gold": "Carbon", "accent_crimson": "Wine", "alcantara": "Pad", "floor_grate": "Dark", "floor_titanium": "Dark", "hose_rubber": "Seal", "decal_stencil": "Carbon"}


def take():
    yard.SHIP, yard.PREFIX, yard.INSTANCE, yard.STAMP = "kestrel", "TYK_", "MI_Kes_", "kestrel-refit-v1"
    yard.SOURCE = yard.v7.SHIPS_V7_SRC_ROOT/"kestrel_refit"
    yard.PARTS = yard.v7.SHIPS_V7_SRC_ROOT/"kestrel_v7/parts"
    yard.FOLDER = "/Game/Art/Ships/V7/Kestrel/Refit"
    yard.OLD_SOLID, yard.SOLID = "/Game/Art/Ships/V7/Kestrel/SM_kestrel_v7_c", yard.FOLDER+"/SM_kestrel_refit_c"
    yard.MESHES = {"glass": "kestrel_refit_glass.glb", "hull_static": "kestrel_refit.glb"}
    yard.OLD_PARTS = ("gear_nose_port", "gear_main_port", "gear_main_stbd", "gear_fore_stbd", "boarding_ladder")
    yard.BOX = ((-15.4, -18.3, -.9), (-15.1, -17.9, -.4)), ((15.85, 10.6, 5.5), (16.1, 11., 5.8))
    yard.SOLID_BOW = (1400., 1520.)
    yard.REPAINT = SISTER_PAINT


if __name__ == "__main__":
    take()
    yard.main()
