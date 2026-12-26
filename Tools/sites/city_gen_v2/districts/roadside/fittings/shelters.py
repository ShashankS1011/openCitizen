"""Four cantilevered roofs for the broad pedestrian streets.

The inclined blades collect rain at the mast. Every profile includes its
underside, working joints, lighting and its own simplified playable body.
Front is -Y. Nothing beyond the mounting footprint can descend below 2.65 m.
"""

from __future__ import annotations

from math import pi, sin, cos
import numpy as np

from ....harbour.metal import bend, skin
from ....nightlane.metal import cubic
from ..boulevard import COLUMN, WING
from .hardware import pin, service_patch, shoe, shell


def check(m):
    """Each triangle, including the collision body, must fit a cleared volume."""
    for faces in m.mesh.triangles().values():
        ok = np.zeros(len(faces), bool)
        for bounds in (COLUMN, WING):
            ok |= ((faces >= bounds[:3]) & (faces <= bounds[3:])).all(axis=(1, 2))
        if not ok.all():
            raise ValueError(("Shelter leaves measured space", faces[~ok][0].round(4)))


def _hub(m, f):
    shoe(m, f, 0, wide=True)
    m.taper(
        0,
        0,
        0,
        0.315,
        0.34,
        0.083,
        [(0.049, 0.046), (0.092, 0), (0.195, 0.01), (0.365, 0.055)],
        f.center,
        n=3,
    )
    m.rim(0, 0, 0.113, 0.32, 0.347, 0.014, 0.088, 0.032, f.trim, 3)
    m.box(0, 0, 2.93, 1.19, 0.349, 0.278, f.center, cut=0.117, segments=3)
    m.box(0, 0.002, 2.986, 1.246, 0.318, 0.169, f.shell, cut=0.097, segments=3)
    for x in (-0.555, 0.555):
        p = m.elevation(x, -0.156, 2.95)
        pin(p, f, 0.056)
    m.solid(0, 0, 1.486, 0.27, 0.29, 2.866, cut=0.04)
    m.solid(0, 0, 2.934, 1.157, 0.31, 0.238, cut=0.093)


def _reed(m, f):
    """Splayed ribbon casting. The backs have the same finish as the fronts."""
    m.taper(
        0,
        0,
        0,
        0.175,
        0.187,
        0.069,
        [(0.25, 0.011), (0.478, 0), (1.5, 0.034), (2.53, 0.016), (2.932, 0)],
        f.center,
        n=3,
    )
    for i in (-1, 1):
        path = cubic(
            (0, 0, 0.22),
            (0.113 * i, 0, 0.71),
            (0.16 * i, 0, 2.739),
            (0.47 * i, 0, 2.849),
            18,
        )
        shell(m, f, path, 0.176, 0.081 + np.linspace(0.052, 0, 19))
        # Rain pipes return to the drain beneath the mounting shoe.
        m.cable(np.asarray(path) + [0, 0.102, 0], 0.041, f.trim, 8)
        m.beam((0.08 * i, 0, 1.68), (0.372 * i, 0, 2.86), 0.105, -1, 0.122, True)
    for j in (-1, 1):
        p = m.moved(0, 0, 0, 90 + j * 90)
        p.box(0, -0.062, 1.196, 0.285, 0.107, 0.594, f.shell, cut=0.05, segments=2)
        front = p.elevation(0, -0.108, 1.188)
        front.plate(0.229, 0.523, 0.021, f.trim, 0.048)
        front.moved(z=0.018).plate(0.199, 0.493, 0.019, m.tire, 0.041)
        for k in range(4):
            front.box(
                0,
                0.158 - 0.04 * k,
                0.037,
                0.121 - 0.012 * k,
                0.014,
                0.009,
                f.light if k < 2 else f.center,
                cut=0.004,
            )
        front.drum(0, -0.087, 0.031, 0.071, 0.071, 0.021, f.center, 14)
        front.ring(0, -0.087, 0.046, 0.046, 0.046, 0.007, 0.012, f.light, 14)


