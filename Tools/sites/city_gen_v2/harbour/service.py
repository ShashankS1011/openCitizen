"""Maintenance access to the watch floor, seen from the quay.

The paired gate and roller door are closed. Nothing projects onto the
original walk. Feet are tied into its seaward face below the coping.
"""

from __future__ import annotations

from .metal import bend, pin, shell, flank, GRATE


def gate(m):
    # Paired industrial gate, viewed with +Y towards the city.
    p = m.moved(y=-0.743, z=0.834, yaw=180.0)
    for side in flank(p):
        side.box(1.398, 0.0, 0.603, 0.294, 0.298, 1.531, p.graphite, True, cut=0.059)
        side.box(1.398, 0.0, 0.192, 0.372, 0.422, 0.447, p.slate, cut=0.074)
        side.box(1.399, 0.0, 1.369, 0.381, 0.408, 0.137, p.steel, cut=0.054)
        side.box(1.398, 0.0, 1.291, 0.353, 0.349, 0.074, p.lit, cut=0.036)
        # Frame, hinge barrel, two straps and the shear panel.
        side.box(0.668, 0.0, 0.282, 1.198, 0.136, 0.186, p.graphite, cut=0.049)
        side.box(0.664, 0.0, 1.053, 1.224, 0.137, 0.176, p.slate, cut=0.042)
        side.box(0.656, 0.0, 1.111, 1.289, 0.157, 0.088, p.bronze, cut=0.026)
        side.box(0.125, 0.0, 0.652, 0.127, 0.109, 0.913, p.slate, cut=0.024)
        side.box(1.198, 0.0, 0.603, 0.096, 0.128, 0.819, p.steel)
        side.drum(1.266, 0.0, 0.654, 0.084, 0.084, 0.891, p.steel, 8)
        for z in (0.378, 0.927):
            side.box(1.269, -0.029, z, 0.413, 0.149, 0.123, p.bronze, cut=0.046)
            pin(side.elevation(), 1.257, z, 0.111, 0.048)
        for i in range(5):
            side.box(0.257 + 0.177 * i, 0.0, 0.625, 0.052, 0.051, 0.794, p.bronze)
        side.beam((0.113, -0.041, 0.996), (1.195, -0.041, 0.362), 0.09, p.steel, depth=0.057)
    p.box(0.0, -0.094, 0.916, 0.494, 0.158, 0.233, p.graphite, cut=0.058)
    p.box(0.076, -0.203, 0.928, 0.243, 0.147, 0.091, p.bronze, cut=0.024)
    p.box(0.0, -0.024, 0.614, 2.61, 0.174, 1.029, -1, True)


def gantry(m):
    m.box(0.0, -5.032, 0.341, 3.614, 9.538, 0.647, m.slate, True, cut=0.29)
    m.box(0.0, -5.061, 0.691, 3.564, 9.468, 0.198, m.graphite, True, cut=0.271)
    for j in range(6):
        m.box(0.0, -0.862 - j * 1.02, 0.785, 2.87, 0.983, 0.079, GRATE, cut=0.079)
    for side in flank(m):
        side.box(1.533, -3.736, 0.776, 0.52, 6.612, 0.179, m.steel, cut=0.065)
        side.box(1.287, -3.664, 0.842, 0.104, 6.634, 0.128, m.bronze, cut=0.032)
        side.beam((1.519, -2.318, 0.394), (1.509, -6.829, -2.244), 0.271, m.graphite, depth=0.427)
        for j in range(4):
            y = -1.268 - j * 1.681
            side.box(1.531, y, 1.401, 0.105, 0.154, 1.239, m.graphite, cut=0.037)
            side.box(1.528, y, 1.006, 0.194, 0.228, 0.344, m.slate, cut=0.048)
        for z in (1.469, 1.969):
            side.beam((1.531, -0.752, z), (1.531, -6.976, z), 0.094, m.bronze, n=6)
        side.box(1.521, -3.767, 1.405, 0.104, 5.992, 1.192, -1, True)
    m.box(0.0, -0.253, 0.769, 3.178, 0.389, 0.142, m.steel, cut=0.066)
    gate(m)


