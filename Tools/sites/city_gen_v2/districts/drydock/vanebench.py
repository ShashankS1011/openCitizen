"""Magnetic inspection bench, a rotating vane jig and a folding seam probe."""

from __future__ import annotations

from .parts import GRATE, blade, cubic, root, skid, switchbox


def cabinet(m):
    skid(m, 4.41, 2.138)
    for sign in (-1.0, 1.0):
        x = 1.431 * sign
        m.box(x, 0.0, 0.629, 1.388, 1.911, 0.697, m.slate, cut=0.081)
        m.solid(x, -0.016, 0.623, 1.399, 1.964, 0.682, cut=0.081)
        for side in (-1.0, 1.0):
            m.box(x + 0.632 * side, 0.0, 0.647, 0.052, 1.955, 0.599, m.steel, cut=0.016)
        # Hinged filter on the two ends of the cabinet and rear service grip.
        side = m.moved(sign * 2.113, 0.0, 0.614, side=sign).section()
        side.box(0.0, 0.0, 0.0, 1.381, 0.448, 0.065, m.graphite, cut=0.061)
        side.box(0.0, 0.025, 0.02, 1.24, 0.271, 0.033, GRATE)
        for i in range(11):
            side.box((i - 5) * 0.116, 0.015, 0.053, 0.031, 0.318, 0.052, m.slate)
        for y in (-0.641, 0.641):
            side.drum(y, 0.0, 0.042, 0.026, 0.026, 0.039, m.steel, 6)
        m.box(x, 0.956, 0.634, 1.127, 0.036, 0.477, m.graphite, cut=0.061)
        m.box(x, 0.971, 0.639, 0.978, 0.061, 0.326, m.slate, cut=0.041)
        for y in (-0.374, 0.374):
            m.box(x + y, 1.007, 0.684, 0.074, 0.113, 0.095, m.steel)
        m.box(x, 1.061, 0.686, 0.816, 0.09, 0.049, m.tire, cut=0.021)
        if sign < 0:
            for j in range(3):
                p = m.elevation(x, -0.941, 0.412 + j * 0.206)
                p.box(0.0, 0.0, 0.021, 1.182, 0.182, 0.09, m.graphite, cut=0.024)
                p.box(0.0, -0.011, 0.065, 1.149, 0.101, 0.021, m.blue, cut=0.018)
                p.box(0.0, 0.022, 0.084, 0.767, 0.041, 0.056, m.steel, cut=0.009)
        else:
            p = m.elevation(x, -0.951, 0.612)
            p.box(0.0, 0.0, 0.027, 1.143, 0.573, 0.083, m.tire, cut=0.065)
            p.box(-0.11, 0.0, 0.049, 0.808, 0.493, 0.053, GRATE)
            for j in range(6):
                p.box(-0.482 + j * 0.143, 0.0, 0.077, 0.039, 0.493, 0.054, m.slate)
            p.box(0.413, 0.0, 0.086, 0.21, 0.516, 0.094, m.blue, cut=0.033)
            p.box(0.419, 0.0, 0.122, 0.13, 0.277, 0.061, m.steel)
            p.box(0.422, 0.059, 0.153, 0.083, 0.041, 0.023, m.arc)
    m.box(0.0, 0.686, 0.587, 1.605, 0.225, 0.617, m.graphite)
    m.solid(0.0, 0.686, 0.588, 1.592, 0.216, 0.611)
    m.beam((-0.798, -0.731, 0.411), (0.798, -0.731, 0.411), 0.087, m.steel, n=9)
    m.box(0.0, -0.731, 0.411, 0.62, 0.117, 0.136, m.tire, cut=0.033)
    m.solid(0.0, -0.732, 0.412, 1.515, 0.132, 0.131)
    m.taper(
        0.0,
        0.0,
        0.0,
        4.541,
        2.211,
        0.113,
        [(0.917, 0.05), (0.965, 0.0), (0.995, 0.0), (1.025, 0.041)],
        m.graphite,
        n=1,
    )
    m.box(0.0, 0.0, 1.029, 4.451, 2.131, 0.051, m.steel, cut=0.096)
    m.solid(0.0, 0.0, 0.984, 4.495, 2.18, 0.138, cut=0.118)
    m.box(-0.537, -1.104, 0.973, 2.745, 0.032, 0.026, m.arc)
    for end in (-1.0, 1.0):
        m.box(end * 2.154, 0.0, 1.041, 0.147, 1.861, 0.083, m.orange, cut=0.051)
        m.box(end * 2.151, -1.062, 0.981, 0.141, 0.121, 0.117, m.tire, cut=0.026)


