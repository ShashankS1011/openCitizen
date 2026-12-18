"""A laminated, twisted solar vane. All profiles meet along shared seams.

The thin luminous circuits, drains and spaced photovoltaic vaults are parts
of the same closed shell. Each side has a small cutback below the lip so
the glazing reads as an assembly in profile. No masked faces or overlay.
"""

from __future__ import annotations

from math import comb
from dataclasses import dataclass

import numpy as np
from ..kharis_windworks.clay import _faces, _uv, _tangents, unit
from .casting import UP


def emit(p, q, finishes, flip=False):
    """Route a continuous loft to multiple named finishes."""
    rows, cols, _ = q.shape
    names = np.broadcast_to(finishes, (rows - 1, cols - 1))
    ix = _faces(rows, cols)
    uv = _uv(q)
    normal = unit(np.cross(_tangents(q, 1, False), _tangents(q, 0, False)))
    for key in np.unique(names):
        select = np.repeat((names == key).ravel(), 2)
        vv, sel = np.unique(ix[select].ravel(), return_inverse=True)
        p._emit(
            q.reshape(-1, 3)[vv],
            normal.reshape(-1, 3)[vv],
            uv.reshape(-1, 2)[vv],
            sel.reshape(-1, 3),
            str(key),
            flip,
        )


def bernstein(t, controls):
    """The last three control coordinates set breadth, roll and transverse camber."""
    n = len(controls) - 1
    return np.stack([comb(n, k) * (t**k) * (1.0 - t) ** (n - k) for k in range(n + 1)], axis=-1) @ controls


# From the collector spine out to the ceramic lip. The first three
# profiles are vertical offsets from the same daylight surface.
V = np.array([0.0, 0.029, 0.046, 0.069, 0.265, 0.493, 0.682, 0.801, 0.822, 0.87, 0.925, 0.962, 0.991, 1.0])
OUTER = np.array(
    [0.0, -0.009, -0.047, -0.037, -0.034, -0.033, -0.031, -0.028, -0.052, -0.009, -0.004, -0.011, -0.025, -0.045]
)
SOFFIT = np.array(
    [
        -0.265,
        -0.257,
        -0.228,
        -0.191,
        -0.152,
        -0.135,
        -0.128,
        -0.128,
        -0.119,
        -0.117,
        -0.133,
        -0.132,
        -0.12,
        -0.106,
    ]
)
VANE = np.r_[-V[:0:-1], V]


def sym(values):
    return np.concatenate([values[:0:-1], values])


def paired(values):
    return list(reversed(values)) + values


