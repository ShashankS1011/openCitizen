"""Cut a reusable set of bevelled metal patterns from the original drawings.

Maintenance only. Recut with Python, NumPy and SciPy after changing a drawing.
The regular asset build consumes the checked-in punches, with no dependency on
SciPy or any system fonts. The tessellator extends the parity and area checks
in Tools/site_letters/compile_outlines.py to preserve a die's offset rims.
"""

from __future__ import annotations

import json
from math import ceil, sqrt
from pathlib import Path
import numpy as np
from scipy.spatial import Delaunay

from .drawings import CAPS


def det(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def loops(path, tolerance=0.32):
    rings = []
    for src in path.split("/"):
        cmd = iter(src.split())
        q = []
        for op in cmd:
            if op.startswith("Q"):
                a = q[-1]
                b = np.array([float(op[1:]), float(next(cmd))])
                c = np.array([float(next(cmd)), float(next(cmd))])
                n = max(2, ceil(sqrt(np.linalg.norm(a - 2 * b + c) / (4 * tolerance))))
                q.extend(a * (1 - t) ** 2 + 2 * b * t * (1 - t) + c * t * t for t in np.arange(1, n + 1) / n)
            else:
                q.append(np.array([float(op), float(next(cmd))]))
        if np.array_equal(q[0], q[-1]):
            q.pop()
        ring = np.asarray(q)
        if (det(ring, np.roll(ring, -1, axis=0)).sum() > 0) == bool(rings):
            ring = ring[::-1]
        rings.append(ring)
    return rings


def cut(rings):
    for _ in range(12):
        pts = np.concatenate(rings)
        triangles = Delaunay(pts).simplices
        edges = set()
        for a, b, c in triangles:
            edges.update(((a, b), (b, c), (c, a), (b, a), (c, b), (a, c)))
        j = 0
        divided = []
        for r in rings:
            q = []
            for i, x in enumerate(r):
                q.append(x)
                if (j + i, j + (i + 1) % len(r)) not in edges:
                    q.append(0.5 * (x + r[(i + 1) % len(r)]))
            divided.append(np.array(q))
            j += len(r)
        if sum(map(len, divided)) == len(pts):
            break
        rings = divided
    else:
        raise ValueError("Could not retain a casting's outline")
    a = np.concatenate([np.roll(r, -1, axis=0) for r in rings])
    x, y = pts[triangles].mean(1).T
    px, py = pts.T
    du, dv = (a - pts).T
    hit = (py[:, None] > y) != (a[:, 1, None] > y)
    hit &= x < px[:, None] + (du / np.where(dv == 0.0, 1.0, dv))[:, None] * (y - py[:, None])
    keep = triangles[np.logical_xor.reduce(hit, axis=0)]
    # Normalize order so platform-specific Qhull output permutations don't matter.
    keep = np.array([np.roll(q, -q.argmin()) for q in keep])
    keep = keep[np.lexsort(keep.T[::-1])]
    i, j, k = pts[keep].transpose(1, 0, 2)
    area = det(j - i, k - i)
    if area.min() <= 0 or abs(area.sum() - det(pts, a).sum()) > 1.0e-6:
        raise ValueError("Reversed or missing cap faces")
    expected = len(pts) - 2 + 2 * (len(rings) - 1)
    if len(keep) != expected:
        raise ValueError("Unexpected topology")
    return [list(map(len, rings)), np.rint(pts * 1000).astype(int).tolist(), keep.tolist()]


def draw():
    table = {}
    for key, path in CAPS.items():
        try:
            table[key] = cut(loops(path))
        except Exception as e:
            raise ValueError(f"Pattern {key} did not close") from e
    return json.dumps(table, separators=(",", ":"), sort_keys=True) + "\n"


if __name__ == "__main__":
    Path(__file__).with_name("punches.json").write_text(draw())
