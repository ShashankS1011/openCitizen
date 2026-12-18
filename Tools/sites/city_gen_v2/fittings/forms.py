"""Fabricated street furniture in local metres. No gameplay collision in the trim."""

from __future__ import annotations

import math

from ..waterfront_mesh import oval, rect


def spindle(m, profile, material, n=16, *, solid=False):
    """Turn a series of (height, radius) samples around the local z-axis."""
    sections = [oval(0.0, 0.0, h, r, r, n, math.pi / n) for h, r in profile]
    m.loft(sections, material, solid)


def collar(m, z, r, h, material, *, cut=0.009, n=16):
    b = min(cut, h * 0.34)
    spindle(
        m, [(z - h * 0.5, r - b), (z - h * 0.5 + b, r), (z + h * 0.5 - b, r), (z + h * 0.5, r - b)], material, n=n
    )


def flange(m, z, r, h, mat, n=8, bolts=4):
    """Bevelled foundation with captive heads. Keep the centre clear for its mast."""
    collar(m, z, r, h, mat, n=n, cut=0.022)
    for j in range(bolts):
        q = m.moved(yaw=(j + 0.5) * 360.0 / bolts)
        q.drum(0.805 * r, 0.0, z + 0.5 * h, 0.074 * r, 0.074 * r, 0.023, m.brass, n=6)


def rose(m, x, y, z, root, dish, *, n=6):
    """Clinch pins around a disk in the local XY face."""
    for k in range(n):
        t = math.tau * k / n
        m.drum(x + root * math.cos(t), y + root * math.sin(t), z, dish, dish, 0.012, m.brass, n=6)


def blade(
    m,
    points,
    width,
    depth,
    mat,
    *,
    y=0.0,
    start=0.0,
    end=1.0,
    lift=0.0,
    facets=12,
    edge=None,
    bevel=True,
    solid=False,
):
    """Sweep a chamfered blade round a cubic. Lift is a signed normal offset
    for cutting secondary strips from the same bend as the load-bearing shell.
    """

    def value(sample, t):
        if isinstance(sample, tuple):
            return sample[0] * (1.0 - t) + sample[1] * t
        return sample

    def row(t):
        s = 1.0 - t
        a, b, c, d = points
        x, z = [
            s * s * s * A + 3.0 * s * s * t * B + 3.0 * s * t * t * C + t * t * t * D
            for A, B, C, D in zip(a, b, c, d)
        ]
        vx, vz = [s * s * (B - A) + 2.0 * s * t * (C - B) + t * t * (D - C) for A, B, C, D in zip(a, b, c, d)]
        length = math.hypot(vx, vz)
        nx, nz = vz / length, -vx / length
        h = value(lift, t)
        w, dims = value(width, t), value(depth, t)
        shape = rect(0.0, 0.0, 0.0, w, dims, min(w, dims) * 0.212 if bevel else 0.0)
        return [(x + nx * (u + h), v + value(y, t), z + nz * (u + h)) for u, v, _ in shape]

    last = row(start)
    m.face(last[::-1], mat, solid)
    for i in range(1, facets + 1):
        section = row(start + (end - start) * i / facets)
        for j in range(len(last)):
            face = mat
            if edge is not None and j % 2:
                face = edge
            m.face([last[j - 1], last[j], section[j], section[j - 1]], face, solid)
        last = section
    m.face(last, mat, solid)


def arc(m, r0, r1, h, width, mat, degrees, *, n=18):
    """Open circular inlay in the XY face, angles measured CCW."""

    def sample(t):
        c, s = math.cos(t), math.sin(t)
        return [(r * c, r * s, h + d) for r, d in ((r0, 0.0), (r0, width), (r1, width), (r1, 0.0))]

    a, b = map(math.radians, degrees)
    m.loft([sample(a + (b - a) * i / n) for i in range(n + 1)], mat)


def shoe(m, radii, base, crown):
    """Gasket, ivory fairing and service cap on the lower mast."""
    foot, lower, upper, neck = radii
    flange(m, base, foot, 0.074, m.graphite, n=12, bolts=6)
    spindle(
        m,
        [
            (base + 0.017, lower),
            (base + 0.084, lower),
            (base + 0.119, lower * 0.946),
            (crown - 0.043, upper),
            (crown - 0.009, upper * 0.89),
        ],
        m.slate,
        12,
    )
    collar(m, base + 0.15, lower * 0.954, 0.038, m.brass, n=12)
    collar(m, crown - 0.104, upper * 1.039, 0.033, m.graphite, n=12)
    collar(m, crown - 0.078, upper * 1.025, 0.014, m.brass, n=12)
    collar(m, crown - 0.024, upper * 1.026, 0.069, m.graphite, n=12)
    collar(m, crown + 0.036, neck, 0.064, m.brass, n=12)


def panels(m, z0, z1, r0, r1, w, *, count=4):
    """Convex slip panels and fastener recesses break up the lower cylinder."""
    for i in range(count):
        q = m.moved(yaw=360.0 * i / count)
        q.loft(
            [
                rect(r, 0.0, z, t, w * s, t * 0.23)
                for r, z, s, t in [
                    (r0 - 0.004, z0, 1.0, 0.022),
                    (r0, z0 + 0.025, 1.0, 0.036),
                    (r1, z1 - 0.034, 0.64, 0.031),
                    (r1 - 0.006, z1, 0.55, 0.018),
                ]
            ],
            m.hull,
        )
        head = q.section(r0 + 0.015, 0.0, z0 + 0.055)
        head.drum(0.0, 0.0, 0.0, 0.012, 0.012, 0.011, m.graphite, n=6)
