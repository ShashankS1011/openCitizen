#!/usr/bin/env python3
"""Build a second skin and a bridge for the Halcyon V7 around the rooms, ramp, legs and turrets of the first.

    python3 Tools/blender/ships_v7/build_halcyon_refit.py [--output folder]

No Blender and no network. The first hull stays as it is.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bridge      # noqa: E402
import halcyon_hull as hull      # noqa: E402
import shrike_cockpit as cockpit      # noqa: E402
from build_kestrel_refit import PALETTE as SISTER, YARD, _moved, _write, reseat, solid      # noqa: E402
from shrike_hull import _tube, skin_box      # noqa: E402
from shrike_skin import Skin, pchip      # noqa: E402
from wyvern_refit_mesh import Glb      # noqa: E402
sys.path.insert(1, str(HERE.parents[1]/"unreal"))
from import_halcyon_refit import YARD_PAINT      # noqa: E402

FIRST, OUTPUT = YARD/"halcyon_v7", YARD/"halcyon_refit"
PREFIX = "TYH_"
# The Wyvern's yard: warm pale plates, blue-grey steel, ember. Inside, brown leather and warm lamps.
PALETTE = {**SISTER, "Ash": ("918e85", .56, .06), "Stone": ("b4b0a4", .60, .04), "Graphite": ("343a41", .54, .14), "Slate": ("50565b", .55, .12), "Haze": ("726f69", .57, .07), "Ember": ("a8471d", .52, .06),
           "Trim": ("4d5257", .56, .10), "Pad": ("4a352a", .74, .0), "Dash": ("23272b", .86, .02), "Drive": ("46a9dc", .40, .0), "Line": ("e0a56a", .45, .0), "Lamp": ("ffeac1", .40, .10)}
# What the new skin and the new bridge replace. Rooms, component bays, seats, ramp, legs and the locks in the flanks stay.
GONE = ("halcyon_v7_hull_exterior", "prow_chin_sensor", "mfd_console_wrap", "overhead_breakers", "hotas")
STAYS = "flank_docking_collar"
PILOT = np.array((20.09, 0., 4.50))
FLOOR, HELM = 3.18, 19.46
CREW = (((18.30, 1.52, FLOOR), ("SCAN", "HOLD", "MARK", "JAM", "RANGE", "GAIN"), True), ((18.30, -1.52, FLOOR), ("ARM", "TRACK", "LASER", "CHAFF", "RATE", "ZOOM"), False),
        ((16.45, 1.92, FLOOR), ("PLANT", "COOL", "FUEL", "VENT", "LOAD", "TRIM"), False), ((16.45, -1.92, FLOOR), ("LINK", "FLEET", "CHART", "LOG", "RANGE", "GAIN"), True))
OLD_WALL = (np.array((14.60, -3.6, 3.0)), np.array((20.6, 3.6, 5.8)))      # the first bulkhead and the strip on the floor of the bridge


def cut(doc, name, box):
    """Takes the triangles that lie wholly in a box out of a node."""
    node = next(n for n in doc.doc["nodes"] if n.get("name") == name)
    parts = doc.doc["meshes"][node["mesh"]]["primitives"]
    for part in list(parts):
        p = np.asarray(doc.read(part["attributes"]["POSITION"]), float)
        p = np.stack((p[:, 0], -p[:, 2], p[:, 1]), 1)
        f = np.array(doc.read(part["indices"])).reshape(-1, 3)
        inside = ((p >= box[0]) & (p <= box[1])).all(1)[f].all(1)
        if inside.all():
            parts.remove(part)
        elif inside.any():
            part["indices"] = doc.add(f[~inside].reshape(-1, 1).astype("<u4"), "indices")


def lining():
    """The dark hull behind the panels of the rooms."""
    skin = Skin()
    for x0, x1, y, low, high in ((-16.55, -10.55, 4.44, -.27, 3.10), (-10.55, -.45, 5.44, -.27, 6.16), (-.45, 8.45, 3.62, -.27, 2.94), (-.45, 14.90, 1.86, 2.97, 6.02)):
        ring = lambda x: np.array([(x, a, b) for a, b in ((-y, low), (y, low), (y, high), (0., high+.02), (-y, high))])
        _tube(skin, [ring(x0), ring(x1)], "Dark", inward=True)
    # Over the engine room: ribs from wall to wall, plates between them, a lamp along either side.
    ribs = np.linspace(-9.9, -1.1, 7)
    for x in ribs:
        skin_box(skin, (x, 0., 6.055), (.16, 10.8, .20), "Trim")
        for k in (-1., 1.):
            skin_box(skin, (x, k*5.28, 5.86), (.14, .28, .30), "Trim")
    for a, b in zip(ribs[:-1], ribs[1:]):
        for y, w in ((0., 2.7), (-2.65, 1.9), (2.65, 1.9), (-4.55, 1.5), (4.55, 1.5)):
            skin_box(skin, ((a+b)/2., y, 6.135), (b-a-.26, w-.08, .04), "Graphite")
        for k in (-1., 1.):
            skin_box(skin, ((a+b)/2., k*3.72, 6.105), (b-a-.40, .10, .030), "Lamp")
    # Where a room is wider than the one behind it: the wall between them, seen from the wider one.
    walls = [(-10.55, 1., (5.44, -.27, 6.16), (1.30, 0., 2.60)), (-.45, -1., (5.44, -.27, 6.16), None), (8.45, -1., (3.62, -.27, 2.94), None)]
    for x, way, (y, low, high), hole in walls:
        if hole is None and x > 0.:
            q = np.array([(x, a, b) for a, b in ((-y, low), (y, low), (y, high), (-y, high))])
            skin.flat("Dark", [(q[0], q[1], q[2]), (q[0], q[2], q[3])], np.tile((way, 0., 0.), (2, 1)))
    # The step from the frame of the ramp to the hold.
    w, low, high = hull.DOOR
    a = np.array([(-16.55, y, z) for y, z in ((-4.44, -.27), (4.44, -.27), (4.44, 3.10), (0., 3.12), (-4.44, 3.10))])
    b = np.array([(-16.55, y, z) for y, z in ((-w, low), (w, low), (w, high), (0., high), (-w, high))])
    t = np.concatenate([np.stack((a, np.roll(a, -1, 0), np.roll(b, -1, 0)), 1), np.stack((a, np.roll(b, -1, 0), b), 1)])
    skin.flat("Trim", t, np.tile((1., 0., 0.), (len(t), 1)))
    return skin


def helm(doc):
    off = PILOT-cockpit.EYE

    def edge(x):
        return pchip(hull.SHELL.rows[:, 0], hull.SHELL.rows[:, 5:7], np.asarray(x, float)+off[0])-np.array((0., off[2]))
    panels, hardware = cockpit.build(cockpit.Site(
        sill=edge, end=3.80, demist=False, alone=False,
        wings=((("GEAR", "LAND LT", "NAV LT"), ("MASTER ARM", "GUNS", "SHIELD")), (("RAMP", "DEFOG", "FLOOD"), ("DAMPER", "COOL", "IFF")))))
    return panels.moved(lambda q: q+off).add_to(doc, "halcyon_refit_cockpit_pilot", PALETTE), _moved(hardware, off).add_to(doc, "halcyon_refit_switches_pilot", PALETTE)


def in_yard_paints(doc, repaint, palette=PALETTE):
    """Puts the old rooms and fittings in the paints the importer gives them anyway: one slot a paint, or the hull has more than the 64 it may."""
    materials = doc.doc["materials"]
    own = {m["name"][4:]: i for i, m in enumerate(materials) if m["name"].startswith("TYR_")}
    new = {}
    for i, m in enumerate(list(materials)):
        name = m["name"].lower()
        paint = None if m["name"].startswith("TYR_") else next((v for k, v in repaint.items() if k in name), None)
        if paint and paint not in own:
            color, rough, metal = palette[paint]
            own[paint] = doc.material("TYR_"+paint, [(int(color[k:k+2], 16)/255.)**2.2 for k in (0, 2, 4)], rough, metal)
        if paint:
            new[i] = own[paint]
    for mesh in doc.doc["meshes"]:
        for p in mesh["primitives"]:
            p["material"] = new.get(p.get("material"), p.get("material"))
    return len(new)


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    report = {"palette": PALETTE, "meshes": {}}
    doc = Glb(FIRST/"halcyon_v7_hull_static.glb")
    nodes = doc.doc["nodes"]
    gone = lambda n: any(k in n for k in GONE) or ("hal7_bespoke_" in n and STAYS not in n)
    for scene in doc.doc["scenes"]:
        scene["nodes"] = [i for i in scene["nodes"] if not gone(nodes[i].get("name", ""))]
    kept = {i for scene in doc.doc["scenes"] for i in scene["nodes"]}
    for i, node in enumerate(nodes):
        if i not in kept and "mesh" in node:
            node.pop("mesh")
    cut(doc, "halcyon_v7_interior_shell", OLD_WALL)
    skin = hull.outside().add(hull.canopy_frame())
    counts = skin.add_to(doc, "halcyon_refit_skin", PALETTE)
    lining().add_to(doc, "halcyon_refit_cabin", PALETTE)
    inside = {"pilot": helm(doc)[0]}
    walls, bits = bridge.room(hull.SHELL, (hull.BULKHEAD, HELM), FLOOR, (1.42, 2.50), 3.0, corner=.56, glass=hull.GLASS[0], joints=(hull.BULKHEAD+.02, 16.50, 17.95, HELM-.01))
    desks, more = bridge.desks(CREW)
    inside["bridge"] = walls.add(desks).add_to(doc, "halcyon_refit_bridge", PALETTE)
    bits.add_to(doc, "halcyon_refit_floor", PALETTE)
    more.add_to(doc, "halcyon_refit_stations", PALETTE)
    reseat(doc, lambda name: "pilot_seat" in name)
    in_yard_paints(doc, YARD_PAINT)
    _write(doc, output/"halcyon_refit.glb", PREFIX)
    report["meshes"]["hull_static"] = {"filename": "halcyon_refit.glb", "skin": counts, "cockpit": inside, "skin_triangles": skin.count()}
    doc = Glb()
    counts = hull.canopy_glass().add_to(doc, "halcyon_refit_glass", PALETTE)
    _write(doc, output/"halcyon_refit_glass.glb", PREFIX)
    report["meshes"]["glass"] = {"filename": "halcyon_refit_glass.glb", "skin": counts}
    solid(output/"halcyon_refit_c.glb", FIRST/"halcyon_v7_c.glb", ((26.90, 25.10), ), 4)
    (output/"manifest.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    print(json.dumps(build(parser.parse_args().output)["meshes"], indent=1))
