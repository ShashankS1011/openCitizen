"""The sump, four quenching channels, adjustable pressure and charging controls."""

from __future__ import annotations


from ..nightlane.metal import cubic, louvres
from .catalogue import FOOT, ROOT
from .flow import trough
from .forming import CAST, arc, bolt, roll, stations, valve


def gauge(f, angle):
    """A cast pressure dial in a local XY plane, with a graduated hot sector."""
    f.lathe([(-0.018, 0.137), (0.012, 0.154), (0.078, 0.154), (0.091, 0.137)], f.steel, 24)
    f.drum(0, 0, 0.093, 0.128, 0.128, 0.015, f.black, 24)
    arc(f, -27, 31, 0.09, 0.112, 0.099, 0.103, f.red, n=8)
    for i in range(19):
        t = f.moved(yaw=-36 + i * 14)
        t.box(0.103, 0, 0.102, 0.026 if i % 3 == 0 else 0.014, 0.005, 0.006, f.hull)
    f.moved(yaw=angle).box(0.036, 0.0, 0.108, 0.143, 0.008, 0.009, f.orange)
    f.drum(0, 0, 0.109, 0.018, 0.018, 0.028, f.brass, 10)


def desk(q, index):
    """Low operator bank on the sweeping outer flange. Per-sector lockout."""
    q.box(4.803, 0.0, 0.87, 0.351, 1.284, 0.581, q.slate, cut=0.092)
    q.box(4.794, 0.0, 1.137, 0.373, 1.25, 0.141, q.graphite, cut=0.057)
    f = q.section(4.972, 0.0, 0.883)
    f.plate(1.206, 0.564, 0.047, q.trim, 0.081, n=3)
    f.moved(z=0.045).plate(1.139, 0.516, 0.026, q.graphite, 0.066, n=2)
    f.moved(z=0.071).studs(1.068, 0.411, 0.032, slot=q.brass)
    gauge(f.moved(-0.323, 0.044, 0.067), (53, 117, 71, 91)[index])
    f.moved(-0.336, -0.17, 0.07).inscription(f"P {index + 1}", 0.209, 0.063, q.steel, depth=0.006)
    # Telltales and curved crossheads lie inside the plinth footprint.
    h = f.moved(0.069, 0.029, 0.068)
    h.plate(0.348, 0.374, 0.021, q.black, 0.026)
    for i in range(7):
        w = (0.216, 0.181, 0.253, 0.212, 0.238, 0.133, 0.263)[(i + index) % 7]
        h.box(
            (w - 0.272) * 0.5,
            i * 0.04 - 0.121,
            0.022,
            w,
            0.018,
            0.012,
            q.amber if i > 4 else q.cyan,
            cut=0.004,
        )
    f.moved(0.386, 0.06, 0.067).plate(0.191, 0.207, 0.024, q.slate, 0.036)
    for i in range(3):
        f.drum(0.318 + i * 0.067, 0.064, 0.104, 0.024, 0.024, 0.041, q.red if i == 1 else q.steel, 10)
    f.box(0.364, -0.111, 0.092, 0.236, 0.068, 0.053, q.tire, cut=0.021)
    f.box(0.364, -0.121, 0.136, 0.194, 0.029, 0.064, q.brass, cut=0.008)
    for s in (-1.0, 1.0):
        q.box(4.812, s * 0.622, 0.891, 0.368, 0.074, 0.547, q.bronze, cut=0.018)
    q.solid(4.806, 0.0, 0.963, 0.45, 1.264, 0.496, cut=0.078)


