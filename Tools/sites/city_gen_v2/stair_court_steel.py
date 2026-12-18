"""Rotor shop, crew galley, dynamo service and survey lookout for East Foundry."""

from __future__ import annotations

from .courtcity import atelier
from .courtcity.fabric import pair, panel, deck, turn, rack
from .shops import stock
from .stair_court_bench import counter, far, board, shelf, daybed
from .stair_court_rig import IRON, housing, duct, ferrule
from .waterfront_mesh import oval


def jaws(p, r, trim):
    """An open-ended spanner and ring, hung on two board hooks."""
    a = p.elevation()
    a.box(0.0, -2.437 * r, 0.0, r * 0.657, 4.227 * r, 0.048, p.steel)
    a.box(0.0, -2.648 * r, 0.02, r * 0.484, 2.116 * r, 0.038, trim)
    a.ring(0.0, -4.839 * r, 0.0, 0.676 * r, 0.676 * r, 0.026, 0.047, p.steel, 10)
    for q in pair(a):
        q.beam((0.0, -0.539 * r, 0.0), (0.581 * r, 0.0, 0.0), r * 0.543, p.steel, 0.061)
        q.box(0.568 * r, 0.207 * r, 0.0, r * 0.533, 0.702 * r, 0.059, p.steel)
        q.box(0.54 * r, 0.538 * r, 0.0, 0.037, 0.081, 0.049, p.bronze)
        q.drum(0.277 * r, -0.806 * r, 0.022, 0.019, 0.019, 0.13, p.brass, 6)


def cell(p, h, band):
    p.drum(0.0, 0.0, 0.54 * h, 0.077, 0.077, h * 0.861, p.steel, 9)
    p.drum(0.0, 0.0, 0.066 * h, 0.094, 0.094, 0.139 * h, p.graphite, 9)
    p.drum(0.0, 0.0, 0.338 * h, 0.081, 0.081, h * 0.31, band, 9)
    p.drum(0.0, 0.0, 0.926 * h, 0.054, 0.054, h * 0.155, p.graphite, 9)
    p.box(0.0, -0.071, 0.656 * h, 0.071, 0.034, 0.068, p.graphite)


def meter(p, angle, trim):
    """A protected manometer with its needle pinned to the dial."""
    q = p.elevation()
    q.drum(0.0, 0.0, 0.0, 0.213, 0.213, 0.097, trim, 20)
    q.drum(0.0, 0.0, 0.062, 0.188, 0.188, 0.064, p.hull, 18)
    q.ring(0.0, 0.0, 0.072, 0.201, 0.201, 0.027, 0.072, p.bronze, 18)
    for i in range(11):
        a = q.moved(yaw=(i - 5) * 22.5)
        a.box(0.0, 0.139, 0.098, 0.013, 0.039, 0.012, p.graphite)
    q.moved(yaw=angle).box(0.0, 0.049, 0.103, 0.013, 0.181, 0.015, p.black)
    q.drum(0.0, 0.0, 0.105, 0.022, 0.022, 0.033, p.orange, 8)


def arm(p):
    """A square inspection lamp on a cantilevered folding arm."""
    p.box(0.0, 0.0, 0.0, 0.148, 0.102, 0.339, p.graphite)
    for a in pair(p, x=0.039):
        a.beam((0.0, -0.052, 0.0), (0.0, -0.421, -0.132), 0.027, p.steel)
        a.beam((0.0, -0.421, -0.132), (0.0, -0.385, -0.299), 0.024, p.steel)
    p.section(y=-0.413, z=-0.132).drum(0.0, 0.0, 0.0, 0.051, 0.051, 0.139, p.oxide, 10)
    q = turn(p, 0.0, -0.383, -0.29, -18.0)
    q.box(0.0, 0.0, -0.042, 0.404, 0.176, 0.127, p.armour, cut=0.028)
    q.box(0.0, 0.0, -0.108, 0.347, 0.139, 0.034, p.white)


