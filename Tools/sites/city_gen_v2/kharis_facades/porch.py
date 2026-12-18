"""Frame the original unobstructed shop entrances and support their projecting steel hoods."""

from __future__ import annotations

import numpy as np

from ..kharis_street.sections import boss, ferrule
from ..kharis_windworks.clay import path, point
from .bench import panel, plank, rosette, spring, stone

# Portal half-span, portal height, canopy underside, full depth, post
# width left and right, tilework and joist material. Original shop metres.
ENTRIES = {
    "wine": (1.70, 3.20, 3.65, 2.00, 0.339, 0.587, "clay", "timber"),
    "bread": (1.50, 3.00, 3.37, 1.77, 0.487, 0.669, "blue", "timber"),
    "resin": (1.70, 3.00, 3.65, 1.90, 0.586, 0.586, "lagoon", "bronze"),
    "cloth": (1.80, 3.20, 3.75, 1.90, 0.371, 0.371, "clay", "bronze"),
}


def _knees(p, depth, height, metal, glaze):
    # An unbroken curve from the doorpost up to the purlin. A second
    # stay transmits the thrust from the last two joists into the wall.
    q = p.place((0.0, 0.0, height))
    q.tile((0.0, 0.5 * depth - 0.031, -0.108), (0.215, depth + 0.113, 0.211), metal, 0.029, 0.011, 1)
    # The low kitchen eave needs a shorter brace to keep the occupied
    # vestibule unobstructed. Preserve both the visor and the floor space.
    short = height < 3.5
    run = path(
        (0.0, 0.116, -0.782 if short else -0.961),
        (0.0, 0.527, -0.353),
        (0.0, 0.804, -0.193),
        (0.0, depth - 0.316, -0.179),
        n=13,
    )
    spring(q, run, np.linspace(0.185, 0.127, len(run)), 0.137, metal, bevel=0.018, forward=(1.0, 0.0, 0.0))
    plank(q, 0.0, 0.242, -0.469 if short else -0.584, 0.166, 0.126, 0.683 if short else 0.861, metal)
    pad = q.front(0.0, 0.253 if short else 0.317, -0.639 if short else -0.872)
    pad.tile((0.0, 0.0, 0.0), (0.221, 0.479, 0.109), glaze, 0.052, 0.013, 2)
    for z in (-0.458, -0.815) if short else (-0.688, -1.055):
        rosette(q, 0.0, 0.304 if short else 0.37, z, 0.051, "brass", 6)
    for y in (0.693, depth - 0.229):
        q.tile((0.0, y, -0.121), (0.253, 0.092, 0.248), "bronze", 0.024, 0.009, 1)
    q.tile((0.0, depth + 0.03, -0.11), (0.204, 0.054, 0.197), glaze, 0.018, 0.004, 2)
    rosette(q, 0.0, depth + 0.065, -0.103, 0.062, "brass", 8)


def _post(p, c, width, height, glaze, pressure, left):
    # Continuous jamb taper. The wall contact does not depend on a
    # neighbouring attachment or a lamp mounted in front of the door.
    lean = 0.927 if pressure else 0.81
    stone(
        p,
        0.0,
        -0.064,
        width,
        0.299,
        [
            (-1.676, 0.987, 1.0, 0.038),
            (0.493, 0.954, 0.989, 0.039),
            (0.569, lean, 0.856, 0.033),
            (height - 0.681, 0.763, 0.799, 0.031),
            (height - 0.376, 0.812, 0.912, 0.042),
            (height - 0.236, 0.944, 1.0, 0.045),
            (height - 0.037, 0.947, 0.966, 0.053),
        ],
        "sand",
    )
    panel(c, 0.0, 0.126, height * 0.47 - 0.8, width * 0.884, 0.264, height * 0.971 + 1.6, "iron", 0.0, 0.0)
    for z, w, r in ((0.314, 1.0, 0.314), (0.532, 0.915, 0.258), (height - 0.408, 0.943, 0.318)):
        p.tile((0.0, 0.087, z), (w * width, r, 0.076), glaze, 0.034, 0.011, 1)
    for z in (0.121, height - 0.359):
        panel(p, 0.0, 0.231, z, width * 0.94, 0.079, 0.112, "lime", 0.022, 0.005, 1)
    for x in (-width * 0.303, width * 0.303):
        p.disc((x, 0.174, 1.535), 0.027, 1.941, "bronze", 9)
    # Glazed shutter handle on the jamb, beside the old opening.
    if pressure:
        panel(p, 0.0, 0.165, 1.653, 0.43 * width, 0.137, 1.336, glaze, 0.063, 0.013, 3)
        pipeline = path((0.0, 0.201, 2.214), (0.0, 0.282, 2.068), (0.0, 0.282, 1.987), n=7)
        other = path((0.0, 0.282, 1.316), (0.0, 0.282, 1.241), (0.0, 0.204, 1.124), n=7)
        p.tube(np.vstack((pipeline, other)), 0.038, "bronze", 9)
        for z in (1.335, 1.985):
            ferrule(p, (0.0, 0.275, z - 0.064), (0.0, 0.275, z + 0.064), 0.049, "brass", "bronze")
        for z in (0.832, 2.488):
            boss(p.front(0.0, 0.198, z), (0.0, 0.0, 0.0), min(0.148, width * 0.245), "bronze", 4)
    else:
        panel(p, 0.0, 0.18, 1.594, width * 0.555, 0.106, 1.583, "lime", min(width * 0.21, 0.1), 0.017, 3)
        panel(p, 0.0, 0.239, 1.599, width * 0.361, 0.047, 1.452, glaze, 0.075, 0.011, 3)
        for k, z in enumerate(np.linspace(1.136, 2.064, 5)):
            rosette(p, 0.0, 0.264, z, width * (0.147 if k % 2 == 0 else 0.088), "brass" if k % 2 else "lime", 4)
    if not left and width > 0.485:
        # Broad shop-side cheek includes a bronze air pull below the tap.
        panel(p, 0.0, 0.251, 0.189, 0.229, 0.051, 0.176, "bronze", 0.043, 0.007, 2)
        for x in (-0.077, 0.0, 0.077):
            plank(p, x, 0.276, 0.187, 0.029, 0.018, 0.109, "brass")


