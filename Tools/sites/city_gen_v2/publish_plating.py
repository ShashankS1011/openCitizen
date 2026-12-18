"""Stage the graded street surfaces as a patch to the current four source kits.

Run as a Python module. No output means a byte-level dry run in memory.
Given an empty --output folder, copy its contents onto the matching source
kit folders only once all gates have succeeded. Never publish just chunk
17: its active ground is the W06 copy in the guesthouse kit.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from hashlib import sha256
import io
import json
from pathlib import Path

from . import build_meridian_next_chunks as ground
from .conservation import publish as finishes
from .guesthouse import plan as house, quay
from .winter_garden import kit as garden
from ...unreal.import_orbital_decks import check_glb


PILOT = {14, 17, 18}
GROUND = ground.DEFAULT_OUT
MANIFESTS = {
    GROUND: "meridian_next_chunks_kit_manifest.json",
    house.KIT: house.MANIFEST,
    garden.KIT: garden.MANIFEST,
    finishes.KIT: finishes.MANIFEST,
}


class _Files:
    """In-memory directory for one tile or part. The exporters use only open('wb')."""

    def __init__(self, data=None, name=None):
        self.data = data if data is not None else {}
        self.name = name

    def mkdir(self, **kwargs):
        pass

    def __truediv__(self, name):
        return _Files(self.data, name)

    @contextmanager
    def open(self, mode):
        if mode != "wb" or not self.name:
            raise ValueError("Expected a single GLB file")
        with io.BytesIO() as stream:
            yield stream
            self.data[self.name] = stream.getvalue()

    def read_bytes(self):
        return self.data[self.name]


def piece(part, name, files):
    (entry,) = part.export(name, files)
    stamp = sha256(files.data[name + ".glb"])
    if entry.get("collision_triangles"):
        stamp.update(files.data[name + "_c.glb"])
    entry.update(signature=stamp.hexdigest(), moving=False)
    return entry


def _size(entry):
    return entry["tris"] if "tris" in entry else entry["triangles"]


def _stage(output, folder, name, data):
    if output is not None:
        dest = output / folder.name
        dest.mkdir(exist_ok=True)
        with (dest / name).open("xb") as f:
            f.write(data)


def publish(output=None, all_tiles=False, repair_plinths=False):
    if output is not None:
        output.mkdir(parents=True, exist_ok=True)
        if any(output.iterdir()):
            raise ValueError("Stage to a new empty directory")
    manifests = {k: json.loads((k / m).read_bytes()) for k, m in MANIFESTS.items()}
    chunks = json.loads(ground.DEFAULT_SPEC.read_bytes())["chunks"]
    if [ch["chunk_id"] for ch in chunks] != [f"meridian_next_chunk_{i:02d}" for i in range(33)]:
        raise ValueError("Incompatible Meridian NEXT tile map")
    report = []
    if repair_plinths:
        from .streets import plinths
        legacy = _Files()
        plinths.backup(chunks, legacy)
        for filename, data in legacy.data.items():
            _stage(output, plinths.KIT, filename, data)

    def update(folder, part, files):
        names = manifests[folder]["modules" if folder == GROUND else "parts"]
        pid = part["id"]
        (old,) = [r for r in names if r["id"] == pid]
        visual = pid + ".glb"
        collision = pid + "_c.glb"
        data = check_glb(files / visual, part["materials"], _size(part))
        n = part.get("collision_tris", part.get("collision_triangles", 0))
        if bool(n) != (folder / collision).exists():
            raise ValueError(f"Unexpected collider pairing for {pid}")
        if n:
            built = check_glb(files / collision, None, n)
            if built != (folder / collision).read_bytes():
                if not repair_plinths:
                    raise ValueError(f"Collision changed for {pid}")
                plinths.check_collision(chunks, pid, (folder / collision).read_bytes(), built)
                _stage(output, folder, collision, built)
        _stage(output, folder, visual, data)
        row = dict(
            kit=folder.name,
            id=pid,
            previous=_size(old),
            triangles=_size(part),
            bytes=len(data),
            collision=n,
            sha256=sha256(data).hexdigest(),
        )
        report.append(row)
        print(f"{pid} {_size(old)} -> {_size(part)} triangles, {n} physical", flush=True)
        names[names.index(old)] = part

    # Retain only one tile in the exporter at a time. W06 consumes the
    # newly graded 17 and its matching physical companion before release.
    tiles = _Files()
    indices = None if all_tiles else PILOT
    for part in ground.road_tiles(chunks, tiles, plated=True, select=indices, repair_plinths=repair_plinths):
        update(GROUND, part, tiles)
        if part["id"] == quay.TILE:
            terrace = garden.Part()
            quay.build(terrace, tiles)
            clean = _Files()
            update(house.KIT, piece(terrace, quay.TRIMMED, clean), clean)
        tiles.data.clear()

    for key in finishes.streets.TILES:
        detail = finishes.detail.piece()
        finishes.streets.finish(detail, key)
        files = _Files()
        update(finishes.KIT, piece(detail, "mf01_" + key, files), files)

    crossing = garden.Part()
    garden.curb.crossing(crossing)
    files = _Files()
    update(garden.KIT, piece(crossing, "wg01_crossing", files), files)

    manifests[GROUND]["total_triangles"] = sum(map(_size, manifests[GROUND]["modules"]))
    if sum(map(_size, manifests[finishes.KIT]["parts"])) >= 650000:
        raise ValueError("Exceeded the published finishes triangle budget")
    for folder, doc in manifests.items():
        text = json.dumps(doc, indent=2, allow_nan=False)
        if folder != GROUND:
            text += "\n"
        _stage(output, folder, MANIFESTS[folder], text.encode())
    if output is not None:
        (output / "plating.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Use all tiles instead of the 14/17/18 pilot")
    parser.add_argument("--output", type=Path, help="New empty patch directory. Otherwise dry run only.")
    parser.add_argument("--repair-plinths", action="store_true",
                        help="Remove only the verified orphan bearings and stage legacy supports")
    args = parser.parse_args()
    rows = publish(args.output, args.all, args.repair_plinths)
    print(
        sum(r["triangles"] - r["previous"] for r in rows),
        "additional visual triangles",
        sum(r["bytes"] for r in rows),
        "staged visual bytes",
    )


if __name__ == "__main__":
    main()
