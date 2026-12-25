"""Repacks the pictures of Epic's European beech for our own plant materials (Tools/planet/wild_plant.hlsl): pack_beech.py <folder of PNGs> <out folder>.
Colour carries the cut-out of the leaves in its alpha; Packed is the normal's x and y and, on leaves, the light let through, on bark the depth of the cracks.
Theirs are 8192 wide, three to a surface: 4096 is what a leaf or a trunk shows at arm's length."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
FROM, TO = Path(sys.argv[1]), Path(sys.argv[2])
TO.mkdir(parents=True, exist_ok=True)
SETS = {"Twosided_Summer": ("Leaf", 4096, "B", True), "Decoration": ("Lichen", 2048, None, True), "Tileable": ("Bough", 2048, "R", False)}
SETS |= {f"Trunk_{k:02d}": (f"Trunk_{k:02d}", 4096, "R", False) for k in range(1, 7)}


def small(name, size):
    return np.asarray(Image.open(FROM / f"{name}.png").convert("RGB").resize((size, size), Image.LANCZOS))


for theirs, (ours, size, third, cut) in SETS.items():
    base = "T_EuropeanBeech" + ("" if theirs.startswith("Trunk") else "_") + theirs
    colour, mask, normal = (small(f"{base}_{k}", size) for k in ("Albedo", "Mask", "Normal"))
    n = normal.astype(np.float32) / 127.5 - 1.0
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-3)
    packed = np.empty_like(normal)
    packed[..., :2] = np.clip((n[..., :2] * 0.5 + 0.5) * 255 + 0.5, 0, 255)
    packed[..., 2] = 255 if third is None else mask[..., "RGB".index(third)]
    if cut:
        colour = np.dstack([colour, mask[..., 0]])
    Image.fromarray(colour).save(TO / f"T_Beech_{ours}_Colour.png")
    Image.fromarray(packed).save(TO / f"T_Beech_{ours}_Packed.png")
    print(ours, size, "cut out %.0f %%" % (100 * (mask[..., 0] > 127).mean()) if cut else "")
