"""Our dressed bodies as plain numbers: the skinned mesh of an outfit on the 55 bones of SpaceBodyRig.h.

    python3 Tools/qa/body/garments.py <out folder> <outfit...>     e.g. drifter_averagemale: writes <outfit>.skin for the tool

Reads the FBX the outfit was imported from (SourceAssets/generated/orbital_workwear). Needs numpy.
"""
from pathlib import Path
import re
import struct
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
import garment_shell as shell  # noqa: E402

SUITS = shell.SUITS
RIG = ROOT / "Source/SpaceGame/Public/SpaceBodyRig.h"


def bone_names():
    text = RIG.read_text()
    return re.findall(r'"([a-z0-9_]+)"', text[text.index("Names[Count] = {"):text.index("return Names[I]")])


BONES = bone_names()


def triangles(path):
    """The polygons of the skinned mesh, cut into triangles (the loader beside this one reads no faces)."""
    best = None
    for section, _, nodes in shell._nodes(path.read_bytes()):
        if section != "Objects":
            continue
        for kind, _, children in nodes:
            if kind != "Geometry":
                continue
            fields = {k: next(v) for k, v, _ in children if k in ("Vertices", "PolygonVertexIndex")}
            if "PolygonVertexIndex" in fields and (best is None or len(fields["PolygonVertexIndex"]) > len(best)):
                best = fields["PolygonVertexIndex"]
    ends = np.flatnonzero(best < 0)
    index = np.where(best < 0, ~best, best)
    starts = np.r_[0, ends[:-1] + 1]
    count = ends - starts + 1
    out = []
    for n in np.unique(count):
        first = starts[count == n]
        for k in range(1, n - 1):
            out.append(np.stack([index[first], index[first + k], index[first + k + 1]], 1))
    return np.concatenate(out)


class Outfit:
    """Vertices in the body's own space (+X left, +Y ahead), weights on our bones, and where each bone is at rest."""

    def __init__(self, name):
        path = SUITS / f"SKM_Orbital_{name}.fbx"
        self.name = path.stem
        refs, parent, points, weights = shell._load(path)
        world = np.diag([-1., 1., 1., 1.])
        self.bind = {k: world @ m @ np.diag([1., -1., 1., 1.]) for k, m in refs.items()}
        self.points = points * [1., -1., 1.]
        full = np.zeros((len(points), len(BONES)), np.float32)
        for k, (ids, w) in weights.items():
            while k in parent and k not in BONES:
                k = parent[k]
            if k in BONES:
                full[ids, BONES.index(k)] += w
        full /= np.maximum(full.sum(1, keepdims=True), 1e-6)
        self.weights = full
        self.major = full.argmax(1)
        self.path = path
        self.faces = None

    def at(self, bone):
        return self.bind[bone][:3, 3]

    def write(self, folder):
        tri = triangles(self.path)
        order = np.argsort(-self.weights, axis=1)[:, :4]
        w = np.take_along_axis(self.weights, order, 1)
        w /= w.sum(1, keepdims=True)
        inv = np.stack([np.linalg.inv(self.bind[b]) if b in self.bind else np.eye(4) for b in BONES]).astype("<f4")
        out = Path(folder) / f"{self.name}.skin"
        with out.open("wb") as f:
            f.write(struct.pack("<4sIII", b"SKIN", len(BONES), len(self.points), len(tri)))
            f.write(inv[:, :3, :].tobytes())
            f.write(self.points.astype("<f4").tobytes())
            f.write(order.astype("u1").tobytes())
            f.write(w.astype("<f4").tobytes())
            f.write(tri.astype("<u4").tobytes())
        return out


if __name__ == "__main__":
    for n in sys.argv[2:]:
        print(Outfit(n).write(sys.argv[1]))
