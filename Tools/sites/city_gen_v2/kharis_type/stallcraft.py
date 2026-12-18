"""The Medina's three market trades, in the coordinates of their real hosts.

The ceramic fruit on the scales is visible above other wares from the
alley. A bent salvage rotor marks the more utilitarian repair stalls.
Water stands keep the old canvas, service shutter, stove and lanterns.
"""

from __future__ import annotations
import numpy as np

from ..kharis_windworks.clay import Kiln, path
from .foundry import front, title
from . import seals


def dates():
    """The same 19 kh01_scales overlays, same counter and suspension rail."""
    p = Kiln()
    g = front(p.place(yaw=180.0), 0.0, -0.899, 2.153)
    g.rod((-0.585, 0.102, -0.022), (0.585, 0.102, -0.022), 0.011, "bronze", 8)
    title(
        g,
        "DATES",
        0.786,
        0.169,
        0.036,
        leading=1.09,
        face="slip",
        back=(0.102, -0.022),
        from_top=True,
        stud=True,
        tracking=0.193,
        camber=0.009,
    )
    for s in (-1.0, 1.0):
        # The posts tie into the real 76 mm ash pole on fs_market_stall.
        # The right drying rack is further inboard of the hanging fruit.
        x = s * 0.501
        g.tube(
            path((x, 0.201, -0.121), (x, 0.171, -0.012), (x, 0.114, -0.022), (x, -0.031, -0.025), n=9),
            0.009,
            "bronze",
            6,
        )
        seals.rivet(g, x, 0.101, -0.018, 0.022)
        f = g.place((x, 0.049, 0.0), yaw=-8.0 * s)
        f.rod((0.0, 0.059, -0.015), (0.0, -0.118, -0.015), 0.007, "brass", 6)
        for t in (-1.0, 1.0):
            seals.drop(f, 0.037 * t, 0.013, 0.0, 0.071, "lagoon", -69.0 * t)
        for j in range(6):
            u, v = divmod(j, 3)
            k = (v - 1) * (0.025 - u * 0.007)
            d = -0.057 - 0.044 * u - abs(k) * 0.395
            f.rod((0.0, -0.052 - 0.019 * u, -0.014), (k, d, 0.003), 0.0048, "bronze", 5)
            q = f.place((k, d, 0.009), yaw=24.0 * (v - 1), roll=-91.0)
            q.pot(
                (0.0, 0.0, 0.0),
                [(-0.039, 0.009), (-0.017, 0.02), (0.012, 0.021), (0.03, 0.009)],
                "clay" if (j + u) % 3 else "brass",
                7,
            )
    return p


def salvage():
    """A balancing rotor hung by two worn shroud lines from the stall tube."""
    p = Kiln()
    g = front(p.place(yaw=180.0), 0.0, -1.09, 2.476)
    for s in (-1.0, 1.0):
        u = s * 0.754
        g.rod((u, 0.155, -0.067), (u, -0.059, 0.0), 0.011, "iron", 6)
        g.disc((u, 0.007, -0.026), 0.04, 0.051, "brass", 8)
        g.tube(
            path(
                (u, 0.007, -0.026),
                (s * 0.661, -0.117, -0.019),
                (s * 0.215, -0.097, 0.0),
                (0.0, -0.005, 0.0),
                n=13,
            ),
            0.017,
            "bronze",
            7,
        )
        g.tube(
            path((u, 0.019, -0.025), (s * 0.452, 0.094, 0.001), (s * 0.247, 0.038, 0.0), (0.0, 0.0, 0.0), n=11),
            0.011,
            "brass",
            6,
        )
        for j in range(4):
            x = s * (0.338 + j * 0.071)
            a = 0.017 + j * 0.005
            g.rod((x, 0.05, 0.0), (x, -0.073, -0.012), 0.0065, "bronze", 6)
            g.disc((x, -0.014, -0.009), a, 0.022, "lagoon" if j % 2 == 0 else "clay", 6)
        q = g.place((u, -0.047, 0.0))
        seals.drop(q, 0.0, -0.009, 0.0, 0.071, "blue", 6.0 * s)
        seals.rivet(q, 0.0, -0.005, 0.012, 0.011)
    # Seal the two skins of the little turbine onto a common bearing.
    g.disc((0.0, 0.0, 0.0), 0.086, 0.084, "iron", 16, b=0.011)
    for s in (-1.0, 1.0):
        q = g.place((0.0, 0.0, s * 0.041), pitch=90.0 - s * 90.0)
        q.disc((0.0, 0.0, 0.0), 0.06, 0.019, "lagoon", 12)
        seals.rivet(q, 0.0, 0.0, 0.011, 0.021)
    seals.loop(g, 0.0, 0.0, 0.0, 0.176, 0.016, "bronze", n=24, sides=7)
    for j in range(7):
        q = g.place(yaw=360.0 * j / 7.0 + 7.0)
        q.polygon(
            ((0.032, 0.058), (0.075, 0.041), (0.049, 0.168), (0.001, 0.176), (-0.043, 0.179)),
            -0.019,
            0.014,
            "brass" if j % 3 else "lagoon",
            chamfer=0.072,
        )
        # Narrow copper teeth remain clear of the cloth and centre strut.
        if j not in (0, 6):
            q.brace((0.0, 0.174, 0.0), (0.0, 0.209, 0.0), 0.044, 0.051, "bronze")
    return p


def kiosk():
    """Three brackets let air through over the counter and range."""
    p = Kiln()
    g = front(p, 0.0, -1.066, 2.313).place(axes=np.diag((1.0, 0.63, 0.82)))
    for j, x in enumerate((-1.84, -0.62, 0.62, 1.84)):
        # The original four copper eyes at the ends of the awning stays.
        a = (x, 0.059, -0.056)
        b = (x, -0.037, 0.0)
        g.rod(a, b, 0.016, "bronze", 8)
        g.disc((x, -0.006, 0.0), 0.053, 0.038, "brass", 12, b=0.004)
        seals.rivet(g, x, -0.006, 0.022, 0.036, "blue")
        seals.rivet(g, x, -0.006, 0.037, 0.017)
        g.rod((x, -0.022, 0.0), (x, -0.167, 0.0), 0.012, "bronze", 7)
        seals.drop(g, x, -0.116, 0.0, 0.106, "clay" if j in (0, 3) else "lagoon", bead="bronze")
        seals.rivet(g, x, -0.138, 0.018, 0.021, "slip")
    for j, x in enumerate((-1.23, 0.0, 1.23)):
        q = g.place((x, 0.0, 0.0))
        q.tube(
            path((-0.616, -0.02, 0.0), (-0.51, -0.251, 0.0), (0.492, -0.251, 0.0), (0.616, -0.02, 0.0), n=23),
            0.016,
            "bronze",
            7,
        )
        for s in (-1.0, 1.0):
            r = s * 0.609
            q.tube(
                path(
                    (r, 0.01, 0.0), (s * 0.417, -0.101, 0.0), (s * 0.162, -0.021, 0.0), (0.0, -0.032, 0.0), n=11
                ),
                0.009,
                "brass",
                6,
            )
            for k in range(2):
                a = s * (0.284 + 0.131 * k)
                q.rod((a, -0.049, 0.0), (a, -0.201 + k * 0.062, 0.0), 0.006, "bronze", 5)
                q.disc((a, -0.1 + 0.015 * k, 0.0), 0.027, 0.014, "slip" if k else "lagoon", 8)
        v = seals.scaled(q, 0.0, -0.076, 0.004, 0.146)
        (seals.cup, seals.oven, seals.water)[j](v)
    return p
