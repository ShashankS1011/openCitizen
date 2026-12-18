"""Install alternate station tiles and bind the exact existing collision assets.

Generate with python3 -B -m Tools.sites.city_gen_v2.concourse.publish --publish.
An editor machine with a separate scratch volume may point SPACEGAME_RIBBON_SOURCE
at a matching export. The checked-in receipt remains authoritative.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import import_meridian_decks as decks

SOURCE = decks.GENERATED / "meridian_ribbons"
RECEIPT = "meridian_ribbons.json"
VISUALS = "/Game/Art/Modular/MeridianRibbons"
IDS = {f"meridian_next_chunk_{i:02d}" for i in (7,11,12,14,15,17,18,21,22,25)} | {"th01_pier"}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(source=SOURCE, receipt_only=False):
    source = Path(source)
    doc = json.loads((source / RECEIPT).read_bytes())
    if digest(source / RECEIPT) != digest(SOURCE / RECEIPT):
        raise ValueError("Scratch export differs from the current station receipt")
    if (doc["schema"] != "meridian_ribbons_v1" or len(doc["parts"]) != len(IDS)
            or {p["id"] for p in doc["parts"]} != IDS
            or doc["stations"] != dict(tram=65, subway=75, kiosk=32, portal=15, map=2)):
        raise ValueError("Incomplete station kit")
    aprons = decks.SOURCE / "meridian_decks.json"
    survey = HERE.parents[1] / "Content/Data/World/meridian_next_geometry.json"
    if digest(aprons) != doc["decks"] or digest(survey) != doc["survey"]:
        raise ValueError("Outdated station survey or landing surfaces")
    parents = {p["id"]:p for p in json.loads(aprons.read_bytes())["parts"]}
    for r in doc["parts"]:
        name = r["id"]
        parent = parents.get(name)
        base = decks.GENERATED / "loc_kit" / ("tern_house" if name == "th01_pier" else "meridian_next_chunks_kit")
        if (digest(base / (name + ".glb")) != r["base"] or
                digest(base / (name + "_c.glb")) != r["collision"]):
            raise ValueError("Changed geometry on " + name)
        if parent:
            if (any(r[k] != parent[k] for k in ("materials", "source_materials", "base", "collision"))
                    or r["parent"] != parent["signature"]
                    or r["triangles"] != parent["triangles"] - r["removed"] + r["placed"]):
                raise ValueError("Changed apron on " + name)
        elif r["parent"] != r["base"] or r["source_materials"] != r["materials"]:
            raise ValueError("Changed street palette on " + name)
        if (not 18 <= len(set(r["materials"])) == len(r["materials"]) or
                not (0 < r["removed"] < r["triangles"] and 0 < r["placed"] < r["triangles"])):
            raise ValueError("Incomplete tile " + name)
        if not receipt_only:
            data = decks.check_glb(source / (name + ".glb"), r["materials"], r["triangles"])
            if sha256(data).hexdigest() != r["signature"]:
                raise ValueError("Station export changed on " + name)
    return doc["parts"]


def main():
    directory = Path(os.environ.get("SPACEGAME_RIBBON_SOURCE", str(SOURCE)))
    try:
        import unreal
    except ImportError:
        p = argparse.ArgumentParser(description=__doc__)
        p.add_argument("--receipt-only", action="store_true")
        p.add_argument("--source", type=Path, default=directory)
        args = p.parse_args()
        print("Checked", len(check(args.source, args.receipt_only)), "Meridian station tiles")
        return
    decks.install(unreal, check(directory), source=directory, visuals=VISUALS,
                  label="meridian-ribbons", revision="ribbon-v1-")


if __name__ == "__main__":
    main()
