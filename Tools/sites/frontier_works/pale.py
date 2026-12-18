"""Tycho Deep on Pale. Surface radio astronomy, vacuum handling and heat rejection."""

from __future__ import annotations

from math import asin, pi
import numpy as np

from .stock import (
    BOTH,
    arc,
    band,
    bolt,
    boss,
    box,
    box_between,
    flange,
    frame,
    joint,
    knee,
    lip,
    path,
    pipe,
    point,
    shell,
    strip,
)
from .edge import foundation, service_cover

# The eastern thermal transfer line ends here, beyond the two original lander prisms.
STATION = (-27.55, 113.2, 0.0)
AZ = 18.0
ALT = 32.0
AXLE = 14.48
FOCUS = 7.44
RIM = 10.92
WEB = 1.493


def pier(p, c):
    """Sintered annulus, twelve hold-downs, drive cage and yoke."""
    p.pot(
        (0.0, 0.0, 0.0),
        [(-0.633, 9.341), (0.074, 8.302), (0.18, 7.725), (0.18, 6.682), (0.752, 5.769)],
        "ash",
        n=24,
    )
    c.pot((0.0, 0.0, 0.0), [(-0.32, 8.83), (0.161, 7.763), (0.755, 5.74)], "gun", n=16)
    flange(p, (0.0, 0.0, 0.202), 7.432, 0.117, 0.047, "ridge", n=48)
    flange(p, (0.0, 0.0, 0.198), 7.158, 0.082, 0.046, "orange", n=48)
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (0.671, 5.864),
            (0.94, 5.951),
            (1.199, 5.433),
            (1.39, 5.199),
            (1.987, 5.099),
            (2.188, 4.641),
            (2.712, 4.607),
            (3.076, 4.087),
        ],
        ["gun", "ridge", "pearl", "gun", "ridge", "gun", "pearl"],
        n=36,
    )
    c.pot((0.0, 0.0, 0.0), [(0.716, 5.781), (2.178, 5.117), (3.083, 4.073)], "gun", n=16)
    flange(p, (0.0, 0.0, 1.943), 5.228, 0.328, 0.104, "orange", n=48)
    flange(p, (0.0, 0.0, 2.472), 4.752, 0.198, 0.196, "brass", n=48)
    for i in range(12):
        k = p.place(yaw=30.0 * i)
        k.polygon(
            [
                (4.807, -0.791),
                (6.512, -0.455),
                (6.863, -0.254),
                (6.863, 0.239),
                (6.501, 0.469),
                (4.807, 0.821),
            ],
            0.131,
            0.911,
            "ridge",
            chamfer=0.046,
        )
        k.brace((5.0, 0.0, 1.763), (6.461, 0.0, 0.863), 0.427, 0.42, "pearl", bevel=0.063)
        for s in BOTH:
            bolt(k, (5.84, s * 0.411, 0.953), 0.092, "inox")
        bolt(k, (6.517, 0.0, 0.964), 0.153, "orange")
        flange(k, (0.0, 0.0, 1.621), 5.226, 0.191, 0.332, "pearl" if i % 4 else "blue", n=5, a=-9.0, b=9.0)
        for j in range(4):
            q = k.place(yaw=7.5 * j - 11.25)
            box(q, (4.723, 0.0, 2.223), (0.309, 0.255, 0.348), "gun")
    # The drive frame swivels on the same vertical axis as the dish.
    q = p.place(yaw=AZ)
    qc = c.place(yaw=AZ)
    q.tile((0.0, 0.0, 3.331), (9.741, 5.038, 0.866), "ridge", 0.872, 0.097)
    q.tile((0.0, 0.0, 3.789), (9.191, 4.834, 0.279), "pearl", 0.813, 0.059)
    box(qc, (0.0, 0.0, 3.423), (9.439, 4.807, 0.914))
    for s in BOTH:
        k = q.place((4.073 * s, 0.0, 0.0))
        kc = qc.place((4.073 * s, 0.0, 0.0))
        # Each spar narrows toward its trunnion. An accessible void under the drive
        # separates the two legs. Offsets leave room for the rocking counterweight.
        for d in BOTH:
            a = (0.0, d * 1.904, 3.722)
            b = (0.0, d * 0.327, AXLE)
            k.brace(a, b, 1.039, 0.823, "gun", bevel=0.074)
            box_between(kc, a, b, 1.027, 0.812)
            k.brace(
                (s * 0.369, d * 2.224, 3.877),
                (s * 0.372, d * 0.703, AXLE - 0.254),
                0.361,
                0.432,
                "pearl",
                bevel=0.042,
            )
            pipe(
                k,
                (-s * 0.5, d * 2.026, 3.879),
                (-s * 0.5, d * 0.517, AXLE - 0.103),
                0.154,
                "brass",
                bands=(0.237, 0.558, 0.862),
            )
        for j, t in enumerate((0.124, 0.339, 0.544, 0.744)):
            z = 3.71 + (AXLE - 3.7) * t
            x = 1.9 - 1.571 * t
            k.brace((0.0, -x, z), (0.0, x, z), 0.64, 0.217, "ridge", bevel=0.021)
            a = -1.0 if j % 2 else 1.0
            k.brace((0.0, x * a, z), (0.0, -(x - 0.347) * a, z + 2.119), 0.239, 0.239, "orange", bevel=0.026)
        k.tile((0.141 * s, 0.0, 5.41), (1.151, 3.317, 2.738), "pearl", 0.311, 0.071)
        box(kc, (0.141 * s, 0.0, 5.41), (1.15, 3.252, 2.722))
        for slot in range(6):
            lip(k, (s * 0.763, 0.0, 4.83 + slot * 0.254), (0.103, 2.574, 0.113), "gun", "ridge", 0.023)
        k.tile((0.213 * s, 0.0, 7.227), (0.879, 2.271, 0.552), "blue", 0.215, 0.049)
        k.place((0.0, 0.0, AXLE), pitch=s * 90.0).disc((0.0, 0.0, 0.167), 1.546, 1.383, "gun", n=24, b=0.113)
        boss(k.place((s * 0.963, 0.0, AXLE), pitch=s * 90.0), (0.0, 0.0, 0.0), 1.446, "pearl", bolts=12, n=24)
        flange(
            k.place((s * 1.127, 0.0, AXLE), pitch=s * 90.0),
            (0.0, 0.0, 0.0),
            1.166,
            0.129,
            0.128,
            "orange",
            n=32,
        )
        k.tube(
            path(
                (s * 0.6, -0.694, AXLE - 0.5),
                (s * 1.217, -1.394, AXLE - 1.216),
                (s * 0.828, 0.372, 9.0),
                (s * 0.573, 0.622, 7.18),
                n=14,
            ),
            0.114,
            "rubber",
            n=10,
        )
    q.rod((-5.117, 0.0, AXLE), (5.117, 0.0, AXLE), 0.779, "ridge", n=24)
    box(qc, (0.0, 0.0, AXLE), (10.227, 1.651, 1.689))
    # Cable drum to the right of the yoke.
    lip(q, (0.438, 1.271, 4.744), (2.476, 2.029, 1.693), "blue", "gun", 0.228)
    for s in BOTH:
        q.brace(
            (0.46 + 1.001 * s, 1.368, 5.396),
            (0.46 + 0.783 * s, 2.716, 6.269),
            0.276,
            0.349,
            "gun",
            bevel=0.039,
        )
    pipe(
        q,
        (-0.629, 2.688, 6.211),
        (1.591, 2.688, 6.211),
        0.319,
        "brass",
        bands=(0.06, 0.92),
        trim="pearl",
        n=18,
    )
    box(qc, (0.451, 1.298, 4.749), (2.478, 1.996, 1.711))


