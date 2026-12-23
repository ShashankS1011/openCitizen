"""Manufacture only the additional trades. Input legacy assets are read-only."""

import argparse
import gc
from hashlib import sha256
import json
from pathlib import Path

from ..tenants50.publish import emit as paired
from . import catalogue as cat
from .kit import build


def emit(spec, directory):
    """Reuse the tenant UV, vertex weathering and collision pipeline."""
    row = paired(build(spec["id"]), spec["id"], directory)
    return dict(row, path=spec["path"], family=spec["family"])


def encode(data):
    return (json.dumps(data, allow_nan=False, indent=2) + "\n").encode("utf-8")


def index(directory, rows):
    if [r["id"] for r in rows] != [r["id"] for r in cat.pieces()]:
        raise ValueError("Unexpected trade order")
    book = encode(cat.inventory(rows))
    (directory / "inventory.json").write_bytes(book)
    (directory / cat.MANIFEST).write_bytes(
        encode(
            dict(schema=cat.SCHEMA, folder=cat.FOLDER, inventory_sha256=sha256(book).hexdigest(), parts=rows)
        )
    )


def generate(directory):
    if directory.exists() and any(directory.iterdir()):
        raise ValueError("Publish to an empty folder")
    directory.mkdir(parents=True, exist_ok=True)
    rows = []
    for spec in cat.pieces():
        rows.append(emit(spec, directory))
        gc.collect()
    index(directory, rows)
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    rows = generate(cli.parse_args().output)
    print(len(rows), "trades", sum(q["triangles"] for q in rows), "visual triangles")
