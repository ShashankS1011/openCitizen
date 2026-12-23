"""Install the additional walk-in trades and closed service bays after Night Lane.

Ordinary Python checks the exported visual and collision pairs. In Unreal,
use the same Nanite visual and exact collision settings as the Foundry shops,
in a separate package with its own source stamp.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from . import import_meridian_tenants as base
else:
    sys.path.insert(0, str(HERE))
    import import_meridian_tenants as base

_spec = importlib.util.spec_from_file_location(
    "trade_contract", HERE.parent / "sites/city_gen_v2/trades/catalogue.py"
)
cat = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cat)
SOURCE = Path(
    os.environ.get("MERIDIAN_TRADES_SOURCE") or HERE.parents[1] / "SourceAssets/generated/loc_kit" / cat.KIT
)
STAMP = "trades-v1"
LABEL = "MeridianTrades"
ENTRIES = {r["id"]: r for r in cat.pieces()}


def validate(source=SOURCE, inventory=None):
    return base.validate_shops(source, inventory, cat, ENTRIES)


def preflight(ue, rows):
    base.preflight(ue, rows, stamp=STAMP)


def verify_installed(ue, rows):
    base.verify_installed(ue, rows, stamp=STAMP, label=LABEL)


def run_editor(ue):
    rows = validate()
    preflight(ue, rows)
    base.import_kit(ue, rows, SOURCE, cat.FOLDER, STAMP, LABEL)
    verify_installed(ue, rows)


if __name__ == "__main__":
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=SOURCE)
        parser.add_argument(
            "--materials", type=Path, help="Available UE material names or paths, one per line"
        )
        args = parser.parse_args()
        stock = (
            {Path(s.strip()).stem for s in args.materials.read_text().splitlines()}
            if args.materials
            else None
        )
        data = validate(args.source, stock)
        print(LABEL, len(data), "body pairs", sum(q["triangles"] for q in data), "visual triangles")
    else:
        run_editor(unreal)