def _height(r):
    return WEB + r * r / (4.0 * FOCUS)


def _panel(r, a, d=0.0):
    a = np.radians(a)
    return point(r * np.cos(a), r * np.sin(a), _height(r) + d)


def dish(p, c):
    """Segmented, 21.84 m receiving aperture. Its four stays converge at the focus."""
    # Local +Z through the feed, X along the fixed axle.
    pose = (0.0, 0.0, AXLE)
    q = p.place(pose, yaw=AZ, roll=90.0 - ALT)
    qc = c.place(pose, yaw=AZ, roll=90.0 - ALT)
    q.pot(
        (0.0, 0.0, 0.0),
        [(-1.19, 1.2), (-0.61, 1.714), (0.976, 1.697), (1.38, 1.84), (1.746, 1.708), (1.802, 1.136)],
        ["gun", "blue", "ridge", "gun", "orange"],
        n=32,
    )
    q.disc((0.0, 0.0, 1.821), 1.552, 0.108, "gun", n=32, b=0.026)
    flange(q, (0.0, 0.0, 1.892), 1.314, 0.147, 0.123, "inox", n=32)
    boss(q, (0.0, 0.0, 1.851), 0.955, "pearl", bolts=12, n=28)
    q.disc((0.0, 0.0, 2.223), 0.296, 0.292, "brass", n=14, b=0.046)
    qc.disc((0.0, 0.0, 0.28), 1.733, 2.981, "gun", n=12, b=0.0)
    for i in range(24):
        k = q.place(yaw=15.0 * i)
        # Each plate is independent and has a small real joint to allow expansion.
        u = np.linspace(-7.382, 7.382, 5)[None, :]
        for j, (a, b) in enumerate(((1.754, 5.216), (5.256, 8.18), (8.22, RIM))):
            v = np.linspace(a, b, 6)[:, None]
            panel = _panel(v, u)
            coat = "pearl"
            if i % 7 == 3 and j == 1:
                coat = "inox"
            if i in (0, 11, 12, 22) and j == 2:
                coat = "ivory"
            strip(k, panel, coat, 0.088, trim="ridge")
        # Backing ribs and ring braces follow the parabola, never shadow the face.
        spoke = k.place(yaw=-7.5)
        r = np.linspace(1.678, RIM, 11)
        outer = _panel(r, 0.0, -0.117)
        lower = _panel(r, 0.0, -1.197 + 0.622 * (r / RIM) ** 2)
        spoke.tube(outer, 0.089, "ridge", n=7)
        spoke.tube(lower, 0.079, "brass" if i % 3 == 0 else "gun", n=7)
        for j in range(0, 10, 2):
            spoke.brace(outer[j], lower[j + 1], 0.067, 0.069, "ridge", bevel=0.0)
            spoke.brace(outer[j + 2], lower[j + 1], 0.067, 0.069, "ridge", bevel=0.0)
        # Protective ceramic edge cassettes on every other station.
        if not i % 2:
            for a, coat in ((0.0, "gun"), (0.118, "orange" if i % 4 == 0 else "ivory")):
                flange(
                    k,
                    (0.0, 0.0, _height(RIM) - 0.294 + a),
                    RIM + 0.194,
                    0.266,
                    0.167,
                    coat,
                    n=4,
                    a=-7.32,
                    b=7.32,
                )
        # Coarse physics fans under the same aperture profile.
        radii = np.array([1.67, 4.88, 7.713, RIM + 0.054])[:, None]
        strip(qc.place(yaw=15.0 * i), _panel(radii, np.array([[-7.5, 7.5]]), -0.154), "gun", 0.403)
    for r in (3.533, 5.217, 8.19, 10.878):
        q.tube(arc(r, _height(r) - 0.183, n=72), 0.11, "gun", n=8, loop=True)
        if r > 5.0:
            q.tube(arc(r, _height(r) - 1.192 + 0.62 * (r / RIM) ** 2, n=72), 0.101, "inox", n=8, loop=True)
    q.tube(arc(RIM + 0.047, _height(RIM) - 0.016, n=96), 0.115, "gun", n=10, loop=True)
    # Open triangular feed stays and a deeply shadowed horn.
    focus = WEB + FOCUS
    for i in range(4):
        k = q.place(yaw=90.0 * i + 37.5)
        for d in BOTH:
            start = (8.912, d * 0.566, _height(8.93))
            target = (0.372, d * 0.228, focus + 0.481)
            pipe(k, start, target, 0.069, "gun", bands=(0.142, 0.861), trim="inox", n=9)
            joint(
                k, start, np.array(start) * 0.947 + np.array(target) * 0.053, 0.103, "ridge", "orange", n=11
            )
        k.brace(
            (8.876, -0.634, _height(8.921)), (8.876, 0.634, _height(8.921)), 0.177, 0.183, "gun", bevel=0.02
        )
        k.rod((0.29, 0.0, focus + 0.528), (4.927, 0.425, focus - 1.764), 0.03, "brass", n=7)
    q.pot(
        (0.0, 0.0, focus),
        [(-0.14, 0.721), (0.119, 0.729), (0.47, 0.394), (1.39, 0.346), (1.54, 0.271)],
        ["gun", "brass", "ivory", "ridge"],
        n=24,
    )
    q.disc((0.0, 0.0, focus + 1.639), 0.214, 0.149, "orange", n=18, b=0.017)
    flange(q, (0.0, 0.0, focus - 0.116), 0.747, 0.071, 0.13, "inox", n=24)
    qc.disc((0.0, 0.0, focus + 0.56), 0.651, 1.351, "gun", n=12, b=0.0)
    # The off-axis counterweight sits behind the trunnion, between yoke cheeks.
    for s in BOTH:
        q.brace((s * 1.007, 0.0, -0.73), (s * 1.279, 0.0, -3.879), 0.443, 0.456, "ridge", bevel=0.045)
        k = q.place((s * 1.279, 0.0, -3.617))
        k.tile((0.0, 0.0, 0.0), (1.546, 1.749, 1.467), "blue", 0.243, 0.053)
        for x in (-0.5, 0.0, 0.5):
            k.tile((x, 0.0, 0.0), (0.102, 1.849, 1.563), "brass", 0.041, 0.011)
        box(qc, (s * 1.279, 0.0, -3.617), (1.536, 1.724, 1.443))


