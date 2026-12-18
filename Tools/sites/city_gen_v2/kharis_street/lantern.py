"""Shielded, top-fed street lamps fitted to the existing cast iron standards."""

from __future__ import annotations
from math import pi
import numpy as np
from ..kharis_windworks.clay import path
from ..kharis_windworks.canopy import cloth
from .sections import SIDES, arc, rim, box, lip, boss, ferrule, cable


def hood(p, enamel):
    """The old glass runs from 3.545 to 3.813 m. Keep the bore and underside open."""
    q = p.place((0.06, 1.06, 3.679))
    # Two pressed trims, a top ceramic seal, then six ventilated panels.
    for r, z, w, h, m in ((0.223, 0.162, 0.039, 0.049, "bronze"), (0.159, -0.103, 0.031, 0.038, "brass")):
        rim(q, r, w, z, h, m, n=18)
    q.pot(
        (0.0, 0.0, 0.0),
        [(0.227, 0.146), (0.261, 0.167), (0.304, 0.123), (0.349, 0.105), (0.387, 0.085)],
        ["bronze", enamel, enamel, "brass"],
        n=16,
    )
    for i in range(6):
        k = q.place(yaw=60.0 * i)
        brim = np.stack(
            [
                arc(r, z, -28.46, 28.46, 5)
                for r, z in ((0.092, 0.317), (0.151, 0.28), (0.229, 0.186), (0.285, 0.147), (0.321, 0.114))
            ]
        )
        brim[-2:, :, 2] += np.array([0.008, 0.016])[:, None] * np.cos(np.linspace(-pi, pi, 6))
        cloth(k, brim, enamel if i not in (1, 4) else "slip", 0.017)
        k.tube(brim[-1], 0.013, "brass", n=6)
        # The long contact foot on each return bridges the gap to the old cage.
        k.brace((0.143, 0.0, -0.118), (0.215, 0.0, 0.163), 0.024, 0.031, "bronze", bevel=0.004)
        k.brace((0.145, 0.0, -0.109), (0.09, 0.0, -0.163), 0.028, 0.022, "bronze", bevel=0.004)
    rim(q, 0.109, 0.037, -0.157, 0.023, enamel, n=12)


def regulator(p, enamel):
    """Retrofit around the square power box. Keep its little indicator exposed."""
    lip(p, (0.0, 0.038, 1.699), (0.368, 0.193, 0.584), "bronze", "iron", 0.033)
    for s in SIDES:
        k = p.place((s * 0.155, 0.169, 1.722))
        lip(k, (0.0, 0.0, 0.0), (0.07, 0.191, 0.508), enamel, "bronze", 0.013)
        boss(k.place((0.039 * s, 0.0, 0.058), pitch=s * 90.0), (0.0, 0.0, 0.0), 0.083, "slip", 3)
        for i in range(3):
            lip(k, (s * 0.02, -0.028, -0.152 + 0.039 * i), (0.05, 0.136, 0.018), "iron", b=0.005)
    for width, z in ((0.395, 1.938), (0.329, 1.493)):
        lip(p, (0.0, 0.123, z), (width, 0.303, 0.086), "iron", "brass", 0.016)
    q = p.front(0.0, 0.249, 1.627)
    lip(q, (0.0, 0.0, 0.005), (0.302, 0.151, 0.031), "bronze", "brass", 0.017)
    box(q, (-0.023, 0.0, 0.026), (0.159, 0.094, 0.017))
    for i in range(3):
        box(q, (-0.063 + 0.041 * i, 0.0, 0.039), (0.016, 0.069, 0.014), "slip" if i < 2 else enamel)
    q.disc((0.091, 0.0, 0.028), 0.026, 0.024, "brass", n=8)
    # Return feed and two offset cable boots.
    for x, h, color in ((-0.089, 1.217, "iron"), (0.137, 0.863, "bronze")):
        p.tube(
            path((x, 0.127, 1.494), (x, 0.127, h), (x * 0.33, -0.057, h), (0.018, -0.035, h - 0.071)),
            0.023,
            color,
            n=7,
        )
        ferrule(p, (x, 0.127, 1.474), (x, 0.127, 1.349), 0.037, "bronze")
    # Cooling fins and numbered-size knockouts on the rear of the iron casing.
    k = p.front(0.0, -0.056, 1.809).place(roll=180.0)
    lip(k, (0.0, 0.032, 0.011), (0.27, 0.32, 0.088), enamel, "iron", 0.021)
    for j in range(6):
        box(k, (0.0, -0.089 + 0.047 * j, 0.062), (0.217, 0.022, 0.036))


