"""Tension fittings for the suspended four-corner canopy. Keep the existing cloth, brackets and lamps."""

from __future__ import annotations
from ..kharis_windworks.clay import path
from .sections import SIDES, rim, lip, boss, ferrule, cable

# The four existing steel uprights are 233 x 240 mm and 1.55 m tall.
# X is outboard across the street. The elbow bearing sits above the drum.
JAW = (3.884, 1.75, 3.95)
EYE = (0.185, 0.0, 0.42)
BARS = (0.628, 1.061, 1.805, 2.991, 4.831, 6.631)


def pulley(p, enamel="clay"):
    """Backbone, wearing cheeks and a hand release winding drum under the upper pin."""
    p.tile((0.091, 0.0, -0.051), (0.182, 0.293, 1.549), "bronze", 0.039, 0.013, 1)
    for z, w in ((-0.736, 0.232), (0.158, 0.119), (0.736, 0.159)):
        lip(p, (0.022, 0.0, z), (0.364, 0.366, w), "iron", "brass", 0.033)
    for s in SIDES:
        # The sides take a tension rod from the upper socket to a captive heel.
        k = p.place((0.026, 0.156 * s, 0.0))
        cable(
            k,
            (0.01, 0.0, -0.71),
            (0.0, 0.0, 0.732),
            0.025,
            "brass",
            taps=(0.19, 0.566, 0.914),
            band="iron",
            n=8,
        )
        lip(k, (0.073, 0.0, 0.447), (0.18, 0.048, 0.366), enamel, "brass", 0.022)
        q = k.place((0.164, 0.031 * s, 0.418), roll=-90.0 * s)
        boss(q, (0.0, 0.0, 0.0), 0.131, "iron", 5, tip="brass", n=12)
    # Sideways drum set deep between the cheek plates. The thin separate
    # turns at its waist catch light in the shade under the canopy.
    v = p.front(0.247, 0.0, -0.34)
    v.disc((0.0, 0.0, 0.0), 0.151, 0.317, "iron", n=18, b=0.008)
    for j in range(5):
        v.disc((0.0, 0.0, -0.104 + 0.052 * j), 0.167, 0.047, "bronze", n=18, b=0.008)
    for s in SIDES:
        cap = v.place((0.0, 0.0, s * 0.151), roll=90.0 * (1.0 - s))
        cap.disc((0.0, 0.0, 0.003), 0.217, 0.051, "iron", n=18, b=0.007)
        cap.disc((0.0, 0.0, 0.036), 0.194, 0.036, enamel, n=18, b=0.006)
        rim(cap, 0.181, 0.019, 0.052, 0.031, "brass", n=16)
        boss(cap, (0.0, 0.0, 0.057), 0.114, "bronze", 5, tip="brass", n=14)
        # Bearing arm beyond the rotor.
        p.brace((0.123, 0.157 * s, -0.667), (0.276, 0.191 * s, -0.457), 0.096, 0.086, "bronze", bevel=0.01)
        p.brace((0.13, 0.163 * s, 0.076), (0.297, 0.178 * s, -0.219), 0.093, 0.071, "bronze", bevel=0.01)
    cable(p, (0.228, 0.0, -0.167), (0.241, 0.0, 0.368), 0.043, "iron", taps=(0.15, 0.89), n=9)
    ferrule(p, (0.241, 0.0, 0.287), (0.241, 0.0, 0.381), 0.068, "bronze")
    # Round journal for stays. Its outboard face also caps a free-standing lamp mount.
    p.place(EYE, roll=90.0).disc((0.0, 0.0, 0.0), 0.139, 0.386, "iron", n=14, b=0.012)
    lip(p, (0.156, 0.0, 0.723), (0.173, 0.223, 0.103), enamel, "bronze", 0.032)
    # Heel and keyed release under the assembly. No detached dangling weight.
    p.pot(
        (0.122, 0.0, 0.0),
        [(-0.934, 0.054), (-0.907, 0.09), (-0.856, 0.069), (-0.807, 0.096), (-0.727, 0.119)],
        ["bronze", "brass", enamel, "iron"],
        n=10,
    )


def brace(p, length):
    """Articulated rigid stay on +X. Origin and far pin are the two measured scene contacts."""
    u = p.place(pitch=90.0)
    h = length
    if h > 1.25:
        v = 1.0 if h < 2.7 else 1.176
    else:
        v = 0.731 if h < 0.89 else 0.914
    r = 0.044 * v
    # Telescope from the fabric jaw into a clay sleeve. A parallel return
    # line re-enters the rod before it reaches the rain seal on the wall.
    cable(p, (0.021, 0.0, 0.0), (h, 0.0, 0.0), r, "bronze", taps=(0.174, 0.522, 0.723), n=9)
    u.pot(
        (0.0, 0.0, 0.0),
        [
            (h * 0.24, r * 1.023),
            (h * 0.275, r * 1.526),
            (h * 0.335, r * 1.532),
            (h * 0.641, r * 1.421),
            (h * 0.659, r * 1.229),
            (h * 0.688, r * 1.023),
        ],
        ["iron", "brass", "iron", "bronze", "brass"],
        n=10,
    )
    if h > 1.25:
        u.disc((0.0, 0.0, h * 0.6), r * 1.665, 0.125, "clay", n=12)
        a, b = h * 0.117, h * 0.893
        web = path((a, 0.0, 0.0), (a + 0.205, 0.0, -0.157), (b - 0.245, 0.0, -0.224), (b, 0.0, 0.0), n=10)
        p.tube(web, 0.021 * v, "iron", n=7)
        for i in (2, 7):
            x = web[i]
            p.brace(x, (x[0], 0.0, 0.0), 0.044, 0.039, "brass", bevel=0.003)
    # Domed ball and socket, sunk into the receiving wall at the far end.
    u.pot(
        (0.0, 0.0, 0.0),
        [
            (h - 0.237 * v, r * 0.861),
            (h - 0.133 * v, r * 1.971),
            (h - 0.071 * v, r * 2.347),
            (h - 0.014 * v, r * 2.649),
            (h + 0.05 * v, r * 2.103),
        ],
        ["brass", "bronze", "iron", "bronze"],
        n=12,
    )
    u.disc((0.0, 0.0, h - 0.025 * v), r * 2.88, 0.034 * v, "iron", n=12)
    for j in (0.0, 120.0, 240.0):
        u.place(yaw=j).disc((r * 1.981, 0.0, h - 0.102 * v), 0.019 * v, 0.053 * v, "brass", n=6, b=0.0)


def journal(p):
    """A shoe set directly against the standard where a return drum will not fit."""
    q = p.place(EYE, pitch=90.0)
    q.pot(
        (0.0, 0.0, 0.0),
        [(-0.116, 0.145), (-0.061, 0.137), (-0.047, 0.118), (-0.029, 0.111), (0.026, 0.092)],
        ["iron", "brass", "bronze", "iron"],
        n=10,
    )
    rim(q, 0.151, 0.029, -0.051, 0.024, "bronze", n=10)
    for a in (45.0, 135.0, 225.0, 315.0):
        q.place(yaw=a).disc((0.116, 0.0, -0.038), 0.021, 0.036, "brass", n=6, b=0.0)
