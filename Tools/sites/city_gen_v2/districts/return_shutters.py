"""Vent guards within the existing ub49 machine collision hulls, in wall metres.

These trim pieces fasten to real equipment. Never fit one to the wall in place
of a missing machine. The two attachment faces come from urban_blocks.stalls.
"""

from math import sqrt

# Mounting surface to centre of the housing on either side of a bay.
HALF = 1.15


def _iris(m, angle):
    # The guard sits *inside* the circular rim. Spring each chord into the
    # inside of that rim at r=.721, leaving the boss and bearings exposed.
    face = m.elevation(0.0, 0.0, 2.219).moved(yaw=angle)
    for side in (-1.0, 1.0):
        q = face.moved(yaw=90.0 + side * 90.0)
        for h in (0.286, 0.394, 0.502, 0.610):
            low, high = h - 0.039, h + 0.039
            a, b = (sqrt(0.731**2 - y * y) for y in (low, high))
            q.loft(
                [
                    ((-a, low, z), (a, low, z), (b, high, z - 0.011), (-b, high, z - 0.011))
                    for z in (0.605, 0.627)
                ],
                q.graphite,
            )


def _coils(m, turned):
    # Two rails bolt to the two through-bars. Keep all four service seams
    # visible. No part extends to the bevel in the 1.92 m collision shell.
    q = m.moved(z=2.206)
    for side in (-1.0, 1.0):
        q.box(side * 0.818, -0.602, 0.0, 0.042, 0.036, 1.535, q.tire)
    for centre in (-0.557, -0.014, 0.546):
        for h in (-0.103, 0.103):
            p = q.moved(y=-0.614, z=centre + h).pitched(3.0 if turned else -3.0)
            p.box(0, 0, 0, 1.629, 0.012, 0.142, p.graphite)


def housing(q, machine, screen, rail, lamp, turn):
    """Tie the machine back to the wall and shelter its upper joint."""
    q.box(0.0, -0.112, 2.206, 2.148, 0.111, 2.521, q.tire)
    for side in (-1.0, 1.0):
        q.box(1.092 * side, -0.124, 2.085, 0.087, 0.165, 2.985, q.graphite)
        # Side cheek plates frame the existing housing. End them well
        # behind the chamfer on both models, at a depth of .438.
        q.box(0.841 * side, -0.383, 2.211, 0.164, 0.11, 1.816, q.graphite)
    q.box(0.0, -0.125, 3.548, 2.176, 0.181, 0.136, rail)
    q.box(0.0, -0.126, 0.861, 2.108, 0.142, 0.127, q.slate)
    if screen:
        if machine == "ub49_extractor":
            _iris(q, turn)
        else:
            _coils(q, turn > 0.0)
    elif lamp is not None:
        q.box(0.71, -0.201, 0.863, 0.512, 0.013, 0.033, lamp)
