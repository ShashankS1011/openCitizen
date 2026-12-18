"""Replace old fare headers in-place in alternate Meridian NEXT street tiles.

Run from the project root after publishing the landing aprons with
python3 -B -m Tools.sites.city_gen_v2.concourse.publish --publish.
Trims, maps, service paths, doors and gameplay readers all stay put.
The output deliberately contains no collision or new material slots.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import struct

import numpy as np

from ....unreal.import_modular_kits import resolve_material_instance_path
from .. import build_meridian_next_chunks as ground, transit_signs
from ..chunk_mesh import ChunkMesh, _GLB
from ..guesthouse import quay
from ..walkin_survey import ROOT, read_triangles
from . import portals, stations

DECK_KIT = ROOT / "SourceAssets/generated/meridian_decks"
DEST = DECK_KIT.parent / "meridian_ribbons"
RECEIPT = "meridian_ribbons.json"
TILES = {7, 11, 12, 14, 15, 17, 18, 21, 22, 25}


def group(chunk, old):
    signs = chunk.get("departure_signs", [])
    m = ChunkMesh(ground.SLOTS)
    slots = ground.SLOT_IDX
    origin = chunk["origin"]
    for item in signs:
        kind = item["mount"]
        if kind == "map":
            continue
        if old:
            transit_signs.add_sign(m, slots, item, origin)
            continue
        foundry = stations.Foundry(m, slots, item, origin)
        if kind == "kiosk":
            portals.shuttle(foundry, item, portals.flank(signs, item))
        elif kind == "portal":
            portals.portal(foundry, item)
        elif kind not in ("subway", "tram"):
            raise ValueError("Unknown sign type " + kind)
    if not old:
        for row, marks, pitch in stations.rows(signs):
            other = stations.Foundry(m, slots, row[0], origin)
            stations.gallery(other, row, marks, pitch)
    faces = m.triangles()
    if not faces or any(solid for _, solid in faces):
        raise ValueError("Recheck station collision")
    return faces


def replacements(chunk, guest, old):
    """The fitted hotel merges slots which refer to the same UE material."""
    parts = defaultdict(list)
    for (slot, _), faces in group(chunk, old).items():
        key = ground.SLOTS[slot][0]
        if guest:
            key = resolve_material_instance_path(key, "meridian_next_chunks_kit").rsplit("/", 1)[-1]
        parts[key].append(faces)
    return parts


def glb_data(data):
    doc = json.loads(data[20:20+struct.unpack_from("<I", data, 12)[0]])
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            mat = doc["materials"][prim["material"]]
            key = mat["name"]
            tint = mat["pbrMetallicRoughness"]["baseColorFactor"][:3]
            yield key, tint, doc["accessors"][prim["indices"]]["count"] // 3


def amend(chunk, name, data):
    """Subtract just the precise triangles within each named slot, even at W06."""
    erase = replacements(chunk, name == quay.TRIMMED, True)
    add = replacements(chunk, name == quay.TRIMMED, False)
    source = read_triangles(data)
    out = _GLB(name)
    cursor = placed = removed = 0
    for key, tint, count in glb_data(data):
        start, cursor = cursor, cursor + count
        delta = erase.pop(key, [])
        extra = add.pop(key, [])
        try:
            old = quay.retain(source[start:cursor], delta)
        except ValueError as exc:
            raise ValueError(f"Old signs changed on {name} {key}") from exc
        removed += sum(map(len, delta))
        placed += sum(map(len, extra))
        faces = np.concatenate([old, *extra])
        if not len(faces):
            raise ValueError(f"Unexpected empty slot on {name}")
        out.primitive(faces, (key, tint), local_tiles=True)
    if erase or add or cursor != len(source):
        raise ValueError(f"Slots changed on {name}, unmatched {set(erase) | set(add)}")
    return out, removed, placed


def check_result(chunk, name, source, final):
    """Independent, per-material multiset comparison of the two exported files."""
    def fingerprints(raw):
        t = np.ascontiguousarray(read_triangles(raw), dtype="<f4")
        start = 0
        for key, _, count in glb_data(raw):
            view = t[start:start+count].reshape(-1, 9).view("V36").ravel()
            yield key, Counter(view.tolist())
            start += count
        if start != len(t):
            raise ValueError("Incomplete export")

    def subtract(faces, changes):
        for group in changes:
            faces.subtract(face.tobytes() for face in group)

    old = replacements(chunk, name == quay.TRIMMED, True)
    new = replacements(chunk, name == quay.TRIMMED, False)
    for before, after in zip(fingerprints(source), fingerprints(final), strict=True):
        key, before_faces = before
        if key != after[0]:
            raise ValueError("Material order changed on " + name)
        subtract(before_faces, old.pop(key, []))
        subtract(after[1], new.pop(key, []))
        if before_faces != after[1] or min(before_faces.values()) < 0:
            raise ValueError(f"Face changed away from signs on {name} {key}")
    if old or new:
        raise ValueError("Unexpected missing slot")


def compile_tile(chunk, name, berths, dest, deck_kit=DECK_KIT):
    source_dir = ROOT / "SourceAssets/generated/loc_kit" / (
        "tern_house" if name == quay.TRIMMED else "meridian_next_chunks_kit")
    filename = name + ".glb"
    base = (source_dir / filename).read_bytes()
    collision = (source_dir / (name + "_c.glb")).read_bytes()
    if name in berths:
        data = (deck_kit / filename).read_bytes()
        stamp = berths[name]
        if (sha256(data).hexdigest() != stamp["signature"] or sha256(base).hexdigest() != stamp["base"]
                or sha256(collision).hexdigest() != stamp["collision"]):
            raise ValueError("Rebuild landing aprons first")
    else:
        data = base
    out, removed, placed = amend(chunk, name, data)
    out.write(dest / filename)
    final = (dest / filename).read_bytes()
    check_result(chunk, name, data, final)
    count = sum(row[2] for row in glb_data(final))
    row = dict(id=name, source_materials=[k for k, _, _ in glb_data(base)],
               materials=[k for k, _, _ in glb_data(data)], triangles=count, removed=removed, placed=placed,
               base=sha256(base).hexdigest(), parent=sha256(data).hexdigest(), collision=sha256(collision).hexdigest(),
               signature=sha256(final).hexdigest())
    print(f"{name} -{removed} +{placed} of {count}, {len(row['materials'])} slots", flush=True)
    return row


def publish(output, deck_kit=DECK_KIT):
    output.mkdir(parents=True, exist_ok=True)
    data = json.loads(ground.DEFAULT_SPEC.read_bytes())
    deck = deck_kit / "meridian_decks.json"
    berths = {r["id"]: r for r in json.loads(deck.read_bytes())["parts"]}
    chunks = data["chunks"]
    if {i for i, c in enumerate(chunks) if c.get("departure_signs")} != TILES:
        raise ValueError("Station distribution changed")
    inventory = Counter(q["mount"] for c in chunks for q in c.get("departure_signs", []))
    if inventory != dict(tram=65, subway=75, kiosk=32, portal=15, map=2):
        raise ValueError("Station inventory changed")
    parts = []
    for i in sorted(TILES):
        chunk = chunks[i]
        name = chunk["chunk_id"]
        parts.append(compile_tile(chunk, name, berths, output, deck_kit))
        if i == 17:
            parts.append(compile_tile(chunk, quay.TRIMMED, berths, output, deck_kit))
    receipt = dict(schema="meridian_ribbons_v1", survey=sha256(ground.DEFAULT_SPEC.read_bytes()).hexdigest(),
                   decks=sha256(deck.read_bytes()).hexdigest(), stations=inventory, parts=parts)
    (output / RECEIPT).write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--deck-source", type=Path, default=DECK_KIT)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if not (args.output or args.publish):
        parser.error("Supply --publish or --output <scratch directory>")
    print("Tiles verified", len(publish(args.output or DEST, args.deck_source)["parts"]))
