"""Publish the two optional, opaque frames in Capitol-local metres.

Run with python3 -m Tools.sites.city_gen_v2.reliefs.build --kit <output>.
Only the two named GLBs and their import catalogue are written.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
from . import orders, subjects, sculpt

FOLDER = "/Game/Art/Modular/MeridianReliefs"
SCHEMA = "meridian_reliefs_v1"
MANIFEST = "meridian_reliefs_manifest.json"
PARTS = ("rv01_tide", "rv01_sky")


def make(name):
    if name not in PARTS:
        raise ValueError(name)
    piece = sculpt.panel()
    m = piece.elevation()
    orders.build(m, name == "rv01_sky")
    orders.returns(piece, name == "rv01_sky")
    (subjects.sky if name == "rv01_sky" else subjects.tide)(m)
    return piece


def publish(directory):
    directory.mkdir(exist_ok=True, parents=True)
    names = []
    for pid in PARTS:
        piece = make(pid)
        record, = piece.export(pid, directory)
        if record["glass"] or record.get("collision_triangles"):
            raise ValueError(f"Unexpected pane or solid in {pid}")
        record["moving"] = False
        record["signature"] = sha256((directory / f"{pid}.glb").read_bytes()).hexdigest()
        names.append(record)
        print(pid, record["triangles"], record["bounds_min"], record["bounds_max"], flush=True)
    data = dict(schema=SCHEMA, folder=FOLDER, parts=names)
    (directory / MANIFEST).write_text(json.dumps(data, indent=2, allow_nan=False)+"\n")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", required=True, type=Path)
    publish(parser.parse_args().kit)
