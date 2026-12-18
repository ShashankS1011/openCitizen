#!/usr/bin/env python3
r"""Compare matching face close-ups across gameplay captures without rewriting frames.

Select the two pupil centres (screen left then screen right) and nose on a
reference still. Compare with stills or clips in the same framing. Example

    python3 Tools/qa/portrait_metrics.py raw/preview/35_pilot_portrait.jpg \
        raw/clips/35.mp4 --left 946 492 --right 1073 492 --nose 1005 544

Requires numpy, scipy and Pillow. Video also requires imageio-ffmpeg.
Values are display luma on a 0–255 scale. The upper iris peak and its
contrast against local blur can flag disappearing reflections. Blinks,
eyewear, gaze and compression also change these values. Inspect the source
frames before drawing conclusions. Tracking corrects translation only.
"""
from __future__ import annotations

import argparse
from contextlib import closing, nullcontext
import csv
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage, signal


METRICS = ("iris_median", "upper_peak", "local_peak", "sclera_p90", "cheek_median")
SIDES = ("left", "right")


def frames(path):
    if path.suffix.lower() in {".mp4", ".mov", ".mkv", ".avi", ".webm"}:
        import imageio_ffmpeg
        stream = imageio_ffmpeg.read_frames(
            str(path), input_params=["-hwaccel", "none", "-threads", "1"],
            output_params=["-threads", "1"])
        with closing(stream):
            width, height = next(stream)["size"]
            for data in stream:
                yield np.frombuffer(data, np.uint8).reshape(height, width, 3)
    else:
        with Image.open(path) as photo:
            yield np.asarray(photo.convert("RGB"))


def luma(rgb):
    return rgb.astype(np.float32) @ np.array([.2126, .7152, .0722], np.float32)


def window_sums(values, height, width):
    integral = np.pad(values.cumsum(axis=0).cumsum(axis=1), ((1, 0), (1, 0)))
    return (integral[height:, width:] + integral[:-height, :-width]
            - integral[height:, :-width] - integral[:-height, width:])


class Tracker:
    def __init__(self, reference, left, right, nose, search=None):
        self.shape = reference.shape
        self.eyes = (left, right)
        self.x, self.y = nose
        self.scale = (right[0] - left[0]) / 127.
        if self.scale < 50 / 127.:
            raise ValueError("Select pupils in screen order with at least 50 pixels between them")
        self.search = round(25 * self.scale) if search is None else search
        if self.search < 0:
            raise ValueError("Search radius must be nonnegative")

        # Use the bridge, tip and sides of the nose. Keep the eyes and mouth
        # outside the template so the tracker is independent of lid movement.
        self.w, self.h = round(46 * self.scale), round(30 * self.scale)
        if not left[0] < self.x < right[0] or self.y - self.h <= max(left[1], right[1]) + 13*self.scale:
            raise ValueError("Choose a frontal close-up and place the nose anchor below the eyes")
        for x, y in (*self.eyes, nose):
            height, width = self.shape[:2]
            margin = self.search + round(55 * self.scale)
            if min(x, y, width-x, height-y) < margin:
                raise ValueError("Anchor too close to an edge for the search and sampling windows")
        template = self.nose_region(reference, 0)
        if template.std() < 1.:
            raise ValueError("Nose template needs more contrast")
        self.template = template - template.mean()
        self.norm = np.linalg.norm(self.template)

        self.rx, self.ry = round(26 * self.scale), round(13 * self.scale)
        rows, cols = np.mgrid[-self.ry:self.ry+1, -self.rx:self.rx+1] / self.scale
        self.iris = (cols/7.)**2 + (rows/5.)**2 <= 1.
        self.upper = self.iris & (rows <= 1.)
        self.sclera = (abs(cols) >= 14) & (abs(cols) <= 22) & (abs(rows) <= 5)

    def nose_region(self, rgb, pad):
        w, h = self.w + pad, self.h + pad
        return luma(rgb[self.y-h:self.y+h, self.x-w:self.x+w]).astype(np.float64)

    def match(self, rgb):
        if rgb.shape != self.shape:
            raise ValueError(f"Expected reference dimensions {self.shape}, got {rgb.shape}")
        patch = self.nose_region(rgb, self.search)
        h, w = self.template.shape
        # Normalized cross-correlation tolerates changes in exposure.
        variance = window_sums(patch*patch, h, w) - window_sums(patch, h, w)**2 / (h*w)
        dots = signal.correlate(patch, self.template, mode="valid")
        scores = dots / (self.norm * np.sqrt(np.maximum(variance, .001)))
        scores[variance < h*w] = 0.
        y, x = np.unravel_index(np.argmax(scores), scores.shape)
        # Remove floating-point noise at the boundary. Even a self-match can
        # fall just below 1 after the FFT and integral-image calculations.
        confidence = round(float(np.clip(scores[y, x], 0., 1.)), 10)
        return int(x-self.search), int(y-self.search), confidence

    def measure(self, rgb, dx, dy):
        values = []
        for x, y in self.eyes:
            x, y = x + dx, y + dy
            eye = luma(rgb[y-self.ry:y+self.ry+1, x-self.rx:x+self.rx+1])
            local = eye - ndimage.gaussian_filter(eye, 1.65*self.scale)
            half = round(16*self.scale)
            cheek = luma(rgb[y+round(27*self.scale):y+round(55*self.scale), x-half:x+half])
            values.extend((np.median(eye[self.iris]), np.max(eye[self.upper]),
                           np.max(local[self.upper]), np.percentile(eye[self.sclera], 90),
                           np.median(cheek)))
        return values