def shaft(p, enamel):
    # The shaft curves by 60 millimetres under the original arch, so the
    # castings follow the measured change in centre instead of a fixed axis.
    p.pot(
        (0.0, 0.0, 0.0),
        [(0.268, 0.204), (0.353, 0.198), (0.456, 0.144), (0.613, 0.106), (0.678, 0.093)],
        ["bronze", enamel, enamel, "brass"],
        n=12,
    )
    for phi in (45, 135, 225, 315):
        q = p.place(yaw=phi)
        q.brace((0.204, 0.0, 0.302), (0.098, 0.0, 0.588), 0.041, 0.049, "bronze", bevel=0.009)
    for z in (0.73, 1.143, 2.021):
        p.disc((0.016 * z, -0.014, z), 0.088, 0.058, "brass", n=12, b=0.005)
    regulator(p, enamel)
    # Stone is left visible below the foot ring. The four tie bolts anchor it
    # to the original flared plinth and a narrow sacrificial dust collar.
    rim(p, 0.197, 0.023, 0.313, 0.037, "bronze", n=12)
    for phi in (0, 90, 180, 270):
        q = p.place(yaw=phi)
        q.disc((0.182, 0.0, 0.339), 0.024, 0.017, "brass", n=6, b=0.002)


def harp(p, enamel="lagoon"):
    shaft(p, enamel)
    cable(
        p, (-0.095, -0.016, 1.97), (-0.061, -0.016, 3.237), 0.034, "bronze", taps=(0.142, 0.217, 0.691, 0.947)
    )
    for z in (2.307, 2.764, 3.122):
        lip(p, (0.002, -0.01, z), (0.239, 0.179, 0.128), "bronze", "brass", 0.025)
    # Curved return in two branches leading to the old bent head.
    for s in SIDES:
        k = p.place((0.048, 0.0, 3.177))
        line = path(
            (0.068 * s, 0.023, -0.186),
            (0.117 * s, 0.122, 1.007),
            (0.097 * s, 0.727, 1.283),
            (0.075 * s, 1.064, 0.881),
            n=14,
        )
        k.tube(line, 0.029, "bronze", n=8)
        k.brace((0.061 * s, 0.041, 0.122), (0.089 * s, 0.371, 0.788), 0.049, 0.042, enamel, bevel=0.006)
    yoke = p.place((0.054, -0.019, 3.338))
    lip(yoke, (0.0, -0.013, 0.017), (0.284, 0.197, 0.284), "bronze", "brass", 0.036)
    for s in SIDES:
        boss(yoke.place((s * 0.142, 0.0, 0.024), pitch=90.0 * s), (0.0, 0.0, 0.0), 0.119, enamel, 4)
    # Tie down the dangling end of the old cable at y=.18, z=3.41.
    yoke.brace((0.0, 0.032, 0.049), (0.0, 0.268, 0.083), 0.079, 0.06, "iron", bevel=0.009)
    ferrule(p, (0.06, 1.06, 4.014), (0.06, 1.06, 4.119), 0.087, "bronze")
    hood(p, enamel)


