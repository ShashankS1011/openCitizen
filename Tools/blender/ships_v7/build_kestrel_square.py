#!/usr/bin/env python3
"""Build the square Kestrel: the rooms, seats, gear and cockpits of the rebuilt one under the flat planes of kestrel_square_hull.py.

    python3 Tools/blender/ships_v7/build_kestrel_square.py [--output folder]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_kestrel_refit as yard      # noqa: E402
import kestrel_square_hull as hull      # noqa: E402
from kestrel_doors import hang      # noqa: E402

OUTPUT = yard.YARD/"kestrel_square"
# Two tones that change where the planes do, bone above and a deep petrol grey on the flanks, and one ochre.
PALETTE = {**yard.PALETTE, "Ash": ("8c897d", .57, .06), "Slate": ("38464b", .55, .12), "Graphite": ("262b2e", .55, .14), "Stone": ("b3afa2", .58, .05), "Ochre": ("a86c22", .55, .05), "Skid": ("6b716c", .66, .06),
           # The rooms and the seats: a middle grey and brown leather, dark only where it would shine into the glass.
           "Dark": ("3a4042", .78, .05), "Trim": ("596163", .62, .08), "Pad": ("54442f", .82, .0), "Dash": ("2b3032", .88, .0)}
ENDS = ((16.25, 14.52), (14.05, 14.50))      # the solid boxes of the noses, old end and new


def build(output=OUTPUT):
    made = yard.build(output, hull, "kestrel_square", PALETTE, live=True, moves=ENDS)
    for leg in sorted((output/"parts").glob("kestrel_v7_gear_*.glb")):
        hang(leg)
    return made


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    print(json.dumps(build(parser.parse_args().output)["meshes"], indent=1))
