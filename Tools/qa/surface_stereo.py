"""Measure apparent ground relief from AutoQA's rectified #366 and #367 pair.

Run on the same-resolution raw frames, or their full-frame JPEG previews.
This measures repeatable image motion, including any shader parallax. It
cannot establish collision height, nor distinguish mesh from shader relief.

    python3 Tools/qa/surface_stereo.py Saved/Review/surfaces04_18d
    python3 Tools/qa/surface_stereo.py OLD_REVIEW NEW_REVIEW

Requires Python with NumPy, SciPy and Pillow. See surface_stereo.md for
capture settings, accuracy limits and interpretation.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.signal import correlate


# These values are part of SpaceSurfaceDetail.h's matched pair.
BASELINE_M = .12
HORIZONTAL_FOV = 65.


def load_pair(directory):
    # A review may contain a partial set of raw images. Never mix a raw
    # frame with a compressed preview or a file from a different pass.
    for ext in ("png", "jpg"):
        for relative in ("raw", "", "raw/preview", "preview"):
            files = [directory / relative / f"{i}_kharis_erg_{eye}.{ext}"
                     for i, eye in ((366, "left"), (367, "right"))]
            if all(frame.is_file() for frame in files):
                frames = []
                for frame in files:
                    with Image.open(frame) as image:
                        frames.append(np.asarray(image.convert("L"), dtype=np.float32))
                return frames
    raise FileNotFoundError(f"Cannot locate both full-frame erg views in {directory}")


def correspondence(left, right, x, y, radius, search):
    """Find one rectified match with a distinct peak and subpixel refinement."""
    kernel = left[y-2:y+3, x-radius:x+radius+1]
    sigma = float(kernel.std())
    if sigma < .6:
        return None
    kernel = (kernel - kernel.mean()) / sigma
    strip = right[y-2:y+3, x-radius-search:x+radius+1]

    def means(values):
        integral = np.pad(values.sum(axis=0).cumsum(dtype=np.float64), (1, 0))
        n = 2 * radius + 1
        return (integral[n:] - integral[:-n]) / kernel.size

    sd = np.sqrt(np.maximum(.01, means(strip*strip) - means(strip)**2))
    scores = correlate(strip, kernel, mode="valid", method="direct")[0] / (sd * kernel.size)
    i = int(scores.argmax())
    if i in (0, scores.size-1) or scores[i] < .78:
        return None
    # Reject repeated patterns sharing the same epipolar line.
    competitors = scores.copy()
    margin = max(5, radius//3)
    competitors[max(0, i-margin):i+margin+1] = -1.
    if scores[i]-competitors.max() < .09:
        return None
    denom = 2*scores[i]-scores[i-1]-scores[i+1]
    if denom <= 1.e-5:
        return None
    peak = .5*(scores[i+1]-scores[i-1])/denom
    return search-i-peak, float(scores[i])


def matches(left, right):
    if left.ndim != 2 or left.shape != right.shape:
        raise ValueError("Both rectified inputs must have identical grayscale dimensions")
    h, w = left.shape
    if w < 640 or abs(w/h-16./9.) > .01:
        raise ValueError("Expected uncropped 16:9 views at least 640 pixels wide")
    scale = w/1920.
    # Bias-insensitive high pass. Survey just the foreground. Late-scattered
    # horizon rocks are unreliable correspondences outside this region.
    def bandpass(frame):
        return gaussian_filter(frame, max(.65, .85*scale)) - gaussian_filter(frame, 7.*scale)

    left, right = bandpass(left), bandpass(right)
    search = int(560*scale)
    radius = max(12, round(28*scale))
    found = []
    for y in np.linspace(.335*h, .973*h, 36).astype(int):
        for x in np.linspace(search + radius + 3, w - radius - 4, 52).astype(int):
            result = correspondence(left, right, x, y, radius, search)
            if result:
                found.append([x-w*.5, y-h*.5, *result])
    if len(found) < 200:
        raise ValueError(f"Only {len(found)} of 1872 patches matched. Check lighting, size and camera poses.")
    return np.array(found)


def measure(points, width):
    """Fit disparity as a plane and convert orthogonal residuals to millimetres."""
    f = width / (2.*math.tan(math.radians(HORIZONTAL_FOV*.5)))
    pixels = np.column_stack((points[:, :2], np.ones(len(points))))
    disparity = points[:, 2]
    ok = np.ones(len(points), dtype=bool)
    for tolerance in (56, 38, 26, 16, 12):
        plane, _, rank, _ = np.linalg.lstsq(pixels[ok], disparity[ok], rcond=None)
        error = disparity - pixels@plane
        ok = np.abs(error) < tolerance*width/1920.
        if rank < 3 or ok.sum() < .55*len(points):
            raise ValueError("A stable ground plane could not be recovered")
    # If d = a*x + b*y + c then (a*f,b*f,c) dot (X,Y,Z) = f*B.
    h_m = float(f*BASELINE_M / np.linalg.norm(plane*[f, f, 1.]))
    if not .18 < h_m < .34:
        raise ValueError(f"Reconstructed eye height {h_m:.3f} m disagrees with the Kharis pair")
    z_m = f*BASELINE_M/disparity
    relief_mm = 1000.*h_m*error/disparity
    # Keep genuine nearby ridges and hollows outside the fit's robust
    # inliers, rejecting gross mismatches over 40 mm.
    usable = np.abs(relief_mm) < 40.
    out = {"width": width, "matched": len(points), "fit_inliers": int(ok.sum()),
           "eye_m": h_m, "median_correlation": float(np.median(points[ok, 3])),
           "median_abs_disparity_error_px": float(np.median(np.abs(error[ok]))), "bands": []}
    for a, b in ((.40, .65), (.65, 1.), (1., 1.5), (1.5, 2.5)):
        keep = usable & (z_m >= a) & (z_m < b)
        band = {"range_m": [a, b], "samples": int(keep.sum())}
        if keep.sum() >= 20:
            p = np.percentile(relief_mm[keep], [10, 50, 90])
            band.update(p10_p50_p90_mm=p.tolist(), span_mm=float(p[2]-p[0]))
        out["bands"].append(band)
    return out


def inspect(directory):
    left, right = load_pair(directory)
    result = measure(matches(left, right), left.shape[1])
    result["review"] = str(directory)
    return result


def compare(before, after):
    if before["width"] != after["width"]:
        raise ValueError("Compare captures at identical resolution")
    difference = []
    for a, b in zip(before["bands"], after["bands"]):
        if "span_mm" in a and "span_mm" in b:
            difference.append({"range_m": a["range_m"], "span_change_mm": b["span_mm"]-a["span_mm"]})
    return {"before": before, "after": after, "changes": difference}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="review containing raw or raw/preview")
    parser.add_argument("candidate", type=Path, nargs="?", help="second review for a paired comparison")
    args = parser.parse_args()
    try:
        report = inspect(args.directory)
        if args.candidate:
            report = compare(report, inspect(args.candidate))
        print(json.dumps(report, indent=2))
    except (ValueError, OSError) as error:
        parser.error(str(error))