def track(p, c):
    """An uninterrupted 38.4 m service run from the existing east road to the pier."""

    # X contracts smoothly at both ends. Width is always greater than four metres.
    def line(t, x=0.0, z=0.06):
        return point(x - 6.0 * t * t * (3.0 - 2.0 * t), 0.031 + 38.39 * t, z)

    for j in range(8):
        a = j / 8
        b = (j + 1) / 8
        r = np.array([line(a, -2.22), line(a, 2.22), line(b, 2.22), line(b, -2.22)])
        # Recess the ends 2 mm under the expansion joint. The collision
        # slab remains continuous and the render faces never coincide.
        visible = r[:, :2].copy()
        visible[:, 1] += [0.002, 0.002, -0.002, -0.002]
        p.polygon(visible, -0.326, 0.053, "ash")
        c.polygon(r[:, :2], -0.171, 0.067, "gun")
        t = np.array(
            [line(a + 0.001, -1.824), line(a + 0.001, 1.824), line(b - 0.001, 1.824), line(b - 0.001, -1.824)]
        )
        p.polygon(t[:, :2], 0.05, 0.068, "ridge" if j in (0, 7) else "ash")
        for s in BOTH:
            x = s * 1.97
            p.brace(line(a, x, 0.063), line(b, x, 0.063), 0.14, 0.041, "gun", bevel=0.005)
            p.brace(line(a + 0.002, x, 0.083), line(a + 0.036, x, 0.083), 0.073, 0.016, "orange", bevel=0.0)
            for d in (0.0, 0.012, 0.024):
                box(p, line(a + 0.007 + d, s * 1.466, 0.071), (0.476, 0.186, 0.024), "ridge")
        if j in (1, 4, 6):
            middle = line((a + b) * 0.5)
            k = p.place(middle, yaw=11.0)
            lip(k, (0.0, 0.0, 0.013), (2.971, 0.925, 0.016), "gun", "inox", 0.065)
            for i in range(13):
                box(k, ((i - 6) * 0.204, 0.0, 0.021), (0.116, 0.663, 0.016), "ridge")
    # Sealed cable trough with removable transverse lids on the sunward side.
    for j in range(6):
        a, b = j / 6, (j + 1) / 6
        p.brace(line(a, -2.671, 0.029), line(b, -2.671, 0.029), 0.674, 0.366, "ridge", bevel=0.031)
        box_between(c, line(a, -2.671, 0.029), line(b, -2.671, 0.029), 0.664, 0.363)
        # Swage across each segment join. The two end caps are 76 mm
        # apart, enclosed in the coupling, with no coplanar internal faces.
        if j:
            p.disc(line(a, -2.671, 0.235), 0.251, 0.483, "gun", n=10, b=0.013)
            p.disc(line(a, -2.671, 0.483), 0.197, 0.037, "blue", n=10, b=0.006)
        pipe(
            p,
            line(a + 0.001, -2.671, 0.284),
            line(b - 0.001, -2.671, 0.284),
            0.116,
            "brass",
            bands=(0.183, 0.494, 0.82),
            trim="gun",
            n=9,
        )
        for t in (a + 0.039, a + 0.112):
            k = p.place(line(t, -2.671, 0.198), yaw=11.0)
            lip(k, (0.0, 0.0, 0.118), (0.733, 0.876, 0.283), "pearl", "ridge", 0.063)
            box(k, (0.0, 0.0, 0.269), (0.497, 0.254, 0.039), "blue")


def guide(p, c):
    """Recessed navigation lamp. The short hood shields it from the black sky."""
    p.pot((0.0, 0.0, 0.0), [(-0.4, 0.512), (0.111, 0.444), (0.187, 0.326), (0.277, 0.289)], "ash", n=10)
    box(c, (0.0, 0.0, 0.604), (0.533, 0.537, 1.364))
    p.disc((0.0, 0.0, 0.299), 0.311, 0.108, "gun", n=12)
    p.tile((0.0, 0.0, 0.684), (0.412, 0.389, 0.772), "pearl", 0.127, 0.051)
    p.tile((0.0, 0.0, 0.689), (0.454, 0.411, 0.183), "orange", 0.129, 0.026)
    p.tile((0.0, 0.0, 1.056), (0.523, 0.472, 0.169), "gun", 0.089, 0.031)
    p.tile((0.0, 0.0, 1.218), (0.377, 0.382, 0.223), "ridge", 0.094, 0.029)
    for s in BOTH:
        k = p.place(yaw=90 + 90 * s)
        k.place((0.0, 0.139, 1.211), roll=-14.0).tile(
            (0.0, 0.0, 0.0), (0.284, 0.119, 0.147), "peep", 0.039, 0.013
        )
    p.tile((0.0, 0.0, 1.373), (0.599, 0.649, 0.159), "gun", 0.126, 0.041)


