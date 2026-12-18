#!/usr/bin/env python3
"""Measure one or compare two native #392 descents offline. See meadow_motion.md."""

from __future__ import annotations

import argparse
from collections import defaultdict, deque
import csv
from datetime import datetime, timezone
from itertools import chain
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import numpy as np

if __package__:
    from .meadow_capture import Capture, Grid, build_probe, decoded
    from .meadow_metrics import Frame, Transport, measure
else:
    from meadow_capture import Capture, Grid, build_probe, decoded
    from meadow_metrics import Frame, Transport, measure

LIMITS = [
    "Ground samples approximate Arden from this source tree. Streamed geometry and individual plants may differ.",
    "Temporal residuals include wind, occlusion, image reconstruction and compression. Bare ground helps interpret changes in light.",
    "A profile estimates brightness change along moving rays. Check its support and inspect the actual frames.",
    "Match capture settings and resolution. Different frame rates change the distance traversed per sample.",
    "Use native captures to inspect candidate defects. These numbers are not pass or fail thresholds.",
]

METRICS = (
    "flow",
    "rev_px",
    "parallax",
    "raw_mid",
    "motion_mid",
    "hf_flicker",
    "mid_flicker",
    "broad_flicker",
    "hf_norm",
    "energy",
    "grain_flicker",
    "patch99",
    "p95",
    "lighting_ev",
    "bare_hf_flicker",
    "bare_broad_flicker",
    "dt_ms",
    "broad_y",
    "swap",
)
PHASES = (("aerial", 400, 1e9), ("descent", 120, 400), ("approach", 30, 120), ("low", 0, 30))
SLOT = 0.25


def clean(row):
    return {
        k: (
            round(float(v), 5)
            if isinstance(v, (float, np.floating))
            else int(v)
            if isinstance(v, np.integer)
            else v
        )
        for k, v in row.items()
    }


def output_csv(path, rows):
    names = tuple(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=names)
        writer.writeheader()
        writer.writerows(clean(row) for row in rows)


def output_json(path, summary):
    path.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")


def phase(row):
    if row["speed"] < 0.04:
        return "held"
    return next(key for key, lo, hi in PHASES if lo <= row["height"] < hi)


def stats(rows):
    rows = list(rows)
    out = dict(samples=len(rows))
    for key in METRICS:
        v = [x[key] for x in rows if key in x and x[key] != ""]
        if v:
            out[key] = [round(float(t), 4) for t in np.percentile(v, [50, 95])]
    return out


def usable(rows):
    return {row["frame"]: row for row in rows if not row["gap"] and row["n"] >= 90}


def report(rows, buckets, transport):
    if not rows:
        raise ValueError("No complete measurements")
    dt = np.median([r["dt_ms"] for r in rows])
    for r in rows:
        r["gap"] = int(r["missing"] > 0 or max(r["dt_ms"], r["next_ms"]) > max(1.7 * dt, dt + 22.0))
        r["phase"] = phase(r)
    valid = usable(rows)

    def top(items, key, n=4):
        cols = (
            "frame",
            "t",
            "height",
            "dt_ms",
            "flow",
            "lo",
            "hi",
            "n",
            "speed",
            key,
            "patch99",
            "peak_x",
            "peak_y",
            "peak_d",
            "lighting_ev",
        )
        return [
            clean({k: r[k] for k in cols if k in r})
            for r in sorted((r for r in items if key in r), key=lambda r: -abs(r[key]))[:n]
        ]

    timeline = dict(
        triplets=len(rows),
        dt_ms=round(float(dt), 3),
        with_gap=sum(r["gap"] for r in rows),
        no_open_grass=sum(r["n"] < 90 for r in rows),
        bare_light=sum(r["method"] == "bare" for r in rows),
    )
    summary = {
        "timeline": timeline,
        "median_and_p95": stats(valid.values()),
        "largest_dt": top(rows, "dt_ms"),
        "strongest_local": top(valid.values(), "patch99"),
        "strongest_change": top(valid.values(), "broad_flicker"),
        "light_steps": top(rows, "lighting_ev"),
        "limitations": LIMITS,
    }
    for label in ("aerial", "descent", "approach", "low", "held"):
        summary[label] = stats(r for r in valid.values() if r["phase"] == label)
    events = [
        r for r in buckets if r["sectors"] >= 5 and r["share"] > 0.6 and r["n"] >= 100 and r["frame"] in valid
    ]
    summary["coherent_ranges"] = top(events, "bias", 8)
    profile = transport.finish(set(valid))
    summary["range_candidates"] = [
        clean(r)
        for r in sorted((r for r in profile if "contrast20" in r), key=lambda z: -abs(z["contrast20"]))[:6]
    ]
    return summary, profile


