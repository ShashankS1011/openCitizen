"""Pedestrian volumes against the collision fitted to the base city.

The ground hosts contain far more than the flat terrace in site.poly. Their
raised alley copings, sloping stairs and courtyard rims are inside the same
chunks, often a whole storey above the grade of the terrace they cross.
"""

from __future__ import annotations

from collections import defaultdict
from math import sqrt

import numpy as np
import shapely as s

from .survey import ASSETS

# The exposed centreline in SpaceQuarterSurvey follows the shop floor.
# A 34 cm radius on a 1.76 m capsule with a 6 cm foot margin puts its
# lowest point 10 cm above terrace grade. Include grazing contacts.
FLOOR = 0.04
SHOE = 0.06
RADIUS = 0.34
GUARD = 0.002
CLEAR = 0.57
STEP = 0.21
HEAD = 2.25


def paired(rows, files):
    """Resolve only the active hosts. Never borrow a collider from another kit."""
    selected = {}
    for key, _ in rows:
        visual = files.get(key)
        solid = files.get(key + "_c")
        if not visual and not solid:
            continue
        if not visual or not solid or visual.parent != solid.parent:
            raise ValueError(f"Mixed ground exports for {key}")
        selected[key] = solid
    return selected


def hosts(rows, root=ASSETS / "loc_kit", *, overrides=None):
    """Use installed poses, including the Tern House replacement for a chunk."""
    from .existing import meshes

    for key, row in rows:
        if key.startswith("meridian_next_chunk_"):
            folder = "meridian_next_chunks_kit"
        elif key == "th01_pier":
            folder = "tern_house"
        else:
            raise ValueError("Unknown terrain collision host " + key)
        if len(row) != 6 or row[5] != 0:
            raise ValueError("Transformed terrain collision host " + key)
        path = (overrides or {}).get(key, root / folder / (key + "_c.glb"))
        for t in meshes(path):
            yield key, t + row[2:5]


def section(t, lower, upper):
    """Exact XY projection inside a horizontal band, including vertical faces.

    A triangular ramp crossing the band carves only the intervening strip.
    Its bounding box can extend over several buildings in the next block.
    Each edge contributes the two ends of its clipped interval.
    """
    z = t[:, :, 2]
    t = t[(z.max(1) >= lower) & (z.min(1) <= upper)]
    if not len(t):
        return np.empty((0,), object)
    u = np.roll(t, 1, axis=1)
    z1 = np.minimum(t[:, :, 2], u[:, :, 2])
    z2 = np.maximum(t[:, :, 2], u[:, :, 2])
    valid = (z2 >= lower) & (z1 <= upper)
    v = u - t
    points = []
    for pole, at in enumerate((lower, upper)):
        # Both ends of a horizontal edge survive if it lies in the band.
        k = np.divide(at - t[:, :, 2], v[:, :, 2], out=np.full_like(z1, pole), where=v[:, :, 2] != 0.0)
        points.append(t[:, :, :2] + np.clip(k, 0.0, 1.0)[:, :, None] * v[:, :, :2])
    # Edges outside the band must not contribute extrapolated points.
    keep = points[0][np.arange(len(t)), valid.argmax(1)]
    pts = np.concatenate([np.where(valid[:, :, None], p, keep[:, None, :]) for p in points], axis=1)
    return s.convex_hull(s.multipoints(pts))


def footprint(t, ground, plot, lower, upper, radius):
    parts = section(t, ground + lower, ground + upper)
    if not len(parts):
        return s.Polygon()
    # Project in the unrounded authoring frame. Weld at 0.1 mm only
    # after clipping, as for the support triangles in network.bearing.
    near = parts[s.dwithin(parts, plot, radius)]
    if not len(near):
        return s.Polygon()
    # Oblique vertical retaining walls can leave a roundoff sliver
    # (area below 1e-10 square metres along a 90 m edge). A grid
    # union discards a collapsed polygon. Preserve its linear support.
    length = s.length(near)
    thin = (s.get_type_id(near) == s.GeometryType.POLYGON) & (s.area(near) <= length * 0.0001)
    near[thin] = s.boundary(near[thin])
    tiny = length < 0.0003
    near[tiny] = s.point_on_surface(near[tiny])
    return s.union_all(near, grid_size=0.0001)


def leads(p):
    """Street endpoints and approaches, shared by placement and the survey."""
    if len(p.route) < 2:
        raise ValueError(f"Missing public route on {p.key} in block {p.block}")
    route = [p.axis.xy(*v) for v in p.route]
    route[0] = p.mouth(False).xy(1.015, 0)
    route[-1] = p.mouth(True).xy(1.015, 0)
    yield 1, route
    if p.key == "bazaar":
        yield 7, [p.axis.xy(0, sign * (p.depth * 0.5 + 1.04)) for sign in (-1, 1)]


class Grade:
    def __init__(self, faces, ground, plot):
        # A normal low step can be crossed in the public network. Keep
        # fixed-height authored routes, including the part outside a parcel,
        # away from all raised geometry within their sweep.
        # Below STEP, only the spherical toe can touch a kerb. Use
        # the maximum radius of its circular sections through this band.
        # Above it we keep the full pedestrian planning envelope.
        toe = sqrt(RADIUS**2 - (FLOOR + SHOE + RADIUS - STEP) ** 2)
        # The extra 5 mm covers registration and polygon chord error
        # on the low band. Keep raw obstacles for road generators that
        # perform their own erosion by pedestrian radius.
        reach = toe + 0.005
        low = footprint(faces, ground, plot, FLOOR + SHOE - GUARD, STEP, reach).buffer(reach, quad_segs=6)
        self.obstacles = footprint(faces, ground, plot, STEP, HEAD, CLEAR)
        self.high = self.obstacles.buffer(CLEAR, quad_segs=6)
        self.body = self.high.union(low)
        s.prepare(self.body)
        s.prepare(self.high)

    def permits(self, p):
        if self.body.intersects(p.shape):
            return False
        if p.kind != "passage" and not p.route:
            return True
        return all(not self.body.intersects(s.LineString(line)) for _, line in leads(p))


class Ground:
    def __init__(self, plots, blocks, tiles):
        self._current = None
        self.plots = plots
        self.heights = np.array([q["z"] for q in blocks])
        self.faces = defaultdict(list)
        tree = s.STRtree(plots)
        for key, t in tiles:
            for j in range(0, len(t), 16384):
                part = t[j : j + 16384]
                lo, hi = part.min(1), part.max(1)
                cols = s.box(*(lo[:, :2] - CLEAR).T, *(hi[:, :2] + CLEAR).T)
                f, b = tree.query(cols)
                h = self.heights[b]
                use = (hi[f, 2] >= h + FLOOR + SHOE - GUARD) & (lo[f, 2] <= h + HEAD)
                f, b = f[use], b[use]
                for i in np.unique(b):
                    self.faces[int(i)].append(part[f[b == i]])

    def __getitem__(self, i):
        if self._current is not None and self._current[0] == i:
            return self._current[1]
        sect = self.faces.get(i)
        t = np.concatenate(sect) if sect else np.empty((0, 3, 3))
        cell = Grade(t, self.heights[i], self.plots[i])
        self._current = (i, cell)
        return cell
