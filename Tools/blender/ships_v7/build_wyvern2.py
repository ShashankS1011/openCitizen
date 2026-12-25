"""Builds the second Wyvern: python3 Tools/blender/ships_v7/build_wyvern2.py. Writes SourceAssets/generated/ships_v7/wyvern_mk2."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_wyvern_refit as first
import wyvern2_cabin as cabin
import wyvern2_dash as dash
import wyvern2_hull as hull
from wyvern_refit_mesh import Glb

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT/"SourceAssets/generated/ships_v7/wyvern_mk2"
# Two tones and one colour: warm pale plates, a blue-black hull under them, burnt orange in four places.
PALETTE = {
    "Ash": ("918e85", .56, .06), "Stone": ("b4b0a4", .60, .04), "Graphite": ("343a41", .54, .14), "Slate": ("50565b", .55, .12), "Ember": ("a8471d", .52, .06),
    "Cover": ("565b5d", .80, .02), "Liner": ("5f605d", .78, .02), "Pad": ("7b756b", .82, .02), "Shade": ("212325", .94, .0), "Straw": ("7d6a49", .38, .78), "Blued": ("3d4660", .36, .80), "Drive": ("46a9dc", .40, .0), "Rose": ("ffb070", .40, .10),
    "Scorched": ("5b514b", .52, .55), "Worn": ("7f8488", .40, .55), "Seal": ("14171a", .72, .05), "Carbon": ("1f2428", .50, .15), "Steel": ("8c9399", .34, .80),
    "Gun": ("2b2f33", .36, .72), "Fastener": ("5d6266", .45, .55), "Optic": ("0d1720", .12, .20), "Lamp": ("ffeac1", .40, .10), "Lock": ("8dffc0", .40, .10), "Amber": ("ff9951", .35, .10), "Port": ("fb4020", .26, .10), "Stbd": ("34edbc", .26, .10), "Cool": ("8ff4ff", .40, .10), "Glass": ("0c1a22", .05, .0), "Shell": ("0c1a22", .05, .0),
}


# What the first hull drew on the outside. Its rooms stay until they are made anew.
OUTSIDE = ("wyvern_v7_airframe", "wyv7_bespoke_", "wyv7_pylon_")
OLD_DASH = "wyv7_pilot_mfd_wrap"


def rooms(place=None, tones=(("hull_slate", "TYW_Cover"), ("hull_gunmetal", "TYW_Graphite"), ("trim_carbon", "TYW_Carbon"))):
    """The first ship's rooms with everything later put into them, and nothing of its outside. `place(hull)` lays another dash."""
    hull = Glb(first.BLUEPRINT/"wyvern_v7_hull_static.glb")
    first.restore_airframe(hull, first.BLUEPRINT/"wyvern_v7.glb")
    first.expose_baked_wear(hull)
    first.split_pilot_controls(hull)
    first.navigator.install(hull, first.chair.separate(hull))
    nodes, names = hull.doc["nodes"], [m["name"] for m in hull.doc["materials"]]
    for mesh in hull.doc["meshes"]:
        mesh["primitives"] = [p for p in mesh["primitives"] if "decal_stencil" not in names[p["material"]]]
    gone = [i for i, node in enumerate(nodes) if "mesh" in node and node.get("name", "").startswith(OUTSIDE)]
    if len(gone) < 15:
        raise ValueError(f"Only {len(gone)} outside parts found in the first hull")
    for i in gone+[next(i for i, node in enumerate(nodes) if node.get("name") == OLD_DASH)]:
        nodes[i].pop("mesh")
    m = first.Mesh()
    first._interior(m)
    first.chair.runners(m)
    cabin.fit(m)
    m.add_to(hull, "wyvern2_rooms", first.PALETTE)
    cabin.strip(hull)
    cabin.build().add_to(hull, "wyvern2_cabin", PALETTE, prefix="TYW_")
    if place:
        place(hull)
    else:
        dash.build().add_to(hull, "wyvern2_dash", PALETTE, prefix="TYW_")
    retone(hull, tones)
    return hull


def retone(doc, tones):
    """The consoles of the stick and the throttles stay as they are and take the tones of the dash above them."""
    names = [m["name"] for m in doc.doc["materials"]]
    node = next(n for n in doc.doc["nodes"] if n.get("name") == "wyv7_pilot_hotas" and "mesh" in n)
    done = 0
    for part in doc.doc["meshes"][node["mesh"]]["primitives"]:
        new = next((tone for old, tone in tones if names[part["material"]].endswith(old)), None)
        if new:
            part["material"] = names.index(new)
            done += 1
    if done != 3:
        raise ValueError(f"The pilot's consoles have changed: {done} parts found")


def build(output=OUT, inside=True):
    output.mkdir(parents=True, exist_ok=True)
    skin = hull.outside()
    if inside:
        doc = rooms()
        skin.add_to(doc, "wyvern2_skin", PALETTE, prefix="TYW_")
        doc.write(output/"wyvern2.glb")
    pieces = {"skin": skin, "glass": hull.canopy_glass(), "spoiler_port": hull.airbrake(), "spoiler_stbd": hull.airbrake().mirrored(), "wyvern2_refit_c": hull.solid(), **{name: make() for name, make in dash.LIVE.items()}}
    at, way = hull.airbrake_hinge()
    report = {"palette": PALETTE, "guns": hull.GUNS, "airbrake": {"at": at.round(4).tolist(), "axis": way.round(4).tolist()}, "meshes": {}}
    for name, piece in pieces.items():
        doc = Glb()
        piece.add_to(doc, "wyvern2_"+name, PALETTE, prefix="TYW_")
        doc.write(output/f"{name}.glb")
        report["meshes"][name] = {"filename": f"{name}.glb", "triangles": piece.count()}
    report["meshes"]["hull_static"] = {"filename": "wyvern2.glb"}
    (output/"manifest.json").write_text(json.dumps(report, indent=1))
    return report


if __name__ == "__main__":
    print(json.dumps({k: v for k, v in build(inside="--skin" not in sys.argv).items() if k != "palette"}))
