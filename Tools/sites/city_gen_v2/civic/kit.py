"""Publish the alternate Capitol kit and the matching Meridian NEXT layer."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from .. import skyline
from ..concord.datum import CAPITOL
from ..quay_planting import SHADE
from ..walkin_survey import ROOT
from .finish import finish
from . import carving, steps, water, portico, lantern, wings, gardens, horticulture, assembly, court, lamps

KIT = ROOT / "SourceAssets/generated/loc_kit/meridian_civic"
LAYER = ROOT / "Content/Places/meridian_next_civic_v1.json"
FOLDER = "/Game/Art/Modular/MeridianCivic"
MANIFEST = "meridian_civic.json"
MODULES = {
    "flight": steps.build,
    "tide": water.build,
    "eaves": portico.wing,
    "portal": portico.columns,
    "dome": lantern.build,
    "sails": wings.build,
    "grove": gardens.build,
    "room": assembly.build,
    "return": court.build,
}


def model(name):
    if name in horticulture.SPECIES:
        return horticulture.Plant(name)
    piece = carving.new()
    MODULES[name](piece)
    return piece


def positions():
    for name in MODULES:
        yield name, 0.0, 0.0, 0.0, 0.0, 1.0
    yield from gardens.plants()


def id_for(name):
    if name == "linden":
        return SHADE
    if name in horticulture.SPECIES:
        return "cp36_plant_" + name
    if name not in MODULES:
        raise KeyError(name)
    return "cp36_" + name


def layer():
    """Keep the six-column shared city format. Only the last five plant
    types may use a uniform scale, applied after validating all packages."""
    rows = []
    sizes = []
    kinds = [*MODULES, *horticulture.SPECIES, "linden"]
    ids = list(map(id_for, kinds))
    blocks = [f"{FOLDER}/SM_{pid}.SM_{pid}" for pid in ids[:-1]] + [skyline.object_path(SHADE)]
    required = [f"{FOLDER}/SM_{id_for(k)}_c" for k in MODULES]
    for name, x, y, z, yaw, scale in positions():
        vals = (x, y, z, yaw)
        survey = [round(measured + local, 5) for measured, local in zip(CAPITOL, vals)]
        rows.append([kinds.index(name), 0, *survey])
        sizes.append(round(scale, 5))
    return dict(
        schema="meridian_civic_v1",
        blocks=blocks,
        block_part_ids=ids,
        required=required,
        instances=rows,
        scales=sizes,
        lights=list(lamps.installed(CAPITOL)),
    )


def compile_kit(directory=KIT):
    directory.mkdir(exist_ok=True, parents=True)
    parts = []
    for name in (*MODULES, *horticulture.SPECIES):
        pid = id_for(name)
        form = model(name)
        if name in MODULES:
            entry = finish(form, pid, directory)
        else:
            entry = form.export(pid, directory)[0]
        data = sha256((directory / (pid + ".glb")).read_bytes())
        if entry.get("collision_triangles"):
            data.update((directory / (pid + "_c.glb")).read_bytes())
        entry.update(signature=data.hexdigest(), moving=False)
        parts.append(entry)
    (directory / MANIFEST).write_text(
        json.dumps(dict(schema="meridian_civic_v1", folder=FOLDER, parts=parts), indent=2, allow_nan=False) + "\n"
    )
    return parts


def publish(directory, layer_path):
    parts = compile_kit(directory)
    layer_path.parent.mkdir(exist_ok=True, parents=True)
    plan = layer()
    layer_path.write_text(json.dumps(plan, allow_nan=False, separators=(",", ":")) + "\n")
    print(
        f"Meridian Civic {len(parts)} visual, {len(plan['required'])} solid, "
        f"{sum(p['triangles'] for p in parts):,} triangles, {len(plan['instances'])} placements"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=KIT)
    parser.add_argument("--layer", type=Path, default=LAYER)
    args = parser.parse_args()
    publish(args.out, args.layer)
