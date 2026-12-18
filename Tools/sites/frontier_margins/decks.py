"""Service joints tied to the real Frosthold plant. Centre-line surfaces are flush."""

from __future__ import annotations
import numpy as np
from Tools.sites.frontier_works.stock import BOTH, box, bolt, flange, lip, knee


def lozenge(p, x, y, w, d, inset, coat, z=0.014, low=-0.006):
    """Cut-off corners to avoid obstructing the fork turn."""
    a, b = w * 0.5, d * 0.5
    q = inset
    p.place((x, y, 0)).polygon(
        [
            (-a, -b + q),
            (-a + q, -b),
            (a - q, -b),
            (a, -b + q),
            (a, b - q),
            (a - q, b),
            (-a + q, b),
            (-a, b - q),
        ],
        low,
        z,
        coat,
    )


def dock(p):
    """Mass plates under the four crane feet, hard stops and two lifting lines."""
    for side in BOTH:
        y = side * 6.0
        lozenge(p, 0.0, y, 10.37, 2.82, 0.69, "ridge")
        lozenge(p, 0.0, y, 9.71, 2.52, 0.58, "gun", 0.021, 0.013)
        for end in BOTH:
            q = p.place((1.632 * end, y, 0.0))
            lip(q, (0.0, 0.0, 0.024), (1.64, 2.18, 0.017), "deck", "inox", 0.012)
            box(q, (1.79 * end, 0.862 * side, 0.024), (1.38, 0.148, 0.012), "orange")
            box(q, (1.82 * end, -0.909 * side, 0.024), (1.394, 0.064, 0.012), "inox")
            for i in range(6):
                box(q, (end * (1.174 + i * 0.255), 0.0, 0.024), (0.111, 1.086, 0.012), "ridge")
        box(p, (3.967, y, 0.026), (0.457, 1.429, 0.021), "orange")
    for side in BOTH:
        r = p.place((3.091 * side, 0.0, 0.0))
        lozenge(r, 0.0, 0.0, 1.11, 9.28, 0.236, "ridge")
        box(r, (0.0, 0.0, 0.018), (0.797, 9.28, 0.012), "gun")
        box(r, (-0.193 * side, 0.0, 0.028), (0.108, 9.41, 0.014), "inox")
        for k in range(9):
            y = -4.0 + k
            box(r, (0.139 * side, y, 0.026), (0.28, 0.917, 0.014), "deck")
            if k in (0, 1, 4, 8):
                box(r, (0.139 * side, y, 0.035), (0.19, 0.61, 0.011), "orange")


def sill(p, c):
    """Cross the actual four-metre frost break at F=94. Both barricades stay."""
    lozenge(p, 0.0, 0.0, 4.58, 6.74, 0.42, "gun", 0.063, -0.054)
    box(c, (0.0, 0.0, 0.01), (4.41, 6.58, 0.11))
    # Eight main tread plates lapped into the end members.
    for side in BOTH:
        box(p, (2.085 * side, 0.0, 0.064), (0.172, 5.989, 0.016), "ridge")
        for i, y in enumerate((-2.166, -0.719, 0.719, 2.166)):
            t = p.place((0.995 * side, y, 0.062))
            lip(t, (0.0, 0.0, 0.005), (1.938, 1.425, 0.021), "ridge", "gun", 0.014)
            for q in (-1.0, 1.0):
                for s in (-1.0, 1.0):
                    bolt(t, (0.854 * q, 0.609 * s, 0.016), 0.026, "inox")
            if i == 1 or i == 2:
                box(t, (0.0, (0.497 if i == 1 else -0.497), 0.015), (1.834, 0.105, 0.011), "orange")
            else:
                for k in range(5):
                    box(t, ((k - 2) * 0.303, 0.0, 0.014), (0.092, 0.905, 0.01), "gun")
        box(p, (0.0, 3.058 * side, 0.068), (4.117, 0.28, 0.018), "ridge")
        for j in range(10):
            k = p.place((-0.033 + (j - 4.5) * 0.39, 3.058 * side, 0.076), yaw=-32.0 * side)
            box(k, (0.0, 0.0, 0.0), (0.115, 0.23, 0.012), "orange" if j < 4 or j > 6 else "inox")


