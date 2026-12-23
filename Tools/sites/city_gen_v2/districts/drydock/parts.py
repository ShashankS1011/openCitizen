"""Inspection hardware and an interchangeable swept titanium fan blade."""

from __future__ import annotations

from itertools import pairwise
from ...nightlane.metal import cubic as cubic
from ...urban_blocks.fabrication import GRATE as GRATE
from math import cos, pi, radians, sin, sqrt


def skid(m, w, d):
    """Pinned sockets, fork passages and longitudinal abrasion runners."""
    for sign in (-1.0, 1.0):
        x = (w * 0.5 - 0.275) * sign
        m.box(x, 0.0, 0.061, 0.501, d - 0.15, 0.122, m.tire, cut=0.074)
        m.solid(x, 0.0, 0.061, 0.486, d - 0.169, 0.122, cut=0.068)
    m.taper(
        0.0,
        0.0,
        0.0,
        w,
        d,
        0.144,
        [(0.118, 0.047), (0.161, 0.0), (0.257, 0.0), (0.289, 0.039)],
        m.graphite,
        n=1,
    )
    m.solid(0.0, 0.0, 0.203, w - 0.035, d - 0.036, 0.171, cut=0.13)
    for end in (m, m.moved(yaw=180.0)):
        for side in (-1.0, 1.0):
            x = w * 0.173 * side
            p = end.elevation(x, -0.5 * d, 0.205)
            p.box(0.0, 0.0, 0.003, min(0.37, w * 0.187), 0.091, 0.029, m.steel, cut=0.016)
            p.box(0.0, 0.0, 0.019, min(0.31, w * 0.156), 0.066, 0.013, m.tire)
            pin = end.moved((w * 0.5 - 0.145) * side, -d * 0.5 + 0.167, 0.289)
            pin.drum(0.0, 0.0, 0.003, 0.064, 0.064, 0.031, m.tire, 10)
            pin.drum(0.0, 0.0, 0.031, 0.045, 0.045, 0.034, m.steel, 6)


def switchbox(p, signal):
    """Guarded breaker, lit cycle indicator, and four tactile switches."""
    p.plate(0.52, 0.69, 0.083, p.graphite, cut=0.067, n=1)
    p.moved(z=0.078).plate(0.453, 0.608, 0.031, p.steel, cut=0.045, n=1)
    p.box(0.0, 0.076, 0.117, 0.383, 0.352, 0.026, p.tire, cut=0.026)
    p.box(-0.092, 0.084, 0.134, 0.109, 0.237, 0.017, p.orange, cut=0.021)
    p.box(-0.093, 0.123, 0.176, 0.143, 0.059, 0.084, p.graphite, cut=0.013)
    for i in range(5):
        p.box(0.077, 0.178 - 0.045 * i, 0.13, 0.133, 0.023, 0.014, signal if i < 3 else p.slate)
    for i in range(4):
        p.drum((i - 1.5) * 0.091, -0.179, 0.116, 0.034, 0.034, 0.038, p.graphite, 8)
        p.drum((i - 1.5) * 0.091, -0.179, 0.138, 0.024, 0.024, 0.018, p.orange if i == 3 else p.steel, 8)


def blade(m, coat):
    """Same casting on and off the rotor. Local +Z is the radial axis."""
    # Broad nose and thin trailing edge with a full twist between the root
    # and the lip. Trim every point to its actual radius in the casing.
    profile = (
        (0.5, 0.0),
        (0.36, 0.42),
        (0.02, 0.96),
        (-0.29, 1.0),
        (-0.461, 0.54),
        (-0.5, -0.01),
        (-0.418, -0.76),
        (-0.25, -0.97),
        (0.205, -0.39),
    )

    def point(t, u, v):
        radius = 0.565 + 1.488 * t
        chord = 0.346 + 0.465 * t
        depth = 0.058 - 0.025 * t
        angle = radians(58.0 - 36.0 * t)
        a, b = u * chord, v * depth
        x = 0.471 * t * t + a * cos(angle) - b * sin(angle)
        y = -0.128 * t + a * sin(angle) + b * cos(angle) + 0.062 * (1.0 - 4.0 * u * u) * sin(pi * t)
        return x, y, sqrt(radius * radius - x * x) - 0.565

    sections = [[point(i / 9.0, u, v) for u, v in profile] for i in range(10)]
    m.face(sections[0][::-1], m.slate)
    m.face(sections[-1], m.bronze)
    for a, b in pairwise(sections):
        for i in range(len(profile)):
            slot = m.bronze if i == 5 else m.slate if i in (4, 6) else coat
            m.face([a[i - 1], a[i], b[i], b[i - 1]], slot)


def root(m):
    """The detachable clamp and fir-tree foot of a loose blade."""
    m.box(0.0, 0.0, 0.018, 0.308, 0.325, 0.079, m.slate, cut=0.036)
    m.box(0.0, 0.0, -0.049, 0.182, 0.266, 0.119, m.graphite, cut=0.029)
    for i in range(3):
        m.box(0.0, 0.0, -0.038 - 0.036 * i, 0.229, 0.307, 0.02, m.bronze)