def rack(m):
    m.box(-1.28, 0.416, 1.119, 1.626, 1.049, 0.162, m.graphite, cut=0.068)
    m.solid(-1.264, 0.442, 1.151, 1.599, 1.034, 0.226, cut=0.065)
    m.box(-1.278, -0.111, 1.112, 1.429, 0.023, 0.039, m.orange)
    for i in range(3):
        p = m.moved(-1.813 + 0.497 * i, 0.218, 1.186, yaw=65.0)
        p.box(0.0, 0.0, 0.003, 0.428, 0.379, 0.158, m.tire, cut=0.049)
        p.box(0.0, -0.165, 0.088, 0.381, 0.069, 0.08, m.bronze, cut=0.012)
        p.box(0.0, 0.165, 0.088, 0.381, 0.069, 0.08, m.bronze, cut=0.012)
        root(p)
        blade(p, m.steel if i else m.armour)
        p.solid(0.086, -0.064, 0.454, 0.398, 0.394, 0.959, cut=0.046)
        p.solid(0.369, -0.086, 1.097, 0.651, 0.378, 0.639, cut=0.073)
    # A removable catch tray for the collars and locking nuts.
    tray = m.moved(-1.258, -0.598, 1.071)
    tray.box(0.0, 0.0, 0.0, 1.411, 0.668, 0.054, m.tire, cut=0.075)
    tray.banding(1.46, 0.698, 0.056, 0.087, m.blue, cut=0.086, n=1)
    for x in (-0.432, 0.0, 0.432):
        tray.ring(x, -0.055, 0.064, 0.162, 0.162, 0.047, 0.086, m.steel, 16)
        tray.ring(x, -0.055, 0.055, 0.111, 0.111, 0.033, 0.067, m.bronze, 14)
    for x in (-0.382, -0.294, -0.196, -0.098):
        tray.drum(x, 0.205, 0.071, 0.031, 0.031, 0.101, m.steel, 6)
    tray.solid(0.0, 0.0, 0.036, 1.413, 0.655, 0.124, cut=0.061)


def jig(m):
    # Slotted datum table. The part is supported at the root and at the tip.
    j = m.moved(0.856, -0.277, 1.089)
    j.box(0.0, 0.0, 0.0, 2.102, 1.225, 0.094, m.slate, cut=0.053)
    for y in (-0.453, -0.153, 0.147, 0.447):
        j.box(0.0, y, 0.041, 1.985, 0.063, 0.027, m.graphite)
    for x in (-0.807, 0.613):
        a = j.moved(x)
        a.box(0.0, 0.0, 0.101, 0.277, 0.962, 0.151, m.graphite, cut=0.044)
        a.box(0.0, 0.099, 0.186, 0.25, 0.707, 0.161, m.bronze, cut=0.017)
        for sign in (-1.0, 1.0):
            a.drum(0.0, 0.404 * sign, 0.177, 0.062, 0.062, 0.072, m.steel, 6)
    p = m.moved(0.09, -0.239, 1.454, yaw=90.0).pitched(90.0)
    root(p)
    blade(p, m.steel)
    j.solid(0.0, 0.0, 0.174, 2.094, 1.198, 0.396, cut=0.064)
    j.solid(-0.071, 0.044, 0.391, 1.921, 0.81, 0.163, cut=0.077)
    j.box(-0.826, -0.201, 0.313, 0.251, 0.137, 0.273, m.orange, cut=0.028)
    j.box(-0.826, 0.209, 0.313, 0.251, 0.137, 0.273, m.orange, cut=0.028)
    j.beam((-0.826, -0.426, 0.313), (-0.826, -0.209, 0.313), 0.062, m.steel, n=8)
    j.elevation(-0.826, -0.429, 0.313).drum(0.0, 0.0, 0.032, 0.099, 0.099, 0.098, m.tire, 10)