def hopper(p, c):
    """Open catch bell below the raised outlet. All four base shoes remain visible."""
    lozenge(p, 0.0, 0.0, 6.09, 6.15, 0.91, "ridge", 0.012)
    lozenge(p, 0.0, 0.0, 5.76, 5.81, 0.86, "deck", 0.017, 0.009)
    for x in BOTH:
        for y in BOTH:
            q = p.place((2.054 * x, 2.054 * y, 0.0))
            q.disc((0.0, 0.0, 0.018), 0.736, 0.017, "gun", n=16, b=0.002)
            flange(q, (0.0, 0.0, 0.03), 0.658, 0.101, 0.013, "inox", n=16)
            for a in (0, 90, 180, 270):
                bolt(q.place(yaw=a), (0.0, 0.606, 0.031), 0.027, "ridge")
        # Service shoes standing below each isolation hatch.
        for j in range(7):
            box(p, (x * (j - 3) * 0.272, 2.667 * x, 0.019), (0.145, 0.32, 0.012), "gun")
        box(p, (0.0, 2.372 * x, 0.021), (1.847, 0.115, 0.013), "orange")
        for s in BOTH:
            box(p, (2.584 * x, 0.475 * s, 0.021), (0.137, 0.81, 0.013), "ridge")

    # The outer cone catches ice grains from the existing k_flame outlet
    # at +0.93. The gap and 0.76 m bore remain open to the eye.
    p.disc((0.0, 0.0, 0.047), 0.957, 0.072, "gun", n=20, b=0.007)
    flange(p, (0.0, 0.0, 0.116), 0.865, 0.276, 0.099, "ridge", n=20)
    for j in range(8):
        bolt(p.place(yaw=45.0 * j), (0.768, 0.0, 0.171), 0.051, "inox")
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (0.057, 0.667),
            (0.167, 0.667),
            (0.249, 0.548),
            (0.411, 0.548),
            (0.624, 0.737),
            (0.691, 0.737),
            (0.691, 0.568),
            (0.451, 0.382),
            (0.173, 0.382),
        ],
        ["gun", "inox", "ridge", "ridge", "orange", "inox", "gun", "rubber"],
        n=18,
        closed=False,
    )
    flange(p, (0.0, 0.0, 0.357), 0.579, 0.052, 0.067, "orange", n=18)
    box(c, (0.0, 0.0, 0.329), (1.29, 1.29, 0.684))
    for s in BOTH:
        q = p.place(yaw=90.0 * s)
        knee(q, (0.462, 0.0, 0.303), (0.884, 0.0, 0.303), (0.884, 0.0, 0.084), 0.065, "inox")
        q.disc((0.884, 0.0, 0.06), 0.16, 0.096, "gun", n=10, b=0.009)


def feed(p, c):
    """Parts in this mesh use the mine's centreline (F=113.5, R=18)."""
    for j in (-1, 0, 1):
        q = p.place((0.0, j * 7.0, 0.0), yaw=0.0 if j else 180.0)
        hopper(q, c.place((0.0, j * 7.0, 0.0)))
    for side in BOTH:
        rail = p.place((3.48 * side, 0.0, 0.0))
        lozenge(rail, 0.0, 0.0, 1.067, 22.79, 0.276, "gun", 0.013)
        box(rail, (-0.389 * side, 0.0, 0.016), (0.086, 21.92, 0.017), "inox")
        box(rail, (0.37 * side, 0.0, 0.016), (0.055, 21.92, 0.017), "ridge")
        for j in range(-5, 6):
            y = 1.996 * j
            cap = rail.place((0.0, y, 0.0))
            lip(cap, (0.0, 0.0, 0.016), (0.567, 1.926, 0.023), "ridge", "deck", 0.013)
            for u in (-0.69, 0.69):
                box(cap, (0.0, u, 0.028), (0.341, 0.089, 0.014), "gun")
            if j in (-5, 0, 5):
                for u in (-0.325, 0.0, 0.325):
                    box(cap, (0.0, u, 0.029), (0.363, 0.157, 0.014), "orange")
    # Two visible crossover covers connecting the floor manifolds,
    # interruption at centre for the returned ore car.
    for y in (-3.5, 3.5):
        box(p, (0.0, y, 0.0), (6.11, 0.967, 0.029), "gun")
        for j in range(-5, 6):
            box(p, (0.517 * j, y, 0.018), (0.47, 0.663, 0.016), "ridge")
        box(p, (0.0, y, 0.028), (5.58, 0.085, 0.012), "inox")


def lifting_way(p, returned):
    """The fixed in-ground cable troughs line up with existing liner rack feet."""
    for side in BOTH:
        q = p.place((4.321 * side, 0.0, 0.0))
        lozenge(q, 0.0, 0.0, 2.71, 8.407, 0.403, "gun", 0.013)
        for e in BOTH:
            box(q, (0.947 * e, 0.0, 0.018), (0.23, 7.92, 0.017), "ridge")
            for j in (-1.0, 1.0):
                box(q, (0.947 * e, j * 3.571, 0.03), (0.196, 0.486, 0.012), "orange")
                # Four tapering guide ticks for the loading claws.
                for z in range(4):
                    t = j * (2.649 + 0.449 * z)
                    box(
                        q,
                        (1.21 * e, t, 0.015),
                        (0.166, 0.275 - 0.031 * z, 0.016),
                        "orange" if returned else "inox",
                    )
        box(q, (0.0, 0.0, 0.012), (1.56, 8.072, 0.015), "deck")
    for side in BOTH:
        box(p, (0.0, side * 2.72, 0.002), (6.2, 0.802, 0.031), "gun")
        for k in range(-4, 5):
            box(p, (0.656 * k, side * 2.724, 0.022), (0.591, 0.543, 0.014), "ridge")
        box(p, (0.0, side * 3.02, 0.028), (5.19, 0.113, 0.015), "orange" if returned else "inox")
    for end in BOTH:
        q = p.place((6.216 * end, 0.0, 0.0), yaw=0.0 if end > 0 else 180.0)
        lozenge(q, 0.0, 0.0, 1.717, 4.389, 0.515, "ridge", 0.013)
        box(q, (0.336, 0.0, 0.016), (0.53, 3.314, 0.019), "gun")
        for j in range(-5, 6):
            box(q, (0.339, j * 0.286, 0.027), (0.342, 0.115, 0.013), "inox" if j % 3 == 0 else "deck")


