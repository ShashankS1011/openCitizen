"""Shared construction frames and emitter transfer to Meridian's production mesh."""

from __future__ import annotations

from functools import cached_property

import numpy as np
import shapely as s

from ..nightlane.metal import Fit
from ..urban_blocks.fabrication import studio


class Layer:
    """Local triangles are kept near zero to preserve the trim on large sites."""

    def __init__(self, model, rail):
        for key, group in model.mesh.faces.items():
            model.mesh.faces[key] = rail.mapped(group)
        self.faces = model.mesh.triangles()
        self.origin = rail.origin
        self.lights = []
        support = Fit(model.mesh, rail.point, False, self.lights)
        for light in model.lights:
            fixture(support, light)
        self.low = min(float(t[:, :, 2].min()) for t in self.faces.values())
        self.high = max(float(t[:, :, 2].max()) for t in self.faces.values())
        self.visible = sum(len(t) for (k, _), t in self.faces.items() if k >= 0)
        self.solid = sum(len(t) for (_, c), t in self.faces.items() if c)

    @cached_property
    def footprint(self):
        """Project the actual closed shapes, including their proxy and all finish edges."""
        xy = np.concatenate(list(self.faces.values()))[:, :, :2].astype(float)
        u = xy[:, 1] - xy[:, 0]
        v = xy[:, 2] - xy[:, 0]
        visible = u[:, 0] * v[:, 1] > u[:, 1] * v[:, 0]
        # Translate before union. Translating an already-unioned ring can
        # collapse a sub-ulp intersection into an invalid two-point hole.
        return s.union_all(s.polygons(xy[visible] + self.origin))

    def emit(self, m):
        # m.pt is the caller's rigid modelling frame. Mirrored decorations
        # preserve orientation and use the very same physical components.
        anchor = np.asarray(m.pt(*self.origin, 0.0))
        transform = np.array([m.pt(*axis) for axis in np.eye(3)]) - m.pt(0.0, 0.0, 0.0)
        for key, t in self.faces.items():
            xyz = t @ transform + anchor
            m.mesh.faces[key].extend(xyz[:, ::-1] if m.flip else xyz)
        for light in self.lights:
            fixture(m, light, self.origin)


def fixture(m, light, origin=(0.0, 0.0)):
    x, y, z = light["point"]
    m.fixture(
        light["id"],
        (x + origin[0], y + origin[1], z),
        light["aim"],
        (light["width_m"], light["height_m"]),
        light["lumens"],
        light["reach_m"],
        light["colour"],
        light["axis"],
    )


def lower(p):
    from .furniture import foundation

    model = studio()
    for i, station in enumerate(p.posts):
        foundation(model.moved(station), p, i)
    return Layer(model, p.rail)


def upper(p):
    from .crown import arbor
    from .panels import skin

    model = studio()
    arbor(model, p)
    skin(model, p)
    return Layer(model, p.rail)


def build(m, p):
    """Append both visual and collision geometry to the caller's shared model."""
    p._base.emit(m)
    p._canopy.emit(m)
