"""Cast in site metres. Hard edges have split normals and continuous fillets."""

from __future__ import annotations
import numpy as np

from ..kharis_windworks.clay import Kiln, unit
from ..civic.carving import MATERIALS, SOLAR, NIGHT, SEAL, STONE, TILE
from ....world.orbital_decks.parts import PALETTE

# Existing named surfaces used by the civic court. The leaf shader has a
# non-repeating chart and resolves in its original canopy package.
FINISH = {
    **{
        k: PALETTE[k]
        for k in (
            "cobalt",
            "hull",
            "steel",
            "blue",
            "bronze",
            "brass",
            "timber",
            "orange",
            "wine",
            "cyan",
            "warm",
        )
    },
    "white": PALETTE["white"],
    "cell": MATERIALS[SOLAR],
    "shadow": MATERIALS[NIGHT],
    "pave": MATERIALS[SEAL],
    "pale": MATERIALS[STONE],
    "slate": MATERIALS[TILE],
    "rose": ("MI_NL41_Rose", (1.0, .087, .364)),
    "jade": ("MI_NL41_Jade", (.087, .938, .588)),
    "leaf": ("MI_MeridianLeaf", (0.14, 0.346, 0.072)),
}
METAL = {"cobalt", "hull", "steel", "blue", "bronze", "brass", "shadow"}
REPEAT = {
    "cell": 1.72,
    "pave": 3.2,
    "pale": 2.6,
    "slate": 2.0,
    "timber": 1.45,
    "bronze": 1.1,
    "brass": 1.1,
    "steel": 1.65,
}
UP = np.array([0.0, 0.0, 1.0])


def along(lines):
    """Smoothed unit tangents for an open undulating rail."""
    delta = unit(np.diff(lines, axis=0))
    return unit(np.concatenate([delta[:1], delta[:-1] + delta[1:], delta[-1:]]))


def sweep(line, profile, guide=UP):
    """Profile is CCW, looking back at the start of the sweep."""
    t = along(line)
    w = unit(np.cross(np.asarray(guide), t))
    h = np.cross(t, w)
    q = np.asarray(profile)
    return np.asarray(line)[:, None, :] + q[..., 0, None] * w[:, None, :] + q[..., 1, None] * h[:, None, :]


def oval(w, d, n=12, angle=0.0):
    a = np.arange(n) * (2.0 * np.pi / n) + angle
    w, d = np.broadcast_arrays(w, d)
    return np.stack([0.5 * w[..., None] * np.cos(a), 0.5 * d[..., None] * np.sin(a)], axis=-1)


def edge(width, height, cut):
    """Small bevelled rectangle, total dimensions."""
    a, b = 0.5 * width, 0.5 * height
    e = min(cut, 0.9 * a, 0.9 * b)
    if e <= 0.0:
        return np.array([[-a, -b], [a, -b], [a, b], [-a, b]])
    return np.array(
        [[-a + e, -b], [a - e, -b], [a, -b + e], [a, b - e], [a - e, b], [-a + e, b], [-a, b - e], [-a, -b + e]]
    )


class Studio(Kiln):
    """Split die for the display and its player-facing physical surface."""

    def __init__(self, collision=False, groups=None, basis=None, origin=None):
        self.collision = collision
        super().__init__(groups, basis, origin)

    def place(self, *args, **kwargs):
        sub = super().place(*args, **kwargs)
        return Studio(self.collision, sub.groups, sub.basis, sub.origin)

    def _emit(self, xyz, normals, uv, indices, coat, flip=False):
        pos = self.at(np.asarray(xyz).reshape(-1, 3))
        faces = indices[:, ::-1] if self.reflected != flip else indices
        if self.collision:
            self.groups["physical"].append((np.float32(pos), faces))
            return
        if coat == "stem":
            # Share the foliage response on the scapes, with a narrow
            # longitudinal chart on one green tile per bent segment.
            q = uv.reshape(-1, 2)
            local = (q - q.min(0)) / np.maximum(1.0e-8, np.ptp(q, axis=0))
            uv = np.stack([5.877 - 0.755 * local[:, 1], 1.438 + 0.124 * local[:, 0]], axis=-1)
            coat = "leaf"
        if coat not in FINISH:
            raise KeyError(coat)
        norm = unit(normals.reshape(-1, 3) @ np.linalg.inv(self.basis))
        tex = uv.reshape(-1, 2)
        if coat != "leaf":
            phase = pos[0] @ np.array([[0.327, 0.219], [-0.19, 0.363], [0.234, -0.127]])
            tex = tex / REPEAT.get(coat, 2.1) + phase
            # One whole-number shift per island preserves seams at fp16.
            tex -= np.rint(0.5 * (tex.min(0) + tex.max(0)))
        data = np.column_stack((pos, -norm if flip else norm, tex)).astype("<f4")
        self.groups[coat].append((data, faces))

    def ribbon(self, top, bottom, upper, lower=None, returning=None, *, flip=False):
        """Watertight lamination with separate material returns.

        First grid increases with row along the length and column across.
        Column tangent cross row tangent points out of the top surface.
        """
        a, b = np.asarray(top), np.asarray(bottom)
        self.skin(a, upper, flip=flip)
        self.skin(b, lower or upper, flip=not flip)
        for edge_a, edge_b in (
            (a[0], b[0]),
            (a[:, -1], b[:, -1]),
            (a[-1, ::-1], b[-1, ::-1]),
            (a[::-1, 0], b[::-1, 0]),
        ):
            self.skin([edge_b, edge_a], returning or upper, flip=flip)

    def oval_bar(self, line, width, height, coat, n=12, guide=UP):
        profile = oval(width, height, n)
        self.loft(sweep(line, profile, guide), coat)

    def buffers(self):
        """One indexed section for each real finish. Preserve authored UVs."""
        for key, parts in sorted(self.groups.items()):
            offsets = np.cumsum([0] + [len(v) for v, _ in parts[:-1]])
            faces = np.concatenate([t + i for (_, t), i in zip(parts, offsets, strict=True)])
            data = np.ascontiguousarray(np.concatenate([v for v, t in parts]))
            records = data.view(np.dtype((np.void, data.itemsize * data.shape[1]))).ravel()
            _, unique, inverse = np.unique(records, return_index=True, return_inverse=True)
            yield key, data[unique], inverse.ravel()[faces].astype("<u4")

    def triangles(self):
        for key, parts in sorted(self.groups.items()):
            yield key, np.concatenate([v[t, :3] for v, t in parts])
