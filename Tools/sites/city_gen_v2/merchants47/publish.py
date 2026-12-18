"""Bake merchant fixtures and their placement and attachment contracts."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from ..chunk_mesh import _GLB
from ..exchange44.wear import bake
from ..nightlane import catalogue as shop
from . import catalogue as cat
from .kit import build
from .vapor import plume


DEFAULT_HOSTS = Path(__file__).resolve().parents[4] / "SourceAssets/generated/loc_kit" / shop.KIT

# The shared writer adds the GLB preview swatch to COLOR_0. Only these
# known TieredMaster surfaces use that channel for wear. Leave the preview
# material itself and all emissive or custom vertex data as authored.
# A white mask keeps the shader from treating cloth dye as edge wear.
FINISH = {
    "MI_PBR_SCInt_StructuralRib": (0.36, 0.49),
    "MI_PBR_CopperBrass": (0.54, 0.43),
    "MI_PBR_TeakMarine": (0.39, 0.36),
    "MI_PBR_WeatheredWood": (0.29, 0.52),
    "MI_PBR_BrushedTitanium": (0.37, 0.29),
    "MI_PBR_AnodizedBronze": (0.47, 0.39),
    "MI_PBR_CastIronDark": (0.29, 0.54),
    "MI_PBR_SCHull_PolarisBlue": (0.42, 0.34),
    "MI_PBR_SCHull_AurelianChalk": (0.43, 0.29),
    "MI_PBR_SCHull_TitaniumSlate": (0.39, 0.43),
    "MI_PBR_CeramicBathTile": (0.18, 0.21),
    "MI_PBR_AccentTeal": (0.29, 0.35),
    "MI_PBR_AccentRed": None,
    "MI_PBR_FoliageGreen": None,
    "MI_PBR_IndustrialAmber": None,
    "MI_PBR_LeatherWornTan": None,
    "MI_PBR_LinenCream": None,
    "MI_PBR_OliveArmor": None,
    "MI_PBR_VelvetCrimson": None,
    "MI_PBR_VelvetEmerald": None,
    "MI_PBR_VelvetNavy": None,
}


def align(chart, section):
    """Use a local origin on each uninterrupted material island.

    Assign one repeat per metre for UV based materials. Unlike the common
    floors these small goods have no phase to match across a joint. The
    hinge of a lid or the tip of a leaf should remain distinct in half UVs.
    """
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    def view(key, dtype, cols):
        a = chart.doc["accessors"][key]
        b = chart.doc["bufferViews"][a["bufferView"]]
        return np.frombuffer(
            chart.blob,
            dtype,
            count=a["count"] * (1 if a["type"] == "SCALAR" else cols),
            offset=b["byteOffset"],
        ).reshape(-1, cols)

    ix = view(section["indices"], "<u4", 3)
    uv = view(section["attributes"]["TEXCOORD_0"], "<f4", 2)
    edges = (ix.ravel(), np.roll(ix, 1, axis=1).ravel())
    graph = coo_matrix((np.ones(ix.size, np.uint8), edges), shape=(len(uv), len(uv)))
    count, groups = connected_components(graph, directed=False)
    lo = np.full((count, 2), np.inf)
    hi = np.full((count, 2), -np.inf)
    np.minimum.at(lo, groups, uv)
    np.maximum.at(hi, groups, uv)
    uv -= np.asarray((lo + hi) * 0.5, dtype=np.float32)[groups]
    uv *= 4.0  # the shared writer starts with a 4 m repeat


def paint(chart, name):
    model = build(name)
    groups = model.mesh.triangles()
    for (slot, collider), faces in sorted(groups.items()):
        if collider or slot < 0 or slot == model.glass:
            raise ValueError("Unexpected collision or glass geometry on " + name)
        chart.primitive(faces, model.mesh.materials[slot], smooth_cos=0.728)
        align(chart, chart.doc["meshes"][0]["primitives"][-1])
    bake(chart, FINISH)
    return np.concatenate(list(groups.values()))


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def records(directory):
    for style, host, family in cat.entries():
        pid = cat.key(style)
        glb = _GLB(pid)
        glb.doc["asset"]["generator"] = "SpaceGame Meridian Merchants"
        t = plume(glb) if style == cat.VAPOR else paint(glb, style)
        slots = [m["name"] for m in glb.doc["materials"]]
        path = directory / (pid + ".glb")
        glb.write(path)
        yield dict(
            id=pid,
            family=family,
            host=host,
            path=f"{cat.FOLDER}/SM_{pid}.SM_{pid}",
            triangles=len(t),
            materials=slots,
            glass=False,
            moving=False,
            collision_triangles=0,
            bounds_min=t.min((0, 1)).astype(float).round(6).tolist(),
            bounds_max=t.max((0, 1)).astype(float).round(6).tolist(),
            lights=[],
            signature=checksum(path),
        )


def generate(directory, hosts=DEFAULT_HOSTS, *, verbose=False):
    if directory.exists() and any(directory.iterdir()):
        raise ValueError("Choose an empty output folder")
    directory.mkdir(parents=True, exist_ok=True)
    targets = {name for _, name, _ in cat.entries()}
    bindings = {host: checksum(hosts / (host + ".glb")) for host in sorted(targets)}
    result = []
    for part in records(directory):
        if verbose:
            print(part["id"], part["triangles"], len(part["materials"]), flush=True)
        result.append(part)
    payload = dict(schema=cat.SCHEMA, folder=cat.FOLDER, hosts=bindings, parts=result)
    (directory / cat.MANIFEST).write_text(json.dumps(payload, allow_nan=False, indent=2) + "\n")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--hosts", type=Path, default=DEFAULT_HOSTS)
    cli.add_argument("--verbose", action="store_true")
    args = cli.parse_args()
    rows = generate(args.output, args.hosts, verbose=args.verbose)
    print(len(rows), "parts", sum(row["triangles"] for row in rows), "triangles")