def shell(q):
    # The submerged skirt is the sole ground contact. The swept lips and
    # inspection cover bands sit on top of it, above the public apron.
    q.lathe(
        [
            (ROOT, FOOT),
            (0.108, FOOT),
            (0.174, 5.118),
            (0.198, 5.002),
            (0.279, 4.931),
            (0.519, 4.893),
            (0.678, 4.811),
        ],
        q.tire,
        112,
    )
    q.drum(0.0, 0.0, 0.661, 4.765, 4.765, 0.076, q.graphite, 96)
    roll(
        q,
        [(0.617, 4.912), (0.73, 4.96), (0.768, 4.91), (0.775, 4.416), (0.701, 4.31), (0.625, 4.303)],
        q.slate,
        112,
    )
    roll(
        q,
        [
            (0.679, 4.796),
            (0.899, 4.862),
            (0.937, 4.827),
            (0.937, 4.346),
            (0.884, 4.301),
            (0.724, 4.277),
            (0.687, 4.293),
        ],
        q.graphite,
        112,
    )
    q.ring(0.0, 0.0, 0.918, 4.418, 4.418, 0.067, 0.056, q.brass, 112)
    q.ring(0.0, 0.0, 0.702, 4.966, 4.966, 0.031, 0.046, q.bronze, 112)
    q.ring(0.0, 0.0, 0.176, 5.099, 5.099, 0.147, 0.062, q.steel, 112)
    # Single robust outer collision profile and a lower tray floor.
    q.drum(0.0, 0.0, (ROOT + 0.18) / 2, FOOT, FOOT, 0.18 - ROOT, -1, 88, True)
    q.drum(0.0, 0.0, 0.416, 4.994, 4.994, 0.555, -1, 80, True)
    q.ring(0, 0, 0.696, 4.966, 4.966, 0.668, 0.492, -1, 80, True)

    for i, t in enumerate(stations(q, 15)):
        arc(t, -7.31, 7.31, 4.855, 5.003, 0.239, 0.606, q.slate if i % 6 else q.bronze, 5)
        arc(t, -7.21, 7.21, 4.681, 4.817, 0.929, 0.968, q.steel, 5)
        if i % 6 == 0:
            f = t.section(4.984, 0.0, 0.422)
            f.plate(1.022, 0.269, 0.053, q.tire, 0.043)
            f.moved(z=0.048).plate(0.964, 0.217, 0.021, q.bronze, 0.035)
            f.moved(z=0.069).inscription(
                "FE 113" if i == 18 else f"TAP 0{1 + i // 6}", 0.684, 0.123, q.black, depth=0.009
            )
            f.moved(z=0.069).studs(0.863, 0.142, 0.029, q.steel)
        elif i % 6 in (1, 5):
            front = t.section(4.973, 0.0, 0.421)
            front.plate(0.967, 0.286, 0.048, q.tire, 0.038)
            louvres(front.moved(z=0.046), 0.908, 0.256, q.trim, depth=0.052, vertical=True, count=13)
        else:
            arc(t, -6.332, 6.332, 4.986, 5.019, 0.341, 0.502, q.graphite, 5)
            for a in (-4, 4):
                slot = t.moved(yaw=a).section(5.008, 0.0, 0.42)
                slot.box(0.0, 0.0, 0.012, 0.158, 0.089, 0.024, q.steel, cut=0.006)
                bolt(slot.moved(z=0.023), r=0.029, slot=q.black)
        # Bronze locking cleats pin one refractory slab to the next.
        cleat = t.moved(yaw=7.5)
        cleat.box(5.0, 0.0, 0.409, 0.124, 0.1, 0.47, q.trim, cut=0.019)
        cleat.box(4.95, 0.0, 0.624, 0.21, 0.126, 0.084, q.steel, cut=0.024)
        for z in (0.256, 0.512):
            bolt(cleat.section(5.061, 0.0, z), r=0.031, slot=q.brass)


def pedestal(q):
    """Cooled pressure stem below the induction bearings."""
    q.lathe(
        [
            (0.542, 1.711),
            (0.817, 1.72),
            (0.961, 1.647),
            (1.066, 1.449),
            (1.346, 1.384),
            (2.014, 1.349),
            (2.247, 1.462),
            (2.819, 1.232),
            (3.373, 1.33),
            (3.68, 1.793),
            (3.769, 2.368),
            (3.958, 2.371),
        ],
        q.slate,
        72,
    )
    q.drum(0.0, 0.0, 2.115, 1.45, 1.45, 3.24, -1, 32, True)
    q.drum(0.0, 0.0, 3.756, 2.42, 2.42, 0.477, -1, 40, True)
    for z, r, h, slot in (
        (0.901, 1.741, 0.133, q.bronze),
        (1.33, 1.447, 0.198, q.graphite),
        (2.113, 1.552, 0.144, q.tire),
        (2.279, 1.482, 0.141, q.bronze),
        (3.267, 1.431, 0.247, q.graphite),
        (3.73, 2.176, 0.217, q.tire),
    ):
        q.ring(0.0, 0.0, z, r, r, 0.236, h, slot, 64)
    for i, p in enumerate(stations(q, 15)):
        p.box(1.288, 0.0, 2.797, 0.223, 0.115, 0.887, q.bronze if i % 3 else q.brass, cut=0.031)
        p.box(1.325, 0.0, 2.656, 0.174, 0.167, 0.287, q.graphite, cut=0.021)
        p.box(1.404, 0.0, 2.699, 0.034, 0.089, 0.057, CAST, cut=0.011)
    for q in stations(q, 90, 45):
        q.drum(2.499, 0.0, 1.627, 0.157, 0.157, 1.81, q.brass, 12)
        q.cable(
            cubic((2.499, 0.0, 2.509), (2.499, 0.0, 3.055), (1.849, 0.0, 2.945), (1.284, 0.0, 2.945), 9),
            0.316,
            q.brass,
            12,
        )
        valve(q.moved(2.499, 0.0, 1.506), 1.55)
        q.drum(2.499, 0.0, 0.831, 0.271, 0.271, 0.345, q.graphite, 12)
        # One articulated scissor arm under each induction lug.
        for s in (-1.0, 1.0):
            q.beam((1.356, s * 0.408, 2.066), (2.208, s * 0.508, 3.756), 0.236, q.graphite, 0.285)
            q.beam((1.452, s * 0.566, 2.117), (2.164, s * 0.659, 3.642), 0.133, q.steel, n=10)


def build(q):
    shell(q)
    pedestal(q)
    for i, p in enumerate(stations(q)):
        trough(p)
        desk(p.moved(yaw=17 if i % 2 else -17), i)
