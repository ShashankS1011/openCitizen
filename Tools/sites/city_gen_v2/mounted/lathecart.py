"""A travelling rewind shop. A weathered motor on an open copper service jig."""

from ..nightlane.metal import cubic, louvres
from .bench import pin, screw, turn


def caster(q):
    p = q.elevation(z=0.119)
    p.ring(0.0, 0.0, 0.0, 0.119, 0.119, 0.059, 0.098, q.tire, 20)
    p.drum(0.0, 0.0, 0.0, 0.079, 0.079, 0.109, q.steel, 16)
    for s in (-1.0, 1.0):
        p.box(0.0, 0.083, 0.071 * s, 0.091, 0.223, 0.036, q.cobalt, cut=0.021)
    p.drum(0.0, 0.0, 0.083, 0.036, 0.036, 0.045, q.graphite, 8)
    screw(p.moved(z=0.094), 0.022)
    q.drum(0.0, 0.0, 0.299, 0.087, 0.087, 0.044, q.steel, 10)


def motor(p):
    # A service stand clamps the rear boss. Tip the winding up to the
    # mechanic, leaving clear daylight through the stator.
    for s in (-1.0, 1.0):
        a = p.moved(0.221 * s)
        a.box(0.0, 0.0, 0.147, 0.063, 0.282, 0.289, p.steel, cut=0.018)
        a.box(0.0, 0.0, 0.034, 0.152, 0.347, 0.074, p.graphite, cut=0.023)
        a.box(0.0, 0.0, 0.283, 0.094, 0.143, 0.091, p.orange, cut=0.009)
    p.box(0.0, 0.0, 0.044, 0.624, 0.394, 0.091, p.tire, cut=0.035)
    q = p.moved(z=0.378).pitched(18.0).elevation()
    turn(q, [(-0.182, 0.122), (-0.167, 0.237), (-0.076, 0.266), (0.087, 0.266), (0.091, 0.172)], p.cobalt, 26)
    for j in range(4):
        q.ring(0.0, 0.0, -0.083 + j * 0.046, 0.286, 0.286, 0.049, 0.021, p.steel if not j else p.graphite, 26)
    q.ring(0.0, 0.0, 0.111, 0.315, 0.315, 0.044, 0.073, p.slate, 28)
    q.ring(0.0, 0.0, 0.111, 0.302, 0.302, 0.044, 0.074, p.orange, 28)
    q.ring(0.0, 0.0, 0.133, 0.189, 0.189, 0.027, 0.146, p.tire, 24)
    for i in range(12):
        a = q.moved(yaw=30.0 * i)
        a.box(0.0, 0.224, 0.137, 0.093, 0.093, 0.166, p.bronze, cut=0.014)
        for j in range(4):
            y = 0.194 + j * 0.019
            a.box(0.0, y, 0.163, 0.103, 0.013, 0.152, p.brass, cut=0.006)
        if i % 2 == 1:
            screw(a.moved(0.0, 0.286, 0.153), 0.018)
    q.ring(0.0, 0.0, 0.211, 0.197, 0.197, 0.022, 0.029, p.steel, 24)
    for i in range(4):
        a = q.moved(yaw=90.0 * i)
        a.box(0.0, 0.129, -0.131, 0.046, 0.169, 0.056, p.slate, cut=0.019)
    q.drum(0.0, 0.0, -0.117, 0.106, 0.106, 0.134, p.steel, 15)
    q.drum(0.0, 0.0, 0.018, 0.044, 0.044, 0.296, p.bronze, 11)
    q.drum(0.0, 0.0, 0.171, 0.036, 0.036, 0.046, p.steel, 11)
    # The enamelled winding tail is caught by a bright screw terminal.
    p.cable(
        cubic(
            (-0.214, -0.183, 0.5), (-0.517, -0.132, 0.409), (-0.291, 0.321, 0.17), (-0.443, 0.151, 0.024), 12
        ),
        0.023,
        p.orange,
        6,
    )


