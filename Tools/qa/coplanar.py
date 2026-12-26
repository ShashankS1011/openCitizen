"""Surfaces that flicker because two of them lie in one plane (z-fighting).

A part is cut into flat patches: one material, one plane. Two patches count when they look the same way, lie closer
together than NEAR and cover each other over more than AREA. Faces that look away from each other do not count, since
the game draws a face from one side only. The engine rounds each mesh's positions to a grid of at most 1/16 cm
(NaniteEncode.cpp), so two layers less than about 1 mm apart can flicker at any distance.

    A = patches([("Steel", triangles), ...])          # (N,3,3) in metres, z up
    match(A, A, same=True)                            # inside one part
    match(A, B, turn, move)                           # B set down with p @ turn + move in A's frame

Made for towns, where one part stands many times: it is cut once. Tools/qa/flicker.py does the same for loose triangles
and finds out what something else covers. Needs numpy and shapely.
"""
from collections import defaultdict

import numpy as np
import shapely as sh

AREA = 0.005  # square metres
NEAR = 0.01  # metres
ANGLE = 1.0  # degrees
CORNERS = np.array([[i >> 2 & 1, i >> 1 & 1, i & 1] for i in range(8)], float)


def basis(n):
    """Two axes of the drawing plane that belongs to the normal n."""
    a = np.array([0.0, 0, 1]) if abs(n[2]) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(a, n)
    x /= np.linalg.norm(x)
    return x, np.cross(n, x)


def patches(groups):
    """Flat patches of one part. "twice" lists places where one material lies on itself; "faces" the triangles of each patch, by
    their number among all triangles given under its name."""
    names = defaultdict(list)
    for name, tris in groups:
        names[name].append(np.asarray(tris, float))
    out, twice = [], []
    for name, parts in names.items():
        t = np.concatenate(parts)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        size = np.linalg.norm(n, axis=1)
        ok = size > 2e-7
        number = np.nonzero(ok)[0]
        t, n, size = t[ok], n[ok] / size[ok, None], size[ok]
        if not len(t):
            continue
        d = (n * t.mean(1)).sum(1)
        key = np.c_[np.round(n * 150), np.round(d / 0.0008)].astype(np.int64)
        order = np.lexsort(key.T)
        key = key[order]
        cut = np.r_[0, np.where((key[1:] != key[:-1]).any(1))[0] + 1, len(key)]
        total = np.add.reduceat(size[order] / 2, cut[:-1])
        for c in np.where(total >= AREA)[0]:
            ix = order[cut[c] : cut[c + 1]]
            normal = (n[ix] * size[ix, None]).sum(0)
            normal /= np.linalg.norm(normal)
            x, y = basis(normal)
            p = t[ix]
            shapes = sh.polygons(np.stack([p @ x, p @ y], -1))
            whole = sh.union_all(shapes, grid_size=1e-4)
            if whole.area < AREA:
                continue
            points = p.reshape(-1, 3)
            if total[c] - whole.area > AREA:
                twice.append((name, float(total[c] - whole.area), points.mean(0).round(3).tolist()))
            out.append((name, normal, float((p @ normal).mean()), whole, points.min(0), points.max(0), number[ix]))
    return dict(
        name=[q[0] for q in out],
        n=np.array([q[1] for q in out]).reshape(-1, 3),
        d=np.array([q[2] for q in out]),
        shape=[sh.to_wkb(q[3]) for q in out],
        lo=np.array([q[4] for q in out]).reshape(-1, 3),
        hi=np.array([q[5] for q in out]).reshape(-1, 3),
        twice=twice,
        faces=[q[6] for q in out],
    )


def shape(part, i):
    read = part.setdefault("read", {})
    if i not in read:
        read[i] = sh.from_wkb(part["shape"][i])
    return read[i]


def spots(area):
    """A place well inside the area, and one more in each quarter of its box that it reaches."""
    x0, y0, x1, y1 = area.bounds
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    cells = sh.box([x0, x, x0, x], [y0, y0, y, y], [x, x1, x, x1], [y, y, y1, y1])
    parts = [area, *(q for q in sh.intersection(area, cells) if q.area > 1e-4)]
    return np.array([q.representative_point().coords[0] for q in parts])