def entry(work, name):
    p, c = work.art, work.body
    half, sill, h, run, wl, wr, glaze, metal = ENTRIES[name]
    margin = 0.076
    for hand, width in ((-1.0, wl), (1.0, wr)):
        x = hand * (half + margin + 0.5 * width)
        _post(p.place((x, 0.0, 0.0)), c.place((x, 0.0, 0.0)), width, h, glaze, metal == "bronze", hand < 0.0)
        _knees(p.place((x, 0.0, 0.0)), run, h, metal, glaze)
    if name == "bread":
        # The diner's projecting visor slopes up ten degrees. The lamp
        # bar has no visible support in the original. Seat bronze hangers
        # in the visor, behind the illuminated lip. Individual hardwood
        # wedges close the increasing gap above the horizontal joists.
        for hand, post in ((-1.0, wl), (1.0, wr)):
            x = hand * (half + margin + 0.5 * post)
            for y in (0.427, 0.875, 1.293, 1.536):
                t = 0.176327 * y + 0.021
                p.tile((x, y, h - 0.039 + t * 0.5), (0.164, 0.103, t + 0.006), "timber", 0.014, 0.005, 1)
            p.tile((x, 1.704, 3.572), (0.074, 0.057, 0.181), "bronze", 0.011, 0.004, 1)
            p.tile((x, 1.673, 3.377), (0.087, 0.048, 0.144), "bronze", 0.008, 0.003, 1)
    # Keep the full rectangular portal. The rise comes from the space
    # above the old header and under the steel eave.
    half += 0.211
    z = sill + 0.152
    rise = max(0.076, h - z - 0.189)
    u = np.linspace(-1.0, 1.0, 29)
    outer = point(half * u, 0.098, z + rise * (1.0 - u * u))
    spring(p, outer, 0.168, 0.297, "lime", bevel=0.029)
    bead = outer.copy()
    bead[:, 1] = 0.251
    bead[:, 2] += 0.043
    spring(p, bead, 0.059, 0.078, glaze, bevel=0.013)
    for j in range(-6, 7):
        x = half * (j / 7.0)
        h0 = z + rise * (1.0 - (j / 7.0) ** 2)
        rosette(p, x, 0.241, h0 - 0.029, 0.038 if j else 0.072, "brass" if j else glaze, 4)
    # Two pier caps bed into the two knees. Tie the old flat underside
    # into the masonry, emphasising the passage to the furnished interior.
    p.tile((0.0, 0.236, h - 0.092), (2.0 * half + 0.167, 0.513, 0.179), metal, 0.036, 0.018, 2)
    for k, t in enumerate(np.linspace(0.489, run - 0.21, 4)):
        p.tile((0.0, t, h - 0.061), (2.0 * half + 0.187, 0.122, 0.126), metal, 0.026, 0.009, 1)
        if k % 2 == 0:
            for s in (-1.0, 1.0):
                p.tile((s * (half - 0.176), t, h - 0.08), (0.104, 0.157, 0.168), glaze, 0.018, 0.005, 1)


def track(work):
    """Taller pressure pier at the sides of a measured garage or a loading hatch."""
    p, c = work.art, work.body
    stone(
        p,
        0.0,
        -0.058,
        0.473,
        0.364,
        [
            (-1.63, 0.979, 1.0, 0.041),
            (0.113, 0.983, 0.96, 0.043),
            (0.446, 0.971, 0.934, 0.046),
            (0.594, 0.954, 0.919, 0.04),
            (3.078, 0.79, 0.823, 0.051),
            (3.413, 0.79, 0.869, 0.056),
            (3.544, 0.962, 1.0, 0.064),
        ],
        ["sand", "sand", "clay", "sand", "bronze", "lime"],
    )
    panel(p, 0.0, 0.226, 1.979, 0.301, 0.137, 2.437, "bronze", 0.113, 0.029, 3)
    panel(p, 0.0, 0.294, 1.978, 0.25, 0.049, 2.178, "iron", 0.087, 0.018, 3)
    for x in (-0.047, 0.047):
        p.disc((x, 0.332, 1.974), 0.041, 2.124, "brass", 11, 0.003)
        for z in (1.089, 2.255, 2.786):
            p.disc((x, 0.331, z), 0.058, 0.109, "clay", 11, 0.006)
    for z in (0.824, 2.391, 3.084):
        panel(p, 0.0, 0.348, z, 0.434, 0.117, 0.122, "clay", 0.041, 0.009, 2)
        for s in (-1.0, 1.0):
            rosette(p, 0.139 * s, 0.405, z, 0.035, "brass", 6)
    p.tile((0.0, 0.114, 3.552), (0.513, 0.374, 0.161), "bronze", 0.038, 0.013, 2)
    panel(p, 0.0, 0.151, 3.889, 0.392, 0.348, 0.677, "lime", 0.091, 0.025, 3)
    boss(p.front(0.0, 0.336, 3.874), (0.0, 0.0, 0.0), 0.148, "clay", 6)
    plank(c, 0.0, 0.166, 1.25, 0.404, 0.413, 5.612, "iron")