def helm(p, c):
    """Thermal locks outside the open double doors. The original aperture remains 2.5 m."""
    lip(p, (0.0, 0.476, 3.399), (5.46, 1.761, 0.398), "pearl", "ridge", 0.151)
    box(c, (0.0, 0.458, 3.363), (5.399, 1.753, 0.376))
    for s in BOTH:
        k = p.place((s * 2.339, 0.0, 0.0))
        k.tile((0.0, 0.351, 0.339), (0.882, 1.836, 0.587), "ridge", 0.163, 0.047)
        k.tile((0.0, 0.406, 1.89), (0.755, 1.249, 2.858), "pearl", 0.176, 0.063)
        box(c, (2.307 * s, 0.369, 1.67), (0.718, 1.301, 3.228))
        f = k.front(0.0, 1.013, 1.787)
        f.tile((0.0, 0.0, 0.0), (0.649, 2.318, 0.172), "gun", 0.227, 0.042)
        f.tile((0.0, -0.608, 0.064), (0.51, 0.872, 0.191), "blue", 0.132, 0.029)
        for j in range(5):
            box(f, (0.0, -0.378 - j * 0.119, 0.17), (0.37, 0.062, 0.042), "ridge")
        f.tile((0.0, 0.671, 0.103), (0.528, 0.739, 0.193), "orange", 0.061, 0.024)
        boss(f, (0.0, 0.134, 0.101), 0.236, "inox", bolts=8)
        for x in (-0.133, 0.0, 0.133):
            f.tile((x, 0.69, 0.218), (0.067, 0.447, 0.066), "pearl", 0.022, 0.009, 1)
        k.brace((s * 0.674, 0.342, 0.254), (s * 0.101, 0.413, 2.906), 0.3, 0.236, "ridge", bevel=0.038)
        k.rod((s * 0.449, 0.714, 0.5), (s * 0.449, 0.714, 2.786), 0.063, "brass")
        k.tube(
            [
                (s * 0.398, 0.714, 2.745),
                (s * 0.417, 0.714, 3.356),
                (s * 0.27, 0.714, 3.714),
                (-s * 0.046, 0.714, 3.827),
                (-s * 0.664, 0.714, 3.817),
            ],
            0.098,
            "rubber",
        )
        # Two independent mating cheeks. The centre is a clear void.
        lip(k, (-0.511 * s, 1.119, 1.656), (0.345, 0.209, 2.976), "gun", "inox", 0.069)
        k.brace((-0.511 * s, 1.139, 2.723), (-1.033 * s, 1.143, 3.218), 0.226, 0.199, "orange", bevel=0.025)
        for z in (0.574, 1.996, 2.537):
            lip(k, (-0.508 * s, 1.228, z), (0.369, 0.231, 0.199), "orange", "gun", 0.044)
    # Armoured shutter drum, two hoses and the external docking seam.
    pipe(
        p,
        (-1.881, 0.693, 3.807),
        (1.881, 0.693, 3.807),
        0.318,
        "ridge",
        bands=(0.039, 0.313, 0.874, 0.956),
        trim="blue",
        n=20,
    )
    for s in BOTH:
        p.disc((s * 1.946, 0.0, 3.777), 0.286, 0.716, "pearl", n=14, b=0.073)
        flange(p, (s * 1.946, 0.0, 3.966), 0.313, 0.063, 0.147, "brass", n=14)
    q = p.front(0.0, 1.353, 3.352)
    q.tile((0.0, 0.0, 0.0), (3.62, 0.393, 0.152), "gun", 0.128, 0.036)
    for x in np.linspace(-1.477, 1.477, 9):
        q.tile((x, 0.0, 0.088), (0.212, 0.105, 0.069), "spark", 0.026, 0.012, 1)
    # The side lines carry the seal heaters back to the original airlock.
    for y in (-0.096, -2.027, -4.351):
        lip(p, (0.0, y, 3.218), (4.318, 0.323, 0.477), "gun", "pearl", 0.067)
    for s in BOTH:
        pipe(
            p,
            (s * 1.396, -5.88, 3.432),
            (s * 1.396, 0.477, 3.432),
            0.131,
            "brass",
            bands=(0.19, 0.522, 0.873),
        )


def boot(p, c):
    """Dust grilles and servicing plates between the airlock and the old transport road."""
    k = p.place((-0.596, -2.936, 0.0))
    k.polygon(
        [
            (-3.337, -0.936),
            (-2.717, -1.772),
            (2.668, -1.772),
            (3.511, -0.725),
            (3.511, 1.151),
            (2.896, 1.996),
            (-2.796, 1.996),
            (-3.337, 1.279),
        ],
        -0.025,
        0.012,
        "gun",
    )
    for s in BOTH:
        a = k.place((1.318 * s, 0.112, 0.0))
        lip(a, (0.0, 0.0, 0.014), (2.51, 3.281, 0.019), "ridge", "inox", 0.102)
        for x in (-0.911, 0.941):
            box(a, (x, 0.0, 0.026), (0.091, 3.01, 0.018), "gun")
        for y in np.linspace(-1.33, 1.33, 15):
            box(a, (0.0, y, 0.027), (1.598, 0.098, 0.017), "gun")
        box(a, (1.071 * s, 0.123, 0.028), (0.108, 2.573, 0.018), "orange")
    for x in (-2.446, 2.444):
        lip(p, (x, 2.686, 0.009), (0.173, 5.341, 0.017), "gun", "inox", 0.038)
        box(p, (x, 2.253, 0.021), (0.102, 3.937, 0.013), "orange")
    for y in (0.212, 5.264):
        box(p, (0.0, y, 0.014), (4.698, 0.241, 0.021), "gun")
        for j in range(6):
            q = p.place((-1.817 + j * 0.721, y, 0.026), yaw=-18.0)
            box(q, (0.0, 0.0, 0.0), (0.311, 0.106, 0.012), "inox")
    for j in range(6):
        q = p.place((1.976, 0.868 + 0.739 * j, 0.0))
        box(q, (0.0, 0.0, 0.012), (0.217, 0.357, 0.021), "ridge")
    service_cover(p.place((0.0, 2.71, 0.0), yaw=15.0), c, "orange")


def road(p, c):
    """Bolted thermal expansion joints on the old sintered carriageway."""
    for s in BOTH:
        k = p.place((0.0, 2.313 * s, 0.0))
        box(k, (0.0, 0.0, 0.006), (7.981, 0.274, 0.019), "ridge")
        box(k, (0.0, -0.076 * s, 0.017), (7.916, 0.044, 0.01), "pearl")
        for x in (-2.877, 0.331):
            lip(k, (x, 0.0, 0.018), (0.731, 0.38, 0.017), "gun", "brass", 0.029)
            box(k, (x, 0.0, 0.031), (0.491, 0.113, 0.014), "orange")
    lip(p, (3.75, 0.0, 0.008), (0.192, 4.228, 0.014), "gun", "ridge", 0.033)
    for j in range(9):
        box(p, (3.75, (j - 4) * 0.449, 0.019), (0.173, 0.328, 0.014), "ridge")


