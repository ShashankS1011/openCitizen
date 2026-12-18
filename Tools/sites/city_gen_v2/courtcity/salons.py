"""Two real rooms per front when space permits.

The two display wings use the furniture and craftwork of the surrounding
quarter. There is no invisible door, reflection card or parallax plane in
an aperture. All measurements here are from the centre of the opening.
"""

from __future__ import annotations

from .fabric import panel, dial, rack, pair
from ..shops import stock
from . import workshop, atelier
from ..homes.forms import fern


def jamb(p, b, theme):
    """Project the side light forward of the public door."""
    d = b.aperture * 0.5
    cabinet = b.retail_width * 0.5 - d - 0.22
    for q in pair(p):
        q.box(d + 0.082, 0.079, 1.595, 0.208, 0.278, 3.168, p.graphite, True, cut=0.042)
        q.box(d + 0.064, -0.074, 1.617, 0.086, 0.119, 3.18, p.brass, cut=0.023)
        q.box(d + 0.052, -0.136, 1.881, 0.028, 0.043, 1.786, p.lit)
        x = d + 0.167 + cabinet * 0.5
        if cabinet < 1.05:
            q.box(
                x,
                0.097,
                1.551,
                cabinet + 0.022,
                0.251,
                3.067,
                p.timber if b.design == "cove" else p.armour,
                True,
            )
            q.box(x, -0.049, 0.328, cabinet + 0.074, 0.233, 0.57, p.graphite)
            q.box(x, -0.085, 0.637, cabinet + 0.037, 0.177, 0.047, p.brass)
            q.box(x, -0.026, 1.908, cabinet * 0.624, 0.103, 1.877, p.hull, cut=0.019)
            for j in range(3):
                q.box(x, -0.089, 1.263 + 0.119 * j, cabinet * 0.471, 0.083, 0.049, p.armour)
            q.box(x, -0.089, 2.831, cabinet * 0.67, 0.105, 0.134, p.timber)
            q.box(x, -0.112, 2.759, cabinet * 0.481, 0.081, 0.059, p.lit)
        else:
            # Shop windows have a low solid sill and an open view through.
            q.box(x, 0.142, 0.444, cabinet + 0.032, 0.618, 0.832, p.armour, True)
            q.box(x, 0.113, 0.784, cabinet + 0.052, 0.706, 0.124, p.timber)
            q.box(x, -0.175, 0.714, cabinet - 0.097, 0.119, 0.021, p.brass)
            q.box(x, 0.116, 2.96, cabinet + 0.031, 0.319, 0.391, p.armour)
            q.box(x, -0.131, 2.742, cabinet + 0.026, 0.191, 0.091, p.brass)
            q.box(x, -0.055, 2.699, cabinet - 0.183, 0.115, 0.043, p.lit)
            q.box(x, 0.135, 2.038, cabinet - 0.086, 0.059, 0.034, p.steel)
            q.box(x + cabinet * 0.482, 0.073, 1.809, 0.107, 0.297, 2.43, p.graphite)
            n = max(1, round(cabinet / 1.736))
            for j in range(n):
                t = x - cabinet * 0.5 + (j + 0.704) * cabinet / n
                q.box(t, 0.147, 1.796, 0.037, 0.073, 1.946, p.brass)
            # Recessed tray and rail below the sight line.
            q.box(x, 0.138, 1.066, cabinet - 0.102, 0.063, 0.041, p.brass)
            q.box(x, 0.001, 0.896, cabinet - 0.161, 0.374, 0.123, p.graphite, cut=0.051)
            q.box(x, -0.172, 0.907, cabinet - 0.322, 0.047, 0.042, p.hull)
            if b.design == "cove":
                for i in range(min(3, max(1, int(cabinet * 0.91)))):
                    tx = x + (0.5 - (i + 0.5) / min(3, max(1, int(cabinet * 0.91)))) * (cabinet - 0.214)
                    fern(q, tx, -0.051, 0.626 - 0.072 * (i % 2), i + 2 * b.ordinal, p.timber, base=0.956)
            elif b.design == "forge":
                for i in range(3):
                    q.box(
                        x + (i - 1) * cabinet * 0.245,
                        -0.039,
                        1.056 + 0.031 * i,
                        cabinet * 0.223,
                        0.229,
                        0.21 + 0.062 * i,
                        p.orange if i == 1 else p.steel,
                        cut=0.041,
                    )
            else:
                for i in range(2):
                    stock.vessel(
                        q,
                        x + (-1) ** i * cabinet * 0.236,
                        -0.037,
                        0.957,
                        0.511 - 0.193 * i,
                        0.139 - 0.021 * i,
                        p.hull if i else p.blue,
                        i + b.ordinal,
                    )
    # Every head is a real wall, with a rain lip and a concealed light.
    p.box(0.0, 0.132, 3.998, b.retail_width - 0.313, 0.306, 1.878, p.hull, True)
    p.box(0.0, -0.044, 3.16, b.retail_width - 0.11, 0.272, 0.211, p.graphite)
    p.box(0.0, -0.189, 3.182, b.retail_width - 0.165, 0.091, 0.075, p.brass)
    p.box(0.0, -0.098, 3.057, b.aperture - 0.13, 0.094, 0.06, p.lit)
    x = min(1.147, 0.271 * b.retail_width)
    for q in pair(p):
        q.box(x, -0.023, 3.608, 0.146, 0.28, 1.87, p.timber)
        q.beam((b.aperture * 0.5, 0.042, 2.614), (d - 0.371, 0.027, 3.079), 0.121, p.armour, 0.148)
    if b.family in ("keel", "loom"):
        # The shop canopy covers this area.
        pass
    elif theme in ("gallery", "tea"):
        dial(p, 0.0, -0.103, 3.977, 0.558, p.lit, b.ordinal * 9)
        for q in pair(p):
            q.box(0.793, -0.087, 3.974, 0.503, 0.171, 0.051, p.brass)
    elif theme == "workshop":
        for q in pair(p):
            q.box(0.192, -0.057, 3.822, 0.229, 0.183, 1.129, p.orange)
            q.box(0.467, -0.052, 3.778, 0.137, 0.191, 0.797, p.steel)
            q.box(0.221, -0.144, 4.183, 0.097, 0.051, 0.133, p.cyan)
        p.box(0.0, -0.169, 3.616, 1.281, 0.092, 0.123, p.graphite)
        p.box(0.0, -0.221, 3.628, 0.849, 0.038, 0.051, p.white)
    else:
        q = p.elevation(y=-0.091, z=3.954)
        q.drum(0.0, 0.0, 0.0, 0.486, 0.486, 0.167, p.blue, 16)
        q.ring(0.0, 0.0, 0.083, 0.44, 0.44, 0.036, 0.094, p.brass, 16)
        q.drum(0.0, 0.091, 0.122, 0.138, 0.138, 0.094, p.lit, 10)
        q.box(0.0, -0.086, 0.108, 0.698, 0.049, 0.071, p.brass)
        q.box(0.0, -0.214, 0.108, 0.487, 0.039, 0.062, p.brass)
    # Fluted upper valance. Lights seat on a common bus, tied to the wall.
    wing = b.retail_width * 0.5 - x - 0.182
    if wing > 0.181:
        for q in pair(p):
            u = q.moved(x=b.retail_width * 0.5 - 0.5 * wing - 0.099)
            for j in range(max(1, round(wing / 0.42))):
                i = (j + 0.5) / max(1, round(wing / 0.42)) - 0.5
                u.box(
                    wing * i, -0.077, 3.87, 0.076, 0.148, 1.246, p.steel if b.design == "forge" else p.timber
                )
            u.box(0.0, -0.037, 4.444, wing, 0.223, 0.168, p.armour)


