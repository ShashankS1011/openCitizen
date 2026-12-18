"""Open mechanical tariff scales on the old menu stands.

The plaza, lane and interior stands use the same measure for water, hot
food and mint. The counter tokens have independent casts on their backs.
The tally lamps, armoured leads and worklight stay on their old centres.
"""

from __future__ import annotations

from ..kharis_windworks.clay import Kiln, path
from .foundry import front, letter
from . import seals


def _adjuster(p, x, c):
    # A horizontal spindle and visible small bearings at both faces.
    p.rod((x, -0.102, 1.578), (x, 0.102, 1.578), 0.018, "iron", 8)
    p.disc((x, 0.0, 1.418), 0.04, 0.096, "brass", 8)
    p.rod((x, 0.0, 1.375), (x, 0.0, 1.595), 0.01, "bronze", 7)
    p.disc((x, 0.0, 1.44), 0.043, 0.018, c, 9)
    p.rod((x, 0.0, 0.584), (x, 0.0, 1.141), 0.013, "bronze", 7)
    p.disc((x, 0.0, 0.641), 0.028, 0.092, "brass", 9)


def _token(g, amount, c):
    """The price is a punched wheel below the trade. Read from either side."""
    g.disc((0.0, 0.0, 0.0), 0.127, 0.077, "bronze", 18, b=0.006)
    for a in (0.0, 180.0):
        q = g.place(pitch=a)
        q.disc((0.0, 0.0, 0.035), 0.106, 0.02, c, 17, b=0.004)
        letter(q.place((0.0, 0.0, 0.042)), amount, 0.137, 0.146, 0.018, face="slip", wall="iron")
    for s in (-1.0, 1.0):
        g.disc((s * 0.125, 0.0, 0.0), 0.018, 0.042, "brass", 8)


def _fire(q, tint):
    # A warm fold in the clay lining and copper stove rim.
    seals.curve(q, ((-0.881, -0.506), (-0.765, 0.82), (0.684, 0.82), (0.881, -0.506)), 0.0, 0.123, "bronze", 10)
    q.rod((-0.885, -0.514, 0.0), (0.885, -0.514, 0.0), 0.111, "brass", 7)
    seals.drop(q, 0.0, 0.012, 0.0, 0.59, tint, -14.0, both=True)
    q.disc((0.0, -0.197, 0.0), 0.198, 0.239, "linen", 8)


def _arch(q, tint):
    q.rod((0.0, -0.643, 0.0), (0.0, 0.877, 0.0), 0.067, "bronze", 6)
    seals.curve(q, ((-0.773, -0.136), (-0.454, -0.827), (0.413, -0.827), (0.773, -0.136)), 0.0, 0.077, "brass", 9)
    for a in (0.0, 180.0):
        u = q.place(pitch=a)
        seals.drop(u, 0.0, 0.132, 0.09, 0.69, tint)


def _leaf(q, tint):
    q.rod((0.0, -0.78, 0.0), (0.0, 0.873, 0.0), 0.057, "bronze", 6)
    for s in (-1.0, 1.0):
        for j in range(2):
            u = q.place(
                (s * (0.302 - 0.091 * j), -0.347 + 0.42 * j + s * 0.09, 0.012 * (-1) ** j),
                yaw=-s * (54.0 - 13.0 * j),
            )
            seals.drop(u, 0.0, 0.0, 0.0, 0.441, "lagoon" if j else "brass", both=True)
            for side in (-1.0, 1.0):
                u.rod((0.0, -0.326, 0.061 * side), (0.0, 0.166, 0.064 * side), 0.022, "bronze", 5)
    seals.drop(q, 0.0, 0.513, 0.0, 0.278, "lagoon", both=True)


