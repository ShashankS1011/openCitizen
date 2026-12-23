"""Imports building blocks again whose models changed, and nothing else: no materials, no places.

  import_blocks_only.py FILE    (FILE: one block name a line)
"""
from __future__ import annotations

from pathlib import Path
import sys

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_content import build_blocks


def main():
    names = Path(sys.argv[1]).read_text().split()
    build_blocks(selected=names)
    missing = [n for n in names if not unreal.EditorAssetLibrary.does_asset_exist(f"/Game/Blocks/SM_{n}")]
    if missing:
        raise RuntimeError(f"Blocks lost on the way: {missing}")
    unreal.log(f"[blocks] {len(names)} looked at")


if __name__ == "__main__":
    main()
