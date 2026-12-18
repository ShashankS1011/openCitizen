"""Fit the yards on the existing, graded four-metre Mos Karris height field.

No runtime height queries or secondary ground meshes. The asymmetric drifts,
cut beds and old tracked passages use the same terrain for sight and contact.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, radians, sin

import numpy as np

from .survey import COUNT, ORIGIN, STEP, smooth, bounds


@dataclass(frozen=True)
class Plot:
    name: str
    x: float
    y: float
    yaw: float
    trade: str

    def axes(self):
        theta = radians(self.yaw)
        a, b = cos(theta), sin(theta)
        return np.array(((a, -b), (b, a)))

    def frame(self, local):
        return np.asarray(local) @ self.axes().T + (self.x, self.y)


class Seat:
    def __init__(self, plot, box):
        self.plan = plot
        self.axes = plot.axes()
        self.lo = box.min(0)
        self.hi = box.max(0)
        self.origin = np.array([plot.x, plot.y])
        self.centre = plot.frame(0.5 * (self.lo + self.hi)[:2])
        self.extent = 0.5 * (self.hi - self.lo)[:2]
        self.radius = self.extent @ np.abs(self.axes.T)
        self.initial = 0.0
        self.foot = 0.0

    def local(self, x, y):
        x = x - self.centre[0]
        y = y - self.centre[1]
        return x * self.axes[0, 0] + y * self.axes[1, 0], x * self.axes[0, 1] + y * self.axes[1, 1]

    def sample(self, pitch=1.91):
        x, y = self.extent
        u, v = np.meshgrid(
            np.linspace(-x, x, int(np.ceil(2.0 * x / pitch)) + 1),
            np.linspace(-y, y, int(np.ceil(2.0 * y / pitch)) + 1),
        )
        return (np.column_stack((u.ravel(), v.ravel())) @ self.axes.T + self.centre).T

    def field(self, s, margin=17.0):
        lo = np.maximum(0, np.floor((self.centre - self.radius - margin - ORIGIN) / STEP).astype(int))
        hi = np.minimum(COUNT, np.ceil((self.centre + self.radius + margin - ORIGIN) / STEP).astype(int) + 1)
        part = np.s_[lo[1] : hi[1], lo[0] : hi[0]]
        x, y = self.local(s.x[part], s.y[part])
        a = np.abs(x) - self.extent[0]
        b = np.abs(y) - self.extent[1]
        d = np.hypot(np.maximum(a, 0.0), np.maximum(b, 0.0)) + np.minimum(np.maximum(a, b), 0.0)
        return part, d

    def separation(self, other):
        axes = np.column_stack((self.axes, other.axes))
        return float(
            np.max(
                np.abs((self.centre - other.centre) @ axes)
                - self.extent @ np.abs(self.axes.T @ axes)
                - other.extent @ np.abs(other.axes.T @ axes)
            )
        )


class Layout:
    """Small immutable inventory. Each candidate reserves one whole footprint."""

    def __init__(self, survey, folder, names):
        self.s = survey
        self.boxes = {name: bounds(folder / ("kf01_" + name + ".glb")) for name in names}
        self.accepted = []

    def add(self, plot, *, gap=1.8, quiet=1.6, limit=1.64):
        seat = Seat(plot, self.boxes[plot.name])
        if any(seat.separation(other) < gap for other in self.accepted):
            return "other"
        part, d = seat.field(self.s, margin=STEP + 2.0)
        if d.size == 0 or not np.all(self.s.allowed[part][d < quiet]):
            return "reserve"
        x, y = seat.sample()
        if np.max(x * x + y * y) > 536.0**2 or self.s.sample(x, y, self.s.free).min() < 1.7:
            return "boundary"
        ground = self.s.sample(x, y, self.s.base)
        seat.initial = seat.foot = round(float(np.median(ground)) - 0.022, 4)
        if np.max(np.abs(ground - seat.foot)) > limit:
            return "slope"
        low = np.r_[seat.centre - seat.radius, seat.foot + seat.lo[2]]
        high = np.r_[seat.centre + seat.radius, seat.foot + seat.hi[2]]
        if self.s.flight_margin(low, high) < 58.0:
            return "air"
        self.accepted.append(seat)
        return None


def crest(s, peak, yaw, length, width, rise, phase, hand=1.0):
    """Turn a wind-scoured lee slope around the outside of a workyard."""
    t = radians(yaw)
    dx, dy = s.x - peak[0], s.y - peak[1]
    x = (dx * cos(t) + dy * sin(t)) / length
    y = hand * (dy * cos(t) - dx * sin(t)) / width
    hook = 0.69 * x * x + 0.239 * np.sin(x * 3.79 + phase) + 0.098 * np.sin(x * 8.39 - 0.8 * phase)
    y = y + hook
    toe = np.where(y >= 0.0, 0.936, 1.86)
    windward = np.exp(-np.square(y / toe))
    amp = smooth(1.21 - 1.294 * np.abs(x)) * (0.881 + 0.119 * np.cos(5.926 * x + phase))
    trench = np.exp(-np.square((y + 2.31) / 0.687))
    return rise * amp * (windward - 0.205 * trench)


def shared_grade(accepted):
    """Find a local level for each structure on the common four-metre grid.

    The windward and leeward sides of two close footings can share two
    whole control points. Solve their datum heights together, minimising
    each separate cut and fill plus the squared mismatch in the overlap.
    Widely separated buildings keep the existing natural elevation.
    """
    if not accepted:
        return
    points = np.array([v.centre for v in accepted])
    spans = np.array([v.radius for v in accepted])
    local = np.all(
        np.abs(points[:, None, :] - points[None, :, :]) < spans[:, None, :] + spans[None, :, :] + 12.0, axis=2
    )
    attachment = np.array([max(0.74, min(2.28, np.prod(v.extent) ** 0.5 * 0.289)) for v in accepted])
    matrix = np.diag(attachment)
    for i, j in zip(*np.nonzero(np.triu(local, 1))):
        d = accepted[i].separation(accepted[j])
        k = 12.0 * max(0.0, 1.0 - d / 10.0) ** 2
        matrix[i, i] += k
        matrix[j, j] += k
        matrix[i, j] -= k
        matrix[j, i] -= k
    base = np.array([v.initial for v in accepted])
    levels = np.linalg.solve(matrix, base * attachment)
    for seat, h in zip(accepted, levels):
        seat.foot = round(float(h), 4)


def terrain(s, accepted, banks):
    # Absolute height differences are applied only to complete unblended
    # site cells. Retain the original in all overlapping protection margins.
    shared_grade(accepted)
    uplift = np.zeros_like(s.base)
    for bank in banks:
        uplift += crest(s, *bank)
    drift = np.clip(uplift, -0.65, 2.89)
    target = s.base + drift
    total = np.zeros_like(target)
    weights = np.zeros_like(target)
    fade = np.zeros_like(target)
    for seat in accepted:
        part, d = seat.field(s)
        z = s.base[part]
        u = smooth((11.6 - d) / 8.92)
        # Give priority to the nearest bed where falloffs meet.
        k = u / np.maximum(0.016, 1.0 - u) ** 2
        # Leave a little of the natural slope under each deep toe.
        level = seat.foot + np.clip(0.079 * (z - seat.foot), -0.117, 0.122)
        total[part] += level * k
        weights[part] += k
        np.maximum(fade[part], u, out=fade[part])
    target += (total / np.maximum(weights, 1.0e-10) - target) * fade
    change = target - s.base
    # Broad wind deposits cannot overrun an old yard. On a masonry bed
    # carry its level through the footprint but hold all old cells fixed.
    ramp = np.maximum(s.fade, fade * s.allowed)
    changed = np.where(s.allowed, np.round(s.base + np.clip(change * ramp, -1.63, 2.89), 3), s.base)
    s.adjust = np.where(np.abs(changed - s.base) >= 0.012, changed, s.base)
