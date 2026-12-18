"""Water-fed agaves in the two empty cells of the original civic planter.

Keep the seating side and light strip clear. The new tap and plants are
inside the original trough. Their folded leaves are closed geometry.
"""

from __future__ import annotations

from contextlib import contextmanager
from math import pi
from random import Random

import numpy as np

from ..kharis_windworks.clay import MATERIALS, point, path
from ..kharis_windworks.canopy import cloth
from .sections import SIDES, lip, boss, cable, ferrule


@contextmanager
def palette():
    """Use the Medina's existing opaque leaves and olive finish only while exporting."""
    extra = {
        "street_leaf": ("FoliageGreen", (0.234, 0.369, 0.162)),
        "street_seed": ("OliveArmor", (0.386, 0.426, 0.226)),
    }
    for key in extra:
        if key in MATERIALS:
            raise ValueError(f"Conflicting street material {key}")
    MATERIALS.update(extra)
    try:
        yield
    finally:
        for key in extra:
            del MATERIALS[key]


def _crown(p, key, small):
    # A central spear and successive, less vertical whorls. Each blade has a
    # heavy water-storing keel and a slight change of twist along the tip.
    rng = Random(key)
    for i in range(16):
        level = i / 15.0
        k = p.place(yaw=137.534 * i + rng.uniform(-9.0, 9.0))
        s = rng.uniform(0.84, 1.04) * small
        height = s * (0.493 - 0.385 * level)
        outward = s * (0.072 + 0.259 * level)
        w = s * rng.uniform(0.051, 0.081)
        beta = rng.uniform(-0.96, 1.07)
        v = np.linspace(0.0, 1.0, 7)[:, None]
        u = np.array([-0.99, -0.33, 0.0, 0.31, 0.98])[None, :]
        offset = outward * v**1.51 + 0.033 * v
        spread = 1.115 - v**1.77
        bend = 0.019 * np.sin(2.388 * v + beta)
        twist = beta * v * 0.77
        keel = (0.038 * (u * u - 0.721) + 0.006 * np.sin(7.3 * v)) * spread
        x = offset + keel * np.cos(twist) - spread * w * u * np.sin(twist)
        y = spread * w * u * np.cos(twist) + keel * np.sin(twist) + bend * v
        z = height * v + 0.118 * np.sin(pi * v) * level + 0.014 * u**2 * spread
        cloth(k, point(x, y, z), "street_seed" if i in (0, 2, 7, 10) else "street_leaf", 0.004)
    # Flowering branch grows out of the same collar. No planes or decals.
    stem = path((0.0, 0.0, 0.0), (0.0, 0.044, 0.262), (0.022, 0.038, 0.48), (0.124, 0.015, 0.702), n=13) * small
    p.tube(stem, 0.012, "street_seed", n=6)
    for j, node in enumerate(stem[8:]):
        k = p.place(node, yaw=139.0 * j)
        h = 0.045 if j < 3 else 0.021
        k.rod((0.0, 0.0, 0.0), (h, 0.0, 0.033), 0.007, "street_seed", n=5)
        k.place((h, 0.0, 0.026), pitch=21.0).pot(
            (0.0, 0.0, 0.0),
            [(0.0, 0.007), (0.021, 0.018), (0.044, 0.019), (0.064, 0.008)],
            ["street_seed", "clay", "clay"],
            n=6,
        )


