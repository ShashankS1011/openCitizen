"""Build a second visual for the eight quay tiles and the alternate W06 tile.

    python3 -B -m Tools.sites.city_gen_v2.publish_berths --publish

Run without --publish for a dry run. Keep the common street and hotel source
kits untouched. The receipt records both the old and new mesh, named material
order and the sha256 of the precise physics resource the new mesh must reuse.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from . import publish_plating as p
from . import build_meridian_next_chunks as street
from .guesthouse import quay,plan as house
from .winter_garden import kit as garden
from .walkin_survey import read_triangles
from ...unreal.import_orbital_decks import check_glb


KIT = house.ROOT / "SourceAssets/generated/meridian_decks"
RECEIPT = "meridian_decks.json"


def signatures(data):
    # Triangle order may change only within an existing face group. Compare
    # the complete float32 winding including repeated and hidden triangles.
    q=np.ascontiguousarray(read_triangles(data),dtype="<f4")
    return Counter(q.reshape(-1,9).view("V36").ravel().tolist())


def footprint(chunk, plated):
    mesh = street.ChunkMesh(street.SLOTS)
    for berth in chunk["berths"]:
        street.add_berth(mesh,street.SLOT_IDX,berth,chunk["origin"],plated=plated)
    return Counter(v.tobytes() for q in mesh.triangles().values() for v in q)


def part(folder, row, source, chunk, output):
    name = row["id"]
    original = json.loads((folder/p.MANIFESTS[folder]).read_bytes())
    key = "parts" if folder==house.KIT else "modules"
    old, = [r for r in original[key] if r["id"]==name]
    if not set(row["materials"]).issubset(old["materials"]):
        raise ValueError(f"Unverified material on {name}")
    visual = check_glb(source/(name+".glb"),row["materials"],p._size(row))
    base = check_glb(folder/(name+".glb"),old["materials"],p._size(old))
    if visual==base:
        raise ValueError("Empty deck change "+name)
    solid = (folder/(name+"_c.glb")).read_bytes()
    if (source/(name+"_c.glb")).read_bytes()!=solid:
        raise ValueError("Changed original collision "+name)

    # Subtract the entire native berth in both versions. Any other changed
    # surface or slipped placement, including a shopfront on W06, must fail.
    diff=signatures(visual)
    diff.subtract(signatures(base))
    diff.subtract(footprint(chunk,True))
    diff.update(footprint(chunk,False))
    if any(diff.values()):
        raise ValueError(f"{name} differs outside the berths ({sum(map(abs,diff.values()))} faces)")
    record=dict(id=name,source_materials=old["materials"],materials=row["materials"],
                triangles=p._size(row),base=sha256(base).hexdigest(),signature=sha256(visual).hexdigest(),
                collision=sha256(solid).hexdigest())
    if output:
        (output/(name+".glb")).write_bytes(visual)
    print(name,len(row["materials"]),p._size(row),record["signature"][:12],flush=True)
    return record


def publish(output=None):
    chunks=json.loads(street.DEFAULT_SPEC.read_text())["chunks"]
    which={i for i,c in enumerate(chunks) if c.get("berths")}
    if which!={2,6,10,14,17,20,24,28}:
        raise ValueError("Survey the changed harbour extents")
    receipt=[]
    if output:
        output.mkdir(parents=True,exist_ok=True)
    data=p._Files()
    for row in street.road_tiles(chunks,data,plated=True,plated_berths=True,
                                 repair_plinths=True,select=which|{18}):
        key=row["id"]
        chunk,=[c for c in chunks if c["chunk_id"]==key]
        if not chunk.get("berths"):
            for file,raw in data.data.items():
                if raw!=(p.GROUND/file).read_bytes():
                    raise ValueError("Unexpected changes to "+file)
        else:
            receipt.append(part(p.GROUND,row,data,chunk,output))
            if key==quay.TILE:
                terrace=garden.Part()
                quay.build(terrace,data)
                clean=p._Files()
                piece=p.piece(terrace,quay.TRIMMED,clean)
                receipt.append(part(house.KIT,piece,clean,chunk,output))
        data.data.clear()
    return json.dumps(dict(schema="meridian_decks_v1",parts=receipt),indent=2,sort_keys=True)+"\n"


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--publish",action="store_true")
    parser.add_argument("--output",type=Path,default=KIT)
    parser.add_argument("--receipt-only",type=Path)
    args=parser.parse_args()
    if args.publish and args.receipt_only:
        parser.error("Choose a dry run or a complete export")
    receipt=args.output/RECEIPT
    if args.publish and args.output.exists() and any(f!=receipt for f in args.output.iterdir()):
        parser.error("Use a new output directory or one containing only the checked-in receipt")
    pinned=receipt.read_text() if args.publish and receipt.is_file() else None
    encoded=publish(args.output if args.publish else None)
    digest=sha256(encoded.encode()).hexdigest()
    print("Complete",digest)
    if args.publish:
        if pinned is not None and encoded!=pinned:
            raise ValueError("Rebuilt visuals do not match the existing receipt. Inspect before installation.")
        if pinned is None:
            receipt.write_text(encoded)
    elif args.receipt_only:
        args.receipt_only.write_text(encoded)


if __name__=="__main__":
    main()