# The engine tick wraps every 1,000 frames. Only accept a nearby matching
# tick, then use the closest timestamp as fallback for uncaptured ticks.
def page_events(log):
    stamp = re.compile(r"\[(\d+\.\d+\.\d+-\d+\.\d+\.\d+:\d+)\]\[\s*(\d+)\]")
    events = []
    samples = []
    with log.open(encoding="utf8", errors="replace") as f:
        for line in f:
            if "[meadow-film]" not in line and "[field-pages] mode=" not in line:
                continue
            match = stamp.search(line)
            if not match:
                continue
            t = datetime.strptime(match[1], "%Y.%m.%d-%H.%M.%S:%f").replace(tzinfo=timezone.utc).timestamp()
            tick = int(match[2])
            serial = re.search(r"\[meadow-film\] frame=(\d+)", line)
            if serial:
                samples.append((int(serial[1]), tick, t))
            else:
                vals = dict(re.findall(r"(\w+)=([0-9.]+)", line))
                if {"commit", "publish", "uploaded"} <= vals.keys():
                    events.append((tick, t, vals))
    if not samples:
        return []
    result = []
    for tick, t, v in events:
        if t < samples[0][2] - 0.08 or t > samples[-1][2] + 0.08:
            continue
        candidates = [s for s in samples if tick == s[1] and abs(t - s[2]) < 0.2]
        frame, _, seen = min(candidates or samples, key=lambda s: abs(t - s[2]))
        result.append(
            dict(
                frame=frame,
                same_tick=bool(candidates),
                offset_ms=1000 * (t - seen),
                publish_ms=float(v["publish"]),
                uploaded=int(v["uploaded"]),
                commit=int(v["commit"]),
                **{k: int(v[k]) for k in ("mode", "pages", "groups", "roots", "tufts", "cards") if k in v},
            )
        )
    return result


