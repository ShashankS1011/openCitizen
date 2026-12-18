"""Hand tools, repairs and shadow boards fitted to actual workbenches."""

from ..nightlane.metal import radial
from .maintenance import braid, spanner


def ledger(p, *, missing=(1, 3)):
    """Hanging tool roll, empty silhouettes and the actual bent hangers."""
    p.plate(0.763, 0.517, 0.022, p.hide, 0.04, 0.009)
    p.moved(z=0.019).banding(0.736, 0.484, 0.013, 0.014, p.woodgrain, 0.034)
    p.box(0.0, 0.168, 0.031, 0.741, 0.057, 0.027, p.tire, cut=0.013)
    p.moved(z=0.021).studs(0.635, 0.409, 0.027, p.bronze)
    for i in range(5):
        q = p.moved(-0.26 + i * 0.124, 0.122, 0.021, yaw=(-2.0, 5.0, 0.0, 2.0, -11.0)[i])
        r = 0.056 - i * 0.004
        gone = i in missing
        spanner(
            q.moved(z=0.046 if not gone else 0.0),
            0.302 - 0.024 * i,
            r,
            p.red if i % 2 else p.graphite,
            missing=gone,
        )
        q.beam((0.0, -0.749 * r, 0.0), (0.0, -0.749 * r, 0.074), 0.021, p.bronze, n=7)
        q.drum(0.0, -0.749 * r, 0.076, 0.019, 0.019, 0.017, p.steel, 7)
        if i == 4:
            q.box(0.0, -0.117, 0.014, 0.065, 0.044, 0.076, p.woodgrain, cut=0.006)


def lanyard(q):
    # Unequal throws around a weathered metal peg, curled tail at one end.
    for index, (drop, skew) in enumerate(((0.371, -8.0), (0.415, 4.0), (0.332, 12.0))):
        p = q.moved(y=-drop, z=0.025 * index, yaw=skew)
        p.cable(radial(32.0, 392.0, 0.188, 18, 0.0, ry=drop), 0.025, p.tire, 6, False)
    q.beam((0.0, 0.0, -0.157), (0.0, 0.0, 0.086), 0.039, q.steel, n=9)
    q.beam((0.0, 0.0, 0.073), (0.0, 0.059, 0.079), 0.029, q.steel, n=7)
    q.box(0.0, -0.014, 0.063, 0.107, 0.096, 0.057, q.red, cut=0.014)
    braid(
        q,
        [(-0.015, 0.0, 0.017), (-0.387, -0.019, 0.079), (-0.179, -0.741, 0.098), (-0.272, -0.897, 0.069)],
        0.024,
        q.tire,
        9,
    )
    q.beam((-0.269, -0.884, 0.069), (-0.307, -0.918, 0.069), 0.049, q.graphite, n=7)
    q.beam((-0.299, -0.91, 0.069), (-0.346, -0.946, 0.067), 0.033, q.bronze, n=6)


def ticket(q, shade):
    # A repair docket. Keep the writing face a thin edge without fake glyphs.
    q.box(0.0, 0.0, 0.005, 0.202, 0.154, 0.014, q.tire, cut=0.011)
    q.box(0.0, 0.0, 0.013, 0.191, 0.147, 0.009, q.linen, cut=0.008)
    q.box(0.0, 0.063, 0.019, 0.147, 0.018, 0.006, shade, cut=0.004)
    for i, x in enumerate((0.069, 0.117, 0.098)):
        q.box(-0.077 + 0.5 * x, 0.031 - 0.02 * i, 0.017, x, 0.006, 0.003, q.slate)
    q.box(0.067, -0.036, 0.018, 0.024, 0.035, 0.003, shade)


