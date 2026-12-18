"""Site-space references for the commercial street pilot."""
from __future__ import annotations
import json
from pathlib import Path
from ..arcades import access,layout,plan as arcades

ROOT=arcades.ROOT
HERE=Path(__file__).resolve().parent
KIT=ROOT/"SourceAssets/generated/loc_kit/meridian_streets"
FOLDER="/Game/Art/Modular/MeridianStreets"
SCHEMA="meridian_streets_v1"
OUT=ROOT/"Content/Places/meridian_next_streets_v1.json"
MANIFEST="meridian_streets_manifest.json"
GEOMETRY=ROOT/"Content/Data/World/meridian_next_geometry.json"
LIBRARY=(430.84,908.53,12.50,.0)
SQUARE=(400.,880.,11.39,.0)
TEA=(-351.6,812.4,23.64,.0)
CIVIC=(-61.06,348.5,3.64,-90.)
STAIR=(-334.22,834.624,23.64)
WHEEL="/Game/Art/Modular/WinterGarden/SM_wg01_wheel.SM_wg01_wheel"
SIGNALS=((400.,880.,11.39),(520.,880.,11.50))
RADIUS=.386
AXLE=1.49
GAUGE=1.051
WIDTH=2.56
LENGTH=4.70
HEIGHT=2.73
ZEBRA=12.25
VAN=(443.5,887.92)
DEPOT=(-72.08,348.5)


def package(pid):
    return f"{FOLDER}/SM_{pid}.SM_{pid}"


def chunks():
    return json.loads(GEOMETRY.read_text())["chunks"]


def load(directory=KIT,layer=None):
    city,extras=layout.inputs()
    gallery=json.loads(arcades.OUT.read_text())
    omitted=set()
    if layer:
        ids=gallery["block_part_ids"]
        index=len(ids)
        ids.extend(layer["block_part_ids"])
        gallery["instances"].extend([[row[0]+index,*row[1:]]for row in layer["instances"]])
        # Keep original host indices when composing overlays.
        for change in layer.get("streets",[]):
            host=change["host"]
            row=city["instances"][host]
            assert city["block_part_ids"][row[0]]==change["part"] and row[2:]==change["before"]
            if change["after"]:
                row[2:]=change["after"]
            else:
                omitted.add(host)
    return access.City(city,extras,gallery,directory,omit_base=omitted)
