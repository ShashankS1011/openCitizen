"""The public repair niche built into the right return of the trike garage.

The host's middle amber access hatch opens towards the elbow. Both variants
stop clear of the hinge and retain a view of the louver above it. Mounts
return to actual 39 mm raised cassettes on the service spine.
"""

from __future__ import annotations

from math import cos, sin, pi
from ..nightlane.metal import cubic, radial
from .joinery import tie, screw, hoop, rail


def runner(p, r=0.56):
    """Cast wheel with a recessed hub, staggered tie rods and service nipples."""
    # The tyre and bronze shoulder have a true cross-section. The tread
    # follows two opposing chevrons around the circumference.
    hoop(
        p,
        r,
        (
            (-0.057, -0.099),
            (-0.059, -0.032),
            (-0.042, -0.009),
            (-0.023, 0.0),
            (0.021, 0.0),
            (0.043, -0.009),
            (0.058, -0.028),
            (0.056, -0.095),
        ),
        p.tire,
        36,
    )
    for i in range(30):
        a = p.moved(yaw=i * 12.0)
        for k in (-1.0, 1.0):
            a.beam((r - 0.004, 0.014, 0.0), (r - 0.008, -0.009, k * 0.038), 0.014, p.graphite, depth=0.022)
    p.ring(0.0, 0.0, 0.0, r - 0.091, r - 0.091, 0.05, 0.081, p.steel, 36)
    p.ring(0.0, 0.0, 0.041, r - 0.094, r - 0.094, 0.019, 0.017, p.bronze, 36)
    # Overslung spokes have a wider root, a narrow inner channel and a
    # short tie to the next chord. The wheel remains open through the hub.
    for j in range(7):
        a = p.moved(yaw=360 * j / 7)
        end = (r - 0.142, 0.061, 0.01)
        a.beam((0.079, -0.044, 0.026), end, 0.057, p.graphite, 0.046)
        a.beam((0.102, -0.039, 0.052), (r - 0.152, 0.059, 0.031), 0.017, p.steel, 0.014)
        a.beam((r - 0.23, 0.034, -0.011), (r - 0.171, -0.187, -0.02), 0.029, p.bronze, 0.021)
        a.drum(r - 0.157, 0.056, 0.013, 0.024, 0.024, 0.043, p.steel, 8)
        c = a.moved(yaw=20.0)
        c.box(r - 0.124, 0.0, 0.042, 0.023, 0.076, 0.009, p.orange, cut=0.005)
    p.lathe(
        ((-0.075, 0.108), (-0.048, 0.161), (-0.027, 0.171), (0.021, 0.166), (0.038, 0.165), (0.045, 0.108)),
        p.graphite,
        18,
    )
    p.ring(0.0, 0.0, 0.045, 0.147, 0.147, 0.024, 0.032, p.steel, 20)
    p.drum(0.0, 0.0, 0.059, 0.108, 0.108, 0.045, p.bronze, 14)
    p.ring(0.0, 0.0, 0.079, 0.092, 0.092, 0.016, 0.018, p.orange, 18)
    p.drum(0.0, 0.0, 0.098, 0.057, 0.057, 0.054, p.tire, 8)
    p.drum(0.0, 0.0, 0.124, 0.037, 0.037, 0.016, p.steel, 6)
    for j in range(6):
        a = p.moved(yaw=60 * j)
        screw(a.moved(0.138, 0.0, 0.059), 0.013, p.graphite)


def sockets(m):
    # Cantilever clip rack with half-round retention loops and torque
    # bars. The offset pair of service levers rest against brass stops.
    g = m.elevation(1.922, -0.043, 1.726)
    g.plate(0.704, 0.692, 0.053, m.graphite, 0.091, 0.013)
    g.moved(z=0.051).plate(0.625, 0.607, 0.024, m.tire, 0.069, 0.008)
    for h in (-0.146, 0.126):
        g.box(0.0, h, 0.084, 0.671, 0.047, 0.048, m.bronze, cut=0.012)
    for j in range(4):
        x = (j - 1.5) * 0.133
        p = g.moved(x, 0.0, 0.133)
        bottom = (-0.241, -0.224, -0.253, -0.136)[j]
        radius = (0.054, 0.045, 0.038, 0.032)[j]
        p.beam((0.0, bottom + 0.021, 0.0), (0.0, 0.184, 0.0), 0.027, m.steel, n=7)
        p.beam((0.0, bottom, 0.0), (0.0, -0.043, 0.0), 0.056, m.red if j == 2 else m.cobalt, n=8)
        p.beam((0.0, bottom + 0.012, 0.0), (0.0, bottom + 0.036, 0.0), 0.061, m.orange, n=8)
        p.box(0.0, 0.122, 0.0, 0.074, 0.041, 0.098, m.graphite, cut=0.014)
        shoulder = p.moved(y=0.18 + radius * 0.49, yaw=14.0 * j)
        if j in (1, 2):
            shoulder.cable(radial(141.0, 399.0, radius - 0.007, 10), 0.022, m.steel, 6)
        else:
            shoulder.drum(0.0, 0.0, 0.0, radius - 0.007, radius - 0.007, 0.031, m.tire, 10)
            shoulder.ring(0.0, 0.0, 0.007, radius, radius, 0.014, 0.048, m.steel, 12)
    for x in (-0.302, 0.302):
        for y in (-0.256, 0.243):
            screw(g.moved(x, y, 0.051), 0.026, m.steel)


