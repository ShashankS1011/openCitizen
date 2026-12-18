"""Compare residency and render costs at matching Arden cameras in -TraceFieldCover runs.

All counts are CPU-resident records. They are not the number drawn by Nanite.
"""

import argparse
from collections import defaultdict
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2] / "Saved" / "Review"

STAGE = re.compile(r"\[auto-qa\] (COVER|STREAM|VIEW|RIDGE) #(\d+) (.+)")
VIEW = re.compile(r"(\w+): ([\d.]+) fps \(avg ([\d.]+) / p95 ([\d.]+) / p99 ([\d.]+) / max ([\d.]+) ms\) \| g=([\d.]+) r=([\d.]+) gpu=([\d.]+)")
NUMBERS = re.compile(r"\b([a-zA-Z_]+)=([-\d.]+)(?:cm|m)?(?=\s|$)")
COLUMNS = ("fps", "avg", "p95", "p99", "max", "game", "render", "gpu")
MEASURE = ("trees", "records", "grouped", "clumps", "field", "treeline")


def parse(source):
    table = defaultdict(dict)
    for line in source:
        hit = STAGE.search(line)
        if not hit:
            continue
        part, stage, text = hit.groups()
        row = table[int(stage)]
        if part == "VIEW":
            metrics = VIEW.search(text)
            if not metrics:
                raise ValueError(f"Unexpected frame measurements in {text}")
            row["name"] = metrics[1]
            row.update(zip(COLUMNS, map(float, metrics.groups()[1:])))
        else:
            fields = {k: float(v) for k, v in NUMBERS.findall(text)}
            if part == "STREAM" and "settled" in fields:
                row["start_settled"] = fields["settled"]
            row.update(fields)
    return {k: v for k, v in table.items() if "fps" in v and "records" in v}


def summarize(waves, require_equal_trees=False):
    grouped = defaultdict(list)
    for wave in waves:
        path = Path(wave) if wave.endswith(".runlog") else ROOT / f"{wave}.runlog"
        with path.open(errors="replace") as log:
            rows = parse(log)
        if not rows:
            raise ValueError(f"No completed -TraceFieldCover stage in {path}")
        for camera, row in rows.items():
            grouped[camera].append((path.stem, row))
    print(" id   run                   trees    records  grouped    clumps  field  limit  load   fps  game   gpu  Δgpu   p99")
    for camera in sorted(grouped):
        group = grouped[camera]
        base = group[0][1]
        for label, row in group:
            if row["name"] != base["name"] or row["above"] != base["above"]:
                raise ValueError(f"Different cameras in {label} at #{camera}")
            if require_equal_trees and any(row[k] != base[k] for k in ("trees", "treeline", "patches")):
                raise ValueError(f"Different terrain or tree populations in {label} at #{camera}")
            # Older builds can report settled while still drawing the
            # preceding camera's foliage. Keep pre-telemetry logs readable.
            if row.get("retiring", 0) or not row.get("start_settled", 1):
                raise ValueError(f"Unfinished cover transition in {label} at #{camera}")
            if not row.get("settled") or not row.get("summit_view"):
                raise ValueError(f"Unsettled or invalid camera in {label} at #{camera}")
            trees, records, batches, tufts, field, treeline = [int(row[k]) for k in MEASURE]
            print(f"{camera:3}   {label:20} {trees:6} {records:10} {batches:8} {tufts:9} {field:6} {treeline:6} "
                  f"{row['elapsed']:5.1f} {row['fps']:5.1f} {row['game']:5.1f} {row['gpu']:5.1f} "
                  f"{row['gpu']-base['gpu']:+5.1f} {row['p99']:5.1f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("waves", nargs="+", help="Wave name under Saved/Review, or .runlog file path")
    parser.add_argument("--match", action="store_true", help="Require identical terrain and tree residency")
    opts = parser.parse_args()
    summarize(opts.waves, opts.match)