def analyze(capture, base, probe, step):
    history = deque(maxlen=3)
    rows = []
    bands = []
    transport = Transport()
    stream = decoded(capture.source, capture.poses)
    first = next(stream)
    h, w = first[2].shape
    if w % step or h % step or step % 2:
        raise ValueError("Use an even stride dividing both frame dimensions")

    drift = 0.0
    offset = first[3].t - first[1]
    with Grid(probe, w // step, h // step) as grid:
        for i, t, img, pose in chain([first], stream):
            if img.shape != (h, w):
                raise ValueError("Resolution change within recording")
            drift = max(drift, abs(pose.t - t - offset))
            history.append(Frame(i, t, img, pose, grid.query(pose), step))
            if len(history) < 3:
                continue
            row, annuli = measure(history[1], history[0], history[2], transport)
            rows.append(row)
            bands.extend(annuli)
            if len(rows) % 120 == 0:
                print(f"{base.name} measured {len(rows)} triplets", file=sys.stderr)
    summary, profile = report(rows, bands, transport)
    events = page_events(capture.log)
    summary["largest_publishes"] = [clean(v) for v in sorted(events, key=lambda x: -x["publish_ms"])[:6]]
    summary.update(
        source=str(capture.source),
        log=str(capture.log),
        width=w,
        height=h,
        spacing_px=step,
        medium="sequence" if capture.source.is_dir() else "movie",
    )
    summary["timeline"].update(first=first[0], last=history[-1].id, max_clock_drift_ms=round(1000 * drift, 3))
    for suffix, records in [
        (".csv", rows),
        (".bands.csv", bands),
        (".profile.csv", profile),
        (".pages.csv", events),
    ]:
        output_csv(base.with_suffix(suffix), records)
    output_json(base.with_suffix(".json"), summary)
    print(base.name, summary["timeline"])
    print("Strongest local candidate", summary["strongest_local"][:1])
    print("Largest range contrast", summary["range_candidates"][:1])
    return summary, rows, profile


def same_course(first, second):
    """Interpolate telemetry to common times, independent of capture FPS."""

    def pack(poses):
        rows = [poses[k] for k in sorted(poses)]
        return np.array([p.t for p in rows]), np.array([[*p.at, *p.forward, *p.up, p.fov] for p in rows])

    (ta, a), (tb, b) = map(pack, (first, second))
    begin = max(ta[0], tb[0])
    end = min(ta[-1], tb[-1])
    if end - begin < 0.5:
        raise ValueError("Too little shared time")
    times = np.arange(begin, end, 0.125)

    def sample(t, x):
        return np.column_stack([np.interp(times, t, v) for v in x.T])

    diff = sample(ta, a) - sample(tb, b)

    def peak(x):
        return float(np.max(np.linalg.norm(x, axis=1)))

    offset = peak(diff[:, :3])
    angle = np.degrees(max(peak(diff[:, 3:6]), peak(diff[:, 6:9])))
    fov = peak(diff[:, 9:])
    if offset > 0.6 or angle > 0.15 or fov > 0.03:
        raise ValueError(
            f"Camera tracks disagree by up to {offset:.3f} m, {angle:.3f} degrees, {fov:.3f} FOV"
        )
    return clean(
        dict(start_s=begin, end_s=end, peak_position_m=offset, peak_angle_deg=angle, peak_fov_deg=fov)
    )


def pair_rows(a, b):
    """Weight matching time windows equally, without fabricating frames."""

    def windows(rows):
        batches = defaultdict(list)
        for r in usable(rows).values():
            batches[int(r["t"] / SLOT)].append(r)
        return batches

    first, second = map(windows, (a, b))
    result = []
    for k in sorted(first.keys() & second.keys()):
        s, t = first[k], second[k]
        if min(len(s), len(t)) < 2:
            continue
        row = dict(t=k * SLOT, phase=s[len(s) // 2]["phase"], n_a=len(s), n_b=len(t))
        for key in METRICS:
            x = [r[key] for r in s if r.get(key, "") != ""]
            y = [r[key] for r in t if r.get(key, "") != ""]
            if x and y:
                row[key + "_a"] = np.median(x)
                row[key + "_b"] = np.median(y)
                row[key + "_delta"] = row[key + "_b"] - row[key + "_a"]
        result.append(row)
    if len(result) < 2:
        raise ValueError("Insufficient common, well-sampled grass intervals")
    return result


def compare(output, a, b, course):
    def size(r):
        return (r[0]["width"], r[0]["height"], r[0]["spacing_px"])

    if size(a) != size(b):
        raise ValueError("Incompatible native frame sizes")
    pairs = pair_rows(a[1], b[1])
    metrics = {}
    for phase_name in ["all", "aerial", "descent", "approach", "low", "held"]:
        chosen = [r for r in pairs if phase_name == "all" or r["phase"] == phase_name]
        summary = {"windows": len(chosen)}
        for key in METRICS:
            data = [
                [r[key + suffix] for suffix in ("_a", "_b", "_delta")] for r in chosen if key + "_delta" in r
            ]
            if data:
                values = np.array(data)
                summary[key] = dict(
                    samples=len(values),
                    a=round(float(np.median(values[:, 0])), 4),
                    b=round(float(np.median(values[:, 1])), 4),
                    paired_delta=round(float(np.median(values[:, 2])), 4),
                )
        metrics[phase_name] = summary

    def bands(p):
        return {row["range_m"]: row for row in p if "contrast20" in row}

    left, right = bands(a[2]), bands(b[2])
    profiles = []
    warnings = []
    if a[0]["medium"] != b[0]["medium"]:
        warnings.append(
            "Different capture formats. A movie can suppress the high-frequency detail and flicker present in a raw sequence."
        )
    for label, clip in (("Reference", a), ("Candidate", b)):
        clock = clip[0]["timeline"]
        if clock["max_clock_drift_ms"] > 0.5 * clock["dt_ms"]:
            warnings.append(
                f"{label} clock drift exceeds half a frame. Verify the video and telemetry match."
            )
    for item in warnings:
        print("Warning", item, file=sys.stderr)
    for d in sorted(left.keys() & right.keys()):
        x, y = left[d], right[d]
        profiles.append(
            dict(
                range_m=d,
                frames_a=x["frames"],
                frames_b=y["frames"],
                brightness_a=x["contrast20"],
                brightness_b=y["contrast20"],
                grain_a=x["grain20"],
                grain_b=y["grain20"],
            )
        )
    summary = dict(
        a=a[0]["source"],
        b=b[0]["source"],
        course=course,
        window_s=SLOT,
        statistics=metrics,
        warnings=warnings,
        limitations=LIMITS
        + [
            "Each paired delta is the median of B minus A over shared, usable time windows. A lower flicker score may reflect less spatial detail.",
            "Range profiles aggregate each run independently. Visibility and support counts may differ even along the same camera route.",
        ],
    )
    output_csv(output / "paired.csv", pairs)
    output_csv(output / "ranges.csv", profiles)
    output_json(output / "comparison.json", summary)
    print("Matched quarter-second windows", len(pairs))
    for key in ("dt_ms", "energy", "hf_flicker", "mid_flicker", "broad_flicker", "patch99"):
        print(key, metrics["all"].get(key))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference", type=Path, help="Review run directory, native 392.mp4 or raw sequence/392")
    p.add_argument("--compare", type=Path, help="Optional second #392 recording")
    p.add_argument("--log", type=Path, help="Override adjacent auto_qa.log for the reference")
    p.add_argument("--compare-log", type=Path, help="Override adjacent auto_qa.log for the second run")
    p.add_argument("--output", type=Path, required=True, help="Directory for CSV and JSON measurements")
    p.add_argument(
        "--step",
        type=int,
        choices=[4, 6, 8, 10, 12, 16, 20, 24],
        default=8,
        help="Grid spacing in native pixels",
    )
    p.add_argument(
        "--probe",
        type=Path,
        help="Existing local probe_meadow_motion binary. Default builds a temporary one.",
    )
    args = p.parse_args()
    if args.compare_log and not args.compare:
        p.error("--compare-log requires --compare")
    try:
        a = Capture.open(args.reference, args.log)
        b = Capture.open(args.compare, args.compare_log) if args.compare else None
        if b:
            course = same_course(a.poses, b.poses)
        args.output.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="meadow-probe-") as scratch:
            probe = args.probe or Path(scratch) / "probe"
            if not args.probe:
                build_probe(probe)
            first = analyze(a, args.output / "reference", probe, args.step)
            if b:
                second = analyze(b, args.output / "candidate", probe, args.step)
                compare(args.output, first, second, course)
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as e:
        p.error(str(e))
    print("See", args.output)
    print(*LIMITS, sep="\n")


if __name__ == "__main__":
    main()
