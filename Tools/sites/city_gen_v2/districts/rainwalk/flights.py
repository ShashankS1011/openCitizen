"""Recover rain beneath existing folded stair flights.

The lower gravity filter, intermediate lantern and upper collector are three
independent mounts. Keep the whole middle crossing open beneath the landing.
"""

from math import atan, cos, degrees
from ...nightlane.metal import cubic
from ...harbour.metal import plate
from ...urban_blocks.fabrication import GRATE
from ...urban_blocks.plans import PITCH, TREAD, RISE, RUN
from ..lower_city.cabinets import plant_cluster

SLOPE = PITCH / (TREAD * RISE)
# Vertical offset of the second flight's tread centreline.
RETURN = PITCH - SLOPE * RUN
STYLES = ("silt", "cascade", "turbine")


def lantern(m):
    """Box the existing 519 lm lamp. No second light is installed."""
    p = m.moved(5.60, 0.0, 2.367).pitched(180.0)
    p.plate(1.128, 0.332, 0.034, m.graphite, 0.105)
    p.moved(z=0.031).plate(1.064, 0.288, 0.045, m.bronze, 0.094)
    p.box(0, 0, 0.079, 0.992, 0.24, 0.033, m.tire, True, cut=0.075, segments=2)
    p.box(0.0, 0.0, 0.095, 0.906, 0.191, 0.018, m.warm, cut=0.068, segments=3)
    for x in (-0.353, -0.18, 0.0, 0.18, 0.353):
        p.box(x, 0.0, 0.098, 0.019, 0.241, 0.024, m.steel, cut=0.005)


def collector(m, coat, glow):
    """Paired rain channels clamped to the two actual inner stringers."""

    def z(x):
        return x * SLOPE + RETURN

    for y in (-0.649, 0.649):
        for x in (7.66, 9.07, 10.3):
            # A riser enters the bottom flange, the saddle closes over the pipe.
            p = m.moved(x, y, z(x)).moved(yaw=90.0).pitched(-degrees(atan(SLOPE)))
            p.box(0, 0, -0.348, 0.162, 0.126, 0.135, m.graphite, cut=0.023)
            p.box(0, 0, -0.418, 0.213, 0.094, 0.064, coat, cut=0.018)
        a = (7.36, y, z(7.36) - 0.444)
        b = (10.59, y, z(10.59) - 0.444)
        p = m.along(a, b)
        length = (10.59 - 7.36) * (1.0 + SLOPE**2) ** 0.5
        p.lathe(
            ((0.0, 0.062), (0.04, 0.074), (length - 0.054, 0.074), (length, 0.059)),
            m.graphite,
            n=10,
        )
        for k in (0.15, length * 0.48, length - 0.15):
            p.drum(0.0, 0.0, k, 0.084, 0.084, 0.096, coat, n=10)
            p.drum(0.0, 0.0, k - 0.049, 0.078, 0.078, 0.016, glow, n=10)
        # Thinner exposed return, visually held at each crossbar.
        side = 0.124 if y > 0.0 else -0.124
        m.beam((a[0], y + side, a[2] + 0.007), (b[0], y + side, b[2] + 0.007), 0.047, coat, n=7)
        for x in (7.66, 9.07, 10.30):
            m.box(x, y + side * 0.54, z(x) - 0.438, 0.075, 0.187, 0.067, m.steel, cut=0.012)
    # The collision ribbon follows the incline. Its upper edge meets the steel.
    profile = [
        (x, z(x) + offset)
        for x, offset in ((7.306, -0.535), (10.659, -0.535), (10.659, -0.345), (7.306, -0.345))
    ]
    for y in (-0.649, 0.649):
        plate(m.elevation(), profile, y - 0.142, y + 0.142, -1, True)


