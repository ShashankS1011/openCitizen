"""Two working collections in the cloud orchard.

Both beds catch condensate under the roof. The fruit tree is trained
beneath a split support ring. The neighbouring collection shows broad
pitchers in different stages of opening, viewed from an open gallery.
"""

from __future__ import annotations

from math import cos, pi, sin

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_conservatory.casting import UP
from ..meridian_conservatory.nursery import heading
from .atelier import hoop, ringwall
from .graft import Graft


def pot(p, z):
    """A drained soil bowl on stepped ceramic feet."""
    profile = [
        (0.016, 1.42),
        (0.115, 1.496),
        (0.186, 1.496),
        (0.214, 1.448),
        (z - 0.239, 1.318),
        (z - 0.162, 1.421),
        (z - 0.062, 1.536),
        (z, 1.437),
    ]
    if p.collision:
        p.pot((0.0, 0.0, 0.0), profile, "pale", 18)
    else:
        p.pot((0.0, 0.0, 0.0), profile, ["blue", "pale", "brass", "timber", "bronze", "pale", "blue"], 36)
        hoop(p, (0.0, 0.0, 0.189), 1.472, 1.472, 0.029, "white", n=42)
        for i in range(18):
            a = p.place(yaw=i * 20.0)
            a.brace(
                (1.431, 0.0, 0.173),
                (1.394, 0.0, z - 0.116),
                0.127,
                0.099,
                "brass" if i % 3 else "blue",
                bevel=0.017,
            )
    p.disc((0.0, 0.0, z), 1.343, 0.065, "shadow", 20 if p.collision else 36, b=0.0)
    if not p.collision:
        # Salt-tolerant capillary aggregate between the rosettes.
        for i in range(73):
            radius = 1.269 * np.sqrt((i + 0.37) / 73.0)
            source = heading(i * 2.399963) * radius + UP * z
            size = 0.067 + 0.032 * sin(3.687 * i + 0.64)
            a = p.place(source, yaw=13.8 * i)
            a.pot(
                (0.0, 0.0, 0.0),
                [
                    (0.013, size, size * 0.67),
                    (0.043, 1.07 * size, 0.743 * size),
                    (0.058 + 0.023 * cos(3.16 * i), 0.512 * size, 0.312 * size),
                ],
                ("slate", "shadow", "pale", "timber", "slate")[i % 5],
                n=6,
                smooth=False,
            )
        for j in range(3):
            b = p.place(yaw=120 * j + 11.0)
            b.disc((1.29, 0.0, z + 0.041), 0.084, 0.128, "blue", 12)
            b.disc((1.29, 0.0, z + 0.113), 0.044, 0.052, "steel", 10)


def espalier(p, z):
    rail = path(
        (-1.199, 0.411, z - 0.233),
        (-1.674, 0.486, 2.23),
        (-1.476, 0.722, 3.82),
        (-1.112, 0.341, 4.283),
        (0.0, 0.133, 4.327),
        n=18,
    )
    for mirror in (False, True):
        a = p.place(mirror=mirror)
        a.oval_bar(rail, 0.155, 0.226, "blue", n=8, guide=(0.0, 1.0, 0.0))
        if p.collision:
            continue
        a.tube(rail + [0.0, -0.116, 0.0], 0.044, "brass", 7)
        for j in (4, 8, 12):
            a.disc(rail[j], 0.135, 0.072, "brass", 12, b=0.009)
        a.rod((-0.742, 0.095, 4.337), (-0.791, 0.012, 5.24), 0.033, "steel", n=8)
        a.disc((-0.792, 0.009, 5.112), 0.159, 0.123, "blue", n=14)
    if p.collision:
        return
    b = p.place((0.0, 0.063, 4.337), roll=-4.0)
    ringwall(
        b,
        (0.0, 0.0, 0.0),
        [(0.621, -0.117), (0.831, -0.093), (0.878, 0.0), (0.861, 0.129), (0.738, 0.139), (0.624, 0.058)],
        ["white", "pale", "blue", "brass", "timber", "blue"],
        n=32,
    )
    for j in range(8):
        a = b.place(yaw=j * 45.0)
        a.disc((0.748, 0.0, -0.117), 0.056, 0.073, "brass", 10)
        a.disc((0.748, 0.0, -0.157), 0.031, 0.035, "cyan", n=8)


