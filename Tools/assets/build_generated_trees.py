#!/usr/bin/env python3
"""Grows the tree species in tree_species.json with Blender and the Sapling Tree Gen add-on.

    python3 Tools/assets/build_generated_trees.py [species_id ...]

Writes each species to SourceAssets/generated/trees/<id> in the same shape as a scanned tree,
ready for Tools/assets/build_trees.py (which reads its settings from trees.json, where grown
species are marked "source": "generated").

Sapling is a free add-on that does not come with Blender. It is downloaded once from Blender's
extensions site and installed into a Blender profile inside the project
(Intermediate/blender_user), so the user's own Blender set-up is not touched.
"""

import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
CONFIG = Path(__file__).with_name("tree_species.json")
OUT = PROJECT / "SourceAssets" / "generated" / "trees"
PROFILE = PROJECT / "Intermediate" / "blender_user"
SAPLING_SHA256 = "65a1ae7ab3a73a675a2de7370e27a6186e889f2e396fd27af0a44666bc3b9a9a"
SAPLING_URL = f"https://extensions.blender.org/download/sha256:{SAPLING_SHA256}/add-on-sapling-tree-gen-v1.0.0.zip"


def ensure_sapling(environment):
    if (PROFILE / "extensions" / "user_default" / "sapling_tree_gen").exists():
        return True
    archive = PROJECT / "Intermediate" / "downloads" / "sapling.zip"
    archive.parent.mkdir(parents=True, exist_ok=True)
    if not archive.exists():
        request = urllib.request.Request(SAPLING_URL, headers={"User-Agent": "space-game-tools"})
        with urllib.request.urlopen(request, timeout=120) as response:
            archive.write_bytes(response.read())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SAPLING_SHA256:
        print(f"{archive} is not the expected file; delete it and run again")
        return False
    result = subprocess.run(["blender", "-b", "--command", "extension", "install-file", "-r", "user_default", "--enable", str(archive)],
                            capture_output=True, text=True, env=environment)
    if result.returncode != 0:
        print((result.stdout + result.stderr)[-600:])
        return False
    return True


def main():
    wanted = set(sys.argv[1:])
    environment = dict(os.environ, BLENDER_USER_RESOURCES=str(PROFILE))
    PROFILE.mkdir(parents=True, exist_ok=True)
    if not ensure_sapling(environment):
        return 1
    failed = []
    for species in json.loads(CONFIG.read_text())["species"]:
        tree_id = species["id"]
        if wanted and tree_id not in wanted:
            continue
        started = time.time()
        result = subprocess.run(["blender", "-b", "--python-exit-code", "1", "-P", str(PROJECT / "Tools/blender/make_tree.py"), "--",
                                 str(CONFIG), tree_id, str(OUT / tree_id)], capture_output=True, text=True, env=environment)
        grown = [line for line in result.stdout.splitlines() if line.startswith("GROWN ")]
        if result.returncode != 0 or not grown:
            failed.append(tree_id)
            print(f"{tree_id}: FAILED")
            for line in (result.stdout + result.stderr).splitlines()[-12:]:
                print("    " + line[:300])
            continue
        print(f"{tree_id}: {time.time() - started:.0f} s")
        for line in grown:
            print("    " + line[6:])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