def elbow(m, origin, radius):
    p = m.elevation(*origin)
    p.drum(0.0, 0.0, 0.0, radius, radius, 0.39, m.graphite, 16)
    p.drum(0.0, 0.0, 0.199, 0.86 * radius, 0.86 * radius, 0.043, m.steel, 16)
    p.ring(0.0, 0.0, 0.222, 0.691 * radius, 0.691 * radius, 0.034, 0.037, m.orange, 14)
    p.drum(0.0, 0.0, 0.223, 0.35 * radius, 0.35 * radius, 0.034, m.tire, 8)
    p.drum(0.0, 0.0, 0.017, radius, radius, 0.425, -1, 10, True)


def probe(m):
    """A two-link eddy current probe, twin hydraulic lines and a guarded tip."""
    m.drum(1.684, 0.701, 1.163, 0.303, 0.303, 0.261, m.graphite, 18)
    m.drum(1.684, 0.701, 1.316, 0.277, 0.277, 0.126, m.orange, 18)
    m.drum(1.684, 0.701, 1.222, 0.298, 0.298, 0.344, -1, 10, True)
    a, b, c = (1.693, 0.688, 1.491), (1.845, 0.326, 2.386), (0.837, -0.104, 2.156)
    for point, size in ((a, 0.214), (b, 0.199), (c, 0.152)):
        elbow(m, point, size)
    for left, right in ((a, b), (b, c)):
        m.beam(left, right, 0.262, m.orange, 0.245, solid=True)
    m.beam((1.596, 0.444, 1.497), (1.754, 0.111, 2.295), 0.059, m.steel, n=8)
    m.beam((1.599, 0.45, 1.502), (1.679, 0.251, 1.974), 0.108, m.graphite, n=8)
    m.beam((1.771, 0.151, 2.303), (0.882, -0.282, 2.165), 0.057, m.bronze, n=6)
    m.cable(
        cubic((1.824, 0.817, 1.424), (2.335, 0.803, 1.649), (2.289, 0.433, 2.434), (1.913, 0.315, 2.371)),
        0.067,
        m.tire,
        9,
    )
    m.cable(
        cubic((1.771, 0.311, 2.415), (1.667, 0.214, 2.792), (0.739, -0.121, 2.625), (0.827, -0.077, 2.192)),
        0.064,
        m.graphite,
        8,
    )
    m.beam(c, (0.931, -0.087, 1.865), 0.163, m.tire, n=12)
    m.beam((0.916, -0.089, 1.936), (0.974, -0.08, 1.731), 0.192, m.steel, n=12)
    m.beam((0.96, -0.08, 1.751), (0.988, -0.081, 1.662), 0.179, m.arc, n=12)
    m.beam((0.985, -0.081, 1.681), (1.011, -0.085, 1.564), 0.098, m.bronze, n=8)
    m.beam(c, (1.011, -0.085, 1.564), 0.185, -1, solid=True, n=6)
    # Back-mounted operator console, angled down toward the jig.
    m.box(0.418, 0.727, 1.357, 0.187, 0.198, 0.614, m.graphite, cut=0.042)
    p = m.elevation(0.418, 0.698, 1.637).pitched(15.0)
    p.box(0.0, 0.0, 0.0, 0.647, 0.817, 0.123, m.blue, cut=0.106)
    switchbox(p.moved(z=0.057), m.arc)
    m.solid(0.418, 0.72, 1.318, 0.191, 0.192, 0.578, cut=0.028)
    p.solid(0.0, 0.0, 0.059, 0.639, 0.803, 0.222, cut=0.07)


def build(m):
    cabinet(m)
    rack(m)
    jig(m)
    probe(m)