def toolroom(p, ledge):
    top = counter(p, 1.565, 4.566, mat=p.oxide, drawers=4)
    q = board(p, 3.14, 2.938, 1.789, 1.517, p.graphite, p.white)
    panel(q, -0.508, 0.0, -0.068, 1.717, 1.042, 0.05, p.weathered, 0.076)
    for j in range(4):
        k = q.moved(x=-1.141 + 0.269 * j, y=-0.042, z=0.261)
        jaws(k, 0.109 - 0.011 * j, p.orange if j == 2 else p.graphite)
    for j in (0, 1):
        a = q.moved(x=0.068 + 0.293 * j, y=-0.062)
        a.box(0.0, 0.0, -0.116, 0.031, 0.069, 0.56, p.steel)
        a.box(0.0, -0.017, -0.379, 0.066, 0.103, 0.246, p.oxide)
        a.box(0.0, 0.0, 0.208, 0.221, 0.154, 0.129 if j else 0.088, p.graphite)
        a.box(0.0, 0.047, 0.108, 0.232, 0.113, 0.052, p.steel)
    meter(q.moved(x=0.861, z=0.104), -38.0, p.graphite)
    for a in pair(q.moved(x=0.86, z=-0.259), x=0.179):
        housing(a, 0.278, 0.187, 0.114, p.armour, p.steel, p.lit)
    arm(q.moved(x=-0.721, z=0.528))
    atelier.vice(top.moved(x=-0.629, y=-0.007, yaw=-12.0))
    atelier.field_book(top.moved(x=0.167, y=-0.023, yaw=8.0), p.blue)
    for i in range(3):
        cell(top.moved(x=0.734 + 0.216 * i, y=0.053 - 0.03 * i), 0.51 - 0.063 * i, p.blue if i else p.orange)
    # Drive cradle at the end of the room with its case removed.
    work = counter(p, 4.638, 7.241, h=0.827, mat=p.weathered, open_frame=True)
    a = board(p, 5.99, 2.42, 1.681, 1.827, IRON, p.lit)
    for j in range(5):
        u = a.moved(x=0.361 * j - 0.79)
        u.box(0.0, 0.0, 0.554, 0.06, 0.099, 0.649, p.oxide if j % 3 == 2 else p.steel)
        u.box(0.0, 0.0, 0.553, 0.109, 0.144, 0.131, p.graphite)
    duct(
        a,
        [
            (-1.121, -0.058, -0.622),
            (-1.121, -0.058, 0.26),
            (-0.866, -0.058, 0.41),
            (0.702, -0.058, 0.41),
            (0.994, -0.058, 0.151),
            (0.994, -0.058, -0.603),
        ],
        0.035,
        p.armour,
        rounds=7,
    )
    spindle(work.moved(y=-0.094), 0.452)
    trolley = far(p, 0.941, p.blue, drawers=3)
    atelier.tuner(trolley.moved(x=0.23, y=0.11, z=-0.003))
    for j in (0, 1):
        ferrule(trolley.moved(x=-0.487, y=-0.329 + 0.39 * j, z=0.04), 0.187, p.steel)
    q = p.moved(x=8.614, y=3.263, z=1.883, yaw=-90.0)
    rack(q, 0.0 + 1.413, 0.936, 7, depth=0.117)
    # Sample pieces on the street sill.
    for j in range(3):
        a = ledge.moved(x=-1.62 + j * 0.36, z=-0.002)
        a.box(0.0, 0.0, 0.017, 0.233, 0.249, 0.041, p.graphite, cut=0.039)
        ferrule(a.moved(z=0.066), 0.145, p.steel if j else p.oxide)
    for i in range(2):
        for j in range(2):
            q = ledge.moved(x=0.585 + 0.617 * i, z=0.18 * j - 0.002)
            q.box(0.0, 0.0, 0.089, 0.535, 0.303, 0.184, p.blue if j else p.weathered, cut=0.038)
            q.box(0.094, -0.151, 0.074, 0.217, 0.044, 0.069, p.hull)


