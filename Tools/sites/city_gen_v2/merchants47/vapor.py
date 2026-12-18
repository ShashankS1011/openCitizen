"""Two low volume wisps in local kitchen coordinates.

Each place uses three crossed curved surfaces. The separate translucent
material animates density in UV0. Each surface gets its own UV tile, so it
can evolve at its own rate without a parameter buffer or CPU update.
"""

from math import cos, radians, sin

import numpy as np

from .catalogue import STEAM_MI
from .kitchen import TRAYS


def seats():
    for slot in (0, 2):
        x, yaw = TRAYS[slot]
        c, s = cos(radians(yaw)), sin(radians(yaw))
        yield x - 0.058 * c, 0.981 - 0.058 * s, 1.19785


def plume(document):
    points, indices, uv = [], [], []
    for bowl, (x, y, z) in enumerate(seats()):
        for panel in range(3):
            angle = radians(-10.0 + 60 * panel - 27 * bowl)
            dx, dy = cos(angle), sin(angle)
            serial = panel + 3 * bowl
            length = (0.293, 0.376, 0.341, 0.319, 0.323, 0.372)[serial]
            for i in range(5):
                v = i / 4
                breadth = 0.097 + 0.058 * v
                tip = 0.023 * v + 0.041 * v * v
                for side in (-1, 1):
                    points.append(
                        (
                            x + tip + dx * side * breadth,
                            z + v * length,
                            -(y - 0.024 * v + dy * side * breadth),
                        )
                    )
                    uv.append((serial + 0.5 + side * 0.46875, 1.0 - v))
                if i:
                    a = len(points) - 4
                    indices.extend((a, a + 1, a + 3, a, a + 3, a + 2))

    p = np.asarray(points, dtype="<f4")
    t = np.asarray(indices, dtype="<u4")
    triangles = p[t.reshape(-1, 3)]
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    n = np.zeros_like(p)
    np.add.at(n, t, np.repeat(normals, 3, axis=0))
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    attrs = dict(
        POSITION=document.add(p, position=True),
        NORMAL=document.add(n),
        TEXCOORD_0=document.add(np.array(uv, dtype="<f4")),
        COLOR_0=document.add(np.full((len(n), 4), 255, np.uint8)),
    )
    document.doc["meshes"][0]["primitives"].append(
        dict(attributes=attrs, indices=document.add(t), material=0)
    )
    document.doc["materials"] = [
        dict(
            name=STEAM_MI,
            alphaMode="BLEND",
            doubleSided=True,
            pbrMetallicRoughness=dict(
                baseColorFactor=[0.81, 0.834, 0.849, 0.124], metallicFactor=0.0, roughnessFactor=1.0
            ),
        )
    ]
    return triangles[:, :, [0, 2, 1]] * [1.0, -1.0, 1.0]
