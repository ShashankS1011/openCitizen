"""Ganged supports for the two and three-deck sweep behind the Capitol.

A single truss over the occupied lower line would leave a 638 m open span.
Instead transfer the upper rail to the existing E1 pier heads at intervals
of 24 to 78 m. The head moves from a raked corbel to an open arch as the
two curves land over one another. No new supports on the streets below.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from ....world.orbital_decks.parts import Part
from . import survey
from .fabrication import plate

ORIGIN = (0.0, 450.0, 0.0)
MOUNTS = (883, 905, 925, 935, 955, 965, 8, 25, 35, 47, 69)
HUB = (965, 8)


@dataclass
class Joint:
    lower: str
    pier: int
    base: np.ndarray
    upper: str
    run: float
    offset: float
    lift: float

    @property
    def frame(self):
        return (
            self.base[0] - ORIGIN[0],
            self.base[1] - ORIGIN[1],
            self.base[2] - ORIGIN[2],
            math.degrees(math.atan2(self.base[6], self.base[5])),
        )


def above(sample, over):
    # Intersect the upper line with the transverse plane of the lower.
    # At a return this plane may cut the same route twice. Choose the
    # nearest crossing, then retain only a short, positive load path.
    p = over.samples
    f = sample[5:7]
    d = (p[:, :2] - sample[:2]) @ f
    candidates = []
    for i in np.flatnonzero(d[1:] * d[:-1] <= 0.0):
        if abs(d[i] - d[i + 1]) < 1.0e-6:
            continue
        t = d[i] / (d[i] - d[i + 1])
        x = p[i] * (1.0 - t) + p[i + 1] * t
        x[5:7] /= np.linalg.norm(x[5:7])
        dist = np.dot(x[:2] - sample[:2], (-f[1], f[0]))
        if abs(dist) < 11.1:
            candidates.append((dist, x, over.run[i] * (1.0 - t) + over.run[i + 1] * t))
    if len(candidates) != 1:
        raise ValueError("The stacked corridor changed")
    offset, x, run = candidates[0]
    lift = x[2] - sample[2]
    if not (8.10 < lift < 9.26 and abs(np.dot(f, x[5:7])) > 0.959):
        raise ValueError((lift, offset, run, x))
    return offset, lift, x, run


def joints():
    lines, _ = survey.collect()
    a, b, c = lines[:3]
    for i in MOUNTS:
        if a.samples[i, 7] != 1.0 or a.samples[i, 4]:
            raise ValueError("Civic arch without a bearing")
        mount = a.samples[i]
        offset, lift, adjust, run = above(mount, b)
        yield Joint(a.name, i, mount, b.name, run, offset, lift)
        if i in HUB:
            offset, lift, _, run = above(adjust, c)
            yield Joint(b.name, i, adjust, c.name, run, offset, lift)


def bowed(m, reach, h, side):
    """Layers of enamel and bronze follow one continuous mitred backbone.
    The elbow turns inward above the lower trains' running envelope.
    """
    foot = 6.041
    if reach < 5.62:
        arc = (
            (foot, -0.304, 0.511),
            (6.087, 0.836, 0.403),
            (6.19, 2.843, 0.34),
            (6.151, 3.771, 0.333),
            (6.027, 4.238, 0.347),
            (5.784, 4.594, 0.378),
            (5.514, 4.83, 0.38),
        )
        path = [*arc, (5.514 * 0.48 + reach * 0.52, 4.83 * 0.347 + (h - 0.064) * 0.653, 0.362), (reach, h, 0.438)]
    else:
        path = []
        for v in (0.0, 0.146, 0.338, 0.627, 0.813, 1.0):
            eased = v * (1.314 - v * 0.314)
            path.append(
                (foot + (reach - foot) * eased, -0.331 + (h + 0.331) * v, 0.337 + 0.175 * (2.0 * v - 1.0) ** 2)
            )
    yz = np.array(path)
    # Offset cross-sections in the local normal of the bend. Their X
    # separation stays constant at the pivot for a true bearing seat.
    steps = np.gradient(yz[:, :2], axis=0)
    steps /= np.linalg.norm(steps, axis=1, keepdims=True)
    normal = np.stack((steps[:, 1], -steps[:, 0]), axis=1)

    def course(x0, x1, frac, offset, material):
        loops = []
        trim = 0.041 if material == m.bronze else 0.017 if material == m.hull else 0.0
        adjusted = yz.copy()
        adjusted[0, :2] += trim * steps[0]
        adjusted[-1, :2] -= trim * steps[-1]
        for station, nv in zip(adjusted, normal, strict=True):

            def p(x, sign):
                a, b = station[:2] + nv * station[2] * (offset + sign * frac)
                return x, a, b

            loops.append((p(x0, -1.0), p(x1, -1.0), p(x1, 1.0), p(x0, 1.0)))
        m.loft(loops, material)

    course(-0.559, 0.559, 1.0, 0.0, m.graphite)
    for i in (-1.0, 1.0):
        course(i * 0.589 - 0.092, i * 0.589 + 0.092, 0.792, 0.0, m.hull)
        course(i * 0.677 - 0.024, i * 0.677 + 0.024, 0.107, -0.274 * side, m.bronze)


def branch(m, offset, lift, opposed):
    # The foot seats under the guideway just outside the parapet. It ties
    # back to the lower girder plug. A short cantilever meets the wing.
    p = m.section()
    plate(
        p,
        [(3.935, -1.44), (5.381, -0.49), (6.596, -0.328), (6.217, -1.167), (4.738, -1.741)],
        -0.812,
        0.812,
        m.slate,
    )
    m.box(0.0, 5.993, -0.243, 1.808, 1.359, 0.723, m.slate, cut=0.147)
    m.box(0.0, 6.124, 0.161, 1.644, 1.198, 0.158, m.bronze, cut=0.124)
    m.box(0.0, 6.517, -0.268, 1.326, 0.352, 0.393, m.graphite, cut=0.097)
    m.box(0.0, 6.697, -0.293, 0.646, 0.049, 0.071, m.lit)
    # Twin portals where the two decks align. A cantilever upstream
    # uses a light secondary strut rather than a post on the roadway.
    rake = offset > 6.9
    reach = offset + (1.36 if opposed else 1.09 if rake else 0.0)
    h = lift - 2.355
    bowed(m, reach, h, 1.0 if reach < 6.041 else -1.0)
    if rake:
        m.beam((0.0, 6.093, 0.014), (0.0, offset - 1.46, h - 0.102), 0.872, m.graphite, depth=0.475)
        for x in (-0.412, 0.412):
            m.beam((x, 6.093, 0.077), (x, offset - 1.46, h - 0.096), 0.127, m.steel, depth=0.281)


def cradle(m, joint):
    s, height = joint.offset, joint.lift
    paired = abs(s) < 3.25
    if s >= 0.0 or paired:
        branch(m, s, height, paired)
    if s < 0.0 or paired:
        branch(m.moved(yaw=180.0, side=-1.0), -s, height, paired)
    m.box(0.0, s, height - 2.260, 2.208, 4.489, 0.703, m.graphite, cut=0.204)
    m.box(0.0, s, height - 2.482, 2.282, 4.55, 0.113, m.bronze, cut=0.173)
    m.box(0.0, s, height - 2.631, 1.8, 2.693, 0.223, m.slate, cut=0.172)


def form():
    part = Part()
    for joint in joints():
        cradle(part.moved(*joint.frame), joint)
    return part
