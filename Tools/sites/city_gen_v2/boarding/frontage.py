"""Clothesline windows and insulated doors facing a common lane."""

from math import cos
from .plan import PITCH
from .textiles import herb, hanging, canopy
from .craft import hand, button, wheel, purse, wire, lantern


def door(q, night, high):
    panel, joinery, tint, wick = hand(q, night)
    # The door leaf slides into the recessed wide pocket. The opening
    # between the bumper faces remains two metres wide to shoulder height.
    for side in (-1.0, 1.0):
        p = q.moved(1.231 * side)
        p.box(0.0, 0.713, 1.724, 0.286, 0.973, 3.401, q.graphite, True, cut=0.033)
        p.box(0.003 * side, 0.451, 1.789, 0.318, 0.633, 3.516, panel, cut=0.038)
        p.box(0.0, 0.179, 1.829, 0.221, 0.142, 3.376, q.bronze, cut=0.051)
        p.box(0.0, 0.132, 1.892, 0.139, 0.089, 3.207, q.tire, cut=0.021)
        for z in (0.493, 2.37, 3.253):
            p.box(0.0, 0.161, z, 0.287, 0.21, 0.143, joinery, cut=0.026)
            p.box(0.0, 0.059, z, 0.091, 0.03, 0.069, q.brass)
        p.box(0.0, 0.107, 1.883, 0.041, 0.051, 0.637, q.warm, cut=0.014)
        p.box(-0.141 * side, 0.692, 1.838, 0.084, 0.081, 3.409, q.bronze, cut=0.023)
        p.box(-0.104 * side, 0.584, 0.374, 0.223, 0.621, 0.683, q.tire, cut=0.056)
        p.beam((-0.11 * side, 0.181, 2.946), (-0.473 * side, 0.178, 3.245), 0.147, q.slate)
    q.box(0.0, 0.807, 3.347, 2.573, 0.802, 0.474, q.slate, True, cut=0.059)
    q.box(0.0, 0.468, 3.291, 2.566, 0.669, 0.314, joinery, cut=0.056)
    q.box(0.0, 0.17, 3.197, 2.391, 0.236, 0.153, q.graphite, cut=0.036)
    q.box(0.0, 0.639, 3.076, 1.694, 0.387, 0.1, q.bronze, cut=0.073)
    q.box(0.0, 0.641, 3.031, 1.418, 0.146, 0.067, q.warm, cut=0.034)
    q.box(0.0, 0.906, 3.771, 2.609, 0.514, 0.548, q.graphite)
    for i in range(11):
        f = q.moved((i - 5) * 0.206, 0.681, 3.737)
        f.box(0.0, 0.0, 0.0, 0.137, 0.23, 0.431, q.bronze, cut=0.034)
        f.box(0.0, -0.093, 0.0, 0.044, 0.079, 0.326, wick if i == 4 else q.tire)
    p = q.elevation(0.0, 0.561, 4.049)
    p.plate(2.716, 0.24, 0.316, q.slate, 0.061, 0.041, n=1)
    p.box(0.0, 0.0, 0.309, 1.676, 0.074, 0.044, tint, cut=0.016)
    for sign in (-1.0, 1.0):
        # Cable glands, floor shoes and a mechanical door reader.
        f = q.moved(1.242 * sign, 0.597)
        f.box(0.0, 0.014, 0.124, 0.433, 0.946, 0.204, q.slate, cut=0.041)
        f.box(0.0, 0.0, 0.231, 0.317, 0.713, 0.074, q.brass, cut=0.031)
        f.box(0.0, -0.117, 1.374, 0.362, 0.542, 0.397, q.bronze, cut=0.049)
        p = f.elevation(0.0, -0.374, 1.357)
        p.plate(0.273, 0.299, 0.074, q.tire, 0.043, 0.017)
        p.drum(0.0, 0.034, 0.071, 0.097, 0.097, 0.049, q.steel, 10)
        p.drum(0.0, 0.034, 0.093, 0.051, 0.051, 0.031, q.jade if sign < 0 else wick, 9)
    # Flexible tube terminates inside the switchboard and canopy receipt.
    wire(q, (-0.791, 0.226, 3.879), (-1.531, 0.313, 3.791), (-0.123, 0.083, 0.631), q.tire, 0.067)
    wire(q, (1.116, 0.127, 3.258), (1.21, 0.39, 4.269), (-0.427, 0.094, 0.211), q.bronze, 0.069)
    g = q.moved(1.584, 0.427, 3.727)
    g.box(0.0, 0.111, 0.188, 0.182, 0.747, 0.191, q.slate)
    lantern(
        g.moved(y=-0.091, z=0.184), 1.111 if high else 1.272, q.honey if night else q.warm, q.bronze, 19.0
    )


