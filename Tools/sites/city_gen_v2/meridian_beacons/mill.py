"""The old works collection. Two stationary, sectional teaching pieces.

The rising gear set uses a common pitch across all three wheels. The east
bay exposes the helical impellers of a waterfront circulation pump through
a split casing with a service flange on each open edge.
"""

from __future__ import annotations

from math import cos, pi, sin, tan

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_conservatory.casting import edge
from .atelier import hoop, ringwall


def casting(p, r):
    """Chipped-corner machine foundation, centred on the display axis."""
    base = edge(2 * r, 2 * r, 0.711)
    if p.collision:
        p.polygon(base, 0.014, 0.387, "steel")
        return
    profile = [
        (0.014, 0.93),
        (0.077, 1.0),
        (0.163, 1.0),
        (0.178, 0.967),
        (0.219, 0.967),
        (0.251, 0.93),
        (0.289, 0.941),
        (0.353, 0.922),
        (0.386, 0.903),
    ]
    p.loft(
        [point(*(base * s).T, h) for h, s in profile],
        ["cobalt", "steel", "bronze", "warm", "orange", "shadow", "bronze", "steel"],
        smooth=False,
    )
    for i in range(4):
        q = p.place(yaw=i * 90.0)
        for j in range(7):
            q.block(((j - 3) * 0.189, -r, 0.119), (0.096, 0.067, 0.091), "shadow")
        for sign in (-1.0, 1.0):
            a = q.place((0.871 * sign, -0.675, 0.393))
            a.block((0.0, 0.0, 0.0), (0.291, 0.329, 0.073), "cobalt")
            a.disc((0.0, 0.0, 0.029), 0.111, 0.071, "bronze", 8, b=0.012)
            a.disc((0.0, 0.0, 0.068), 0.068, 0.063, "brass", 6, b=0.009)


def gear(p, count, module, depth, rim):
    """Involute flanks with closed cut faces and a polished edge return."""
    pitch = 0.5 * module * count
    pressure = pi / 9
    root = pitch - 1.164 * module
    outer = pitch + 0.92 * module
    base = cos(pressure) * pitch
    if p.collision:
        ringwall(
            p, (0.0, 0.0, 0.0), [(rim, -depth), (outer, -depth), (outer, depth), (rim, depth)], "bronze", n=count
        )
        return
    r = np.linspace(max(root + 0.03 * module, base), outer, 5)
    u = np.arccos(base / r)
    sweep = 0.5 * pi / count + tan(pressure) - pressure - (np.tan(u) - u)
    # A fillet at each root separates adjacent flanks. Both loops have
    # the same parameterization, so each radial return remains watertight.
    delta = np.r_[-sweep[0] - 0.303 / count, -sweep, sweep[::-1], sweep[0] + 0.303 / count]
    radii = np.tile(np.r_[root, r, r[::-1], root], count)
    theta = (2 * pi * np.arange(count)[:, None] / count + delta).ravel()
    fillet = 0.008 if count > 20 else 0.004
    q = [
        point(np.cos(theta) * rad, np.sin(theta) * rad, h)
        for rad, h in (
            (rim, -depth),
            (radii * 0.994, -depth),
            (radii, -depth + fillet),
            (radii, depth - fillet),
            (radii * 0.994, depth),
            (rim, depth),
        )
    ]
    p.loft(
        [*q, q[0]],
        ["bronze", "steel", "brass", "steel", "bronze", "cobalt"],
        bottom=False,
        top=False,
        smooth=False,
    )


def spokes(p, outer, inner, qty, sweep):
    for i in range(qty):
        q = p.place(yaw=i * 360.0 / qty)
        t = np.linspace(0.0, 1.0, 7)[:, None]
        u = np.linspace(-1.0, 1.0, 4)[None, :]
        r = inner + (outer - inner) * t
        az = sweep * t + u * (0.183 - 0.099 * t)
        h = 0.052 + 0.067 * np.sin(t * pi) + 0.026 * u
        surface = point(r * np.cos(az), r * np.sin(az), h)
        q.ribbon(surface, surface - [0.0, 0.0, 0.154], "steel", "bronze", "cobalt", flip=True)
        if not p.collision:
            q.tube(0.5 * (surface[:, 1] + surface[:, 2]), 0.025, "orange", 7)