def tray(m, trim):
    m.taper(
        2.08,
        0.0,
        0.0,
        2.162,
        2.36,
        0.231,
        ((-0.008, 0.047), (0.036, 0.0), (0.089, 0.0), (0.116, 0.038)),
        m.graphite,
        n=3,
    )
    m.rim(2.08, 0.0, 0.061, 2.175, 2.372, 0.034, 0.246, 0.027, trim)
    m.box(2.06, 0.0, 0.117, 1.926, 2.196, 0.021, GRATE, cut=0.13, segments=2)
    m.solid(2.08, 0.0, 0.048, 2.167, 2.362, 0.11, cut=0.203)
    # Short manifold to each existing steel stringer. No open pipe ends.
    for y in (-0.649, 0.649):
        a = (2.994, y, 1.042)
        b = (2.994, y, 1.293)
        m.beam(a, b, 0.119, m.graphite, n=10)
        m.drum(2.994, y, 1.199, 0.083, 0.083, 0.071, trim, n=12)
        m.drum(2.994, y, 1.08, 0.11, 0.11, 0.081, m.steel, n=12)


def strainer(p, slot):
    """Threaded strainer cap with an inset lever on the accessible face."""
    p.lathe(
        ((-0.019, 0.177), (0.028, 0.177), (0.037, 0.15), (0.072, 0.15), (0.083, 0.14)), p.graphite
    )
    p.drum(0.0, 0.0, 0.083, 0.117, 0.117, 0.017, slot, n=20)
    for j in range(6):
        q = p.moved(yaw=j * 60.0)
        q.drum(0.0, 0.145, 0.044, 0.015, 0.015, 0.025, p.steel, n=6)
    p.box(0.0, 0.0, 0.094, 0.183, 0.059, 0.031, p.tire, cut=0.023)
    p.box(0.0, 0.0, 0.122, 0.157, 0.032, 0.048, p.steel, cut=0.014)
    for x in (-0.063, 0.063):
        p.box(x, 0.0, 0.11, 0.034, 0.039, 0.042, p.steel)


def silt(m):
    """Two-stage separator. A low settling inlet feeds a curved service tank."""
    m.solid(2.616, 0.0, 0.375, 0.965, 2.193, 0.741, cut=0.118)
    m.solid(1.701, 0.0, 0.17, 0.654, 2.129, 0.34, cut=0.105)
    m.solid(2.917, 0.0, 0.893, 0.40, 1.684, 0.32, cut=0.08)
    m.taper(
        2.609,
        0.0,
        0.0,
        0.997,
        2.168,
        0.229,
        ((0.101, 0.055), (0.184, 0.0), (0.633, 0.0), (0.761, 0.084), (0.833, 0.167)),
        m.hull,
        n=3,
    )
    m.taper(
        2.915,
        0.0,
        0.0,
        0.448,
        1.721,
        0.138,
        ((0.732, 0.01), (0.804, 0.0), (0.993, 0.0), (1.081, 0.074)),
        m.darkport,
        n=3,
    )
    m.rim(2.61, 0.0, 0.215, 1.022, 2.193, 0.047, 0.232, 0.062, m.bronze)
    m.box(1.704, 0.0, 0.237, 0.637, 2.096, 0.249, m.slate, cut=0.099, segments=3)
    m.box(1.721, 0.0, 0.368, 0.51, 2.11, 0.033, m.steel, cut=0.083, segments=2)
    m.box(1.719, 0.0, 0.385, 0.467, 1.916, 0.024, GRATE, cut=0.045)
    for y in (-0.642, 0.642):
        m.cable(
            [
                (1.82, y, 0.26),
                (2.049, y, 0.26),
                (2.105, y, 0.308),
                (2.131, y, 0.489),
                (2.231, y, 0.532),
            ],
            0.097,
            m.bronze,
            n=9,
        )
        m.beam((2.0, y, 0.26), (2.087, y, 0.26), 0.129, m.tire, n=8)
    for side in (-1, 1):
        f = m.moved(2.62, -side * 1.08, 0.474, yaw=90.0 * (1 - side)).elevation()
        strainer(f, m.bronze)
        f.box(0.211, -0.02, 0.002, 0.051, 0.28, 0.041, m.tire, cut=0.015)
        f.box(0.211, -0.043, 0.023, 0.018, 0.184, 0.009, m.arc, cut=0.006)
        q = m.moved(1.654, -side * 1.04, 0.245, yaw=90.0 * (1 - side)).elevation()
        q.box(0, 0, 0.012, 0.409, 0.143, 0.043, m.graphite, cut=0.032)
        for x in (-0.136, -0.068, 0.0, 0.068, 0.136):
            q.box(x, 0.008, 0.038, 0.031, 0.096, 0.019, m.steel, cut=0.006)


