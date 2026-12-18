#!/usr/bin/env python3
"""Add separate v0.4 campaigns to the existing Sunshine launcher.

Run on the streaming workstation as the account that runs Sunshine.
Default is a dry run. Existing apps, defaults and controller settings stay put.
"""

import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import tempfile

ARCHIVE = Path("/mnt/ue58/Builds/SpaceGame_v0.4_Linux")
LAUNCH = Path("/usr/local/bin/launch-spacegame-v01.sh")
APP_LIST = Path.home()/".config/sunshine/apps.json"

# All four campaigns share the new world, with independent progress.
CAMPAIGNS = (
    ("Meridian NEXT", "next", "Meridian"),
    ("Mos Karris", "karris", "MosKarris"),
    ("Valehaven", "valehaven", None),
    ("Highport", "highport", "Highport"),
)


def tiles():
    for title, slot, port in CAMPAIGNS:
        args = ["/usr/bin/env", f"SPACEGAME_BUILD_DIR={ARCHIVE}", str(LAUNCH), "1920", "1080",
                "-MeridianNext", "-MeridianStreetcars", "-StarlingPost", "-MeridianArcades",
                "-MeridianStreets",
                # Only the T4 preview host. Serialize RDG on Vulkan while
                # investigating intermittent device loss on travel to sea.
                "-rdgasynccompute=0", f"-SaveName={slot}"]
        if port:
            args.append(f"-StartPort={port}")
        yield {"name": f"SpaceGame v0.4 - {title}", "output": "", "cmd": shlex.join(args),
               "exclude-global-prep-cmd": False, "elevated": False, "auto-detach": True,
               "wait-all": True}


def add_previews(config):
    apps = config["apps"]
    if not isinstance(apps, list):
        raise ValueError("Sunshine app list missing")
    additions = []
    for tile in tiles():
        found = [a for a in apps if a.get("name") == tile["name"]]
        if not found:
            additions.append(tile)
        elif len(found) > 1 or found[0].get("cmd") != tile["cmd"]:
            raise ValueError(f"Existing tile uses a different launch command for {tile['name']}")
    apps.extend(additions)
    return additions


def install(path, apply):
    original = path.read_bytes()
    config = json.loads(original)
    additions = add_previews(config)
    if not apply or not additions:
        return additions
    # Install atomically and preserve the original, including whitespace.
    backup = path.with_name("apps.before-spacegame-v04.json")
    if not backup.exists():
        with backup.open("xb") as output:
            output.write(original)
        shutil.copymode(path, backup)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
        temp = Path(output.name)
    try:
        temp.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n")
        shutil.copymode(path, temp)
        if path.read_bytes() != original:
            raise RuntimeError("Sunshine settings changed during update")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
    return additions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true")
    args = parser.parse_args()
    for f in (LAUNCH, ARCHIVE/"Linux/SpaceGame/Binaries/Linux/SpaceGame"):
        if not f.is_file() or not os.access(f, os.X_OK):
            parser.error(f"Missing executable {f}")
    if "SPACEGAME_BUILD_DIR" not in LAUNCH.read_text():
        parser.error("The host launcher has no archive override")
    for item in install(APP_LIST, args.install):
        print("Added" if args.install else "Would add", item["name"], item["cmd"])


if __name__ == "__main__":
    main()