def spindle(p, h):
    """A horizontal shaft, laminated core and two bolted bearing pedestals."""
    p.box(0.0, 0.0, 0.043, 2.054, 0.469, 0.099, p.armour, cut=0.043)
    q = p.section(z=h)
    q.drum(0.0, 0.0, 0.0, 0.103, 0.103, 1.978, p.steel, 14)
    q.drum(0.0, 0.0, 0.0, 0.154, 0.154, 1.394, p.armour, 16)
    for i in range(9):
        q.drum(0.0, 0.0, (i - 4) * 0.122, 0.25, 0.25, 0.085, p.bronze if i % 3 else p.oxide, 16)
    for a in pair(p, x=0.78):
        a.box(0.0, 0.0, 0.28, 0.141, 0.304, 0.442, p.weathered, cut=0.036)
        a.section(z=h).drum(0.0, 0.0, 0.0, 0.161, 0.161, 0.157, p.graphite, 12)
        a.section(z=h).drum(0.0, 0.0, 0.078, 0.142, 0.142, 0.074, p.orange, 12)
        for k in range(3):
            a.beam((-0.144, 0.063 * (k - 1), h), (-0.104, 0.067 * (k - 1), h + 0.39), 0.02, p.steel, n=6)
        a.box(-0.115, 0.0, h + 0.282, 0.097, 0.197, 0.109, p.armour)
    for i in range(8):
        a = q.moved(yaw=45.0 * i)
        a.box(0.238, 0.0, 0.0, 0.051, 0.033, 1.174, p.steel)


def rotor(p):
    """A radial alternator on two independent cast cradles.

    The exposed pole shoes surround the thinner rotor. Wide, rounded
    straps hug the field ring. A real opening remains on either side of
    each spoke. One phase is disconnected and in the tray to the left.
    """
    for q in pair(p, x=0.456):
        deck(q, 0.0, 0.0, -0.011, 0.596, 0.816, 0.121, p.graphite, 0.091, 0.021)
        q.box(0.0, 0.0, 0.414, 0.18, 0.591, 0.727, p.armour, cut=0.077)
        for y in (-0.236, 0.236):
            q.beam((0.118, y, 0.107), (-0.28, y, 0.783), 0.081, p.steel, 0.066)
            q.drum(0.152, y, 0.114, 0.056, 0.056, 0.044, p.steel, 8)
    q = p.elevation(z=0.871)
    q.ring(0.0, 0.0, 0.0, 0.729, 0.729, 0.144, 0.456, p.armour, 28)
    q.ring(0.0, 0.0, 0.184, 0.698, 0.698, 0.097, 0.129, p.steel, 28)
    q.ring(0.0, 0.0, 0.099, 0.553, 0.553, 0.081, 0.274, p.bronze, 28)
    q.ring(0.0, 0.0, -0.073, 0.487, 0.487, 0.044, 0.228, p.cyan, 24)
    n = 13
    for i in range(n):
        t = q.moved(yaw=360.0 * i / n)
        t.box(0.0, 0.633, 0.0, 0.119, 0.193, 0.581, p.graphite, cut=0.019)
        if i != 9:
            t.box(0.0, 0.552, 0.0, 0.207, 0.177, 0.557, p.oxide, cut=0.033)
            for u in (-0.044, 0.044):
                t.box(u, 0.575, 0.281, 0.053, 0.169, 0.031, p.bronze)
            t.drum(0.0, 0.715, 0.289, 0.042, 0.042, 0.052, p.steel, 8)
    for i in range(6):
        q.moved(yaw=60.0 * i).box(0.0, 0.289, 0.0, 0.124, 0.401, 0.211, p.weathered)
    q.drum(0.0, 0.0, 0.0, 0.214, 0.214, 0.468, p.steel, 20)
    q.ring(0.0, 0.0, 0.117, 0.211, 0.211, 0.069, 0.343, p.graphite, 18)
    q.drum(0.0, 0.0, 0.181, 0.119, 0.119, 0.254, p.bronze, 12)
    q.drum(0.0, 0.0, 0.246, 0.078, 0.078, 0.183, p.armour, 11)
    q.drum(0.0, 0.0, 0.307, 0.036, 0.036, 0.114, p.black, 8)


