#!/usr/bin/env python3
"""Measure distance and support timing on imported, root-locked MetaHuman clips.

First run Tools/unreal/export_stride_curves.py in the editor. The generated
table records distances and timing offsets only, without any joint transforms.
The actor's +X forward, +Y right correspond to +Y and -X on the body rig.
"""
import argparse
import cmath
import json
import math
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parents[2]


def measure(clip):
    rows = clip["track"][:-1]  # skip repeated loop endpoint
    n = len(rows)
    if len(rows) < 24 or clip["duration"] <= 0.:
        raise ValueError("A repeating gait requires at least 24 samples and a positive duration")
    left, right = [3 * clip["bones"].index(key) for key in ("ball_l", "ball_r")]
    velocity = []
    gap = []
    for i, row in enumerate(rows):
        a, b = rows[i-1], rows[(i+1) % n]
        for toe in (left, right):
            # One frame on either side reduces quantisation noise. Use only
            # low samples on each clip, regardless of root height or shoe.
            velocity.append((row[toe+2], a[toe+1] - b[toe+1], b[toe] - a[toe]))
        gap.append(complex(row[left+1]-row[right+1], row[right]-row[left]))
    grounded = sorted(velocity)[:max(4, round(.32 * len(velocity)))]
    per_loop = complex(median(v[1] for v in grounded), median(v[2] for v in grounded)) * n / 2
    if abs(per_loop) < 50.:
        return None
    along = [(vec * per_loop.conjugate()).real / abs(per_loop) for vec in gap]
    # Dominant harmonic distinguishes one to four complete strides per asset.
    # Its phase is the left foot's leading extension along the travel vector.
    harmonics = [(k, sum(f * cmath.exp(-math.tau * 1j * i * k / n)
                          for i, f in enumerate(along))) for k in range(1, min(n//4, 9))]
    count, harmonic = max(harmonics, key=lambda pair: abs(pair[1]))
    stride = abs(per_loop)/count
    lead = -cmath.phase(harmonic) / math.tau
    if not (60 < stride < 425 and abs(harmonic)/n > 6):
        return None
    return (count, stride, lead, cmath.phase(per_loop))


def emit(data):
    lines = [
        "// Generated from retargeted clips with Tools/qa/fit_stride_library.py.",
        "// Key, full strides per loop, cm per stride, left lead in strides, local direction in radians.",
    ]
    for name, clip in sorted(data.items()):
        if not any(token in name for token in ("_Walk_", "_Jog_", "_Run_", "_Sprint_", "Crouch_Loop_")):
            continue
        fit = measure(clip)
        if fit is None:
            continue
        count, stride, lead, heading = fit
        lines.append(f'{{ FName(TEXT("{name}")), {{ {count}, {stride:.2f}, {lead:.4f}, {heading:.4f} }} }},')
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?", default=ROOT/"Saved/Review/stride_curves.json")
    parser.add_argument("-o", "--output", type=Path,
                        default=ROOT/"Source/SpaceGame/Private/SpaceStrideLibrary.inl")
    options = parser.parse_args()
    result = emit(json.loads(options.input.read_text()))
    if result.count("FName") < 1:
        raise ValueError("No usable locomotion tracks")
    options.output.write_text(result)
    print(f'Measured {result.count("FName")} looping gaits')


if __name__ == "__main__":
    main()