def radiator(p, c):
    """A paired folding radiator. Hollow heat pipes on both backs reach the common sill."""
    p.tile((0.0, 0.0, 0.192), (6.942, 1.579, 0.496), "ridge", 0.294, 0.084)
    for x in (-2.746, 0.0, 2.746):
        k = p.place((x, 0.0, 0.0))
        k.tile((0.0, 0.0, 0.492), (0.709, 1.937, 0.282), "pearl", 0.114, 0.043)
        for s in BOTH:
            bolt(k, (0.0, s * 0.762, 0.637), 0.122, "gun")
    pipe(p, (-3.28, 0.0, 0.888), (3.28, 0.0, 0.888), 0.327, "brass", bands=(0.17, 0.841), trim="blue", n=18)
    box(c, (0.0, 0.0, 0.381), (6.842, 1.634, 0.982))
    for side in BOTH:
        k = p.place((side * 1.601, 0.0, 0.907), roll=side * 14.0)
        ch = c.place((side * 1.601, 0.0, 0.907), roll=side * 14.0)
        k.tile((0.0, 0.0, 0.277), (3.086, 0.695, 0.554), "gun", 0.191, 0.041)
        for d in BOTH:
            pipe(
                k,
                (1.378 * d, 0.0, 0.081),
                (1.378 * d, 0.0, 6.749),
                0.139,
                "gun",
                bands=(0.23, 0.77),
                trim="brass",
                n=10,
            )
            k.rod((1.378 * d, 0.177, 0.419), (1.378 * d, 0.177, 6.583), 0.062, "brass")
        box(ch, (0.0, 0.0, 3.638), (2.931, 0.341, 6.739))
        for i in range(9):
            z = 1.004 + i * 0.666
            q = k.place((0.0, 0.0, z))
            # Inconel face on a black heat sink. White backs pick up the local sun.
            q.tile((0.0, 0.0, 0.0), (2.647, 0.196, 0.627), "ridge", 0.04, 0.013, 1)
            q.tile((0.0, -0.117, 0.016), (2.598, 0.069, 0.534), "pearl", 0.025, 0.01, 1)
            for x in (-0.717, 0.0, 0.711):
                box(q, (x, -0.157, 0.016), (0.042, 0.021, 0.514), "gun")
            q.tube(
                [
                    (-1.35, 0.201, -0.167),
                    (-1.106, 0.213, -0.019),
                    (-0.98, 0.213, 0.068),
                    (0.992, 0.213, 0.068),
                    (1.12, 0.213, 0.023),
                    (1.347, 0.208, -0.158),
                ],
                0.048,
                "brass",
                n=7,
            )
        k.tile((0.0, 0.0, 6.823), (3.11, 0.438, 0.31), "pearl", 0.093, 0.039)
        k.tile((0.0, 0.0, 6.982), (2.841, 0.307, 0.12), "orange", 0.063, 0.024)
        k.brace((-1.373, 0.29, 2.011), (1.393, 0.294, 4.952), 0.108, 0.097, "gun", bevel=0.013)
        k.brace((1.373, 0.29, 2.011), (-1.393, 0.294, 4.952), 0.109, 0.098, "gun", bevel=0.013)
        c0 = p.place((side * 3.041, 0.0, 0.87), pitch=side * 90.0)
        boss(c0, (0.0, 0.0, 0.256), 0.398, "orange", bolts=8)
    lip(p, (0.0, 0.181, 1.17), (0.585, 0.834, 0.913), "blue", "gun", 0.133)


def skid(p, c):
    p.tile((0.0, 0.0, 0.036), (8.32, 3.349, 0.719), "ash", 0.662, 0.143)
    p.tile((0.0, 0.0, 0.406), (7.682, 2.781, 0.208), "ridge", 0.451, 0.057)
    box(c, (0.0, 0.0, 0.201), (8.019, 3.081, 0.638))
    for x in (-3.461, -1.821, 1.192, 3.417):
        p.brace((x, -1.126, 0.394), (x, -2.018, -0.143), 0.787, 0.393, "ash", bevel=0.045)
        p.brace((x, 1.126, 0.394), (x, 1.974, -0.143), 0.722, 0.389, "ridge", bevel=0.049)
        box(p, (x, -1.343, 0.409), (0.525, 0.148, 0.097), "orange")


def bus(p, c):
    """The field bank's paired thermal umbilical, below foot level between skids."""
    a, b = (-39.2, 81.6, 0.545), (-45.6, 88.2, 0.545)
    for q in (a, b):
        # Buried between units, rising into two sealed joints at each plinth.
        p.pot((q[0], q[1], 0.0), [(-0.33, 0.47), (0.35, 0.62), (0.83, 0.472)], "ridge", n=12)
    # Linked return from pier to both radiator feet, far outside the road.
    q0 = (-39.945, 82.553, 0.525)
    q1 = (-44.66, 87.439, 0.525)
    for q in (q0, q1):
        lip(p, q, (0.866, 0.923, 0.481), "blue", "gun", 0.063)
        boss(p, (*q[:2], 0.787), 0.247, "pearl", bolts=5)
    pipe(p, q0, q1, 0.199, "brass", bands=(0.165, 0.751), trim="gun")
    box_between(c, q0, q1, 0.42, 0.414)
    for end in ((-33.372, 109.025, 0.271), (-25.987, 80.57, 0.254)):
        lip(p, end, (0.861, 0.968, 0.574), "gun", "blue", 0.119)
        box(c, end, (0.821, 0.942, 0.527))
        p.disc((*end[:2], end[2] + 0.298), 0.316, 0.061, "blue", n=10)
    for line in (
        np.array([(-43.959, 91.12, 0.261), (-41.37, 96.473, 0.191), (-33.372, 109.025, 0.294)]),
        np.array([(-35.941, 82.61, 0.329), (-33.87, 80.57, 0.284), (-25.987, 80.57, 0.286)]),
    ):
        for a, b in zip(line, line[1:]):
            p.brace(a - [0.0, 0.0, 0.257], b - [0.0, 0.0, 0.257], 0.781, 0.622, "ridge", bevel=0.041)
            box_between(c, a - [0.0, 0.0, 0.21], b - [0.0, 0.0, 0.21], 0.748, 0.563)
            pipe(p, a, b, 0.156, "brass", bands=(0.17, 0.464, 0.778), trim="gun")
        lip(p, line[1], (1.336, 1.003, 0.847), "pearl", "blue", 0.142)


def dewar(p, c):
    """Spherical vault service collar, with four lifting ears and a vapor header riser."""
    flange(p, (0.0, 0.0, 7.388), 3.362, 0.589, 0.268, "ridge", n=32)
    flange(p, (0.0, 0.0, 7.547), 3.186, 0.391, 0.167, "brass", n=32)
    for i in range(8):
        k = p.place(yaw=i * 45.0)
        rail = np.array(
            [
                (3.881, 0.0, 4.87),
                (3.873, 0.0, 5.631),
                (3.602, 0.0, 6.436),
                (3.29, 0.0, 7.117),
                (2.988, 0.0, 7.626),
                (2.484, 0.0, 8.103),
                (1.098, 0.0, 8.854),
            ]
        )
        k.tube(rail, 0.11, "gun", n=9)
        if i % 2 == 0:
            k.brace((3.875, 0.0, 4.77), (3.921, 0.0, 6.743), 0.269, 0.259, "blue", bevel=0.03)
            k.brace((3.923, 0.0, 6.716), (3.038, 0.0, 7.637), 0.256, 0.239, "blue", bevel=0.027)
            boss(k.place((3.91, 0.0, 5.94), pitch=90.0), (0.0, 0.0, 0.156), 0.223, "pearl", bolts=4)
        panel = np.stack(
            [arc(3.078, 7.537, 3.0, 42.0, 6), arc(2.42, 8.19, 3.0, 42.0, 6), arc(1.199, 8.927, 3.0, 42.0, 6)]
        )
        strip(k, panel, "pearl" if i % 3 else "inox", 0.092, trim="gun")
    p.pot(
        (0.0, 0.0, 0.0),
        [(8.342, 1.412), (8.971, 1.309), (9.236, 1.232), (9.42, 0.719)],
        ["gun", "orange", "ridge"],
        n=18,
    )
    pipe(p, (0.0, 0.0, 9.241), (0.0, 0.0, 11.391), 0.376, "brass", bands=(0.13, 0.72), trim="gun", n=12)
    p.disc((0.0, 0.0, 11.217), 0.702, 0.65, "blue", n=12, b=0.054)


