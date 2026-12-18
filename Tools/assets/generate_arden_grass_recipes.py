#!/usr/bin/env python3
"""Generate the engine-independent FullField plant transform table."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve()
ROOT = next(p for p in HERE.parents if (p / "Tools/assets/arden_fullfield.py").is_file())
sys.path.insert(0, str(ROOT / "Tools/assets"))
import arden_fullfield as field

OUTPUT = HERE.parents[2] / "Source/PlanetCore/Private/Core/PlanetGrassRootData.inl"

# Original VarA Y spans, measured as float32 max(y)-min(y), in metres.
# Pair each with the input hash from the FullField contract. A new scan must
# provide fresh measurements. --manifest also checks the actual GLB build.
SCANS = {
    "WildGrassVlkhcbxia": ("5b7167c28348c469d9bdf7012803be3e5dc9578cf125f8181117ad58411474a4", 0.40111052989959717),
    "RoughMeadowGrassSkfjj": ("f94012fad70a1adeac0a8e517650d91c3b28818c58345796e3440c69f9475380", 1.2511179447174072),
    "WildGrassVczndjqja": ("8c323e4f5f08c7aed2cabd2c98384182731bddb4ed656d719c3a43fae3d5e8c8", 0.8860742449760437),
}


def plants():
    for key, (sha, height) in SCANS.items():
        if field.SCANS[key][5] != sha:
            raise ValueError(f"Check the updated source height for {key}")
        full = field.placements(key, 8, height)
        for level, count in enumerate(field.COUNTS, 1):
            sizes = (8 * level, count - 9 * level, level)
            selected = []
            for layer, size in zip((10, 11, 12), sizes):
                selected.extend([p for p in full if p["layer"] == layer][:size])
            if selected != field.placements(key, level, height):
                raise ValueError(f"Root prefixes changed for {key} D{level}")
            yield key, level, selected


def check_manifest(path, records):
    data = json.loads(path.read_text())
    patches = {(row["key"], row["level"]): row for row in data["patches"]}
    if len(patches) != len(records):
        raise ValueError("Supply the complete FullField manifest")
    for key, level, expected in records:
        record = patches[key, level]
        source = record["sources"][0]
        if (source["sha256"], source["height_m"]) != SCANS[key] or record["placements"] != expected:
            raise ValueError(f"Manifest mismatch in {key} D{level}")


def literal(value):
    if not math.isfinite(value):
        raise ValueError("Invalid plant transform")
    scalar = struct.unpack("<f", struct.pack("<f", value))[0]
    text = format(scalar, ".9g")
    if "." not in text and "e" not in text:
        text += ".0"
    return text + "f"


def header(records):
    yield "// Generated from Tools/assets/arden_fullfield.py by generate_arden_grass_recipes.py."
    yield "// Right-handed XYZ metres. The D8 layer prefixes cover all 24 meshes."
    yield "constexpr PageRoot fullFieldPlants[3][97] = {"
    for key, level, rows in records:
        if level != 8:
            continue
        yield "    { // " + key
        ranks = [0, 0, 0]
        for p in rows:
            x, y, z = p["anchor_m"]
            location = ", ".join(map(literal, (x, -z, y)))
            shape = ", ".join(map(literal, (-p["yaw_rad"], p["lateral"], p["upright"])))
            layer = p["layer"]
            yield f"        {{{{{location}}}, {shape}, {layer}, {ranks[layer - 10]}}},"
            ranks[layer - 10] += 1
        if ranks != [64, 25, 8]:
            raise ValueError(f"Unsupported FullField layout {ranks}")
        yield "    },"
    yield "};"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="Fail if the generated table is stale")
    cli.add_argument("--manifest", type=Path, help="Check the full build_arden_fullfield.py manifest")
    cli.add_argument("--output", type=Path, default=OUTPUT)
    args = cli.parse_args()
    records = list(plants())
    if args.manifest:
        check_manifest(args.manifest, records)
    content = "\n".join(header(records)) + "\n"
    if args.check:
        if args.output.read_text() != content:
            raise SystemExit(f"Stale recipe table at {args.output}")
    else:
        args.output.parent.mkdir(exist_ok=True, parents=True)
        args.output.write_text(content)
    print(f"{len(records)} FullField recipes, {sum(len(p) for _, _, p in records)} root transforms, 291 unique")


if __name__ == "__main__":
    main()