def blocks(at, size):
    """The numbers of the points, in compact blocks of at most so many."""
    todo = [np.arange(len(at))]
    while todo:
        ix = todo.pop()
        if len(ix) <= size:
            yield ix
            continue
        k = np.ptp(at[ix], axis=0).argmax()
        ix = ix[np.argsort(at[ix, k], kind="stable")]
        todo += [ix[: len(ix) // 2], ix[len(ix) // 2 :]]


def near(a, one, nb, db, lo, hi, two, same, size=512):
    """Pairs that face the same way, whose boxes share enough room and whose planes pass close by each other there.

    Worked out a compact block at a time: one part can have 100,000 patches."""
    for block in blocks((a["lo"][one] + a["hi"][one]) / 2, size):
        rows = one[block]
        some = two[(lo[two] <= a["hi"][rows].max(0)).all(1) & (hi[two] >= a["lo"][rows].min(0)).all(1)]
        for off in range(0, len(some), 16 * size):
            cols = some[off : off + 16 * size]
            ok = a["n"][rows] @ nb[cols].T > np.cos(np.radians(ANGLE))
            for k in range(3):
                ok &= (a["lo"][rows, k][:, None] <= hi[cols, k][None]) & (a["hi"][rows, k][:, None] >= lo[cols, k][None])
            i, j = np.nonzero(ok)
            i, j = rows[i], cols[j]
            if same:
                i, j = i[i < j], j[i < j]
            low, high = np.maximum(a["lo"][i], lo[j]), np.minimum(a["hi"][i], hi[j])
            side = np.sort(high - low, axis=1)
            mid, n, m = (low + high) / 2, a["n"][i], nb[j]
            cos = (n * m).sum(1)
            gap = db[j] - ((mid - n * ((mid * n).sum(1) - a["d"][i])[:, None]) * m).sum(1)
            lean = np.sqrt(np.maximum(1 - cos * cos, 0)) * np.linalg.norm(high - low, axis=1) / 2
            ok = (abs(gap) <= 1.5 * NEAR + lean) & (side[:, 1] * side[:, 2] >= AREA / 2)
            i, j = i[ok], j[ok]
            for k in range(0, len(i), 2000):
                yield i[k : k + 2000], j[k : k + 2000]


def bases(n):
    """basis() for many normals."""
    a = np.where(abs(n[:, 2:]) < 0.9, [0.0, 0, 1], [1.0, 0, 0])
    x = np.cross(a, n)
    x /= np.linalg.norm(x, axis=1)[:, None]
    return x, np.cross(n, x)


def shared(a, b, i, j, turn, move):
    """The rows of (i, j) whose shapes cover each other over more than AREA, and that area, drawn in the plane of a's patch."""
    x, y = bases(a["n"][i])
    bx, by = (q @ turn for q in bases(b["n"][j]))
    axes = np.stack([np.stack([(p * q).sum(1) for q in (x, y)], -1) for p in (bx, by)], 1)
    origin = (b["n"][j] * b["d"][j][:, None]) @ turn + move
    at = np.stack([(origin * x).sum(1), (origin * y).sum(1)], -1)
    first = np.array([shape(a, k) for k in i], object)
    second = np.array([shape(b, k) for k in j], object)
    points, of = sh.get_coordinates(second, return_index=True)
    second = sh.set_coordinates(second, np.einsum("ij,ijk->ik", points, axes[of]) + at[of])
    try:
        common = sh.intersection(first, second, grid_size=1e-4)
    except sh.errors.GEOSException:
        common = np.full(len(i), None, object)
        for k in range(len(i)):
            try:
                common[k] = sh.intersection(first[k], second[k], grid_size=1e-4)
            except sh.errors.GEOSException:
                pass
    return [(int(i[k]), int(j[k]), common[k]) for k in np.nonzero(sh.area(common) >= AREA)[0]]


def match(a, b, turn=None, move=None, same=False):
    """Rows of [patch of a, patch of b, gap in metres (b in front of a: above 0), area, places (up to five) in a's frame]."""
    if not len(a["d"]) or not len(b["d"]):
        return []
    turn = np.eye(3) if turn is None else np.asarray(turn, float)
    move = np.zeros(3) if move is None else np.asarray(move, float)
    scale = np.linalg.norm(turn[0])
    # Only what lies in a's box, looked up in b's own frame first: b can be a whole quarter of ground.
    low, high = a["lo"].min(0) - NEAR, a["hi"].max(0) + NEAR
    room = (low + (high - low) * CORNERS - move) @ np.linalg.inv(turn)
    part = np.where((b["lo"] <= room.max(0)).all(1) & (b["hi"] >= room.min(0)).all(1))[0]
    if not len(part):
        return []
    nb = np.zeros_like(b["n"])
    nb[part] = b["n"][part] @ turn / scale
    db = b["d"] * scale + nb @ move
    box = (b["lo"][part][:, None] + (b["hi"] - b["lo"])[part][:, None] * CORNERS) @ turn + move
    lo, hi = np.full_like(b["lo"], np.inf), np.full_like(b["hi"], -np.inf)
    lo[part], hi[part] = box.min(1) - NEAR, box.max(1) + NEAR
    one = np.where((a["lo"] <= hi[part].max(0)).all(1) & (a["hi"] >= lo[part].min(0)).all(1))[0]
    if not len(one):
        return []
    two = np.where((lo <= a["hi"][one].max(0)).all(1) & (hi >= a["lo"][one].min(0)).all(1))[0]
    if not len(two):
        return []
    out = []
    pairs = (q for i, j in near(a, one, nb, db, lo, hi, two, same) for q in shared(a, b, i, j, turn, move))
    for i, j, common in pairs:
        n, m = a["n"][i], nb[j]
        x, y = basis(n)
        cos = n @ m

        def place(q):
            return q[:, :1] * x + q[:, 1:] * y + n * a["d"][i]

        def gap(q):
            return (db[j] - place(q) @ m) / cos

        far = gap(sh.get_coordinates(common))
        if far.min() > NEAR or far.max() < -NEAR:
            continue
        if far.max() - far.min() > 0.002 and (far.max() > NEAR or far.min() < -NEAR):
            # The two lean against each other: only the strip where they are close.
            slope = -np.array([m @ x, m @ y]) / cos
            size = np.linalg.norm(slope)
            u = slope / size
            v = np.array([-u[1], u[0]]) * 1000
            start = gap(np.zeros((1, 2)))[0]
            p, q = u * (-NEAR - start) / size, u * (NEAR - start) / size
            common = sh.intersection(common, sh.Polygon([p - v, q - v, q + v, p + v]))
            if common.is_empty or common.area < AREA:
                continue
        q = spots(common)
        out.append((i, j, float(gap(q)[0]), float(common.area), place(q)))
    return out
