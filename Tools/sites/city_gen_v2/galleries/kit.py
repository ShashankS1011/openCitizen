"""Fit the optional Meridian NEXT canal and west court layer.

Build with python3 -m Tools.sites.city_gen_v2.galleries.kit. Source poses
refer to the original Meridian NEXT report. The published layer never edits
that report. All coordinates are site-local, in right-handed metres.
"""

from __future__ import annotations

from hashlib import sha256
from math import sin, cos, radians
from pathlib import Path
import argparse
import json

from ..walkin_survey import ROOT
from ..civic.finish import dressed, finish, _GLB
from . import (
    basins,
    blooms,
    boxes,
    dial,
    east,
    exchange,
    letter,
    olives,
    quay,
    rain,
    ripples,
    shapes,
    threshold,
    west,
)

KIT = ROOT / "SourceAssets/generated/loc_kit/meridian_galleries"
LAYER = ROOT / "Content/Places/meridian_next_galleries_v1.json"
REPORT = ROOT / "Content/Places/meridian_next_v2.json"
FOLDER = "/Game/Art/Modular/MeridianGalleries"
MANIFEST = "meridian_galleries.json"
SCHEMA = "meridian_galleries_v1"

# The distance is measured from the building pivot to the outside face.
# These six wall segments are blank or recessed. The other two buildings
# along the same canal have full-height windows and are deliberately skipped.
WALLS = {
    "helix": (50683, 8.0, east.helix),
    "oriel": (50685, 8.0, east.oriel),
    "watch": (50686, 9.0, east.watch),
    "loft": (50645, 8.0, west.loft),
    "folio": (50647, 9.0, west.folio),
    "basin": (50648, 8.0, west.basin),
}
SOLID = {k: shape.build for k, shape in (*basins.BASINS, *threshold.APRONS)}
SOLID["tray"] = olives.tray
SOLID["rill"] = ripples.SHORT.build
SOLID["run"] = ripples.LONG.build
SOLID["tide"] = quay.build
TRIM = {
    "rain": rain.build,
    "root": olives.root,
    "dial": dial.build,
    "post": letter.build,
}
KINDS = (*SOLID, *TRIM, *WALLS, *blooms.SPECIES)
PARENTS = {14, 17, 59729, *olives.ROUND, *olives.SQUARE, *(w[0] for w in WALLS.values()), *exchange.REFIT}
SURVEY = "5ed2c4ec86bf1e8f641c601687b8f90a25f095ae754ff48912458375b0dfda1d"


def id_for(name):
    if name not in KINDS:
        raise KeyError(name)
    return ("mg39_" if name in SOLID else "mg39_v_") + name


def model(name):
    if name in blooms.SPECIES:
        return blooms.Garden(name)
    m = shapes.new()
    if name in WALLS:
        _, rear, build = WALLS[name]
        frame = m.moved(y=rear, yaw=180.0).elevation()
        build(frame)
        for box in boxes.PLANTERS.get(name, ()):
            box.build(frame)
    else:
        (TRIM[name] if name in TRIM else SOLID[name])(m)
    return m


def mounts(base):
    items = []
    for host in sorted(PARENTS):
        block, palette, *before = base["instances"][host]
        part = base["block_part_ids"][block]
        items.append(dict(host=host, part=part, before=before, after=list(exchange.REFIT.get(host, ()))))
    return items


def signature(anchors):
    # Changing one of the original surfaces should require a new survey.
    data = [[a["host"], a["part"], a["before"]] for a in anchors]
    return sha256(json.dumps(data, separators=(",", ":")).encode("ascii")).hexdigest()


def positions(raw):
    for name, (host, plane, _) in WALLS.items():
        x, y, z, yaw = raw[host][2:6]
        yield name, (x, y, z, yaw), 1.0
        c, s = cos(radians(yaw)), sin(radians(yaw))
        for container in boxes.PLANTERS.get(name, ()):
            for kind, u, v, d, a, k in container.plants():
                pos = (x - u * c - (plane + d) * s, y - u * s + (plane + d) * c, z + v, yaw + 90.0 + a)
                yield kind, pos, k
    yield "post", letter.CIVIC, 1.0
    yield "rain", exchange.SOUTH, 1.0
    yield "tide", quay.placement(), 1.0
    yield from threshold.positions()
    yield "dial", dial.WEST, 1.0
    yield from basins.positions()
    yield from olives.positions(raw)


