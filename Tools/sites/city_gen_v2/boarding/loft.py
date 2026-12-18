"""The open work cove with a half-finished winch or an instrument repair."""

from math import sin
from .craft import hand, wire, pad, wheel, drawer, spot, GLOW, MIST
from .cabins import library
from .kitchen import cup
from .plan import PITCH


def linkage(p, night):
    """A salvaged boat's cable guide on the working mat."""
    slot = p.blue if night else p.orange
    p.box(0.0, 0.0, 0.017, 0.938, 0.583, 0.039, p.cobalt, cut=0.051)
    q = p.moved(-0.111, 0.016, 0.031, yaw=-19.0)
    pad(q, 0.571, 0.342, 0.094, p.slate, 0.034)
    for i in (-1.0, 1.0):
        f = q.moved(i * 0.199)
        f.box(0.0, 0.0, 0.177, 0.064, 0.289, 0.268, p.tire, cut=0.022)
        f.section(z=0.308).drum(0.0, 0.0, 0.0, 0.126, 0.126, 0.053, slot, 10)
    f = q.section(z=0.311)
    f.drum(0.0, 0.0, 0.0, 0.069, 0.069, 0.591, p.bronze, 10)
    for i in range(7):
        f.drum(0.0, 0.0, (i - 3) * 0.046, 0.103, 0.103, 0.033, p.steel if i % 3 else p.wood, 11)
    wheel(f.moved(z=0.298), 0.119)
    q.cable(
        [
            (-0.083, 0.0, 0.321),
            (-0.081, -0.151, 0.316),
            (-0.047, -0.268, 0.067),
            (0.199, -0.213, 0.016),
            (0.443, -0.132, 0.006),
        ],
        0.021,
        p.tire,
        6,
    )
    # Loosened cap and three keyed fasteners.
    g = p.moved(0.31, 0.14, 0.051)
    g.ring(0.0, 0.0, 0.0, 0.121, 0.121, 0.027, 0.048, p.steel, 10)
    for j in range(3):
        f = p.moved(0.302 + 0.046 * j, -0.121 + 0.033 * sin(2.0 * j), 0.034)
        f.drum(0.0, 0.0, 0.017, 0.023, 0.023, 0.039, p.bronze, 6)


def scope(p, night):
    # Two brass focus barrels and an observation hood on opposing gimbals.
    pad(p, 0.533, 0.387, 0.089, p.graphite)
    p.drum(0.0, 0.0, 0.17, 0.079, 0.079, 0.257, p.steel, 9)
    q = p.moved(z=0.377, yaw=-31.0).pitched(16.0)
    f = q.elevation()
    for i in range(3):
        a = f.moved(x=(i - 1) * 0.168)
        a.drum(0.0, 0.0, 0.0, 0.081, 0.081, 0.36, p.slate, 9)
        a.ring(0.0, 0.0, 0.181, 0.081, 0.081, 0.017, 0.094, p.bronze, 9)
        a.drum(0.0, 0.0, 0.187, 0.063, 0.063, 0.063, p.blue if i else p.tire, 9)
        a.drum(0.0, 0.0, -0.166, 0.089, 0.089, 0.073, p.bronze, 9)
    q.box(0.0, 0.0, 0.0, 0.597, 0.131, 0.131, p.bronze, cut=0.036)
    q.box(0.0, 0.0, 0.084, 0.572, 0.208, 0.091, p.tire, cut=0.038)
    f.box(0.0, 0.071, 0.067, 0.513, 0.067, 0.091, p.orange)


def monitor(p, night):
    # Readouts use real relief and a projecting arm instead of an image.
    p.box(0.0, 0.016, 0.187, 0.191, 0.248, 0.383, p.bronze, cut=0.041)
    p.box(0.0, 0.01, 0.034, 0.484, 0.349, 0.068, p.tire, cut=0.049)
    f = p.elevation(y=-0.065, z=0.429).pitched(-7.0)
    f.plate(0.917, 0.594, 0.121, p.slate, 0.116, 0.043, n=3)
    f.moved(z=0.083).plate(0.822, 0.533, 0.069, p.tire, 0.081, n=2)
    for i in range(10):
        height = 0.163 + 0.094 * sin(i * 0.951 + 0.73)
        f.box(
            -0.281 + i * 0.048, -0.129 + height * 0.5, 0.153, 0.027, height, 0.012, p.blue if i % 3 else p.arc
        )
    for j in range(2):
        f.box(0.241, 0.147 - 0.107 * j, 0.149, 0.18, 0.046, 0.018, p.honey if j else p.steel)
    f.drum(0.23, -0.094, 0.157, 0.073, 0.073, 0.017, p.blue, 10)
    f.ring(0.23, -0.094, 0.167, 0.059, 0.059, 0.014, 0.014, p.arc, 12)