def test_rack(q):
    # Shallow sliding hardware tray. Top bay off its catches.
    q.box(0.0, 0.0, 0.036, 0.427, 0.256, 0.079, q.graphite, cut=0.016)
    q.box(0.0, -0.022, 0.056, 0.397, 0.227, 0.049, q.bronze, cut=0.011)
    for i in range(4):
        p = q.moved(0.092 * i - 0.138, -0.057, 0.085)
        p.drum(0.0, 0.0, 0.017, 0.039, 0.039, 0.056, p.steel, 9)
        p.drum(0.0, 0.0, 0.056, 0.036, 0.036, 0.031, p.slate, 7)
        p.drum(0.0, 0.0, 0.076, 0.014, 0.014, 0.017, p.bronze, 6)
    q.box(0.0, 0.04, 0.094, 0.327, 0.034, 0.031, q.tire, cut=0.012)
    q.box(0.063, 0.04, 0.102, 0.169, 0.039, 0.029, q.red, cut=0.013)
    a = q.moved(0.0, 0.113, 0.068).pitched(99.0)
    a.plate(0.436, 0.236, 0.043, q.graphite, 0.016)
    a.moved(z=0.04).plate(0.387, 0.214, 0.021, q.slate, 0.02)
    for j in range(3):
        a.box(-0.114 + j * 0.114, 0.038, 0.064, 0.068, 0.082, 0.017, q.tire, cut=0.007)
        a.box(-0.117 + j * 0.114, 0.015, 0.074, 0.042, 0.014, 0.013, q.red if j == 2 else q.steel)
    a.box(0.0, -0.048, 0.058, 0.374, 0.063, 0.027, q.graphite, cut=0.008)
    for i in range(7):
        a.box(-0.142 + i * 0.047, -0.048, 0.069, 0.024, 0.039, 0.012, q.bronze if i == 5 else q.slate)
    for x in (-0.157, 0.157):
        q.box(x, 0.113, 0.071, 0.071, 0.049, 0.107, q.steel, cut=0.015)


def turn(m):
    """Repair in progress on the rolling trike drive."""
    q = m.moved(0.567, 1.78, yaw=-18.0)
    tray = q.moved(0.0, 0.0, 0.568)
    test_rack(tray.moved(0.495, -0.751, yaw=-6.0))
    ticket(tray.moved(0.131, -0.78, yaw=22.0), m.orange)
    p = tray.moved(-0.481, -0.774, yaw=-68.0)
    p.box(0.0, 0.0, 0.003, 0.263, 0.483, 0.018, m.hide, cut=0.016)
    for j in range(3):
        spanner(
            p.moved(-0.081 + 0.082 * j, 0.174, 0.017, yaw=3.0 * j - 4.0),
            0.324 - j * 0.031,
            0.041,
            m.red if j == 1 else m.tire,
        )
    for i in range(3):
        a = tray.moved(-0.771 + i * 0.014, -0.751 + i * 0.014, yaw=i * 18.0)
        a.ring(0.0, 0.0, 0.016 + i * 0.027, 0.102, 0.102, 0.016, 0.032, m.graphite, 15)
    q.beam((-0.947, -0.117, 1.427), (-0.981, -0.38, 1.621), 0.047, m.graphite, n=7)
    p = q.elevation(-0.979, -0.41, 1.619)
    lanyard(p)
    # One arched jumper runs athwart, outside the torn-down turbine face.
    p = q.elevation(0.0, 0.0, 0.0)
    braid(
        p,
        [
            (-0.958, 1.517, 0.381),
            (-0.797, 0.821, 0.916),
            (-0.127, 0.619, 0.479),
            (0.373, 0.772, 0.722),
            (0.889, 0.927, 0.733),
            (0.796, 1.212, 0.604),
            (0.739, 1.567, 0.541),
        ],
        0.028,
        m.red,
        11,
    )
    a = q.moved(0.87, -0.546, 0.568)
    a.lathe([(-0.004, 0.081), (0.213, 0.08), (0.218, 0.061), (0.247, 0.051)], m.steel, 12)
    a.drum(0.0, 0.0, 0.273, 0.042, 0.042, 0.063, m.red, 8)
    a.cable([(0.0, 0.0, 0.283), (0.001, 0.0, 0.337), (0.109, 0.012, 0.393)], 0.016, m.bronze, 6)


