"""Survey the actual surface contacts after all cuts. No assumption of a shared pivot."""

import numpy as np
import shapely as s
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def groups(n, i, j):
    return connected_components(
        coo_matrix((np.ones(len(i), dtype=np.uint8), (i, j)), (n, n)), directed=False
    )


def hits(a, b, tol):
    edge = np.roll(a, -1, axis=1) - a
    other = np.roll(b, -1, axis=1) - b
    normal = np.cross(edge[:, 0], edge[:, 1])
    second = np.cross(other[:, 0], other[:, 1])
    active = np.arange(len(a))

    def axes():
        yield normal
        yield second
        for i in range(3):
            for j in range(3):
                yield np.cross(edge[:, i], other[:, j])
        for i in range(3):
            yield np.cross(edge[:, i], normal)
            yield np.cross(other[:, i], second)

    for axis in axes():
        if not active.size:
            break
        d = axis[active]
        p = np.einsum("ijk,ik->ij", a[active], d)
        q = np.einsum("ijk,ik->ij", b[active], d)
        eps = tol * np.linalg.norm(d, axis=1)
        active = active[(p.max(1) >= q.min(1) - eps) & (q.max(1) >= p.min(1) - eps)]
    return active


def contacts(t, tol=0.00005):
    vertices, index = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    indices = index.reshape(-1, 3)
    count, component = groups(len(vertices), indices.ravel(), np.roll(indices, 1, axis=1).ravel())
    labels = component[indices[:, 0]]
    lower = t.min(axis=1)
    upper = t.max(axis=1)
    boxes = s.box(lower[:, 0] - tol, lower[:, 1] - tol, upper[:, 0], upper[:, 1])
    links = s.STRtree(boxes)
    rows = []
    for start in range(0, len(t), 1500):
        a, b = links.query(boxes[start : start + 1500])
        a += start
        candidates = (
            (a < b)
            & (labels[a] != labels[b])
            & (lower[a, 2] <= upper[b, 2] + tol)
            & (upper[a, 2] >= lower[b, 2] - tol)
        )
        a = a[candidates]
        b = b[candidates]
        for i in range(0, len(a), 24000):
            u, v = a[i : i + 24000], b[i : i + 24000]
            touching = hits(t[u], t[v], tol)
            rows.append(np.column_stack((labels[u[touching]], labels[v[touching]])))
    n, final = groups(count, *np.concatenate(rows).T)
    return n, final[labels]
