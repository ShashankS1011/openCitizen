#!/usr/bin/env python3
"""Prepares the grass and every plant, rock and piece of dead wood in cover.json, with Blender.

    python3 Tools/assets/build_cover.py [id ...]     # "grass" for the grass

Reads the scans from SourceAssets/polyhaven and writes game-ready meshes and a report to
SourceAssets/prepared/<id> (the grass to SourceAssets/prepared/grass).
Cheiridopsis uses the full-resolution converter in SourceAssets/generated/desert_succulents.
Run prepare_desert_succulent_maps.py --fetch once for its 4K atlas.
Blender is required only for the other species.
"""

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
CONFIG = Path(__file__).with_name("cover.json")
SOURCE = PROJECT / "SourceAssets" / "polyhaven"
OUT = PROJECT / "SourceAssets" / "prepared"
BLENDER = ["blender", "-b", "--factory-startup", "--python-exit-code", "1", "-P"]


def run(name, command, out_dir):
    started = time.time()
    if out_dir.exists():
        shutil.rmtree(out_dir)  # so variants dropped from the list do not linger
    result = subprocess.run(command, capture_output=True, text=True)
    reports = [json.loads(line[7:]) for line in result.stdout.splitlines() if line.startswith("REPORT ")]
    if result.returncode != 0 or not reports:
        print(f"{name}: FAILED")
        for line in (result.stdout + result.stderr).splitlines()[-12:]:
            print("    " + line[:300])
        return False
    print(f"{name}: {time.time() - started:.0f} s")
    for variant in reports[0]["variants"]:
        size = variant["size_m"]
        print(f"    {variant['name']}: {variant['triangles']} triangles, {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} m")
    return True


def main():
    wanted = set(sys.argv[1:])
    ok = True
    if not wanted or "grass" in wanted:
        out_dir = OUT / "grass"
        ok &= run("grass", BLENDER + [str(PROJECT / "Tools/blender/prepare_grass.py"), "--",
                                      str(SOURCE / "grass_medium_01"), str(out_dir)], out_dir)
    for entry in json.loads(CONFIG.read_text())["cover"]:
        asset_id = entry["id"]
        if wanted and asset_id not in wanted:
            continue
        if asset_id == "cheiridopsis_succulent":
            import prepare_desert_succulents as rosettes
            dest = PROJECT / "SourceAssets/generated/desert_succulents"
            report = rosettes.build(rosettes.SOURCE, dest)
            print(f"{asset_id}: {len(report['variants'])} rooted models")
            continue
        out_dir = OUT / asset_id
        command = BLENDER + [str(PROJECT / "Tools/blender/prepare_model.py"), "--",
                             str(SOURCE / asset_id / f"{asset_id}_1k.gltf"), str(out_dir),
                             "--triangles", str(entry["triangles"]), "--scale", str(entry["scale"])]
        if entry["only"]:
            command += ["--only", entry["only"]]
        ok &= run(asset_id, command, out_dir)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