def closure(m):
    p = m.moved(y=-6.734, yaw=180.0)
    p.box(0.0, 0.061, 2.212, 2.397, 0.551, 2.968, m.tire, True, cut=0.117)
    p.box(0.0, -0.146, 2.096, 1.749, 0.174, 2.502, m.steel, cut=0.051)
    for side in flank(p):
        side.box(0.431, -0.251, 2.088, 0.839, 0.125, 2.427, m.slate, cut=0.046)
        side.box(0.424, -0.291, 1.273, 0.795, 0.104, 0.649, m.graphite)
        side.box(0.427, -0.329, 2.588, 0.687, 0.101, 0.811, m.graphite, cut=0.037)
        side.box(0.427, -0.35, 2.619, 0.587, 0.086, 0.689, m.cobalt, cut=0.043)
        side.box(0.071, -0.328, 2.161, 0.052, 0.129, 2.225, m.bronze)
        side.box(0.991, -0.241, 2.169, 0.251, 0.241, 2.769, m.hull, cut=0.097)
        side.box(1.053, -0.261, 1.394, 0.198, 0.271, 0.931, m.slate)
        side.box(0.447, -0.348, 1.952, 0.114, 0.192, 0.347, m.steel, cut=0.051)
        side.box(0.474, -0.448, 1.991, 0.079, 0.098, 0.207, m.bronze)
    p.box(0.0, -0.343, 3.354, 2.497, 0.733, 0.457, m.graphite, cut=0.171)
    p.box(0.0, -0.559, 3.537, 2.679, 1.137, 0.267, m.hull, cut=0.132)
    p.box(0.0, -0.719, 3.27, 1.729, 0.149, 0.096, m.lit, cut=0.031)
    p.box(0.0, -0.122, 0.885, 2.736, 0.789, 0.145, m.steel, cut=0.059)


def column(m):
    p = m.moved(y=-8.781)
    shell(
        p,
        [
            (0.0, -0.34, -16.18, 3.89, 4.94, 0.696),
            (0.0, -0.225, -2.57, 4.191, 5.083, 0.683),
            (0.0, -0.068, -1.581, 3.876, 4.747, 0.659),
            (0.0, 0.0, -0.185, 3.667, 4.359, 0.564),
        ],
        m.slate,
        True,
    )
    p.box(0.0, 0.0, -0.529, 4.244, 4.604, 0.824, m.graphite, True, cut=0.791)
    p.box(0.0, 0.0, -0.166, 4.16, 4.55, 0.243, m.bronze, cut=0.728)
    p.box(0.0, 0.0, 5.136, 3.337, 3.731, 11.671, m.graphite, True, cut=0.543)
    p.box(0.0, 0.0, 9.636, 4.316, 4.214, 1.151, m.slate, True, cut=0.886)
    p.box(0.0, 0.0, 4.138, 3.877, 4.182, 0.381, m.bronze, True, cut=0.752)
    # Curved load transfer ribs from the service lift up to the overhang.
    for sign, span in ((1.0, 4.97), (-1.0, 9.882)):
        side = p.moved(side=sign)
        for y in (-1.22, 1.28):
            curve = [
                (1.328, y, 5.184),
                (1.907, y, 6.877),
                (2.693, y, 7.965),
                (0.62 * span, y, 8.904),
                (span, y, 9.949),
            ]
            bend(side, curve, 0.534, 0.693, m.slate, along=(0.0, 1.0, 0.0), cut=0.149, solid=True)
            side.box(1.677, y, 5.894, 0.724, 0.708, 0.506, m.bronze, cut=0.146)
        side.drum(1.584, 0.0, 4.642, 0.367, 0.367, 9.775, m.steel, n=10)
        for z in (-0.677, 0.872, 2.83, 4.253, 6.927, 8.873):
            side.drum(1.583, 0.0, z, 0.468, 0.468, 0.254, m.slate, n=10)
        for y in (-1.517, 1.542):
            side.box(1.215, y, 4.818, 0.553, 0.643, 8.794, m.slate, cut=0.192)
        side.box(1.316, 1.777, 6.364, 0.337, 0.672, 3.842, m.hull, cut=0.125)
        side.box(1.317, 2.081, 6.612, 0.204, 0.19, 3.13, m.bronze, cut=0.084)
    # Return face vent bank and the glowing landing indicator over the doors.
    p.box(0.0, -1.93, 4.649, 2.19, 0.326, 8.573, m.slate, cut=0.151)
    for z in (1.184, 5.897):
        p.box(0.0, -2.089, z, 1.874, 0.328, 2.7, m.tire, cut=0.077)
        for j in range(8):
            p.box(0.0, -2.285, z - 0.993 + 0.292 * j, 1.628, 0.176, 0.139, m.steel)
    p.box(0.0, 1.879, 6.358, 2.086, 0.216, 3.467, m.tire)
    for z in (5.06, 6.311, 7.572):
        p.box(0.0, 1.937, z, 1.697, 0.159, 0.942, m.cobalt)
        p.box(0.0, 2.008, z + 0.324, 1.641, 0.135, 0.096, m.steel)
    p.box(0.0, 2.006, 4.617, 0.841, 0.228, 0.153, m.lit)
    closure(m)


def build(m):
    p = m.moved(x=3.482)
    gantry(p)
    column(p)
