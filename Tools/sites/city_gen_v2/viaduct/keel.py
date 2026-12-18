"""Continuous rail fairings. Use the split ring positions of the existing host.

Nothing crosses the parapet conductor at z=.71 m. Structural backing and
the space between the longitudinal housings stay visible brushed titanium.
Positive Y in a bay is left of travel. Follow each curve's own stationing
so that the four-metre grain is continuous through the original tile joins.
"""

from collections import defaultdict

import numpy as np

from ..canopy import xyz
from ....world.orbital_decks.parts import Part

M = Part
# The first and last points of each section bed into the host wall.
# In transparent end view the outboard lip returns under the ceramic face,
# the load rail straddles the girder fold, and the spine stops between them.
LIP = (
    (
        (5.369, 0.551),
        (5.540, 0.511),
        (5.639, 0.382),
        (5.499, -0.483),
        (5.328, -0.846),
        (5.203, -0.952),
        (4.775, -1.151),
        (4.581, -1.115),
        (4.526, -0.994),
    ),
    (M.graphite, M.brass, M.hull, M.slate, M.bronze, M.graphite, M.steel, M.slate),
)
RAIL = (
    ((3.412, -1.548), (3.383, -1.827), (2.612, -2.203), (2.429, -2.269), (2.150, -2.269), (2.054, -1.978)),
    (M.graphite, M.hull, M.brass, M.slate, M.graphite),
)
SPINE = (
    ((1.351, -1.981), (1.297, -2.211), (1.083, -2.337), (-1.083, -2.337), (-1.297, -2.211), (-1.351, -1.981)),
    (M.bronze, M.slate, M.graphite, M.slate, M.bronze),
)


def profiles():
    yield SPINE
    for section, slots in (LIP, RAIL):
        yield section, slots
        yield [(-y, z) for y, z in reversed(section)], slots[::-1]


def norm(q):
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def courses(line):
    """Yield entire quadrilateral rows with a unit smooth longitudinal
    normal per ring, hard edges along the folds and metric UVs. The profile
    normals and UV phase are calculated before the split to prevent seams.
    """
    p = line.samples
    kept = line.knots()
    pos, side = p[kept, :3], line.normal()[kept]
    tangent = np.column_stack((p[:, 5:7], np.gradient(p[:, 2], line.run)))
    if line.closed:
        tangent[0, 2] = tangent[-1, 2] = 0.5 * (tangent[0, 2] + tangent[-1, 2])
    tangent = tangent[kept]
    deck = line.tiles[kept[:-1]]
    for points, slots in profiles():

        def ring(y, z):
            return pos + y * side + [0.0, 0.0, z]

        a = ring(*points[0])
        v = 0.0
        for endpoint, slot in zip(points[1:], slots, strict=True):
            b = ring(*endpoint)
            n = norm(np.cross(tangent, b - a))
            centre = 0.5 * (a + b)
            s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(centre, axis=0), axis=1))]
            # Close wrap phase without changing effective scale by a texel
            # per metre, even on the shorter inner circuit.
            u = s * (round(s[-1] / 4.0) / s[-1]) if line.closed else s * 0.25
            w = v + 0.25 * np.linalg.norm(a[0] - b[0])
            uv = np.zeros((len(deck), 4, 2))
            uv[:, (0, 3), 0] = u[:-1, None]
            uv[:, (1, 2), 0] = u[1:, None]
            uv[:, :, 1] = (v, v, w, w)
            # Preserve the physical phase, keeping large values
            # out of the half-precision texture stream.
            uv -= np.floor(uv.mean(axis=1, keepdims=True))
            xyzs = np.stack((a[:-1], a[1:], b[1:], b[:-1]), axis=1)
            normals = np.stack((n[:-1], n[1:], n[1:], n[:-1]), axis=1)
            yield deck, slot, xyzs, normals, uv
            a, v = b, w


def tiles(lines, origins):
    """Group only the new skin into the same local frames as the old beam."""
    groups = {key: defaultdict(list) for key in origins}
    for line in lines:
        for tile, slot, points, normals, uv in courses(line):
            for key in np.unique(tile):
                take = tile == key
                data = np.column_stack(
                    (xyz(points[take] - origins[key]), xyz(normals[take]), uv[take].reshape(-1, 2))
                )
                groups[int(key)][slot].append(data.astype("<f4"))
    return groups


def add_to(chart, data, finish):
    """All adjacent pairs of triangles in a chord share an exact chart."""
    rows = np.concatenate(data)
    position, normal, uv = rows[:, :3], rows[:, 3:6], rows[:, 6:8]
    if not np.isfinite(rows).all() or len(rows) % 4:
        raise ValueError("Bad high-line chart")
    order = np.arange(len(rows), dtype="<u4").reshape(-1, 4)[:, (0, 1, 2, 0, 2, 3)].ravel()
    name, colour = finish
    tint = np.broadcast_to(np.uint8(np.rint(np.r_[colour, 1.0] * 255.0)), (len(rows), 4))
    attrs = dict(
        POSITION=chart.add(position, position=True),
        NORMAL=chart.add(normal),
        TEXCOORD_0=chart.add(uv),
        COLOR_0=chart.add(tint),
    )
    table = chart.doc.setdefault("materials", [])
    chart.doc["meshes"][0]["primitives"].append(
        dict(attributes=attrs, indices=chart.add(order), material=len(table))
    )
    table.append(
        dict(
            name=name,
            pbrMetallicRoughness=dict(
                baseColorFactor=[*colour, 1.0],
                metallicFactor=0.0,
                roughnessFactor=0.78,
            ),
        )
    )
