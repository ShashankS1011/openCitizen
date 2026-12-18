"""Harbour crew's return cart with a slung breather, line and inspection float."""

from math import sin, cos
from ..nightlane.metal import cubic
from .bench import arc, foot, pin, turn
from .sewn import runner


def wheel(q):
    p = q.section(z=0.167)
    turn(
        p,
        [(-0.059, 0.114), (-0.061, 0.149), (-0.037, 0.167), (0.037, 0.167), (0.061, 0.149), (0.059, 0.114)],
        q.tire,
        20,
    )
    p.drum(0.0, 0.0, 0.0, 0.129, 0.129, 0.081, q.graphite, 13)
    p.drum(0.0, 0.0, 0.0, 0.084, 0.084, 0.147, q.bronze, 12)
    for i in (-1.0, 1.0):
        a = p.moved(z=i * 0.075).pitched(90.0 - i * 90.0)
        pin(a, 0.078)
        for j in range(6):
            a.moved(yaw=j * 60.0 + 15.0).box(0.071, 0.0, -0.021, 0.099, 0.033, 0.054, q.steel, cut=0.012)


def bottle(q, shade):
    q.lathe(
        [(-0.007, 0.099), (0.061, 0.122), (0.821, 0.119), (0.866, 0.108), (0.937, 0.061), (0.948, 0.037)],
        shade,
        15,
    )
    for z in (0.043, 0.634):
        q.ring(0.0, 0.0, z, 0.129, 0.129, 0.029, 0.059, q.graphite, 15)
    q.ring(0.0, 0.0, 0.826, 0.125, 0.125, 0.031, 0.071, q.enamel, 15)
    q.drum(0.0, 0.0, 0.966, 0.061, 0.061, 0.076, q.brass, 11)
    q.drum(0.0, 0.0, 1.027, 0.036, 0.036, 0.083, q.steel, 11)
    q.drum(0.0, 0.0, 1.067, 0.067, 0.067, 0.029, q.red, 12)
    q.elevation(y=-0.041, z=0.967).drum(0.0, 0.0, 0.0, 0.041, 0.041, 0.094, q.bronze, 9)


def mask(q):
    # Hinged faceplate standing slightly proud of the hand spun shell.
    q.lathe(
        [
            (-0.211, 0.161),
            (-0.177, 0.223),
            (-0.111, 0.255),
            (0.054, 0.26),
            (0.148, 0.237),
            (0.226, 0.153),
            (0.246, 0.073),
            (0.247, 0.023),
        ],
        q.bronze,
        20,
    )
    q.ring(0.0, 0.0, -0.183, 0.242, 0.242, 0.026, 0.051, q.brass, 18)
    front = q.elevation(0.0, -0.182, 0.01)
    front.plate(0.501, 0.353, 0.071, q.graphite, 0.141, n=4)
    front.moved(z=0.058).plate(0.456, 0.302, 0.047, q.brass, 0.141, n=5)
    front.moved(z=0.093).plate(0.394, 0.239, 0.042, q.blue, 0.113, n=5)
    front.moved(z=0.129).plate(0.367, 0.211, 0.026, q.tire, 0.099, n=5)
    # One jade sight and a separate red telltale, both under the peak.
    front.box(-0.013, 0.116, 0.089, 0.243, 0.082, 0.183, q.bronze, cut=0.036)
    front.box(-0.05, 0.119, 0.18, 0.111, 0.043, 0.017, q.jade, cut=0.016)
    front.box(0.041, 0.116, 0.18, 0.031, 0.039, 0.017, q.red)
    for i in (-1.0, 1.0):
        p = q.moved(0.231 * i, 0.0, 0.032, yaw=i * 90.0).elevation()
        p.drum(0.0, 0.0, 0.044, 0.101, 0.101, 0.112, q.graphite, 14)
        p.ring(0.0, 0.0, 0.111, 0.091, 0.091, 0.023, 0.039, q.steel, 14)
        p.drum(0.0, 0.0, 0.091, 0.061, 0.061, 0.061, q.bronze, 11)
        pin(p.moved(z=0.119), 0.094)
        # Flexible section from each connector clipped back at the waist.
        hose = cubic(
            (0.241 * i, -0.024, -0.014),
            (0.409 * i, -0.166, -0.121),
            (0.223 * i, -0.294, -0.487),
            (0.221 * i, -0.119, -0.569),
            19,
        )
        q.cable(hose, 0.053, q.tire, 8)
        for j in range(0, 18, 2):
            q.beam(hose[j], hose[j + 1], 0.068, q.steel if j in (2, 16) else q.graphite, n=8)
    f = front.moved(0.0, -0.146, 0.054).pitched(-9.0)
    f.drum(0.0, 0.0, 0.059, 0.094, 0.094, 0.119, q.graphite, 14)
    f.drum(0.0, 0.0, 0.111, 0.086, 0.086, 0.049, q.blue, 14)
    f.ring(0.0, 0.0, 0.137, 0.091, 0.091, 0.019, 0.023, q.brass, 14)
    for x in (-0.035, 0.0, 0.035):
        f.box(x, 0.0, 0.137, 0.017, 0.087, 0.021, q.tire)


