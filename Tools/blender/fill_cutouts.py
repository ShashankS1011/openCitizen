"""Fills the empty background of cut-out leaf and grass textures with the colour of the nearest leaf.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/fill_cutouts.py -- \
        colour.jpg mask.jpg out.png [colour.jpg mask.jpg out.png ...]

Scans of foliage are leaves on black. Seen from a distance the graphics card averages each leaf
with the black around it, so plants darken and turn brown the further away they are. With the
background filled in, the average stays leaf-coloured. The mask is untouched: it still decides
what is drawn.

Prints one line per texture, "FILLED {json}", with the file written and the average leaf colour.
"""

import json
import os
import sys

import bpy
import numpy as np

SOLID = 0.6    # mask value above which a pixel is trusted to be pure leaf colour
ROUNDS = 64    # how far, in pixels, colour is spread outward before the rest gets the average


def pixels(path):
    image = bpy.data.images.load(path)
    width, height = image.size
    data = np.array(image.pixels[:], dtype=np.float32).reshape(height, width, 4)
    bpy.data.images.remove(image)
    return data


def fill(colour_path, mask_path, out_path):
    colour = pixels(colour_path)[:, :, :3]
    mask = pixels(mask_path)[:, :, 0]
    if mask.shape != colour.shape[:2]:
        raise SystemExit(f"{mask_path} and {colour_path} differ in size")
    known = (mask > SOLID).astype(np.float32)
    if known.sum() == 0:
        raise SystemExit(f"{mask_path} has no solid pixels")
    filled = colour * known[:, :, None]
    average = filled.reshape(-1, 3).sum(0) / known.sum()
    # The same average in linear light, for the game to balance one scan's brightness against another's.
    linear = np.where(colour <= 0.04045, colour / 12.92, ((colour + 0.055) / 1.055) ** 2.4) * known[:, :, None]
    mean_linear = linear.reshape(-1, 3).sum(0) / known.sum()
    shifts = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy, dx) != (0, 0)]
    for _ in range(ROUNDS):
        total = np.zeros_like(filled)
        count = np.zeros_like(known)
        for dy, dx in shifts:
            total += np.roll(filled, (dy, dx), axis=(0, 1))
            count += np.roll(known, (dy, dx), axis=(0, 1))
        grow = (known == 0) & (count > 0)
        if not grow.any():
            break
        filled[grow] = total[grow] / count[grow][:, None]
        known[grow] = 1.0
    filled[known == 0] = average

    height, width = mask.shape
    out = bpy.data.images.new("filled", width, height, alpha=False)
    rgba = np.ones((height, width, 4), dtype=np.float32)
    rgba[:, :, :3] = filled
    out.pixels.foreach_set(rgba.reshape(-1))
    out.filepath_raw = out_path
    out.file_format = "PNG"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    out.save()
    bpy.data.images.remove(out)
    print("FILLED " + json.dumps({"file": out_path, "mean_linear": [round(float(c), 5) for c in mean_linear]}))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    if not args or len(args) % 3:
        raise SystemExit("expected colour, mask and output paths in threes")
    for index in range(0, len(args), 3):
        fill(*args[index:index + 3])


main()
