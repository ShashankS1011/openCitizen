#!/usr/bin/env python3
"""Build a second skin and two cockpits for the Kestrel V7 around the cabin, gear, turret and airlock of the first.

    python3 Tools/blender/ships_v7/build_kestrel_refit.py [--output folder]

No Blender and no network. The first hull stays as it is.
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kestrel_hull as hull      # noqa: E402
import shrike_cockpit as cockpit      # noqa: E402
from bigger_wheels import legs      # noqa: E402
from build_shrike_refit import PALETTE as SHRIKE      # noqa: E402
from shrike_hull import _tube, skin_box      # noqa: E402
from shrike_skin import Skin, pchip    # noqa: E402
from wyvern_refit_mesh import Glb      # noqa: E402

ROOT = HERE.parents[2]
YARD = ROOT/"SourceAssets/generated/ships_v7"
FIRST, OUTPUT = YARD/"kestrel_v7", YARD/"kestrel_refit"
PREFIX = "TYK_"
# The colours of the yard, a shade greener and darker than on the Shrike, and what heat does to a nozzle.
PALETTE = {**SHRIKE, "Ash": ("5d666a", .57, .10), "Slate": ("434c52", .55, .12), "Graphite": ("30363b", .54, .14), "Stone": ("97958b", .58, .06),
           "Straw": ("7d6a49", .38, .78), "Blued": ("3d4660", .36, .80), "Drive": ("46a9dc", .40, .0), "Screen": ("0b1a21", .30, .0), "Line": ("5fb7c4", .45, .0)}
# What the new skin and the new cockpits replace. Cabin, component bays, seats, airlock and gear stay.
GONE = ("kestrel_v7_airframe", "kes7_bespoke_", "chin_eoir", "lerx_", "recon_pod", "vtail_", "wingtip_rcs", "pilot_hud_dash", "pilot_hotas", "cockpit_firewall", "wso_console")
# The first seats in the colours of the new cockpits.
SEAT = {"stitch": "Graphite", "alcantara": "Pad", "stealth_carbon": "Trim", "obsidian": "Dark", "armor_light": "Trim", "stripe_blue": "Graphite", "frame_carbon": "Dark", "titanium": "Steel", "gold": "Wine",
        "hose": "Seal", "greeble_trim": "Carbon", "crimson": "Wine"}
CABIN = np.array(((-7.35, -1.92, -.14), (5.90, 2.05, 2.80)))        # pieces of the old airframe wholly in here line the cabin
PILOT, SECOND = np.array((10.12, 3.80, 1.52)), np.array((7.22, 3.80, 1.76))      # eyes


def _site(eye, shape=hull, **kw):
    """The helm at an eye: sill and hoop of the port boom, in the axes the cockpit is drawn in. shape: the module of the hull."""
    off = eye-cockpit.EYE

    def sill(x):
        at = np.asarray(x, float)+off[0]
        k = shape.sill(at) if hasattr(shape, "sill") else pchip(shape.CREW.rows[:, 0], shape.CREW.rows[:, 5:7], at)
        return k-np.array((0., off[2]))

    def hoop(s):
        b, n, _, _ = shape.CREW.port.frame(np.stack((np.full_like(s, .43+off[0]), np.minimum(s, 4.9995)), 1))
        return b-n*.03-off
    return cockpit.Site(sill=sill, hoop=hoop, **kw), off


def _moved(mesh, off):
    for paint, tris in mesh.groups.items():
        mesh.groups[paint] = [tuple(np.asarray(t)+off) for t in tris]
    return mesh


def _pictures(skin):
    """The second seat's displays are not live: a dark glass with a few quiet lines."""
    for side in (1., -1.):
        c, right, up, out = cockpit.screen(side)
        def quad(a, b, w, h, lift, tone):
            q = [c+right*(a+i*w/2.)+up*(b+j*h/2.)+out*lift for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            skin.flat(tone, [(q[0], q[1], q[2]), (q[0], q[2], q[3])], np.tile(out, (2, 1)))
        quad(0., 0., .2652, .1716, .0012, "Screen")
        quad(0., .072, .246, .0016, .0016, "Line")
        if side > 0.:
            for r in (.018, .036, .054):
                t = np.linspace(0., np.pi*2., 41)
                p = [c+out*.0016+right*(-.045+np.cos(t)*k)[:, None]+up*(-.010+np.sin(t)*k)[:, None] for k in (r, r+.0011)]
                skin.flat("Line", np.concatenate([np.stack((p[0][:-1], p[0][1:], p[1][1:]), 1), np.stack((p[0][:-1], p[1][1:], p[1][:-1]), 1)]), np.tile(out, (80, 1)))
            for k in range(5):
                quad(.075, .040-.022*k, .060-.010*(k % 3), .0024, .0016, "Line")
        else:
            for k in range(7):
                quad(-.095+.032*k, -.050+.010*(k*3 % 5), .016, .030+.020*(k*3 % 5), .0016, "Line")


def pieces(doc, name):
    """The triangles (n, 3, 3) of every piece of a node that hangs together, in the axes of the builders."""
    node = next(n for n in doc.doc["nodes"] if n.get("name") == name)
    if any(k in node for k in ("matrix", "rotation", "translation", "scale")):
        raise ValueError(f"{name} is expected without a transform of its own")
    for part in doc.doc["meshes"][node["mesh"]]["primitives"]:
        p = np.asarray(doc.read(part["attributes"]["POSITION"]), float)
        p = np.stack((p[:, 0], -p[:, 2], p[:, 1]), 1)
        f = np.asarray(doc.read(part["indices"])).reshape(-1, 3).astype(int)
        _, same = np.unique(np.round(p, 4), axis=0, return_inverse=True)
        g = same.reshape(-1)[f]
        label = np.arange(g.max()+1)
        while True:
            low = label[g].min(1)
            fresh = label.copy()
            np.minimum.at(fresh, g.reshape(-1), np.repeat(low, 3))
            if (fresh == label).all():
                break
            label = fresh
        of = label[g[:, 0]]
        for k in np.unique(of):
            yield p[f[of == k]]


def cabin_shell(doc):
    """The dark hull behind the wall panels of the cabin, with the bulkheads the first airframe carried."""
    skin = Skin()
    ring = lambda x: np.array([(x, y, z) for y, z in ((-1.86, -.28), (2.06, -.28), (2.06, 2.76), (0., 2.80), (-1.86, 2.76))])
    _tube(skin, [ring(-7.30), ring(5.40)], "Dark", inward=True)
    for x, way in ((-7.30, 1.), (5.40, -1.)):
        p = ring(x)
        skin.flat("Dark", [(p[0], p[i], p[i+1]) for i in range(1, 4)], np.tile((way, 0., 0.), (3, 1)))
    for t in pieces(doc, "kestrel_v7_airframe"):
        if (t.reshape(-1, 3) >= CABIN[0]).all() and (t.reshape(-1, 3) <= CABIN[1]).all():
            skin.flat("Trim", t)
    return skin


def reseat(doc, seat=lambda name: name.endswith("_seat")):
    names = [m.get("name", "") for m in doc.doc["materials"]]
    for node in doc.doc["nodes"]:
        if cockpit.NEST and seat(node.get("name", "")):
            node.pop("mesh", None)          # (hers comes with fighter3_nest.py)
        if "mesh" in node and seat(node.get("name", "")):
            for part in doc.doc["meshes"][node["mesh"]]["primitives"]:
                paint = next((v for k, v in SEAT.items() if k in names[part["material"]]), None)
                if paint:
                    part["material"] = names.index("TYR_"+paint)


def solid(target, source=FIRST/"kestrel_v7_c.glb", moves=((16.25, 14.55), (14.05, 13.40)), least=16):
    """The old boxes that people and shots meet, with ends moved along the ship: those of the noses drawn in to the new ones."""
    raw = bytearray(source.read_bytes())
    n = struct.unpack_from("<I", raw, 12)[0]
    doc, start = json.loads(raw[20:20+n]), 28+n
    moved = 0
    for part in doc["meshes"][0]["primitives"]:
        a = doc["accessors"][part["attributes"]["POSITION"]]
        view = doc["bufferViews"][a["bufferView"]]
        p = np.ndarray((a["count"], 3), "<f4", raw, start+view.get("byteOffset", 0)+a.get("byteOffset", 0), (view.get("byteStride", 12), 4))
        for old, new in moves:
            tip = np.abs(p[:, 0]-old) < .01
            p[tip, 0], moved = new, moved+int(tip.sum())
        a["min"], a["max"] = p.min(0).tolist(), p.max(0).tolist()
    if moved < least:
        raise ValueError("The boxes are not where they were")
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" "*(-len(text) % 4)
    rest = bytes(raw[20+n:])
    target.write_bytes(struct.pack("<4sII", b"glTF", 2, 20+len(text)+len(rest))+struct.pack("<I4s", len(text), b"JSON")+text+rest)


def _write(doc, path, prefix=PREFIX):
    """Under her own paint names, and without the bytes of what was taken out."""
    d = doc.doc
    for m in d["materials"]:
        if m["name"].startswith("TYR_"):
            m["name"] = prefix+m["name"][4:]
    whole = doc.source+bytes(doc.extra)
    meshes = [n["mesh"] for n in d["nodes"] if "mesh" in n]
    parts = [p for k in meshes for p in d["meshes"][k]["primitives"]]
    used = sorted({a for p in parts for a in (*p["attributes"].values(), p["indices"])})
    place = {old: new for new, old in enumerate(used)}
    views, data = {}, bytearray()
    for a in used:
        k = d["accessors"][a]["bufferView"]
        if k not in views:
            v = dict(d["bufferViews"][k])
            o = v.get("byteOffset", 0)
            data += b"\0"*(-len(data) % 4)
            v["byteOffset"], at = len(data), len(views)
            data += whole[o:o+v["byteLength"]]
            views[k] = (at, v)
    d["accessors"] = [{**d["accessors"][a], "bufferView": views[d["accessors"][a]["bufferView"]][0]} for a in used]
    d["bufferViews"] = [v for _, v in views.values()]
    order = {old: new for new, old in enumerate(dict.fromkeys(meshes))}
    for p in {id(p): p for p in parts}.values():
        p["attributes"], p["indices"] = {k: place[a] for k, a in p["attributes"].items()}, place[p["indices"]]
    d["meshes"] = [d["meshes"][k] for k in order]
    for n in d["nodes"]:
        if "mesh" in n:
            n["mesh"] = order[n["mesh"]]
    doc.source, doc.extra = bytes(data), bytearray()
    doc.write(path)


def build(output, shape=hull, name="kestrel_refit", palette=PALETTE, live=False, **box):
    """shape: the module that draws the outside; name: what the files are called. live: the game puts working displays before the second seat. box: where the ends of the solid boxes go."""
    output.mkdir(parents=True, exist_ok=True)
    report = {"palette": palette, "meshes": {}}
    doc = Glb(FIRST/"kestrel_v7_hull_static.glb")
    lining = cabin_shell(doc)
    nodes = doc.doc["nodes"]
    for scene in doc.doc["scenes"]:
        scene["nodes"] = [i for i in scene["nodes"] if not any(k in nodes[i].get("name", "") for k in GONE)]
    kept = {i for scene in doc.doc["scenes"] for i in scene["nodes"]}
    for i, node in enumerate(nodes):
        if i not in kept and "mesh" in node:
            node.pop("mesh")
    skin = shape.outside().add(shape.canopy_frame())
    counts = skin.add_to(doc, name+"_skin", palette)
    lining.add_to(doc, name+"_cabin", palette)
    inside = {}
    for place, eye, kw in (("pilot", PILOT, {"wall": 1.02}),
                          ("second", SECOND, {"end": 3.12, "demist": False, "flies": False,
                                              "wings": ((("SCAN", "HOLD", "MARK"), ("TURRET", "LASER", "CHAFF")), (("LINK", "RECORD", "FLOOD"), ("JAM", "COOL", "IFF"))),
                                              "knobs": (("RANGE", "GAIN"), ("TILT", "FOCUS")),
                                              "consoles": (((.62, "OXYGEN", ("FLOW", "MASK")), (.80, "AERIAL", ("FOLD", "SWEEP", "AUX")), (1.74, "STORES", ("L", "R", "POD"))),
                                                           ((.62, "CABIN", ("AIR", "HEAT")), (.80, "RADIO", ("COM 1", "COM 2", "MIC")), (1.74, "SENSORS", ("TEST", "RESET", "VENT"))))})):
        site, off = _site(eye, shape, **kw)
        panels, hardware = cockpit.build(site)
        if place == "second":
            if not live:
                _pictures(panels)
            # Behind the second head: a rack of boxes under a padded beam, so that the wall is not a bare disc.
            # (The new interior has a wall of its own there.)
            if not cockpit.NEST:
                skin_box(panels, (.462, 0., 1.52), (.050, .92, .070), "Pad")
            for y in () if cockpit.NEST else (-.30, 0., .30):
                skin_box(panels, (.456, y, 1.66), (.034, .24, .13), "Graphite")
                for k in range(4):
                    skin_box(panels, (.475, y, 1.62+.026*k), (.006, .19, .010), "Seal")
        else:
            # The back of the pilot's bulkhead, as the second seat sees it.
            skin_box(panels, (.418, 0., .62), (.02, 1.50, .84), "Trim")
            for y in (-.44, .44):
                skin_box(panels, (.404, y, .70), (.012, .50, .50), "Dark")
        if hasattr(shape, "helm"):
            shape.helm(hardware)
        inside[place] = panels.moved(lambda q: q+off).add_to(doc, f"{name}_cockpit_{place}", palette)
        _moved(hardware, off).add_to(doc, f"{name}_switches_{place}", palette)
        if cockpit.DRESS:
            shape.Outside(9).add(cockpit.DRESS(site).moved(lambda q: q+off)).add_to(doc, f"{name}_dash_{place}", palette)
    reseat(doc)
    _write(doc, output/(name+".glb"))
    report["meshes"]["hull_static"] = {"filename": name+".glb", "skin": counts, "cockpit": inside, "skin_triangles": skin.count()}
    doc = Glb()
    counts = shape.canopy_glass().add_to(doc, name+"_glass", palette)
    _write(doc, output/(name+"_glass.glb"))
    report["meshes"]["glass"] = {"filename": name+"_glass.glb", "skin": counts}
    solid(output/(name+"_c.glb"), **box)
    legs(FIRST, output, "kestrel", ("gear_nose_port", "gear_main_port", "gear_main_stbd", "gear_fore_stbd"))
    (output/"manifest.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    print(json.dumps(build(parser.parse_args().output)["meshes"], indent=1))
