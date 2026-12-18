"""Export the alternate Port Meridian tower silhouettes with physical companions."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

from ....unreal.import_modular_kits import resolve_material_instance_path
from .. import skyline
from ..build_meridian_next_chunks import SLOTS
from ..chunk_mesh import ChunkMesh
from ..walkin_survey import ROOT
from ..waterfront_mesh import Model
from . import beacons, rings

KIT = ROOT / "SourceAssets/generated/loc_kit/meridian_skyline"
FOLDER = "/Game/Art/Modular/MeridianSkyline"
MANIFEST = "meridian_skyline.json"


@dataclass(frozen=True)
class Parcel:
    form: str
    host: str
    x: float
    y: float
    base: float
    yaw: float

    @property
    def id(self):
        return "mn35_" + self.form + "_tower"

    @property
    def original(self):
        return skyline.part(self.host)

    @property
    def frame(self):
        return (self.x, self.y, self.base, self.yaw)


# The survey is local to each site transform. The order of the host manifest
# and any additional city layers never determines which part is replaced.
PARCELS = (
    Parcel("exchange", "aerostat", 462.6, 1057.4, 15.0, 180.0),
    Parcel("gnomon", "gatehouse", -237.7, 467.7, 6.5, 180.0),
    Parcel("lens", "gatehouse", 346.34, 465.93, 5.5, 360.0),
    Parcel("tern", "gatehouse", 705.65, 573.71, 8.0, 0.0),
    Parcel("leeward", "aerostat", 94.0, 681.59, 11.0, 360.0),
    Parcel("trade", "aerostat", 462.6, 760.0, 9.5, 180.0),
    Parcel("shoal", "aerostat", 585.82, 359.44, 4.5, 180.0),
    Parcel("lagoon", "laguna", -262.48, 235.52, 4.5, 180.0),
    Parcel("headland", "observatory", 361.05, 568.93, 5.5, 270.0),
    Parcel("crescent", "solarium", 558.11, 442.58, 7.0, 0.0),
)


def model(parcel):
    materials = {}
    slots = {}
    for name, rgb in SLOTS:
        path = resolve_material_instance_path(name)
        slots[name] = materials.setdefault(path, (len(materials), rgb))[0]
    for slot, path, rgb in (
        ("hull", "MI_PBR_SCHull_AurelianChalk", (0.77, 0.78, 0.75)),
        ("curtain", "MI_PBR_ArchGlass_CurtainWall", (0.022, 0.052, 0.082)),
    ):
        slots[slot] = materials.setdefault(path, (len(materials), rgb))[0]
    mesh = ChunkMesh([(path.split("/")[-1], rgb) for path, (_, rgb) in materials.items()])
    w, d, _ = skyline.PLANS[parcel.host]
    wide = w > 50.0
    m = Model(mesh, slots, (lambda x, y, z: (6.0 + 0.868 * x, y, z)) if wide else None)
    dark = parcel.host == "gatehouse"
    skyline._podium(m, w - 1.68, d - 1.98, parcel.host, m.teal if dark else m.ivory, m.titanium if dark else m.gold)
    makers = {
        "lens": beacons.lens,
        "tern": beacons.tern,
        "lagoon": rings.lagoon,
        "crescent": rings.crescent,
        "headland": rings.headland,
        "exchange": beacons.exchange,
        "gnomon": beacons.gnomon,
    }
    if parcel.form in makers:
        makers[parcel.form](m)
    else:
        beacons.wind(m, parcel.form)
    return mesh


def compile_kit(directory=KIT):
    parts = []
    for parcel in PARCELS:
        pid = parcel.id
        report = model(parcel).export(pid, directory)
        h = sha256((directory / (pid + ".glb")).read_bytes())
        h.update((directory / (pid + "_c.glb")).read_bytes())
        parts.append(
            dict(
                id=pid,
                materials=report["materials"],
                moving=False,
                glass=False,
                triangles=report["tris"],
                collision_triangles=report["collision_tris"],
                signature=h.hexdigest(),
            )
        )
    spec = dict(schema="meridian_skyline_v1", folder=FOLDER, parts=parts)
    (directory / MANIFEST).write_text(json.dumps(spec, indent=2, allow_nan=False) + "\n")
    return parts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=KIT)
    for item in compile_kit(parser.parse_args().out):
        print(item["id"], item["triangles"], item["collision_triangles"], len(item["materials"]))
