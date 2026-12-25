#!/usr/bin/env python3
"""Build a second skin and cockpit for the Shrike V7 around the engines, bays, guns and gear of the first.

    python3 Tools/blender/ships_v7/build_shrike_refit.py [--output folder]

No Blender and no network. The first hull stays as it is.
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shrike_cockpit as cockpit      # noqa: E402
import shrike_hull as hull      # noqa: E402
from shrike_hull import skin_box      # noqa: E402
from ship_lines import nozzle, snout      # noqa: E402
from shrike_skin import Skin    # noqa: E402
from wyvern_refit_mesh import Glb      # noqa: E402

ROOT = HERE.parents[2]
YARD = ROOT/"SourceAssets/generated/ships_v7"
FIRST, OUTPUT = YARD/"shrike_v7", YARD/"shrike_refit"
# Hex colour for previews, roughness, metal. import_shrike_refit.py makes the game's paints from the same table.
PALETTE = {
    "Ash": ("6a7076", .56, .10), "Stone": ("a19f97", .58, .06), "Graphite": ("363c43", .54, .14), "Wine": ("74202b", .50, .08),
    "Straw": ("7d6a49", .38, .78), "Blued": ("3d4660", .36, .80), "Drive": ("46a9dc", .40, .0),
    "Slate": ("4d545b", .55, .12), "Rose": ("ff5a66", .40, .10),
    "Scorched": ("5b514b", .52, .55), "Worn": ("7f8488", .40, .55), "Seal": ("14171a", .72, .05), "Carbon": ("1f2428", .50, .15), "Steel": ("8c9399", .32, .75), "Gun": ("4b4d50", .36, .80),
    "Fastener": ("5d6266", .45, .55), "Optic": ("0d1720", .12, .20), "Port": ("fb4020", .26, .10), "Stbd": ("34edbc", .26, .10), "Glass": ("0c1a22", .06, .0), "Shell": ("0c1a22", .05, .0),
    # Cockpit: nothing that shines into the glass.
    "Dash": ("23272a", .88, .0), "Trim": ("3b4145", .62, .10), "Dark": ("23282c", .80, .05), "Pad": ("2a2725", .90, .0), "Grip": ("1b1d1f", .78, .0),
    "Key": ("565c60", .55, .05), "Ink": ("d9d7c9", .60, .0), "Lamp": ("ffeac1", .40, .10), "Amber": ("ff9951", .35, .10),
}
# What the new skin replaces. Bay modules, wing guns and seat stay.
GONE = ("shrike_v7_airframe", "stealth_2d_nozzle", "chin_cannon_bay", "spine_louver", "elevon_pod", "mandible_intake", "eots_prism", "s1_maintenance_deck", "wingroot_strake", "pilot_mfds", "pilot_hotas")


# The old seat in the colours of the new cockpit.
SEAT = {"ceramic_white": "Trim", "hull_slate": "Trim", "gunmetal": "Dark", "accent_amber": "Graphite", "fabric_seat": "Pad", "hazard_yellow": "Wine", "accent_crimson": "Wine",
        "frame_dark": "Dark", "stencil": "Dark", "titanium_bare": "Steel", "heatblued": "Steel", "hose_rubber": "Seal", "trim_carbon": "Carbon"}


def reseat(doc):
    names = [m.get("name", "") for m in doc.doc["materials"]]
    for node in doc.doc["nodes"]:
        if cockpit.NEST and node.get("name", "").endswith("_seat"):
            node.pop("mesh", None)          # (hers comes with fighter3_nest.py)
        if "mesh" in node and node.get("name", "").endswith("_seat"):
            for part in doc.doc["meshes"][node["mesh"]]["primitives"]:
                paint = next((v for k, v in SEAT.items() if k in names[part["material"]]), None)
                if paint:
                    part["material"] = names.index("TYR_"+paint)


def solid(target):
    """The old boxes that people and shots meet, the front ones drawn in to the new nose."""
    raw = bytearray((FIRST/"shrike_v7_c.glb").read_bytes())
    n = struct.unpack_from("<I", raw, 12)[0]
    doc, start = json.loads(raw[20:20+n]), 28+n
    for part in doc["meshes"][0]["primitives"]:
        a = doc["accessors"][part["attributes"]["POSITION"]]
        view = doc["bufferViews"][a["bufferView"]]
        at = start+view.get("byteOffset", 0)+a.get("byteOffset", 0)
        p = np.ndarray((a["count"], 3), "<f4", raw, at, (view.get("byteStride", 12), 4))
        # (glTF: forward, up, starboard)
        tip, deck = p[:, 0] > 7.1, np.abs(p[:, 0]-4.9) < .01
        p[tip, 0], p[deck, 0] = 6.02, 4.15
        p[tip, 1], p[deck, 1] = np.minimum(p[tip, 1], .30), np.minimum(p[deck, 1], .66)
        p[tip, 2] *= .75
        p[deck, 2] *= .74
        a["min"], a["max"] = p.min(0).tolist(), p.max(0).tolist()
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" "*(-len(text) % 4)
    rest = bytes(raw[20+n:])
    target.write_bytes(struct.pack("<4sII", b"glTF", 2, 20+len(text)+len(rest))+struct.pack("<I4s", len(text), b"JSON")+text+rest)


def ends():
    """The two ends of the ship: the seeker in the blunt front of the nose, and the engines."""
    skin = Skin()
    snout(skin, SimpleNamespace(bow=hull.TIP, _over=hull._across), ((-.40, .05), (0., .05), (.40, .05)))
    for y in (1.02, -1.02):
        nozzle(skin, -8.80, (y, .25), .50, .335, 4.2, long=1.15, petals=18, reach=1.95, rings=5)
    # Between them the hull ends in slats, not in a hole.
    s = np.linspace(0., 10., 81)
    edge = hull._across(np.full_like(s, -7.93), s)
    skin.flat("Carbon", np.stack((edge[:-1], edge[1:], np.tile(edge.mean(0), (80, 1))), 1), np.tile((-1., 0., 0.), (80, 1)))
    for z in np.linspace(.08, .50, 5):
        skin_box(skin, (-7.97, 0., z), (.07, 2.*float(np.interp(z, (0., .20, .46, .60), (.40, .58, .48, .28))), .030), "Scorched", np.array([(.88, 0., -.47), (0., 1., 0.), (.47, 0., .88)]))
    return skin


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    report = {"palette": PALETTE, "meshes": {}}
    doc = Glb(FIRST/"shrike_v7_hull_static.glb")
    nodes = doc.doc["nodes"]
    for scene in doc.doc["scenes"]:
        scene["nodes"] = [i for i in scene["nodes"] if not any(k in nodes[i].get("name", "") for k in GONE)]
    kept = {i for scene in doc.doc["scenes"] for i in scene["nodes"]}
    for i, node in enumerate(nodes):
        if i not in kept and "mesh" in node and any(k in node.get("name", "") for k in GONE):
            node.pop("mesh")
    skin = hull.outside().add(ends())
    counts = skin.add_to(doc, "shrike_refit_skin", PALETTE)
    inside, hardware = cockpit.build()
    within = inside.add_to(doc, "shrike_refit_cockpit", PALETTE)
    hardware.add_to(doc, "shrike_refit_switches", PALETTE)
    if cockpit.DRESS:
        hull.Outside(9).add(cockpit.DRESS(cockpit.SHRIKE)).add_to(doc, "shrike_refit_dash", PALETTE)
    reseat(doc)
    doc.write(output/"shrike_refit.glb")
    report["meshes"]["hull_static"] = {"filename": "shrike_refit.glb", "skin": counts, "cockpit": within, "skin_triangles": skin.count()}
    a = np.radians(hull.OPEN)
    turn = np.array([(1., 0., 0.), (0., np.cos(a), -np.sin(a)), (0., np.sin(a), np.cos(a))])
    lid = hull.hatch().moved(lambda q: (q-hull.HINGE)@turn.T+hull.HINGE)
    for name, filename, piece in (("canopy", "canopy_frame", hull.canopy_frame()), ("canopy_glass", "canopy_glass", hull.canopy_glass()), ("service_hatch_port", "service_hatch_port", lid),
                                  *(("service_hatch_piston_"+k, "service_hatch_piston_"+k, hull.piston(float(np.linalg.norm(b-a)))) for k, (a, b) in hull.pistons().items())):
        doc = Glb()
        counts = piece.add_to(doc, "shrike_refit_"+name, PALETTE)
        doc.write(output/f"shrike_{filename}.glb")
        report["meshes"][name] = {"filename": f"shrike_{filename}.glb", "skin": counts}
    solid(output/"shrike_refit_c.glb")
    (output/"manifest.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    print(json.dumps(build(parser.parse_args().output)["meshes"], indent=1))