def compare(path, images, tracker, threshold, writer=None):
    accepted = []
    count = 0
    for frame in images:
        dx, dy, score = tracker.match(frame)
        valid = score >= threshold
        if valid:
            values = tracker.measure(frame, dx, dy)
            accepted.append(values)
        else:
            values = [""] * (2 * len(METRICS))
        if writer:
            writer.writerow((path, count, dx, dy, score, int(valid), *values))
        count += 1
    print(f"{path}   tracked {len(accepted)}/{count}")
    if not accepted:
        return False
    samples = np.asarray(accepted).reshape(-1, 2, len(METRICS))
    for j, side in enumerate(SIDES):
        for p in ([10, 50, 90] if len(samples) > 1 else [50]):
            summary = np.percentile(samples[:, j, :], p, axis=0)
            print(f"  {side:5} p{p}", " ".join(f"{v:12.1f}" for v in summary))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("reference", type=Path)
    parser.add_argument("captures", nargs="*", type=Path)
    for name in ("left", "right", "nose"):
        parser.add_argument("--" + name, type=int, nargs=2, required=True, metavar=("X", "Y"))
    parser.add_argument("--search", type=int, help="maximum translation in pixels along each axis")
    parser.add_argument("--threshold", type=float, default=.81, help="minimum normalized correlation")
    parser.add_argument("--csv", type=Path, help="new per-frame report, including rejected frames")
    args = parser.parse_args()
    if not 0. < args.threshold <= 1.:
        parser.error("threshold must be in (0, 1]")
    try:
        with Image.open(args.reference) as photo:
            reference = np.asarray(photo.convert("RGB"))
        tracker = Tracker(reference, args.left, args.right, args.nose, args.search)
        with args.csv.open("x", newline="") if args.csv else nullcontext() as report:
            writer = csv.writer(report) if report else None
            if writer:
                writer.writerow(("source", "frame", "dx", "dy", "correlation", "accepted",
                                 *(s + "_" + m for s in SIDES for m in METRICS)))
            print(" " * 11, " ".join(f"{m:>12}" for m in METRICS))
            ok = compare(args.reference, [reference], tracker, args.threshold, writer)
            for path in args.captures:
                if not compare(path, frames(path), tracker, args.threshold, writer):
                    ok = False
            return 0 if ok else 1
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
