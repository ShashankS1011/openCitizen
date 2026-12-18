"""Outdoor cup cupboard and reed dryer against an occupied hall's blank wall.

A shaded alcove rather than a false street door. A broad, solid masonry ledge
closes the bottom at waist height. The ventilated shutters behind the shelves
stop at the ledge. No change to the apertures inside a real cantina.
"""

from math import pi

import numpy as np

from ..kharis_fringe.forms import spring
from ..kharis_windworks.clay import path, point
from .bench import bay, hood, panel, plank, rail, rosette, vent
from .trays import _cups, _gourd


def _base(work, glaze):
    p, c = work.art, work.body
    # Lean into a tiled breastwall, flaring up into an eased working edge.
    bay(
        p,
        [
            (-1.672, 1.554, 1.283, 0.877, 0.542),
            (0.048, 1.504, 1.244, 0.832, 0.547),
            (0.164, 1.475, 1.234, 0.827, 0.521),
            (0.208, 1.476, 1.228, 0.802, 0.513),
            (0.812, 1.471, 1.237, 0.786, 0.511),
            (0.852, 1.504, 1.246, 0.829, 0.525),
            (0.962, 1.558, 1.283, 0.908, 0.534),
            (0.994, 1.543, 1.27, 0.9, 0.53),
        ],
        ["sand", "clay", "sand", "sand", glaze, glaze, "timber"],
    )
    p.tile((0.0, 0.42, 1.015), (2.754, 0.978, 0.089), "timber", 0.103, 0.018, 3)
    panel(p, 0.0, 0.819, 0.502, 2.274, 0.11, 0.51, "timber", 0.124, 0.011, 3)
    panel(p, 0.0, 0.872, 0.503, 2.179, 0.043, 0.424, "clay", 0.093, 0.008, 2)
    for j in range(-4, 5):
        x = 0.227 * j
        r = 0.125 if j % 2 == 0 else 0.075
        rosette(p, x, 0.894, 0.492, r, glaze, 4)
        rosette(p, x, 0.924 if j % 2 == 0 else 0.911, 0.492, r * 0.531, "slip", 4)
        for s in (-1.0, 1.0):
            rosette(p, x, 0.895, 0.492 + 0.154 * s, 0.027, "brass", 6)
    bay(
        c,
        [
            (-1.627, 1.503, 1.243, 0.832, 0.491),
            (0.852, 1.448, 1.226, 0.817, 0.483),
            (1.058, 1.528, 1.283, 0.893, 0.494),
        ],
        "iron",
    )


def _arc(work, glaze):
    p, c = work.art, work.body
    vent(p, 2.824, 0.783, 2.753, 1.276, 0.156, 0.202, "coal", 21)
    rail(p, 2.87, 0.781, 2.716, 1.286, 0.157, 0.433, 0.418, "sand", 0.042)
    rail(p, 2.534, 0.968, 2.707, 1.143, 0.356, 0.143, 0.159, glaze, 0.018)
    arch = hood(3.206, 0.347, 2.712, 1.45, 27)
    spring(p, arch, 0.122, 0.187, "timber", bevel=0.025)
    # Face the ring with separate, deep-laid slip and terra-cotta voussoirs.
    for i in range(17):
        t = (np.linspace(i + 0.052, i + 0.948, 5) / 17.0 - 0.5) * pi
        r = 0.307 if i == 8 else 0.219
        curve = point(1.442 * np.sin(t), 0.397, 2.713 + 1.29 * np.cos(t))
        spring(p, curve, r, 0.181 if i == 8 else 0.090, "slip" if i % 2 else "clay", bevel=0.018)
        j = curve[2]
        rosette(
            p, j[0], 0.479 if i == 8 else 0.439, j[2], 0.081 if i == 8 else 0.047, glaze if i % 2 else "brass", 6
        )
    p.tile((0.0, 0.083, 4.169), (0.437, 0.322, 0.256), "sand", 0.083, 0.026, 2)
    p.tile((0.0, 0.129, 4.319), (0.494, 0.412, 0.098), glaze, 0.039, 0.014, 2)
    for s in (-1.0, 1.0):
        x = s * 1.421
        p.pot(
            (x, 0.413, 0.883),
            [
                (-0.257, 0.166),
                (0.003, 0.171),
                (0.234, 0.193),
                (0.334, 0.172),
                (0.385, 0.129),
                (1.452, 0.091),
                (1.531, 0.123),
                (1.618, 0.158),
                (1.747, 0.16),
            ],
            ["sand", glaze, "sand", "slip", "sand", "slip", glaze, "sand"],
            16,
        )
        for z in (1.177, 1.281, 2.414, 2.481):
            p.disc((x, 0.416, z), 0.162, 0.037, "bronze", 14, 0.004)
        p.tile((x, 0.291, 2.609), (0.458, 0.663, 0.163), glaze, 0.043, 0.021, 2)
        panel(p, x, 0.604, 2.604, 0.264, 0.058, 0.098, "slip", 0.031, 0.006, 2)
        plank(c, x, 0.274, 1.734, 0.353, 0.563, 1.885, "iron")
    # Radial wooden infill above the inclined split reed awning.
    for t in np.linspace(-1.423, 1.423, 13):
        sn, cs = np.sin(t), np.cos(t)
        a = point(0.325 * sn, 0.183, 2.763 + 0.27 * cs)
        b = point(1.282 * sn, 0.179, 2.725 + 1.157 * cs)
        p.brace(a, b, 0.051, 0.042, "timber", up=(0.0, 1.0, 0.0))
    for r in (0.343, 0.741):
        spring(p, hood(2.0 * r, 0.217, 2.737, r * 0.92, 22), 0.052, 0.054, "bronze", bevel=0.008)
    rosette(p, 0.0, 0.171, 2.762, 0.318, glaze, 24)
    rosette(p, 0.0, 0.232, 2.762, 0.221, "brass", 12)


