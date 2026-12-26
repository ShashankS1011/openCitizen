"""Duct flashings and backed merchandise bays recessed behind the public portals."""

from math import cos, pi

import numpy as np

from ...nightlane.metal import cubic
from ...quarters.wards import unit
from ..lower_city import cabinets
from ..lower_city.merchants import TEA, GAUGE, GROW, STORE, REPAIR, KITCHEN, ISSUE, FOLIO
from ..rainwalk import clearance
from .metal import rib, adjuster

# Two cabinets behind the window, a second exhibition in the open room.
# The sign and the two original openings stay in place. No staffed service
# or personal interaction is advertised by an unattended display.
LEFT = ((GAUGE, FOLIO, ISSUE, REPAIR), (REPAIR, GAUGE, FOLIO, ISSUE))
RIGHT = ((TEA, GROW, KITCHEN, STORE), (STORE, FOLIO, GROW, TEA), (FOLIO, TEA, GROW, KITCHEN))
CENTRES = (-2.761, -1.271, 0.667, 2.166)
STOCK = {cabinets.PREFIX + k for row in LEFT + RIGHT for k in row}
BASE = 0.281
RECESS = 0.062


def inventory(assets, records):
    """Reuse the signed display cabinets already staged for lower streets."""
    if not STOCK <= {r["id"] for r in records}:
        return False
    for key in sorted(STOCK):
        files = clearance.parts(assets, key)
        if len(files) != 2:
            return False
        for source in files:
            box = assets.bounds(source)
            if (
                abs(box[0, 2]) > 0.0002
                or np.any(box[0] < [-0.719, -0.586, -0.0002])
                or np.any(box[1] > [0.719, 0.0192, 2.597])
            ):
                return False
    return True


def contents(q):
    if q.socket.profile != "retail":
        return
    options = LEFT if q.socket.wing < 0 else RIGHT
    selection = options[int(unit(q.index, "merchandise") * len(options))]
    for x, key in zip(CENTRES, selection, strict=True):
        pose = (*q.axis.xy(x, -RECESS), q.pose[2] + BASE, q.pose[3])
        yield [cabinets.PREFIX + key, [round(float(v), 6) for v in pose]]


def shop(p, style):
    """Continuous bearer under the stock toes, upper brackets into the shell."""
    warm = style == "market"
    coat, fillet, lamp = (p.wood, p.bronze, p.warm) if warm else (p.cobalt, p.steel, p.arc)
    # Rear plate and toe rail stay on the inside of the leased return.
    p.box(0.0, 1.93, 0.014, 7.105, 3.777, 0.043, p.darkport, True, cut=0.117)
    p.box(0.0, 0.134, 0.289, 7.095, 0.184, 0.581, p.graphite, True, cut=0.06, segments=2)
    p.box(0.0, 0.2275, 0.325, 7.17, 0.107, 0.681, coat, True, cut=0.038, segments=2)
    p.box(0.0, 0.231, 0.665, 6.98, 0.038, 0.035, fillet, cut=0.017)
    for x in (-3.549, -0.321, 2.984, 3.484):
        # Split jambs leave both sides of the hinged stock panels clear.
        p.box(x, 1.676, 0.121, 0.09, 2.83, 0.248, fillet, True, cut=0.027)
        p.box(x, 1.674, 0.228, 0.074, 2.546, 0.098, coat, cut=0.029)
        p.box(x, 1.633, 0.278, 0.027, 2.127, 0.023, lamp, cut=0.012)
    for i in range(4):
        p.box(
            3.072 + i * 0.098,
            1.616,
            0.066,
            0.066,
            2.778,
            0.092,
            fillet if i == 0 else coat,
            cut=0.017,
        )
    p.box(0.0, 2.986, 0.236, 7.136, 0.174, 0.49, p.graphite, True, cut=0.062)
    p.box(0.0, 2.976, 0.54, 7.094, 0.102, 0.203, fillet, True, cut=0.045)
    p.box(0.0, 3.012, 0.632, 6.774, 0.057, 0.087, coat, cut=0.021)
    for x in (-2.061, 1.416):
        p.box(x, 2.926, 0.661, 2.975, 0.034, 0.047, lamp, cut=0.014)
    # Rolling head rails and a pair of dimmer stops. Keep the display
    # weight directly over the shelf, with the terminals tied to the back.
    for n in range(18):
        x = (n - 8.5) * 0.378
        rise = 0.104 + 0.071 * cos(pi * n / 5.0)
        curve = cubic(
            (x - 0.103, 3.807, 0.062),
            (x + 0.094, 3.732, 0.076),
            (x + rise, 3.256, 0.381),
            (x + 0.102, 3.014, 0.312),
            5,
        )
        rib(p, curve, 0.172, 0.105, coat if n % 4 else fillet)
    p.box(0.0, 3.777, 0.055, 6.944, 0.119, 0.121, fillet, True, cut=0.029)
    p.solid(0.0, 3.396, 0.162, 6.936, 0.702, 0.341, cut=0.065)


def cornice(p, style):
    """An open throat under one rain flashing. Keep the central extractor free."""
    bronze = style == "awning"
    coat, fillet, lamp = (p.bronze, p.wood, p.warm) if bronze else (p.slate, p.cobalt, p.arc)
    p.box(0.0, 0.55, 0.065, 5.814, 0.145, 0.147, p.graphite, True, cut=0.031)
    p.box(0.0, 0.61, 0.146, 5.856, 0.133, 0.302, coat, True, cut=0.034)
    p.box(0.0, 0.601, 0.298, 5.457, 0.051, 0.038, fillet, cut=0.023, segments=2)
    p.box(0.0, 0.533, 0.226, 0.93, 0.027, 0.089, lamp, cut=0.012)
    for sign in (-1.0, 1.0):
        f = p.moved(side=sign)
        f.box(1.734, 0.31, 0.038, 2.348, 0.561, 0.091, p.darkport, True, cut=0.106, segments=2)
        f.box(1.734, 0.111, 0.106, 2.288, 0.083, 0.221, fillet, True, cut=0.031)
        for j in range(13):
            x = 0.792 + 0.158 * j
            curl = 0.082 * cos(pi * j / 6.0)
            a = [(x, 0.138, 0.082), (x + curl, 0.343, 0.186), (x - 0.028, 0.535, 0.121)]
            rib(f, a, 0.089, 0.097, coat if j % 3 or bronze else p.slate)
        for x in (0.636, 2.776):
            f.box(x, 0.303, 0.144, 0.114, 0.41, 0.169, p.graphite, cut=0.04)
            adjuster(f, x, 0.207, 0.231, 0.031, coat, p.darkport)
            adjuster(f, x, 0.422, 0.231, 0.031, coat, p.darkport)
        f.solid(1.736, 0.305, 0.13, 2.269, 0.376, 0.212, cut=0.048)
