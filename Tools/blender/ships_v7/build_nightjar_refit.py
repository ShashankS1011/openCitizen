#!/usr/bin/env python3
"""Build a second skin and a flight deck for the Nightjar V7 around the cabin, ramp, gear and turret of the first.

    python3 Tools/blender/ships_v7/build_nightjar_refit.py [--output folder]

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
import nightjar_hull as hull      # noqa: E402
import shrike_cockpit as cockpit      # noqa: E402
from bigger_wheels import legs      # noqa: E402
from bridge import station      # noqa: E402
from build_kestrel_refit import PALETTE as SISTER, YARD, _moved, _write, pieces, reseat, solid      # noqa: E402
from shrike_hull import _tube      # noqa: E402
from shrike_skin import Skin, Surface, pchip      # noqa: E402
from wyvern_ink import engrave      # noqa: E402
from wyvern_refit_mesh import Glb, Mesh, norm      # noqa: E402

FIRST, OUTPUT = YARD/"nightjar_v7", YARD/"nightjar_refit"
PREFIX = "TYN_"
# The yard's colours at dusk: a warm dark grey that leans to violet, and cold lamps.
PALETTE = {**SISTER, "Ash": ("55565f", .60, .08), "Slate": ("3d3e47", .57, .10), "Graphite": ("2b2c33", .55, .12), "Stone": ("8f897f", .58, .06), "Line": ("6f8fd0", .45, .0), "Drive": ("7d8ff0", .40, .0)}
# What the new skin and the new flight deck replace. Cabin, component bays, seats, ramp, collar and gear stay.
GONE = ("nightjar_v7_airframe", "njr7_bespoke_", "chin_eoir", "lerx_", "sduct_", "cheek_cannon", "pilot_hud_dash", "pilot_hotas", "ewar_console", "tac_console", "ventral_ord_bay")
# Pieces of the old airframe wholly in one of these stay: what lines the cabin, and the plate the seats stand on.
KEEP = (((-10.2, -2.47, -.30), (5.65, 2.47, 2.75)), ((5.60, -1.62, .00), (13.2, 1.62, .32)))
PILOT = np.array((10.79, 0., 1.60))
CREW = ((8.55, 1.08, .22), (8.55, -1.08, .22))      # seats of the listener and of the gunner, turned a little inwards
WALL, FLOOR = (6.02, 10.22), .22                    # the open part of the flight deck, from the bulkhead to the helm
DOOR = (1.42, 2.66)
X, Y, Z = np.eye(3)


def _knee(x):
    k = pchip(hull.BACK.rows[:, 0], hull.BACK.rows[:, 5:7], np.asarray(x, float))
    return k


def lining(doc):
    """The dark hull behind the wall panels of the cabin, and what the first airframe had in it."""
    skin = Skin()
    ring = lambda x, y, z: np.array([(x, a, b) for a, b in ((-y, -.28), (y, -.28), (y, z), (0., z+.03), (-y, z))])
    _tube(skin, [ring(-10.20, 2.46, 2.80), ring(2.60, 2.46, 2.80), ring(2.62, 1.66, 2.70), ring(5.96, 1.66, 2.66)], "Dark", inward=True)
    # The step from the frame of the ramp to the cabin.
    w, low, high = hull.DOOR
    a, b = ring(-10.20, 2.46, 2.80), np.array([(-10.20, y, z) for y, z in ((-w, low), (w, low), (w, high), (0., high), (-w, high))])
    t = np.concatenate([np.stack((a, np.roll(a, -1, 0), np.roll(b, -1, 0)), 1), np.stack((a, np.roll(b, -1, 0), b), 1)])
    skin.flat("Trim", t, np.tile(X, (len(t), 1)))
    for t in pieces(doc, "nightjar_v7_airframe"):
        p = t.reshape(-1, 3)
        if any((p >= lo).all() and (p <= hi).all() for lo, hi in KEEP):
            skin.flat("Trim" if p[:, 2].max() > .35 else "Dark", t)
    return skin


def deck():
    """The flight deck behind the pilot: walls below the glass, the bulkhead with the door, the flanks of the helm."""
    skin, m = Skin(), Mesh()
    foot = lambda x: np.minimum(_knee(x)[..., 0]-.12, 1.62)

    def wall(x, t):
        x, t = np.broadcast_arrays(np.asarray(x, float), np.asarray(t, float))
        k = _knee(x)
        # Down from the sill, out into the hull, back in to the floor.
        y = pchip([0., .30, .72, 1.], [0., .10, .02, -.0], t)
        return np.stack((x, (k[..., 0]-.045)*(1.-t)+foot(x)*t+y*(k[..., 0] > 0.), (k[..., 1]-.02)*(1.-t)+FLOOR*t), -1)
    at = Surface(wall, (.16, .10), side=1.)
    _, n, _, _ = at.frame([(8., .5)])
    at.side = -1. if n[0][1] > 0. else 1.
    half, bits = Skin(), Mesh()
    at.grid(half, "Seal", np.linspace(*WALL, 28), np.linspace(0., 1., 12), .010)
    cuts = (WALL[0]+.02, 7.40, 8.80, WALL[1]-.01)
    for a, b in zip(cuts[:-1], cuts[1:]):
        for t0, t1, tone in ((.03, .16, "Trim"), (.16, .66, "Pad"), (.66, .90, "Trim"), (.90, .995, "Graphite")):
            q = at.panel(half, [(a, t0), (b, t0), (b, t1), (a, t1)], tone, gap=.004, edge=.012 if tone == "Pad" else .005, lift=.012 if tone == "Pad" else 0.)
            if tone == "Trim":
                at.screws(half, q, pitch=.34, off=.024, radius=.0045)
    x = np.linspace(WALL[0]+.05, WALL[1]-.05, 24)
    for a, b in zip(x[:-1], x[1:]):
        p, q = (np.array((k, float(foot(np.array(k)))-.012, FLOOR+.030)) for k in (a, b))
        half.flat("Lamp", [(p, q, q+Z*.012), (p, q+Z*.012, p+Z*.012)], np.tile(-Y, (2, 1)))
    # A rolled sill, on from the one beside the pilot.
    x = np.linspace(WALL[0], WALL[1], 34)
    e = np.column_stack((x, _knee(x)))
    for (y0, z0), (y1, z1) in (((-.010, -.004), (-.030, .012)), ((-.030, .012), (-.056, .008)), ((-.056, .008), (-.062, -.030))):
        a, b = e+(0., y0, z0), e+(0., y1, z1)
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        half.flat("Trim", t, np.tile((0., -.5, 1.), (len(t), 1)))
    # The flank of the helm, from its console to the wall.
    k = _knee(np.array(WALL[1]))
    out = float(foot(np.array(WALL[1])))
    p = np.array([(WALL[1]-.02, y, z) for y, z in ((.36, FLOOR), (out, FLOOR), (k[0]-.05, k[1]-.02), (.70, .868), (.36, .868))])
    half.flat("Trim", [(p[0], p[i], p[i+1]) for i in range(1, 4)], np.tile(-X, (3, 1)))
    bits.box((WALL[1]-.028, .72, .50), (.016, .44, .34), "Graphite", .02, .004)
    for i in range(6):
        bits.box((WALL[1]-.040, .72, .40+.040*i), (.012, .34, .014), "Seal")
    # The bulkhead with the door in it, and the roof from there to the first hoop.
    s = np.linspace(5., 3., 25)
    b, n, _, _ = hull.BACK.port.frame(np.stack((np.full_like(s, WALL[0]), np.minimum(s, 4.9995)), 1))
    b = b-n*.045
    b[0, 1] = 0.
    b[:, 0] = WALL[0]
    w, high = DOOR
    b[:, 2] = np.maximum(b[:, 2], FLOOR)
    rim = np.concatenate((b, [(WALL[0], float(foot(np.array(WALL[0]))), FLOOR), (WALL[0], float(foot(np.array(WALL[0]))), 0.)]))
    top = min(high, float(b[np.argmin(np.abs(b[:, 1]-w)), 2])-.03)
    hole = np.array([(WALL[0], *((min(w, top*q[1]/max(q[2], 1.e-6)), top) if q[1]*top < w*q[2] else (w, max(0., q[2]*w/q[1])))) for q in rim])
    hole[-1] = (WALL[0], w, 0.)
    t = np.concatenate([np.stack((rim[:-1], rim[1:], hole[1:]), 1), np.stack((rim[:-1], hole[1:], hole[:-1]), 1)])
    half.flat("Trim", t, np.tile(X, (len(t), 1)))
    for x0, x1 in ((WALL[0], 6.44), ):
        c, n, _, _ = hull.BACK.port.frame(np.stack((np.full_like(s, x1), np.minimum(s, 4.9995)), 1))
        c = c-n*.035
        c[0, 1] = 0.
        t = np.concatenate([np.stack((b[:-1], b[1:], c[1:]), 1), np.stack((b[:-1], c[1:], c[:-1]), 1)])
        half.flat("Pad", t, (0., 0., 1.5)-t.mean(1)*(0., 1., 1.))
    skin.add(half).add(half.mirrored())
    for paint, tris in bits.groups.items():
        m.groups[paint] += tris+[tuple(np.asarray(t)*(1., -1., 1.))[::-1] for t in tris]
    return skin, m


def helm(doc):
    off = PILOT-cockpit.EYE

    def edge(x):
        return _knee(np.asarray(x, float)+off[0])-np.array((0., off[2]))
    panels, hardware = cockpit.build(cockpit.Site(
        sill=edge, end=3.78, demist=False, alone=False,
        wings=((("GEAR", "LAND LT", "NAV LT"), ("MASTER ARM", "GUNS", "RAILS")), (("RAMP", "DEFOG", "FLOOD"), ("QUIET", "COOL", "IFF"))),
        knobs=(("TRIM", "GAIN"), ("TEMP", "HUD")),
        consoles=(((.62, "OXYGEN", ("FLOW", "MASK")), (.80, "POWER", ("BUS A", "BUS B", "AUX")), (1.74, "FUEL", ("L", "R", "X FEED"))),
                  ((.62, "CABIN", ("AIR", "HEAT")), (.80, "RADIO", ("COM 1", "COM 2", "MIC")), (1.74, "SYSTEMS", ("TEST", "RESET", "VENT"))))))
    return panels.moved(lambda q: q+off).add_to(doc, "nightjar_refit_cockpit_pilot", PALETTE), _moved(hardware, off).add_to(doc, "nightjar_refit_switches_pilot", PALETTE)


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    report = {"palette": PALETTE, "meshes": {}}
    doc = Glb(FIRST/"nightjar_v7_hull_static.glb")
    cabin = lining(doc)
    nodes = doc.doc["nodes"]
    for scene in doc.doc["scenes"]:
        scene["nodes"] = [i for i in scene["nodes"] if not any(k in nodes[i].get("name", "") for k in GONE)]
    kept = {i for scene in doc.doc["scenes"] for i in scene["nodes"]}
    for i, node in enumerate(nodes):
        if i not in kept and "mesh" in node:
            node.pop("mesh")
    skin = hull.outside().add(hull.canopy_frame())
    counts = skin.add_to(doc, "nightjar_refit_skin", PALETTE)
    cabin.add_to(doc, "nightjar_refit_cabin", PALETTE)
    inside = {"pilot": helm(doc)[0]}
    room, bits = deck()
    for name, seat, labels, scan in (("listener", CREW[0], ("SCAN", "HOLD", "MARK", "JAM", "RANGE", "GAIN"), True),
                                     ("gunner", CREW[1], ("ARM", "TRACK", "LASER", "CHAFF", "RATE", "ZOOM"), False)):
        s, m = station(seat, labels, scan)
        room.add(s)
        for paint, tris in m.groups.items():
            first = len(bits.groups[paint])
            bits.groups[paint] += tris
            bits.round[paint] |= {first+k for k in m.round.get(paint, ())}
    inside["deck"] = room.add_to(doc, "nightjar_refit_flight_deck", PALETTE)
    bits.add_to(doc, "nightjar_refit_stations", PALETTE)
    reseat(doc, lambda name: "_seat_" in name)
    _write(doc, output/"nightjar_refit.glb", PREFIX)
    report["meshes"]["hull_static"] = {"filename": "nightjar_refit.glb", "skin": counts, "cockpit": inside, "skin_triangles": skin.count()}
    doc = Glb()
    counts = hull.canopy_glass().add_to(doc, "nightjar_refit_glass", PALETTE)
    _write(doc, output/"nightjar_refit_glass.glb", PREFIX)
    report["meshes"]["glass"] = {"filename": "nightjar_refit_glass.glb", "skin": counts}
    solid(output/"nightjar_refit_c.glb", FIRST/"nightjar_v7_c.glb", ((21.5, 14.60), ), 8)
    legs(FIRST, output, "nightjar", ("gear_nose_center", "gear_main_port", "gear_main_stbd", "gear_aft_port", "gear_aft_stbd"))
    (output/"manifest.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    print(json.dumps(build(parser.parse_args().output)["meshes"], indent=1))
