"""Import the rebuilt Nightjar (Tools/blender/ships_v7/build_nightjar_refit.py) beside the first one.

The steps are those of the Shrike (import_shrike_refit.py); here are only her names, sizes and repaints.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import import_shrike_refit as yard
from import_kestrel_refit import SISTER_PAINT

yard.SHIP, yard.PREFIX, yard.INSTANCE, yard.STAMP = "nightjar", "TYN_", "MI_Njr_", "nightjar-refit-v1"
yard.SOURCE = yard.v7.SHIPS_V7_SRC_ROOT/"nightjar_refit"
yard.PARTS = yard.v7.SHIPS_V7_SRC_ROOT/"nightjar_v7/parts"
yard.FOLDER = "/Game/Art/Ships/V7/Nightjar/Refit"
yard.OLD_SOLID, yard.SOLID = "/Game/Art/Ships/V7/Nightjar/SM_nightjar_v7_c", yard.FOLDER+"/SM_nightjar_refit_c"
yard.MESHES = {"glass": "nightjar_refit_glass.glb", "hull_static": "nightjar_refit.glb"}
yard.OLD_PARTS = ("gear_nose_center", "gear_main_port", "gear_main_stbd", "gear_aft_port", "gear_aft_stbd", "ramp_piston_port", "ramp_piston_stbd", "ventral_drop_ramp")
yard.BOX = ((-17.3, -14.2, -.9), (-16.9, -13.8, -.5)), ((15.6, 13.8, 6.0), (16.1, 14.2, 6.4))
yard.SOLID_BOW = (1440., 1480.)
yard.REPAINT = SISTER_PAINT

if __name__ == "__main__":
    yard.main()