def breather(q):
    # Apron and shoulder rig over a waterproofed body bag. The broad yoke,
    # brass clips and regulator are visible under the faceplate from below.
    q.taper(
        0.0,
        0.0,
        0.0,
        0.497,
        0.313,
        0.091,
        [(0.0, 0.053), (0.077, 0.0), (0.399, 0.0), (0.531, 0.039)],
        q.blue,
        n=3,
    )
    q.box(0.0, -0.143, 0.176, 0.456, 0.116, 0.254, q.cobalt, cut=0.043, segments=2)
    q.box(0.0, -0.176, 0.288, 0.489, 0.086, 0.116, q.blue, cut=0.036)
    for i in (-1.0, 1.0):
        p = q.moved(x=i * 0.131)
        p.box(0.0, -0.157, 0.278, 0.066, 0.158, 0.526, q.tire, cut=0.019)
        p.box(0.0, -0.226, 0.208, 0.095, 0.047, 0.126, q.brass, cut=0.018)
        p.box(0.0, -0.25, 0.196, 0.048, 0.021, 0.056, q.graphite)
        p.box(i * 0.092, -0.123, 0.19, 0.069, 0.119, 0.081, q.bronze, cut=0.021)
    q.lathe([(0.437, 0.161), (0.489, 0.234), (0.547, 0.238), (0.572, 0.151)], q.graphite, 17)
    q.ring(0.0, 0.0, 0.529, 0.239, 0.239, 0.027, 0.044, q.enamel, 18)
    mask(q.moved(z=0.736, yaw=-9.0))


def marker(q):
    # An inflatable marker with tied grab line, fabric tabs and one repair.
    for j in range(4):
        p = q.moved(yaw=90.0 * j)
        arc(p, -18.0, 51.0, 0.273, 0.127, p.red, 10)
        arc(p, 49.0, 74.0, 0.273, 0.132, p.enamel, 6)
        arc(p, -12.0, 61.0, 0.357, 0.022, p.bronze, 12)
        for stop in (-11.0, 59.0):
            p.moved(yaw=stop).box(0.321, 0.0, 0.0, 0.101, 0.039, 0.059, p.graphite, cut=0.017)
    q.moved(yaw=-39.0).box(0.277, 0.0, 0.051, 0.089, 0.084, 0.039, q.blue, cut=0.018)
    arc(q, -62.0, 111.0, 0.271, 0.017, q.bronze, 21, z=0.064)


