"""Small hand-operated equipment and lifelines on the outer launch cheeks."""

from __future__ import annotations


from .metal import bend, flank, pin, plate


def rail(m, x, y0, y1):
    beam = m.moved(x, y0)
    d = y1 - y0
    beam.box(0.0, -d * 0.028, -0.038, 0.332, 0.363, 0.262, m.steel, cut=0.039)
    beam.box(0.0, d * 1.028, -0.036, 0.325, 0.368, 0.262, m.steel, cut=0.041)
    for y in (0.0, d):
        beam.box(0.0, y, 0.431, 0.137, 0.133, 0.977, m.graphite, cut=0.021)
        beam.box(0.0, y, 0.116, 0.18, 0.229, 0.249, m.slate, cut=0.04)
        beam.box(0.0, y, 0.871, 0.145, 0.22, 0.139, m.bronze, cut=0.032)
        pin(beam.moved(yaw=180.0).section(), -y, 0.691, 0.073, 0.071)
    beam.box(0.0, d * 0.5, 0.932, 0.128, d + 0.271, 0.101, m.timber, cut=0.047)
    beam.box(0.0, d * 0.5, 0.83, 0.093, d + 0.114, 0.049, m.brass)
    beam.box(0.0, d * 0.5, 0.547, 0.067, d, 0.067, m.steel)
    beam.box(0.0, d * 0.5, 0.427, 0.149, d + 0.151, 1.024, -1, True)


def ring(m):
    # A sprung rescue float rests in an open cradle behind the tiller.
    m.box(0.0, -0.063, -0.122, 0.231, 0.558, 1.401, m.graphite, cut=0.057)
    m.box(0.0, -0.061, 0.421, 0.249, 0.672, 0.229, m.bronze, cut=0.048)
    m.box(0.0, -0.06, -0.716, 0.279, 0.729, 0.286, m.slate, cut=0.049)
    p = m.section()
    p.ring(0.0, 0.0, 0.162, 0.468, 0.468, 0.123, 0.165, m.orange, 32)
    p.ring(0.0, 0.0, 0.069, 0.428, 0.428, 0.053, 0.069, m.brass, 32)
    p.ring(0.0, 0.0, 0.223, 0.417, 0.417, 0.033, 0.051, m.orange, 32)
    for angle in (0.0, 90.0, 180.0, 270.0):
        q = p.moved(yaw=angle)
        q.box(0.413, 0.0, 0.148, 0.157, 0.111, 0.246, m.hull, cut=0.027)
        q.box(0.448, 0.0, 0.277, 0.073, 0.083, 0.04, m.graphite)
    for y in (-0.207, 0.207):
        m.box(0.151, y, -0.495, 0.32, 0.117, 0.114, m.steel)
        m.box(0.291, y, -0.429, 0.074, 0.106, 0.187, m.steel, cut=0.016)


def cable(m):
    """Short spool with clevis and a turn of the tail on its fairlead."""
    m.box(0.0, 0.0, -0.036, 0.656, 1.616, 0.382, m.graphite, cut=0.073)
    m.box(0.0, 0.0, 0.061, 0.775, 1.348, 0.158, m.bronze, cut=0.071)
    m.box(0.0, 0.0, 0.45, 0.675, 0.882, 0.842, -1, True)
    for x in (-0.237, 0.237):
        p = m.section()
        plate(p, [(-0.527, 0.047), (0.527, 0.047), (0.247, 0.812), (-0.253, 0.812)], x - 0.057, x + 0.056, m.steel)
        p.drum(0.0, 0.516, x, 0.364, 0.364, 0.068, m.slate, n=20)
    left = m.moved(yaw=180.0).section()
    pin(left, 0.0, 0.516, 0.306, 0.172)
    left.beam((0.0, 0.516, 0.354), (0.21, 0.703, 0.355), 0.073, m.graphite, n=8)
    left.drum(0.21, 0.703, 0.423, 0.044, 0.044, 0.206, m.timber, n=10)
    drum = m.section()
    drum.drum(0.0, 0.516, 0.0, 0.231, 0.231, 0.469, m.graphite, n=18)
    for i in range(6):
        drum.drum(0.0, 0.516, -0.161 + 0.064 * i, 0.291, 0.291, 0.061, m.timber, n=20)
    # Coil runs out to the fairlead. Stand-off keeps the cable off the walkway.
    bend(
        m,
        [
            (0.124, 0.066, 0.777),
            (0.102, 0.241, 0.669),
            (0.102, 0.40, 0.462),
            (0.077, 0.578, 0.305),
            (0.143, 0.729, 0.253),
            (0.376, 0.782, 0.176),
            (0.461, 0.815, 0.085),
            (0.472, 0.806, -0.094),
            (0.279, 0.772, -0.16),
        ],
        0.061,
        0.061,
        m.timber,
        along=(0, 1.0, 1.0),
        sides=7,
    )
    m.box(0.037, 0.607, 0.156, 0.39, 0.131, 0.089, m.steel)
    for x in (-0.112, 0.191):
        m.drum(x, 0.612, 0.241, 0.054, 0.054, 0.231, m.steel, n=10)


def dress(m):
    # Keep an opening in the lee rail, and the full end face free.
    for cheek in flank(m):
        rail(cheek, 3.536, -8.114, -7.279)
        rail(cheek, 3.536, -13.488, -12.74)
    rail(m, 3.517, -12.004, -8.727)
    cable(m.moved(3.932, -9.821))
    left = m.moved(side=-1.0)
    rail(left, 3.562, -11.894, -10.347)
    ring(left.moved(3.823, -11.139, 0.858, yaw=180.0))
