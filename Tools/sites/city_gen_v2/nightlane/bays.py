"""Dedicated Windward charts in the four sealed upper-storey meshes.

All trims, display shelves and blind hardware remain physical. No shader
changes, extra scene components or draw calls per pane are required.
"""

from __future__ import annotations

import numpy as np

from ..chunk_mesh import _GLB
from ..windward import panes
from .catalogue import BAYS, PANE


def inset(q, width, height, depth, room, blind):
    """Draw a recessed bay in the positively oriented XY face of a frame."""
    if not hasattr(q.mesh, "bays"):
        q.mesh.bays = []
    # Windward's Y axis points into a building and Z up, while a fitting
    # has Y up and Z out. Use the identical aperture for export and preview.
    panes.window(q.pitched(-90.0), 0.0, -depth, 0.0, width, height, room, blind)
    q.face(
        [(width * s / 2.0, height * t / 2.0, depth) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], q.pane
    )


def export(model, name, dest):
    """Use metre UVs for opaque trim, with one dedicated charted section."""
    bays = model.mesh.bays
    if panes.BASE_GLASS != PANE or tuple((room, blind) for _, room, blind in bays) != BAYS.get(name):
        raise ValueError("Unrecognised Windward bay contract on " + name)
    groups = model.mesh.triangles()
    doc = _GLB(name)
    geometric = []
    seen = set()
    slots = sorted({k for k, _ in groups if k >= 0})
    for k in slots:
        surface = np.concatenate([f for (i, _), f in groups.items() if i == k])
        geometric.append(surface)
        if k == model.glass:
            raise ValueError("A sealed loft cannot contain transparent panes")
        if k == model.pane:
            if len(surface) != len(bays) * 2:
                raise ValueError("Unexpected extra room geometry")
            continue
        mat = model.mesh.materials[k]
        if mat[0] in seen:
            raise ValueError("Duplicate bay material " + mat[0])
        seen.add(mat[0])
        doc.primitive(surface, mat)
    panes.glazing(doc, bays)
    dest.mkdir(exist_ok=True, parents=True)
    doc.write(dest / (name + ".glb"))
    body = np.concatenate([v for (i, collision), v in groups.items() if collision])
    physics = _GLB(name + "_c")
    physics.primitive(body, None)
    physics.write(dest / (name + "_c.glb"))
    points = np.concatenate(geometric).astype(float).reshape(-1, 3)
    return [
        dict(
            id=name,
            triangles=len(points) // 3,
            bays=len(bays),
            glass=False,
            materials=[m["name"] for m in doc.doc["materials"]],
            bounds_min=points.min(0).round(4).tolist(),
            bounds_max=points.max(0).round(4).tolist(),
            collision_triangles=len(body),
        )
    ]
