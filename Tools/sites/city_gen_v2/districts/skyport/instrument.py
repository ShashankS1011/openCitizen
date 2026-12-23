"""A suspended navigation globe at the central junction. Opaque, with real openwork."""

from math import cos, sin, tau


def build(m):
    # Recessed swivel to the central skylight rail. The gimbal is above
    # all walking clearance, including the passenger capsule on the step.
    for z, r, h, k in (
        (5.011, 0.282, 0.146, m.slate),
        (4.929, 0.241, 0.054, m.brass),
        (4.851, 0.13, 0.131, m.graphite),
        (4.432, 0.058, 0.857, m.brass),
    ):
        m.drum(0.0, 0.0, z, r, r, h, k, 18)
    q = m.moved(z=3.847)
    q.lathe(
        [
            (-0.395, 0.072),
            (-0.353, 0.178),
            (-0.261, 0.304),
            (-0.109, 0.386),
            (0.108, 0.386),
            (0.278, 0.288),
            (0.369, 0.141),
            (0.391, 0.077),
        ],
        m.cobalt,
        28,
    )
    for i in (-1.0, 1.0):
        q.ring(0.0, 0.0, i * 0.097, 0.41, 0.41, 0.039, 0.027, m.brass, 34)
        q.drum(0.0, 0.0, i * 0.417, 0.123, 0.123, 0.098, m.graphite, 12)
        q.drum(0.0, 0.0, i * 0.469, 0.084, 0.084, 0.057, m.warm, 12)
    q.ring(0.0, 0.0, 0.0, 0.402, 0.402, 0.028, 0.057, m.arc, 34)
    for j in range(5):
        q.moved(yaw=36.0 * j).pitched(90.0).ring(0.0, 0.0, 0.0, 0.41, 0.41, 0.039, 0.031, m.brass, 34)
    for j, (angle, turn, r, trim) in enumerate(
        ((33.0, -16.0, 1.491, m.brass), (-63.0, 25.0, 1.079, m.slate), (71.0, -34.0, 0.701, m.brass))
    ):
        a = q.moved(yaw=turn).pitched(angle)
        a.ring(0.0, 0.0, 0.0, r, r, 0.068, 0.081, trim, 56)
        a.ring(0.0, 0.0, -0.001, r + 0.006, r + 0.006, 0.011, 0.027, m.warm if not j else m.arc, 56)
        a.beam((-r, 0.0, 0.0), (r, 0.0, 0.0), 0.036, m.brass, n=7)
        for sign in (-1.0, 1.0):
            a.drum(sign * (r - 0.031), 0.0, 0.0, 0.079, 0.079, 0.136, m.graphite, 10)
            a.drum(sign * (r - 0.031), 0.0, -0.073, 0.046, 0.046, 0.027, m.jade, 10)
        if j == 0:
            for i in range(48):
                t = tau * i / 48.0
                length = 0.139 if i % 4 == 0 else 0.059
                a.beam(
                    ((r - 0.033) * cos(t), (r - 0.033) * sin(t), 0.0),
                    ((r + length) * cos(t), (r + length) * sin(t), 0.0),
                    0.028,
                    m.brass if i % 4 else m.white,
                    0.045,
                )
    # Preserve the open ring apertures, including to a projectile.
    for angle, turn, r in ((33.0, -16.0, 1.491), (-63.0, 25.0, 1.079), (71.0, -34.0, 0.701)):
        q.moved(yaw=turn).pitched(angle).ring(0.0, 0.0, 0.0, r, r, 0.074, 0.096, -1, 22, True)
    q.drum(0.0, 0.0, 0.0, 0.391, 0.391, 0.763, -1, 12, True)
    m.drum(0.0, 0.0, 4.582, 0.102, 0.102, 0.856, -1, 8, True)