@dataclass(frozen=True)
class Foil:
    controls: np.ndarray
    bays: int
    warm: bool
    gauge: float
    lift: float
    secondary: bool

    def skin(self, t, v):
        t, v = np.broadcast_arrays(t, v)
        # Sweep each bank of cassettes from the collector spine out. Both
        # edges and the middle keep the prescribed plan and closed tips.
        lean = -0.057 if self.secondary else 0.078 if self.warm else 0.061
        t = t + lean * np.sin(np.pi * t) * np.abs(v) ** 1.47
        band = bernstein(t, self.controls)
        tangent = unit(bernstein(t, np.diff(self.controls[:, :2], axis=0)))
        dy, dx = -tangent[..., 0], tangent[..., 1]
        q = band[..., :3].copy()
        q[..., 0] += v * band[..., 3] * dx
        q[..., 1] += v * band[..., 3] * dy
        q[..., 2] += self.lift + v * band[..., 4] - v * v * band[..., 5]
        return q

    def thickness(self, t):
        return self.gauge * (0.72 + 0.28 * np.sin(np.pi * t))

    def underside(self, t, v):
        skin = self.skin(t, v)
        skin[..., 2] += np.interp(np.abs(v), V, SOFFIT) * self.thickness(t)
        return skin

    def grid(self):
        # Small transverse collection ducts divide full-width cassettes.
        ts = np.r_[
            (np.arange(self.bays)[:, None] + [0.0, 0.031, 0.064, 0.5, 0.936, 0.969]).ravel() / self.bays, 1.0
        ]
        seam = np.tile([1.0, 0.526, 0.0, 0.0, 0.0, 0.526], self.bays)
        t = ts[:, None]
        a = self.skin(t, VANE)
        shade = a.copy()
        a[:, :, 2] += (
            sym(OUTER) - np.r_[seam, 1.0][:, None] * 0.028 * (np.abs(VANE) < 0.819) * (np.abs(VANE) > 0.056)
        ) * self.thickness(t)
        shade[:, :, 2] += sym(SOFFIT) * self.thickness(t)
        return a, shade

    def envelope(self):
        """Follow the twists and lip, bridging only the 28 mm ducts.

        Sample each shoulder and rolled edge. Approximating the whole
        crown by an arc or allowing shoes to fall into narrow channels
        produces visible footing errors on the long Regatta sails.
        """
        t = np.linspace(0.0, 1.0, 2 * self.bays + 1)[:, None]
        v = np.delete(VANE, [1, 3, 23, 25])
        top = self.skin(t, v)
        trough = (np.abs(v) > 0.056) & (np.abs(v) < 0.819)
        offset = np.interp(np.abs(v), V, OUTER)
        step = 0.5 + 0.5 * np.cos(t * 2.0 * np.pi * self.bays)
        top[:, :, 2] += (offset[None, :] - 0.014 * trough[None, :] * step) * self.thickness(t)
        return t.ravel(), v, top, self.underside(t, v)

    def build(self, p):
        if p.collision:
            _, _, a, b = self.envelope()
            p.ribbon(a, b, "shadow")
            return
        a, b = self.grid()
        skin = "bronze" if self.warm else "cobalt"
        gasket = "brass" if self.warm else "steel"
        pulse = "warm" if self.warm else "cyan"
        enamel = "hull"
        rim = "blue" if self.warm or self.secondary else "cobalt"
        panels = np.array(
            paired(
                [
                    gasket,
                    "steel",
                    "shadow",
                    "cell",
                    "cell",
                    "cell",
                    "cell",
                    "shadow",
                    rim,
                    enamel,
                    enamel,
                    gasket,
                    "steel",
                ]
            ),
            dtype="<U12",
        )
        coats = np.tile(panels, (len(a) - 1, 1))
        rows = np.arange(len(coats))
        coats[(coats == "cell") & ((rows % 6 == 0) | (rows % 6 == 5))[:, None]] = "shadow"
        # A brushed alloy bus every third bay, with thin bronze over the
        # other recessed joints. The cold auxiliary ribs face aft.
        collector = (np.abs(VANE[:-1] + VANE[1:]) > 0.14) & (np.abs(VANE[:-1] + VANE[1:]) < 1.49)
        tapped = ((rows % 6 == 0) & (rows // 6 % 3 == 1))[:, None] & collector
        coats[tapped] = gasket
        # Opposing embossed fins cap the exposed tip and gland.
        coats[(coats == "cell") & ((rows < 2) | (rows >= len(coats) - 2))[:, None]] = skin
        emit(p, a, coats)
        soffit = paired(
            ["steel", skin, gasket, skin, enamel, enamel, enamel, "steel", enamel, skin, pulse, "steel", "shadow"]
        )
        emit(p, b, soffit, flip=True)
        self.ribs(p)
        for s, t in ((a[0], b[0]), (a[:, -1], b[:, -1]), (a[-1, ::-1], b[-1, ::-1]), (a[::-1, 0], b[::-1, 0])):
            strip = np.array([t, t + 0.22 * (s - t), t + 0.451 * (s - t), t + 0.64 * (s - t), s])
            emit(p, strip, np.array(["steel", skin, pulse, enamel])[:, None])

    def ribs(self, p):
        """Coved metal ribs. Opposite winglets share an integral spine."""
        length = np.linalg.norm(np.diff(self.controls, axis=0)[:, :3], axis=1).sum()
        step = (0.051 if self.secondary else 0.067) * self.gauge / length
        vv = np.array([0.043, 0.069, 0.16, 0.265, 0.381, 0.493, 0.61, 0.682, 0.778, 0.801])
        for j in range(1, self.bays):
            primary = j % 3 == 1
            # Each end is buried behind the rolled rib. The lens occupies
            # only the shaded central third of the underside.
            t = j / self.bays
            for sign in (-1.0, 1.0):
                v = vv * sign
                if sign < 0.0:
                    v = v[::-1]
                gauge = step * (0.45 + 0.56 * (1.0 - np.abs(v)))
                if not primary:
                    gauge *= 0.443
                s = np.array([t - 0.51 * gauge, t + 0.51 * gauge])
                bed = self.underside(s, v)
                drop = self.gauge * ((0.028 if primary else 0.014) + 0.024 * (1.0 - np.abs(v)))
                q = bed - UP * drop[:, None]
                p.ribbon(
                    bed + UP * 0.032,
                    q,
                    "shadow",
                    "brass" if self.warm else "steel",
                    "bronze" if self.warm else "cobalt",
                )
                if primary:
                    v = v[2:-2]
                    h = t + np.array([-0.217, 0.217])[:, None] * gauge[2:-2]
                    lamp = self.underside(h, v) - UP * drop[2:-2, None]
                    p.ribbon(
                        lamp + 0.011 * UP,
                        lamp - 0.007 * UP,
                        "steel",
                        "warm" if self.warm else "cyan",
                        returning="steel",
                    )


def vane(g, controls, bays, *, gauge=1.0, secondary=False, drop=0.0, warm=None):
    """Calibrate to the measured crest of the actual laminate."""
    if warm is None:
        warm = g.warm
    controls = np.array(controls, dtype=float)
    draft = Foil(controls, bays, warm, gauge, 0.0, secondary)
    outer, _ = draft.grid()
    z = outer[:, :, 2]
    lift = float(g.height - drop - z.max())
    return Foil(controls, bays, warm, gauge, lift, secondary)