def flowers(a, plant, height, seed):
    """Open sprays of orange bracts, with green furled inner leaves."""
    rng = plant.rand
    for i in range(7):
        theta = seed * 0.71 + 2 * pi * i / 7
        base = heading(theta) * rng.uniform(0.826, 1.107) + height * UP
        head = base + heading(theta) * 0.232 + UP * rng.uniform(0.453, 0.902)
        stem = path(base - UP * 0.048, base + 0.333 * UP, head - 0.384 * UP, head, n=6)
        a.tube(stem, np.linspace(0.022, 0.014, len(stem)), "stem", n=6)
        for j in range(3):
            p = a.place(head, yaw=theta * 180 / pi + 120.0 * j)
            # Each bract grows off a shared stem, with a small recurved tip.
            tip = path((0.0, 0.0, -0.025), (0.044, 0.0, 0.022), (0.138, 0.0, 0.016), (0.171, 0.0, 0.086), n=5)
            p.oval_bar(
                tip,
                [0.016, 0.072, 0.091, 0.063, 0.007],
                [0.031, 0.063, 0.042, 0.028, 0.006],
                "orange" if j != 1 else "warm",
                n=6,
                guide=(0.0, 1.0, 0.0),
            )
        plant.blade(stem[3], theta - 0.34, 0.243, 0.166, 0.067, 0.064)
        plant.blade(stem[1], theta + 0.36, 0.257, 0.269, 0.101, 0.079)


def fruit(p):
    z = 0.561
    pot(p, z)
    plant = Graft(p, 49293, close=True)
    plant.tree((0.0, 0.0, z - 0.016), 3.47, 1.427, 1.822, kind=1)
    espalier(p, z)
    if p.collision:
        return
    a = p.place((0.0, 0.0, z))
    for i in range(13):
        theta = i * 2.399963
        r = 0.694 + 0.314 * sin(0.497 * i)
        a.pot((*((r * heading(theta))[:2]), 0.0), [(-0.032, 0.081), (0.068, 0.131), (0.095, 0.074)], "slate", n=7)
        plant.rosette(heading(theta) * r + UP * (z + 0.051), theta, 0.431 + 0.129 * cos(i + 0.68), quantity=8)
    flowers(p, plant, z, 337)
    plant.finish()


