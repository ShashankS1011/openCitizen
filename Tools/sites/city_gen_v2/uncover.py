"""Takes away the part of a face that another face covers in the very same plane (z-fighting), in a finished GLB.

    uncover.py IN.glb OUT.glb

Of two sheets in one plane the smaller one is the panel, the band or the tile that was laid on, so it stays whole. The
larger one loses what lies under it, but for a rim along the edge, so that no gap can open. Layers up to a centimetre
apart are cut too, since they can flicker from far away: there the one in front stays, the rim is as wide as a look under
its edge at five degrees goes, and what is covered is set 2 cm back instead of taken away, so that nobody who looks up
along a wall sees through the slit. Nothing in sight moves: no step, no bent neighbour, and it holds at any distance. The
faces are found with Tools/qa/coplanar.py. It is done over and over until a pass finds nothing new. Glass and gratings never take away what stands behind them. What cannot be cut
(glass, slivers) stays; Tools/blender/ships_v7/apart.py can pull that apart afterwards.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from Tools.blender.ships_v7.wyvern_refit_mesh import Glb  # noqa: E402
from Tools.qa import coplanar  # noqa: E402

RIM = 0.002  # metres of overlap left along the edge of a panel in the same plane
LOOK = 12.0  # and this many times the gap where it stands in front
DONE = 0.01  # square metres: a pass that finds less than this was the last one
PASSES = 12  # (a part that is still not done after so many is refused)
CLOSE = 0.0008  # metres: closer than this neither is in front
FAR = 0.0101  # metres: a sheet further in front is no matter
SAME = 0.0001  # metres: closer than this there is no slit between them
BACK = 0.02  # metres: so far back goes what lies under a sheet that stands in front
CLEAR = re.compile(r"glass|holo|water|transluc|grat|mesh|net\b|lattice|leaf|foliage|decal", re.I)
LAID = re.compile(r"tile|terrazzo|paver|carpet|rug|mat\b|parquet|walnut|teak|cedar", re.I)


def _world(doc):
    """(primitive, matrix) for each primitive that is placed. A mesh used by several nodes is refused: a cut would hit all of them."""
    out, used = [], set()

    def go(i, m):
        n = doc.doc["nodes"][i]
        if "matrix" in n:
            m = m @ np.array(n["matrix"], float).reshape(4, 4).T
        else:
            x, y, z, w = n.get("rotation", (0, 0, 0, 1))
            t = np.eye(4)
            t[:3, :3] = np.array(
                [
                    [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                    [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                    [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
                ]
            ) * np.array(n.get("scale", (1, 1, 1)), float)
            t[:3, 3] = n.get("translation", (0, 0, 0))
            m = m @ t
        if "mesh" in n:
            if n["mesh"] in used:
                raise ValueError("Two nodes share a mesh")
            used.add(n["mesh"])
            out.extend((p, m) for p in doc.doc["meshes"][n["mesh"]]["primitives"])
        for c in n.get("children", ()):
            go(c, m)

    for i in doc.doc["scenes"][doc.doc.get("scene", 0)]["nodes"]:
        go(i, np.eye(4))
    return out


def _rank(name, area, order):
    """Who stays whole: the smaller sheet; of two alike the one that is a floor covering by its name, then the later one."""
    return (round(np.log(max(area, 1e-9)) / 0.05), 0 if LAID.search(name) else 1, -order)


def _areas(shape):
    """Only the areas: a cut can leave lines and points beside them."""
    if shape.geom_type in ("Polygon", "MultiPolygon"):
        return shape
    return sh.MultiPolygon([q for p in sh.get_parts(shape) for q in sh.get_parts(p) if q.geom_type == "Polygon"])


def _exact(what, a, b):
    """The cut without rounding: a corner moved by a hundredth of a millimetre opens a crack to the next face that sparkles."""
    try:
        return _areas(what(a, b))
    except sh.errors.GEOSException:
        return _areas(what(a, b, grid_size=1e-5))


def _close(shape, tilt, at_zero):
    """What of a sheet lies in the other's plane or up to a centimetre in front of it, and how far in front at most.
    Two sheets a degree apart share only a strip. The height over the other plane at (x, y) is tilt . (x, y) + at_zero."""
    steep = np.linalg.norm(tilt)
    height = sh.get_coordinates(shape) @ tilt + at_zero
    if steep > 1e-7 and (height.min() < -CLOSE or height.max() > FAR):
        along, across = tilt / steep, np.array([-tilt[1], tilt[0]]) / steep
        middle = shape.centroid.coords[0] @ across * across
        ends = [middle + along * (g - at_zero) / steep for g in (-CLOSE, FAR)]
        strip = sh.Polygon([ends[0] - 1e3 * across, ends[0] + 1e3 * across, ends[1] + 1e3 * across, ends[1] - 1e3 * across])
        shape = _areas(sh.intersection(shape, strip))
        height = sh.get_coordinates(shape) @ tilt + at_zero
    return shape, float(height.max()) if len(height) else 0.0


def cut(doc):
    """Cuts the open document. Returns the square metres taken away or set back."""
    prims = _world(doc)
    names = [m.get("name", "") for m in doc.doc.get("materials", ())]
    groups, world = [], []
    for k, (p, m) in enumerate(prims):
        at = np.array(doc.read(p["attributes"]["POSITION"]), float) @ m[:3, :3].T + m[:3, 3]
        faces = np.array(doc.read(p["indices"]), np.int64).reshape(-1, 3)
        world.append((at, faces))
        groups.append((k, at[faces]))
    part = coplanar.patches(groups)
    if not len(part["d"]):
        return 0.0
    area = [coplanar.shape(part, i).area for i in range(len(part["d"]))]
    paint = [names[prims[k][0].get("material", 0)] if names else "" for k in part["name"]]
    rank = [_rank(paint[i], area[i], i) for i in range(len(area))]
    under = defaultdict(list)
    for i, j, gap, _, _ in coplanar.match(part, part, same=True):
        front = abs(gap) > CLOSE
        if front:
            top, low = (j, i) if gap > 0 else (i, j)
        else:
            top, low = (i, j) if rank[i] < rank[j] else (j, i)
        if CLEAR.search(paint[top]):
            if front:
                continue
            if CLEAR.search(paint[low]):
                continue
            top, low = low, top
            if CLEAR.search(paint[low]):
                continue
        under[low].append(top)
    gone, change = 0.0, defaultdict(dict)
    # Only what still stands covers anything: of three layers that each lie under the next, one must be left.
    now = {}
    stands = lambda i: now.get(i, coplanar.shape(part, i))
    for low, tops in under.items():
        k, n = part["name"][low], part["n"][low]
        x, y = coplanar.basis(n)
        cover = defaultdict(list)
        for t in tops:
            if stands(t).is_empty:
                continue
            xy = sh.get_coordinates(stands(t))
            u, v = coplanar.basis(part["n"][t])
            where = xy[:, :1] * u + xy[:, 1:] * v + part["n"][t] * part["d"][t]
            sheet = _areas(sh.make_valid(sh.set_coordinates(sh.from_wkb(sh.to_wkb(stands(t))), np.c_[where @ x, where @ y])))
            level = part["n"][t] @ n
            sheet, ahead = _close(sheet, -np.array([part["n"][t] @ x, part["n"][t] @ y]) / level, part["d"][t] / level - part["d"][low])
            if not sheet.is_empty:
                cover[round(max(RIM, LOOK * ahead), 3), ahead > SAME].append(sheet)
        if not cover:
            continue
        holes = {q: sh.union_all(c, grid_size=1e-5).buffer(-q[0], join_style="mitre") for q, c in cover.items()}
        hole = sh.union_all(list(holes.values()), grid_size=1e-5)
        flush = sh.union_all([h for (_, slit), h in holes.items() if not slit], grid_size=1e-5)
        if hole.is_empty:
            continue
        now[low] = _areas(sh.difference(_areas(sh.make_valid(stands(low))), hole, grid_size=1e-5))
        sh.prepare(hole)
        at, faces = world[k]
        tri = at[faces]
        for f in part["faces"][low]:
            if f in change[k]:
                whole = change[k][f]
            else:
                whole = sh.Polygon(np.c_[tri[f] @ x, tri[f] @ y])
            if isinstance(whole, tuple) or not hole.intersects(whole):
                continue
            left = _exact(sh.difference, whole, hole)
            taken = whole.area - left.area
            if taken < 1e-6:
                continue
            behind = _exact(sh.difference, _exact(sh.intersection, whole, hole), flush)
            change[k][f] = (left, behind, np.linalg.solve(prims[k][1][:3, :3], -BACK * n), x, y)
            gone += taken
    for k, some in change.items():
        some = {f: v for f, v in some.items() if isinstance(v, tuple)}
        if some:
            _rebuild(doc, prims[k][0], world[k], some)
    if gone:
        _drop_empty(doc)
        doc.compact()
    return gone


def _rebuild(doc, prim, world, some):
    """New triangles for the cut faces. Every value of a corner is worked out from the three corners of the old face."""
    at, faces = world
    keep = np.ones(len(faces), bool)
    keep[list(some)] = False
    weights, source, shift = [], [], []
    pieces = [(f, v[i], v[2] * i, *v[3:]) for f, v in some.items() for i in (0, 1)]
    for f, left, move, x, y in pieces:
        shapes = [g for g in sh.get_parts(left) if g.geom_type == "Polygon" and g.area > 1e-6]
        if not shapes:
            continue
        flat = np.c_[at[faces[f]] @ x, at[faces[f]] @ y]
        new = sh.get_coordinates(sh.constrained_delaunay_triangles(np.array(shapes, object))).reshape(-1, 4, 2)[:, :3]
        a, b = new[:, 1] - new[:, 0], new[:, 2] - new[:, 0]
        turn = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
        new = new[abs(turn) > 1e-8]
        turn = turn[abs(turn) > 1e-8]
        e, g = flat[1] - flat[0], flat[2] - flat[0]
        det = e[0] * g[1] - e[1] * g[0]
        back = np.sign(turn) != np.sign(det)
        new[back] = new[back][:, ::-1]
        r = new.reshape(-1, 2) - flat[0]
        u = (r[:, 0] * g[1] - r[:, 1] * g[0]) / det
        v = (e[0] * r[:, 1] - e[1] * r[:, 0]) / det
        w = np.c_[1 - u - v, u, v]
        for i in range(3):
            w[w[:, i] > 1 - 1e-6] = np.eye(3)[i]  # (an old corner stays exactly where it was)
        w[abs(w) < 1e-6] = 0.0
        weights.append(w)
        source.append(np.repeat(faces[f][None], len(u), 0))
        shift.append(np.repeat(move[None], len(u), 0))
    index = faces[keep].reshape(-1)
    if weights:
        weights, source = np.concatenate(weights), np.concatenate(source)
        first = len(at)
        for name, key in list(prim["attributes"].items()):
            old = np.array(doc.read(key))
            value = (old[source].astype(float) * weights[:, :, None]).sum(1)
            if name == "POSITION":
                value += np.concatenate(shift)
            if name in ("NORMAL", "TANGENT"):
                value[:, :3] /= np.maximum(np.linalg.norm(value[:, :3], axis=1), 1e-9)[:, None]
                if name == "TANGENT":
                    value[:, 3] = old[source[:, 0], 3]
            if old.dtype.kind == "u":
                value = np.rint(value).clip(0, np.iinfo(old.dtype).max)
            a = doc.doc["accessors"][key]
            prim["attributes"][name] = doc.add(np.r_[old, value.astype(old.dtype)], name, bool(a.get("normalized")))
        index = np.r_[index, np.arange(first, first + len(source))]
    if not len(index):
        index = _token(doc, prim, faces)
    prim["indices"] = doc.add(index.astype("<u4"), "indices")


def _token(doc, prim, faces):
    """A paint that is covered everywhere keeps one triangle of a centimetre, 3 cm behind the face: the game's mesh keeps its slots."""
    corners = faces[0]
    for name, key in list(prim["attributes"].items()):
        old = np.array(doc.read(key))
        value = old[corners].copy()
        if name == "POSITION":
            p = value.astype(float)
            n = np.cross(p[1] - p[0], p[2] - p[0])
            p = p.mean(0) + (p - p.mean(0)) * 0.01 / np.ptp(p, axis=0).max() - 0.03 * n / np.linalg.norm(n)
            value = p.astype(old.dtype)
        a = doc.doc["accessors"][key]
        prim["attributes"][name] = doc.add(np.r_[old, value], name, bool(a.get("normalized")))
    count = doc.doc["accessors"][prim["attributes"]["POSITION"]]["count"]
    return np.arange(count - 3, count)


