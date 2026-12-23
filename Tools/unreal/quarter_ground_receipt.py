"""Check the ten paired Meridian street replacements before importing.

This module also runs in Unreal's Python environment. The pin covers both
kit manifests and each individual source and output file, independently of
the location of the supplied stage. Never take a new pin from the stage.
"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path


RECEIPT = "meridian_quarter_ground.json"
SHA256 = "ff5033dde8952b39cf97748c80790a5d483b7ac1e9e2d548556b4f0df292ec83"


def read_receipt(path: Path) -> dict:
    data = path.read_bytes()
    if sha256(data).hexdigest() != SHA256:
        raise ValueError(f"Unapproved Meridian ground receipt: {path}")
    return json.loads(data)


def _check_file(path, expected):
    digest = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise ValueError(f"Changed Meridian ground mesh: {path}")


def checked_kits(source, receipt, *, allow_original=False):
    """Read only the two manifests and ten pairs needed from loc_kit.

    A rebuild may use a complete archived or installed parent. Never mix
    generations, particularly between chunk 17 and the Tern House copy.
    The importer accepts only the fitted state.
    """
    docs = {}
    generation = None
    for kit, spec in receipt["manifests"].items():
        path = source / kit / spec["name"]
        data = path.read_bytes()
        actual = sha256(data).hexdigest()
        if actual == spec["sha256"]:
            state = "fitted"
        elif allow_original and actual == spec["base"]:
            state = "original"
        else:
            raise ValueError(f"Unexpected Meridian ground manifest: {path}")
        if generation is not None and generation != state:
            raise ValueError("Mixed Meridian ground and guesthouse generations")
        generation = state
        docs[kit] = json.loads(data)
    for row in receipt["parts"]:
        expected = row["base"] if generation == "original" else row
        for suffix, key in ((".glb", "visual"), ("_c.glb", "collision")):
            _check_file(source / row["kit"] / (row["id"] + suffix), expected[key])
    return docs


def validate(source: Path) -> list[dict]:
    """Return the approved part rows only after verifying the entire stage."""
    source = Path(source)
    receipt = read_receipt(source / RECEIPT)
    checked_kits(source, receipt)
    return receipt["parts"]
