"""Export the Capitol's small brass details with stable four-metre tile UVs."""

from __future__ import annotations
import numpy as np
from ..canopy import xyz
from ..chunk_mesh import _GLB


def projected(t):
    p = xyz(t).reshape(-1, 3, 3)
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    lengths = np.linalg.norm(n, axis=1, keepdims=True)
    if not np.isfinite(lengths).all() or lengths.min() <= 1.0e-6:
        raise ValueError("Invalid span in solid")
    n = n / lengths
    planes = np.array([[2, 1], [0, 2], [0, 1]])[np.abs(n).argmax(axis=1)]
    uv = np.take_along_axis(p, planes[:, None, :], axis=2) * np.float32([0.25, -0.25])
    # Keep whole 4m repeats at the same physical phase. Half-precision at
    # a 70m offset otherwise collapses the thin jambs and bronze nosings.
    uv -= np.rint(uv.mean(1, keepdims=True) - np.float32([0.0, 0.5]))
    return np.column_stack((p.reshape(-1, 3), np.repeat(n, 3, axis=0), uv.reshape(-1, 2)))


def dressed(chart, t, material, *, project=projected):
    data = np.ascontiguousarray(project(t), dtype="<f4")
    keys = data.view("V32").ravel()
    _, indices, rebuild = np.unique(keys, return_index=True, return_inverse=True)
    rows = data[indices]
    slot, colour = material
    shades = np.broadcast_to(np.uint8(np.rint(np.r_[colour, 1.0] * 255)), (len(rows), 4))
    attrs = dict(
        POSITION=chart.add(rows[:, :3], position=True),
        NORMAL=chart.add(rows[:, 3:6]),
        TEXCOORD_0=chart.add(rows[:, 6:]),
        COLOR_0=chart.add(shades),
    )
    materials = chart.doc.setdefault("materials", [])
    chart.doc["meshes"][0]["primitives"].append(
        dict(attributes=attrs, indices=chart.add(rebuild.astype("<u4").ravel()), material=len(materials))
    )
    materials.append(
        dict(
            name=slot,
            pbrMetallicRoughness=dict(baseColorFactor=[*colour, 1.0], metallicFactor=0.0, roughnessFactor=0.84),
        )
    )


def finish(part, pid, folder):
    groups = part.mesh.triangles()
    chart = _GLB(pid)
    visual = 0
    for slot in sorted({k for k, _ in groups if k >= 0}):
        faces = np.concatenate([t for (k, _), t in groups.items() if k == slot])
        dressed(chart, faces, part.mesh.materials[slot])
        visual += len(faces)
    chart.write(folder / (pid + ".glb"))
    solid = np.concatenate([t for (_, collides), t in groups.items() if collides])
    proxy = _GLB(pid + "_c")
    proxy.primitive(solid, None)
    proxy.write(folder / (pid + "_c.glb"))
    return dict(
        id=pid,
        materials=[s["name"] for s in chart.doc["materials"]],
        glass=False,
        triangles=visual,
        collision_triangles=len(solid),
    )