def exhibition(p, width, theme, seed):
    """Painted back, worktop and one hand-made objet d'art per atelier."""
    f = theme in ("workshop", "optician")
    slot = (
        p.blue if theme in ("gallery", "lounge", "tea") else p.sage if theme == "conservatory" else p.armour
    )
    skin = p.hull if not f else p.timber
    w = min(3.69, width - 0.282)
    p.box(0.0, -0.017, 2.291, width, 0.184, 4.412, p.stone if theme == "gallery" else skin)
    panel(p, 0.0, -0.128, 2.164, w - 0.077, 3.891, 0.089, slot, 0.281)
    panel(p, 0.0, -0.149, 2.078, w - 0.346, 3.397, 0.093, p.graphite, 0.237)
    p.box(0.0, -0.133, 3.809, w, 0.283, 0.147, p.hull)
    p.box(0.0, -0.195, 3.729, w - 0.386, 0.097, 0.046, p.lit)
    for s in (-1.0, 1.0):
        p.box(s * (w * 0.5 - 0.141), -0.155, 2.28, 0.107, 0.25, 3.647, p.brass)
    n = max(2, round(w / 0.994))
    for i in range(n):
        p.box(
            (i - 0.5 * (n - 1)) * w / n,
            -0.391,
            0.527,
            w / n - 0.025,
            0.815,
            0.864,
            p.steel if f else p.timber,
        )
    p.box(0.0, -0.453, 0.081, w - 0.079, 0.683, 0.123, p.graphite)
    p.box(0.0, -0.416, 0.999, w + 0.014, 0.994, 0.149, p.armour if f else p.hull)
    p.box(0.0, -0.895, 0.926, w - 0.188, 0.051, 0.069, p.brass)
    p.box(0.0, -0.478, 0.549, w, 0.849, 1.066, -1, True)
    for j in range(n):
        x = (j - 0.5 * (n - 1)) * w / n
        p.box(x, -0.797, 0.748, w / n - 0.113, 0.046, 0.19, p.timber if not f else p.armour)
        p.box(x, -0.822, 0.754, w / n * 0.457, 0.069, 0.041, p.brass)
    for j in (2.388, 2.498):
        p.box(0.0, -0.174, j, w - 0.482, 0.117, 0.043, p.brass)
    atelier.tabletop(p, w, theme, seed)
    # Shaded rear light. A smooth cove around the display, with its own feet.
    p.box(0.0, -0.194, 2.713, w - 0.299, 0.516, 0.1, p.armour)
    p.box(0.0, -0.373, 2.659, w - 0.573, 0.115, 0.046, p.lit)
    if theme == "workshop":
        workshop.tools(p.moved(y=-0.218, z=3.145), w - 0.552)
    elif theme in ("tea", "conservatory"):
        for j in range(min(4, int(w / 0.66))):
            x = (j - (min(4, int(w / 0.66)) - 1) * 0.5) * 0.531
            h = 0.324 + 0.102 * ((seed + j * 2) % 3)
            atelier.jar(p.moved(x, -0.326, 2.76), p.brass if j % 2 else p.hull, h)
    else:
        p.box(0.0, -0.184, 3.184, w - 0.502, 0.092, 0.381, p.timber)
        p.box(0.0, -0.248, 3.127, w - 0.77, 0.059, 0.051, p.brass)
    atelier.cabinets(p, width, w, theme, seed, slot)


