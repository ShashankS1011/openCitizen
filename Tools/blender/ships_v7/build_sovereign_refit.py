#!/usr/bin/env python3
"""Build a second skin and a bridge for the Sovereign V7 around the rooms, ramp, legs and turrets of the first.

    python3 Tools/blender/ships_v7/build_sovereign_refit.py [--output folder]

No Blender and no network. The first hull stays as it is.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np      # noqa: E402

import bridge      # noqa: E402
import shrike_cockpit as cockpit      # noqa: E402
import sovereign_hull as hull      # noqa: E402
from build_kestrel_refit import PALETTE as SISTER, YARD, _moved, _write, reseat      # noqa: E402
from build_halcyon_refit import in_yard_paints      # noqa: E402
from shrike_hull import skin_box      # noqa: E402
from shrike_skin import Skin, _slice, pchip      # noqa: E402
from wyvern_refit_mesh import Glb, Mesh      # noqa: E402
from import_sovereign_refit import OLD_PARTS, YARD_PAINT      # noqa: E402

FIRST, OUTPUT = YARD/"sovereign_v7", YARD/"sovereign_refit"
PREFIX = "TYS_"
# Aurelian's yard: pearl and dark bronze. Inside, ivory leather and warm lamps.
PALETTE = {**SISTER, "Ash": ("b0a38c", .52, .08), "Stone": ("c2b9a6", .58, .04), "Haze": ("8c7a5f", .50, .20), "Slate": ("5e4c3b", .50, .26), "Graphite": ("392e26", .50, .22), "Ember": ("a98650", .34, .85),
           "Trim": ("5a544b", .54, .10), "Pad": ("8d8271", .72, .0), "Dash": ("26231f", .86, .02), "Drive": ("5aa6e0", .40, .0), "Line": ("d9b679", .45, .0), "Lamp": ("ffeac1", .40, .10)}
GONE = ("sovereign_v7_hull_exterior", "sov7_bespoke_", "aft_sensor_spire", "port_escape_pods", "prow_chevron_arch", "dorsal_vls", "bridge_helm_wrap", "pilot_hotas", "bridge_ceil", "bridge_status_bar", "bridge_deck", "bridge_cic_port", "bridge_cic_stbd")
# Fittings of the bridge that stay, and how far they move (glTF: forward, up, starboard): the captain and the table stand further aft, so that one gets to the helm.
MOVED = {"sov7_bridge_cic_servers": (-1.03, 0., -1.70), "sov7_bridge_capt_throne": (-1.40, 0., 0.), "sov7_bridge_holo_table": (-1.10, 0., 0.)}
FLOOR, HELM = 3.30, 18.61
PILOT = np.array((19.24, 0., 4.62))      # his eye, about the middle line of the bridge as everything in the room
CREW = (((17.20, 2.55, FLOOR), ("SCAN", "DORSAL", "MARK", "JAM", "RANGE", "GAIN"), True), ((17.20, -2.55, FLOOR), ("ARMS", "CLAW", "LASER", "BOW", "RATE", "ZOOM"), False))
# What people and shots meet: x, y and z from and to.
SOLID = ((-15.8, -1.2, -5.1, 5.1, -.56, -.04), (-2.2, 10.6, -4.9, 4.9, 2.95, 3.29), (-14.9, -2.1, 3.33, 5.18, 3., 3.28), (-14.9, -7.25, -5.18, -3.33, 3., 3.28), (-4.05, -2.1, -5.18, -1.83, 3., 3.28),
         (-7.33, -3.97, -4.18, -2.83, -.18, 3.28), (-15.7, 4.5, -5.48, -4.92, -.1, 3.3), (-15.7, 4.5, 4.92, 5.48, -.1, 3.3), (-23.6, -12.8, -14.05, -9.25, 3.15, 7.35), (-23.6, -12.8, 9.25, 14.05, 3.15, 7.35),
         # the floors of bridge and lobby, the lobby's walls, the nose
         (10.2, 21.4, -9.6, -1.6, 2.95, 3.29), (10.2, 12.4, -1.6, 1.3, 2.95, 3.29), (12.30, 12.42, -2.6, 1.2, 3.29, 5.6), (10.5, 12.4, 1.10, 1.22, 3.29, 5.6), (21.4, 23.30, -8.4, -2.8, 2.2, 3.30),
         # the vault, in steps, the roof of the bridge, and floor and roof of the bay
         (-17., 4., -5.5, 5.5, 7., 8.4), (4., 10.4, -4.5, 4.5, 6.6, 7.), (-16., 8., 5.5, 10.4, 5., 6.2), (-16., 8., -10.4, -5.5, 5., 6.2), (10.4, 16., -8.4, -2.8, 6.2, 6.5), (13.5, 17.6, .2, 4.3, 2., 2.17), (12.6, 17.6, -.5, 5.2, 3.86, 4.2))
PIVOTS = {"fore": (6.92, -.38), "aft": (7.42, -.38)}      # hinges of the gear doors, from her report


def clip(skin, axis, at, low):
    """The part of a skin on one side of a plane."""
    out = Skin()
    for paint in skin.p:
        p, n = np.concatenate(skin.p[paint]), np.concatenate(skin.n[paint])
        inside = (p[:, :, axis] <= at) == low
        whole = inside.all(1)
        out.p[paint].append(p[whole])
        out.n[paint].append(n[whole])
        for q, m in zip(p[inside.any(1) & ~whole], n[inside.any(1) & ~whole]):
            poly = _slice([tuple(v) for v in q], axis, at, low)
            if len(poly) > 2:
                poly = np.array(poly)
                t = np.stack((np.repeat(poly[:1], len(poly)-2, 0), poly[1:-1], poly[2:]), 1)
                out.p[paint].append(t)
                out.n[paint].append(np.tile(m.mean(0), (len(t), 3, 1)))
    return out


def lobby():
    """The corner between the door of the corridor and the bridge, and the wide opening between them."""
    skin, m = Skin(), Mesh()
    (x0, x1), y0 = hull.LOBBY, hull.SIDE
    y1, z0, z1 = 1.10-hull.OFF, FLOOR, FLOOR+2.26
    mid, wide, long, middle = (x0+x1)/2., y1-y0, x1-x0, (y0+y1)/2.
    skin_box(skin, (mid, middle, z0-.024), (long+.1, wide+.1, .04), "Seal")
    m.box((mid, middle, z0+.001), (long-.16, wide-.10, .010), "Graphite", .05, .003)
    for y in np.arange(y0+.12, y1-.10, .14):
        m.box((mid, y, z0+.008), (long-.50, .030, .005), "Trim", .006, .0015)
    skin_box(skin, (mid, middle, z1+.03), (long+.1, wide+.1, .06), "Trim")
    for k in (-1., 1.):
        m.box((mid+k*.52, middle, z1-.008), (.16, wide-.5, .016), "Lamp", .03, .003)
    m.box((mid, middle, z1-.012), (.62, wide-.24, .024), "Pad", .05, .010)
    for (x, y), size, along in (((x1+.03, middle), (.06, wide), 1), ((mid, y1+.03), (long, .06), 0)):
        skin_box(skin, (x, y, (z0+z1)/2.), (*size, z1-z0), "Trim")
        n = 3 if along else 1
        for i in range(n):
            w = (wide if along else long)/n
            c = (x-.036, y0+w*(i+.5)) if along else (mid, y-.036)
            for z, tall, tone in ((.32, .46, "Graphite"), (1.24, 1.26, "Pad"), (2.06, .26, "Graphite")):
                m.box((*c, z0+z), (.020, w-.05, tall) if along else (w-.08, .020, tall), tone, .04, .008)
    skin_box(skin, (x0+.02, y0+.20, (z0+z1)/2.), (.06, .42, z1-z0), "Trim")
    # Over the opening up to the roof, and the end of the wall beside it.
    skin_box(skin, (mid, y0+.03, z1+.30), (long+.10, .06, .62), "Trim")
    skin_box(skin, (x1+.03, y0+.62, z1+.24), (.06, 1.28, .50), "Trim")
    for x in (x0+.05, x1-.02):
        m.box((x, y0+.02, (z0+z1)/2.), (.13, .16, z1-z0), "Graphite", .02, .010)
    m.box((mid, y0+.02, z1-.03), (long+.04, .16, .13), "Graphite", .02, .010)
    m.box((mid, y0+.02, z0+.006), (long-.10, .13, .014), "Carbon", .02, .004)
    return skin, m


def helm():
    off = PILOT-cockpit.EYE

    def edge(x):
        return pchip(hull.POD.rows[:, 0], hull.POD.rows[:, 5:7], np.asarray(x, float)+off[0])-np.array((0., off[2]))
    panels, hardware = cockpit.build(cockpit.Site(
        sill=edge, end=3.60, demist=False, alone=False,
        wings=((("GEAR", "LAND LT", "NAV LT"), ("MASTER ARM", "GUNS", "SHIELD")), (("RAMP", "DEFOG", "FLOOD"), ("ARMS", "COOL", "IFF")))))
    return panels.moved(lambda q: q+off), _moved(hardware, off)


def seats(doc):
    """The chair of the pilot at the two desks as well, turned as they are."""
    nodes = doc.doc["nodes"]
    first = next(n for n in nodes if n.get("name") == "sov7_pilot_seat")
    for (x, y, _), labels, _ in CREW:
        a = math.atan2(-.28*np.sign(y), .96)
        c, s = math.cos(a/2.), math.sin(a/2.)
        qx, qy, qz, qw = first["rotation"]      # (about the vertical, glTF's second axis)
        node = {**first, "name": "sovereign_refit_seat_"+("port" if y > 0. else "stbd"), "rotation": [c*qx+s*qz, c*qy+s*qw, c*qz-s*qx, c*qw-s*qy]}
        node["translation"] = [x, first["translation"][1], -(y+hull.OFF)]
        nodes.append(node)
        doc.doc["scenes"][0]["nodes"].append(len(nodes)-1)


def solid(path):
    m = Mesh()
    for x0, x1, y0, y1, z0, z1 in SOLID:
        m.box(((x0+x1)/2., (y0+y1)/2., (z0+z1)/2.), (x1-x0, y1-y0, z1-z0), "Carbon")
    doc = Glb()
    m.add_to(doc, "sovereign_v7_collision", PALETTE)
    _write(doc, path, PREFIX)


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    report = {"palette": PALETTE, "meshes": {}}
    doc = Glb(FIRST/"sovereign_v7_hull_static.glb")
    nodes = doc.doc["nodes"]
    for scene in doc.doc["scenes"]:
        scene["nodes"] = [i for i in scene["nodes"] if not any(k in nodes[i].get("name", "") for k in GONE)]
    kept = {i for scene in doc.doc["scenes"] for i in scene["nodes"]}
    for i, node in enumerate(nodes):
        if i not in kept and "mesh" in node:
            node.pop("mesh")
    for node in nodes:
        if node.get("name") in MOVED:
            node["translation"] = [a+b for a, b in zip(node["translation"], MOVED[node["name"]])]
    skin = hull.outside()
    counts = skin.add_to(doc, "sovereign_refit_skin", PALETTE)
    place = lambda q: q+np.array((0., hull.OFF, 0.))
    room, bits = bridge.room(hull.POD, (hull.LOBBY[0], HELM), FLOOR, None, hull.SIDE, glass=hull.GLASS[0], joints=(hull.LOBBY[0]+.02, hull.LOBBY[1], 14.35, 16.45, HELM-.01))
    # Its port side is open to the lobby.
    room = clip(room, 1, hull.SIDE, True).add(clip(clip(room, 1, hull.SIDE, False), 0, hull.LOBBY[1], False))
    desks, more = bridge.desks(CREW)
    corner, frame = lobby()
    panels, hardware = helm()
    inside = {"bridge": room.add(desks).add(corner).moved(place).add_to(doc, "sovereign_refit_bridge", PALETTE), "pilot": panels.moved(place).add_to(doc, "sovereign_refit_cockpit_pilot", PALETTE)}
    for name, mesh in (("floor", bits), ("stations", more), ("lobby", frame), ("switches_pilot", hardware)):
        _moved(mesh, (0., hull.OFF, 0.)).add_to(doc, "sovereign_refit_"+name, PALETTE)
    reseat(doc, lambda name: "pilot_seat" in name)
    seats(doc)
    in_yard_paints(doc, YARD_PAINT, PALETTE)
    _write(doc, output/"sovereign_refit.glb", PREFIX)
    report["meshes"]["hull_static"] = {"filename": "sovereign_refit.glb", "skin": counts, "cockpit": inside, "skin_triangles": skin.count()}
    solid(output/"sovereign_refit_c.glb")
    doc = Glb()
    counts = hull.glass().add_to(doc, "sovereign_refit_glass", PALETTE)
    _write(doc, output/"sovereign_refit_glass.glb", PREFIX)
    report["meshes"]["glass"] = {"filename": "sovereign_refit_glass.glb", "skin": counts}
    (output/"parts").mkdir(exist_ok=True)
    # Legs and ramp as they were, in her paints; the doors of the legs are new.
    for part in OLD_PARTS:
        if not part.endswith("_door"):
            doc = Glb(FIRST/f"parts/sovereign_v7_{part}.glb")
            in_yard_paints(doc, YARD_PAINT, PALETTE)
            _write(doc, output/f"parts/sovereign_v7_{part}.glb", PREFIX)
    for (x, y), end in zip(hull.GEAR, PIVOTS):
        for side, name in ((1., "port"), (-1., "stbd")):
            doc = Glb()
            part = f"sovereign_v7_gear_{end}_{name}_door"
            hull.gear_door(x, y, side, PIVOTS[end]).add_to(doc, part, PALETTE)
            _write(doc, output/f"parts/{part}.glb", PREFIX)
    (output/"manifest.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    print(json.dumps(build(parser.parse_args().output)["meshes"], indent=1))