def transfer(p, c):
    # Use one draw set for the two angled service skids and unloading apron.
    k = p.place((-130.0, 0.0, 0.0))
    lifting_way(k.place((127.83, 21.545, 0.0), yaw=-11.0), False)
    lifting_way(k.place((134.51, 30.42, 0.0), yaw=169.0), True)
    dock(k.place((128.0, -24.0, 0.0)))
    gutter(
        k, [(117.48, 12.56), (118.96, 12.56), (120.05, 13.65), (120.05, 26.06), (123.49, 29.5), (127.71, 29.5)]
    )
    gutter(k, [(120.05, 22.59), (121.33, 22.59)])


def gate_beacon(p, c):
    """Pair of raised fork guides bolted through the exposed frost anchors."""
    lip(p, (0.0, 0.0, -0.014), (0.812, 0.461, 0.166), "gun", "ridge", 0.048)
    box(c, (0.0, 0.0, -0.023), (0.789, 0.405, 0.189))
    for side in BOTH:
        bolt(p, (0.312 * side, -0.126, 0.078), 0.047)
        bolt(p, (0.312 * side, 0.126, 0.078), 0.047)
    p.disc((0.0, 0.0, 0.093), 0.219, 0.101, "orange", n=12, b=0.018)
    p.disc((0.0, 0.0, 0.155), 0.165, 0.156, "rubber", n=12, b=0.011)
    # A folded, ceramic-backed reflector wand. The lever is recessed
    # between the protective cheek pieces on the inside of the gate.
    lip(p, (0.0, 0.0, 0.426), (0.219, 0.258, 0.513), "pearl", "ridge", 0.028)
    box(c, (0.0, 0.0, 0.405), (0.237, 0.259, 0.742))
    for s in BOTH:
        lip(p, (0.0, 0.126 * s, 0.464), (0.193, 0.039, 0.267), "gun", "ridge", 0.007)
        for k in range(3):
            box(p, (0.0, 0.147 * s, 0.402 + k * 0.068), (0.14, 0.014, 0.028), "orange")
    p.disc((0.0, 0.0, 0.628), 0.206, 0.103, "gun", n=12, b=0.012)
    p.disc((0.0, 0.0, 0.821), 0.153, 0.37, "orange", n=12, b=0.018)
    p.disc((0.0, 0.0, 0.808), 0.158, 0.203, "marker", n=12, b=0.008)
    for phi in (30.0, 150.0, 270.0):
        q = p.place(yaw=phi)
        box(q, (0.168, 0.0, 0.817), (0.058, 0.052, 0.305), "gun")
    lip(p, (0.0, 0.0, 0.999), (0.456, 0.39, 0.119), "gun", "orange", 0.045)
    box(c, (0.0, 0.0, 0.867), (0.356, 0.35, 0.389))
    # The short, plugged service loop returns to the sole.
    knee(p, (0.089, 0.0, 0.413), (0.293, 0.0, 0.302), (0.226, 0.0, 0.053), 0.031, "rubber")
    p.disc((0.226, 0.0, 0.087), 0.065, 0.075, "inox", n=8, b=0.008)


def gutter(p, path):
    """Below-heel service carrier with removable channel covers."""
    for j, (a, b) in enumerate(zip(path, path[1:])):
        a, b = np.asarray(a), np.asarray(b)
        u, v = b - a
        length = np.hypot(u, v)
        q = p.place([*((a + b) * 0.5), 0.0], yaw=np.degrees(np.arctan2(v, u)))
        box(q, (0.0, 0.0, 0.002), (length, 0.619, 0.026), "ridge")
        box(q, (0.0, 0.0, 0.015), (length - 0.04, 0.453, 0.011), "gun")
        count = max(1, int(length / 1.64 + 0.5))
        span = length / count
        for i in range(count):
            x = (i - (count - 1) * 0.5) * span
            box(q, (x, 0.0, 0.021), (span - 0.056, 0.343, 0.011), "deck")
            box(q, (x, 0.053, 0.026), (span - 0.165, 0.047, 0.009), "inox")
            if i == count - 1:
                box(q, (x, -0.087, 0.026), (0.228, 0.067, 0.009), "orange")
        if j:
            station = p.place((*a, 0.0))
            station.disc((0.0, 0.0, 0.016), 0.417, 0.032, "gun", n=12, b=0.004)
            station.disc((0.0, 0.0, 0.031), 0.335, 0.011, "ridge", n=12, b=0.002)
            flange(station, (0.0, 0.0, 0.035), 0.266, 0.038, 0.009, "orange", n=16)
            box(station, (0.0, 0.0, 0.036), (0.267, 0.064, 0.011), "rubber")