def build(m):
    q = m.moved(-0.036, -0.719, 0.0, yaw=-2.7)
    # Low load platform with just two wheels, scuffed skids deployed forward.
    q.box(0.0, 0.0, 0.276, 1.354, 0.744, 0.099, m.graphite, cut=0.057)
    q.box(0.0, 0.0, 0.328, 1.335, 0.718, 0.039, m.woodgrain, cut=0.053)
    q.rim(0.0, 0.0, 0.272, 1.391, 0.774, 0.051, 0.063, 0.047, m.bronze)
    q.solid(0.0, 0.0, 0.483, 1.322, 0.693, 0.966)
    q.beam((-0.734, 0.173, 0.167), (0.729, 0.173, 0.167), 0.092, m.steel, n=8)
    for sign in (-1.0, 1.0):
        p = q.moved(0.591 * sign)
        wheel(p.moved(x=0.127 * sign, y=0.173))
        foot(p.moved(y=-0.271), 0.089)
        p.box(0.0, -0.271, 0.161, 0.107, 0.127, 0.211, m.graphite, cut=0.024)
        p.beam((0.0, 0.213, 0.167), (0.0, 0.236, 1.854), 0.067, m.blue, n=8)
        p.beam((0.0, -0.303, 0.248), (0.0, 0.227, 0.939), 0.039, m.bronze, n=7)
        for z in (0.211, 0.802, 1.629):
            p.box(0.0, 0.223, z, 0.123, 0.123, 0.117, m.graphite, cut=0.031)
            pin(p.elevation(0.0, 0.169, z), 0.063)
        p.box(0.0, 0.256, 1.828, 0.116, 0.126, 0.158, m.steel, cut=0.034)
    q.beam((-0.62, 0.246, 1.824), (0.626, 0.246, 1.824), 0.067, m.steel, n=9)
    q.beam((-0.363, 0.246, 1.824), (0.253, 0.246, 1.824), 0.094, m.tire, n=10)
    q.beam((-0.636, 0.219, 0.966), (0.635, 0.219, 0.966), 0.096, m.blue, n=8)
    q.solid(0.0, 0.207, 1.359, 1.241, 0.092, 0.898)
    # The display harness is turned on a short stand beside the cylinder pair.
    a = q.moved(-0.279, -0.001, 0.35, yaw=6.0)
    a.box(0.0, 0.0, 0.091, 0.564, 0.541, 0.193, m.graphite, cut=0.037)
    a.box(0.0, 0.0, 0.173, 0.592, 0.559, 0.061, m.steel, cut=0.043)
    runner(a.moved(-0.093, -0.293, 0.204), 0.321, 0.503, 0.237, m.cobalt, m.enamel, -0.061)
    breather(a.moved(z=0.201))
    q.solid(-0.274, -0.064, 1.213, 0.489, 0.528, 0.547)
    for j in range(2):
        b = q.moved(0.171 + 0.261 * j, 0.072, 0.346, yaw=-4.0 + 17.0 * j)
        bottle(b, m.blue if j else m.enamel)
    # Hinged hook and an airborne locator on the taller post.
    q.beam((0.46, 0.241, 1.724), (0.347, -0.172, 1.724), 0.049, m.steel, n=8)
    q.beam((0.344, -0.168, 1.741), (0.319, -0.197, 1.494), 0.037, m.bronze, n=7)
    arc(q.elevation(0.336, -0.193, 1.513), 163.0, 365.0, 0.064, 0.031, m.brass, 13, ry=0.081)
    marker(q.elevation(0.315, -0.211, 1.217).moved(yaw=21.0))
    q.solid(0.331, -0.086, 1.249, 0.541, 0.343, 0.624)
    p = q.moved(0.591, 0.25, 1.889)
    p.drum(0.0, 0.0, 0.024, 0.079, 0.079, 0.072, m.brass, 11)
    p.lathe([(0.047, 0.071), (0.154, 0.067), (0.185, 0.053), (0.189, 0.036)], m.honey, 11)
    p.drum(0.0, 0.0, 0.178, 0.059, 0.059, 0.039, m.graphite, 10)
    for sign in (-1.0, 1.0):
        p.beam((0.062 * sign, 0.0, 0.042), (0.056 * sign, 0.0, 0.184), 0.018, m.bronze, n=5)
    # A coil of thick harbour line caught against the toe board. One end
    # comes loose, sags down in front of the board and returns to its cleat.
    p = q.moved(0.318, -0.21, 0.339, yaw=9.0)
    p.box(0.0, 0.0, 0.081, 0.609, 0.349, 0.173, m.blue, cut=0.067)
    p.box(0.0, 0.0, 0.151, 0.638, 0.379, 0.059, m.steel, cut=0.054)
    for i in range(6):
        a = p.moved(0.011 * sin(i), 0.007 * cos(1.41 * i), 0.198 + i * 0.037, yaw=8.0 * sin(1.16 * i))
        a.ring(0.0, 0.0, 0.0, 0.288, 0.154, 0.07, 0.042, m.bronze if i % 2 else m.brass, 17)
    for s in (-1.0, 1.0):
        p.box(0.172 * s, 0.0, 0.269, 0.061, 0.329, 0.279, m.tire, cut=0.02)
        p.box(0.172 * s, -0.158, 0.283, 0.079, 0.059, 0.091, m.steel, cut=0.013)
    q.box(0.417, -0.382, 0.297, 0.194, 0.083, 0.084, m.graphite, cut=0.024)
    q.cable(
        cubic(
            (0.485, -0.301, 0.712), (0.256, -0.527, 0.658), (0.609, -0.449, 0.396), (0.459, -0.377, 0.298), 16
        ),
        0.041,
        m.brass,
        8,
    )