def _shade(p, glaze):
    # Deep side braces seated against the two capitals. Each slat ends
    # at a slightly different drip line. The tray keeps the sun off
    # the jars while leaving a view through to the radial joinery.
    for s in (-1.0, 1.0):
        x = 1.409 * s
        q = path((x, 0.485, 2.227), (x, 0.798, 2.61), (x, 1.13, 2.613), n=11)
        spring(p, q, 0.111, 0.113, "timber", bevel=0.014, forward=(1.0, 0.0, 0.0))
        p.brace((x, 0.197, 2.724), (x, 1.206, 2.596), 0.137, 0.164, "timber", bevel=0.016)
        p.rod((x, 1.115, 2.591), (x, 0.361, 3.206), 0.033, "bronze", 8)
        panel(p, x, 0.378, 3.198, 0.137, 0.137, 0.178, "bronze", 0.041, 0.007, 2)
        rosette(p, x, 1.218, 2.589, 0.06, "brass", 6)
    for y in (0.397, 0.853, 1.052):
        p.tile((0.0, y, 2.829 - 0.119 * y), (3.182, 0.147, 0.113), "timber", 0.036, 0.011, 2)
    for j, x in enumerate(np.linspace(-1.543, 1.543, 25)):
        far = 1.229 + 0.031 * np.cos(2.21 * j)
        p.brace(
            (x, 0.354, 2.877),
            (x, far, 2.768 + 0.007 * np.sin(j * 2.0)),
            0.112,
            0.079,
            "clay" if j % 4 == 0 else "timber",
            bevel=0.013,
        )
    p.rod((-1.592, 1.167, 2.707), (1.592, 1.167, 2.707), 0.061, "bronze", 14)
    for j, x in enumerate(np.linspace(-1.529, 1.529, 13)):
        p.rod((x - 0.049, 1.169, 2.707), (x + 0.049, 1.169, 2.707), 0.074, glaze if j % 2 == 0 else "brass", 12)


