"""Illuminated lock and east-node lintels, on the original Tycho monolith."""

from __future__ import annotations

import numpy as np
from Tools.site_letters import outline, relief
from Tools.sites.frontier_works.stock import BOTH, box, bolt, flange, lip, pipe, unit

# Coordinates relative to the same (-22,47,0) legacy pose as the pressure visor.
# First surface is the lintel plane. All four original labels stand 12 mm proud.
PORTALS = (
    ("SURFACE", (0.0, -0.55, 2.569), 180.0, 2.214),
    ("HALL", (0.0, -13.54, 2.758), 0.0, 1.611),
    ("AIRLOCK", (0.0, -6.46, 2.758), 180.0, 2.214),
    ("PAD 02", (-3.54, -10.0, 2.758), -90.0, 1.941),
)


def cast(p, title, width, height):
    """Solid relief with a glazed enamel face, no disconnected or paper-thin quads."""
    vertices, indices = outline(title, width, height, "transit")
    pts, shell = relief(vertices, indices, -0.003, 0.006)
    v = np.asarray(pts, dtype=float)
    for code, faces, material in (
        (3, [f for f in shell if len(f) == 3], "luminaire"),
        (4, [f for f in shell if len(f) == 4], "blue"),
    ):
        xyz = v[np.asarray(faces)]
        normal = unit(np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]))
        n = np.repeat(normal[:, None], code, axis=1)
        if code == 3:
            uv = xyz[:, :, :2].copy()
            tri = np.arange(3 * len(xyz), dtype=np.int32).reshape(-1, 3)
        else:
            uv = np.zeros_like(xyz[:, :, :2])
            uv[:, 1:3, 0] = np.linalg.norm(xyz[:, 1] - xyz[:, 0], axis=-1)[:, None]
            uv[:, :, 1] = xyz[:, :, 2]
            tri = np.arange(4 * len(xyz), dtype=np.int32).reshape(-1, 4)[:, (0, 1, 2, 0, 2, 3)].reshape(-1, 3)
        p._emit(xyz, n, uv, tri, material)


def lintels(p):
    """Keep the wayfinding, lane lights, portal hardware and opening heights."""
    for title, pivot, angle, width in PORTALS:
        q = p.place(pivot, yaw=angle).front()
        # A 30 mm proud cover plate hides the old blocks at glancing angles,
        # embedded 8 mm so its chamfer seats against the hard metalwork.
        q.tile((0.0, 0.0, 0.011), (width, 0.359, 0.038), "ridge", 0.063, 0.008, n=3)
        q.tile((0.0, 0.0, 0.031), (width - 0.048, 0.316, 0.016), "gun", 0.047, 0.005, n=3)
        lock = title == "SURFACE"
        cast(q.place((0.0, -0.015 if lock else 0.0, 0.039)), title, width - 0.43, 0.201 if lock else 0.232)
        for side in BOTH:
            x = side * (width * 0.5 - 0.133)
            q.tile((x, 0.0, 0.041), (0.124, 0.213, 0.013), "blue", 0.027, 0.004, n=2)
            # A round telltale, distinct from the straight capital strokes.
            q.disc((x, 0.0, 0.048), 0.044, 0.011, "inox", n=10, b=0.002)
            q.disc(
                (x, 0.0, 0.053),
                0.031,
                0.009,
                "marker" if title in ("AIRLOCK", "SURFACE") else "luminaire",
                n=12,
                b=0.0027,
            )


def utilities(p, lamps):
    """Pressure inspection lamps above the two locker edges.

    Clear the original 1.32 by 1.92 m amber panel and its housing. The
    actual ceiling is 2.7 m up. All hanging gear stays above the lintels.
    """
    for side, lamp in zip(BOTH, lamps):
        q = p.place(lamp.point, axes=lamp.basis())
        w, h = lamp.span
        lip(q, (0.0, 0.0, -0.127), (w + 0.211, h + 0.103, 0.206), "ridge", "gun", 0.044)
        lip(q, (0.0, 0.0, -0.063), (w + 0.109, h + 0.068, 0.092), "blue", "ridge", 0.023)
        box(q, (0.0, 0.0, -0.024), (w, h, 0.028), "luminaire")
        for j in BOTH:
            box(q, (j * (w * 0.5 + 0.055), 0.0, -0.058), (0.046, 0.192, 0.092), "orange")
            x = side * 1.223
            # Integral service offtakes, joined to the roof and heater run.
            lip(p, (x, lamp.point[1] + j * 0.872, 2.598), (0.481, 0.144, 0.224), "gun", "ridge", 0.024)
            lip(p, (x, lamp.point[1] + j * 0.872, 2.493), (0.452, 0.124, 0.054), "ridge", "inox", 0.017)
        pipe(
            p,
            (side * 1.356, -4.958, 2.563),
            (side * 1.356, -1.38, 2.563),
            0.049,
            "orange",
            bands=(0.057, 0.23, 0.76, 0.937),
            trim="gun",
            n=10,
        )
        for y in (-4.899, -1.461):
            lip(p, (side * 1.361, y, 2.614), (0.283, 0.219, 0.213), "ridge", "gun", 0.031)
    # Flush, interrupted deck inserts inside the cassette. No kerb.
    for side in BOTH:
        for j in range(4):
            y = -4.777 + j * 1.021
            q = p.place((side * 0.991, y, 0.0))
            lip(q, (0.0, 0.0, 0.061), (0.116, 0.983, 0.011), "gun", "ridge", 0.015)
            box(q, (0.0, 0.0, 0.067), (0.043, 0.835, 0.006), "inox")
            for k in BOTH:
                box(q, (0.0, k * 0.378, 0.071), (0.056, 0.109, 0.006), "marker" if j > 1 else "luminaire")