def flare(p, enamel="clay"):
    """A spun heat shield in lapped steps with fine upturned rims."""
    q = p.place((0.06, 1.06, 3.679))
    for r, z, w, h, m in (
        (0.201, 0.168, 0.046, 0.061, "bronze"),
        (0.159, -0.103, 0.038, 0.046, "iron"),
        (0.132, -0.146, 0.035, 0.029, "brass"),
    ):
        rim(q, r, w, z, h, m, n=18)
    for i in range(8):
        k = q.place(yaw=i * 45.0)
        k.brace((0.112, 0.0, -0.142), (0.15, 0.004, -0.082), 0.029, 0.021, enamel, bevel=0.005)
        k.brace((0.154, 0.0, -0.093), (0.191, 0.013, 0.19), 0.019, 0.017, "brass", bevel=0.002)
    # Spun returns are hollow. Leave the lower rim of the original cage
    # uncovered so it can still cast the old light.
    q.pot(
        (0.0, 0.0, 0.0),
        [(0.183, 0.183), (0.217, 0.236), (0.239, 0.238), (0.275, 0.152), (0.361, 0.077), (0.402, 0.069)],
        ["bronze", enamel, "bronze", enamel, "brass"],
        n=22,
    )
    for j in range(3):
        r = 0.315 - j * 0.064
        z = 0.127 + j * 0.077
        q.pot(
            (0.0, 0.0, 0.0),
            [(z, r - 0.01), (z + 0.009, r), (z + 0.032, r - 0.004), (z + 0.089, r - 0.103)],
            ["bronze", "brass", enamel],
            n=20,
        )
    for a in (0.0, 90.0, 180.0, 270.0):
        k = q.place(yaw=a)
        for j in range(3):
            x = 0.316 - j * 0.064
            k.brace(
                (x, 0.0, 0.142 + 0.077 * j),
                (x - 0.121, 0.0, 0.247 + 0.077 * j),
                0.031,
                0.023,
                "bronze",
                bevel=0.003,
            )
    q.disc((0.0, 0.0, 0.384), 0.093, 0.064, "iron", n=12, b=0.009)


def span(p):
    """The pulley covers the neck. Keep only the hardware below and beyond it."""
    shaft(p, "lagoon")
    hood(p, "lagoon")
    ferrule(p, (0.06, 1.06, 4.014), (0.06, 1.06, 4.119), 0.087, "bronze")
    # Grip the overhanging elbow with a second traveller clear of the canopy.
    q = p.place((0.06, 0.813, 4.265), roll=62.0)
    q.disc((0.0, 0.0, 0.0), 0.103, 0.086, "bronze", n=12, b=0.005)
    for y in (-0.031, 0.035):
        q.disc((0.0, 0.0, y), 0.122, 0.021, "brass", n=12, b=0.003)
    for s in SIDES:
        p.brace(
            (0.061 + 0.067 * s, 0.781, 4.256),
            (0.061 + 0.095 * s, 1.053, 3.991),
            0.038,
            0.036,
            "bronze",
            bevel=0.005,
        )


def vane(p):
    shaft(p, "clay")
    flare(p)
    # A sheltered tie, old split shackle and one windbreak beneath the bow.
    ferrule(p, (0.059, 0.002, 3.273), (0.061, 0.016, 3.603), 0.117, "bronze", n=10)
    q = p.place((0.062, 0.012, 3.417))
    q.brace((0.0, 0.0, 0.0), (0.0, 0.269, 0.03), 0.089, 0.054, "iron", bevel=0.006)
    q.brace((0.0, 0.094, 0.119), (0.0, 0.461, 0.832), 0.052, 0.047, "brass", bevel=0.006)
    q.brace((0.0, 0.083, 0.118), (0.0, -0.04, 0.009), 0.072, 0.049, "bronze", bevel=0.006)
    q.place((0.0, 0.461, 0.857), roll=99.0).disc((0.0, 0.0, 0.0), 0.092, 0.084, "bronze", n=12, b=0.005)
    for x in SIDES:
        plate = q.place((0.053 * x, 0.026, 0.084), pitch=90.0 * x)
        boss(plate, (0.0, 0.0, 0.0), 0.082, "clay", 4)
    p.tube(
        path((0.121, 0.074, 1.932), (0.156, 0.039, 2.419), (0.095, 0.023, 3.245), (0.029, 0.023, 3.441), n=10),
        0.022,
        "iron",
    )
    for z in (2.215, 2.287, 2.849, 3.216):
        lip(p, (0.067, 0.013, z), (0.265, 0.182, 0.068), "bronze", "brass", 0.011)


def pocket(p):
    """Confined standards can take just the power box jacket."""
    regulator(p, "slip")
    p.disc((0.021, -0.024, 0.816), 0.091, 0.049, "brass", n=12, b=0.006)
    for y, z in ((0.018, 3.404), (1.057, 4.069)):
        p.disc((0.06, y, z), 0.083, 0.087, "bronze", n=10, b=0.011)