def _dock(m, f):
    """Rugged twin-post assembly with shear plates and a repair hatch."""
    m.box(0, 0.043, 1.53, 0.192, 0.149, 2.759, m.graphite, cut=0.037)
    for i in (-1, 1):
        x = i * 0.149
        m.taper(
            x,
            0,
            0,
            0.147,
            0.231,
            0.037,
            [(0.12, 0.027), (0.32, 0), (2.58, 0), (2.78, 0.015), (2.909, 0)],
            f.trim,
        )
        for z, h in ((0.518, 0.606), (1.595, 1.482), (2.595, 0.46)):
            m.box(x, 0.017, z, 0.151, 0.22, h, f.shell, cut=0.034)
            m.box(x, -0.101, z, 0.078, 0.041, h * 0.77, f.center, cut=0.011)
        m.beam((x, 0, 2.36), (0.47 * i, 0, 2.841), 0.096, f.shell, 0.157)
        m.cable(
            cubic(
                (x, 0.098, 1.672),
                (x, 0.096, 2.65),
                (0.482 * i, 0.104, 2.43),
                (0.481 * i, 0.105, 2.912),
            ),
            0.036,
            m.black,
        )
    m.box(0, 0, 1.137, 0.513, 0.383, 0.802, f.center, cut=0.063)
    m.box(0, -0.093, 1.147, 0.46, 0.235, 0.684, m.weathered, cut=0.041)
    m.box(0.007, -0.216, 1.289, 0.379, 0.039, 0.261, m.darkport, cut=0.017)
    for i in range(6):
        m.box(
            0.139 - 0.053 * i,
            -0.236,
            1.29,
            0.032,
            0.013,
            0.167,
            f.light if i < 2 else f.trim,
        )
    service_patch(m.elevation(0, -0.204, 0.972), f, 0.41)
    m.solid(0, 0, 1.135, 0.491, 0.357, 0.771, cut=0.047)


def _fan(m, f, night=False):
    """Folded overlapping petals. A rising centre gives way to a split keel at night."""
    n = 6 if night else 7

    def blade(u, t):
        # u runs from -1 to 1 across the width. t=0 at the rolled bearing.
        wing = abs(u)
        x = u * (0.509 + (0.971 if night else 0.936) * sin(0.5 * pi * t))
        y = 0.077 - t * (1.994 - (0.47 * (1 - wing) if night else 0.337 * wing**2))
        lift = 0.32 + 0.789 * wing if night else 0.856 - 0.606 * wing**1.56
        z = 3.031 + 0.087 * wing * t + lift * t - 0.11 * sin(pi * t)
        return np.array([x, y, z])

    for i in range(n):
        a, b = i * 2 / n - 1, (i + 1) * 2 / n - 1
        grid = [
            [blade(u, t) for u in np.linspace(a, b, 4)] for t in np.linspace(1, 0, 8)
        ]
        material = f.shell if i % 3 != 1 else (f.insert if night else m.enamel)
        skin(m, grid, 0.072, material)
        # Blunt the profile for collision. Retain the pitch of each section.
        skin(m, [[blade(u, t) for u in (a, b)] for t in (1, 0.5, 0)], 0.109, -1, True)
        rib = [blade(u, 1) for u in np.linspace(a, b, 5)]
        bend(m, np.array(rib) - [0, 0, 0.039], 0.047, 0.088, f.trim, along=(0, 1, 0))
        m.cable(np.array(rib) - [0, 0.027, 0.043], 0.016, f.light, 6)
        center = [blade((a + b) * 0.5, t) for t in np.linspace(0, 1, 7)]
        if i % 2 or night:
            bend(m, np.array(center) - [0, 0, 0.088], 0.079, 0.059, f.center)
            bend(m, np.array(center[1:]) - [0, 0, 0.12], 0.038, 0.012, f.light)
    for a in np.linspace(-1, 1, n + 1):
        path = np.asarray([blade(a, t) for t in np.linspace(0, 1, 8)])
        bend(m, path - [0, 0, 0.051], 0.068, 0.131, f.trim, cut=0.013)
        m.cable(path + [0, 0, 0.017], 0.019, f.light if night else f.center, 6)
    if night:
        for j in (-1, 1):
            x, y, z = blade(j, 0.74)
            p = m.moved(x, y, z)
            p.drum(0, 0, -0.22, 0.024, 0.024, 0.456, f.trim, 10)
            p.lathe(
                [(-0.778, 0.019), (-0.684, 0.072), (-0.429, 0.039), (-0.369, 0.018)],
                f.light,
                12,
            )
            p.ring(0, 0, -0.462, 0.069, 0.069, 0.034, 0.075, f.shell, 12)
            p.drum(0, 0, -0.368, 0.093, 0.093, 0.824, -1, 8, True)


