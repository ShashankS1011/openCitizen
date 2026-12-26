"""Suspended luminaires in the tall central hall, selected by local use."""

from __future__ import annotations

from math import cos, sin, tau

from ....nightlane.metal import AMBER, BULB, COOL
from ...crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    COPPER,
    DARK,
    HONEY,
    ICE,
    PAINT,
    PEARL,
    RED,
    SLATE,
    SPAR,
    WHITE,
)
from . import plan as p

SCHEMES = {
    "dusk": (BLUE, COPPER, RED, (1.0, 0.341, 0.221)),
    "gold": (p.ROSE, BRASS, HONEY, BULB),
    "ion": (SLATE, ALLOY, ICE, COOL),
    "day": (PEARL, BRASS, WHITE, BULB),
    "yard": (DARK, PAINT, HONEY, AMBER),
}


def style(lobby):
    trade = lobby.climate.trade
    if trade in ("after", "spark"):
        return "dusk"
    if trade in ("works", "kiln", "freight", "hangar", "tackle"):
        return "yard"
    if trade in ("council", "bourse", "pier", "quay"):
        return (
            "day"
            if lobby.section.name in ("laguna", "solarium", "consulate")
            else "ion"
        )
    return "ion" if lobby.section.name in ("mistral", "observatory") else "gold"


def pearl(m, radius, mat):
    m.lathe(
        [
            (radius * sin(a), radius * cos(a))
            for a in (-1.48, -1.26, -0.883, -0.45, 0.0, 0.45, 0.883, 1.26, 1.48)
        ],
        mat,
        20,
    )


def orbit(m, s, metal, trim, light):
    """Nested hoops and epicycles, with long counterweights below the hub."""
    m.drum(0.0, 0.0, 6.161, 0.099, 0.099, 2.54, SPAR, 20, True)
    pearl(m.moved(z=5.99), 0.567, light)
    m.ring(0.0, 0.0, 5.936, 0.604, 0.604, 0.053, 0.088, trim, 28)
    for i, (bearing, angle, r) in enumerate(
        ((0.0, 19.0, 2.37), (77.0, -35.0, 1.977), (215.0, 58.0, 1.377))
    ):
        q = m.moved(z=5.9, yaw=bearing).pitched(angle)
        q.ring(
            0.0,
            0.0,
            0.0,
            r,
            r,
            0.114,
            0.191 if i < 2 else 0.12,
            trim if i != 1 else metal,
            42,
        )
        q.ring(0.0, 0.0, -0.052, r + 0.017, r + 0.017, 0.046, 0.047, light, 44)
        moon = q.moved(yaw=(27.0, -13.0, -31.0)[i]).moved(r)
        pearl(moon, 0.236 - 0.033 * i, metal if i == 0 else trim)
        moon.ring(0.0, 0.0, 0.0, 0.298, 0.298, 0.066, 0.047, light, 16)
        opposite = q.moved(yaw=180.0).moved(r)
        opposite.drum(0.0, 0.0, 0.0, 0.215, 0.215, 0.39, SPAR, 12)
        opposite.drum(0.0, 0.0, 0.159, 0.248, 0.248, 0.059, trim, 16)
    for i in range(18):
        a = tau * i / 18.0
        x, y = 2.825 * cos(a), 2.825 * sin(a)
        z = 4.923 + 0.43 * cos(3.0 * a)
        m.beam((x, y, 7.457), (x, y, z), 0.025, ALLOY, n=6)
        m.drum(x, y, z + 0.251, 0.037, 0.037, 0.673, light, 8)
        m.drum(x, y, z - 0.082, 0.062, 0.062, 0.154, trim, 8)