def canister(m, r, h, tint):
    m.lathe(
        ((-0.003, r * 0.73), (0.012, r), (0.78 * h, r), (0.865 * h, 0.91 * r), (0.962 * h, 0.534 * r)),
        tint,
        12,
    )
    m.drum(0.0, 0.0, 0.967 * h, 0.441 * r, 0.441 * r, 0.124 * h, m.tire, 12)
    m.ring(0.0, 0.0, 0.259 * h, r + 0.003, r + 0.003, 0.007, 0.125 * h, m.hull, 12)
    m.drum(0.0, 0.0, 1.029 * h, 0.521 * r, 0.521 * r, 0.061 * h, m.steel, 10)


def bench(m, skin):
    shelf = m.moved(1.378, -0.082, 0.924)
    shelf.box(0.0, 0.0, 0.0, 1.988, 0.381, 0.088, m.graphite, cut=0.041)
    shelf.box(0.0, 0.0, 0.044, 1.977, 0.367, 0.029, skin, cut=0.036)
    shelf.box(0.0, -0.181, -0.003, 1.82, 0.033, 0.026, m.steel)
    for x in (-0.791, 0.764):
        p = shelf.moved(x)
        p.box(0.0, 0.126, -0.194, 0.137, 0.113, 0.432, m.graphite, cut=0.019)
        p.beam((0.0, 0.128, -0.376), (0.0, -0.132, -0.032), 0.085, m.steel, depth=0.036)
    for x, w in ((-0.419, 0.812), (0.447, 0.762)):
        p = shelf.elevation(x, -0.126, -0.193)
        p.moved(z=-0.288).plate(w, 0.308, 0.284, m.tire, 0.044, 0.016)
        p.moved(z=-0.011).plate(w - 0.033, 0.27, 0.031, skin, 0.031)
        p.box(0.0, 0.042, 0.032, w * 0.53, 0.069, 0.044, m.graphite, cut=0.01)
        p.box(0.0, 0.041, 0.055, w * 0.42, 0.021, 0.012, m.steel)
        p.box(-w * 0.382, -0.068, 0.021, 0.059, 0.028, 0.012, m.hull)
    # A cutaway pump and nested service collars, on a folded cloth.
    rag = shelf.moved(-0.497, -0.043, 0.061, yaw=14.0)
    rag.box(0.0, 0.0, 0.008, 0.444, 0.221, 0.023, m.cobalt, cut=0.017)
    rag.box(0.147, 0.0, 0.021, 0.014, 0.217, 0.008, m.hull)
    rag.drum(0.0, 0.0, 0.033, 0.089, 0.089, 0.027, m.steel, 14)
    rag.ring(0.0, 0.0, 0.061, 0.071, 0.071, 0.023, 0.058, m.graphite, 14)
    for j in range(7):
        bolt = rag.moved(yaw=j * 360 / 7)
        screw(bolt.moved(x=0.078, z=0.046), 0.008, m.bronze)
    hold = shelf.moved(-0.14, -0.061, 0.055)
    hold.drum(0.0, 0.0, 0.019, 0.104, 0.104, 0.042, m.tire, 16)
    hold.lathe(((0.038, 0.087), (0.089, 0.057), (0.144, 0.051), (0.188, 0.054)), m.steel, 16)
    for j in range(4):
        hold.ring(0.0, 0.0, 0.081 + j * 0.033, 0.077, 0.077, 0.031, 0.018, m.bronze, 12)
    hold.drum(0.0, 0.0, 0.199, 0.045, 0.045, 0.051, m.graphite, 8)
    for j, (x, r, h) in enumerate(((0.771, 0.056, 0.271), (0.611, 0.089, 0.222), (0.483, 0.043, 0.254))):
        q = shelf.moved(x, 0.045 - 0.022 * j, 0.058)
        canister(q, r, h, (m.cobalt, m.steel, m.red)[j])


