"""Emit six fitted rooms, six matching collision bodies and two signed indices."""

from __future__ import annotations

import argparse
import gc
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from ..chunk_mesh import _GLB
from ..exchange44.wear import bake
from . import catalogue as cat
from .kit import build

# Explicit allow list. Unrelated uses of vertex colour, especially the
# emissive tubes, must remain as authored. TieredMaster treats white as
# neutral and otherwise reads red and green as edge and grime.
FINISH = {
    "MI_PBR_SCInt_StructuralRib": (0.36, 0.49),
    "MI_PBR_CopperBrass": (0.54, 0.43),
    "MI_PBR_TeakMarine": (0.39, 0.36),
    "MI_PBR_WeatheredWood": (0.29, 0.52),
    "MI_PBR_WalnutPolished": (0.31, 0.29),
    "MI_PBR_BrushedTitanium": (0.37, 0.29),
    "MI_PBR_AnodizedBronze": (0.47, 0.39),
    "MI_PBR_CastIronDark": (0.29, 0.54),
    "MI_PBR_SCHull_PolarisBlue": (0.42, 0.34),
    "MI_PBR_SCHull_AurelianChalk": (0.43, 0.29),
    "MI_PBR_SCHull_TitaniumSlate": (0.39, 0.43),
    "MI_PBR_CeramicBathTile": (0.18, 0.21),
    "MI_PBR_CeramicSlateTile": (0.23, 0.29),
    "MI_PBR_WarmPlaster": (0.12, 0.24),
    "MI_PBR_TerrazzoTile": (0.23, 0.19),
    "MI_PBR_SCInt_FloorDeckMatte": (0.26, 0.31),
    "MI_PBR_AccentTeal": (0.29, 0.35),
    "MI_PBR_AccentRed": None,
    "MI_PBR_FoliageGreen": None,
    "MI_PBR_IndustrialAmber": None,
    "MI_PBR_LeatherWornTan": None,
    "MI_PBR_LinenCream": None,
    "MI_PBR_OliveArmor": None,
    "MI_PBR_VelvetCrimson": None,
    "MI_PBR_VelvetNavy": None,
    "MI_PBR_WarmSandstone": None,
    "MI_PBR_AdobePlaster": None,
}


def center(section, chart):
    """Use a local UV phase for each physically connected chart.

    Brass pins and tube caps need fraction-of-millimetre precision even in
    half UVs. Rebasing whole periods leaves these tiny parts unnecessarily
    far from zero. Use 1 m repeats on the thin stocked parts by default.
    """
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    def array(k, dtype, d):
        a = chart.doc["accessors"][k]
        b = chart.doc["bufferViews"][a["bufferView"]]
        return np.frombuffer(chart.blob, dtype, a["count"] * d, b["byteOffset"]).reshape(-1, d)

    uv = array(section["attributes"]["TEXCOORD_0"], "<f4", 2)
    f = array(section["indices"], "<u4", 1).reshape(-1, 3)
    edges = f.ravel(), np.roll(f, 1, axis=1).ravel()
    graph = coo_matrix((np.ones(f.size, np.uint8), edges), shape=(len(uv), len(uv)))
    n, g = connected_components(graph, directed=False)
    lo, hi = np.full((n, 2), np.inf), np.full((n, 2), -np.inf)
    np.minimum.at(lo, g, uv)
    np.maximum.at(hi, g, uv)
    uv[:] = (uv - (lo[g] + hi[g]) * 0.5) * 4.0


def emit(model, key, directory):
    groups = model.mesh.triangles()
    materials = model.mesh.materials
    lights = model.lights
    chart = _GLB(key)
    chart.doc["asset"]["generator"] = "SpaceGame Meridian Tenants"
    solids = np.concatenate([t for (_, c), t in groups.items() if c])
    proxy = _GLB(key + "_c")
    proxy.primitive(solids, None)
    limits = []
    for slot in sorted({s for s, c in groups if s >= 0}):
        name = materials[slot][0]
        if name not in FINISH and not name.startswith("MI_NL41_"):
            raise ValueError("Unrecognized material " + name)
        faces = np.concatenate([t for (s, c), t in groups.items() if s == slot])
        chart.primitive(faces, materials[slot], smooth_cos=0.708)
        center(chart.doc["meshes"][0]["primitives"][-1], chart)
        limits.append((faces.min((0, 1)), faces.max((0, 1)), len(faces)))
    bake(chart, FINISH)
    vis = directory / (key + ".glb")
    col = directory / (key + "_c.glb")
    chart.write(vis)
    proxy.write(col)
    stamp = sha256(vis.read_bytes())
    stamp.update(col.read_bytes())
    return dict(
        id=key,
        path=f"{cat.FOLDER}/SM_{key}.SM_{key}",
        family="workshop",
        glass=False,
        moving=False,
        triangles=sum(count for _, _, count in limits),
        collision_triangles=len(solids),
        materials=[q["name"] for q in chart.doc["materials"]],
        bounds_min=np.min([a for a, _, _ in limits], axis=0).astype(float).round(6).tolist(),
        bounds_max=np.max([b for _, b, _ in limits], axis=0).astype(float).round(6).tolist(),
        lights=lights,
        signature=stamp.hexdigest(),
    )


def index(directory, rows):
    if [r["id"] for r in rows] != [r["id"] for r in cat.pieces()]:
        raise ValueError("Incorrect unit list")
    data = (json.dumps(cat.inventory(rows), allow_nan=False, indent=2) + "\n").encode("utf-8")
    (directory / "inventory.json").write_bytes(data)
    summary = dict(
        schema=cat.SCHEMA, folder=cat.FOLDER, inventory_sha256=sha256(data).hexdigest(), parts=rows
    )
    (directory / cat.MANIFEST).write_text(json.dumps(summary, allow_nan=False, indent=2) + "\n")


def generate(directory):
    if directory.exists() and any(directory.iterdir()):
        raise ValueError("Publish to an empty folder")
    directory.mkdir(parents=True, exist_ok=True)
    rows = []
    for spec in cat.pieces():
        key = spec["id"]
        rows.append(emit(build(key), key, directory))
        gc.collect()
    index(directory, rows)
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    records = generate(ap.parse_args().output)
    print(len(records), "tenants", sum(r["triangles"] for r in records), "triangles")
