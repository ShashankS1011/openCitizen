"""Verify blind glazing against the solid shells before exporting a city kit.

Sample 9 points on each pane, including both jambs and both sills. The
obstruction test covers the local façade only. It deliberately allows street
canopies and adjacent buildings beyond a 4.3 m service bay. The glazing
frames, handrails and blinds are published together and kept out of the test.
"""
from __future__ import annotations

from hashlib import sha256
import struct
import subprocess

import numpy as np

from ..walkin_survey import read_triangles


def sightlines(bays):
    quad = np.asarray([v for v, _, _ in bays], dtype=np.float64)
    u = quad[:, 1] - quad[:, 0]
    v = quad[:, 3] - quad[:, 0]
    normal = np.cross(u, v)
    lengths = np.linalg.norm(normal, axis=1, keepdims=True)
    if not np.isfinite(quad).all() or np.any(lengths < 0.1):
        raise ValueError("Degenerate opening")
    normal /= lengths
    offsets = np.array([a*u+b*v for a in (-.45, 0., .45) for b in (-.41, 0., .41)])
    points = quad.mean(1)[:, None, :] + offsets.transpose(1, 0, 2)
    outward = np.broadcast_to(normal[:, None, :], points.shape)
    return np.stack((points + outward*4.3, -outward), axis=2).astype("<f4")


def probe(renderer, raw, rays):
    triangles = read_triangles(raw)
    faces = np.column_stack((triangles.reshape(-1, 9), np.ones((len(triangles), 4)))).astype("<f4")
    data = struct.pack("<ii", len(faces), len(rays)*9) + faces.tobytes() + rays.tobytes()
    result = subprocess.run([renderer, "--survey"], input=data, stdout=subprocess.PIPE, check=True)
    return np.frombuffer(result.stdout, dtype="<f4").reshape(len(rays), 9) - 4.3


def verify(renderer, bays, roots, files):
    rays = sightlines(bays)
    signatures = {}
    for path in files:
        checked = {}
        for root in roots:
            raw = (root/path).read_bytes()
            signature = sha256(raw).hexdigest()
            if signature in checked:
                continue
            depth = probe(renderer, raw, rays)
            bad = np.flatnonzero((~np.isfinite(depth) | (depth < .001) | (depth > 1.)).any(axis=1))
            if len(bad):
                raise ValueError(f"{path} {signature[:12]}: {len(bad)} occluded or unsupported bays, "
                                 f"first {bad[0]} offsets {depth[bad[0]].round(4)}")
            checked[signature] = dict(rays=depth.size, min_mm=int(depth.min()*1000), max_mm=int(np.ceil(depth.max()*1000)))
        signatures[path] = checked
    return signatures