def _drop_empty(doc):
    for mesh in doc.doc["meshes"]:
        mesh["primitives"] = [p for p in mesh["primitives"] if doc.doc["accessors"][p["indices"]]["count"]]
    full = [i for i, m in enumerate(doc.doc["meshes"]) if m["primitives"]]
    for node in doc.doc["nodes"]:
        if "mesh" in node:
            if node["mesh"] in full:
                node["mesh"] = full.index(node["mesh"])
            else:
                del node["mesh"]
    doc.doc["meshes"] = [doc.doc["meshes"][i] for i in full]


def _open(path):
    """Some older parts have no table of paints at all, and the reader stops there with everything else read."""
    doc = Glb.__new__(Glb)
    try:
        doc.__init__(Path(path))
    except KeyError as missing:
        if missing.args != ("materials",):
            raise
        doc.slots = {}
    return doc


def until_done(doc):
    """A face that was set back can come to lie in the plane of a third one, so each pass is counted, and it goes on until nothing new appears."""
    steps = []
    while not steps or steps[-1] >= DONE:
        if len(steps) == PASSES:
            raise ValueError(f"still not done after {PASSES} passes: {[round(q, 3) for q in steps]}")
        steps.append(cut(doc))
    return steps


def file(path, target):
    doc = _open(path)
    gone = sum(until_done(doc))
    doc.write(Path(target))
    return gone


if __name__ == "__main__":
    print(f"{Path(sys.argv[1]).name}: {file(*sys.argv[1:3]):,.2f} m2 taken away or set back")