def fan(m, s, metal, trim, light):
    """A pair of open rosettes. Lower bowl carries a louvred reading lamp."""
    for count, reach, h in ((19, 2.179, 6.92), (13, 1.47, 6.218)):
        for j in range(count):
            q = m.moved(z=h, yaw=j * 360 / count)
            z = 0.077 * sin(0.44 * j)
            line = (
                (0.258, 0.05),
                (0.44, -0.392),
                (0.91, -0.663),
                (reach - 0.222, -0.66),
                (reach, z - 0.38),
            )
            q.loft(
                [
                    [
                        (x, -w, y - 0.057),
                        (x, w, y - 0.057),
                        (x, w, y + 0.057),
                        (x, -w, y + 0.057),
                    ]
                    for (x, y), w in zip(line, (0.021, 0.057, 0.108, 0.158, 0.089))
                ],
                metal,
            )
            q.cable([(x, 0.0, y - 0.075) for x, y in line], 0.037, light, 6)
            q.beam((reach, 0.0, z - 0.38), (reach, 0.0, 7.542 - h), 0.033, trim, n=6)
            q.drum(reach, 0.0, z - 0.39, 0.103, 0.103, 0.216, trim, 10)
    m.drum(0.0, 0.0, 6.606, 0.38, 0.38, 1.748, DARK, 20, True)
    m.lathe(
        [
            (4.994, 0.351),
            (5.075, 0.685),
            (5.276, 0.891),
            (5.482, 0.926),
            (5.638, 0.635),
            (5.846, 0.35),
        ],
        light,
        36,
    )
    for r, z in ((0.706, 5.091), (0.924, 5.348), (0.862, 5.515), (0.52, 5.774)):
        m.ring(0.0, 0.0, z, r + 0.061, r + 0.061, 0.135, 0.073, trim, 34)


def vanes(m, s, metal, trim, light):
    """A suspended cluster of chamfered signal drums and directional fins."""
    for j in range(4):
        q = m.moved(yaw=j * 90.0)
        for k in range(3):
            h = 4.829 + 0.39 * k
            r = q.moved(-1.0 + k * 0.731, 1.657 + k * 0.224, h)
            r.box(
                0.0,
                0.0,
                (7.51 - h) * 0.5,
                0.342,
                0.551,
                7.52 - h,
                metal,
                True,
                cut=0.149,
                segments=3,
            )
            r.box(0.0, 0.25, 0.875, 0.1, 0.124, 1.569, light, cut=0.033)
            r.box(0.0, 0.062, 0.064, 0.468, 0.774, 0.246, trim, cut=0.182, segments=3)
            for n in (-1, 1):
                r.box(0.157 * n, 0.016, 0.841, 0.094, 0.281, 1.062, SPAR, cut=0.034)
        q.beam((0.0, 0.0, 6.141), (0.0, 2.46, 6.804), 0.121, trim, 0.154)
    for i in range(4):
        r = 1.24 - i * 0.161
        m.drum(0.0, 0.0, 6.419 - 0.462 * i, r, r, 0.363, metal, 8)
        m.drum(0.0, 0.0, 6.239 - 0.462 * i, r - 0.071, r - 0.071, 0.112, light, 8)


def build(m, section, name):
    metal, trim, light, tint = SCHEMES[name]
    q = m.moved(section.ox)
    for r, z, w, h, mat in (
        (3.142, 7.538, 0.411, 0.27, metal),
        (2.993, 7.389, 0.064, 0.076, trim),
        (2.793, 7.398, 0.103, 0.067, light),
        (2.56, 7.511, 0.075, 0.189, SPAR),
    ):
        q.ring(0.0, 0.0, z, r, r, w, h, mat, 48)
    r = q.moved(yaw=13.0)
    if section.name in ("confluence", "observatory", "aerostat"):
        orbit(r, section, metal, trim, light)
    elif section.name in ("solarium", "consulate", "laguna"):
        fan(r, section, metal, trim, light)
    else:
        vanes(r, section, metal, trim, light)
    q.fixture(
        "bay", (0.0, 0.0, 4.266), (0.0, 0.0, -1.0), (2.247, 2.247), 4370.0, 8.67, tint
    )
    for yaw, x, y in (
        (0.0, 0.0, p.RING),
        (180.0, 0.0, p.RING),
        (90.0, 0.0, p.BAR),
        (270.0, 0.0, p.BAR),
    ):
        bridge = q.moved(yaw=yaw).moved(0.0, y, p.DECK - 0.46)
        bridge.box(0.0, 0.0, 0.0, 3.125, 0.625, 0.136, metal, cut=0.302, segments=4)
        bridge.box(0.0, 0.0, -0.071, 2.96, 0.536, 0.057, light, cut=0.259, segments=3)
        for i in range(-5, 6):
            bridge.box(0.246 * i, 0.0, -0.114, 0.044, 0.589, 0.061, trim)
        bridge.fixture(
            "plenum",
            (0.0, 0.0, -0.172),
            (0.0, 0.0, -1.0),
            (2.967, 0.583),
            3340.0,
            6.727,
            tint,
        )