def dynamo(p, ledge):
    # The first bench holds the removable third winding and a test set.
    top = counter(p, 2.162, 4.62, 0.987, p.graphite, drawers=3)
    a = board(p, 3.42, 2.373, 1.767, 1.483, p.oxide, p.lit)
    for i, ang in enumerate((-51.0, 37.0, 14.0)):
        q = a.moved(x=(i - 1) * 0.591, z=0.208)
        meter(q, ang, p.armour)
        q.box(0.0, 0.0, -0.312, 0.531, 0.092, 0.161, p.graphite)
        for s in (-1, 1):
            q.box(0.103 * s, -0.053, -0.321, 0.099, 0.073, 0.063, p.cyan if s > 0 and i == 1 else p.steel)
    for j in range(2):
        q = top.moved(x=-0.874 + 0.351 * j)
        q.drum(0.0, 0.0, 0.167, 0.123, 0.123, 0.337, p.oxide, 11)
        q.drum(0.0, 0.0, 0.327, 0.103, 0.103, 0.147, p.bronze, 13)
        q.box(0.0, -0.111, 0.168, 0.082, 0.047, 0.166, p.graphite)
    atelier.calibration(top.moved(x=0.497))
    a = counter(p, 4.728, 7.233, h=0.864, mat=p.armour, open_frame=True)
    q = board(p, 5.932, 2.286, 1.588, 1.476, p.armour, p.white)
    rack(q.moved(x=0.429, z=0.144), 1.072, 0.883, 7, depth=0.154)
    housing(q.moved(x=-0.671, z=0.123), 0.573, 0.654, 0.101, p.graphite, p.steel, p.orange)
    atelier.vice(a.moved(x=-0.718))
    for i in range(4):
        cell(a.moved(x=0.079 + i * 0.233), 0.36 + 0.13 * (i % 2), p.orange)
    # The far service dais sits on a continuous floor and faces the stairs.
    rotor(far(p, 0.703, p.weathered))
    # Two pipes run back into the old foundry wall.
    q = p.moved(x=8.444, y=3.141, z=0.633, yaw=-90.0)
    for a in pair(q, x=0.544):
        duct(
            a,
            [(0.0, 0.0, 0.0), (0.0, 0.0, 1.469), (-0.14, 0.0, 1.677), (-0.284, 0.0, 1.679)],
            0.044,
            p.bronze,
        )
        a.box(0.0, 0.077, 0.816, 0.178, 0.272, 0.124, p.graphite)
    # One unbroken sightline through the last bay.
    for j in range(2):
        cell(ledge.moved(x=1.596 + 0.254 * j), 0.337 - 0.05 * j, p.hull)


def pan(p, r, h, mat):
    """Saucepan over a heater with dished lid, handles and a turned knob."""
    p.drum(0.0, 0.0, 0.031, r * 0.929, r * 0.929, 0.069, p.graphite, 13)
    p.drum(0.0, 0.0, 0.074, r * 0.947, r * 0.947, 0.035, p.lit, 13)
    a = p.moved(z=0.088)
    a.loft(
        [
            oval(0.0, 0.0, z * h, r * s, r * s, 15)
            for z, s in ((0.0, 0.791), (0.2, 1.0), (0.901, 0.969), (1.0, 1.037))
        ],
        mat,
    )
    a.drum(0.0, 0.0, h, r * 0.978, r * 0.978, 0.029, p.steel, 15)
    a.loft(
        [
            oval(0.0, 0.0, h + z * r, r * s, r * s, 15)
            for z, s in ((0.012, 0.961), (0.134, 0.756), (0.217, 0.311))
        ],
        p.armour,
    )
    a.drum(0.0, 0.0, h + r * 0.221, r * 0.159, r * 0.159, 0.079, p.graphite, 10)
    for q in pair(a, x=0.991 * r):
        q.box(0.03, 0.0, 0.781 * h, 0.107, 0.041, 0.041, p.steel)
        q.box(0.074, 0.0, 0.795 * h, 0.064, 0.165, 0.052, p.graphite, cut=0.017)