def build(m):
    q = m.moved(0.0, -0.732, yaw=-3.0)
    for s in (-1.0, 1.0):
        for t in (-1.0, 1.0):
            p = q.moved(0.496 * s, 0.247 * t)
            caster(p.moved(yaw=12.0 * s + 21.0 * t))
            p.box(0.0, 0.0, 0.577, 0.107, 0.108, 0.581, m.graphite, cut=0.022)
    q.box(0.0, 0.0, 0.323, 1.295, 0.783, 0.107, m.cobalt, cut=0.063)
    q.box(0.0, 0.0, 0.669, 1.132, 0.671, 0.398, m.slate, cut=0.051)
    q.solid(0.0, 0.0, 0.443, 1.221, 0.692, 0.886)
    for j in range(3):
        p = q.elevation(-0.127, -0.331, 0.523 + j * 0.124)
        p.plate(0.778, 0.112, 0.072, m.graphite, 0.027)
        p.box(-0.104, 0.0, 0.081, 0.331, 0.053, 0.039, m.steel, cut=0.014)
        p.box(0.273, 0.0, 0.074, 0.124, 0.041, 0.021, m.orange)
    p = q.elevation(0.397, -0.328, 0.666)
    louvres(p, 0.214, 0.341, m.steel, count=8, depth=0.089)
    q.box(0.0, 0.0, 0.878, 1.322, 0.794, 0.106, m.tire, cut=0.047)
    q.box(0.0, 0.0, 0.944, 1.277, 0.743, 0.044, m.steel, cut=0.039)
    q.rim(0.0, 0.0, 0.898, 1.342, 0.797, 0.031, 0.051, 0.039, m.orange)
    motor(q.moved(0.078, 0.021, 0.967, yaw=8.0))
    q.solid(0.067, 0.0, 1.247, 0.589, 0.383, 0.722)
    # Magnet strip under the tray with drivers and a hanging wire gauge.
    pin(q.elevation(0.317, -0.393, 0.513), 0.052)
    for i in range(4):
        p = q.moved(0.179 + i * 0.083, -0.409, 0.704)
        p.drum(0.0, 0.0, 0.094, 0.031, 0.031, 0.152, m.graphite if i % 2 else m.orange, 11)
        p.drum(0.0, 0.0, -0.083, 0.012, 0.012, 0.235, m.steel, 8)
        p.box(0.0, 0.027, 0.062, 0.029, 0.101, 0.037, m.bronze, cut=0.009)
    # Extend two square-jointed work arms from the left upright.
    p = q.moved(-0.523, 0.216, 0.0)
    p.box(0.0, 0.0, 1.277, 0.073, 0.121, 0.889, m.graphite, cut=0.018)
    p.beam((0.0, 0.0, 1.476), (0.282, -0.097, 1.838), 0.079, m.cobalt)
    p.beam((0.282, -0.097, 1.838), (0.712, -0.302, 1.774), 0.061, m.steel)
    for x, y, z in ((0.0, 0.0, 1.476), (0.282, -0.097, 1.838), (0.712, -0.302, 1.774)):
        a = p.elevation(x, y, z)
        a.drum(0.0, 0.0, 0.0, 0.065, 0.065, 0.127, m.bronze, 11)
        pin(a.moved(z=0.057), 0.054)
    p.box(0.739, -0.309, 1.733, 0.379, 0.194, 0.081, m.graphite, cut=0.046)
    p.box(0.739, -0.309, 1.688, 0.316, 0.114, 0.027, m.arc, cut=0.021)
    p.cable(
        cubic((0.0, 0.0, 0.943), (-0.171, 0.117, 1.679), (0.167, -0.253, 1.819), (0.268, -0.096, 1.819), 15)
        + [(0.718, -0.305, 1.802)],
        0.024,
        m.tire,
        7,
    )
    # Measurement head and test probes to the left of the open motor.
    p = q.moved(-0.423, -0.103, 0.955, yaw=-7.0)
    p.box(0.0, 0.0, 0.198, 0.282, 0.341, 0.399, m.cobalt, cut=0.043)
    f = p.elevation(0.0, -0.163, 0.219)
    f.plate(0.264, 0.334, 0.042, m.slate, 0.044)
    f.box(0.0, 0.071, 0.039, 0.201, 0.114, 0.051, m.tire, cut=0.021)
    for i in range(6):
        f.box(
            (i - 2.5) * 0.026,
            0.047 + i * 0.007,
            0.064,
            0.017,
            0.033 + 0.009 * i,
            0.011,
            m.jade if i < 4 else m.honey,
        )
    for i in (-1.0, 1.0):
        x = i * 0.066
        f.drum(x, -0.077, 0.049, 0.041, 0.041, 0.059, m.steel, 10)
        f.drum(x, -0.077, 0.078, 0.024, 0.024, 0.033, m.graphite, 9)
        p.cable(
            cubic(
                (x, -0.249, 0.144),
                (x, -0.447, -0.12),
                (0.337, -0.316, 0.0),
                (0.333, -0.208, 0.114 + i * 0.064),
                15,
            ),
            0.021,
            m.red if i == 1 else m.tire,
            6,
        )
    # The two probes rest in separate ceramic jaws of a sprung holder.
    p.box(0.364, -0.168, 0.104, 0.093, 0.094, 0.211, m.slate, cut=0.019)
    for j in (-1.0, 1.0):
        p.beam((0.315, -0.224, 0.114 + j * 0.064), (0.383, -0.161, 0.114 + j * 0.064), 0.049, m.bronze, n=7)
        p.box(0.356, -0.189, 0.117 + j * 0.064, 0.053, 0.046, 0.062, m.graphite)
    # Spare terminals and the last turn of the wound brass wire.
    a = q.moved(0.521, 0.031, 0.967)
    a.drum(0.0, 0.0, 0.129, 0.121, 0.121, 0.261, m.bronze, 15)
    for z in (0.011, 0.249):
        a.drum(0.0, 0.0, z, 0.143, 0.143, 0.027, m.graphite, 16)
    for i in range(12):
        a.ring(0.0, 0.0, 0.043 + i * 0.016, 0.129, 0.129, 0.016, 0.009, m.brass, 17)
    for j in range(4):
        q.ring(0.206 + j * 0.089, -0.294, 0.991, 0.038, 0.038, 0.017, 0.054, m.tire if j % 2 else m.steel, 10)
