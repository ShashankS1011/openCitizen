"""Gives the sheets of a ship that can be seen from behind a second side.

The game draws a face from its front only; Blender shows both, so a dark lining seen through an intake or a trench looks right in a
preview and is a hole in the game. The check (rays from all round the ship and from under her) writes one point for each connected
piece it saw from behind: wyvern3_backs.json, [node, material, x, y, z] in the node's own space. Each such piece gets the same
faces once more, turned round. The points hold as long as the piece is where it was; one that finds nothing is said, not fatal.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

SEEN = Path(__file__).resolve().parent/"wyvern3_backs.json"
NEAR = .02      # m
APART = .001     # m between the two sides: a ray of the bounce light that met both at once could take the wrong one, which is black


def pieces_of(points, tri):
    """A number per triangle: the same for all that hang together."""
    _, ix = np.unique(np.round(points, 4), axis=0, return_inverse=True)
    tri = ix.reshape(-1)[tri]
    part = np.arange(tri.max()+1)
    while True:
        new = part.copy()
        np.minimum.at(new, tri.ravel(), np.repeat(part[tri].min(1), 3))
        new = new[new]
        if (new == part).all():
            return part[tri[:, 0]]
        part = new


def _faces(doc, node, names):
    """(paint, middles of its faces) for each part of a node."""
    out = []
    for n in doc.doc["nodes"]:
        if n.get("name") == node and "mesh" in n:
            for prim in doc.doc["meshes"][n["mesh"]]["primitives"]:
                v = np.array(doc.read(prim["attributes"]["POSITION"]), float)
                out.append((names[prim["material"]], v[np.array(doc.read(prim["indices"])).reshape(-1, 3).astype(int)].mean(1)))
    return out


def line(doc, seeds=None, part=""):
    """Doubles the pieces the points lie on. part: only the points of this file. Returns triangles added and points that found nothing."""
    seeds = [s for s in (json.loads(SEEN.read_text()) if seeds is None else seeds) if s[0] == part]
    names, added, lost = [m["name"] for m in doc.doc["materials"]], 0, []
    todo, near = {}, {}
    for _, node, paint, *at in seeds:
        spot = (at[0], at[2], -at[1])
        if node not in near:
            near[node] = _faces(doc, node, names)
        # (Paints are merged and renamed as the ship goes on: a point follows its piece, whatever that wears now.)
        gap, wears = min(((float(np.linalg.norm(mid-spot, axis=1).min()), name != paint, name) for name, mid in near[node]), default=(9., True, paint))[::2]
        same = [float(np.linalg.norm(mid-spot, axis=1).min()) for name, mid in near[node] if name == paint]
        todo.setdefault((node, paint if gap >= NEAR or (same and min(same) < NEAR) else wears), []).append(spot)
    for (node, paint), spots in todo.items():
        found = np.zeros(len(spots), bool)
        for n in doc.doc["nodes"]:
            if n.get("name") != node or "mesh" not in n:
                continue
            for prim in doc.doc["meshes"][n["mesh"]]["primitives"]:
                if names[prim["material"]] != paint:
                    continue
                v = np.array(doc.read(prim["attributes"]["POSITION"]), float)
                tri = np.array(doc.read(prim["indices"])).reshape(-1, 3).astype(int)
                mid, piece, take = v[tri].mean(1), pieces_of(v, tri), set()
                for i, spot in enumerate(spots):
                    far = np.linalg.norm(mid-spot, axis=1)
                    j = int(far.argmin())
                    if far[j] < NEAR:
                        take.add(piece[j])
                        found[i] = True
                if not take:
                    continue
                turned = tri[np.isin(piece, list(take))][:, ::-1]
                used, index = np.unique(turned, return_inverse=True)
                # (All corners that meet in a point move together, or the shift would open seams along sharp edges.)
                away = -np.array(doc.read(prim["attributes"]["NORMAL"]), float)[used]
                _, spot = np.unique(np.round(v[used], 4), axis=0, return_inverse=True)
                sums = np.zeros((spot.max()+1, 3))
                np.add.at(sums, spot.reshape(-1), away)
                away = (sums/np.maximum(np.linalg.norm(sums, axis=1, keepdims=True), 1e-6))[spot.reshape(-1)]
                for key, a in list(prim["attributes"].items()):
                    old = np.array(doc.read(a))
                    more = old[used].copy()
                    if key == "NORMAL":
                        more = -more
                    elif key == "POSITION":
                        more = more+away*(.0003 if "dash" in node else APART)     # (an arm's length from the eye 1 mm shows as a slot)
                    prim["attributes"][key] = doc.add(np.concatenate((old, more)).astype(old.dtype), key, doc.doc["accessors"][a].get("normalized", False))
                prim["indices"] = doc.add(np.concatenate((tri.reshape(-1), index.reshape(-1)+len(v))).astype("<u4"), "indices")
                added += len(turned)
        lost += [(node, paint, *s) for s, ok in zip(spots, found) if not ok]
    return added, lost