def _pantry(p, c, glaze):
    # A shuttered back, two removable shelves on the shaded end and a
    # cooling lattice on the other end. Everything rests on the ledge.
    for x in np.linspace(-1.144, 1.144, 19):
        plank(p, x, 0.171, 1.859, 0.113, 0.057, 1.671, "timber")
    for z in (1.171, 2.437):
        plank(p, 0.0, 0.209, z, 2.475, 0.067, 0.081, "bronze")
    for z in (1.631, 2.086):
        p.tile((-0.52, 0.322, z), (1.338, 0.311, 0.084), "timber", 0.023, 0.01, 2)
        for x in (-1.056, 0.021):
            p.brace((x, 0.128, z - 0.211), (x, 0.394, z - 0.029), 0.066, 0.073, "bronze", bevel=0.009)
        panel(p, -0.521, 0.474, z, 1.214, 0.031, 0.045, glaze, 0.017, 0.003, 1)
    for j, x in enumerate((-0.963, -0.652, -0.321, -0.046)):
        q = p.place((x, 0.343, 1.669))
        _gourd(q, 0.0, 0.0, 0.118, 0.273 + 0.036 * (j % 3), "slip" if j % 2 else "clay", glaze)
        q = p.place((x, 0.324, 2.126))
        _gourd(q, 0.0, 0.0, 0.104, 0.246 - 0.037 * (j % 2), glaze if j % 2 else "slip", "clay")
    panel(p, 0.711, 0.224, 1.901, 0.804, 0.098, 1.218, "coal", 0.089, 0.016, 3)
    for x in (0.268, 1.156):
        plank(p, x, 0.294, 1.901, 0.077, 0.101, 1.347, "bronze")
    for j in range(10):
        q = p.place((0.709, 0.304, 1.354 + 0.119 * j), roll=-27.0)
        plank(q, 0.0, 0.0, 0.0, 0.9, 0.124, 0.038, "timber")
    for z in (1.256, 2.526):
        plank(p, 0.712, 0.316, z, 0.953, 0.103, 0.075, glaze)
    q = p.place((0.0, 0.0, 1.058))
    for x, r, h, k in (
        (-1.044, 0.195, 0.546, glaze),
        (-0.667, 0.158, 0.469, "slip"),
        (-0.341, 0.141, 0.321, "clay"),
    ):
        _gourd(q, x, 0.563, r, h, k, "brass")
    q.tile((0.584, 0.516, 0.029), (1.119, 0.498, 0.073), "bronze", 0.051, 0.014, 2)
    for u, x in enumerate((0.204, 0.452, 0.691, 0.958)):
        _cups(q, x, 0.459, 0.092, 0.094, (4, 2, 1, 3)[u], "slip", "clay")
    # Keep the body just within the ledge. Do not create a second
    # step at child height around every cup.
    plank(c, -0.493, 0.219, 1.699, 1.352, 0.487, 1.337, "iron")
    plank(c, 0.721, 0.157, 1.855, 0.947, 0.361, 1.406, "iron")
    plank(c, -0.698, 0.551, 1.287, 0.977, 0.296, 0.457, "iron")
    plank(c, 0.562, 0.533, 1.171, 1.105, 0.407, 0.23, "iron")


def arcade(work):
    glaze = "lagoon"
    _base(work, glaze)
    _arc(work, glaze)
    _shade(work.art, glaze)
    _pantry(work.art, work.body, glaze)


def _breast(work):
    """Recess a bank of air slits in the older, red counter face."""
    p = work.art
    q = p.place((0.0, 0.0, 0.0))
    bay(
        q,
        [
            (-1.728, 1.493, 1.163, 0.838, 0.327),
            (0.178, 1.431, 1.106, 0.791, 0.317),
            (0.271, 1.487, 1.158, 0.824, 0.341),
            (0.863, 1.449, 1.182, 0.805, 0.367),
            (0.98, 1.479, 1.232, 0.898, 0.442),
        ],
        ["sand", "blue", "sand", "clay"],
    )
    q.tile((0.0, 0.428, 1.003), (2.801, 0.986, 0.108), "timber", 0.092, 0.015, 3)
    panel(q, 0.0, 0.802, 0.567, 1.872, 0.147, 0.54, "bronze", 0.176, 0.017, 2)
    panel(q, 0.0, 0.867, 0.566, 1.726, 0.093, 0.377, "coal", 0.133, 0.02, 2)
    for j, x in enumerate(np.linspace(-0.75, 0.749, 15)):
        t = q.place((x, 0.918, 0.57), pitch=-13.0)
        plank(t, 0.0, 0.0, 0.0, 0.052, 0.099, 0.317 if j in (0, 14) else 0.403, "brass")
    for z in (0.343, 0.793):
        panel(q, 0.0, 0.908, z, 1.741, 0.081, 0.089, "blue", 0.036, 0.008, 2)
    bay(
        work.body,
        [
            (-1.667, 1.471, 1.107, 0.788, 0.318),
            (0.498, 1.436, 1.162, 0.876, 0.317),
            (1.051, 1.451, 1.181, 0.925, 0.367),
        ],
        "iron",
    )


