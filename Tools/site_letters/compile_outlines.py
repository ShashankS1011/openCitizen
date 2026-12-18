"""Rebuild contours.json from the drawings in originals.py only after an edit.

Requires SciPy + numpy during maintenance. Mesh generators (including Blender
scripts) consume the checked-in table with the standard library only.
"""
from __future__ import annotations

import json
from itertools import pairwise
from math import ceil, sqrt
from pathlib import Path
import numpy as np
from scipy.spatial import Delaunay

from originals import CIVIC, COPPER, FIGURES, MARKS


def flatten(path, tolerance):
    loops = []
    for contour in path.split("/"):
        tokens = iter(contour.strip().replace("Q", "Q ").split())
        ring = []
        for instruction in tokens:
            if instruction == "Q":
                a = ring[-1]
                b = np.array([float(next(tokens)), float(next(tokens))])
                c = np.array([float(next(tokens)), float(next(tokens))])
                # Maximum deviation from the straight chord on each of n equal
                # intervals of a quadratic is |a - 2b + c| / (4n^2).
                n = max(1, ceil(sqrt(np.linalg.norm(a-2*b+c)/(4*tolerance))))
                for j in range(1, n + 1):
                    t = j / n
                    ring.append(a*(1-t)**2 + 2*b*t*(1-t) + c*t*t)
            else:
                ring.append(np.array([float(instruction), float(next(tokens))]))
        if np.array_equal(ring[0], ring[-1]):
            ring.pop()
        loops.append(np.asarray(ring))
    return loops


def cross(triangles):
    u = triangles[:, 1] - triangles[:, 0]
    v = triangles[:, 2] - triangles[:, 0]
    return u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0]


def heavy(rings):
    """Thicken only the isolated route numbers, using bounded miter joins."""
    result = []
    for loop in rings:
        tangents = np.roll(loop,-1,axis=0) - loop
        normal = tangents[:,::-1] * (-1,1) / np.linalg.norm(tangents,axis=1)[:,None]
        average = (normal + np.roll(normal,1,axis=0)) * .5
        result.append(loop + 1.35*average / np.maximum(.38,(average**2).sum(axis=1))[:,None])
    return result


def triangles(loops):
    # Insert a midpoint only where a ring edge crosses a Delaunay triangle.
    # When all ring edges are represented, triangle parity resolves counters.
    for _ in range(12):
        pts = np.concatenate(loops)
        indices = Delaunay(pts).simplices
        edges = {tuple(sorted((a,b))) for t in indices for a,b in pairwise((*t,t[0]))}
        start = 0
        refined = []
        for loop in loops:
            ring = []
            for n,a in enumerate(loop):
                i = start + n
                j = start + (n+1)%len(loop)
                ring.append(a)
                if tuple(sorted((i,j))) not in edges:
                    ring.append((a+pts[j])*.5)
            refined.append(np.asarray(ring))
            start += len(loop)
        if sum(map(len,refined)) == len(pts):
            break
        loops = refined
    else:
        raise ValueError("Invalid outline")

    x,y = pts[indices].mean(1).T
    inside = np.zeros(len(x), dtype=bool)
    expected = 0.
    for loop in loops:
        for (ax,ay),(bx,by) in pairwise((*loop,loop[0])):
            if by != ay:
                inside ^= ((ay>y)!=(by>y)) & (x < (bx-ax)*(y-ay)/(by-ay)+ax)
            expected += ax*by - bx*ay
    faces = indices[inside]
    if abs(cross(pts[faces]).sum() - abs(expected)) > 1e-7:
        raise ValueError("Signed area disagrees with the triangle coverage")
    # One table unit is 1/10000 of the cap height.
    vertices = np.rint(pts * 100).astype(np.int64)
    if min(cross(vertices[faces])) <= 0:
        raise ValueError("Reversed face")
    return vertices.tolist(), faces.tolist()


def generate():
    table = {}
    for group,paths in (("civic",CIVIC), ("copper",COPPER), ("route", FIGURES | MARKS), ("heavy", FIGURES)):
        for mode,tol in (("text",1.26), ("title",.655), ("display",.323)):
            rows = {}
            for ch,path in paths.items():
                try:
                    loops = flatten(path,tol)
                    rows[ch] = triangles(heavy(loops) if group == "heavy" else loops)
                except Exception as exc:
                    raise ValueError(f"{group} {mode} {ch}") from exc
            table[f"{group}_{mode}"] = rows
    return json.dumps(table,sort_keys=True,separators=(",",":")) + "\n"


if __name__ == "__main__":
    Path(__file__).with_name("contours.json").write_text(generate(),encoding="ascii")
