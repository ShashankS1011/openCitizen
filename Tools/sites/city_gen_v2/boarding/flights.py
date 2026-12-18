"""A central stair flanked by a continuous kitchen lane and a sleeping gallery."""

from ..harbour.metal import plate
from .plan import PITCH, MID, RISE, FLOOR, TREAD, AXIS, START, END
from .craft import hand, drawer, button


def ascent(m, high, night):
    q = m.moved(
        AXIS if high else -AXIS, END if high else START, MID if high else FLOOR, yaw=180.0 if high else 0.0
    )
    # The slab overlaps the collision ribbon at both ends. This gives
    # walkable support even on points rounded to centimetre-level precision.
    cladding, joinery, tint, lamp = hand(q, night)
    run = 16 * TREAD
    lift = 16 * RISE
    body = [(-0.012, -0.031), (run + 0.012, lift - 0.178), (run + 0.012, lift + 0.006), (-0.012, -0.006)]
    plate(q.section(), body, -0.936, 0.936, -1, True)
    for step in range(16):
        z = (step + 0.5) * RISE
        t = q.moved(y=step * TREAD)
        t.box(0.0, TREAD * 0.49, z - 0.039, 1.862, TREAD + 0.009, 0.084, joinery)
        t.box(0.0, 0.016, z - 0.021, 1.808, 0.063, 0.053, m.bronze, cut=0.013)
        t.box(0.0, 0.109, z - 0.002, 1.524, 0.054, 0.019, m.tire)
        bottom = z - RISE - 0.027 if step or high else -0.024
        t.box(0.0, 0.034, (z + bottom) * 0.5 - 0.011, 1.751, 0.061, z - bottom - 0.018, m.slate)
        if step % 3 == 0:
            for side in (-1.0, 1.0):
                t.box(0.668 * side, 0.008, z - 0.033, 0.202, 0.029, 0.029, lamp)
    for side in (-1.0, 1.0):
        s = q.moved(x=side * 0.881)
        # Solid inclined plates below the sockets and beneath each tread.
        for j, k in ((0.057, -0.037), (0.0, 0.0)):
            low = -0.126 if high else -0.03
            profile = [
                (-0.014, low + j),
                (run, lift - 0.209 + j),
                (run, lift + 0.148 + j),
                (-0.014, 0.133 + j),
            ]
            if j:
                plate(s.section(), profile, k - 0.039, k + 0.071, tint)
            else:
                plate(s.section(), profile, -0.089, 0.089, m.graphite)
        for h, r, slot in (
            (0.194, 0.069, m.bronze),
            (0.419, 0.047, m.slate),
            (0.698, 0.049, m.slate),
            (0.981, 0.059, m.brass),
            (1.075, 0.098, joinery),
        ):
            s.beam((0.0, 0.001, h), (0.0, run, h + lift), r, slot, n=7)
        for i in range(5):
            f = s.moved(y=run * i * 0.25, z=lift * i * 0.25)
            f.box(0.0, 0.0, 0.598, 0.119, 0.099, 1.049, m.bronze, cut=0.02)
            f.box(0.0, 0.0, 0.176, 0.129, 0.146, 0.241, m.tire, cut=0.024)
            f.box(0.0, 0.0, 0.964, 0.137, 0.136, 0.213, m.slate, cut=0.028)
            f.box(0.0, 0.0, 1.016, 0.138, 0.141, 0.047, tint, cut=0.022)
        profile = [(0.0, 0.013), (run, lift - 0.082), (run, lift + 1.1), (0.0, 1.1)]
        plate(s.section(), profile, -0.062, 0.062, -1, True)
    # Folds of sheet metal keep low-headroom triangles out of the room.
    if not high:
        plate(
            q.section(),
            [(0.0, -0.027), (run, -0.027), (run, lift - 0.041), (0.0, 0.0)],
            -0.866,
            0.866,
            m.graphite,
            True,
        )
        for i in range(5):
            f = q.moved(-0.868, 1.019 + 0.791 * i)
            h = 0.317 + 0.419 * i
            f.box(0.0, 0.0, h * 0.5, 0.094, 0.673, h, m.cobalt, cut=0.021)
            for k in range(3):
                f.box(-0.036, (k - 1) * 0.172, h * 0.469, 0.083, 0.033, 0.721 * h, m.bronze)
    else:
        q.beam((0.0, 0.0, -0.106), (0.0, run, lift - 0.122), 0.394, m.tire, 0.211)


def guard(m, length, panels, night):
    # Facing toward the stair in a local negative Y elevation.
    cladding, joinery, tint, bulb = hand(m, night)
    m.box(0.0, 0.0, 0.08, length, 0.172, 0.194, m.tire)
    m.box(0.0, 0.0, 0.143, length + 0.021, 0.203, 0.061, m.bronze)
    m.box(0.0, 0.0, 1.056, length + 0.063, 0.166, 0.099, joinery, cut=0.029)
    m.box(0.0, 0.0, 0.964, length + 0.017, 0.103, 0.067, m.brass)
    m.solid(0.0, 0.0, 0.514, length, 0.134, 1.134)
    span = length / panels
    for i in range(panels):
        f = m.moved(x=(i + 0.5) * span - 0.5 * length)
        f.box(0.0, 0.0, 0.569, span - 0.107, 0.047, 0.641, m.slate, cut=0.017)
        f.box(0.0, -0.018, 0.554, span - 0.191, 0.062, 0.503, cladding)
        f.box(0.0, -0.043, 0.361, span - 0.173, 0.041, 0.041, m.bronze)
        for j in range(3):
            f.box((j - 1) * 0.117, -0.062, 0.641, 0.047, 0.038, 0.199 - 0.041 * j, m.graphite, cut=0.009)
        f.box(0.0, 0.028, 0.597, span - 0.192, 0.047, 0.231, joinery)
        f.box(0.0, 0.029, 0.382, span - 0.203, 0.048, 0.046, m.brass)
    for i in range(panels + 1):
        f = m.moved(x=i * span - 0.5 * length)
        f.box(0.0, 0.0, 0.509, 0.096, 0.141, 1.027, m.graphite, cut=0.023)
        f.box(0.0, 0.0, 0.899, 0.123, 0.174, 0.116, m.bronze, cut=0.013)


