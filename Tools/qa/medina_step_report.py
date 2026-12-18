"""Measure the north stair climb in the packaged game from -TraceMedinaSteps.

Use a normal stage 98 take. Add -MedinaStairs for the smooth movement
surface. Consecutive samples bracket two fixed horizontal positions in
the middle of the 4.17 m flight, clear of both the approach and the turn.
Input, airborne samples and the measured route result remain independent.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from statistics import median


FIRST_CM, LAST_CM = 160., 460.


def at(samples, x):
    for a,b in zip(samples,samples[1:]):
        if a["f"] <= x < b["f"]:
            fraction = (x-a["f"])/(b["f"]-a["f"])
            return a["t"] + (b["t"]-a["t"])*fraction
    raise ValueError(f"No crossing at {x:.0f} cm")


def read(lines):
    samples, results, installed = [], [], []
    for line in lines:
        if "[medina-steps]" in line:
            kv = dict(x.split("=",1) for x in line.split("[medina-steps]")[-1].split() if "=" in x)
            if int(kv["leg"]) == 0:
                step = {k:float(kv[k]) for k in ("t","dt","f","z","vf","falling","n")}
                step["throttle"] = float(kv["input"].split("/")[0])
                samples.append(step)
        if "[auto-qa] MEDINA #98 passed=" in line:
            results.append(line.split("MEDINA #98 ")[1].strip())
        fitted = re.search(r"\[medina-slopes\] supported (\d+) flights, (\d+) contacts, visibility=(\d)",line)
        if fitted:
            installed.append(tuple(map(int,fitted.groups())))
    if len(results)!=1 or any(a["t"]>=b["t"] for a,b in zip(samples,samples[1:])):
        raise ValueError("Expected one complete measured stage 98")
    elapsed = at(samples,LAST_CM)-at(samples,FIRST_CM)
    middle = [p for p in samples if FIRST_CM<=p["f"]<=LAST_CM]
    if len(middle)<8:
        raise ValueError("Too few climb measurements")
    vf = [p["vf"] for p in middle]
    return dict(stage=98,route=results[0],sample_count=len(middle),distance_cm=LAST_CM-FIRST_CM,
                elapsed_s=round(elapsed,3),horizontal_cm_s=round((LAST_CM-FIRST_CM)/elapsed,2),
                median_cm_s=round(median(vf),2),lowest_cm_s=min(vf),highest_cm_s=max(vf),
                min_throttle=min(p["throttle"] for p in middle),low_speed_samples=sum(v<40 for v in vf),
                airborne_samples=sum(int(p["falling"]) for p in middle),
                min_up_dot=min(p["n"] for p in middle),median_dt_s=median(p["dt"] for p in middle),
                supported_flights=sum(n for n,r,visible in installed if visible and r==3*n),
                landing_ok=results[0].startswith("passed=1 ") and "route 3/3" in results[0])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs",nargs="+",type=Path)
    parser.add_argument("--require-smooth",action="store_true")
    args=parser.parse_args()
    failed=False
    for path in args.logs:
        with path.open(errors="replace") as src:
            record=read(src)
        print(json.dumps(dict(source=path.name,**record)))
        if args.require_smooth:
            failed |= (not record["landing_ok"] or record["min_throttle"]<.97
                       or record["supported_flights"]<6 or record["low_speed_samples"]!=0
                       or record["airborne_samples"]!=0 or record["horizontal_cm_s"]<90.)
    if failed:
        raise SystemExit("Medina stair regression")


if __name__ == "__main__":
    main()