def rims(m):
    # In local coordinates X runs along the narrow side, Y is inward.
    wall = m.moved(4.0, 0.0, 0.0, yaw=90.0)
    p = wall.elevation()
    for u in (0.429, 1.467, 2.326):
        rail(p, u, 0.331, 3.264, 0.088, m.graphite)
    p.box(1.366, 1.783, 0.028, 1.932, 0.198, 0.058, m.graphite, cut=0.026)
    p.box(0.916, 1.783, 0.059, 0.959, 0.073, 0.037, m.bronze, cut=0.019)
    hub = p.moved(0.925, 1.786, 0.169)
    hub.drum(0.0, 0.0, -0.091, 0.075, 0.075, 0.158, m.steel, 16)
    runner(hub)
    sockets(wall)
    bench(wall, m.timber)
    # The torque sensor is supplied by a drooped lead, crimped down
    # into the return reel on the right-hand upright.
    start = (2.171, 1.49, 0.182)
    p.cable(
        cubic(start, (2.179, 0.989, 0.171), (2.45, 1.027, 0.122), (2.38, 1.424, 0.091), 12), 0.022, m.tire, 7
    )
    p.drum(2.38, 1.424, 0.066, 0.062, 0.062, 0.106, m.steel, 8)
    p.drum(2.171, 1.49, 0.099, 0.041, 0.041, 0.189, m.red, 9)
    # A slung tread and hanging uninflated inner tubes, with the open
    # access hatch on their left. High tube tails come from the cap.
    a = p.moved(3.864, 1.874, 0.0)
    a.cable([(0.0, 0.0, -0.094), (0.0, 0.0, 0.139), (0.0, 0.081, 0.153)], 0.039, m.steel, 8)
    for n in range(2):
        q = a.moved(y=-0.542, z=0.047 + n * 0.047, yaw=-4.0 + 6.0 * n)
        q.cable(radial(58.0, 418.0, 0.243, 26, 0.0, ry=0.588), 0.067, m.tire, 8, False)
        for theta in (4.0, 180.0):
            tie(
                q.moved(x=0.242 * cos(theta * pi / 180.0), y=0.588 * sin(theta * pi / 180.0)),
                0.093,
                0.098,
                m.bronze,
            )
    crest(p, 1.37, 2.986, m.cobalt)
    hood(wall, 2.145, 3.81, 3.305, m.cobalt)


def crest(p, u, h, skin):
    # A three-pin planetary bearing mounted through an over-centre
    # frame. Deliberately no solid signboard.
    bar = p.moved(u, h, 0.046)
    bar.box(0.0, 0.0, -0.02, 1.53, 0.108, 0.114, bar.graphite, cut=0.024)
    bar.box(-0.551, 0.0, 0.045, 0.352, 0.043, 0.033, bar.amber, cut=0.009)
    bar.box(0.592, 0.0, 0.045, 0.204, 0.043, 0.033, bar.amber, cut=0.009)
    bar.ring(0.0, 0.0, 0.067, 0.282, 0.282, 0.054, 0.129, skin, 24)
    bar.ring(0.0, 0.0, 0.131, 0.269, 0.269, 0.019, 0.027, bar.hull, 24)
    for j in range(3):
        a = bar.moved(yaw=122 * j + 18.0)
        a.beam((0.0, 0.0, 0.118), (0.255, 0.0, 0.115), 0.042, bar.graphite, depth=0.066)
        a.drum(0.144, 0.0, 0.127, 0.069, 0.069, 0.047, bar.bronze, 12)
        a.drum(0.144, 0.0, 0.151, 0.038, 0.038, 0.021, bar.amber, 10)
    bar.drum(0.0, 0.0, 0.106, 0.089, 0.089, 0.124, bar.steel, 10)


def hood(m, u, w, z, slot):
    """Low-brow vented storm shelter on the two structural pilasters."""
    hood = m.moved(u, 0.0, z)
    spread = w * 0.5 - 0.145
    for side in (-1.0, 1.0):
        a = hood.moved(x=spread * side)
        a.box(0.0, 0.047, -0.183, 0.137, 0.113, 0.431, m.graphite, cut=0.016)
        a.beam((0.0, 0.026, -0.335), (0.0, -0.491, -0.069), 0.047, m.bronze, depth=0.052)
        a.beam((0.0, 0.06, -0.027), (0.0, -0.592, -0.052), 0.062, m.graphite, depth=0.049)
    for j in range(6):
        a = hood.moved(z=0.103, y=-0.039 - j * 0.099)
        a.box(0.0, 0.0, 0.0, w, 0.131, 0.044, slot, cut=0.023, segments=2)
        a.box(0.0, -0.05, 0.018, w, 0.017, 0.061, m.steel)
    for x in (-spread, 0.0, spread):
        a = hood.moved(x=x)
        a.box(0.0, -0.287, 0.035, 0.053, 0.713, 0.105, m.graphite, cut=0.019)
    lip = hood.elevation(0.0, -0.601, 0.027)
    lip.plate(w + 0.047, 0.171, 0.056, m.graphite, 0.044, 0.014)
    lip.box(0.0, 0.017, 0.056, w - 0.077, 0.05, 0.019, slot)
    lip.box(0.0, -0.027, 0.056, w - 0.077, 0.013, 0.024, m.bronze)
    for x in (-0.745, 0.714):
        lamp = hood.moved(x, -0.496, -0.072)
        for s in (-1.0, 1.0):
            lamp.box(0.442 * s, 0.0, 0.101, 0.071, 0.102, 0.151, m.steel, cut=0.013)
        lamp.box(0.0, 0.0, 0.0, 1.14, 0.169, 0.085, m.graphite, cut=0.037)
        lamp.box(0.0, -0.008, -0.043, 0.982, 0.088, 0.022, m.warm, cut=0.026)