def _crate(m, f):
    """Three hinged leaves with a thin rain trough behind the lifting arm."""
    m.box(0, 0.011, 3.145, 2.746, 0.344, 0.248, f.trim, cut=0.105)
    m.box(0, 0.013, 3.178, 2.798, 0.231, 0.177, f.center, cut=0.052)
    m.solid(0, 0.018, 3.136, 2.682, 0.318, 0.224, cut=0.073)
    for side in (-1, 1):
        x = side * 0.455
        m.beam((x, 0, 2.81), (x * 2.74, -0.042, 3.141), 0.143, f.shell, 0.18)
        path = cubic(
            (x, 0, 2.842),
            (x, -0.479, 2.714),
            (x, -1.194, 3.332),
            (x, -1.705, 3.385),
            10,
        )
        shell(m, f, path, 0.149, 0.128, along=(1, 0, 0))
        m.beam((x, 0, 2.88), (x, -1.651, 3.389), 0.136, -1, 0.184, True)
        for y, z in ((-0.982, 3.061), (-0.39, 2.873)):
            p = m.section(x + 0.071, y, z)
            pin(p, f, 0.068)
    for i in range(-1, 2):
        d = 1.895 - 0.226 * abs(i)
        p = m.moved(i * 0.947, 0.044, 3.158).pitched(-11.5)
        p.box(0, -d * 0.5, 0, 0.926, d, 0.119, m.graphite, cut=0.134, segments=2)
        p.solid(0, -d * 0.5, 0, 0.922, d, 0.139, cut=0.121)
        p.rim(0, -d * 0.5, 0.018, 0.938, d + 0.009, 0.05, 0.135, 0.075, f.shell)
        for n in range(5):
            y = -0.245 - (d - 0.491) * n / 4
            p.box(0, y, 0.07, 0.759, 0.213, 0.055, f.center, cut=0.043)
            p.box(0, y - 0.075, 0.098, 0.606, 0.034, 0.019, f.trim, cut=0.011)
            if n % 2 == 0:
                p.box(0, y, -0.066, 0.607, 0.062, 0.024, f.shell, cut=0.022)
        for side in (-1, 1):
            x = 0.355 * side
            p.box(x, -d * 0.5, -0.066, 0.106, d - 0.196, 0.029, f.trim, cut=0.041)
            p.box(x, -d * 0.5, -0.086, 0.071, d - 0.302, 0.017, f.light, cut=0.031)
        p.box(0, -d + 0.009, 0.027, 0.671, 0.075, 0.149, f.shell, cut=0.024)
        for n in range(5):
            p.box(
                0.116 * (n - 2),
                -d - 0.027,
                0.024,
                0.068,
                0.012,
                0.078,
                f.light if i == 0 else m.tire,
            )
        p.box(0, -0.085, 0.064, 0.821, 0.136, 0.161, f.shell, cut=0.047)


def _bough(m, f):
    """Layered green scales fixed to a bowed spine with a copper gutter."""
    path = cubic(
        (0, 0.095, 3), (0, -0.558, 3.006), (0, -1.134, 3.868), (0, -1.934, 3.655), 15
    )
    shell(m, f, path, 0.217, 0.157, along=(1.0, 0.0, 0.0))
    m.beam((0, 0.05, 2.96), (0, -1.88, 3.659), 0.193, -1, 0.185, True)
    for i in range(4):
        x, y, z = path[i * 4 + 1]
        y = max(-1.53, min(y,-.093))
        length = (0.91, 1.331, 1.433, 1.074)[i]
        for side in (-1, 1):
            # Each opposing pair meets over the spine and sweeps up to its tip.
            def wing(t, a):
                scale = 0.301 - 0.18 * t**4
                return np.array(
                    [
                        side * (0.04 + length * t),
                        y - 0.157 * t + 0.026 * a * t + a * scale,
                        z
                        + 0.061
                        + 0.157 * sin(pi * t)
                        + 0.35 * t**3
                        - 0.045 * a * a
                        - 0.072 * a,
                    ]
                )

            seq = np.linspace(0, 1, 9)
            if side < 0:
                seq = seq[::-1]
            grid = [[wing(t, a) for t in seq] for a in np.linspace(-1, 1, 4)]
            skin(m, grid, 0.067, m.sage if i % 2 else f.shell)
            skin(m, [[wing(t, a) for t in seq[::4]] for a in (-1, 1)], 0.123, -1, True)
            for a in (-1, 1):
                points = [wing(t, a) for t in seq]
                bend(
                    m,
                    np.array(points) - [0, 0, 0.036],
                    0.047,
                    0.093,
                    f.trim,
                    along=(0, 1, 0),
                )
            points = [wing(t, 0) for t in seq]
            bend(
                m,
                np.array(points) - [0, 0, 0.085],
                0.081,
                0.069,
                f.insert,
                along=(0, 1, 0),
            )
            m.cable(np.array(points) - [0, 0, 0.121], 0.021, f.light, 6)
            rib = np.array([wing(1, a) for a in np.linspace(-1, 1, 6)])
            bend(m, rib - [0, 0, 0.031], 0.038, 0.078, f.trim)
    for q in (-1, 1):
        m.cable(np.array(path) + [q * 0.068, 0, -0.066], 0.047, f.trim, 8)


def shelter(m, f):
    _hub(m, f)
    if f.kind == "wharf":
        _dock(m, f)
        _crate(m, f)
    else:
        _reed(m, f)
        if f.kind == "garden":
            _bough(m, f)
        else:
            _fan(m, f, night=f.kind == "dusk")
    check(m)