def pressure_dial(q):
    q.disc((0.0, 0.0, 0.056), 0.204, 0.047, "inox", n=26, b=0.009)
    q.disc((0.0, 0.0, 0.078), 0.176, 0.018, "gun", n=26, b=0.004)
    flange(q, (0.0, 0.0, 0.088), 0.129, 0.027, 0.024, "marker", n=13, a=116.0, b=238.0)
    flange(q, (0.0, 0.0, 0.088), 0.129, 0.027, 0.024, "luminaire", n=10, a=-45.0, b=102.0)
    for j in range(12):
        g = q.place(yaw=108.0 + j * 30.0)
        box(g, (0.145, 0.0, 0.087), (0.032 if not j % 3 else 0.017, 0.013, 0.012), "inox")
    g = q.place(yaw=61.0)
    box(g, (0.037, 0.0, 0.101), (0.196, 0.018, 0.014), "pearl")
    g.disc((0.0, 0.0, 0.097), 0.042, 0.039, "orange", n=10, b=0.01)


def scrubber(p):
    """Shallow pressure manifold above the locker returns, outside both door tracks."""
    for side in BOTH:
        # Origin in the wall. Vertical is local Y, outward is local Z.
        q = p.place((1.5 * side, -3.067, 0.0), yaw=90.0 * side).front()
        for x in (-1.59, 1.59):
            lip(q, (x, 1.473, 0.017), (0.177, 2.245, 0.062), "ridge", "gun", 0.018)
            pipe(
                q,
                (x, 0.313, 0.066),
                (x, 2.531, 0.066),
                0.033,
                "inox",
                bands=(0.126, 0.28, 0.73, 0.85),
                trim="orange",
                n=9,
            )
            for z in (0.367, 1.49, 2.43):
                lip(q, (x, z, 0.053), (0.161, 0.124, 0.117), "gun", "ridge", 0.021)
                box(q, (x, z, 0.113), (0.053, 0.066, 0.009), "marker" if z == 1.49 else "inox")
        lip(q, (0.0, 2.207, 0.011), (3.07, 0.452, 0.066), "ridge", "gun", 0.026)
        for j in (-1, 0, 1):
            lip(q, (j, 2.216, 0.048), (0.914, 0.314, 0.041), "blue", "gun", 0.018)
            for k in range(-4, 5):
                box(q, (j + k * 0.08, 2.244, 0.069), (0.041, 0.163, 0.024), "gun")
            box(q, (j, 2.124, 0.071), (0.637, 0.028, 0.009), "inox")
            box(q, (j + 0.32, 2.124, 0.074), (0.125, 0.028, 0.009), "luminaire" if j != 1 else "marker")
        if side < 0:
            # Only the 20 cm gaps between the three solid cabinets are dressed.
            for k in (-0.467, 0.533):
                lip(q, (k, 1.071, 0.033), (0.146, 1.961, 0.083), "gun", "ridge", 0.018)
                box(q, (k, 1.727, 0.079), (0.063, 0.418, 0.021), "orange")
            continue
        # Opposite the cabinets, full-width hazard marking stays unobstructed.
        lip(q, (0.092, 1.595, 0.011), (2.671, 0.697, 0.057), "blue", "gun", 0.043)
        for x in (-0.834, 0.827):
            pressure_dial(q.place((x, 1.591, 0.0)))
            for dz in (-0.276, 0.266):
                bolt(q, (x, dz + 1.591, 0.043), 0.019)
        lip(q, (0.0, 1.596, 0.045), (0.769, 0.571, 0.036), "ridge", "gun", 0.027)
        for j in range(-2, 3):
            box(q, (0.0, 1.588 + j * 0.084, 0.065), (0.632, 0.053, 0.028), "gun")
            box(q, (-0.187, 1.588 + j * 0.084, 0.081), (0.166, 0.018, 0.008), "luminaire" if j >= 1 else "inox")
        lip(q, (0.0, 0.559, 0.022), (2.957, 0.577, 0.063), "ridge", "gun", 0.022)
        for j in (-1, 0, 1):
            lip(q, (j, 0.568, 0.044), (0.878, 0.394, 0.047), "gun", "blue", 0.021)
            for k in (-1, 0, 1):
                box(q, (j, 0.578 + k * 0.112, 0.069), (0.777, 0.058, 0.031), "ridge")
