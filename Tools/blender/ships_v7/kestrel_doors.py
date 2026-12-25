"""The door that rides on each landing leg of the square Kestrel. NumPy only.

The yard's was a thin plate with a sawtooth down its rear edge. This one is a hollow panel as thick as a hand is broad: straight
edges with a bevel, a frame and two ribs inside, and lugs where the two rods of the leg take hold of it.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from bigger_wheels import _labels
from wyvern_refit_mesh import Glb

# Axes of the part: x away from the ship's middle, y up, z along her. The door leans out towards the bottom.
TOP = np.array((.262, 1.462, 0.))
DOWN = np.array((.2, -.948, 0.))/np.hypot(.2, .948)
OUT = np.array((.948, .2, 0.))/np.hypot(.2, .948)
ALONG = np.array((0., 0., 1.))
EDGE = np.array(((-.35, 0.), (.25, 0.), (.25, .86), (.17, .985), (-.27, .985), (-.35, .86)))      # along the ship, down the door
THICK, BEVEL, FRAME, PAN = .060, .012, .055, .034
RODS = (1.150, .770)
SKIN, INNER, RIB, LUG = "KES7_sc_ext_va_hull_stealth_carbon", "KES7_sc_ext_va_hull_obsidian_slate", "KES7_va_int_frame_carbon", "KES7_va_titanium_bare"


def _inset(edge, by):
    """The outline drawn in by this much on every side."""
    a, b = edge, np.roll(edge, -1, 0)
    way = (b-a)/np.linalg.norm(b-a, axis=1)[:, None]
    n = np.column_stack((-way[:, 1], way[:, 0]))      # (inwards, as the outline runs)
    out = []
    for k in range(len(edge)):
        j = k-1
        m = np.stack((n[j], n[k]))
        out.append(np.linalg.solve(m, np.array((n[j]@edge[k]+by, n[k]@edge[k]+by))))
    return np.array(out)


def _at(flat, high):
    flat = np.atleast_2d(flat)
    return TOP+flat[:, :1]*ALONG+flat[:, 1:]*DOWN+high*OUT


def _band(a, b, way):
    """Quads between two rings of the same count, facing `way(middle)`."""
    faces = []
    for k in range(len(a)):
        j = (k+1) % len(a)
        faces += [((a[k], a[j], b[j]), way(k)), ((a[k], b[j], b[k]), way(k))]
    return faces


def _box(low, high):
    p = np.array([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)*(np.array(high)-low)+low
    p = np.array([TOP+q[0]*ALONG+q[1]*DOWN+q[2]*OUT for q in p])
    faces, mid = [], p.mean(0)
    for quad in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
        q = p[list(quad)]
        faces += [((q[0], q[1], q[2]), q.mean(0)-mid), ((q[0], q[2], q[3]), q.mean(0)-mid)]
    return faces


def panel():
    """{material: [(corners, way it faces)]}"""
    middle = EDGE.mean(0)
    outer, face = _at(EDGE, -BEVEL), _at(_inset(EDGE, BEVEL), 0.)
    back, rim = _at(EDGE, -THICK), _at(_inset(EDGE, FRAME), -THICK)
    floor = _at(_inset(EDGE, FRAME+.008), -THICK+PAN)

    def side(k):
        m = (EDGE[k]+EDGE[(k+1) % len(EDGE)])/2.-middle
        return m[0]*ALONG+m[1]*DOWN
    fan = lambda ring, n: [((ring[0], ring[k], ring[k+1]), n) for k in range(1, len(ring)-1)]
    made = {SKIN: fan(face, OUT)+_band(outer, face, lambda k: side(k)/np.linalg.norm(side(k))+OUT)+_band(outer, back, side)+_band(back, rim, lambda k: -OUT),
            INNER: _band(rim, floor, lambda k: -side(k))+fan(floor, -OUT), RIB: [], LUG: []}
    for v in (.34, .67):
        made[RIB] += _box((-.35+FRAME, v-.018, -THICK+.004), (.25-FRAME, v+.018, -THICK+PAN))
    for y in RODS:
        # (Where the rod meets the door, a little below the axis of the leg.)
        v = (TOP[1]-y)/-DOWN[1]
        made[LUG] += _box((-.100, v-.030, -THICK-.022), (-.020, v+.030, -THICK+PAN))
    return made


def _belongs(low, high):
    """Whether a loose piece of the leg is part of the old door."""
    return high[0] > .28 and low[0] > .20 and low[1] > .45 and high[1] < 1.45


def hang(path: Path):
    """Takes the old door off the leg in this file and puts the new one on. Returns how many pieces went."""
    doc, gone, new = Glb(path), 0, panel()
    names = [m["name"] for m in doc.doc["materials"]]
    for mesh in doc.doc["meshes"]:
        for part in mesh["primitives"]:
            data = {k: np.array(doc.read(v)) for k, v in part["attributes"].items()}
            f = np.asarray(doc.read(part["indices"])).reshape(-1, 3).astype(int)
            p = data["POSITION"].astype(float)
            of, drop = _labels(p, f), np.zeros(len(p), bool)
            for k in np.unique(of):
                at = of == k
                if _belongs(p[at].min(0), p[at].max(0)):
                    drop |= at
                    gone += 1
            f = f[~drop[f[:, 0]]]
            faces = new.pop(names[part["material"]], [])
            if faces:
                corners, normals, first = [], [], len(p)
                for (a, b, c), n in faces:
                    flat = np.cross(b-a, c-a)
                    if flat@n < 0.:
                        b, c, flat = c, b, -flat
                    corners += [a, b, c]
                    normals += [flat/np.linalg.norm(flat)]*3
                corners = np.array(corners)
                more = {"POSITION": corners, "NORMAL": np.array(normals), "TEXCOORD_0": np.column_stack((corners[:, 2], corners[:, 1]))}
                for k, v in data.items():
                    usual = np.median(v, axis=0) if k not in more else None
                    data[k] = np.concatenate((v, (more[k] if k in more else np.tile(usual, (len(corners), 1))).astype(v.dtype)))
                f = np.concatenate((f, np.arange(first, first+len(corners)).reshape(-1, 3)))
            if not len(f):      # (the stripes were on the door only)
                part["indices"] = None
                continue
            used, f = np.unique(f, return_inverse=True)
            for k, v in data.items():
                part["attributes"][k] = doc.add(v[used], k, normalized=k.startswith("COLOR"))
            part["indices"] = doc.add(f.reshape(-1).astype("<u4"), "indices")
        mesh["primitives"] = [q for q in mesh["primitives"] if q["indices"] is not None]
    if new or gone < 10:
        raise ValueError(f"{path.name}: {gone} pieces of the old door, no place for {sorted(new)}")
    doc.compact()
    doc.write(path)
    return gone