def seating(p, width, side):
    """A back-rail couch, with space for the sliding foot support."""
    p.box(0.0, -0.296, 0.247, width, 0.831, 0.427, -1, True)
    p.box(0.0, -0.072, 0.621, width, 0.22, 1.199, p.timber, True, cut=0.051)
    p.box(0.0, -0.427, 0.24, width, 0.412, 0.374, p.graphite)
    n = max(1, round(width / 0.804))
    tile = width / n
    for i in range(n):
        q = p.moved(x=(i - 0.5 * (n - 1)) * tile)
        q.box(0.0, -0.376, 0.456, tile - 0.031, 0.62, 0.153, p.fabric, cut=0.049)
        q.box(0.0, -0.212, 0.786, tile - 0.039, 0.18, 0.46, p.fabric, cut=0.036)
    p.box(0.0, -0.084, 1.24, width + 0.037, 0.361, 0.106, p.brass, cut=0.026)
    for q in pair(p, x=width * 0.5 - 0.04):
        q.box(0.0, -0.416, 0.518, 0.087, 0.793, 0.451, p.timber)
    p.box(0.19 * width * side, -0.099, 2.176, 0.087, 0.271, 1.767, p.brass)
    atelier.lamp(p.moved(0.19 * width * side, -0.202, 1.293), 0.217, 2)


