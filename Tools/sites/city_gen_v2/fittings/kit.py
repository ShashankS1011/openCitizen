"""Export the four opt-in Meridian NEXT lamp meshes and static collision companions."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from ....world.orbital_decks.parts import Part
from ..streets.plan import KIT as ORIGINAL
from ..walkin_survey import ROOT, read_triangles
from . import lamps, signals

KIT = ROOT / "SourceAssets/generated/loc_kit/meridian_fittings"
FOLDER = "/Game/Art/Modular/MeridianFittings"
MANIFEST = "meridian_fittings.json"
COMPONENTS = {
    "ft01_boulevard_lamp": (lamps.boulevard, None),
    "ft01_arch_lamp": (lamps.arch, None),
    "ft01_promenade_lamp": (lamps.promenade, "sl01_lamp"),
    "ft01_signal_lamp": (signals.signal, "sl01_signal"),
}


def compile_kit(directory=KIT):
    parts = []
    for key, (build, keep) in COMPONENTS.items():
        part = Part()
        build(part)
        if keep:
            # Retain the exact physical posts on the active streets,
            # even if their lettered front plates have been regenerated.
            data = (ORIGINAL / f"{keep}_c.glb").read_bytes()
            part.mesh.faces[-1, True] = read_triangles(data)
        (entry,) = part.export(key, directory, curved=(part.slate, part.hull, part.brass, part.graphite))
        stamp = hashlib.sha256((directory / f"{key}.glb").read_bytes())
        stamp.update((directory / f"{key}_c.glb").read_bytes())
        entry.update(signature=stamp.hexdigest(), moving=False)
        parts.append(entry)
    spec = dict(schema="meridian_fittings_v1", folder=FOLDER, parts=parts)
    (directory / MANIFEST).write_text(json.dumps(spec, indent=2, allow_nan=False) + "\n")
    return parts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=KIT)
    for item in compile_kit(parser.parse_args().out):
        print(item["id"], item["triangles"], item["collision_triangles"], len(item["materials"]))
