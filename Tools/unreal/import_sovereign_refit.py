"""Import the rebuilt Sovereign (Tools/blender/ships_v7/build_sovereign_refit.py) beside the first one.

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
YARD_PAINT = {**yard.REPAINT, "pearl_titanium": "Ash", "battleship_grey": "Haze", "naval_slate": "Slate", "tactical_charcoal": "Graphite", "champagne_bronze": "Ember", "warning_ochre": "Carbon",
              "accent_crimson": "Ember", "int_charcoal_trim": "Trim", "int_slate_frame": "Dark", "int_pearl_panel": "Stone", "deck_titanium_plate": "Carbon", "table_composite": "Dash", "leather_navy": "Pad",
              "armor_light": "Ash", "decal_stencil": "Carbon", "greeble_trim": "Carbon", "brass": "Gun", "copper": "Gun", "pipe_power": "Gun", "pipe_coolant": "Carbon", "pipe_fuel": "Gun", "pipe_braid": "Gun", "blast_soot": "Seal"}
OLD_PARTS = ("gear_fore_port", "gear_fore_stbd", "gear_aft_port", "gear_aft_stbd", "gear_fore_port_door", "gear_fore_stbd_door", "gear_aft_port_door", "gear_aft_stbd_door", "ramp_piston_port", "ramp_piston_stbd", "ramp_salvage")


def take():
    yard.SHIP, yard.PREFIX, yard.INSTANCE, yard.STAMP = "sovereign", "TYS_", "MI_Sov_", "sovereign-refit-v1"
    yard.SOURCE = yard.v7.SHIPS_V7_SRC_ROOT/"sovereign_refit"
    yard.PARTS = yard.v7.SHIPS_V7_SRC_ROOT/"sovereign_v7/parts"
    yard.FOLDER = "/Game/Art/Ships/V7/Sovereign/Refit"
    yard.OLD_SOLID, yard.SOLID = "/Game/Art/Ships/V7/Sovereign/SM_sovereign_v7_c", yard.FOLDER+"/SM_sovereign_refit_c"
    yard.MESHES = {"glass": "sovereign_refit_glass.glb", "hull_static": "sovereign_refit.glb"}
    yard.OLD_PARTS = OLD_PARTS
    yard.BOX = ((-23.8, -14.2, -2.0), (-23.1, -13.4, -1.4)), ((23.1, 13.4, 8.7), (23.6, 14.2, 9.4))
    yard.SOLID_BOW = (2320., 2340.)
    yard.REPAINT = YARD_PAINT
    yard.LIGHTS = {**yard.LIGHTS, "Line": ((.78, .55, .28), 2.)}


if __name__ == "__main__":
    take()
    yard.main()
