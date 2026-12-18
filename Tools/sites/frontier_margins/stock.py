"""Site-space furniture and calibrated UVs for actual scanned ground layers."""

from __future__ import annotations
from contextlib import contextmanager
from hashlib import sha1
import numpy as np

from Tools.sites.frontier_works.stock import MATERIALS, bake
from Tools.sites.frontier_works.plan import SOURCES, PARENTS

HALE, TIDE, PALE = "world_frosthold", "world_tidewatch", "tycho"
FRONTIER = "03ec7f2f10c1de9d02d97d35f6bab2cb1170a61f"

# These are previews. UE uses the three existing Vesper/Cinder scans via
# dedicated tinted child instances. The tile sizes below are measured in metres.
FINISH = {
    "firn": ("FM_IceTailings", (0.707, 0.759, 0.831)),
    "tracked": ("FM_CompactedIce", (0.37, 0.404, 0.449)),
    "marker": ("FM_Guide", (0.92, 0.59, 0.22)),
    "luminaire": ("FM_Lens", (0.93, 0.95, 1.0)),
    "dust": ("FM_SinterFines", (0.551, 0.522, 0.471)),
}


@contextmanager
def minerals():
    if set(MATERIALS).intersection(FINISH):
        raise RuntimeError("Frontier mineral material name already in use")
    MATERIALS.update(FINISH)
    try:
        yield
    finally:
        for key in FINISH:
            MATERIALS.pop(key)


def deposit(p, pts, faces, uv, mat):
    """An irregular patch with explicit UVs and area-weighted shared normals.

    Kiln's mechanical surfacing applies a common repeat and a per-part phase.
    Ground needs absolute UVs, especially for the 4 by 16 m tracked snow scan.
    """
    if mat not in MATERIALS or mat not in (*FINISH, "gun"):
        raise ValueError(mat)
    v = p.at(np.asarray(pts).reshape(-1, 3))
    f = np.asarray(faces, dtype=np.int32).reshape(-1, 3)
    if p.reflected:
        f = f[:, ::-1]
    a, b, c = v[f].transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    if (cross[:, 2] <= 1.0e-9).any():
        raise ValueError("Backfacing field gradient")
    n = np.zeros_like(v)
    for j in range(3):
        np.add.at(n, f[:, j], cross)
    mag = np.linalg.norm(n, axis=1)
    if not (mag > 1.0e-9).all():
        raise ValueError("Unused or unsupported bank vertex")
    data = np.column_stack((v, n / mag[:, None], np.asarray(uv).reshape(-1, 2)))
    p.groups[mat].append((data.astype("<f4"), f))


def tessellate(x, y, z, *, waterline=-0.003, channels=()):
    """Triangulate a graded irregular lattice, keeping buried toes at all cuts."""
    xyz = np.stack((x, y, z), axis=2).reshape(-1, 3)
    v = np.arange(z.size).reshape(z.shape)
    a, b, c, d = v[:-1, :-1], v[:-1, 1:], v[1:, 1:], v[1:, :-1]
    # Prefer the shorter 3D diagonal. Small jitter breaks long blade-straight edges.
    ac = np.sum((xyz[a] - xyz[c]) ** 2, axis=2)
    bd = np.sum((xyz[b] - xyz[d]) ** 2, axis=2)
    f = np.where(
        (ac < bd)[:, :, None], np.stack((a, b, c, a, c, d), axis=2), np.stack((a, b, d, b, c, d), axis=2)
    ).reshape(-1, 3)
    f = f[xyz[f, 2].max(axis=1) > waterline]
    idx, inv = np.unique(f.reshape(-1), return_inverse=True)
    return (xyz[idx], inv.reshape(-1, 3), *(c.ravel()[idx] for c in channels))


def verify_parent(places=SOURCES):
    for name, original in (*PARENTS.items(), ("frontier_works_v1", FRONTIER)):
        path = places / (name + ".json")
        if sha1(path.read_bytes()).hexdigest() != original:
            raise ValueError(f"Re-check Frontier grounding before fitting a changed {name}")


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def recenter(points, faces):
    """Conserve each UV gradient while avoiding distant half-float coordinates.

    The three Megascans and all stock PBR finishes wrap. Adjacent islands
    differ by exactly an integer number of repeats. A hardware split line
    therefore neither changes scale nor forces a normal or texture seam.
    """
    uv = points[:, 6:8]
    if np.abs(uv).max() < 1.0:
        return points, faces
    if np.ptp(uv, axis=0).max() < 0.95:
        points[:, 6:8] -= np.rint((uv.max(0) + uv.min(0)) * 0.5)
        return points, faces
    shift = np.rint(uv[faces].mean(1)).astype(np.int32)
    split = np.column_stack((faces.reshape(-1), np.repeat(shift, 3, axis=0)))
    keys, inverse = np.unique(split, axis=0, return_inverse=True)
    kept = points[keys[:, 0]]
    kept[:, 6:8] -= keys[:, 1:3]
    return kept, inverse.reshape(-1, 3)


def exported(name, kit, fn, *args):
    def prepared(p, c):
        fn(p, c, *args)
        for sections in p.groups.values():
            sections[:] = [recenter(v, f) for v, f in sections]

    with minerals():
        return bake(name, kit, prepared)
