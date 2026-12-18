"""Generate the Meridian NEXT weather exchange. Requires no editor or DCC.

    python3 -m Tools.sites.city_gen_v2.exchange44.kit
    python3 -m Tools.sites.city_gen_v2.exchange44.kit --inventory inventory.json

Use --out to override the source-asset destination. --inventory only
emits survey data for the parcel layout and needs no geometry packages.
"""

from __future__ import annotations

import argparse
import json
from hashlib import sha256
from pathlib import Path

from .catalogue import FOLDER, HALLS, MANIFEST, SCHEMA, inventory, package

DEST = Path(__file__).resolve().parents[4] / "SourceAssets/generated/loc_kit/meridian_exchange44"


def model(hall):
    from . import forms, lamps, plaza

    if hall.aviary:
        from . import aviary as roof
        from . import rooms_aviary as rooms
    else:
        from . import ferment as roof
        from . import rooms_ferment as rooms
    p = forms.start(hall)
    plaza.build(p, hall)
    roof.build(p, hall)
    rooms.build(p, hall)
    lamps.build(p, hall)
    return p


def _limits(sets):
    import numpy as np

    low = np.min([a.min((0, 1)) for a in sets], axis=0)
    high = np.max([a.max((0, 1)) for a in sets], axis=0)
    return [[round(float(v), 5) for v in t] for t in (low, high)]


# Per-material limits keep wear off soft goods, water and tiny produce.
# Raw glTF material swatches remain independent of UE's wear attributes.
FINISH = {
    "MI_PBR_BrushedTitanium": (0.43, 0.43),
    "MI_PBR_CopperBrass": (0.47, 0.42),
    "MI_PBR_AnodizedBronze": (0.44, 0.45),
    "MI_PBR_SCHull_TitaniumSlate": (0.39, 0.42),
    "MI_PBR_DarkRecess": (0.22, 0.36),
    "MI_PBR_AccentTeal": (0.33, 0.35),
    "MI_PBR_GlazedCeramicWhite": (0.18, 0.28),
    "MI_PBR_TerracottaPot": (0.14, 0.24),
    "MI_PBR_CeramicSlateTile": (0.21, 0.29),
    "MI_PBR_LimestoneClad": (0.22, 0.33),
    "MI_PBR_StainedConcrete": (0.21, 0.29),
    "MI_PBR_TeakMarine": (0.26, 0.38),
    "MI_PBR_OliveArmor": None,
    "MI_PBR_FoliageGreen": None,
    "MI_PBR_IndustrialAmber": None,
    "MI_PBR_DesertDirt": None,
    "MI_PBR_VelvetEmerald": None,
    "MI_PBR_CanvasTarp": None,
    "MI_PBR_WaterBasin_Opaque": None,
    "MI_PBR_BoothVinylCrimson": None,
}


def export(hall, directory):
    from ..chunk_mesh import _GLB
    from .forms import BARK, LEAF, batches
    from .leaves import primitive
    from .wear import bake

    p = model(hall)
    name = hall.id
    skin, hull, glass = batches(p)
    materials = p.mesh.materials
    pane = p.glass
    charts = {LEAF: p.mesh.leaf_uv, BARK: p.mesh.stem_uv}
    # Drop the Python construction records before the normal and UV weld.
    del p
    if _limits(skin.values()) != [hall.lower, hall.upper] or _limits([hull]) != [hall.lower, hall.upper]:
        raise ValueError("Unexpected occupied lot shape for " + name)
    if bool(len(glass)) != bool(hall.plates):
        raise ValueError("Unexpected pressure glazing on " + name)
    directory.mkdir(parents=True, exist_ok=True)
    record = hall.entry()
    chart = _GLB(name)
    chart.doc["asset"]["generator"] = "SpaceGame Meridian Weather Exchange"
    for k, t in skin.items():
        # Keep a hard break across rebates and bevels. Thin mitres are at
        # real metre scale, curved flumes retain angle-weighted normals.
        if k in charts:
            primitive(chart, t, materials[k], charts[k], foliage=k == LEAF)
        else:
            chart.primitive(t, materials[k], smooth_cos=0.726, local_tiles=True)
    bake(chart, FINISH)
    visual = directory / (name + ".glb")
    chart.write(visual)
    stamp = sha256(visual.read_bytes())
    del chart
    proxy = _GLB(name + "_c")
    proxy.primitive(hull, None)
    collision = directory / (name + "_c.glb")
    proxy.write(collision)
    stamp.update(collision.read_bytes())
    record.update(
        materials=[materials[k][0] for k in skin],
        glass=False,
        moving=False,
        triangles=sum(map(len, skin.values())),
        collision_triangles=len(hull),
        signature=stamp.hexdigest(),
    )
    parts = [record]
    if hall.plates:
        key = hall.plates[0]
        lo, hi = _limits([glass])
        if any(a < b or c > d for a, b, c, d in zip(lo, hall.lower, hi, hall.upper)):
            raise ValueError("Glazing extends beyond its frame")
        chart = _GLB(key)
        chart.doc["asset"]["generator"] = "SpaceGame Meridian Weather Exchange"
        chart.primitive(glass, materials[pane], smooth_cos=0.928, local_tiles=True)
        visual = directory / (key + ".glb")
        chart.write(visual)
        parts.append(
            dict(
                id=key,
                path=package(key),
                glass=True,
                moving=False,
                materials=[materials[pane][0]],
                bounds_min=lo,
                bounds_max=hi,
                triangles=len(glass),
                collision_triangles=0,
                signature=sha256(visual.read_bytes()).hexdigest(),
            )
        )
    return parts


def compile_kit(directory=DEST):
    directory = Path(directory)
    data = dict(schema=SCHEMA, folder=FOLDER, parts=[item for h in HALLS for item in export(h, directory)])
    (directory / MANIFEST).write_text(json.dumps(data, indent=2) + "\n")
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=DEST)
    ap.add_argument("--inventory", type=Path)
    args = ap.parse_args()
    if args.inventory:
        args.inventory.write_text(json.dumps(inventory(), indent=2) + "\n")
        return
    for item in compile_kit(args.out)["parts"]:
        print(item["id"], item["triangles"], "visible", item["collision_triangles"], "collision")


if __name__ == "__main__":
    main()