def hood(p):
    """Braced extraction canopy with grease filter and a task strip."""
    p.box(0.0, 0.042, 0.271, 0.761, 0.37, 0.858, p.armour, cut=0.077)
    p.taper(0.0, 0.0, 0.0, 1.987, 0.641, 0.087, ((0.0, 0.0), (0.118, 0.0), (0.319, 0.159)), p.steel)
    rack(p.moved(y=-0.16, z=0.451), 0.789, 0.249, 3, depth=0.146)
    p.box(0.0, -0.292, 0.0, 1.592, 0.093, 0.053, p.lit)
    for q in pair(p, x=0.621):
        q.box(0.0, -0.314, 0.069, 0.387, 0.047, 0.064, p.orange)


def galley(p, ledge):
    q = board(p, 3.183, 2.941, 1.767, 1.5, p.hull)
    q.box(0.0, -0.081, 0.299, 2.484, 0.064, 0.077, p.steel)
    for k in range(4):
        a = q.moved(x=-0.939 + k * 0.417, z=0.341, y=-0.063)
        a.elevation().ring(0.0, 0.0, 0.0, 0.062, 0.062, 0.019, 0.039, p.brass, 9)
        a.box(0.0, -0.069, -0.146, 0.058, 0.058, 0.38, p.graphite)
        a.elevation().drum(0.0, -0.38, -0.009, 0.139, 0.139, 0.107, p.bronze if k % 2 else p.armour, 14)
        a.elevation().drum(0.0, -0.38, 0.036, 0.12, 0.12, 0.067, p.graphite, 14)
    hood(p.moved(x=3.032, y=3.942, z=2.411))
    top = counter(p, 1.652, 4.519, 0.944, p.steel, drawers=3)
    pan(top.moved(x=-0.631), 0.216, 0.293, p.bronze)
    pan(top.moved(x=0.129), 0.188, 0.231, p.blue)
    trough = top.moved(x=0.984)
    for i in range(3):
        atelier.jar(trough.moved(x=0.226 * (i - 1)), p.oxide if i == 1 else p.hull, 0.31 - 0.039 * i)
    work = counter(p, 4.634, 7.299, h=1.062, mat=p.timber, drawers=4)
    q = board(p, 5.953, 2.51, 1.891, 1.591, p.blue, p.lit)
    a = shelf(q.moved(z=-0.072), 1.841, p.steel, d=0.271)
    for k in range(6):
        if k == 3:
            continue
        stock.vessel(
            a, (k - 2.5) * 0.266, 0.0, -0.003, 0.231 + 0.102 * (k % 3), 0.107, p.hull if k % 2 else p.oxide, k
        )
    atelier.brewer(work.moved(x=0.687, z=-0.011, y=-0.021, yaw=-4.0))
    for i in range(4):
        stock.loaf(work, (i - 1) * 0.311 - 0.65, 0.0, -0.003, i)
    top = far(p, 0.869, p.timber)
    stock.tea(top.moved(x=-0.216))
    for k in range(3):
        atelier.cup(top.moved(x=0.362, y=0.254 * (k - 1), yaw=30.0 * k), p.blue if k == 1 else p.hull)
    # The outward-facing ledge is a servery. Only one bay receives an awning.
    for j in range(3):
        stock.loaf(ledge, -1.762 + 0.398 * j, 0.0, -0.002, 3 - j)
    for j in range(3):
        a = ledge.moved(x=0.792 + 0.366 * j)
        a.drum(0.0, 0.0, 0.031, 0.116, 0.116, 0.064, p.hull, 12)
        a.drum(0.0, 0.0, 0.078, 0.15, 0.15, 0.058, p.hull, 12)
        a.drum(0.0, 0.0, 0.11, 0.128, 0.128, 0.012, p.timber, 11)