def _crest(p):
    """The old screen screws take the weather hood, the two arms and lead."""
    q = front(p, 0.0, 0.0, 1.797)
    for s in (-1.0, 1.0):
        x = 0.59 * s
        for t in (-1.0, 1.0):
            z = 0.105 * t
            q.rod((x, -0.165, z), (x, 0.171, z), 0.014, "bronze", 8)
            for h in (-0.137, 0.143):
                q.rod((x, h, z), (0.685 * s, h, 0.0), 0.012, "brass", 7)
                q.rod((x, h, z), (0.585 * s, h, 0.0), 0.012, "brass", 7)
        # Keep the old plenum lamps free of metalwork.
        q.rod((x, -0.137, 0.0), (x, 0.143, 0.0), 0.011, "iron", 6)
        q.rod((x, 0.129, 0.0), (0.0, 0.0, 0.0), 0.011, "bronze", 7)
        q.tube(
            path(
                (x, -0.127, 0.0),
                (0.358 * s, 0.013, 0.0),
                (0.231 * s, -0.165, 0.0),
                (0.093 * s, -0.056, 0.0),
                n=10,
            ),
            0.013,
            "brass",
            6,
        )
        for j in range(3):
            dx = s * (0.224 + j * 0.103)
            q.rod((dx, 0.026 + 0.029 * j, 0.0), (dx, -0.088, 0.0), 0.006, "bronze", 6)
            q.disc((dx, 0.004 * j, 0.0), 0.027, 0.033, "lagoon" if j == 1 else "clay", 7)
    q.rod((-0.672, 0.13, 0.0), (-0.572, 0.13, 0.0), 0.017, "iron", 6)
    q.rod((-0.64, 0.13, -0.023), (-0.64, 0.13, 0.127), 0.016, "iron", 7)
    q.disc((0.0, 0.0, 0.0), 0.105, 0.066, "clay", 13)
    seals.loop(q, 0.0, 0.0, 0.0, 0.151, 0.012, "brass", n=17)
    for j in range(8):
        u = q.place(yaw=45.0 * j)
        u.rod((0.0, 0.092, 0.0), (0.0, 0.18, 0.0), 0.009, "bronze", 6)
    q.disc((0.0, 0.0, 0.0), 0.046, 0.086, "linen", 11)


def _stand(p):
    # A rigid sill under the exposed scale. The original pilot lamps sit
    # at +/-124 mm and their cable ends come in from the yokes.
    for x in (-0.714, 0.714):
        p.rod((x, -0.11, 0.585), (x, 0.11, 0.585), 0.025, "brass", 9)
        p.rod((x, -0.119, 1.578), (x, 0.119, 1.578), 0.019, "brass", 8)
    for s in (-1.0, 1.0):
        y = s * 0.097
        p.rod((-0.721, y, 0.585), (0.721, y, 0.585), 0.026, "iron", 10)
        p.rod((-0.715, y, 1.576), (0.715, y, 1.576), 0.024, "bronze", 8)
        for x in (-0.47, 0.47):
            p.rod((x, y, 0.583), (x * 0.785, y * 0.227, 0.399), 0.02, "bronze", 7)
        for x in (-0.4, 0.0, 0.4):
            p.rod((x, 0.0, 0.585), (x, y, 0.585), 0.018, "brass", 8)
    p.rod((0.0, 0.0, 0.207), (0.0, 0.0, 0.596), 0.039, "bronze", 10)
    p.disc((0.0, 0.0, 0.447), 0.066, 0.112, "iron", 10)
    for z in (0.491, 0.417):
        p.disc((0.0, 0.0, z), 0.072, 0.016, "brass", 11)


def rates():
    p = Kiln()
    _stand(p)
    _crest(p)
    for j, (symbol, c, n) in enumerate(((_arch, "lagoon", "2"), (_fire, "clay", "5"), (_leaf, "blue", "3"))):
        x = 0.407 * (j - 1)
        q = front(p, x, 0.0, 1.21)
        _adjuster(p, x, c)
        seals.loop(q, 0.0, 0.0, 0.0, 0.176, 0.012, "bronze", n=19)
        q.rod((0.0, -0.179, 0.0), (0.0, 0.191, 0.0), 0.007, "iron", 6)
        symbol(seals.scaled(q, 0.0, 0.0, 0.0, 0.163), c)
        _token(q.place((0.0, -0.375, 0.0)), n, c)
    return p
