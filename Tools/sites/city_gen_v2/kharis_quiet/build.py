"""Build the quiet signs of Mos Karris. Run as a module, see kharis_type.build.

The old plates are cut from the same hosts and the same brackets are fitted. Only
the letters and figures are drawn differently, see frieze.
"""

from __future__ import annotations

import argparse
from contextlib import ExitStack
import json
from pathlib import Path
from unittest.mock import patch

from ..kharis_type import build as old, caravan, guild, metalwork as metal, rainwork, stallcraft, tokens, wayfinding
from . import frieze, loose

FOLDER = "/Game/Art/Modular/KharisQuiet"
SCHEMA = "mos_karran_quiet_v1"
DOC = "kharis_quiet_manifest.json"


def quiet():
    """While this is open no caller can set a letter."""
    ctx = ExitStack()
    for m in (caravan, rainwork, stallcraft, tokens, wayfinding):
        for name in ("title", "letter"):
            if hasattr(m, name):
                ctx.enter_context(patch.object(m, name, getattr(frieze, name)))
    # Words written straight onto a board, which the lettering kit left alone.
    ctx.enter_context(patch.object(guild, "house", loose.house))
    ctx.enter_context(patch.object(guild, "relief", loose.relief))
    for name, value in (("FOLDER", FOLDER), ("SCHEMA", SCHEMA), ("DOC", DOC)):
        ctx.enter_context(patch.object(metal, name, value))
    return ctx


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--directory", type=Path, default=metal.ROOT / metal.SOURCE / "kharis_quiet")
    cli.add_argument("--base", type=Path, default=metal.ROOT)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    with quiet():
        parts = old.build(args.directory, base=args.base, check=args.check)
    print(f"{len(parts)} meshes, {sum(p['triangles'] for p in parts):,} triangles, {sum(p['art'] for p in parts):,} of them new")


if __name__ == "__main__":
    main()