def tubes(s, h):
    """Binocular survey head. Its stand stops behind the transit line."""
    for a in pair(s, x=0.407):
        a.box(0.0, 0.0, 0.047, 0.221, 0.31, 0.098, s.armour, cut=0.029)
        a.beam((0.0, 0.0, 0.031), (-0.401, 0.0, h * 0.531), 0.083, s.steel, n=8)
    s.box(0.0, 0.0, 0.5 * h, 0.313, 0.356, 0.221, s.blue, cut=0.039)
    for a in pair(s, x=0.271):
        a.beam((-0.16, 0.0, h * 0.56), (0.0, 0.0, h * 0.831), 0.087, s.steel)
        a.box(0.0, 0.0, h * 0.822, 0.13, 0.219, 0.181, s.brass)
        # Double lens tubes pointing out past the lower service counter.
        t = turn(a, 0.0, 0.0, h, 9.0).elevation()
        for r, z, d, m in (
            (0.213, 0.0, 0.48, s.armour),
            (0.186, 0.29, 0.25, s.steel),
            (0.231, 0.421, 0.085, s.bronze),
            (0.188, 0.431, 0.091, s.blue),
            (0.143, 0.457, 0.061, s.darkport),
            (0.124, -0.293, 0.231, s.graphite),
        ):
            t.drum(0.0, 0.0, z, r, r, d, m, 16)
        t.ring(0.0, 0.0, 0.433, 0.231, 0.231, 0.021, 0.106, s.steel, 16)
        t.drum(-0.046, 0.052, 0.483, 0.029, 0.032, 0.021, s.cyan, 7)
        for i in range(3):
            t.ring(0.0, 0.0, -0.07 + 0.076 * i, 0.222, 0.222, 0.014, 0.021, s.graphite, 15)
    s.box(0.0, 0.03, h - 0.049, 0.941, 0.143, 0.106, s.armour)
    s.box(0.0, 0.148, h - 0.05, 0.254, 0.122, 0.177, s.blue, cut=0.047)
    s.box(0.0, 0.21, h - 0.036, 0.157, 0.027, 0.061, s.lit)


def inspection(p, ledge):
    # A cast map of the ring over the optical fitting bench.
    q = board(p, 3.417, 2.306, 1.724, 1.413, p.blue, p.lit)
    for a in pair(q, x=0.608):
        a.elevation(z=0.06).ring(0.0, 0.0, 0.027, 0.429, 0.399, 0.029, 0.056, p.bronze, 19)
        a.elevation(z=0.06).ring(0.0, 0.0, 0.027, 0.359, 0.319, 0.026, 0.053, p.steel, 18)
    for k in range(5):
        x = 0.316 * k - 0.583
        q.elevation().drum(x, 0.084 * (1 if k % 2 else -1), 0.074, 0.046, 0.046, 0.173, p.hull, 9)
        if k < 4:
            q.beam((x, 0.084 * (-1) ** (k + 1), 0.091), (x + 0.316, 0.084 * (-1) ** k, 0.091), 0.031, p.steel)
    top = counter(p, 2.12, 4.706, h=0.911, mat=p.timber, open_frame=True)
    atelier.calibration(top.moved(x=0.588, y=0.011))
    atelier.field_book(top.moved(x=-0.481, y=-0.036, yaw=6.0), p.blue)
    # A berth to rest between inspections.
    daybed(p.moved(x=5.989, y=3.947), 2.381, 0.531, p.blue)
    q = board(p, 6.053, 2.149, 1.896, 1.128, p.graphite)
    for j in (0, 1):
        atelier.relief(q.moved(x=0.517 * (2 * j - 1), y=-0.043), 0.419, 4 + j)
    # The tripod viewfinder looks down the axis of the gallery.
    tubes(far(p, 0.794, p.weathered, open_frame=True), 0.843)
    stock.bookrow(ledge.moved(x=-0.801), 1850, 0.473, 0.346)
    for j in range(2):
        atelier.cup(ledge.moved(x=0.417 + 0.359 * j), p.hull if j else p.oxide)


def furnish(name, p, ledge):
    {"toolroom": toolroom, "dynamo": dynamo, "galley": galley, "inspection": inspection}[name](p, ledge)
