"""Compile the two orbital destinations and audit their physical routes."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from . import clearance, fittings, lighting, routes
from .deck_survey import MeshDirectory
from .kit import KIT, MANIFEST
from .station import PLACES, Station


def validate_kit(folder):
    manifest=json.loads((folder/MANIFEST).read_text())
    for q in manifest["parts"]:
        sig=sha256((folder/(q["id"]+".glb")).read_bytes())
        if "collision_triangles" in q:
            sig.update((folder/(q["id"]+"_c.glb")).read_bytes())
        if sig.hexdigest()!=q["signature"]:
            raise ValueError(f"Run orbital_decks.kit to regenerate {q['id']}")


def assemble(industrial=False,kit=KIT):
    m=Station(industrial,kit)
    m.external()
    m.interior()
    m.furnishings()
    # The vending machines have their screens on the side of local -Y.
    ids=m.site["block_part_ids"]
    for row in m.site["instances"]:
        if ids[row[0]]=="mkl_vending_dispenser_unit":
            row[5]=(row[5]+180.)%360.
    lighting.illuminate(m)
    routes.anchors(m)
    routes.walks(m)
    m.site["room_directory"]=m.rooms
    return m


def audit(m,src):
    # Any package, door or deck failure aborts before either file is written.
    s=m.site
    s["orbital_validation"]={
        "instances_by_group":dict(m.layers),
        "envelopes":clearance.envelopes(src,s),
        "freight_envelopes":clearance.freight_envelopes(src,s),
        "stairs":clearance.stair_checks(src,s),
        "interaction_entries":fittings.survey(src,m),
        "collision":routes.audit(src,m),
        "render":routes.audit(src,m,collision=False)}
    return s


def serialise(site):
    return json.dumps(site,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit-dir",type=Path,default=KIT)
    parser.add_argument("--out-dir",type=Path,default=PLACES)
    args=parser.parse_args()
    validate_kit(args.kit_dir)
    source=MeshDirectory(args.kit_dir)
    files={}
    for industrial in (False,True):
        station=assemble(industrial,args.kit_dir)
        site=audit(station,source)
        files[station.slug+".json"]=serialise(site)
        report=site["orbital_validation"]
        print(station.slug,len(site["instances"]),"parts",len(station.rooms),"spaces",
              len(site["npc_spots"]),"staff",report["interaction_entries"]["seats"],"seats",
              "checks",report["collision"],report["render"],flush=True)
    args.out_dir.mkdir(parents=True,exist_ok=True)
    for name,body in files.items():
        (args.out_dir/name).write_text(body,encoding="utf-8")


if __name__=="__main__":
    main()

