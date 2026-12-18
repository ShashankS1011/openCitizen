"""Food cart and street-side prices fitted to the real roof and eaves.

Local -Y is the serving face. The panel on the stock left-hand side stood
at 80 degrees, floating just off the case. A pair of bent hangers now carries
the individual menu castings from below the canopy. Leave the scanner,
service mouth, lamp cones, working lid and Windworks urns undisturbed.
"""

from __future__ import annotations


from ..kharis_windworks.clay import Kiln, path
from . import seals
from .foundry import front, title, letter

SERVICE = (
    ("tea", "KARRAN TEA", "lagoon", seals.tea, (("MINT", "3"), ("DATES", "5"))),
    ("oven", "SALT OVEN", "clay", seals.oven, (("BREAD", "6"), ("CAKES", "4"))),
    ("oasis", "OASIS CAFE", "blue", seals.cup, (("COFFEE", "4"), ("MILK", "2"))),
)


def mantle(p, key):
    _, words, hue, device, _ = SERVICE[key]
    q = front(p, 0.0, -0.791, 2.594)
    # Seat a bronze cradle into the actual 120 mm roof. Hand-forged toes
    # carry each end back to the deck through the upper lip of the hood.
    for s in (-1.0, 1.0):
        for x in (s * 1.016, s * 0.544):
            b = q.place((x, -0.154, -0.035))
            b.tile((0.0, 0.0, 0.0), (0.097, 0.05, 0.154), "bronze", 0.014, 0.005)
            b.tile((0.0, -0.025, 0.063), (0.088, 0.066, 0.043), "iron", 0.013, 0.005)
            seals.rivet(b, 0.0, -0.03, 0.087, 0.013)
        # A small, boxed shoulder at either end, curled in at the tip.
        b = q.place((1.001 * s, -0.076, -0.026), mirror=s < 0.0)
        seals.curve(
            b, ((-0.041, -0.069), (0.211, -0.021), (0.137, 0.123), (0.037, 0.093)), 0.0, 0.016, "bronze", 12, 8
        )
        if key == 1:
            seals.sun(seals.scaled(b, 0.076, 0.074, 0.01, 0.093), hue, rays=7)
        else:
            seals.drop(b, 0.083, 0.077, 0.009, 0.074, hue, -19.0 if key == 2 else -53.0)
        b.rod((0.041, 0.093, 0.0), (0.045, 0.091, 0.035), 0.009, "bronze", 6)
        b.rod((0.034, -0.017, 0.0), (0.066, 0.051, 0.0), 0.011, "iron", 7)
        seals.rivet(b, 0.045, 0.091, 0.034, 0.017)
    q.rod((-1.067, -0.141, -0.028), (1.067, -0.141, -0.028), 0.022, "iron")
    q.rod((-1.032, -0.133, -0.004), (1.032, -0.133, -0.004), 0.009, "brass", 7)
    q.rod((-0.97, -0.167, -0.021), (0.97, -0.167, -0.021), 0.011, hue, 7)
    # A punch between the words is mounted to the same rail.
    chars = title(
        q,
        words,
        1.982,
        0.183,
        0.051,
        tracking=0.174,
        leading=1.14,
        gap=1.263,
        back=(-0.14, -0.026),
        camber=(0.018, 0.0, 0.024)[key],
        crest=0.016,
        stud=True,
    )
    split = words.index(" ")
    a, b = chars[split - 1 : split + 1]
    from .foundry import size

    pivot = (a[1] + b[1] + 0.5 * (size(a[0]) * a[2] - size(b[0]) * b[2])) * 0.5
    q.rod((pivot, -0.134, -0.034), (pivot, -0.008, 0.008), 0.014, "iron", 7)
    r = seals.scaled(q, pivot, 0.007, 0.021, 0.121)
    device(r, "lagoon" if key == 2 else hue)
    for x in (-0.038, 0.038):
        q.rod((pivot + x, -0.144, -0.029), (pivot, -0.082, 0.017), 0.007, "bronze", 6)


def tariff(p, key):
    _, _, hue, device, lines = SERVICE[key]
    stand = p.place((1.44, -0.04, 1.66), yaw=80.0)
    q = front(stand)
    for s in (-1.0, 1.0):
        x = s * 0.303
        # Set 36 mm into the bronze roof. Fold out below the eaves and
        # cinch round the slings with two old copper collars.
        q.tube(
            path((x, 0.701, -0.173), (x, 0.565, -0.168), (x, 0.467, -0.027), (x, 0.374, -0.028)),
            0.015,
            "bronze",
            8,
        )
        q.rod((x, 0.382, -0.028), (x, -0.207, -0.028), 0.009, "iron", 7)
        q.tile((x, 0.68, -0.17), (0.098, 0.045, 0.105), "bronze", 0.02, 0.004)
        for y in (0.39, 0.362, 0.219, -0.018, -0.165):
            q.place((x, y, -0.028), roll=90.0).disc(
                (0.0, 0.0, 0.0), 0.018, 0.031, hue if y == 0.219 else "brass", 10
            )
        seals.rivet(q, x, -0.217, -0.022, 0.024)
        seals.drop(q, x, -0.256, -0.025, 0.033, hue)
        seals.curve(
            q,
            ((s * 0.309, 0.197), (s * 0.16, 0.168), (s * 0.141, 0.32), (0.0, 0.258)),
            -0.027,
            0.009,
            "brass",
            12,
        )
    # Distinct loose metal lines, one counterweight for each price.
    for (label, num), y in zip(lines, (0.074, -0.087)):
        block = q.place((0.0, y, 0.001))
        for h in (-0.078, 0.066):
            block.rod((-0.309, h, -0.028), (0.308, h, -0.028), 0.011 if h < 0 else 0.007, "bronze", 7)
        title(block.place((-0.081, 0.0, 0.0)), label, 0.378, 0.091, 0.026, tracking=0.174, back=(-0.078, -0.028))
        for r, h, c in ((0.074, -0.019, "bronze"), (0.066, -0.009, hue)):
            block.disc((0.214, 0.0, h), r, 0.019, c, 16)
        letter(block.place((0.214, 0.0, -0.002)), num, 0.102, 0.088, 0.021, "linen", "brass", "iron")
        for x in (-0.297, 0.299):
            seals.rivet(block, x, -0.074, -0.015, 0.013)
    q.rod((0.0, 0.128, -0.038), (0.0, 0.283, 0.005 if key == 0 else -0.024), 0.013, "iron", 6)
    device(seals.scaled(q, 0.0, 0.262, 0.0, 0.112), hue)
    seals.loop(q, 0.0, 0.266, -0.017, 0.117, 0.009, "bronze", 0.968, n=20)
    q.rod((0.0, 0.379, -0.017), (0.0, 0.428, -0.021), 0.009, hue, 6)
    seals.rivet(q, 0.0, 0.427, -0.022, 0.017)


def cart(i):
    p = Kiln()
    mantle(p, i)
    tariff(p, i)
    return p