def cascade(m):
    """Terraced wetland: reed gutter, gravel bed and removable overflow screens."""
    m.taper(2.946, 0, 0.0, 0.293, 1.772, 0.063, ((0.094, 0), (0.958, 0.0), (1.079, 0.048)), m.slate)
    m.solid(2.945, 0.0, 0.553, 0.29, 1.752, 1.091, cut=0.051)
    for i, (x, w, z) in enumerate(
        ((1.512, 0.545, 0.205), (2.091, 0.583, 0.376), (2.664, 0.55, 0.589))
    ):
        q = m.moved(x, 0.0, 0.0)
        q.taper(
            0.0,
            0.0,
            0.0,
            w,
            2.202,
            0.144,
            ((0.096, 0.044), (z - 0.044, 0.0), (z, 0.012)),
            m.bronze if i == 1 else m.hull,
            n=3,
        )
        q.rim(0.0, 0.0, z - 0.025, w + 0.008, 2.219, 0.036, 0.155, 0.054, m.graphite)
        q.box(0.0, 0.0, z + 0.003, w - 0.057, 2.147, 0.023, m.tire, cut=0.112, segments=3)
        q.solid(0.0, 0.0, z * 0.5 + 0.015, w, 2.198, z + 0.03, cut=0.11)
        for j in range(6):
            y = (j - 2.5) * 0.328
            plant_cluster(
                q.moved(0.047 * cos(8 * j + i), y, z + 0.013),
                7 * i + j,
                radius=0.154,
                depth=0.207,
                height=(0.119, 0.233, 0.325)[i] * (0.91 + 0.09 * cos(4 * i + j)),
                leaves=6 if i == 0 else 8,
                flower=m.linen if (3 * i + j) % 7 == 2 else None,
            )
        if i:
            for side in (-1.0, 1.0):
                a = q.moved(0.0, -side * 1.095, z - 0.096, yaw=90.0 * (1 - side)).elevation()
                a.plate(w - 0.24, 0.073, 0.032, m.graphite, 0.026)
                a.box(0.0, 0.0, 0.03, w - 0.294, 0.019, 0.013, m.warm, cut=0.007)
    for y in (-0.649, 0.649):
        m.box(2.761, y, 0.787, 0.128, 0.112, 0.354, m.bronze, cut=0.014)
        m.box(2.822, y, 0.944, 0.21, 0.112, 0.108, m.bronze, cut=0.015)


