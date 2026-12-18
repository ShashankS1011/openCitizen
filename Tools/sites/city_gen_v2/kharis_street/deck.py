"""Grease traps and removable strainers around the uphill deck's existing openings."""

from __future__ import annotations
import numpy as np
from .sections import SIDES, rim, box, lip


def iris(p, enamel="lagoon"):
    """Brass air register on the 1.96 m grate. All faces lie within two centimetres of the deck."""
    # Four mitred inset spandrels. The old floor has open ceramic joints at +/-1m.
    for angle in range(0, 360, 90):
        q = p.place(yaw=angle)
        q.polygon(
            [(0.415, 0.908), (0.669, 0.644), (0.914, 0.438), (0.971, 0.435), (0.971, 0.965), (0.419, 0.965)],
            -0.009,
            0.006,
            "bronze",
            chamfer=0.022,
        )
        q.polygon([(0.594, 0.891), (0.885, 0.593), (0.885, 0.891)], 0.004, 0.011, enamel, chamfer=0.066)
        q.disc((0.817, 0.826, 0.012), 0.041, 0.008, "brass", n=8, b=0.001)
        box(q, (0.0, 0.932, 0.006), (0.817, 0.077, 0.011), "iron")
        box(q, (0.0, 0.944, 0.014), (0.57, 0.027, 0.006), "brass")
    rim(p, 0.941, 0.147, 0.003, 0.017, "iron", n=40)
    rim(p, 0.926, 0.039, 0.012, 0.009, "brass", n=40)
    rim(p, 0.828, 0.029, 0.013, 0.009, enamel, n=40)
    rim(p, 0.304, 0.065, 0.004, 0.016, "bronze", n=24)
    rim(p, 0.264, 0.023, 0.012, 0.009, "brass", n=24)
    for i in range(16):
        k = p.place(yaw=22.5 * i)
        # Full-height hollow blades leave much of the original grille visible.
        blade = np.array(
            [[0.252, -0.082], [0.394, -0.049], [0.807, 0.197], [0.792, 0.244], [0.528, 0.118], [0.266, -0.009]]
        )
        k.polygon(blade, -0.009, 0.008, "bronze" if i % 4 else enamel, chamfer=0.037)
        k.brace((0.307, -0.023, 0.01), (0.745, 0.204, 0.01), 0.016, 0.008, "brass", bevel=0.0)
        if i % 2:
            k.disc((0.864, 0.0, 0.012), 0.024, 0.007, "bronze", n=6, b=0.0)
        else:
            box(k, (0.864, 0.0, 0.013), (0.047, 0.096, 0.007), "slip")


def lattice(p):
    """Iron diagonals clasped under bronze service covers, 18 mm overall reveal."""
    for side in SIDES:
        # The old ribs run on X, so the cross-struts are skewed, not coplanar.
        for along in (-0.922, -0.306, 0.306, 0.922):
            k = p.place((along * 0.884, side * 0.918, 0.0))
            lip(k, (0.0, 0.0, 0.002), (0.293, 0.105, 0.023), "bronze", "brass", 0.009)
            k.disc((0.081, 0.0, 0.015), 0.033, 0.006, "iron", n=6, b=0.001)
        for x in (-0.829, -0.406, 0.015, 0.436, 0.859):
            target = x + (0.172 if x <= 0.019 else -0.172)
            p.brace((x, 0.935 * side, 0.002), (target, 0.0, 0.002), 0.046, 0.019, "iron", bevel=0.004)
            p.brace((x, 0.886 * side, 0.012), (target, 0.072 * side, 0.012), 0.017, 0.008, "bronze", bevel=0.0)
        box(p, (0.0, side * 0.938, 0.003), (1.907, 0.038, 0.013), "iron")
        box(p, (side * 0.944, 0.0, 0.001), (0.05, 1.897, 0.017), "bronze")
        for z in (-0.698, 0.698):
            box(p, (0.926 * side, z, 0.009), (0.112, 0.187, 0.009), "brass")
            p.disc((0.926 * side, z, 0.014), 0.038, 0.006, "iron", n=6, b=0.0)
    lip(p, (0.0, 0.0, 0.0), (1.882, 0.164, 0.024), "iron", "bronze", 0.021)
    for a in range(-3, 4):
        box(p, (0.216 * a, 0.0, 0.013), (0.164, 0.079, 0.008), "brass" if a in (-3, 3) else "slate")