def pump(p, night, high):
    panel, joinery, tint, wick = hand(p, night)
    p.box(0.0, 0.636, 2.33, 1.294, 0.409, 4.462, p.graphite, cut=0.085)
    p.solid(0.0, 0.521, 1.738, 1.271, 0.727, 3.366)
    p.box(0.0, 0.604, 0.422, 1.471, 0.868, 0.771, p.slate, cut=0.089)
    for i in range(4):
        p.box(0.0, 0.147, 0.273 + 0.104 * i, 1.116, 0.138, 0.047, p.bronze)
    p.box(0.0, 0.471, 1.394, 1.091, 0.586, 1.276, panel, cut=0.071)
    f = p.elevation(0.0, 0.194, 1.399)
    f.banding(0.98, 1.078, 0.044, 0.084, p.bronze, 0.119)
    f.moved(y=0.119).plate(0.814, 0.547, 0.049, p.slate, 0.049)
    for i in range(4):
        f.box(0.0, 0.283 - 0.111 * i, 0.047, 0.684, 0.048, 0.086, p.graphite, cut=0.014)
    for i in (-1.0, 1.0):
        f.box(i * 0.269, -0.294, 0.033, 0.13, 0.096, 0.06, wick if i == 1 else p.tire, cut=0.021)
    # Ceramic recirculator with nine offset airfoils in a recessed cowl.
    a = p.elevation(0.0, 0.562, 2.793 if not high else 2.541)
    a.drum(0.0, 0.0, 0.061, 0.594, 0.594, 0.251, p.steel, 19)
    a.drum(0.0, 0.0, 0.22, 0.52, 0.52, 0.144, p.tire, 17)
    a.ring(0.0, 0.0, 0.328, 0.558, 0.558, 0.05, 0.147, p.bronze, 19)
    a.ring(0.0, 0.0, 0.307, 0.49, 0.49, 0.024, 0.059, tint, 19)
    for j in range(9):
        f = a.moved(yaw=j * 40.0 + 13.0).moved(0.26, 0.0, 0.356, yaw=17.0)
        f.box(0.0, 0.0, 0.0, 0.351, 0.121, 0.047, p.slate, cut=0.048)
    a.drum(0.0, 0.0, 0.36, 0.153, 0.153, 0.149, p.graphite, 11)
    button(a.moved(z=0.446), 0.112, p.brass)
    for x in (-0.43, 0.43):
        f = p.moved(x, 0.617)
        f.drum(0.0, 0.0, 3.77, 0.079, 0.079, 1.477, p.bronze, 9)
        f.drum(0.0, 0.0, 3.808, 0.122, 0.122, 0.263, tint, 9)
    if high:
        f = p.elevation(0.0, 0.451, 3.602)
        f.plate(0.887, 0.594, 0.121, p.slate, 0.092, 0.031)
        for x in (-0.197, 0.197):
            wheel(f.moved(x, 0.0, 0.103), 0.164)
    else:
        wire(p, (0.397, 0.341, 1.94), (0.551, 0.418, 3.717), (0.097, -0.233, 0.031), p.tire, 0.086)
    p.box(0.0, 0.512, 4.26, 1.29, 0.671, 0.426, p.slate, cut=0.101)


