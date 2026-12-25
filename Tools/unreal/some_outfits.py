"""A few outfits again, near ones and distant figures: the roles stand in logs/look/some_outfits.txt, separated by commas."""
import os
from pathlib import Path
import runpy

ROLES = (Path(__file__).resolve().parents[2] / "logs/look/some_outfits.txt").read_text(encoding="utf8").strip()
if not ROLES:
    raise RuntimeError("no roles asked for")
for name, wish in (("import_orbital_workwear.py", "SPACEGAME_ORBITAL_ROLES"), ("import_street_wear.py", "SPACEGAME_STREET_ROLES")):
    before = os.environ.get(wish)
    os.environ[wish] = ROLES
    try:
        runpy.run_path(str(Path(__file__).resolve().with_name(name)), run_name="__main__")
    finally:
        if before is None:
            del os.environ[wish]
        else:
            os.environ[wish] = before
