"""The family reuses night-fishing floats as suspended lanterns in the lightwell."""

from math import sin
from .craft import hand, spot, cord, purse, lantern, MIST, GLOW, PEARL
from .plan import PITCH


def globe(p, w, h, slot, frame, phase, light=None):
    """An ovoid flexible envelope held between two ceramic crimp rings."""
    profile = [
        (-0.022, 0.156),
        (0.079, 0.416),
        (0.246, 0.791),
        (0.478, 1.0),
        (0.677, 0.914),
        (0.842, 0.701),
        (0.951, 0.374),
        (1.0, 0.158),
    ]
    p.lathe([(z * h, r * w) for z, r in profile], slot, 14)
    # The barrel is actually ribbed. A narrow equatorial gap glows above
    # the lower seam. The printed family marks are simple copper studs.
    for z, r in (profile[1], profile[4], profile[6]):
        p.drum(0.0, 0.0, z * h, w * r + 0.018, w * r + 0.018, 0.037, frame, 14)
    for j in range(7):
        q = p.moved(yaw=phase + 360.0 * j / 7.0)
        pts = [(r * w + 0.016, 0.0, z * h) for z, r in profile]
        q.cable(pts, 0.024, frame, 5)
        q.drum(w * 0.998, 0.0, h * 0.479, 0.027, 0.027, 0.077, p.brass, 6)
    p.drum(0.0, 0.0, h, 0.114, 0.114, 0.144, p.bronze, 9)
    p.drum(0.0, 0.0, 0.013, 0.118, 0.118, 0.079, p.tire, 9)
    p.drum(0.0, 0.0, -0.029, 0.102, 0.102, 0.064, slot, 9)
    if light:
        spot(p, "lamp", (0.0, 0.0, -0.099), (0.153, 0.144), light[0], 7.994, light[1])
    else:
        p.drum(0.0, 0.0, -0.207, 0.013, 0.013, 0.356, p.bronze, 6)
        purse(p.moved(z=-0.487), 0.136)


def hanging(q, night):
    panel, wood, tint, wick = hand(q, night)
    # A salvaged sail track on the roof, two opposing halyards and small
    # cleats. The counterweight passes on the far side of the stair.
    for s in (-1.0, 1.0):
        f = q.moved(x=1.563 * s)
        f.box(0.0, 0.0, 4.839, 0.366, 4.759, 0.22, q.graphite, cut=0.027)
        f.box(0.0, 0.0, 4.741, 0.194, 4.821, 0.124, wood, cut=0.047)
        for k in range(4):
            f.box(0.0, (k - 1.5) * 1.224, 4.707, 0.412, 0.277, 0.312, q.slate, cut=0.048)
            f.drum(0.0, (k - 1.5) * 1.224, 4.478, 0.083, 0.083, 0.213, q.bronze, 8)
    for i in range(7):
        f = q.moved(y=(i - 3) * 0.674)
        f.box(0.0, 0.0, 4.771, 3.383, 0.179, 0.164, q.bronze, cut=0.044)
        f.box(0.0, 0.0, 4.663, 3.099, 0.127, 0.083, wood, cut=0.041)
        if not i % 3:
            cord(f, (-1.559, 0.0, 4.724), (1.559, 0.0, 4.724), 0.624 + 0.031 * i, 0.049, q.tire, 15)
    if night:
        plan = [
            (-1.016, -1.319, 0.709, 0.323, 0.661, q.arc),
            (0.72, -0.981, 2.226, 0.253, 0.627, q.warm),
            (0.124, 0.0, 1.863, 0.441, 1.211, q.warm),
            (1.276, 0.911, 1.819, 0.237, 0.781, q.jade),
            (-1.161, 1.32, 1.438, 0.447, 0.764, q.honey),
        ]
    else:
        plan = [
            (-1.138, -1.407, 0.714, 0.334, 0.722, q.warm),
            (0.886, -0.842, 2.121, 0.281, 0.614, q.honey),
            (-0.167, 0.0, 1.481, 0.519, 1.011, q.warm),
            (1.034, 0.773, 1.264, 0.334, 0.708, q.warm),
            (-1.031, 1.437, 0.324, 0.283, 0.567, q.honey),
        ]
    previous = None
    for i, (x, y, z, w, h, slot) in enumerate(plan):
        top = 4.641
        f = q.moved(x, y)
        ybar = round(y / 0.674) * 0.674 - y
        f.box(0.0, ybar, 4.648, 0.149, 0.17, 0.167, q.tire, cut=0.029)
        f.beam((0.0, ybar, top), (0.0, 0.0, z + h), 0.031, q.tire, n=6)
        for dz in (0.181, 0.779):
            f.drum(0.0, ybar * (1.0 - dz / (top - z - h)), top - dz, 0.046, 0.046, 0.089, q.bronze, 8)
        f.drum(0.0, 0.0, z + h + 0.074, 0.058, 0.058, 0.176, q.wood, 9)
        bead = 3.787 + 0.164 * sin(i * 1.161)
        clasp = (x, y + ybar * (bead - z - h) / (top - z - h), bead)
        if previous:
            cord(q, previous, clasp, 0.176 + 0.023 * i, 0.024, q.bronze, 10)
        previous = clasp
        globe(
            f.moved(z=z),
            w,
            h,
            slot,
            q.timber if night else q.bronze,
            13.0 * i,
            (3054, MIST if night else GLOW) if i == 2 else None,
        )
    # A diagonal service lead crosses the crown with slack left in it.
    cord(q, (-1.554, -1.846, 4.453), (1.566, 1.846, 4.459), 1.011, 0.061, q.tire, 15, bias=0.451)
    cord(q, (-1.563, 0.614, 4.456), (1.561, -1.837, 4.447), 0.889, 0.031, q.bronze, 15, bias=-0.117)


