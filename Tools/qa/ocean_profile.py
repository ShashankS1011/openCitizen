"""Measure the thin curved cloud-composite seam in the #145 ocean survey.

This camera is stationary at 110 m, 78 degrees horizontal FOV. Use each
run's unscaled 1920x1080 capture, before any comparison layout or overlay.
Tests the water image beneath the horizon, leaving weather and sky alone.
"""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image


def metrics(rgb):
    if rgb.shape != (1080, 1920, 3):
        raise ValueError("Use a 1920x1080 view from marine stage 145")
    # A line at fixed angular depression curves lower toward either
    # edge of a rectilinear lens. Rectify that curvature before taking a
    # median over columns. Moving rain streaks and sun glitter drop out.
    x = np.arange(56, 1864)
    luma = rgb[615:755].astype(np.float32) @ np.array([.213, .715, .072], np.float32)
    focal = 960/np.tan(np.deg2rad(39))
    angles = np.arange(43., 99., .5)
    ray = np.sqrt(1 + ((x-960)/focal)**2)
    y = np.rint(592 + ray[None, :]*angles[:, None]).astype(int)-615
    span = luma[y,x]
    contrast = span - .5*(luma[y-9,x] + luma[y+9,x])
    row = np.argmax(np.median(contrast,axis=1))
    return dict(centre_y=592.+angles[row], median_contrast=float(np.median(contrast[row])),
                bright_percent=100*float(np.mean(contrast[row]>36.)))


def inspect(path):
    with Image.open(path) as image:
        return metrics(np.asarray(image.convert("RGB")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shots", type=Path, nargs="+")
    parser.add_argument("--check", action="store_true", help="Exit nonzero for a coherent bright arc")
    args = parser.parse_args()
    ok = True
    for f in args.shots:
        values = inspect(f)
        print(str(f), {k:round(v,2) for k,v in values.items()})
        ok &= values["median_contrast"] < 20. and values["bright_percent"] < 25.
    raise SystemExit(1 if args.check and not ok else 0)
