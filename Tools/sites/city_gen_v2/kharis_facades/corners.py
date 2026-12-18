"""Interlocking fired corners. A single wrap fits the two measured walls.

At the end of a face the wall turns through ninety degrees. Both returns
bed only 54 mm into the original plaster. A curved central rib protects
the brazed return line from passing loads. The upper cheek does not rise
into the existing cornice or need any roof bearing.
"""

import numpy as np

from ..kharis_street.sections import boss, ferrule
from ..kharis_windworks.clay import path
from .bench import panel, plank, rosette

QUOINS = {"turn": 3.182, "elbow": 4.573, "corner": 7.382}


def _section(z, w, d, seat=0.054):
    # Keep the first cap corner in the kernel of the L-shaped section so
    # the cap fan follows both wings without slicing through the interior.
    return [
        (x, y, z)
        for x, y in (
            (d, 0.21 * d),
            (0.21 * d, d),
            (-0.23 * w, d),
            (-0.866 * w, 0.714 * d),
            (-w, 0.449 * d),
            (-w, -seat),
            (-seat, -seat),
            (-seat, -w),
            (0.438 * d, -w),
            (0.69 * d, -0.901 * w),
            (d, -0.254 * w),
        )
    ]


def _cap(p, h, glaze):
    p.loft(
        [
            _section(*t)
            for t in (
                (h - 0.614, 0.343, 0.292),
                (h - 0.543, 0.377, 0.309),
                (h - 0.479, 0.388, 0.393),
                (h - 0.432, 0.453, 0.452),
                (h - 0.356, 0.469, 0.462),
                (h - 0.321, 0.514, 0.498),
                (h - 0.121, 0.541, 0.511),
                (h - 0.062, 0.573, 0.565),
                (h, 0.568, 0.562),
            )
        ],
        ["sand", "sand", "lime", glaze, "lime", "sand", "sand", "lime"],
        smooth=False,
    )
    q = p.place((0.0, 0.0, h), yaw=-45.0)
    boss(q.front(0.0, 0.45, -0.217), (0.0, 0.0, 0.0), 0.121, glaze, 6)
    for s in (-1.0, 1.0):
        a = q.place((s * 0.434, 0.175, -0.213), yaw=-48.0 * s)
        panel(a, 0.0, 0.083, 0.0, 0.328, 0.103, 0.169, glaze, 0.049, 0.013, 2)
        for n in (-0.081, 0.081):
            rosette(a, n, 0.131, 0.0, 0.045, "brass", 4)


def _service(q, z):
    q = q.place((0.0, 0.0, z))
    # A pair of pipes slung in bronze collars. The outer loop arches
    # over the line where the elbow turns into the protected corner.
    for side in (-1.0, 1.0):
        u = q.place((side * 0.077, 0.0, 0.0))
        run = np.vstack(
            (
                path((0.0, 0.168, 0.026), (0.0, 0.402, 0.031), (0.0, 0.427, 0.203), n=7),
                path((0.0, 0.415, 0.961), (0.0, 0.404, 1.139), (0.0, 0.187, 1.125), n=8),
            )
        )
        u.tube(run, 0.041, "bronze", 10)
        for zz in (0.319, 0.845):
            y = 0.425 - 0.009 * zz
            ferrule(u, (0.0, y, zz - 0.073), (0.0, y, zz + 0.073), 0.064, "brass", "clay", 10)
    for zz in (0.31, 0.849):
        panel(q, 0.0, 0.342, zz, 0.349, 0.237, 0.097, "clay", 0.023, 0.009, 2)
        rosette(q, 0.0, 0.465, zz, 0.035, "brass", 6)
    for zz in (-0.007, 1.144):
        panel(q, 0.0, 0.259, zz, 0.351, 0.118, 0.168, "lime", 0.054, 0.017, 2)


