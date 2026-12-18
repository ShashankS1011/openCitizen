#!/usr/bin/env python3
"""Match Unreal Insights graphics events to the stable middle of each AutoQA view.

Capture with -trace=frame,gpu,bookmark -tracefile=/absolute/path.utrace.
Export TimingInsights.ExportTimingEvents with -threads=GPU* -timers=*
-columns=ThreadName,TimerName,StartTime,EndTime,Duration,Depth. For the optional
end marker capture -trace=cpu,frame,gpu,bookmark -AutoQATimingMarkers too and
export GameThread events with -timers=AutoQA.MeasureEnd* as a separate file.
Pass --markers only with a complete matching export. Include a spare graphics
frame at each end of the export to verify the first and last retained subtrees.

This estimates wall time on the graphics queue. Overlap with async compute or
CPU work makes summing across queues invalid. Use a matching untraced run for
release timing. This intentionally excludes the first and last few frames of
each measurement, readbacks, and partial frames at export boundaries. In the
JSON, recorded_frame_ms is the AutoQA wall mean and recorded_ms is its RHI
busy sample. A timestamped Frame can include waits between GPU submissions.

scope_paths_ms is a prefix table for the same complete frames. Each row is
[parent row, original timer name, exclusive ms, inclusive ms]. Row 0 is Frame
with parent -1. Repeated paths merge, distinct parents stay separate, and
zero-cost parents remain present. Only sum the exclusive column.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import json
from collections import Counter, defaultdict, deque
from math import isfinite
from pathlib import Path
import re
from statistics import mean, median

MARK = re.compile(r"AutoQA\.MeasureEnd stage=(\d+) seq=(\d+) frames=(\d+) elapsed_us=(\d+)")
STAMP = re.compile(r"^\[(\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d:\d\d\d)\]\[\s*(\d+)\].*?"
                   r"(?:\(Engine Initialization\) Total time: ([\d.]+)|"
                   r"\[auto-qa\] (PEOPLE|MEMORY|VIEW) #(\d+)\b|"
                   r"\[auto-qa-gpu\] AutoQA\.MeasureEnd stage=(\d+)\b)")


def events(path):
    open_ = gzip.open if path.suffix == ".gz" else open
    with open_(path, "rt", encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        required = {"ThreadName", "TimerName", "StartTime", "EndTime", "Depth"}
        if not rows.fieldnames or not required.issubset(rows.fieldnames):
            raise ValueError(f"Missing TimingInsights columns in {path}")
        for row in rows:
            if None in row or any(row[k] in (None, "") for k in required):
                raise ValueError(f"Malformed timing row in {path} at line {rows.line_num}")
            yield row


def log_ends(log):
    """Anchor the end to the first post-measurement event on the same game frame.

    Texture reviews, lighting diagnostics and terrain inspection can delay VIEW
    by several frames of wall time. The log frame number wraps every 1000.
    """
    stamps, early = defaultdict(deque), {}
    init = None
    for line in log:
        m = STAMP.search(line)
        if not m:
            continue
        now = dt.datetime.strptime(m[1], "%Y.%m.%d-%H.%M.%S:%f")
        if m[3]:
            if init is not None:
                raise ValueError("Multiple engine sessions in log")
            init = now - dt.timedelta(seconds=float(m[3]))
        elif init is not None:
            stage = int(m[5] or m[6])
            tick = int(m[2])
            if m[4] != "VIEW":
                early.setdefault((stage, tick), now)
            else:
                stamp = early.pop((stage, tick), now)
                stamps[stage].append((stamp-init).total_seconds())
                early.clear()
    return stamps


def windows(log, views, markers=(), *, require_markers=False):
    stamps = log_ends(log)
    # seq is the one-based PlanCursor and includes skipped entries.
    # Different visits to the same camera have distinct sequences.
    exact = {}
    for row in markers:
        m = MARK.fullmatch(row["TimerName"])
        if not m:
            continue
        if row.get("ThreadName", "GameThread") != "GameThread":
            continue
        stage, seq, n, us = map(int, m.groups())
        if seq in exact or not 1 <= seq <= len(views):
            raise ValueError(f"Duplicate or invalid marker sequence {seq}")
        v = views[seq-1]
        seconds = us * 1.e-6
        end = float(row["StartTime"])
        # The metrics writer rounds the mean to two decimal places in ms,
        # while the marker rounds total duration to the nearest microsecond.
        if (v["id"] != stage or v.get("skipped") or n != v["frames"] or n <= 0
                or not isfinite(end) or us <= 0
                or abs(seconds - v["frame_ms"] * .001 * n) > (5*n + 1)*1.e-6):
            raise ValueError(f"Mismatched timing marker for {stage} at sequence {seq}")
        exact[seq] = end, seconds
    out = []
    for seq, v in enumerate(views, 1):
        if v.get("skipped") or not v.get("frames"):
            continue
        stage = v["id"]
        length = v["frame_ms"] * .001 * v["frames"]
        if not isfinite(length) or length <= 0. or v["frames"] <= 0:
            raise ValueError(f"Invalid frame time for {stage}")
        stamp = stamps[stage].popleft() if stamps[stage] else None
        if seq in exact:
            end, length = exact[seq]
            method = "marker"
        else:
            if require_markers:
                raise ValueError(f"Missing GameThread measurement marker for {stage} at sequence {seq}")
            if stamp is None:
                raise ValueError(f"Missing trace timestamp for {stage}")
            end, method = stamp, "initialization clock"
        # The game log and GPU queue are a few submissions apart. Also
        # allow for the time between session init and UE's engine clock.
        trim = max(3 * length / v["frames"], .35 if method != "marker" else .08)
        if length <= 2*trim:
            raise ValueError(f"Too few steady frames for {stage}")
        if end - length < -.001 or (out and end - length + trim < out[-1][1]):
            raise ValueError(f"Out of order or overlapping measurement windows at {stage}")
        out.append((end - length + trim, end - trim, method, v))
    return out


def complete_frames(rows, queue):
    """Require a root on each side. A cropped export can retain a full
    Frame timestamp with only a prefix or suffix of its descendants.
    """
    frame, start, end = [], None, None
    seen_root = False
    for row in rows:
        if row["ThreadName"] != queue:
            continue
        depth = int(row["Depth"])
        if depth == 0:
            t0, t1 = float(row["StartTime"]), float(row["EndTime"])
            if not isfinite(t0) or not isfinite(t1) or t1 < t0:
                raise ValueError("Invalid GPU root timestamps")
            if frame:
                if t0 < end - 1.e-9:
                    raise ValueError(f"Overlapping GPU roots at {t0:.6f}s")
                yield start, end, frame
            frame = []
            if seen_root and row["TimerName"] == "Frame" and t1 > t0:
                frame, start, end = [row], t0, t1
            seen_root = True
        elif frame:
            frame.append(row)
    # No following root on the selected queue. Its last subtree is unverified.


def frame_cost(frame, *, scope_paths=None):
    """Validate the real pre-order tree before merging timers by name.

    A missed parent or overlapping sibling can leave a positive parent
    balance and a plausible sum. Neither is evidence of a valid tree.
    """
    if len(frame) < 2:
        raise ValueError("Empty GPU Frame subtree. Export all timing events")
    stack, inclusive, exclusive = [], Counter(), Counter()

    def close(next_start):
        stop, name, own, _, path = stack.pop()
        if next_start < stop - 1.e-9 or own < -1.e-7:
            raise ValueError(f"Overlapping GPU scopes at {stop:.6f}s")
        exclusive[name] += max(0., own)
        if scope_paths is not None:
            scope_paths[path][0] += max(0., own)

    for row in frame:
        name, depth = row["TimerName"], int(row["Depth"])
        begin, end = float(row["StartTime"]), float(row["EndTime"])
        # Start/End are rounded to 9 significant digits. At 100s they
        # can coincide for valid sub-microsecond work. Duration retains ns.
        duration = row.get("Duration")
        elapsed = end-begin if duration in (None, "") else float(duration)
        if (not name or depth < 0 or not all(map(isfinite, (begin, end, elapsed)))
                or end < begin or elapsed < 0.
                or abs(end-begin-elapsed) > max(2.e-6, abs(end)*1.1e-8)):
            raise ValueError(f"Invalid GPU timing event {name!r} at {begin}s")
        while len(stack) > depth:
            close(begin)
        if len(stack) != depth or (depth and (begin < stack[-1][3]-1.e-9 or end > stack[-1][0]+1.e-9)):
            raise ValueError(f"Missing or incomplete GPU parent at {begin:.6f}s")
        if stack:
            stack[-1][2] -= elapsed
        else:
            length = elapsed
        path = None
        if scope_paths is not None:
            path = (stack[-1][4] if stack else ()) + (name,)
            # Insertion order gives every child an earlier parent. A tuple
            # avoids ambiguity when timer labels contain slashes or arrows.
            scope_paths.setdefault(path, [0., 0.])[1] += elapsed
        stack.append([end, name, elapsed, begin, path])
        inclusive[name] += elapsed
    while stack:
        close(float("inf"))
    return length, inclusive, exclusive


def path_table(paths, n):
    """Merge only identical root-to-node paths, retaining both marginals."""
    indices = {(): -1}
    table = []
    for path, (own, duration) in paths.items():
        indices[path] = len(table)
        table.append([indices[path[:-1]], path[-1],
                      round(1000.*own/n, 8), round(1000.*duration/n, 8)])
    return table


def analyze(rows, intervals, queue="GPU0-Graphics0"):
    groups = [(Counter(), Counter(), [], {}) for _ in intervals]
    for a, b, frame in complete_frames(rows, queue):
        for i,(begin, end, _, _) in enumerate(intervals):
            if a < begin or b > end:
                continue
            exclusive, inclusive, durations, paths = groups[i]
            seconds, incl, own = frame_cost(frame, scope_paths=paths)
            exclusive.update(own)
            inclusive.update(incl)
            durations.append(seconds*1000.)
            break
    result = []
    for (begin,end,method,v),(own,incl,durations,paths) in zip(intervals,groups):
        n = len(durations)
        if n < 4:
            raise ValueError(f'#{v["id"]} only {n} whole frames in {begin:.3f} to {end:.3f} on {queue}')
        time = mean(durations)
        if abs(time - 1000.*sum(own.values())/n) > .01:
            raise ValueError("Unbalanced event tree")
        def times(counter):
            return {key: round(1000.*val/n,4) for key,val in counter.most_common() if val > 0.}
        result.append(dict(stage=v["id"],name=v["name"],alignment=method,
                           begin=round(begin,5),end=round(end,5),frames=n,
                           mean_ms=round(time,3),median_ms=round(median(durations),3),
                           recorded_ms=v["gpu_ms"],recorded_frame_ms=v.get("frame_ms"),
                           exclusive_ms=times(own),inclusive_ms=times(incl),
                           scope_paths_ms=path_table(paths,n)))
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("metrics", type=Path, help="AutoQA run directory")
    cli.add_argument("events", type=Path)
    cli.add_argument("--markers", type=Path)
    cli.add_argument("--queue", default="GPU0-Graphics0")
    cli.add_argument("--output", type=Path)
    cli.add_argument("--top", type=int, default=5)
    args = cli.parse_args()
    base = args.metrics
    views = json.loads((base/"raw/auto_qa_metrics.json").read_text())["views"]
    with (base/"auto_qa.log").open(encoding="utf-8",errors="replace") as log:
        spans = windows(log, views, events(args.markers) if args.markers else (),
                        require_markers=args.markers is not None)
    results = analyze(events(args.events), spans, args.queue)
    for row in results:
        print(f'#{row["stage"]} {row["frames"]} frames, queue wall {row["mean_ms"]:.2f} ms, '
              f'QA wall {row["recorded_frame_ms"]:.2f} ms, RHI busy {row["recorded_ms"]:.2f} ms | ' +
              " ".join(f"{k.split('(')[0]} {val:.2f}" for k,val in list(row["exclusive_ms"].items())[:args.top]))
    if args.output:
        args.output.write_text(json.dumps(dict(queue=args.queue,views=results), indent=2)+"\n")


if __name__ == "__main__":
    main()
