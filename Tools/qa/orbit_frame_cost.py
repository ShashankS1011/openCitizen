"""Measure the entire seated 150 km descent, including streaming and wall-clock stalls.

Run on a -RaiderAirTest -CheckOrbitalDescent folder and matching game log.
Use -FlightTimingOnly for a control without screenshots or a movie.
"""
import argparse
import json
from pathlib import Path
import re

if __package__:
    from . import pilot_frame_cost as pilot
else:
    import pilot_frame_cost as pilot

GATES = (148000, 100000, 60000, 35000, 18000, 9000, 4500, 2000, 1000, 400, 100, 48)


def label(m):
    return f"{m//1000} km" if m % 1000 == 0 else f"{m} m"


def distribution(rows):
    ranked = sorted(s["wall_ms"] for s in rows)
    n = len(rows)
    length = sum(ranked) / 1000.
    return dict(frames=n, seconds=round(length, 5), fps=round(n / length, 2),
                frame_ms=round(1000 * length / n, 3), max_ms=round(ranked[-1], 3),
                p95_ms=round(ranked[(95*n - 1)//100], 3),
                p99_ms=round(ranked[(99*n - 1)//100], 3),
                over_50=sum(t > 50. for t in ranked), over_100=sum(t > 100. for t in ranked),
                settled_frames=sum(s["settled"] for s in rows))


def gear_state(rows):
    """Cross-check auto-gear telemetry independently of the camera and seat."""
    fields = ("seated", "hud", "gear_requested", "auto_gear", "gear")
    if not any(k in s for k in fields for s in rows):
        return None
    opening = None
    extension = 0.
    passed_last_gate = False
    for index, s in enumerate(rows):
        if any(k not in s for k in fields) or not s["seated"] or not s["hud"]:
            raise ValueError("Incomplete pilot telemetry")
        gear = s["gear"]
        if not 0 <= gear <= 1 or gear < extension - 1.e-6:
            raise ValueError("Bad gear extension")
        if s["gear_requested"]:
            if not (s["auto_gear"] and passed_last_gate and s["ship_agl_m"] < 35. and s["speed_mps"] < 42.):
                raise ValueError("Unexpected gear request")
            if opening is None:
                opening = index
        elif opening is not None or gear > .001:
            raise ValueError("Gear moved without assist")
        extension = gear
        passed_last_gate |= s.get("gate_m") == GATES[-1]
    if opening is None:
        return dict(frames=0)
    if extension <= .001:
        raise ValueError("Gear failed to respond")
    start = rows[opening]
    return dict(frames=len(rows)-opening, ship_agl_m=start["ship_agl_m"],
                speed_mps=start["speed_mps"], wall_s=start["wall_s"], extension=extension)


def measure(take, log):
    if not take.get("complete") or not take.get("ok") or take.get("failure_count") != 0:
        raise ValueError("Game rejected descent")
    if re.search(r'VK_ERROR_DEVICE_LOST|buffer overflow detected|fatal error:', log, re.I):
        raise ValueError("Incomplete graphics run")
    rows = take["samples"]
    clock = pilot.post_actor_clock(rows, len(rows))
    if not clock or take["screenshots"] not in (0, len(GATES)):
        raise ValueError("Incomplete telemetry or stills")
    logmarks = pilot.anchors(log)

    def anchor(key):
        found = [a for a in logmarks if key in a[2]]
        if len(found) != 1:
            raise ValueError(f"Missing or duplicate log event {key}")
        return found[0]

    begin = anchor("Wyvern over Arden after")
    end = anchor(" post-camera ticks, ")
    if (not end[2].startswith(f"{len(rows)} post-camera ticks, 0 bad seats/HUD, 0 stale eyes ")
            or not end[2].endswith(" 0 cuts")
            or (end[1] - begin[1] - 1 - len(rows)) % 1000
            or not -.02 < end[0] - begin[0] - rows[-1]["wall_s"] < 5.):
        raise ValueError("Descent frame counters or endpoints disagree")

    checkpoints = []
    previous = 0.
    for k, row in enumerate(rows, 1):
        if not (row["pilot"] and row["width"] == 1920 and row["height"] == 1080
                and 89.5 <= row["fov_deg"] <= 93.5 and row["camera_agl_m"] > 20.
                and previous < row["time_s"] <= 230.5):
            raise ValueError(f"Invalid flight sample {k}")
        previous = row["time_s"]
        if "gate_m" in row:
            checkpoints.append((k, row))

    if tuple(row["gate_m"] for _, row in checkpoints) != GATES:
        raise ValueError("Missing descent checkpoint")
    if not (rows[0]["sea_level_m"] > 149000. and rows[-1]["camera_agl_m"] < 65.):
        raise ValueError("Incomplete orbit-to-ground path")
    stills = [s["image"] for s in rows if s.get("image")]
    expected = [f"{i:02d}_{g}m.png" for i, g in enumerate(GATES, 1)]
    if stills != (expected if take["screenshots"] else []):
        raise ValueError("Mismatched stills")
    for i, (k, row) in enumerate(checkpoints):
        mark = anchor(expected[i] + " t ")
        if ((mark[1]-begin[1]-k) % 1000 or abs(mark[0]-begin[0]-row["wall_s"]) > .12
                or not GATES[i] - max(10., .08*GATES[i]) < row["camera_agl_m"] <= GATES[i]
                or (stills and row.get("image") != expected[i])):
            raise ValueError(f"Wrong flight, timestamp or height at {expected[i]}")

    legs = []
    heights = [150000, *GATES]
    edges = [0, *(k for k, _ in checkpoints), len(rows)]
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        if b <= a:
            raise ValueError("Empty descent segment")
        name = f"{label(heights[i])} to {label(heights[i+1])}" if i+1 < len(heights) else "Level out"
        legs.append(dict(id=i+1, name=name, begin_s=begin[0]+(rows[a-1]["wall_s"] if a else 0.),
                         end_s=begin[0]+rows[b-1]["wall_s"], **distribution(rows[a:b])))
    worst = [{k: round(r[k], 3) for k in ("wall_ms", "wall_s", "camera_agl_m", "speed_mps", "flight_tick")}
             for r in sorted(rows, key=lambda s: -s["wall_ms"])[:20]]
    return dict(**distribution(rows), post_actor=clock, legs=legs, worst=worst, begin_s=begin[0],
                gear=gear_state(rows),
                screenshots=len(stills), movie_frames=sum(s.get("clip_frame", -1) >= 0 for s in rows),
                simulation_s=rows[-1]["time_s"], lowest_m=min(r["camera_agl_m"] for r in rows),
                max_speed_mps=max(r["speed_mps"] for r in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--gpu", type=Path)
    parser.add_argument("--log", type=Path)
    args = parser.parse_args()
    log = (args.log or args.folder.with_suffix(".log")).read_text(errors="replace")
    result = measure(json.loads((args.folder / "raider_orbital.json").read_text()), log)
    if args.gpu:
        result["graphics"] = pilot.trace_cost(result, pilot.gpu.events(args.gpu))
    (args.folder / "orbit_timings.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    for row in result["legs"] + [result]:
        print(f"{row.get('name', 'Total'):18} {row['frames']:4} frames   {row['fps']:6.2f} FPS   "
              f"p95 {row['p95_ms']:6.2f}   p99 {row['p99_ms']:6.2f}   max {row['max_ms']:7.2f} ms")


if __name__ == "__main__":
    main()