def capsule(p, c):
    """Mechanical end protection on horizontal storage pods, following their spun ends."""
    q = p.place((-7.0, 0.0, 2.1), pitch=-90.0)
    flange(q, (0.0, 0.0, -0.582), 1.532, 0.387, 0.24, "gun", n=24)
    flange(q, (0.0, 0.0, -0.404), 1.33, 0.181, 0.178, "pearl", n=24)
    for i in range(6):
        k = q.place(yaw=60.0 * i)
        k.brace((1.396, 0.0, -0.536), (0.409, 0.0, 0.246), 0.174, 0.129, "ridge", bevel=0.019)
        bolt(k, (1.266, 0.0, -0.286), 0.089, "orange")
    boss(q, (0.0, 0.0, 0.167), 0.679, "pearl", bolts=9, n=24)
    q.disc((0.0, 0.0, 0.449), 0.197, 0.139, "orange", n=10, b=0.022)
    # Return rail bolted to the two original tank support straps.
    for x in (-5.39, -0.613):
        p.brace((x, -1.48, 2.412), (x, -1.016, 3.66), 0.172, 0.138, "ridge", bevel=0.014)
        p.brace((x, 1.49, 2.42), (x, 1.016, 3.66), 0.172, 0.138, "ridge", bevel=0.014)
    for s in BOTH:
        pipe(
            p,
            (-5.501, s * 1.019, 3.578),
            (-0.502, s * 1.019, 3.578),
            0.072,
            "brass",
            bands=(0.273, 0.661),
            n=9,
        )


def recovery(p, c):
    """Raised vapor line from the three storage crowns to the existing ore plant."""
    # Rows of spheres are at y = 76, 86.5 and 97.
    pipe(
        p,
        (9.0, 76.0, 11.193),
        (9.0, 97.0, 11.193),
        0.279,
        "pearl",
        bands=(0.12, 0.38, 0.62, 0.88),
        trim="blue",
        n=16,
    )
    box_between(c, (9.0, 76.0, 11.193), (9.0, 97.0, 11.193), 0.557, 0.559)
    for s in BOTH:
        pipe(
            p,
            (9.0 + s * 0.446, 76.0, 11.071),
            (9.0 + s * 0.446, 97.0, 11.071),
            0.127,
            "brass",
            bands=(0.12, 0.38, 0.62, 0.88),
        )
    line = [
        (9.0, 86.5, 11.214),
        (24.96, 86.5, 11.214),
        (25.45, 86.5, 11.154),
        (25.812, 86.5, 10.89),
        (25.981, 86.5, 10.38),
        (25.982, 86.5, 8.182),
        (26.134, 86.5, 7.676),
        (26.606, 86.5, 7.35),
        (28.395, 86.5, 7.35),
    ]
    p.tube(line, 0.387, "ridge", n=14)
    box_between(c, (9.0, 86.5, 11.214), (25.64, 86.5, 11.214), 0.801, 0.817)
    for s in BOTH:
        p.tube(np.array(line) + [0.0, s * 0.512, 0.0], 0.15, "brass", n=10)
        p.brace(
            (9.0, 86.5 + s * 0.531, 10.625),
            (24.931, 86.5 + s * 0.531, 10.625),
            0.164,
            0.16,
            "gun",
            bevel=0.017,
        )
        for x in np.arange(11.0, 24.85, 1.47):
            p.brace(
                (x, 86.5 + s * 0.531, 10.622),
                (x + 1.452, 86.5 + s * 0.531, 11.399),
                0.103,
                0.116,
                "blue",
                bevel=0.011,
            )
        p.brace(
            (24.779, 86.5 + s * 0.527, 10.956),
            (28.0, 86.5 + s * 0.527, 7.016),
            0.169,
            0.212,
            "ridge",
            bevel=0.013,
        )
    k = p.place((27.927, 86.5, 7.346), pitch=-90.0)
    boss(k, (0.0, 0.0, 0.137), 1.159, "orange", bolts=10, n=24)


def hood(p, c):
    """Dock beam on the processing shed. Enough clear height for the closed cargo hatch."""
    k = p.front(40.0, 72.0, 7.641).place(roll=180.0)
    k.tile((0.0, 0.0, 0.48), (11.36, 1.477, 1.151), "ridge", 0.299, 0.061)
    k.tile((0.0, 0.0, 0.994), (10.97, 1.163, 0.386), "pearl", 0.263, 0.069)
    box(c, (40.0, 71.387, 7.621), (11.061, 1.22, 1.38))
    for x in (-4.753, 4.753):
        k.tile((x, 0.0, 1.105), (0.687, 1.253, 0.331), "orange", 0.142, 0.054)
        boss(k, (x, 0.0, 1.271), 0.285, "gun", bolts=6)
    for j in range(10):
        q = k.place((-3.721 + j * 0.83, 0.0, 1.196))
        q.tile((0.0, 0.0, 0.0), (0.735, 0.693, 0.127), "gun", 0.116, 0.029)
        for i in range(3):
            box(q, (0.0, -0.188 + i * 0.183, 0.082), (0.589, 0.066, 0.061), "ridge")
    for x in (-5.516, 5.516):
        pipe(
            p,
            (40.0 + x, 71.722, 2.236),
            (40.0 + x, 71.722, 9.834),
            0.139,
            "brass",
            bands=(0.121, 0.487, 0.882),
        )
        p.brace((40.0 + x, 71.718, 9.082), (40.0 + x, 70.725, 8.005), 0.211, 0.232, "gun", bevel=0.013)
    lip(p, (40.0, 70.967, 6.878), (8.336, 0.416, 0.185), "gun", "ridge", 0.083)
    box(p, (40.0, 70.991, 6.774), (7.133, 0.286, 0.058), "spark")


