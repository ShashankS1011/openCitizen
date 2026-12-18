#!/usr/bin/env python3
"""Runs Tools/blender/prepare_tree.py for every tree in trees.json.

    python3 Tools/assets/build_trees.py [tree_id ...]

Reads the scans from SourceAssets/polyhaven and writes game-ready levels of detail, a preview
picture and a report to SourceAssets/prepared/<id>_lods. Blender must be on the PATH.
"""

import json
import subprocess
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
CONFIG = Path(__file__).with_name("trees.json")
SOURCES = {"polyhaven": PROJECT / "SourceAssets" / "polyhaven", "generated": PROJECT / "SourceAssets" / "generated" / "trees"}
OUT = PROJECT / "SourceAssets" / "prepared"


def main():
    wanted = set(sys.argv[1:])
    trees = [t for t in json.loads(CONFIG.read_text())["trees"] if not wanted or t["id"] in wanted]
    failed = []
    for tree in trees:
        tree_id = tree["id"]
        SOURCE = SOURCES[tree.get("source", "polyhaven")]
        started = time.time()
        command = [
            "blender", "-b", "--factory-startup", "--python-exit-code", "1",
            "-P", str(PROJECT / "Tools/blender/prepare_tree.py"), "--",
            str(SOURCE / tree_id / f"{tree_id}_1k.gltf"), str(OUT / f"{tree_id}_lods"),
            "--alpha", str(SOURCE / tree_id / "textures" / tree["alpha"]),
            "--foliage", tree["foliage"], "--trunk", tree["trunk"],
            "--cards", tree["cards"], "--card-max-triangles", str(tree["card_max_triangles"]),
            "--card-triangles", str(tree["card_triangles"]), "--trunk-triangles", tree["trunk_triangles"],
            "--branch-share", tree["branch_share"], "--wood", tree["wood"], "--scale", str(tree["scale"]),
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        variants = [json.loads(line[8:]) for line in result.stdout.splitlines() if line.startswith("VARIANT ")]
        if result.returncode != 0 or not variants:
            failed.append(tree_id)
            print(f"{tree_id}: FAILED")
            for line in (result.stdout + result.stderr).splitlines()[-12:]:
                print("    " + line[:300])
            continue
        print(f"{tree_id}: {time.time() - started:.0f} s")
        for variant in variants:
            sizes = ", ".join(f"{level['triangles']}" for level in variant["levels"])
            print(f"    {variant['name']}: {variant['source_triangles']} source triangles, {variant['source_cards']} cards, "
                  f"{variant['size_m'][0]:.1f} x {variant['size_m'][1]:.1f} x {variant['size_m'][2]:.1f} m -> levels {sizes}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
