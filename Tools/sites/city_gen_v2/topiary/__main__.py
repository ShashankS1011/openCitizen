"""Regrow the seven planted street modules without modifying their source kits."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ....unreal import meridian_topiary_receipt as receipt
from ..nursery import charts
from . import graft


def export(output, kits, sources, nursery=None):
    receipt.check_sources(kits)
    if nursery is not None:
        receipt.check_nursery(nursery)
    inputs = {
        f"{name}/{tag}": receipt.sha(charts.tissue(sources, i, tag))
        for i, name in enumerate(charts.SOURCES)
        for tag in ("mask", *charts.MAPS.values())
    }
    if receipt.digest(inputs) != receipt.SCANS:
        raise ValueError("The source scans do not match the installed Nursery atlas")
    output.mkdir(parents=True, exist_ok=True)
    rows = [
        graft.export(output, k, i, kits, sources) for k, h in receipt.KINDS.items() for i in range(h.count)
    ]
    data = dict(schema=receipt.SCHEMA, atlas=receipt.ATLAS, scans=receipt.SCANS, parts=rows)
    (output / receipt.MANIFEST).write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    return receipt.validate(output)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--kits", type=Path, default=Path("SourceAssets/generated/loc_kit"))
    cli.add_argument("--sources", type=Path, default=Path("SourceAssets/polyhaven"))
    cli.add_argument("--nursery", type=Path, help="Also check the matching Meridian Nursery delivery")
    args = cli.parse_args()
    rows = export(args.output, args.kits, args.sources, args.nursery)
    for row in rows:
        print(row["id"], row["triangles"], row["signature"][:12])


if __name__ == "__main__":
    main()