def turbine(m):
    """Exposed scavenge filter, with braced shroud and backwash wheel."""
    m.solid(1.794, 0.0, 0.194, 0.64, 1.932, 0.389, cut=0.162)
    m.solid(2.664, 0.0, 0.419, 0.797, 2.254, 0.811, cut=0.119)
    m.solid(2.901, 0.0, 0.956, 0.38, 1.72, 0.204, cut=0.058)
    m.box(2.918, 0.0, 0.589, 0.374, 1.773, 0.971, m.graphite, cut=0.112)
    m.box(1.798, 0.0, 0.248, 0.627, 1.947, 0.281, m.tire, cut=0.121, segments=2)
    for x in (1.64, 1.854, 2.04):
        m.box(x, 0.0, 0.397, 0.179, 1.91, 0.04, m.bronze, cut=0.058)
        m.box(x, 0.0, 0.415, 0.127, 1.534, 0.029, GRATE, cut=0.035)
    p = m.elevation(2.612, 0, 0.51)
    p.drum(0.0, 0.0, 0.0, 0.407, 0.407, 2.046, m.slate, n=20)
    for y in (-0.714, -0.214, 0.214, 0.714):
        p.drum(0.0, 0.0, y, 0.423, 0.423, 0.074, m.graphite, n=20)
    for side in (-1, 1):
        q = m.moved(2.612, -side * 1.015, 0.51, yaw=90.0 * (1 - side)).elevation()
        q.lathe(((0.0, 0.403), (0.064, 0.407), (0.094, 0.375), (0.11, 0.349)), m.bronze, n=24)
        q.drum(0.0, 0.0, 0.085, 0.392, 0.392, 0.021, m.orange, n=24)
        q.drum(0.0, 0.0, 0.11, 0.321, 0.321, 0.027, m.tire, n=20)
        q.drum(0.0, 0.0, 0.126, 0.252, 0.252, 0.011, m.orange, n=20)
        q.drum(0.0, 0.0, 0.134, 0.234, 0.234, 0.012, m.tire, n=20)
        for k in range(11):
            a = q.moved(yaw=k * 360 / 11.0)
            plate(
                a,
                [(-0.028, 0.098), (0.027, 0.083), (0.11, 0.244), (0.101, 0.296), (0.03, 0.256)],
                0.138,
                0.154,
                m.slate,
            )
            a.beam((0.002, 0.109, 0.155), (0.061, 0.26, 0.158), 0.019, m.steel, 0.018)
            a.drum(0.0, 0.349, 0.109, 0.015, 0.015, 0.024, m.tire, n=6)
        q.lathe(((0.103, 0.121), (0.158, 0.111), (0.171, 0.081)), m.graphite, n=12)
        q.drum(0.0, 0.0, 0.17, 0.044, 0.044, 0.021, m.steel, n=8)
        u = m.moved(1.86, -side * 0.965, 0.266, yaw=90 * (1 - side)).elevation()
        u.box(0.0, 0.0, 0.022, 0.424, 0.144, 0.075, m.graphite, cut=0.039)
        u.box(0.073, 0.0, 0.067, 0.205, 0.049, 0.027, m.orange, cut=0.019)
        for j in range(3):
            u.drum(-0.15 + j * 0.044, 0.0, 0.066, 0.015, 0.015, 0.031, m.amber, n=8)
    for y in (-0.716, 0.716):
        m.cable(
            cubic((2.34, y, 0.258), (2.013, y, 0.196), (2.091, y, 0.46), (1.91, y, 0.406), 6),
            0.077,
            m.bronze,
        )


def bypass(m, style, trim):
    """Maintenance side on the passage behind the plant. The filter rack opens here."""
    offset = {"cascade": 3.087, "silt": 3.101, "turbine": 3.10}[style]
    p = m.section(offset, 0.0, 0.528)
    p.plate(1.434, 0.376, 0.026, m.graphite, 0.081)
    a = p.moved(-0.39, 0.0, 0.025)
    a.plate(0.521, 0.301, 0.027, m.slate, 0.061)
    a.box(-0.062, 0.0, 0.03, 0.257, 0.212, 0.019, m.tire, cut=0.043)
    for x in (-0.155, -0.094, -0.034, 0.026):
        a.box(x, 0.0, 0.044, 0.033, 0.187, 0.014, trim, cut=0.008)
    a.drum(0.153, 0.0, 0.032, 0.063, 0.063, 0.019, m.graphite, n=12)
    a.drum(0.153, 0.0, 0.044, 0.04, 0.04, 0.011, m.honey, n=10)
    q = p.moved(0.257, 0.0, 0.025)
    q.plate(0.745, 0.294, 0.021, m.tire, 0.067)
    for y in (-0.102, -0.051, 0.0, 0.051, 0.102):
        q.box(0.0, y, 0.029, 0.631, 0.019, 0.022, m.steel, cut=0.005)
    for x in (-0.261, 0.261):
        q.box(x, 0.0, 0.031, 0.033, 0.274, 0.031, m.graphite, cut=0.007)
    p.box(-0.144, -0.249, -0.002, 1.01, 0.072, 0.044, m.graphite, cut=0.021)
    p.box(-0.144, -0.25, 0.026, 0.918, 0.023, 0.021, trim, cut=0.009)


def build(m, style):
    accent = {"silt": m.blue, "cascade": m.bronze, "turbine": m.orange}[style]
    lantern(m)
    collector(m, accent, m.arc if style == "silt" else m.honey)
    tray(m, accent)
    {"silt": silt, "cascade": cascade, "turbine": turbine}[style](m)
    bypass(m, style, accent)
