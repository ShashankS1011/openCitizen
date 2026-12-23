"""Import the square Kestrel (Tools/blender/ships_v7/build_kestrel_square.py) where the game looks for a rebuilt one.

The steps are those of the Shrike (import_shrike_refit.py) and the repaints those of the rounded Kestrel, which was never imported.
Run kestrel_square_report.py --fly together with this: the report gives the game her new size and nozzles.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import import_kestrel_refit as rounded
import import_shrike_refit as yard


def take():
    rounded.take()
    yard.STAMP = "kestrel-square-v1"
    yard.SOURCE = yard.v7.SHIPS_V7_SRC_ROOT/"kestrel_square"
    yard.MESHES = {"glass": "kestrel_square_glass.glb", "hull_static": "kestrel_square.glb"}
    yard.SOLID_FILE = "kestrel_square_c.glb"
    # The pale edges take the knocks, the doors of the legs what the wheels throw up.
    yard.WEAR = {"Stone": .55, "Skid": .70}
    yard.SOLID_BOW = (1525., 1545.)


if __name__ == "__main__":
    take()
    yard.main()
