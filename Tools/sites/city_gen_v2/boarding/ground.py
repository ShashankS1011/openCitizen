"""Loose carpets and bolted service lips above an unbroken walking floor."""

from .plan import FLOOR, PITCH, MID
from .craft import hand


def carpet(p, shade, trim, j):
    p.box(0.0, 0.0, 0.003, 1.686, 4.401, 0.019, shade, cut=0.067)
    p.rim(0.0, 0.0, 0.009, 1.598, 4.32, 0.033, 0.062, 0.008, trim)
    p.rim(0.0, 0.0, 0.01, 1.398, 4.142, 0.017, 0.037, 0.009, p.linen)
    for sign in (-1.0, 1.0):
        f = p.moved(yaw=180.0 if sign < 0 else 0.0)
        f.box(0.0, 1.86, 0.014, 1.381, 0.087, 0.011, trim)
        f.box(0.0, 1.721, 0.016, 1.379, 0.046, 0.013, p.linen)
        for k in range(12):
            q = f.moved((k - 5.5) * 0.127, 2.191, yaw=3.1 * k - 15.0)
            q.box(0.0, 0.0, 0.006, 0.041, 0.143, 0.016, p.linen if k % 3 else trim)
        for k in range(7):
            q = f.moved(0.761, (k - 3) * 0.531)
            q.box(0.0, 0.0, 0.014, 0.054, 0.146, 0.011, trim)
    for k in range(3):
        q = p.moved(y=0.976 * (k - 1), yaw=45.0)
        q.rim(0.0, 0.0, 0.008, 0.684, 0.684, 0.049, 0.048, 0.011, trim, 1)
        q.rim(0.0, 0.0, 0.007, 0.455, 0.455, 0.024, 0.036, 0.013, p.linen, 1)
        q.box(0.0, 0.0, 0.014, 0.139, 0.139, 0.013, trim if k % 2 else p.linen, cut=0.027)


def lip(p, night):
    _, wood, tint, lamp = hand(p, night)
    p.box(0.0, 0.0, 0.002, 2.141, 0.538, 0.021, p.tire, cut=0.051)
    p.rim(0.0, 0.0, 0.01, 2.043, 0.467, 0.024, 0.056, 0.011, p.bronze)
    for j in range(4):
        p.box(0.0, (j - 1.5) * 0.081, 0.013, 1.737, 0.036, 0.017, p.steel, cut=0.011)
    for sign in (-1.0, 1.0):
        p.box(0.922 * sign, 0.0, 0.01, 0.057, 0.324, 0.019, tint)
        for i in range(3):
            p.box(0.879 * sign, 0.41 + 0.051 * i, 0.006, 0.196, 0.017, 0.016, p.brass)


def build(m, night):
    panel, joinery, tint, bulb = hand(m, night)
    for sign in (-1.0, 1.0):
        q = m.moved(side=sign)
        s = q.moved(x=3.436, y=5.649, z=PITCH)
        carpet(s, q.wine if (sign < 0) != night else q.indigo, q.hide if night else q.timber, night)
        # Ceramic work lanes with inset granite side strips.
        f = q.moved(x=3.444, y=5.688, z=FLOOR)
        f.box(0.0, 0.0, 0.002, 2.262, 4.891, 0.016, q.slip, cut=0.077)
        for j in range(7):
            f.box(0.0, 0.689 * (j - 3), 0.013, 2.18, 0.667, 0.013, q.stone, cut=0.017)
            f.box(0.747, 0.689 * (j - 3), 0.018, 0.279, 0.632, 0.009, q.deck, cut=0.036)
        f.box(-0.917, 0.0, 0.019, 0.041, 4.764, 0.011, q.bronze)
        # A clean-out panel for the greywater run beyond the counter.
        g = q.moved(x=3.558, y=8.74, z=FLOOR)
        g.box(0.0, 0.0, 0.003, 1.644, 0.639, 0.022, q.tire, cut=0.101)
        g.rim(0.0, 0.0, 0.011, 1.577, 0.581, 0.034, 0.071, 0.009, q.steel)
        for i in range(10):
            g.box((i - 4.5) * 0.14, 0.0, 0.017, 0.066, 0.399, 0.012, q.slate, cut=0.018)
        for h in (FLOOR, PITCH):
            a = q.moved(x=1.673, y=8.869, z=h)
            a.box(0.0, 0.0, 0.001, 3.301, 0.891, 0.016, q.deck if h == FLOOR else joinery, cut=0.054)
            for side in (-1.0, 1.0):
                a.box(0.0, 0.387 * side, 0.008, 3.117, 0.046, 0.017, q.brass)
            for j in range(6):
                a.box((j - 2.5) * 0.531, 0.0, 0.011, 0.036, 0.741, 0.013, q.tire)
            a = q.moved(x=1.794, y=2.341, z=h)
            a.box(0.0, 0.0, 0.002, 3.529, 1.137, 0.019, joinery if h == FLOOR else q.slip, cut=0.049)
            a.rim(0.0, 0.0, 0.009, 3.407, 1.054, 0.017, 0.071, 0.013, q.brass)
            for j in range(6):
                a.box((j - 2.5) * 0.533, 0.0, 0.012, 0.016, 0.871, 0.009, q.tire)
    for upper in (False, True):
        f = m.moved(side=-1.0 if upper else 1.0, z=PITCH if upper else FLOOR)
        lip(f.moved(-2.8, 1.161), night)
    a = m.moved(0.0, 8.879, MID)
    a.box(0.0, 0.0, 0.004, 3.741, 0.884, 0.023, m.slip, cut=0.091)
    a.rim(0.0, 0.0, 0.011, 3.611, 0.814, 0.049, 0.091, 0.014, m.bronze)