def turn(m, night):
    cladding, joinery, tint, bulb = hand(m, night)
    m.box(0.0, 8.926, MID - 0.105, 4.371, 1.781, 0.21, m.deck)
    m.solid(0.0, 8.921, MID - 0.105, 4.367, 1.793, 0.21)
    # Laminate across the two ramp seams and an exterior compression band.
    for x in (-AXIS, AXIS):
        m.box(x, END, MID - 0.024, 1.877, 0.128, 0.069, m.bronze)
        m.box(x, END, MID + 0.006, 1.336, 0.057, 0.022, m.tire)
    m.box(0.0, 9.442, MID - 0.006, 3.981, 0.081, 0.021, m.brass)
    for side in (-1.0, 1.0):
        f = m.moved(x=side * 2.044, y=8.883, z=MID)
        guard(f.moved(yaw=-side * 90.0), 1.717, 2, night)
        f.box(side * 0.071, 0.0, -0.114, 0.164, 1.694, 0.246, m.bronze, cut=0.031)
        f = m.moved(2.096 * side, 5.675, PITCH, yaw=-side * 90.0)
        guard(f, 4.471, 5, night)
    guard(m.moved(-1.042, 3.258, PITCH, yaw=180.0), 2.073, 2, night)
    guard(m.moved(0.0, 8.132, PITCH), 4.188, 4, night)
    # Continuous return across the back wall alongside the half-landing.
    f = m.moved(y=9.628, z=MID)
    f.box(0.0, 0.0, 1.038, 3.999, 0.211, 0.116, joinery, cut=0.048)
    for j in (-1.0, 1.0):
        f.box(j * 1.049, 0.0, 0.936, 0.142, 0.283, 0.199, f.bronze)
    f.box(0.0, 0.081, 1.471, 3.667, 0.183, 0.272, m.slate, cut=0.029)
    f.box(0.0, -0.012, 1.457, 3.428, 0.061, 0.131, m.tire, cut=0.023)
    for i in range(3):
        f.box((i - 1) * 1.047, -0.039, 1.468, 0.716, 0.039, 0.064, m.warm if i == 1 else m.steel, cut=0.013)


def cupboard(m, night):
    # Laundry trunk at the foot of the up-flight. The rear wall folds all
    # the way into the low underside of the two flights.
    q = m.moved(1.045, 3.541, FLOOR)
    cladding, joinery, tint, bulb = hand(q, night)
    q.box(0.0, 2.204, 1.188, 1.817, 4.432, 2.369, q.graphite, True)
    q.box(0.0, 0.507, 1.994, 1.798, 0.959, 3.988, cladding, cut=0.062)
    q.solid(0.0, 0.547, 1.98, 1.791, 0.966, 3.927)
    for side in (-1.0, 1.0):
        g = q.elevation(0.414 * side, -0.013, 1.353)
        g.plate(0.792, 2.328, 0.111, joinery, 0.097, 0.025, n=2)
        g.moved(z=0.091).plate(0.681, 2.204, 0.051, cladding, 0.071)
        g.box(0.0, 0.694, 0.141, 0.518, 0.478, 0.051, q.slate, cut=0.043)
        for k in range(4):
            g.box(0.0, 0.55 + k * 0.093, 0.174, 0.397, 0.037, 0.069, q.graphite)
        g.box(-0.211 * side, -0.047, 0.182, 0.062, 0.473, 0.116, q.bronze, cut=0.017)
        button(g.moved(-0.209 * side, 0.307, 0.15), 0.087, q.bronze)
    f = q.elevation(0.0, 0.039, 2.877)
    drawer(f, 1.481, 0.397, q.slate)
    for j in range(4):
        g = q.moved(0.874, 0.778 + j * 0.978, 1.169, yaw=90.0).elevation()
        g.plate(0.87, 1.947, 0.096, cladding, 0.071)
        g.moved(z=0.073).plate(0.733, 1.728, 0.046, q.slate, 0.067)
        g.box(0.0, -0.426, 0.108, 0.619, 0.121, 0.066, q.tire)
        g.box(0.0, 0.361, 0.128, 0.167, 0.483, 0.041, tint)
    # Structural post at the folded dividing line.
    q.box(-1.055, 2.566, 1.19, 0.467, 3.656, 2.389, q.slate, True)
    m.box(0.0, 7.993, 1.377, 0.211, 0.199, 2.563, m.graphite, True, cut=0.029)


def build(m, night):
    ascent(m, False, night)
    ascent(m, True, night)
    turn(m, night)
    cupboard(m, night)