def splice(m):
    p = m.elevation(-1.159, 0.091, 0.633)
    ledger(p)
    for x in (-0.298, 0.31):
        p.box(x, 0.0, -0.051, 0.067, 0.463, 0.111, p.graphite, cut=0.009)
    p = m.elevation(-0.454, 0.004, 0.865)
    p.box(0.0, 0.0, -0.126, 0.102, 0.14, 0.285, p.graphite, cut=0.023)
    # Coiled loose cable hangs from the open jaws of the feed roller.
    m.beam((-0.483, 0.126, 1.122), (-0.469, 0.281, 1.135), 0.071, m.bronze, n=7)
    p.drum(0.0, 0.0, 0.03, 0.061, 0.061, 0.083, m.steel, 9)
    p.drum(0.0, 0.0, 0.102, 0.063, 0.063, 0.067, m.bronze, 10)
    for j in range(3):
        a = p.moved(y=-0.257, z=0.046 + 0.024 * j, yaw=-7 + 8 * j)
        a.cable(
            radial(27.0, 387.0, 0.133 + j * 0.015, 20, 0.0, ry=0.301 + j * 0.011),
            0.024,
            m.bronze if j == 1 else m.tire,
            6,
            False,
        )
    braid(
        p,
        [
            (0.0, 0.0, 0.052),
            (0.013, -0.303, 0.179),
            (0.132, -0.378, 0.162),
            (-0.252, -0.492, 0.138),
            (-0.849, -0.668, 0.098),
            (-0.982, 0.041, 0.093),
            (-0.906, 0.269, 0.097),
        ],
        0.023,
        m.tire,
    )
    # Tray extended a handspan below the bench.
    p = m.moved(-1.23, 0.022, 1.002)
    p.box(0.0, 0.0, 0.003, 0.551, 0.392, 0.036, m.slate, cut=0.021)
    for x in (-0.212, 0.212):
        p.beam((x, 0.161, -0.146), (x, -0.113, -0.011), 0.027, m.graphite)
    test_rack(p.moved(0.0, -0.027, 0.019, yaw=4.0))
    p = m.elevation(-0.65, 0.103, 1.141)
    p.box(0.0, 0.0, -0.064, 0.242, 0.148, 0.134, m.tire, cut=0.023)
    ticket(p.moved(yaw=-10.0), m.red)


def belts(m):
    p = m.elevation(-1.344, 0.024, 0.947)
    p.box(0.0, 0.0, -0.058, 0.121, 0.131, 0.228, m.steel, cut=0.011)
    for j, u in enumerate((-0.12, 0.154, 0.417, 0.709)):
        a = p.moved(u, 0.0, 0.062, yaw=(2, -3, 6, -2)[j])
        r = 0.092 + 0.011 * j
        a.beam((0.0, 0.0, -0.198), (0.0, 0.0, 0.097), 0.037, m.graphite, n=6)
        a.drum(0.0, 0.0, 0.097, 0.044, 0.044, 0.032, m.steel, 8)
        for k in range(3 if j in (0, 3) else 1):
            s = a.moved(z=0.023 * k)
            drop = 0.289 + 0.031 * k + 0.013 * j
            s.cable(
                radial(19.0, 379.0, r, 22, ry=drop, centre=(0.0, 0.028 - drop)),
                0.024,
                (m.bronze, m.cobalt, m.graphite, m.bronze)[j],
                6,
                False,
            )
        a.box(0.0, 0.0, 0.111, 0.051, 0.031, 0.017, m.red if j == 2 else m.bronze, cut=0.006)
    p.box(0.337, 0.0, -0.05, 1.227, 0.077, 0.071, m.slate, cut=0.016)
    p.box(0.337, 0.0, -0.131, 1.221, 0.053, 0.146, m.graphite, cut=0.021)
    # Crimped tape repair and a slung loose end secured around the handle.
    a = m.elevation(-1.266, 0.218, 1.77)
    braid(
        a,
        [
            (0.0, 0.0, 0.016),
            (-0.331, -0.043, 0.028),
            (-0.069, -0.491, 0.323),
            (0.41, -0.506, 0.327),
            (0.731, -0.511, 0.331),
            (0.616, -0.342, 0.272),
            (0.695, -0.099, 0.028),
        ],
        0.029,
        m.bronze,
        10,
    )
    a.box(0.409, -0.506, 0.335, 0.091, 0.049, 0.053, m.tire, cut=0.012)
    a.box(0.381, -0.506, 0.34, 0.016, 0.053, 0.056, m.red, cut=0.004)
    for x, y in ((0.0, 0.0), (0.695, -0.099)):
        a.drum(x, y, -0.097, 0.052, 0.052, 0.269, m.steel, 9)
