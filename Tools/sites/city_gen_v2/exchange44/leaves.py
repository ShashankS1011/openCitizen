"""Folded living foliage with the existing Meridian canopy vein charts.

Age and depth are per blade, never interpolated across a material tile.
No opacity cards, duplicated faces, nested leaf silhouettes or new shaders.
"""

from __future__ import annotations

from math import cos, dist, pi, sin, tau

from .forms import BARK, LEAF, along, cross, minus, norm


def cubic(a, b, c, d, count):
    path = []
    for j in range(count + 1):
        t = j / count
        u = 1.0 - t
        path.append(
            tuple(
                x * u**3 + 3.0 * y * t * u * u + 3.0 * z * t * t * u + w * t**3
                for x, y, z, w in zip(a, b, c, d)
            )
        )
    return path


def sample(coords, t):
    f = (len(coords) - 1) * min(1.0, max(0.0, t))
    i = min(len(coords) - 2, int(f))
    return along(coords[i], minus(coords[i + 1], coords[i]), f - i)


def blade(
    p, midrib, r, seed, *, lateral=(0.0, 1.0, 0.0), roll=0.0, twist=0.0, curl=0.247, flare=0.0, fluted=0.0
):
    """A single continuous opaque lamina with a midrib and tapered tip.

    The width can fan outwards or develop a pinched base. Camber, roll
    and twist describe distinct effects on the actual surface normals.
    """
    n = len(midrib) - 1
    if n < 2 or r <= 0.0:
        raise ValueError("A blade needs at least one crease")
    tile = (seed % 16, (seed // 16) % 4)
    uv = p.mesh.leaf_uv
    last = None

    def face(a, b, c):
        tri = (a, b, c)
        p.face(tuple(v[0] for v in tri), LEAF)
        uv.append(tuple(v[1] for v in (tri[::-1] if p.flip else tri)))

    for i, v in enumerate(midrib):
        t = i / n
        front = norm(minus(midrib[min(i + 1, n)], midrib[max(0, i - 1)]))
        axis = norm(cross(front, lateral))
        side = cross(axis, front)
        theta = roll + twist * t
        right = along(tuple(cos(theta) * s for s in side), axis, sin(theta))
        top = cross(front, right)
        span = r * max(0.0, sin(pi * t)) ** 0.687 * (1.0 + flare * (2.0 * t - 1.0))
        shift = span * fluted * sin(5.0 * pi * t)
        terms = []
        for u in (-1.0, 0.0, 1.0):
            at = along(
                along(v, right, span * u + 0.107 * span * u * u * sin(3.0 * t + seed)),
                top,
                abs(u) * span * (curl + 0.055 * sin(11.0 * t)) + u * shift,
            )
            terms.append((at, (tile[0] + 0.114 + 0.764 * t, tile[1] + 0.5 + 0.421 * u)))
        if last:
            for j in range(2):
                if i == 1:
                    face(last[1], terms[j], terms[j + 1])
                elif i == n:
                    face(last[j], terms[1], last[j + 1])
                else:
                    face(last[j], terms[j], terms[j + 1])
                    face(last[j], terms[j + 1], last[j + 1])
        last = terms


def primitive(chart, t, material, charts, *, foliage):
    """Same glTF meter frame as the metal kit. Do not rebase these UVs."""
    import numpy as np

    from ..canopy import xyz
    from ..chunk_mesh import _GLB

    if len(charts) != len(t):
        raise ValueError("A plant collapsed or has no chart")
    q = xyz(t).reshape((-1, 3, 3))
    normals = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    corners = _GLB._corner_normals(q, normals, 0.52)
    charts = np.asarray(charts, dtype="<f4")
    if foliage and not (np.floor(charts) == np.floor(charts[:, :1])).all():
        raise ValueError("A blade spans canopy tiles")
    data = np.ascontiguousarray(
        np.column_stack((q.reshape(-1, 3), corners, charts.reshape(-1, 2))), dtype="<f4"
    )
    keys = data.view("V32").ravel()
    _, indices, rebuild = np.unique(keys, return_index=True, return_inverse=True)
    rows = data[indices]
    # Linear pigment swatches for glTF inventory viewers. The renderer
    # obtains its age and vein response directly from MI_MeridianLeaf.
    if foliage:
        tile = np.floor(rows[:, 6])
        bright = (tile % 8) / 7.0
        colour = np.column_stack(
            (0.043 + 0.075 * bright, 0.067 + 0.093 * bright, 0.017 + 0.03 * bright, np.ones(len(rows)))
        )
    else:
        colour = np.broadcast_to([*material[1], 1.0], (len(rows), 4))
    attrs = dict(
        POSITION=chart.add(rows[:, :3], position=True),
        NORMAL=chart.add(rows[:, 3:6]),
        TEXCOORD_0=chart.add(rows[:, 6:]),
        COLOR_0=chart.add(np.uint8(np.rint(colour * 255))),
    )
    mats = chart.doc.setdefault("materials", [])
    chart.doc["meshes"][0]["primitives"].append(
        dict(attributes=attrs, indices=chart.add(rebuild.astype("<u4").ravel()), material=len(mats))
    )
    mats.append(
        dict(
            name=material[0],
            doubleSided=foliage,
            pbrMetallicRoughness=dict(
                baseColorFactor=[1.0, 1.0, 1.0, 1.0],
                roughnessFactor=0.67 if foliage else 0.85,
                metallicFactor=0.0,
            ),
        )
    )


def stem(p, rings, path, radii):
    """Unroll the real branch. Avoid a triplanar cut across the living trunk.

    V measures the fibre length. Growth rings cost one complete wrap in U.
    Quantize the seam offset before export so points straddling the cut
    still address the same bark texels at engine half-precision.
    """
    n = len(rings[0])
    uv = p.mesh.stem_uv

    def face(a, b, c):
        p.face((a[0], b[0], c[0]), BARK)
        uv.append((c[1], b[1], a[1]) if p.flip else (a[1], b[1], c[1]))

    previous = None
    v = 0.0
    for j, ring in enumerate(rings):
        if j:
            length = dist(p.pt(*path[j - 1]), p.pt(*path[j]))
            radius = (radii[j - 1] + radii[j]) * 0.5
            v -= length / min(1.969, max(0.493, tau * radius))
        drift = 0.324 + 0.017 * cos(v * 1.08) + 0.087 * sin(1.907 * path[0][0])
        u = round(drift * 1024.0) / 1024.0
        row = [(ring[i % n], (u + i / n, v)) for i in range(n + 1)]
        if previous:
            for i in range(n):
                face(previous[i], previous[i + 1], row[i + 1])
                face(previous[i], row[i + 1], row[i])
        previous = row
    for j, sign in ((0, -1), (-1, 1)):
        cap = [(pt, (0.327 * cos(tau * i / n), 0.327 * sin(tau * i / n))) for i, pt in enumerate(rings[j])]
        for i in range(n):
            face((path[j], (0.0, 0.0)), cap[i], cap[(i + sign) % n])