def meridian(p, c):
    """One of eight exterior compression ribs over an existing glazed meridian joint."""
    radius = (14.2**2 + 7.55**2) / (2.0 * 7.55)
    theta = np.linspace(asin(14.2 / radius), asin(14.2 / radius) / 7.0, 17)

    def rail(r):
        return point(r * np.sin(theta), theta * 0.0, 11.4 - radius + r * np.cos(theta))

    base = rail(radius + 0.562)
    upper = rail(radius + 1.001)
    p.tube(base, 0.134, "gun", n=11)
    p.tube(upper, 0.092, "inox", n=10)
    for j in range(0, 16, 2):
        p.brace(base[j], upper[j + 1], 0.089, 0.089, "brass", bevel=0.009)
        p.brace(upper[j + 1], base[j + 2], 0.088, 0.089, "brass", bevel=0.009)
    for lo, hi in ((0, 4), (9, 12)):
        shell(
            p,
            (upper[lo : hi + 1] - [0.0, 0.19, 0.0], upper[lo : hi + 1] + [0.0, 0.19, 0.0]),
            0.142,
            "pearl",
            trim="blue",
        )
    # A broad pressure shoe discharges into the mound outside all four buried spokes.
    p.tile((16.576, 0.0, 3.285), (3.913, 1.969, 1.963), "ridge", 0.41, 0.112)
    p.tile((16.113, 0.0, 4.298), (3.489, 1.628, 0.576), "pearl", 0.316, 0.091)
    box(c, (16.377, 0.0, 3.544), (3.355, 1.783, 1.943))
    for s in BOTH:
        p.brace(
            (16.927, 0.493 * s, 4.48), upper[2] + [0.0, 0.123 * s, 0.0], 0.222, 0.211, "blue", bevel=0.037
        )
        p.rod((16.273, 0.591 * s, 4.481), (upper[1, 0], 0.271 * s, upper[1, 2]), 0.072, "brass")
    boss(p.place((16.593, 0.0, 4.636)), (0.0, 0.0, 0.0), 0.535, "orange", bolts=8)
    flange(p, (0.0, 0.0, 4.109), 15.253, 0.383, 0.321, "blue", n=9, a=-22.47, b=22.47)
    flange(p, (0.0, 0.0, 4.309), 15.121, 0.187, 0.139, "inox", n=9, a=-22.47, b=22.47)
    # The existing crown beacon and main sight through the panes stay exposed.
    flange(p, (0.0, 0.0, 11.752), 3.238, 1.083, 0.364, "blue", n=6, a=-22.41, b=22.41)
    flange(p, (0.0, 0.0, 11.996), 3.056, 0.434, 0.211, "pearl", n=6, a=-22.41, b=22.41)
    p.brace(upper[-1], (1.958, 0.0, 11.549), 0.261, 0.282, "ridge", bevel=0.027)


def berth(p, c):
    """Close over the shoulder of an existing sealed berth. The end port stays uncovered."""
    face = p.place((42.091, 0.0, 1.75), pitch=90.0)
    for r, w, h, d, m in (
        (1.459, 0.332, 0.216, -0.023, "ridge"),
        (1.347, 0.347, 0.133, 0.109, "blue"),
        (1.057, 0.218, 0.174, 0.209, "pearl"),
        (0.896, 0.037, 0.202, 0.129, "brass"),
    ):
        flange(face, (0.0, 0.0, d), r, w, h, m, n=24)
    for a in range(0, 360, 45):
        k = face.place(yaw=a + 22.5)
        k.tile((1.208, 0.0, 0.185), (0.341, 0.218, 0.162), "orange", 0.053, 0.018, 1)
        bolt(k, (1.237, 0.0, 0.279), 0.053)
    for side in BOTH:
        y = side * 2.041
        lip(p, (42.111, y, 1.584), (0.419, 0.669, 1.911), "pearl", "ridge", 0.106)
        for j in range(5):
            box(p, (42.331, y, 1.192 + 0.193 * j), (0.091, 0.44, 0.074), "gun")
    # Sleeves and bypass lines over the existing barrel. Avoid the solar patch on top.
    for x in (32.855, 35.182, 40.972):
        v = np.linspace(-1.0, 1.0, 15)
        q = point(0.0 * v, 3.429 * np.sin(0.479 * pi * v), 1.305 + 2.263 * np.cos(0.479 * pi * v))
        shell(p, (q + [x - 0.186, 0.0, 0.0], q + [x + 0.184, 0.0, 0.0]), 0.168, "ridge", trim="pearl")
        p.tube(q + [x, 0.0, 0.081], 0.081, "brass", n=8)
    for side in BOTH:
        pipe(
            p,
            (30.523, 2.773 * side, 2.714),
            (41.133, 2.773 * side, 2.714),
            0.127,
            "blue",
            bands=(0.124, 0.454, 0.736),
        )
        p.brace((41.792, 1.376 * side, 1.474), (42.039, 2.224 * side, 1.614), 0.22, 0.47, "gun", bevel=0.03)
        p.brace(
            (41.676, 2.81 * side, 0.638), (42.044, 2.214 * side, 1.44), 0.191, 0.213, "ridge", bevel=0.026
        )
        p.brace(
            (40.821, 3.236 * side, 1.787), (41.877, 2.609 * side, 0.371), 0.314, 0.312, "gun", bevel=0.049
        )
        q = p.place((30.413, 2.709 * side, 2.407))
        q.tile((0.0, 0.0, 0.097), (1.489, 0.914, 0.957), "pearl", 0.184, 0.063)
        q.tile((0.0, 0.0, 0.479), (1.263, 0.871, 0.414), "blue", 0.184, 0.063)


def lock(p, c):
    """Pressure lock rail directly over a glazed-tube seam, independent of the walkway."""
    for s in BOTH:
        y = 1.949 * s
        k = p.place((0.0, y, 0.0))
        k.tile((0.0, 0.122 * s, 0.356), (0.879, 0.865, 0.992), "ridge", 0.153, 0.039)
        lip(k, (0.0, 0.019 * s, 1.301), (0.561, 0.363, 1.992), "pearl", "gun", 0.077)
        k.brace((0.0, 0.0, 2.041), (0.0, -0.84 * s, 3.255), 0.474, 0.336, "blue", bevel=0.054)
        q = k.place((0.0, 0.181 * s, 1.316), roll=-s * 90.0)
        boss(q, (0.0, 0.0, 0.034), 0.228, "orange", bolts=6)
        p.brace((0.0, 2.393 * s, 0.227), (0.0, 2.029 * s, 0.947), 0.23, 0.19, "gun", bevel=0.027)
        box(c, (0.0, 2.027 * s, 1.187), (0.569, 0.445, 2.479))
    lip(p, (0.0, 0.0, 3.168), (0.722, 2.781, 0.433), "ridge", "gun", 0.118)
    lip(p, (0.0, 0.0, 3.413), (0.734, 1.678, 0.227), "pearl", "blue", 0.095)
    for j in range(7):
        box(p, (0.0, (j - 3) * 0.223, 3.536), (0.576, 0.083, 0.086), "gun")
    box(c, (0.0, 0.0, 3.221), (0.685, 2.755, 0.53))


