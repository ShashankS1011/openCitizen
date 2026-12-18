#!/usr/bin/env python3
"""Rank UE Insights events by exclusive wall time on each named thread.

Export TimingInsights.ExportTimingEvents with all timers and columns
ThreadName,TimerName,StartTime,EndTime,Depth to CSV. Select the stable
measurement window with --start and --end in seconds. Intended for use
on the trace host so large event dumps stay beside the original trace.
"""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path


def rank_events(events, start=0.0, end=float("inf")):
    """Inclusive times double-count nested scopes. Subtract direct children.

    Insights exports events in thread-major order. Post-order / partial
    exports are handled by sorting entries with identical start times by depth.
    """
    by_thread = defaultdict(list)
    for row in events:
        t0, t1 = max(start, float(row["StartTime"])), min(end, float(row["EndTime"]))
        if t1 > t0:
            by_thread[row["ThreadName"]].append((t0, int(row["Depth"]), t1, row["TimerName"]))
    result = {}
    for thread, scopes in by_thread.items():
        parents = []
        counts, total, own = Counter(), Counter(), Counter()
        for begin, depth, finish, name in sorted(scopes):
            while parents and (parents[-1][0] >= depth or parents[-1][1] <= begin):
                parents.pop()
            dt = finish - begin
            counts[name] += 1
            total[name] += dt
            own[name] += dt
            if parents:
                _, parent_end, parent = parents[-1]
                own[parent] -= min(parent_end, finish) - begin
            parents.append((depth, finish, name))
        result[thread] = (counts, total, own)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path)
    cli.add_argument("--start", type=float, default=0.)
    cli.add_argument("--end", type=float, default=float("inf"))
    cli.add_argument("--top", type=int, default=18)
    args = cli.parse_args()
    with args.file.open(encoding="utf-8-sig", newline="") as f:
        data = rank_events(csv.DictReader(f), args.start, args.end)
    for thread, (counts, total, own) in data.items():
        print(thread)
        print("      own ms    incl ms    calls    own %  scope")
        duration = max(sum(own.values()), 1.e-12)
        for name, seconds in own.most_common(args.top):
            print(f"{1000 * seconds:12.2f} {1000 * total[name]:10.2f} {counts[name]:8d} "
                  f"{seconds * 100 / duration:8.2f}  {name}")