def quoin(work, name):
    h = QUOINS[name]
    p, b = work.art, work.body
    glaze = "clay" if name != "corner" else "blue"
    layers = [
        (-1.738, 0.524, 0.474),
        (0.064, 0.513, 0.461),
        (0.136, 0.551, 0.465),
        (0.346, 0.515, 0.445),
        (0.448, 0.495, 0.436),
        (0.497, 0.467, 0.407),
        (0.578, 0.453, 0.4),
        (0.638, 0.406, 0.36),
        (0.753, 0.392, 0.342),
        (2.241, 0.327, 0.268),
    ]
    colours = ["ochre", "sand", "sand", "clay", "sand", "lime", "sand", glaze, "sand"]
    if name != "turn":
        layers.extend(
            [(2.593, 0.364, 0.316), (2.678, 0.428, 0.353), (2.758, 0.442, 0.392), (2.861, 0.357, 0.314)]
        )
        colours.extend(["sand", "lime", glaze, "lime"])
    if name == "corner":
        layers.extend(
            [(3.769, 0.328, 0.266), (3.854, 0.416, 0.342), (4.017, 0.416, 0.341), (4.106, 0.324, 0.275)]
        )
        colours.extend(["sand", "lime", glaze, "lime"])
    layers.extend([(h - 0.664, 0.344, 0.271), (h - 0.56, 0.374, 0.322)])
    colours.extend(["sand", "sand"])
    p.loft([_section(*layer) for layer in layers], colours, smooth=False)
    _cap(p, h, glaze)

    q = p.place(yaw=-45.0)
    _service(q, 0.972)
    for s in (-1.0, 1.0):
        a = q.place((s * 0.292, 0.047, 1.587), yaw=-54.0 * s)
        panel(a, 0.0, 0.082, 0.0, 0.157, 0.083, 1.388, glaze, 0.067, 0.009, 2)
        for z in (-0.463, 0.0, 0.463):
            rosette(a, 0.0, 0.127, z, 0.059, "lime", 4)
    panel(q, 0.0, 0.387, 0.294, 0.357, 0.091, 0.146, "bronze", 0.043, 0.008, 3)
    for x in (-0.081, 0.0, 0.081):
        plank(q, x, 0.441, 0.295, 0.023, 0.029, 0.11, "brass")

    if name == "elbow":
        panel(q, 0.0, 0.213, 3.387, 0.347, 0.19, 0.769, "bronze", 0.115, 0.023, 3)
        for z in np.linspace(3.124, 3.624, 5):
            panel(q, 0.0, 0.317, z, 0.284, 0.103, 0.057, "brass", 0.021, 0.007, 1)
    if name == "corner":
        for s in (-1.0, 1.0):
            a = q.place((s * 0.221, 0.231, 4.784))
            a.rod((0.0, 0.0, -1.644), (0.0, 0.0, 1.636), 0.042, "bronze", 10)
            for z in (-1.584, -0.536, 0.307, 1.507):
                panel(a, 0.0, -0.039, z, 0.141, 0.216, 0.166, glaze, 0.041, 0.011, 2)
        panel(q, 0.0, 0.227, 5.352, 0.309, 0.143, 2.171, "bronze", 0.089, 0.013, 3)
        for j, z in enumerate(np.linspace(4.456, 6.247, 9)):
            rosette(q, 0.0, 0.304, z, 0.129 if j % 2 == 0 else 0.081, "lime", 4)
            rosette(q, 0.0, 0.322, z, 0.076 if j % 2 == 0 else 0.042, glaze, 4)
        boss(q.front(0.0, 0.278, 3.394), (0.0, 0.0, 0.0), 0.213, "clay", 6)
    b.loft(
        [
            _section(*t, 0.013)
            for t in (
                (-1.696, 0.498, 0.447),
                (0.563, 0.455, 0.39),
                (1.087, 0.391, 0.345),
                (2.186, 0.328, 0.331),
                (h - 0.412, 0.334, 0.305),
                (h - 0.052, 0.528, 0.488),
            )
        ],
        "iron",
        smooth=False,
    )
