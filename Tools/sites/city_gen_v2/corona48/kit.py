"""Generate Meridian's active glass furnace and its stepped inspection gallery.

    python3 -m Tools.sites.city_gen_v2.corona48.kit
    python3 -m Tools.sites.city_gen_v2.corona48.kit --inventory layout.json

Inventory-only mode has no modelling or scientific Python dependencies.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from .catalogue import CORE, RING, MANIFEST, entry, inventory

DEST = Path(__file__).resolve().parents[4] / "SourceAssets/generated/loc_kit/meridian_foundry"

# Bound wear on the contact surfaces. Heat colours and instrument faces
# retain their material parameters independently of the weathering mask.
FINISH = {
    "MI_PBR_BrushedTitanium": (0.495, 0.544),
    "MI_PBR_AnodizedBronze": (0.558, 0.524),
    "MI_PBR_CopperBrass": (0.52, 0.512),
    "MI_PBR_SCHull_TitaniumSlate": (0.442, 0.497),
    "MI_PBR_SCInt_StructuralRib": (0.481, 0.608),
    "MI_PBR_DarkRecess": (0.295, 0.41),
    "MI_PBR_SCGreeble_Trim": (0.416, 0.534),
    "MI_PBR_CastIronDark": (0.446, 0.468),
    "MI_PBR_AccentRed": (0.329, 0.419),
    "MI_PBR_SCInt_FloorDeckMatte": (0.373, 0.491),
    "MI_PBR_IndustrialAmber": None,
    "MI_PBR_SCHull_AurelianChalk": None,
}


def model(key):
    from . import basin, blades, carriage, charge, circuit, forming, meter

    modules = {CORE: (basin, charge, carriage, meter, blades), RING: (circuit,)}
    q = forming.start()
    for module in modules[key]:
        module.build(q)
    return q


def batches(model):
    import numpy as np

    data = model.mesh.triangles()
    visible = {
        i: np.concatenate([t for (k, _), t in data.items() if k == i])
        for i in sorted({j for j, _ in data if j >= 0})
    }
    hull = np.concatenate([t for (_, collides), t in data.items() if collides])
    return visible, hull


def limits(key, streams):
    import numpy as np

    box = entry(key)
    for field, op in (("bounds_min", np.min), ("bounds_max", np.max)):
        found = op([op(t, axis=(0, 1)) for t in streams], axis=0)
        if not np.allclose(found, box[field], rtol=0.0, atol=0.00001):
            raise ValueError(f"{key} {field} expected {box[field]}, got {found}")
    if any(np.hypot(t[:, :, 0], t[:, :, 1]).max() > box["radius_m"] + 0.00001 for t in streams):
        raise ValueError("Exceeded the furnace envelope " + key)


def export(key, directory):
    from ..chunk_mesh import _GLB
    from ..exchange44.wear import bake

    q = model(key)
    metal = q.mesh.materials
    skin, hull = batches(q)
    del q
    limits(key, skin.values())
    limits(key, [hull])
    chart = _GLB(key)
    chart.doc["asset"]["generator"] = "SpaceGame Meridian Glass Foundry"
    for k, t in skin.items():
        chart.primitive(t, metal[k], smooth_cos=0.736, local_tiles=True)
    bake(chart, FINISH)
    directory.mkdir(parents=True, exist_ok=True)
    visual = directory / (key + ".glb")
    chart.write(visual)
    stamp = sha256(visual.read_bytes())
    del chart
    proxy = _GLB(key + "_c")
    proxy.primitive(hull, None)
    collision = directory / (key + "_c.glb")
    proxy.write(collision)
    stamp.update(collision.read_bytes())
    return dict(
        **entry(key),
        materials=[metal[k][0] for k in skin],
        glass=False,
        moving=False,
        triangles=sum(map(len, skin.values())),
        collision_triangles=len(hull),
        signature=stamp.hexdigest(),
    )


def compile_kit(directory=DEST):
    directory = Path(directory)
    data = inventory()
    data["parts"] = [export(item["id"], directory) for item in data["parts"]]
    (directory / MANIFEST).write_text(json.dumps(data, indent=2) + "\n")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEST)
    parser.add_argument("--inventory", type=Path)
    args = parser.parse_args()
    if args.inventory:
        args.inventory.write_text(json.dumps(inventory(), indent=2) + "\n")
        return
    for item in compile_kit(args.out)["parts"]:
        print(item["id"], item["triangles"], "visible", item["collision_triangles"], "collision")


if __name__ == "__main__":
    main()