def layer(base=None):
    if base is None:
        base = json.loads(REPORT.read_bytes())
    anchors = mounts(base)
    if signature(anchors) != SURVEY:
        raise ValueError("Old plate or wall has moved. Re-survey before publishing")
    rows = []
    scales = []

    def append(placements):
        for name, pose, k in placements:
            rows.append([KINDS.index(name), 0, *(round(float(t), 5) for t in pose)])
            scales.append(round(float(k), 5))

    append(positions(base["instances"]))
    start = len(rows)
    # This tail only has supporting soil in the matching Capitol option.
    append(ripples.positions())
    ids = list(map(id_for, KINDS))
    return dict(
        schema=SCHEMA,
        blocks=[f"{FOLDER}/SM_{n}.SM_{n}" for n in ids],
        block_part_ids=ids,
        required=[f"{FOLDER}/SM_{id_for(k)}_c" for k in SOLID],
        survey=anchors,
        instances=rows,
        scales=scales,
        civic_start=start,
    )


def fingerprint(plan):
    """The same word order and 10 μm coordinates as SpaceMeridianGalleries."""
    h = 14695981039346656037

    def fold(values):
        nonlocal h
        for value in values:
            h = ((h ^ (round(value * 100000) & ((1 << 64) - 1))) * 1099511628211) & ((1 << 64) - 1)

    fold([plan["civic_start"]])
    for a in plan["survey"]:
        fold(
            [
                a["host"],
                len(a["part"]),
                *map(ord, a["part"]),
                len(a["before"]),
                *a["before"],
                len(a["after"]),
                *a["after"],
            ]
        )
    for row, scale in zip(plan["instances"], plan["scales"], strict=True):
        fold((*row, scale))
    return f"{h:016x}"


def decorative(piece, pid, directory):
    chart = _GLB(pid)
    count = 0
    for (slot, solid), faces in sorted(piece.mesh.triangles().items()):
        if solid or slot < 0:
            raise ValueError(f"Unregistered collision in {pid}")
        dressed(chart, faces, piece.mesh.materials[slot])
        count += len(faces)
    chart.write(directory / (pid + ".glb"))
    return dict(id=pid, materials=[s["name"] for s in chart.doc["materials"]], glass=False, triangles=count)


def compile_kit(directory=KIT):
    directory.mkdir(exist_ok=True, parents=True)
    parts = []
    for name in KINDS:
        piece = model(name)
        pid = id_for(name)
        if name in SOLID:
            item = finish(piece, pid, directory)
        elif name in blooms.SPECIES:
            item = piece.export(pid, directory)[0]
        else:
            item = decorative(piece, pid, directory)
        digest = sha256((directory / (pid + ".glb")).read_bytes())
        if item.get("collision_triangles"):
            digest.update((directory / (pid + "_c.glb")).read_bytes())
        item.update(signature=digest.hexdigest(), moving=False)
        parts.append(item)
    manifest = dict(schema=SCHEMA, folder=FOLDER, parts=parts)
    (directory / MANIFEST).write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")
    return parts


def publish(directory=KIT, layer_path=LAYER):
    plan = layer()
    parts = compile_kit(directory)
    layer_path.parent.mkdir(exist_ok=True, parents=True)
    layer_path.write_text(json.dumps(plan, separators=(",", ":"), allow_nan=False) + "\n")
    print(
        f"Meridian Galleries {len(parts)} visuals, {len(SOLID)} solids, "
        f"{sum(p['triangles'] for p in parts):,} triangles, {len(plan['instances'])} placements, "
        f"survey {fingerprint(plan)}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=KIT)
    parser.add_argument("--layer", type=Path, default=LAYER)
    args = parser.parse_args()
    publish(args.out, args.layer)