def window(q, night, high):
    panel, joinery, tint, wick = hand(q, night)
    # An actual open loggia. Front and rear lips surround the same opening.
    p = q.elevation(0.0, 0.792, 2.431)
    p.banding(6.158, 3.37, 0.348, 0.213, q.graphite, 0.527, n=4)
    p.moved(z=0.181).banding(6.031, 3.212, 0.134, 0.127, q.bronze, 0.537, n=4)
    p.moved(z=0.253).banding(5.844, 3.029, 0.066, 0.089, tint, 0.447, n=4)
    p = q.elevation(0.0, 1.198, 2.435)
    p.banding(6.036, 3.262, 0.284, 0.24, joinery, 0.473, n=4)
    p.moved(z=-0.026).banding(5.759, 3.012, 0.066, 0.096, q.brass, 0.394, n=4)
    q.box(0.0, 0.654, 0.959, 6.121, 1.066, 0.224, joinery, cut=0.077)
    q.box(0.0, 0.361, 0.748, 6.059, 0.499, 0.261, q.graphite, cut=0.046)
    q.box(0.0, 0.539, 0.212, 6.167, 0.871, 0.374, q.slate, cut=0.054)
    q.solid(0.0, 0.567, 0.487, 5.892, 0.892, 0.963)
    # Build up the sill in separate service hatch covers.
    for j in range(6):
        f = q.moved((j - 2.5) * 0.987, 0.421, 0.511)
        f.box(0.0, 0.0, 0.0, 0.943, 0.621, 0.353, panel, cut=0.053)
        f.box(0.0, -0.291, 0.0, 0.711, 0.096, 0.209, q.slate, cut=0.036)
        f.box(0.0, -0.327, -0.023, 0.469, 0.064, 0.047, q.brass)
    for i in (-1.0, 1.0):
        f = q.moved(i * 2.727, 0.377, 2.25)
        f.box(0.0, 0.0, 0.0, 0.142, 0.487, 2.989, q.bronze, cut=0.041)
        f.box(0.0, -0.241, 0.0, 0.129, 0.113, 1.477, q.graphite, cut=0.023)
        f.box(0.0, -0.289, 0.0, 0.044, 0.051, 0.874, wick)
    q.beam((-2.819, 0.375, 1.33), (2.817, 0.375, 1.33), 0.087, q.bronze, n=8)
    q.beam((-2.784, 0.364, 3.476), (2.784, 0.364, 3.476), 0.069, q.tire, n=7)
    for i in (-1.0, 1.0):
        x = i * 1.318
        f = q.moved(x, 0.813, 2.283)
        f.box(0.0, 0.0, 0.0, 0.109, 0.239, 2.643, q.tire, cut=0.037)
        f.box(0.0, -0.109, 0.0, 0.116, 0.129, 2.626, joinery, cut=0.031)
        for z in (-0.861, 0.739):
            f.box(0.0, 0.0, z, 0.163, 0.351, 0.176, q.bronze, cut=0.031)
    # A narrow sliding screen against the windward jamb.
    a = q.moved((1.952 if high else -1.982), 0.769, 2.309)
    for j in range(-4, 5):
        f = a.moved(y=0.039, z=j * 0.237).pitched(31.0 if high else 17.0)
        f.box(0.0, 0.0, 0.0, 1.434, 0.278, 0.095, joinery, cut=0.029)
    # The planter feet bite into the sill. Plants grow behind the rail.
    for i in range(3 if high else 2):
        x = (i - 1) * 0.487 + (-1.462 if high else 1.955)
        herb(q.moved(x, 0.608, 1.067), i + high + 2 * night, 0.874 + 0.106 * i)
    cloth = q.fabric if night else q.wine
    if night == high:
        for side in (-1.0, 1.0):
            p = q.moved(1.983 * side, 0.364, 3.464)
            hanging(
                p,
                0.771,
                1.368 + 0.317 * side,
                cloth if side < 0 else q.linen,
                tint,
                phase=0.49 + side,
                bias=0.083 * side,
                fringe=side < 0,
            )
    else:
        # Utensil string and six handmade ceramic weights.
        def h(t):
            return 3.472 - 0.438 * (1.0 - (t / 2.735) ** 2)

        pts = [(i * 0.227, 0.423, h(i * 0.227)) for i in range(-12, 13)]
        q.cable(pts, 0.034, q.tire, 6)
        for i in range(6):
            x = (i - 2.5) * 0.733
            p = q.moved(x, 0.421, h(x))
            fall = 0.089 + 0.061 * cos(i * 4.2)
            p.drum(0.0, 0.0, -0.5 * fall, 0.01, 0.01, fall + 0.113, q.bronze, 6)
            purse(p.moved(z=-fall - 0.112), 0.117)
    canopy(q.moved(y=0.946, z=4.179), 5.998, 0.809, 0.315 if not high else 0.228, cloth, joinery, night)


def build(m, night):
    for i in range(2):
        q = m.moved(z=i * PITCH, side=-1.0 if i else 1.0)
        door(q.moved(x=-2.8), night, i)
        window(q.moved(x=2.011), night, i)
        pump(q.moved(x=-4.813), night, i)