def caps(p, size):
    a = p.place(axes=np.eye(3) * size)
    a.disc((0.0, 0.0, 0.0), 0.364, 0.674, "cobalt", 20, b=0.0 if p.collision else 0.054)
    if p.collision:
        return
    ringwall(
        a,
        (0.0, 0.0, 0.265),
        [(0.181, -0.064), (0.392, -0.043), (0.414, 0.019), (0.371, 0.093), (0.192, 0.093)],
        ["steel", "bronze", "brass", "steel", "cobalt"],
        20,
    )
    a.disc((0.0, 0.0, 0.349), 0.209, 0.136, "shadow", 12, b=0.027)
    a.disc((0.0, 0.0, 0.437), 0.114, 0.073, "brass", 6, b=0.011)
    for i in range(10):
        a.place(yaw=36.0 * i).disc((0.284, 0.0, 0.363), 0.043, 0.057, "bronze", n=6)
    hoop(a, (0.0, 0.0, 0.413), 0.169, 0.169, 0.018, "warm", n=20, lathe=6)


def instrument(p):
    """A reduction train on a cast-back frame. Primary centre above eye."""
    casting(p, 1.493)
    radial = p.place((0.0, 0.138, 2.304), yaw=16.0, roll=78.0)
    n, m = 44, 12
    module = 0.054
    distance = 0.5 * module * (n + m)
    gear(radial, n, module, 0.141, 0.953)
    spokes(radial, 0.977, 0.265, 10, 0.461)
    caps(radial, 1.0)
    for i in (-1.0, 1.0):
        j = round(i * n * 0.128)
        a = -pi * 0.5 + 2 * pi * j / n
        x, y = distance * cos(a), distance * sin(a)
        # Place a tooth of the driving wheel in the driven root space.
        r = radial.place((x, y, 0.0), yaw=a * 180.0 / pi + 180.0 + 180.0 / m)
        gear(r, m, module, 0.131, 0.179)
        r.disc((0.0, 0.0, 0.0), 0.203, 0.423, "steel", 12, b=0.0 if p.collision else 0.026)
        caps(r.place((0.0, 0.0, 0.169)), 0.409)
        q = p.place(mirror=i < 0)
        # Exact support positions follow the inclined axis, not an
        # upright surrogate behind the gallery.
        for local, delta in (((0.0, 0.0, -0.237), 0.819), ((x, y, -0.179), 0.926)):
            top = np.linalg.solve(q.basis, radial.at(local) - q.origin)
            foot = np.array([delta, 0.587, 0.317])
            q.brace(foot, top, 0.247, 0.356, "bronze", bevel=0.0 if p.collision else 0.033)
            if not p.collision:
                q.brace(foot + [0.094, 0.083, 0.0], top + [0.081, 0.017, 0.0], 0.198, 0.117, "brass", bevel=0.0)
        q.tile((0.837, 0.596, 0.547), (0.499, 0.84, 0.376), "cobalt", 0.066, 0.0 if p.collision else 0.029, 1)
        front = np.array([0.823, -0.823, 0.478])
        socket = np.linalg.solve(q.basis, r.at([0.0, 0.0, 0.222]) - q.origin)
        q.brace(front, socket, 0.118, 0.115, "steel", bevel=0.0)
        if not p.collision:
            q.brace(front, 0.47 * front + 0.53 * socket, 0.188, 0.197, "bronze", bevel=0.018)
            q.rod(0.24 * front + 0.76 * socket, socket, 0.089, "cobalt", n=9)
            q.tube(
                path(
                    (0.827, -0.793, 0.542),
                    (0.957, -1.152, 0.592),
                    (1.214, -0.881, 0.729),
                    (1.179, -0.497, 0.901),
                    socket + [0.012, 0.0, 0.047],
                ),
                0.031,
                "blue",
                7,
            )
            q.block((0.867, 0.194, 0.575), (0.316, 0.096, 0.133), "brass")
        if not p.collision:
            for h in (-0.141, 0.141):
                hoop(r, (0.0, 0.0, h), 0.209, 0.209, 0.024, "steel", n=20, lathe=6)
    if p.collision:
        return
    p.tile((0.0, -0.642, 0.427), (0.934, 0.703, 0.107), "cobalt", 0.091, 0.016, 2)
    p.disc((0.0, -0.642, 0.485), 0.274, 0.063, "bronze", n=14)
    for i in range(8):
        p.place((0.0, -0.642, 0.532), yaw=45.0 * i).block((0.173, 0.0, 0.0), (0.201, 0.051, 0.053), "steel")
    p.disc((0.0, -0.642, 0.556), 0.096, 0.103, "brass", 8)
    for h in (-0.141, 0.141):
        hoop(radial, (0.0, 0.0, h), 0.998, 0.998, 0.029, "steel", n=48)
        hoop(radial, (0.0, 0.0, h), 1.053, 1.053, 0.016, "warm", n=48)
    for j in range(20):
        q = radial.place(yaw=j * 18.0)
        q.disc((1.089, 0.0, 0.158), 0.044, 0.073, "cobalt", n=8)
        q.disc((1.089, 0.0, 0.191), 0.026, 0.031, "steel", n=6)
    # The outer safety casing is deliberately cut away at the lower
    # rollers. Two short coil banks sit behind the remaining shroud.
    for mirror in (True, False):
        q = radial.place(mirror=mirror)
        a = np.linspace(-0.349, 1.297, 21)
        arc = point(1.323 * np.cos(a), 1.323 * np.sin(a), 0.0)
        q.tube(arc + [0.0, 0.0, 0.175], 0.044, "orange", 8)
        q.tube(arc + [0.0, 0.0, -0.141], 0.071, "steel", 8)
        for j in range(8):
            u = a[1] + j * 0.201
            b = q.place(yaw=u * 180 / pi)
            b.tile((1.347, 0.0, 0.0), (0.155, 0.161, 0.434), "cobalt", 0.033, 0.011, 1)
            b.block((1.397, 0.0, 0.0), (0.128, 0.092, 0.429), "brass")
            if j in (0, 3, 6):
                b.brace((1.33, 0.0, -0.153), (0.053, 0.0, -0.291), 0.091, 0.103, "shadow", bevel=0.0)
                b.block((1.339, 0.0, 0.217), (0.087, 0.117, 0.057), "warm")
        for j in (-1, 1):
            cable = path(
                (0.793, -1.121, -0.281),
                (0.837, -1.367, -0.428),
                (1.46, -1.458, -0.291),
                (1.37, -0.577, -0.212),
                (1.314, -0.312, -0.103),
            )
            q.tube(cable + [0.0, 0.0, j * 0.069], 0.053, "blue" if j > 0 else "brass", 7)


