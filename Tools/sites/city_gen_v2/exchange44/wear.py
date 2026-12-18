"""Bake geometry-dependent wear into the tiered material's vertex channels.

The shared GLB writer supplies a pigment swatch in COLOR_0. The game's tiered
materials instead reserve red for convex edges and green for sheltered folds.
This optional pass only touches named material slots, after normals and UVs
have been welded. It retains all preview materials and their baseColorFactor.
"""

from __future__ import annotations

import numpy as np


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def folds(position, normal, indices, *, witnesses=None):
    """Normalized edge and cavity in GLB metres. Y is up.

    Find oppositely wound neighbours on physical positions, independent
    of UV splits. Boundary edges and meetings of more than two incident
    faces are deliberately ignored. Compute the signed dihedral at each
    hinge, then attenuate propagation across broad sheets. The narrow rim
    beside a large flat panel should show rubbing without colouring the
    whole panel the same shade.
    """
    p = np.asarray(position, dtype=float)
    t = np.asarray(indices, dtype=np.intp).reshape(-1, 3)
    pt = p[t]
    edge = np.roll(pt, -1, axis=1) - pt
    cross = np.cross(edge[:, 0], edge[:, 1])
    area2 = np.linalg.norm(cross, axis=1)
    if not np.all(area2 > 1.0e-12):
        raise ValueError("Degenerate weathering surface")
    normals = cross / area2[:, None]
    length = np.linalg.norm(edge, axis=2)

    # A 10 µm key only joins seams on these metre-scale modular parts.
    nodes = np.rint(p * 1.0e5).astype(np.int32)
    _, ids = np.unique(nodes, axis=0, return_inverse=True)
    ids = ids.ravel()
    a = ids[t].ravel()
    b = ids[t[:, [1, 2, 0]]].ravel()
    key = np.minimum(a, b).astype(np.int64) * len(p) + np.maximum(a, b)
    order = np.argsort(key, kind="stable")
    cuts = np.r_[0, 1 + np.flatnonzero(np.diff(key[order])), len(order)]
    pair = cuts[:-1][np.diff(cuts) == 2]
    first, second = order[pair], order[pair + 1]
    good = (a[first] != b[first]) & (a[first] == b[second]) & (a[second] == b[first])
    first, second = first[good], second[good]
    left, right = normals[first // 3], normals[second // 3]
    cosine = np.einsum("ij,ij->i", left, right)
    axis = edge.reshape(-1, 3)[first]
    run = length.ravel()[first]
    sine = np.einsum("ij,ij->i", axis, np.cross(left, right)) / run
    angle = np.degrees(np.arctan2(sine, cosine))
    # Smooth tubes, hairline joinery and folds doubled back onto one
    # another are poor evidence for exposed metal or accumulated dirt.
    weight = smooth(12.0, 86.0, np.abs(angle)) * smooth(0.009, 0.085, run)
    weight *= 1.0 - smooth(134.0, 172.0, np.abs(angle))
    mark = np.zeros((len(p), 2))
    for i in (a[first], b[first]):
        np.maximum.at(mark, (i, (angle < 0).astype(np.intp)), weight)

    # Respect a hard normal split while locking both sides of UV seams.
    split = np.column_stack((ids, np.rint(normal * 4096.0).astype(np.int32)))
    _, group = np.unique(split, axis=0, return_inverse=True)
    group = group.ravel()
    span = np.zeros(len(p))
    np.maximum.at(span, group[t].ravel(), np.repeat(area2 / length.max(axis=1), 3))
    reach = 1.0 - smooth(0.024, 0.171, span[group])
    up = np.clip(normal[:, 1], -1.0, 1.0)
    values = mark[ids]
    values[:, 0] *= (0.102 + 0.898 * reach) * (0.86 + 0.14 * up)
    values[:, 1] *= (0.207 + 0.793 * reach) * (0.82 - 0.18 * up)
    if witnesses is not None:
        # Separate fittings often meet without a common edge. Sample a short
        # outward cone for nearby shields. A coplanar neighbour never scores.
        recessed = shelter(p, normal, witnesses)
        values[:, 0] *= 1.0 - 0.65 * recessed
        values[:, 1] = np.maximum(values[:, 1], recessed * (0.18 + 0.72 * reach))
    return values


def shelter(p, n, tree):
    """Approximate local exposure, in metres. Only use positive evidence."""
    delta = 0.067
    origin = p + delta * n
    u = np.cross(n, np.eye(3)[np.abs(n).argmin(axis=1)])
    u *= 0.057 / np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(n, u)
    peak = total = 0.0
    for offset in (0.0, u, -u, v, -v):
        dist = tree.query(origin + offset, distance_upper_bound=delta, workers=1)[0]
        w = 1.0 - smooth(0.016, 0.066, dist)
        peak = np.maximum(peak, w)
        total += w
    return 0.464 * peak + 0.536 * total / 5.0


def _witnesses(document, strength):
    """One sparse query tree for all participating hard surfaces."""
    from scipy.spatial import cKDTree

    cloud = []
    for q in document.doc["meshes"][0]["primitives"]:
        name = document.doc["materials"][q["material"]]["name"]
        if strength.get(name) is None:
            continue
        p = _stream(document, q["attributes"]["POSITION"], "<f4", 3)
        t = p[_stream(document, q["indices"], "<u4", 1).reshape(-1, 3)]
        edge = t - np.roll(t, 1, axis=1)
        long = np.linalg.norm(edge, axis=2) > 0.087
        cloud.extend((p, t[long.any(1)].mean(1), (t - 0.5 * edge)[long]))
    if not cloud:
        return None
    return cKDTree(np.unique(np.concatenate(cloud), axis=0))


def _stream(document, index, dtype, channels):
    """Mutable view into a tightly packed city_gen_v2._GLB accessor."""
    acc = document.doc["accessors"][index]
    buf = document.doc["bufferViews"][acc["bufferView"]]
    if (
        acc.get("byteOffset")
        or buf.get("byteStride")
        or buf["byteLength"] != acc["count"] * channels * np.dtype(dtype).itemsize
    ):
        raise ValueError("Expected tightly packed GLB data")
    return np.frombuffer(
        document.blob, dtype, count=channels * acc["count"], offset=buf["byteOffset"]
    ).reshape(-1, channels)


def bake(document, strength):
    """Map material names to peak (edge, cavity) or None for the neutral white mask.

    Unlisted materials retain their own vertex channels, including veined leaves.
    No vertex, index, draw section or texture lookup is added at runtime.
    """
    tree = _witnesses(document, strength)
    for q in document.doc["meshes"][0]["primitives"]:
        name = document.doc["materials"][q["material"]]["name"]
        if name not in strength:
            continue
        attrs = q["attributes"]
        colours = _stream(document, attrs["COLOR_0"], "u1", 4)
        if strength[name] is None:
            colours[:] = 255
            continue
        maxima = np.asarray(strength[name], dtype=float)
        if maxima.shape != (2,) or not np.all((0.0 <= maxima) & (maxima <= 1.0)):
            raise ValueError("Invalid weathering strengths for " + name)
        masks = folds(
            _stream(document, attrs["POSITION"], "<f4", 3),
            _stream(document, attrs["NORMAL"], "<f4", 3),
            _stream(document, q["indices"], "<u4", 1),
            witnesses=tree,
        )
        colours[:, :2] = np.rint(masks * maxima * 255.0)
        colours[:, 2:] = (0, 255)