def booster(p, c):
    """Armoured return over the east road. The booster stands outside the full road width."""
    p.tile((28.958, 56.887, 0.214), (5.512, 5.631, 1.063), "ash", 0.731, 0.149)
    p.tile((28.958, 56.887, 0.819), (5.112, 5.117, 0.416), "ridge", 0.781, 0.113)
    box(c, (28.958, 56.887, 0.431), (5.321, 5.173, 1.123))
    q = p.place((28.958, 56.887, 0.0))
    q.pot(
        (0.0, 0.0, 0.0),
        [
            (0.83, 2.137),
            (1.416, 2.168),
            (1.844, 1.746),
            (4.813, 1.683),
            (5.397, 1.903),
            (5.761, 1.851),
            (6.673, 1.257),
            (7.232, 1.214),
        ],
        ["gun", "orange", "pearl", "ridge", "blue", "pearl", "gun"],
        n=20,
    )
    c.disc((28.958, 56.887, 3.997), 1.916, 6.215, "gun", n=12, b=0.0)
    for j in range(10):
        k = q.place(yaw=j * 36.0)
        pipe(k, (1.834, 0.0, 1.496), (1.834, 0.0, 5.437), 0.127, "brass", bands=(0.218, 0.784))
        k.brace((1.797, 0.0, 1.245), (2.351, 0.0, 0.901), 0.276, 0.194, "gun", bevel=0.029)
    flange(q, (0.0, 0.0, 2.479), 1.797, 0.24, 0.379, "blue")
    for j in range(2):
        y = 57.478 + 13.84 * j
        lip(p, (29.029, y, 7.786 + j * 1.103), (2.809, 1.615, 1.673), "ridge", "blue", 0.229)
        box(c, (29.029, y, 7.786 + j * 1.103), (2.694, 1.438, 1.671))
    # Lift the insulated return high above the roadway, with three removable shields.
    a, b = np.array([29.029, 57.412, 7.86]), np.array([29.029, 72.229, 8.932])
    pipe(p, a, b, 0.659, "gun", bands=(0.111, 0.493, 0.684, 0.819), trim="orange", n=14)
    box_between(c, a, b, 1.618, 1.571)
    for j, (lo, hi) in enumerate(((0.103, 0.371), (0.404, 0.638), (0.768, 0.873))):
        q1, q2 = a + (b - a) * lo, a + (b - a) * hi
        band(p, q1, q2, 0.877, "pearl" if j != 2 else "blue", n=12, bevel=0.079)
        for t in (0.13, 0.84):
            mid = q1 + (q2 - q1) * t
            k = p.place(mid, axes=frame(q2 - q1))
            flange(k, (0.0, 0.0, 0.0), 0.927, 0.166, 0.161, "ridge", n=12)
    for s in BOTH:
        off = np.array([1.038 * s, 0.0, 0.155])
        pipe(p, a + off, b + off, 0.097, "brass", bands=(0.161, 0.363, 0.59, 0.716, 0.853), trim="gun")
        for t in (0.094, 0.376, 0.647, 0.761, 0.884):
            v = a + (b - a) * t
            p.brace(v, v + off, 0.213, 0.152, "ridge", bevel=0.017)
        p.brace(
            (29.0 + s * 0.84, 57.262, 5.611),
            (29.0 + s * 0.718, 60.427, 7.652),
            0.246,
            0.266,
            "gun",
            bevel=0.036,
        )
        p.brace(
            (29.0 + s * 0.84, 71.981, 6.343),
            (29.0 + s * 0.718, 69.322, 8.576),
            0.246,
            0.266,
            "gun",
            bevel=0.036,
        )
    # Feed from the side of the mess chamber. Offset from its end window.
    knee(p, (25.346, 40.07, 1.513), (28.958, 40.07, 1.513), (28.958, 56.492, 1.513), 0.447, "ridge", n=14)
    box_between(c, (28.958, 40.391, 1.513), (28.958, 56.392, 1.513), 0.907, 0.851)
    for y in (42.436, 48.164, 52.764):
        lip(p, (28.958, y, 0.661), (1.501, 0.667, 1.972), "ash", "ridge", 0.083)
        box(c, (28.958, y, 0.713), (1.433, 0.649, 1.845))
        k = p.place((28.958, y, 1.513), roll=90.0)
        flange(k, (0.0, 0.0, 0.0), 0.669, 0.214, 0.977, "orange", n=16)


def place(site):
    site.put("pier", STATION, 0.0, pier)
    site.put("dish", STATION, 0.0, dish)
    for x, y, a in ((-39.2, 81.6, 38.0), (-45.6, 88.2, 51.0)):
        site.put("skid", (x, y, 0.0), a, skid)
        site.put("radiator", (x, y, 0.527), a, radiator)
    site.put("bus", (0.0, 0.0, 0.0), 0.0, bus)
    for x in (33.5, 41.3, 49.1):
        site.put("radiator", (x, 74.3, 11.33), 0.0, radiator)
    for y in (76.0, 86.5, 97.0):
        site.put("dewar", (9.0, y, 0.0), 0.0, dewar)
    for y in (73.5, 79.5, 85.5, 91.5):
        site.put("capsule", (0.0, y, 0.0), 0.0, capsule)
    site.put("recovery", (0.0, 0.0, 0.0), 0.0, recovery)
    site.put("dock", (0.0, 0.0, 0.0), 0.0, hood)
    site.put("booster", (0.0, 0.0, 0.0), 0.0, booster)
    for a in np.arange(22.5, 360.0, 45.0):
        site.put("rib", (22.0, 0.0, 0.0), a, meridian)
    for a in (45.0, 135.0, 225.0, 315.0):
        site.put("berth", (22.0, 0.0, 0.0), a, berth)
    for s in BOTH:
        for j in (2, 6, 11, 14):
            site.put("lock", (-22.0, s * (3.6 + 29.8 * j / 15.0), 0.0), 90.0, lock)
    for x in (-4.0, 4.0, 12.0, 20.0):
        site.put("sinter", (x, 61.535, 0.051), 180.0, foundation, "sinter")
    site.put("aperture_track", (-21.55, 67.0, 0.0), 0.0, track)
    site.put("helm", (-22.0, 47.0, 0.0), 0.0, helm)
    site.put("boot", (-21.0, 56.0, 0.06), 0.0, boot)
    for s in BOTH:
        site.put("guide", (-21.0 + s * 3.728, 60.559, 0.0), s * 18.0, guide)
    for x in (-28.0, -20.0, -12.0, -4.0, 4.0, 12.0, 20.0, 28.0, 36.0, 44.0, 52.0):
        site.put("road", (x, 64.25, 0.06), 0.0, road)
