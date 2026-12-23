"""Import the rebuilt Halcyon (Tools/blender/ships_v7/build_halcyon_refit.py) beside the first one.

The steps are those of the Shrike (import_shrike_refit.py); here are only her names, sizes and repaints.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import import_shrike_refit as yard

# Rooms, legs and ramp in the yard's paints. First match counts.
YARD_PAINT = {**yard.REPAINT, "accent_amber": "Ember", "greeble_trim": "Carbon", "brass": "Gun", "copper_coil": "Gun", "pipe_power": "Gun", "accent_crimson": "Ember"}


def take():
    yard.SHIP, yard.PREFIX, yard.INSTANCE, yard.STAMP = "halcyon", "TYH_", "MI_Hal_", "halcyon-refit-v1"
    yard.SOURCE = yard.v7.SHIPS_V7_SRC_ROOT/"halcyon_refit"
    yard.PARTS = yard.v7.SHIPS_V7_SRC_ROOT/"halcyon_v7/parts"
    yard.FOLDER = "/Game/Art/Ships/V7/Halcyon/Refit"
    yard.OLD_SOLID, yard.SOLID = "/Game/Art/Ships/V7/Halcyon/SM_halcyon_v7_c", yard.FOLDER+"/SM_halcyon_refit_c"
    yard.MESHES = {"glass": "halcyon_refit_glass.glb", "hull_static": "halcyon_refit.glb"}
    yard.OLD_PARTS = ("gear_fwd_port", "gear_fwd_stbd", "gear_aft_port_1", "gear_aft_port_2", "gear_aft_stbd_1", "gear_aft_stbd_2", "ramp_piston_port", "ramp_piston_stbd", "stern_ramp")
    yard.BOX = ((-26.6, -11.5, -1.9), (-26.2, -11.1, -1.5)), ((25.0, 11.1, 7.9), (25.4, 11.5, 8.4))
    yard.SOLID_BOW = (2500., 2520.)
    yard.REPAINT = YARD_PAINT
    yard.LIGHTS = {**yard.LIGHTS, "Line": ((.75, .36, .12), 2.)}


if __name__ == "__main__":
    take()
    yard.main()