def bench(q, night):
    panel, wood, tint, wick = hand(q, night)
    q.box(0.0, -0.507, 0.938, 2.481, 1.097, 0.147, wood, cut=0.049)
    q.solid(0.0, -0.47, 0.469, 2.427, 1.064, 0.971)
    q.box(0.0, 0.0, 1.979, 2.482, 0.181, 3.993, q.graphite)
    for sign in (-1.0, 1.0):
        f = q.moved(sign * 0.938, -0.513)
        f.box(0.0, 0.0, 0.456, 0.606, 0.986, 0.879, q.slate, cut=0.029)
        for j in range(3):
            drawer(f.elevation(0.0, -0.489, 0.181 + j * 0.26), 0.523, 0.213, panel, 0.22)
    f = q.moved(z=1.01)
    monitor(f.moved(0.518, -0.302, yaw=-9.0), night)
    if night:
        scope(f.moved(-0.644, -0.612, yaw=21.0), night)
    else:
        linkage(f.moved(-0.524, -0.519), night)
    cup(f.moved(0.963, -0.63, yaw=-31.0), q.orange)
    # Folded quadrant keyboard and coiled cable.
    g = f.moved(0.423, -0.818, yaw=-7.0)
    pad(g, 0.668, 0.274, 0.029, q.slate, 0.023)
    for i in range(6):
        g.box(-0.271 + i * 0.09, 0.0, 0.041, 0.066, 0.161, 0.033, q.tire)
    g.box(0.248, 0.0, 0.039, 0.093, 0.187, 0.038, q.blue)
    wire(q, (0.912, -0.242, 1.029), (1.103, -0.138, 2.391), (-0.17, -0.124, -0.167), q.tire)
    for j in range(6):
        a = q.elevation((j - 2.5) * 0.376, -0.096, 1.972)
        a.plate(0.348, 1.647, 0.041, wood, 0.086, n=1)
        for k in range(4):
            a.box(0.0, 0.597 - k * 0.248, 0.043, 0.288, 0.023, 0.031, q.bronze)
    for i in range(4):
        q.drum(-0.946 + 0.247 * i, -0.189, 1.886, 0.039, 0.039, 0.432 + 0.086 * sin(i * 0.816), q.steel, 8)
        q.box(-0.946 + 0.247 * i, -0.151, 2.001, 0.179, 0.124, 0.094, tint, cut=0.036)
        q.drum(-0.946 + 0.247 * i, -0.187, 1.694, 0.067, 0.067, 0.131, q.tire, 8)
    q.box(0.0, -0.286, 2.394, 2.229, 0.531, 0.101, q.bronze, cut=0.021)
    q.box(0.0, -0.496, 2.364, 1.624, 0.131, 0.066, q.warm)
    library(q.moved(0.0, -0.329, 2.441), 3 if night else 2)
    q.box(0.0, -0.263, 3.149, 2.422, 0.654, 0.428, panel, cut=0.047)
    q.box(0.0, -0.587, 3.154, 1.963, 0.139, 0.216, q.slate, cut=0.039)
    for i in range(13):
        q.box((i - 6) * 0.138, -0.663, 3.149, 0.037, 0.044, 0.154, q.tire)
    # Swing work light with a real aimed emitting fixture.
    g = q.moved(-1.017, -0.219, 2.014)
    g.drum(0.0, 0.0, 0.133, 0.067, 0.067, 0.411, q.bronze, 8)
    g.beam((0.0, 0.0, 0.0), (0.189, -0.619, 0.164), 0.089, panel)
    g.beam((0.187, -0.619, 0.164), (0.458, -0.621, 0.04), 0.071, q.slate)
    g.box(0.472, -0.619, 0.032, 0.519, 0.263, 0.167, q.tire, cut=0.069)
    g.box(0.472, -0.619, -0.031, 0.436, 0.194, 0.086, q.white, cut=0.047)
    spot(g, "task", (0.473, -0.621, -0.14), (0.321, 0.157), 482, 2.93, MIST if night else GLOW)
    # Cushioned stool nests under the worktop. Its back remains usable.
    s = q.moved(0.151, -1.002, yaw=17.0)
    s.drum(0.0, 0.0, 0.031, 0.269, 0.269, 0.069, q.slate, 10)
    s.drum(0.0, 0.0, 0.277, 0.046, 0.046, 0.511, q.steel, 9)
    s.drum(0.0, 0.0, 0.477, 0.283, 0.283, 0.116, wood, 12)
    s.drum(0.0, 0.0, 0.569, 0.29, 0.29, 0.119, q.hide, 13)
    s.solid(0.0, 0.0, 0.322, 0.496, 0.496, 0.634, cut=0.098)


def build(m, night):
    q = m.moved(side=-1.0 if night else 1.0)
    bench(q.moved(5.667, 6.913, PITCH, yaw=-90.0), night)
