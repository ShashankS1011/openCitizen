"""Measured stair profiles and optional additive repairs of terrace approaches.

A scheduled landing is a correction to an installed flight. Never infer that
a correction exists from a steep pitch alone. The sleeve keeps the original
width, with local +X from the low toe to the high landing. The low end can
lip onto the pavement inside a separately clearance-checked nosing.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np

from .plan import Axis

COVER = 0.018


@dataclass(frozen=True)
class Flight:
    """Dimensions and lower-end datum, derived from the actual access row."""

    axis: Axis
    z: float
    width: float
    length: float
    rise: float
    uphill: bool
    landing: float
    count: int
    step: float
    foot: float
    top: float
    extension: float = 0.0
    start: float = 0.0
    cut: float = 0.0
    shift: float = 0.0

    @classmethod
    def fit(cls, row, landing):
        extension = start = cut = shift = 0.0
        retain = isinstance(landing, dict)
        if retain:
            if set(landing) != {"landing", "entry_shift"}:
                raise ValueError("A partial sleeve needs landing and entry_shift")
            shift = float(landing["entry_shift"])
            landing = float(landing["landing"])
        if isinstance(landing, (tuple, list)):
            landing, extension, start = map(float, landing)
        a, b = row["pavement"], row["terrace"]
        uphill = b[2] > a[2]
        low, high = (a, b) if uphill else (b, a)
        d = math.dist(low[:2], high[:2])
        width = row["width_m"]
        rise = high[2] - low[2]
        toe, cap = (0.026, 0.035) if uphill else (0.035, 0.026)
        delta = rise + cap - toe
        count = max(3, math.ceil(delta / 0.18))
        step = delta / count
        foot = toe + 0.5 * step + COVER
        top = rise + cap + COVER
        if retain:
            # Preserve the first tread exactly where raising the existing
            # pavement lip would leave an excessive first rise.
            from .terrain import CLEAR

            if not uphill or not abs(shift) + CLEAR <= width * 0.5:
                raise ValueError("Outside the physical stair width")
            cut = d / count - 0.008
            foot += step
            count -= 1
        if (
            not 0.0 < landing < d
            or not math.isfinite(width)
            or width <= 0
            or not (0 <= extension <= 0.42 and -0.24 <= start <= foot)
            or (extension and (not uphill or (foot - start) > 0.66 * extension))
            or d < 1.0
            or delta < 0.35
            or landing < 0.5 * d / (count + int(retain))
            or (d - landing - cut) / (count - 0.5) < 0.24
        ):
            raise ValueError("An additive landing cannot fit this stair")
        angle = math.degrees(math.atan2(high[1] - low[1], high[0] - low[0]))
        return cls(
            Axis(low[0], low[1], angle),
            low[2],
            width,
            d,
            rise,
            uphill,
            landing,
            count,
            step,
            foot,
            top,
            extension,
            start,
            cut,
            shift,
        )

    @property
    def run(self):
        return self.length - self.landing

    @property
    def pitch(self):
        # Existing half-rise end treads. The first is centred on the toe.
        return (self.run - self.cut) / (self.count - 0.5)

    @property
    def placement(self):
        return self.axis.x, self.axis.y, self.z, self.axis.angle

    @property
    def spec(self):
        if self.cut:
            return dict(landing=self.landing, entry_shift=self.shift)
        return (self.landing, self.extension, self.start) if self.extension else self.landing

    @property
    def section(self):
        path = ((self.cut, self.foot), (self.run, self.top), (self.length, self.top))
        return ((-self.extension, self.start), *path) if self.extension else path

    @property
    def walk(self):
        if self.cut:
            return ((0.0, self.foot - self.step - COVER), *self.section)
        return self.section

    @property
    def course(self):
        """Actual support at the footprint endpoints, pavement to terrace."""
        points = [[*self.axis.xy(x, self.shift if x <= self.cut else 0.0), self.z + h] for x, h in self.walk]
        return points if self.uphill else points[::-1]

    def steps(self):
        """Tread runs, contact elevations and terminal horizontal landing."""
        prev = self.cut
        for i in range(self.count):
            end = self.cut + (i + 0.5) * self.pitch
            yield prev, end, self.foot + self.step * i
            prev = end
        yield self.run, self.length, self.top

    @property
    def bearing(self):
        """Actual solid. Keep the walking datums independent of triangle joints.

        At the top, a short asymmetric bevel joins the slope to the landing
        so its centre and its diagonal both miss the grade break. Limit the
        depth to 9 mm inside the 18 mm cover over old treads. A whole,
        unextended uphill stair also laps the adjoining sidewalk. Never
        project the lip into a retained first step or another toe ramp.
        """
        grade = (self.top - self.foot) / (self.run - self.cut)
        lead = min(0.023, 0.009 / grade)
        path = list(self.section)
        if self.uphill and not self.cut and not self.extension:
            path[0] = (-lead, self.foot - grade * lead)
        path[-2:-1] = [(self.run - lead, self.top - grade * lead), (self.run + 0.055, self.top)]
        return tuple(path)

    def contact(self):
        """Top triangles in the local frame used for collision and validation."""
        r = self.width * 0.5
        out = []
        for (x, z), (u, h) in zip(self.bearing, self.bearing[1:]):
            a, b, c, d = (x, -r, z), (u, -r, h), (u, r, h), (x, r, z)
            out.extend(((a, b, c), (a, c, d)))
        return np.asarray(out)

    def collision(self):
        """Closed local contact ramps matching the published collision mesh."""
        r = self.width * 0.5
        depth = 0.16
        triangles = []

        def quad(v):
            triangles.extend(([v[0], v[1], v[2]], [v[0], v[2], v[3]]))

        for face in self.contact():
            triangles.extend((face, face[::-1] - [0.0, 0.0, depth]))
        for (x, z), (u, h) in zip(self.bearing, self.bearing[1:]):
            for side in (-1, 1):
                y = side * r
                quad([(x, y, z - depth), (u, y, h - depth), (u, y, h), (x, y, z)][::(-side)])
        for side, (x, z) in ((-1, self.bearing[0]), (1, self.bearing[-1])):
            quad([(x, -r, z - depth), (x, r, z - depth), (x, r, z), (x, -r, z)][::side])
        return np.asarray(triangles)

    def site_collision(self):
        u, v = self.axis.rotation
        return self.collision() @ np.array([[u, v, 0.0], [-v, u, 0.0], [0.0, 0.0, 1.0]]) + np.asarray(
            self.placement[:3]
        )

    def cast(self, m):
        """Append a visual sleeve and closed walk ramp to an urban_blocks Fit.

        The caller supplies the local +X flight frame. There is no mesh export,
        placement mutation or change to the underlying terrain in this method.
        """
        from ..urban_blocks.fabrication import ASHLAR

        r = self.width * 0.5
        for face in self.collision():
            m.face(face.tolist(), -1, True)

        # A continuous return hides the old broken coping. Surface detail is
        # face geometry only. Grip strips cannot disturb the contact profile.
        def panel(x, u, y, v, z, slot):
            m.face([(x, y, z), (u, y, z), (u, v, z), (x, v, z)], slot)

        if not self.extension and self.bearing[0][0] < 0.0:
            x, z = self.bearing[0]
            m.face([(x, -r, z), (0.0, -r, self.foot), (0.0, r, self.foot), (x, r, z)], m.steel)
        if self.extension:
            x = -self.extension
            a, b = self.start, self.foot
            m.face([(x, -r, a), (0.0, -r, b), (0.0, r, b), (x, r, a)], m.slate)
            for side in (-1, 1):
                y = side * r
                m.face([(x, y, a - 0.16), (0.0, y, b - 0.16), (0.0, y, b), (x, y, a)][::(-side)], m.graphite)
            m.face([(x, r, a - 0.16), (x, -r, a - 0.16), (x, -r, a), (x, r, a)], m.graphite)
            for f in (0.22, 0.43, 0.64, 0.85):
                p, q = x * (1 - f) - 0.007, x * (1 - f) + 0.007
                t, u = b + (a - b) * p / x + 0.002, b + (a - b) * q / x + 0.002
                m.face([(p, -r + 0.03, t), (q, -r + 0.03, u), (q, r - 0.03, u), (p, r - 0.03, t)], m.bronze)
        old = self.foot - 0.19
        for i, (x, u, z) in enumerate(self.steps()):
            landing = i == self.count
            panel(x, u, -r, r, z, ASHLAR if landing or i % 3 else m.slate)
            if i or not self.extension:
                m.face([(x, r, old), (x, -r, old), (x, -r, z), (x, r, z)], m.graphite)
            for side in (-1, 1):
                y = side * r
                m.face([(x, y, z - 0.35), (u, y, z - 0.35), (u, y, z), (x, y, z)][::(-side)], m.slate)
            panel(x + 0.005, x + 0.038, -r + 0.006, r - 0.006, z + 0.002, m.steel)
            panel(x + 0.049, x + 0.065, -r + 0.052, r - 0.052, z + 0.002, m.tire)
            for side in (-1, 1):
                y = side * (r - 0.14)
                panel(
                    x + 0.009,
                    x + 0.032,
                    y - 0.078,
                    y + 0.078,
                    z + 0.0035,
                    m.warm if landing or i == 0 else m.bronze,
                )
            old = z
        end = self.length
        m.face([(end, -r, old - 0.35), (end, r, old - 0.35), (end, r, old), (end, -r, old)], m.slate)
        for q in (0.129, 0.183, 0.331):
            if self.landing > q + 0.025:
                panel(end - q - 0.015, end - q, -r + 0.035, r - 0.035, old + 0.002, m.bronze)


def transform(faces, row):
    """Run/cross/height coordinates from the pavement, in either direction."""
    a, b = np.asarray(row["pavement"]), np.asarray(row["terrace"])
    dx, dy, dz = b - a
    d = math.hypot(dx, dy)
    u, v = dx / d, dy / d
    local = (faces - a) @ np.asarray([[u, -v, 0.0], [v, u, 0.0], [0.0, 0.0, 1.0]])
    return d, dz, local


def profile(local, d, rise, y=0.0, extension=0.0):
    """Intersect the ray with all walkable projections, keeping the highest deck.

    Only the local registration band is eligible. An unrelated tall deck above
    the stair must not count as an exposed tread. Walls are evaluated separately
    by the full 3D clearance test.
    """
    dy = local[:, :, 1] - y
    g = local[(dy.min(1) <= 0.0) & (dy.max(1) >= 0.0)]
    if not len(g):
        return None
    normal = np.cross(g[:, 1] - g[:, 0], g[:, 2] - g[:, 0])
    g = g[normal[:, 2] > np.linalg.norm(normal[:, :2], axis=1)]
    if not len(g):
        return None
    a, b = g, np.roll(g, -1, axis=1)
    dy = b[:, :, 1] - a[:, :, 1]
    k = np.divide(y - a[:, :, 1], dy, out=np.zeros_like(dy), where=dy != 0.0)
    good = (dy != 0) & (k >= 0.0) & (k <= 1.0)
    w = a + k[:, :, None] * (b - a)
    j = np.arange(len(g))
    left = w[j, np.argmin(np.where(good, w[:, :, 0], np.inf), axis=1)]
    right = w[j, np.argmax(np.where(good, w[:, :, 0], -np.inf), axis=1)]
    x, z = left[:, 0], left[:, 2]
    dx = right[:, 0] - x
    slope = np.divide(right[:, 2] - z, dx, out=np.zeros(len(dx)), where=dx > 0.0)
    keep = (dx > 0.00002) & (right[:, 0] > -0.125 - extension) & (x < d + 0.125)
    if not keep.any():
        return None
    x, z, end, m = x[keep], z[keep], right[keep, 0], slope[keep]
    events = np.unique(
        np.round(np.clip(np.r_[x, end, -0.12 - extension, d + 0.12], -0.12 - extension, d + 0.12), 5)
    )
    u, v = events[:-1], events[1:]
    mid = (u + v) * 0.5
    mask = (v - u) > 0.0002
    u, v, mid = u[mask], v[mask], mid[mask]
    within = (mid[:, None] >= x) & (mid[:, None] <= end)
    tops = z + (mid[:, None] - x) * m
    guide = rise * np.clip(mid / d, 0, 1)
    use = within & (tops <= guide[:, None] + 0.72) & (tops >= guide[:, None] - 0.38)
    best = np.argmax(np.where(use, tops, -np.inf), axis=1)
    valid = np.any(use, axis=1)
    end_z = z[best] + (v - x[best]) * m[best]
    start_z = z[best] + (u - x[best]) * m[best]
    both = valid[1:] & valid[:-1]
    gap = (v - u)[~valid].sum()
    if not both.any():
        return 0.0, 0.0, gap
    jumps = np.where(both, start_z[1:] - end_z[:-1], 0.0)
    loc = int(np.argmax(np.abs(jumps)))
    return jumps[loc], (v[loc] + u[loc + 1]) * 0.5, gap