def _boiler(p, c):
    # An asymmetric copper samovar on the customer ledge. Separate return
    # to the cabinet, two taps, white strainer, clamped feet and a warm
    # brass cap with a thumb ring instead of a painted shop symbol.
    q = p.place((-0.643, 0.556, 1.053))
    q.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.029, 0.266),
            (0.042, 0.298),
            (0.139, 0.289),
            (0.196, 0.247),
            (0.228, 0.172),
            (0.327, 0.17),
            (0.438, 0.296),
            (0.571, 0.334),
            (0.743, 0.337),
            (0.826, 0.292),
            (0.873, 0.21),
            (0.913, 0.18),
            (0.944, 0.163),
            (0.996, 0.086),
            (1.029, 0.043),
        ],
        [
            "bronze",
            "clay",
            "bronze",
            "brass",
            "bronze",
            "bronze",
            "brass",
            "bronze",
            "brass",
            "blue",
            "bronze",
            "brass",
            "bronze",
            "brass",
        ],
        19,
    )
    for z, r in ((0.071, 0.318), (0.568, 0.343), (0.804, 0.311), (0.931, 0.201)):
        q.disc((0.0, 0.0, z), r, 0.029, "brass", 19, 0.005)
    for s in (-1.0, 1.0):
        x = 0.126 * s
        spout = path((x, 0.18, 0.472), (x, 0.465, 0.456), (x, 0.499, 0.416), (x, 0.5, 0.311), n=13)
        q.tube(spout, 0.031, "bronze", 10)
        q.disc((x, 0.499, 0.312), 0.045, 0.051, "brass", 10, 0.006)
        q.rod((x, 0.373, 0.44), (x, 0.366, 0.548), 0.018, "bronze", 9)
        q.disc((x, 0.367, 0.543), 0.043, 0.049, "slip", 11, 0.008)
        q.rod((x, 0.163, 0.052), (x, 0.482, 0.051), 0.032, "brass", 10)
        a = q.place((x, 0.421, 0.071))
        a.disc((0.0, 0.0, 0.0), 0.108, 0.028, "bronze", 14, 0.005)
        _cups(a, 0.0, 0.0, 0.083, 0.079, 1, "slip", "blue")
    profile = np.linspace(-0.761, pi + 0.761, 27)
    q.tube(point(0.086 * np.cos(profile), 0.0, 1.065 + 0.086 * np.sin(profile)), 0.019, "bronze", 8)
    for s in (-1.0, 1.0):
        arc = path(
            (0.229 * s, 0.0, 0.479),
            (0.543 * s, 0.0, 0.483),
            (0.517 * s, 0.0, 0.769),
            (0.274 * s, 0.0, 0.748),
            n=12,
        )
        q.tube(arc, 0.039, "brass", 10)
    tube = path(
        (-0.269, -0.105, 0.678), (-0.461, -0.204, 0.724), (-0.499, -0.276, 1.271), (-0.407, -0.443, 1.282), n=14
    )
    q.tube(tube, 0.03, "bronze", 10)
    q.rod((-0.407, -0.411, 1.282), (-0.407, -0.571, 1.282), 0.057, "brass", 12)
    plank(c, -0.647, 0.496, 1.544, 0.723, 0.609, 0.973, "iron")
    plank(c, -0.647, 0.922, 1.363, 0.453, 0.229, 0.408, "iron")


def _ceramics(p, c):
    for x in np.linspace(-1.119, 1.132, 15):
        plank(p, x, 0.16, 1.922, 0.136, 0.073, 1.752, "timber")
    for z in (1.68, 2.148):
        p.tile((0.591, 0.319, z), (1.141, 0.357, 0.083), "timber", 0.031, 0.009, 2)
        for x in (0.181, 1.01):
            p.brace((x, 0.143, z - 0.231), (x, 0.476, z - 0.027), 0.054, 0.069, "brass", bevel=0.009)
    for j, x in enumerate((0.234, 0.568, 0.939)):
        _gourd(
            p.place((x, 0.361, 1.718)), 0.0, 0.0, 0.141, 0.321 + 0.033 * (j % 2), "blue" if j else "clay", "slip"
        )
        _gourd(
            p.place((x, 0.361, 2.187)),
            0.0,
            0.0,
            0.137,
            0.243 + 0.028 * ((j + 1) % 2),
            "clay" if j else "slip",
            "blue",
        )
    panel(p, -0.573, 0.198, 1.834, 1.038, 0.076, 1.302, "clay", 0.117, 0.019, 3)
    for z in np.linspace(1.49, 2.252, 7):
        plank(p, -0.556, 0.232, z, 0.814, 0.043, 0.054, "bronze")
    q = p.place((0.0, 0.0, 1.056))
    for x, y, j in ((0.154, 0.511, 3), (0.412, 0.493, 2), (0.234, 0.758, 1), (0.476, 0.769, 1)):
        _cups(q, x, y, 0.103, 0.094, j, "slip", "blue")
    for x, h in ((0.753, 0.412), (1.062, 0.324)):
        _gourd(q, x, 0.487, 0.143, h, "clay", "brass")
    plank(c, 0.621, 0.362, 1.234, 1.086, 0.576, 0.318, "iron")
    plank(c, 0.59, 0.232, 1.96, 1.125, 0.476, 0.97, "iron")


def samovar(work):
    _breast(work)
    _arc(work, "blue")
    _shade(work.art, "blue")
    _boiler(work.art, work.body)
    _ceramics(work.art, work.body)