def basin(p):
    # A bowed distribution line follows the curved rear casing, held by
    # three service saddles. The face of the carton is kept clear.
    mid = np.linspace(-1.58, 1.58, 18)
    line = point(mid, 0.909 - 0.06 * mid * mid, 0.795 + 0.023 * np.cos(1.234 * mid))
    p.tube(line, 0.028, "bronze", n=8)
    for x in (-1.564, -0.631, 0.691, 1.563):
        y = 0.909 - 0.06 * x * x
        cable(p, (x, y, 0.597), (x, y, 0.851), 0.037, "bronze", taps=(0.508, 0.86), n=10)
        lip(p, (x, y, 0.789), (0.089, 0.102, 0.089), "iron", "brass", 0.012)
    for x, y, key, s in ((-0.688, 0.481, 446, 0.917), (0.696, 0.531, 712, 1.0)):
        k = p.place((x, y, 0.649))
        k.pot(
            (0.0, 0.0, 0.0),
            [(-0.052, 0.159), (0.037, 0.174), (0.109, 0.211), (0.132, 0.203), (0.143, 0.161), (0.079, 0.147)],
            ["clay", "clay", "brass", "clay", "iron"],
            n=17,
        )
        k.disc((0.0, 0.0, 0.067), 0.151, 0.051, "iron", n=17, b=0.002)
        _crown(k.place((0.0, 0.0, 0.082), yaw=144.0 if x < 0.0 else 6.0), key, s)
        # A short bowed return mounted to the rear edge of the little pot.
        k.tube(
            path(
                (0.0, 0.178, 0.098), (0.096, 0.237, 0.051), (0.024, 0.308, 0.119), (0.0, 0.881 - y, 0.166), n=7
            ),
            0.018,
            "brass",
            n=7,
        )
    # Cast inspection door. Follow the trough's 8.7 degree rake. A band
    # of open scallops reveals the dark intake below the drawer pull.
    f = p.place((0.0, 1.038, 0.373), roll=-8.63).front()
    lip(f, (0.0, 0.0, 0.003), (0.548, 0.365, 0.061), "bronze", "iron", 0.056)
    lip(f, (0.0, 0.0, 0.036), (0.46, 0.264, 0.036), "clay", "brass", 0.028)
    lip(f, (0.0, 0.016, 0.051), (0.347, 0.104, 0.022), "iron", "bronze", 0.019)
    for i in range(-3, 4):
        lip(f, (i * 0.044, 0.017, 0.064), (0.021, 0.083, 0.019), "bronze", "brass", 0.005)
    lip(f, (0.0, -0.07, 0.068), (0.169, 0.029, 0.042), "brass", "bronze", 0.007)
    for x in SIDES:
        for z in SIDES:
            f.disc((x * 0.228, z * 0.11, 0.037), 0.018, 0.012, "brass", n=6, b=0.001)
        q = p.place((x * 0.983, 0.984, 0.375), yaw=-6.1 * x, roll=-8.63)
        lip(q, (0.0, 0.0, 0.0), (0.112, 0.084, 0.57), "bronze", "brass", 0.016)
        lip(q, (0.0, 0.036, 0.0), (0.067, 0.031, 0.414), "iron", "bronze", 0.009)
        for z in (-0.216, 0.216):
            boss(q.front(0.0, 0.046, z), (0.0, 0.0, 0.0), 0.051, "clay", 3, n=8)
    # The indicator head is turned sideways to face a standing caretaker.
    k = p.place((1.731, 0.414, 0.615), yaw=-61.0)
    k.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.051, 0.119),
            (0.013, 0.144),
            (0.083, 0.137),
            (0.141, 0.112),
            (0.243, 0.104),
            (0.327, 0.098),
            (0.348, 0.074),
            (0.373, 0.057),
        ],
        ["bronze", "brass", "iron", "clay", "clay", "bronze", "brass"],
        n=13,
    )
    k.disc((0.0, 0.0, 0.384), 0.059, 0.039, "bronze", n=10)
    boss(k.front(0.0, 0.114, 0.215), (0.0, 0.0, 0.0), 0.084, "iron", 3, n=12)
    p.tube(
        path((1.58, 0.757, 0.792), (1.778, 0.743, 0.961), (1.453, 0.551, 1.116), (1.731, 0.414, 1.011), n=10),
        0.025,
        "bronze",
        n=8,
    )
    ferrule(p, (1.731, 0.414, 0.995), (1.66, 0.454, 1.03), 0.044, "iron")
