#!/usr/bin/env python3
"""Makes background-filled copies of every cut-out foliage texture the game uses.

    python3 Tools/assets/fill_cutouts.py

For the grass, each leafy entry of cover.json and each tree of trees.json, writes
SourceAssets/prepared/filled/<name of the colour texture>.png (see Tools/blender/fill_cutouts.py
for why), and means.json beside them with each one's average leaf colour.
Tools/unreal/build_content.py imports these in place of the scans' own colour textures.
"""

import json
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
ASSETS = Path(__file__).parent
SOURCE = PROJECT / "SourceAssets" / "polyhaven"
GENERATED = PROJECT / "SourceAssets" / "generated" / "trees"
OUT = PROJECT / "SourceAssets" / "prepared" / "filled"


def main():
    # (folder holding textures/, colour file, mask file)
    pairs = [(SOURCE / "grass_medium_01", "grass_medium_01_diff_1k.jpg", "grass_medium_01_alpha_1k.jpg")]
    for entry in json.loads((ASSETS / "cover.json").read_text())["cover"]:
        if entry["alpha"]:
            pairs.append((SOURCE / entry["id"], f"{entry['id']}_diff_1k.jpg", f"{entry['id']}_{entry['alpha']}_1k.jpg"))
    for tree in json.loads((ASSETS / "trees.json").read_text())["trees"]:
        root = GENERATED if tree.get("source") == "generated" else SOURCE
        pairs.append((root / tree["id"], tree["alpha"].replace("_alpha_", "_diff_"), tree["alpha"]))

    arguments = []
    for folder, colour, mask in pairs:
        textures = folder / "textures"
        for name in (colour, mask):
            if not (textures / name).exists():
                print(f"missing {textures / name}; run Tools/assets/fetch_polyhaven.py")
                return 1
        arguments += [str(textures / colour), str(textures / mask), str(OUT / (Path(colour).stem + ".png"))]
    result = subprocess.run(["blender", "-b", "--factory-startup", "--python-exit-code", "1",
                             "-P", str(PROJECT / "Tools/blender/fill_cutouts.py"), "--"] + arguments,
                            capture_output=True, text=True)
    done = [json.loads(line[7:]) for line in result.stdout.splitlines() if line.startswith("FILLED ")]
    if result.returncode != 0 or len(done) != len(pairs):
        for line in (result.stdout + result.stderr).splitlines()[-12:]:
            print("    " + line[:300])
        return 1
    means = {Path(entry["file"]).stem: entry["mean_linear"] for entry in done}
    (OUT / "means.json").write_text(json.dumps(means, indent=2) + "\n")
    print(f"filled {len(done)} textures in {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