def entry(q, night, upper):
    panel, wood, tint, wick = hand(q, night)
    a = q.moved(y=2.333, z=4.827)
    a.box(0.0, 0.0, 0.034, 10.923, 0.343, 0.186, q.graphite, cut=0.042)
    a.box(0.0, 0.0, -0.043, 10.781, 0.374, 0.073, q.bronze, cut=0.036)
    for i in range(9):
        g = a.moved((i - 4) * 1.137)
        g.box(0.0, 0.0, -0.093, 0.166, 0.394, 0.173, q.slate, cut=0.029)
        g.box(0.0, 0.0, -0.193, 0.081, 0.261, 0.119, tint, cut=0.031)
    cord(a, (-4.571, 0.0, -0.123), (0.0, 0.0, -0.123), 0.469, 0.033, q.tire, 16)
    cord(a, (0.0, 0.0, -0.123), (4.571, 0.0, -0.123), 0.521, 0.037, q.tire, 16)
    # Individual room lighting. The table and coat alcove are lit from
    # separate paper shades, each held off the wall by a second wire.
    for x, h in ((-4.531, 1.563), (0.027, 1.761), (4.436, 2.157)):
        lantern(
            a.moved(x, 0.0, -0.041),
            h,
            q.warm if x > 0.0 else q.honey,
            wood,
            x * 17.0,
            (1921, GLOW) if not upper and abs(x) < 1.0 else None,
        )
    # One deep, coloured strip over the shoulder of the wall opposite the stair.
    for i in range(6):
        f = q.moved((i - 2.5) * 1.891, 1.884, 4.876)
        f.box(0.0, 0.0, 0.0, 1.807, 0.409, 0.144, wood, cut=0.053)
        f.box(0.0, 0.0, -0.077, 1.376, 0.178, 0.081, panel, cut=0.033)


def build(m, night):
    hanging(m.moved(y=5.638, z=PITCH), night)
    for upper in (False, True):
        entry(m.moved(z=PITCH if upper else 0.0, side=-1.0 if upper else 1.0), night, upper)
    x = 3.433 if night else -3.433
    f = m.moved(x, 5.479, 10.133)
    lantern(f, 1.807, m.warm, m.timber, 21.0, (1721, GLOW if not night else PEARL), 5.817)
    cord(f, (-1.118, 0.0, -0.039), (0.0, 0.0, -1.314), 0.268, 0.019, m.bronze, 9)
