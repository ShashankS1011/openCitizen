"""Compile only the optional, static Meridian NEXT viaduct dressings."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from ..chunk_mesh import _GLB
from ..civic.finish import dressed
from ..walkin_survey import ROOT
from ....world.orbital_decks.parts import PALETTE
from . import crossheads, fabrication, flutes, foundry, keel, survey

KIT = ROOT / "SourceAssets/generated/loc_kit/meridian_viaduct"
LAYER = ROOT / "Content/Places/meridian_next_viaduct_v1.json"
SCHEMA = "meridian_viaduct_v1"
MANIFEST = "meridian_viaduct.json"
FOLDER = "/Game/Art/Modular/MeridianViaduct"


def frames(line):
    """Give the long spans expansion joints at natural structural intervals.
    The actual Y branches, not the nominal regular pitch, locate bearings.
    """
    samples = line.samples
    end = len(samples) - 1
    seats = [i for i in np.flatnonzero(samples[:-1, 7]) if not samples[i, 4]]
    cuts = sorted(set([0, end, *seats]))
    for i in seats:
        formal = line.name.startswith("E1_") or min(abs(x) for x in samples[i, :2]) < 265.0
        yield i, "crown" if formal else "seat"

    if not line.closed:
        yield 0, "return"
        yield end, "return"
    ordinal = 0
    for a, b in zip(cuts, cuts[1:]):
        length = b - a
        if length < 4:
            continue
        n = max(2, int(round(length / 4.0)))
        for j in range(1, n):
            index = a + int(round(j * length / n))
            if index in (a, b):
                raise ValueError("Web on a bearing")
            if abs(j - n * 0.5) < 0.5 or (n > 2 and (j + 1) % 3 == 0):
                marker = samples[index, 4] or (ordinal % 3 == 0 and line.name.startswith(("E1_", "E3_")))
                kind = "court" if marker else "breather"
                ordinal += 1
            else:
                kind = "band"
            yield index, kind


def placements():
    lines, origins = survey.collect()
    for key in survey.TILES:
        yield f"skin{key:02d}", (*origins[key], 0.0), 0.0
    for line in lines:
        for i, kind in frames(line):
            x, y, z, _, _, tx, ty, pier = line.samples[i]
            if kind == "return" and i == 0:
                tx, ty = -tx, -ty
            yaw = math.degrees(math.atan2(ty, tx))
            pitch = 0.0 if pier or kind == "return" else line.pitch(i)
            yield kind, (x, y, z, round(yaw, 6)), round(pitch, 6)

    yield "corridor", (*crossheads.ORIGIN, 0.0), 0.0
    for bridge in foundry.BRIDGES:
        yield bridge.name, (*bridge.origin, 0.0), 0.0


def layer():
    names = (
        [f"skin{key:02d}" for key in survey.TILES]
        + list(fabrication.MODULES)
        + ["corridor", *(bridge.name for bridge in foundry.BRIDGES)]
    )
    tags = [f"hv37_{name}" for name in names]
    rows, slopes = [], []
    for name, site, pitch in placements():
        rows.append([names.index(name), 0, *site])
        slopes.append(pitch)
    return dict(
        schema=SCHEMA,
        blocks=[f"{FOLDER}/SM_{id}.SM_{id}" for id in tags],
        block_part_ids=tags,
        required=[],
        instances=rows,
        slopes=slopes,
    )


def fingerprint(lines, rows, slopes):
    """Runtime guard for the matched geometry, independent of JSON whitespace.
    Deck positions are published at millimetre precision, rotations at
    microdegrees. Mixing integer words gives stable results in UE and Python.
    """
    digest = 0xCBF29CE484222325

    def word(value):
        nonlocal digest
        digest = ((digest ^ (round(value) & 0xFFFFFFFF)) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF

    for line in lines:
        word(len(line["track"]))
        word(int(line["closed"]))
        for point in line["track"]:
            for v in point:
                word(v * 1000.0)
    for row, slope in zip(rows, slopes, strict=True):
        word(row[0])
        for v in row[2:5]:
            word(v * 1000.0)
        word(row[5] * 1.0e6)
        word(slope * 1.0e6)
    return digest


def write_visual(chart, directory):
    pid = chart.doc["nodes"][0]["name"]
    path = directory / f"{pid}.glb"
    chart.write(path)
    triangles = (
        sum(chart.doc["accessors"][p["indices"]]["count"] for p in chart.doc["meshes"][0]["primitives"]) // 3
    )
    return dict(
        id=pid,
        materials=[m["name"] for m in chart.doc["materials"]],
        triangles=triangles,
        glass=False,
        moving=False,
        signature=sha256(path.read_bytes()).hexdigest(),
    )


def compile_kit(directory=KIT):
    directory.mkdir(parents=True, exist_ok=True)
    palette = tuple(PALETTE.values())
    parts = []
    lines, origins = survey.collect()
    shell = keel.tiles(lines, origins)
    flutes.add(shell, origins)
    for tile, slots in sorted(shell.items()):
        mesh = _GLB(f"hv37_skin{tile:02d}")
        for index, faces in sorted(slots.items()):
            keel.add_to(mesh, faces, palette[index])
        parts.append(write_visual(mesh, directory))

    parts_frame = {name: fabrication.form(name) for name in fabrication.MODULES}
    parts_frame["corridor"] = crossheads.form()
    for span in foundry.BRIDGES:
        parts_frame[span.name] = foundry.form(span)
    for name, form in parts_frame.items():
        mesh = _GLB(f"hv37_{name}")
        for (index, solid), t in sorted(form.mesh.triangles().items()):
            if solid:
                raise ValueError("A trimming would add physical collision")
            dressed(mesh, t, palette[index])
        parts.append(write_visual(mesh, directory))
    bundle = dict(schema=SCHEMA, folder=FOLDER, parts=parts)
    (directory / MANIFEST).write_text(json.dumps(bundle, indent=2, allow_nan=False) + "\n")
    return parts


def publish(directory=KIT, target=LAYER):
    parts = compile_kit(directory)
    data = layer()
    if [p["id"] for p in parts] != data["block_part_ids"]:
        raise ValueError("Kit order differs from placement records")
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")
    lines = json.loads(survey.BASE.read_text())["high_line"]["lines"]
    print("Survey key", hex(fingerprint(lines, data["instances"], data["slopes"])))
    print(
        "Viaduct",
        len(parts),
        "visuals,",
        sum(p["triangles"] for p in parts),
        "unique triangles,",
        len(data["instances"]),
        "placements",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=KIT)
    parser.add_argument("--layer", type=Path, default=LAYER)
    args = parser.parse_args()
    publish(args.out, args.layer)