def rotor(p, r, h, phase, count, hand):
    """An untwisted root, increasing lead and a rolled, thin outer rim."""
    a = p.place((0.0, 0.0, h), yaw=phase)
    a.pot(
        (0.0, 0.0, 0.0),
        [(-0.164, 0.289), (-0.119, 0.369), (0.147, 0.397), (0.195, 0.301)],
        "brass" if p.collision else ["cobalt", "brass", "steel"],
        18,
    )
    if p.collision:
        a.disc((0.0, 0.0, 0.0), r, 0.359, "steel", n=16, b=0.0)
        return
    for i in range(count):
        q = a.place(yaw=360.0 * i / count)
        v = np.linspace(0.0, 1.0, 10)[:, None]
        u = np.linspace(-1.0, 1.0, 5)[None, :]
        radius = 0.316 + (r - 0.316) * v - 0.087 * v * u**4
        theta = hand * (0.477 * v**1.36 - 0.072 * v) + u * (0.249 + 0.087 * v)
        height = hand * u * (0.118 + 0.127 * v) + (0.069 - 0.084 * u * u) * np.sin(pi * v)
        surface = point(np.cos(theta) * radius, np.sin(theta) * radius, height)
        q.ribbon(
            surface, surface - [0.0, 0.0, 0.054], "steel" if hand > 0 else "bronze", "cobalt", "brass", flip=True
        )
        q.tube(surface[:, 0], 0.022, "orange" if hand > 0 else "hull", n=6)
    for j in (-1.0, 1.0):
        hoop(a, (0.0, 0.0, 0.115 * j), 0.373, 0.373, 0.027, "cobalt", n=22)