def pitcher(p, centre, direction, rise, r, n, kind):
    """A curled rim with a real throat. Each hood bends towards daylight."""
    yaw = direction * 180 / pi
    a = p.place(centre, yaw=yaw, pitch=kind * 7.0 + 3.0)
    if p.collision:
        a.pot(
            (0.0, 0.0, 0.0),
            [
                (0.0, 0.081),
                (0.25 * rise, 0.522 * r),
                (0.43 * rise, 0.911 * r),
                (0.74 * rise, 0.731 * r),
                (0.93 * rise, 0.719 * r),
                (rise, r),
            ],
            "blue",
            n=10,
        )
        return
    t = np.arange(n) * 2 * pi / n
    ripple = 0.058 * np.cos(5.0 * t + kind) + 0.022 * np.cos(9.0 * t)
    rim = 0.117 * np.sin(4.0 * t) + 0.062 * np.cos(7.0 * t) - 0.214 * np.cos(t)

    def turn(z, rad, k):
        w = r * rad * (1.0 + ripple * k)
        return point(0.054 * np.sin(z * pi) + w * np.cos(t), 0.917 * w * np.sin(t), rise * z + r * rim * k)

    # The outer tissue and the waxy reflected lip share a crease.
    stations = [
        (0.0, 0.107, 0.0),
        (0.133, 0.211, 0.01),
        (0.251, 0.493, 0.027),
        (0.409, 0.866, 0.046),
        (0.563, 0.886, 0.072),
        (0.733, 0.699, 0.093),
        (0.829, 0.617, 0.142),
        (0.901, 0.715, 0.296),
        (0.957, 0.87, 0.693),
        (0.989, 1.0, 0.965),
        (1.018, 0.985, 1.0),
        (1.032, 0.868, 1.0),
        (1.007, 0.748, 0.881),
        (0.952, 0.621, 0.673),
        (0.859, 0.529, 0.222),
        (0.694, 0.621, 0.081),
        (0.503, 0.739, 0.06),
    ]
    shell = np.array([turn(*args) for args in stations])
    hue = "orange" if kind in (0, 2) else "brass"
    # A complete throat in the green tissue and a second open collar.
    # The latter has its own return underneath the curled lip.
    a.loft([*shell[:7], turn(0.834, 0.533, 0.14), *shell[15:]], "stem")
    a.loft(
        [*shell[6:15], shell[6]],
        [hue, "blue", hue, "hull", "brass", hue, "blue", "blue", "brass"],
        bottom=False,
        top=False,
    )
    a.tube(shell[10], 0.027, "brass", 7, loop=True)
    for j in (1, 4, 7, 10, 13, 16, 19, 22):
        line = shell[2:11, j % n]
        a.tube(line, np.linspace(0.021, 0.009, len(line)), "blue" if j % 2 else "stem", 6)
    x, y, h = shell[10, n // 2]
    hood = path(
        (x, y, h),
        (-1.267 * r, 0.0, h + 0.477 * r),
        (-0.421 * r, 0.0, h + 0.652 * r),
        (0.122 * r, 0.0, h + 0.437 * r),
        n=8,
    )
    t = np.linspace(0.0, 1.0, 8)[:, None]
    u = np.linspace(-1.0, 1.0, 7)[None, :]
    v = np.sin(pi * t)
    surface = hood[:, None, :] + point(0.0, u * r * (0.086 + 0.595 * v), r * (0.073 * v - 0.153 * v * u * u))
    a.ribbon(surface, surface - [0.0, 0.0, 0.027], "stem", flip=True)
    a.tube(surface[:, 0] - [0.0, 0.0, 0.016], 0.014, "orange", n=6)
    a.tube(surface[:, -1] - [0.0, 0.0, 0.016], 0.014, "orange", n=6)
    a.tube(hood - [0.0, 0.0, 0.016], 0.021, "stem", 6)


def catcher(p):
    z = 0.741
    pot(p, z)
    plant = Graft(p, 1032, close=True)
    # Each crown leans away from the centre of the bed. Different growth
    # stages leave the lips open when seen from the outside gallery.
    samples = [
        (0.114, 1.31, 2.724, 0.476, 0),
        (0.546, -2.771, 1.886, 0.364, 2),
        (0.624, -0.257, 2.24, 0.432, 1),
        (0.726, -1.269, 1.231, 0.324, 0),
        (0.673, 2.417, 1.577, 0.361, 1),
    ]
    for radius, theta, h, r, kind in samples:
        root = heading(theta) * radius + UP * (z - 0.121)
        pitcher(p, root, theta, h, r, 24, kind)
        if p.collision:
            continue
        for j in range(8):
            a = theta + (j - 3.5) * 0.497
            plant.blade(
                root + UP * (0.118 + 0.081 * j),
                a,
                0.487 + 0.253 * cos(j * 1.234),
                0.724 + 0.457 * sin(j + 0.373),
                0.351,
                0.119 + 0.068 * abs(cos(j)),
                broad=True,
            )
    # The garden's fine collector hangs above an open bed.
    arc = path(
        (-1.307, 0.479, z - 0.122),
        (-1.48, 1.015, 1.413),
        (-1.493, 1.126, 3.572),
        (-0.619, 0.986, 4.526),
        (0.0, 0.27, 4.317),
        n=16,
    )
    for sign in (-1.0, 1.0):
        a = p.place(mirror=sign < 0.0)
        a.tube(arc, np.linspace(0.094, 0.053, len(arc)), "brass", n=8)
        if p.collision:
            continue
        a.tube(arc + [0.0, 0.055, 0.036], 0.038, "blue", n=7)
        a.rod((-0.317, 0.587, 4.374), (-0.459, 0.541, 5.202), 0.021, "steel", 8)
        a.disc((-0.456, 0.541, 5.103), 0.103, 0.161, "blue", n=12)
    if p.collision:
        return
    ring = p.place((0.0, 0.065, 4.331))
    for j in range(3):
        q = ring.place((0.0, 0.0, -0.187 * j), roll=11.0 * cos(2 * pi * j / 3), pitch=11.0 * sin(2 * pi * j / 3))
        r = 1.074 - 0.163 * j
        hoop(q, (0.0, 0.0, 0.0), r, r, 0.047, "blue" if j < 2 else "brass", n=36)
        hoop(q, (0.0, 0.0, -0.039), r, r, 0.024, "white" if j == 0 else "cyan", n=36)
        for k in range(3):
            a = q.place(yaw=120.0 * k + 37.0 * j)
            a.rod((0.0, 0.0, 0.0), (r, 0.0, 0.0), 0.023, "brass", 6)
    ring.disc((0.0, 0.0, -0.223), 0.145, 0.616, "blue", n=12, b=0.052)
    for j in range(15):
        theta = 2 * pi * j / 15
        plant.rosette((1.113 * heading(theta)) + UP * z, theta, 0.401 + 0.193 * sin(j * 2.42), quantity=9)
    plant.finish()


def exhibit(p, col, side):
    if side < 0:
        fruit(p)
    else:
        catcher(p)
