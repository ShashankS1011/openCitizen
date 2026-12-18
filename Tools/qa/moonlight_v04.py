"""Add an isolated v0.4 playtest tile to the existing GPU1 Sunshine library.

Run on GPU1 after verifying the staged game. Dry-run unless --install is given.
Leaves existing entries, profiles, encoder settings and service state alone.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shlex
import tempfile

BUILD = Path("/mnt/ue58/Builds/SpaceGame_v0.4_Linux")
LAUNCHER = Path("/usr/local/bin/launch-spacegame-v01.sh")
CONFIG = Path.home() / ".config/sunshine/apps.json"
NAME = "SpaceGame v0.4 (Meridian NEXT)"
PROFILE = BUILD / "Player"
BOOTS = ("-StartPort=Meridian", "-MeridianNext", "-ArdenGround",
         "-FieldCover=3", "-GrassFraction=1", "-ForestStreamM=4500", "-FullGrassM=158",
         "-rdgasynccompute=0", "-norhithread")


def launch(mode):
    if mode not in (1, 2):
        raise ValueError("Expected a live field mode")
    return shlex.join(["/usr/bin/env", f"SPACEGAME_BUILD_DIR={BUILD}", str(LAUNCHER),
                       "1920", "1080", f"-UserDir={PROFILE}", "-SaveName=space_v04", *BOOTS,
                       f"-ArdenGrassLOD={mode}"])


def update(before, mode):
    """Append one tile, preserving streaming and client settings verbatim as JSON values."""
    data = json.loads(before)
    apps = data["apps"]
    if not isinstance(apps, list) or not all(isinstance(d,dict) and "name" in d for d in apps):
        raise ValueError("Invalid library")
    older = [d for d in apps if d["name"].startswith("SpaceGame v0.3") and
             d.get("cmd","").startswith(str(LAUNCHER)+" 1920 1080")]
    if not older:
        raise ValueError("Expected an existing, configured v0.3 library")
    tile = {"name": NAME, "output": "", "cmd": launch(mode),
            "exclude-global-prep-cmd": False, "elevated": False, "auto-detach": True,
            "wait-all": True}
    existing = [d for d in apps if d["name"] == NAME]
    if existing:
        if existing == [tile]:
            return before
        # Recognize only the exact older generated commands. A custom
        # launch profile still belongs to the player.
        known = [launch(3-mode)]
        known.extend(launch(m).replace("-ArdenGround ", "-ArdenGround -ArdenBand=5 ") for m in (1,2))
        if len(existing)!=1 or existing[0] not in [dict(tile, cmd=cmd) for cmd in known]:
            raise ValueError("The tile already exists with custom settings")
        existing[0]["cmd"] = tile["cmd"]
    else:
        apps.append(tile)
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def install(path, before, after):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular Sunshine library")
    backup = path.with_name("apps.before-v04-" + sha256(before).hexdigest()[:16] + ".json")
    if not backup.exists():
        with backup.open("xb") as f:
            f.write(before)
            f.flush()
            os.fsync(f.fileno())
    if backup.read_bytes()!=before:
        raise RuntimeError("Library backup did not verify")
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".v04-", delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(after)
            f.flush()
            os.fsync(f.fileno())
            os.fchmod(f.fileno(), path.stat().st_mode & 0o777)
            if path.read_bytes()!=before or tmp.read_bytes()!=after:
                raise RuntimeError("Concurrent edit or short write")
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
    if path.read_bytes()!=after:
        raise RuntimeError(f"Library changed. Backup is {backup}")
    return backup


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--field-mode", type=int, choices=(1,2), required=True)
    args.add_argument("--install", action="store_true")
    opts = args.parse_args()
    before = CONFIG.read_bytes()
    after = update(before, opts.field_mode)
    print(launch(opts.field_mode))
    for component in (BUILD/"Linux/SpaceGame/Binaries/Linux/SpaceGame", LAUNCHER):
        if not component.is_file() or not os.access(component,os.X_OK):
            raise RuntimeError(str(component))
    if "SPACEGAME_BUILD_DIR" not in LAUNCHER.read_text():
        raise RuntimeError("Unexpected launcher")
    if opts.install:
        PROFILE.mkdir(exist_ok=True)
        if after != before:
            print("Saved previous library", install(CONFIG, before, after))
        print("Verified",NAME)
    else:
        print("Dry run", "already installed" if before==after else "ready")


if __name__=="__main__":
    main()

