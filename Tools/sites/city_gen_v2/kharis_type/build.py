"""Build the add-on for Mos Karris, retaining every old donor as a fallback.

Run as a module. --check compares one mesh at a time so no second copy of
the kit is needed. Only the output directory is written in build mode.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from . import caravan, crossings, guild, metalwork as metal, offcuts as cuts, stallcraft, tokens


def originals(base):
    # A silent re-export in one of these old libraries could move the mounts
    # or leave behind half a panel. Verify the complete set before writing.
    for key in metal.signatures():
        metal.pinned(base, key)


def records(base):
    yield "cart", None, cuts.bare(base, cuts.CART)
    for i, (key, *_) in enumerate(caravan.SERVICE):
        yield key, caravan.cart(i), None
    shade = cuts.bare(base, cuts.SHADE)
    yield "crossing", crossings.crossing(shade), shade
    yield "stand", None, cuts.bare(base, cuts.STAND)
    yield "dates", stallcraft.dates(), cuts.bare(base, cuts.DATES)
    yield "salvage", stallcraft.salvage(), cuts.bare(base, cuts.SALVAGE)
    yield "pylon", crossings.pylon(), cuts.bare(base, cuts.PYLON)
    yield "kiosk", stallcraft.kiosk(), cuts.bare(base, cuts.KIOSK)
    yield "rates", tokens.rates(), cuts.bare(base, cuts.ORDERS)
    for key in guild.SURVEY:
        yield key.removeprefix("rh01_"), guild.relief(key), guild.house(base, key)


def manifest(parts):
    return dict(schema=metal.SCHEMA, folder=metal.FOLDER, parts=parts)


def build(directory, *, base=metal.ROOT, check=False):
    originals(base)
    parts = []
    directory = Path(directory)
    if check:
        existing = json.loads((directory / metal.DOC).read_text())
    for key, art, h in records(base):
        if check:
            with TemporaryDirectory() as tmp:
                record = metal.publish(Path(tmp), key, art, h)
            f = directory / (record["id"] + ".glb")
            if sha256(f.read_bytes()).hexdigest() != record["signature"]:
                raise ValueError("Stale or changed artwork " + str(f))
        else:
            record = metal.publish(directory, key, art, h)
        parts.append(record)
    doc = manifest(parts)
    if check:
        if existing != doc:
            raise ValueError("Stale Mos Karris type catalogue")
    else:
        (directory / metal.DOC).write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")
    return parts


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--directory", "--kit", type=Path, default=metal.ROOT / metal.SOURCE / "kharis_type")
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = build(args.directory, check=args.check)
    print(
        f"{len(result)} meshes. Removed {sum(sum(p.get('removed', [])) for p in result):,} triangles. "
        f"Cast {sum(p['art'] for p in result):,}. Output {args.directory}"
    )


if __name__ == "__main__":
    main()
