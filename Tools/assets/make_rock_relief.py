"""The height of the rock scan the open country's ground is painted with, as a small table for the carved walls (PlanetCliff.cpp).
Writes Source/PlanetCore/Private/Core/PlanetRockRelief.inl from T_Rock_A.png. Run again when that scan changes."""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT, SIDE = Path(__file__).resolve().parents[2], 64
OUT = ROOT / "Source/PlanetCore/Private/Core/PlanetRockRelief.inl"

high = np.asarray(Image.open(ROOT / "SourceAssets/generated/ground_foundation/T_Rock_A.png").getchannel("A"), float)
part = high.shape[0] // SIDE
small = np.round(high.reshape(SIDE, part, SIDE, part).mean((1, 3))).astype(int)
rows = "\n".join("    " + ",".join(map(str, row)) + "," for row in small)
OUT.write_text("// The height of the rock scan the open country's ground is painted with (T_Rock_A, 4 m across), 64 points a side, rows from the top.\n"
               "// Made by Tools/assets/make_rock_relief.py. The carved wall is raised by it, so that a painted crack is one (PlanetCliff.cpp).\n"
               f"constexpr unsigned char kRockRelief[{SIDE} * {SIDE}] = {{\n{rows}\n}};\n")
