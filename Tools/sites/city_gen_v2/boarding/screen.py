"""Dayhouse sails and storm shutters share the same load-bearing reveal."""

from math import cos, sin, pi
from ..harbour.metal import skin
from .textiles import herb
from .plan import PITCH


def sail(p, inverted):
    # The front binding of a sloping sun curtain. Three stitched sections
    # turn up together towards an adjustable clew at the courtyard end.
    points = []
    for i in range(5):
        line = []
        for j in range(19):
            u = j / 18.0
            v = i / 4.0
            x = -2.611 + 5.222 * u
            z = (0.217 + 0.206 * sin(u * 3.14159) + 0.613 * u**4) * v
            z += 0.03 * cos(u * 6 * pi) * v
            y = 0.049 * sin(j * 1.671 + 0.412 * v) * v + 0.033 * cos(i * 0.822)
            line.append((x, -z, 0.0 + y))
        points.append(line)
    q = p.elevation()
    for i in range(3):
        panel = [row[6 * i : 6 * i + 7] for row in points[::-1]]
        skin(
            q,
            panel,
            0.016,
            (p.wine, p.hide, p.wine)[i] if not inverted else (p.timber, p.fabric, p.timber)[i],
        )
    for row, tint in ((points[4], p.linen), (points[3], p.bronze), (points[0], p.tire)):
        q.cable([(x, y, z - 0.006) for x, y, z in row], 0.028, tint, 6)
    for i in range(4):
        q.cable([row[i * 6] for row in points], 0.031, p.bronze, 6)
    for j in range(9):
        x, y, z = points[-1][2 * j]
        f = p.moved(x, -z, -0.044 + y)
        f.drum(0.0, 0.0, -0.019, 0.026, 0.026, 0.143, p.bronze, 7)
        f.drum(0.0, 0.0, -0.119, 0.041, 0.041, 0.079, p.warm if j % 3 else p.brass, 7)
    for side in (-1.0, 1.0):
        p.beam((side * 2.844, -0.013, -0.131), (side * 2.575, 0.0, 0.041), 0.089, p.bronze, n=7)
        p.beam((side * 2.836, 0.436, 0.127), (side * 2.844, -0.013, -0.131), 0.081, p.slate, n=7)


def shutters(p, high):
    # Two narrow wings run in independent rails. Leave the centre clear
    # for sightlines to the worktop and the seated window recess.
    for z in (1.178, 3.539):
        p.box(0.0, 0.131, z, 5.571, 0.171, 0.147, p.tire, cut=0.049)
        p.box(0.0, 0.061, z, 5.333, 0.048, 0.051, p.brass)
    for side in (-1.0, 1.0):
        count = 5 if (side > 0.0) == high else 3
        a = p.moved(side=side)
        for i in range(count):
            q = a.moved(2.614 - 0.251 * i, 0.198, 2.341, yaw=-27.0 * (-1.0 if i % 2 else 1.0))
            q.box(0.0, 0.0, 0.0, 0.263, 0.068, 2.206, p.timber, cut=0.026)
            q.box(0.0, -0.031, 0.0, 0.187, 0.068, 1.977, p.slate, cut=0.019)
            q.box(0.0, -0.061, 0.0, 0.074, 0.041, 1.783, p.cobalt, cut=0.013)
            q.box(0.0, -0.079, -0.426 + 0.167 * i, 0.041, 0.026, 0.576, p.arc if i % 3 == 0 else p.brass)
            for j in (-1.0, 1.0):
                f = q.moved(z=j * 1.042)
                f.box(0.0, 0.0, 0.0, 0.264, 0.084, 0.112, p.bronze)
                f.drum(0.0, 0.0, 0.057 * j, 0.051, 0.051, 0.149, p.wood, 7)
        for h in (1.811, 2.741):
            a.box(2.198, 0.091, h, 0.979, 0.129, 0.131, p.graphite, cut=0.023)
            a.box(1.983, 0.039, h, 0.227, 0.047, 0.048, p.brass)


def garden(q, night, high):
    # Two suspended baskets held by bent arms tied directly to the housing.
    for i in (-1.0, 1.0):
        if (i > 0.0) != high:
            continue
        f = q.moved(1.749 * i, 0.291, 3.684)
        f.beam((0.0, 0.0, 0.0), (0.0, 0.387, 0.087), 0.066, q.bronze, n=6)
        f.box(0.0, 0.258, 0.051, 0.211, 0.373, 0.114, q.slate, cut=0.039)
        h = 0.731 + 0.218 * high
        x = -0.227 * i
        for j in (-1.0, 1.0):
            f.beam((0.0, 0.0, 0.0), (x + j * 0.179, 0.113, -h), 0.029, q.tire, n=5)
        g = f.moved(x, 0.116, -h)
        g.lathe([(-0.271, 0.127), (-0.227, 0.183), (-0.053, 0.219), (0.021, 0.207)], q.timber, 11)
        for z in (-0.167, -0.036):
            g.ring(0.0, 0.0, z, 0.241, 0.241, 0.053, 0.049, q.bronze, 11)
        herb(g.moved(z=0.007), int(high) + 2 * night, 1.317)
        for j in range(5):
            yaw = 53.0 * i + 68.0 * j
            f = g.moved(yaw=yaw)
            run = 0.421 + 0.263 * cos(j + 0.39 * high)
            f.cable(
                [
                    (0.0, 0.0, 0.073),
                    (0.136, 0.0, 0.149),
                    (0.247, 0.0, 0.069),
                    (0.289, 0.0, -0.147),
                    (0.216, 0.0, -run),
                ],
                0.017,
                q.fabric,
                5,
            )
            for k in range(3):
                y = 0.076 * (-1.0) ** k
                z = -0.147 - (run - 0.147) * k * 0.5
                a = 0.289 - 0.073 * k * 0.5
                f.beam((a, 0.0, z), (a - 0.037, y, z - 0.077), 0.054, q.fabric if k else q.blue, 0.017, n=5)


def build(m, night):
    for high in (False, True):
        f = m.moved(z=PITCH if high else 0.0, side=-1.0 if high else 1.0)
        q = f.moved(x=2.011)
        if night:
            shutters(q, high)
        else:
            sail(q.moved(y=0.151, z=3.826, side=(-1.0 if high else 1.0)), high)
        garden(q, night, high)