def bookcases(p, w, theme, depth, side):
    # Dusty side lights and two maintenance recesses visible from the street.
    h = 3.091
    count = max(1, round(w / 1.824))
    for j in range(count):
        q = p.moved(x=(j - 0.5 * (count - 1)) * w / count)
        span = w / count - 0.073
        q.box(0.0, -0.002, 1.981, span, 0.138, h, p.hull)
        q.box(0.0, -0.061, 1.841, span - 0.146, 0.102, h - 0.618, p.stone)
        q.box(0.0, -0.124, 3.042, span - 0.227, 0.111, 0.078, p.brass)
        q.box(0.0, -0.166, 3.009, span - 0.391, 0.09, 0.032, p.lit)
        if theme in ("optician", "workshop"):
            if j % 2:
                rack(q.moved(y=-0.122, z=2.36), span - 0.32, 0.777, 5)
            elif span > 1.13:
                workshop.tools(q.moved(y=-0.142, z=2.271), span - 0.284)
            else:
                rack(q.moved(y=-0.122, z=2.36), span - 0.32, 0.777, 4)
        else:
            if span > 1.116:
                panel(q, 0.0, -0.124, 2.29, span - 0.344, 1.067, 0.086, p.timber, 0.134)
                panel(q, 0.0, -0.166, 2.29, span - 0.496, 0.905, 0.072, p.blue, 0.077)
                workshop.sidepiece(q, span, theme, j + side)
    if depth <= 4.31:
        atelier.dado(p, w, theme, p.mesh.lot.ordinal + side, side)
        return
    if theme in ("lounge", "tea"):
        seating(p, w - 0.161, side)
    else:
        p.box(0.0, -0.268, 0.552, w, 0.62, 1.031, p.timber if side > 0 else p.armour, True)
        p.box(0.0, -0.369, 1.074, w + 0.011, 0.864, 0.117, p.hull, cut=0.054)
        if theme == "conservatory":
            fern(p, -w * 0.267, -0.468, 1.056, 17 + side, p.brass, 1.126)
            fern(p, w * 0.197, -0.424, 0.635, 1 + side, p.timber, 1.126)
        elif theme == "gallery":
            stock.vessel(p, -w * 0.173, -0.474, 1.128, 0.374, 0.141, p.hull, 1 + side)
            stock.vessel(p, w * 0.106, -0.448, 1.128, 0.601, 0.206, p.brass, 2 - side)
        else:
            p.box(-w * 0.193, -0.483, 1.423, 1.134, 0.44, 0.6, p.armour)
            p.box(-w * 0.193, -0.671, 1.264, 0.746, 0.157, 0.082, p.black)
            p.box(-w * 0.193 - 0.232, -0.754, 1.27, 0.189, 0.039, 0.051, p.lit)


def open_unit(p, b, side):
    width = b.retail_width - 0.473
    d = b.retail_depth
    theme = b.stations[0 if side < 0 else 1]
    jamb(p, b, theme)
    atelier.sill(p, d, width, theme)
    exhibition(p.moved(y=d), width, theme, b.ordinal)
    for s in (-1, 1):
        q = p.moved(x=(width * 0.5 - 0.027) * s, y=d * 0.5 - 0.207, yaw=-s * 90)
        bookcases(q, d - 1.689, theme, d, s)
    # Cornice light, ceiling ribs and an independent horizontal diffuser.
    n = max(1, round(width / 2.057))
    for j in range(n):
        x = (j + 0.5 - 0.5 * n) * width / n
        p.box(x, d * 0.5, 4.852, 0.119, d, 0.175, p.timber if b.design == "cove" else p.steel)
        p.box(x, d * 0.5, 4.769, 0.061, d * 0.64, 0.047, p.lit)
    p.box(0.0, d - 0.633, 3.952, width + 0.029, 1.27, 0.238, p.armour)
    p.box(0.0, d - 1.219, 3.844, width - 0.24, 0.209, 0.064, p.brass)
    p.box(0.0, d - 0.816, 4.398, width - 0.042, 0.157, 1.016, p.steel)
    p.box(0.0, d * 0.5, 4.197, width + 0.091, 0.121, 0.118, p.steel)
    atelier.light(p.moved(y=d * 0.5), width, theme, b.ordinal + side)
    if d > 6.0 and width > 7.0:
        # Low islands. Their closer edge stays at least 1.13 m outside the door.
        q = p.moved(x=side * (width * 0.5 - 1.865), y=d * 0.558, yaw=90.0 * side)
        q.box(0.0, 0.0, 0.515, 1.919, 0.689, 0.966, p.steel, True, cut=0.154)
        q.box(0.0, 0.0, 1.002, 2.176, 0.823, 0.114, p.timber, cut=0.149)
        if theme == "optician":
            stock.lens(q, 0.0, 0.0, 1.055, 23.0)
        elif theme == "tea":
            stock.vessel(q, 0.0, 0.0, 1.055, 0.4, 0.177, p.hull, 3)
        elif theme == "conservatory":
            fern(q, 0.0, 0.0, 0.741, 9, p.stone, 1.055)
        elif theme == "workshop":
            atelier.tuner(q.moved(z=1.055))
        else:
            stock.bookrow(q.moved(z=1.056), b.ordinal, 1.314, 0.266)
