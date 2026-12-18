"""Stage verified MetaHuman close-up meshes from UE's local assembly reports.

    python3 Tools/assets/portrait_manifest.py Saved/Review/pilot_High.json

The cook receives only the selected face and fitted hair directories. Keep
the regular cast as the authority for model, outfit and voice assignment.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
PREFIX = '+DirectoriesToAlwaysCook=(Path="/Game/Portraits/'
BASE = '+DirectoriesToAlwaysCook=(Path="/Game/Planet")'


def directory(path: str) -> str:
    match = re.fullmatch(r"(/Game/Portraits/(High|Cinematic)/MHC_\w+)/Face/\w+\.\w+", path)
    if not match:
        raise ValueError(f"Unexpected portrait path {path}")
    return match[1]


def entry(report, cast):
    role = report["role"]
    standard = cast[role]
    asset = report["parts"]
    base = directory(asset["face"])
    if not standard["built"] or base != f'/Game/Portraits/{report["quality"]}/MHC_{role}':
        raise ValueError(f"Cast mismatch for {role}")
    if standard["face"].split("/")[-1] != asset["face"].split("/")[-1]:
        raise ValueError(f"Different face identity for {role}")
    old = report["standard"]["vertices"]
    high = report["portrait"]["vertices"]
    if not old or not high or high[0] <= old[0] or any(v <= 0 for v in high):
        raise ValueError(f"No higher detail mesh for {role}")
    names = {g["name"] for g in asset["grooms"]}
    if len(names) != len(asset["grooms"]) or not names.issuperset(g["name"] for g in standard["grooms"]):
        raise ValueError(f"Incomplete hair for {role}")
    for groom in asset["grooms"]:
        for key in ("groom", "binding"):
            if not groom[key] or not groom[key].startswith(base + "/Grooms/"):
                raise ValueError(f"Mismatched {key} for {role}")
    return {"from": standard["face"], **{key: asset[key] for key in ("face", "face_materials", "hair", "grooms")}}


def configure(config, entries):
    if config.count(BASE) != 1:
        raise ValueError("Missing packaging section")
    paths = sorted({directory(value["face"]) for value in entries.values()})
    lines = [line for line in config.splitlines() if not line.startswith(PREFIX)]
    at = lines.index(BASE) + 1
    lines[at:at] = [f'+DirectoriesToAlwaysCook=(Path="{path}/{suffix}")'
                    for path in paths for suffix in ("Face", "Grooms")]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", nargs="+", type=Path)
    args = parser.parse_args()
    table = ROOT / "Content/Data/Portraits.json"
    cast = json.loads((ROOT / "Content/MetaHumans/cast.json").read_text())["roles"]
    entries = json.loads(table.read_text()) if table.exists() else {}
    config = ROOT / "Config/DefaultGame.ini"
    for report in args.reports:
        item = json.loads(report.read_text())
        entries[item["role"]] = entry(item, cast)
        print(item["role"], item["portrait"]["vertices"], len(item["parts"]["grooms"]), "grooms")
    new_config = configure(config.read_text(), entries)
    table.write_text(json.dumps(dict(sorted(entries.items())), indent=2) + "\n")
    config.write_text(new_config)


if __name__ == "__main__":
    main()

