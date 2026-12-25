"""Lashes a third shorter than those that come with the heads, which reached almost to the brow.

lash_masks.py <T_Eyelashes_L_SlightCurl_Coverage.png> <folder>: writes T_Lashes_Full (for women, two layers) and T_Lashes_Plain.
The mask shows six rows of cards, the roots in a line at the top of each. Every row shrinks towards its roots.
Both pictures are made from Epic's mask: they stay out of the repository like the heads themselves. import_close_faces.py brings them in.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOTS = (126, 391, 716, 1055, 1395, 1741, 2048)      # where the rows begin, in a map of 2048


def shorter(mask, share, aside=0):
    """The lashes at this share of their length, moved a few pixels sideways, a little thinner towards the tip."""
    out = np.zeros_like(mask)
    for top, end in zip(ROOTS, ROOTS[1:]):
        row = mask[top-6:end-8]
        rows = int(len(row)*share)
        at = np.arange(rows)/share
        low = np.minimum(at.astype(int), len(row)-2)
        part = (at-low)[:, None]
        new = row[low]*(1.-part)+row[low+1]*part
        new *= 1.-.35*(np.arange(rows)[:, None]/rows)**2
        out[top-6:top-6+rows] = np.roll(new, aside, axis=1)
    return out


def main(source, folder):
    mask = np.asarray(Image.open(source).convert("L")).astype(np.float32)
    if mask.shape != (2048, 2048):
        raise ValueError(f"Not the mask of 2048 this was measured on: {mask.shape}")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    full = np.maximum.reduce([shorter(mask, .66), shorter(mask, .58, 9), shorter(mask, .50, -7)])
    for name, made in (("Full", full), ("Plain", shorter(mask, .56))):
        Image.fromarray(np.clip(made, 0, 255).astype(np.uint8)).save(folder/f"T_Lashes_{name}.png")
        print(f"[lashes] {name}: {(made > 60).mean():.4f} covered, before {(mask > 60).mean():.4f}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