def pump(p):
    """A dismantled tide pump. The removed half faces the street."""
    casting(p, 1.458)
    p.pot(
        (0.0, 0.0, 0.0),
        [(0.363, 0.891), (0.474, 0.871), (0.672, 0.603), (0.822, 0.477), (3.13, 0.224), (3.386, 0.141)],
        "steel" if p.collision else ["shadow", "orange", "bronze", "cobalt", "steel"],
        n=24,
    )
    for j, (h, r) in enumerate(((1.072, 1.08), (1.921, 1.172), (2.749, 1.053))):
        rotor(p, r, h, j * 23.0, 9 if j != 1 else 8, 1 if j % 2 == 0 else -1)

    # The return scroll is a closed sector. Its radial tangent turns
    # outward with each service lip and each pair of split flanges.
    theta = np.linspace(-0.079, pi + 0.079, 18 if p.collision else 39)
    r = np.array([1.068, 1.286, 1.234, 1.217, 1.234, 1.166, 1.068])
    z = np.array([0.354, 0.743, 1.213, 2.458, 2.888, 3.209, 3.609])

    def wall(delta):
        return point((r[:, None] + delta) * np.cos(theta), (r[:, None] + delta) * np.sin(theta), z[:, None])

    p.ribbon(wall(0.126), wall(0.0), "hull", "shadow", "brass")
    for end in (0, -1):
        rail = 0.5 * (wall(0.126) + wall(0.0))[:, end]
        p.tube(rail, 0.152, "orange", 9)
        if not p.collision:
            for pos in rail:
                c = p.place(pos, roll=90.0)
                c.disc((0.0, 0.0, 0.136), 0.092, 0.084, "cobalt", n=8)
                c.disc((0.0, 0.0, 0.179), 0.059, 0.056, "steel", n=6)
    p.pot(
        (0.0, 0.0, 3.511),
        [(-0.279, 0.379), (-0.218, 0.58), (0.016, 0.803), (0.149, 0.748), (0.187, 0.589)],
        "cobalt" if p.collision else ["steel", "brass", "orange", "cobalt"],
        22,
    )
    p.brace((-1.129, 0.0, 3.577), (1.126, 0.0, 3.577), 0.356, 0.262, "hull", bevel=0.0)
    if p.collision:
        return
    for h in (1.467, 2.312, 3.133):
        p.pot(
            (0.0, 0.0, h),
            [(-0.144, 0.303), (-0.096, 0.414), (-0.024, 0.413), (0.028, 0.391), (0.096, 0.408), (0.163, 0.294)],
            ["cobalt", "steel", "warm", "brass", "cobalt"],
            18,
        )
    for sign in (-1.0, 1.0):
        q = p.place(mirror=sign < 0.0)
        rail = path(
            (0.714, -0.894, 0.398), (1.218, -0.714, 0.459), (1.209, -0.606, 1.172), (1.233, -0.123, 1.31), n=10
        )
        q.tube(rail, 0.071, "blue", 8)
        q.tube(rail + [0.042, 0.0, -0.119], 0.045, "brass", 7)
        q.brace((1.25, -0.184, 1.225), (1.261, -0.38, 1.194), 0.27, 0.192, "cobalt", bevel=0.014)
        for gauge in (1.415, 2.36, 3.103):
            a = q.place((1.233, 0.0, gauge - 0.194), roll=90.0)
            a.block((0.0, 0.0, 0.107), (0.327, 0.233, 0.214), "bronze")
            a.block((0.0, 0.0, 0.201), (0.157, 0.083, 0.049), "warm")
        # Lightly rolled baffle tied to the deck, forward of the scroll.
        q.brace((0.83, -0.795, 0.421), (1.246, -0.087, 0.772), 0.128, 0.153, "steel", bevel=0.019)
    for h in (0.707, 1.456, 2.291, 3.164):
        radial = np.interp(h, z, r)
        for d, t in ((-0.009, 0.051), (0.183, 0.108)):
            run = point((radial + d) * np.cos(theta), (radial + d) * np.sin(theta), h)
            p.tube(run, t, "warm" if d < 0 else "bronze", 8)
    for i in range(10):
        a = p.place((0.0, 0.0, 3.674), yaw=36.0 * i)
        a.block((0.437, 0.0, 0.043), (0.317, 0.163, 0.078), "steel")
    p.disc((0.0, 0.0, 3.696), 0.229, 0.156, "brass", 16, b=0.031)
    p.disc((0.0, 0.0, 3.787), 0.129, 0.054, "hull", 14, b=0.016)
    for sign in (-1, 1):
        q = p.place(mirror=sign < 0)
        p0 = (0.978, 0.879, 0.471)
        q.tube(
            path(p0, (1.312, 1.149, 0.789), (1.386, 0.994, 2.76), (1.032, 0.743, 3.123), n=14), 0.115, "blue", 8
        )
        q.brace((1.067, 0.413, 0.461), (1.291, 0.242, 0.917), 0.233, 0.228, "bronze", bevel=0.029)


def exhibit(p, col, side):
    if side < 0:
        instrument(p)
    else:
        pump(p.place(yaw=-16.0))
