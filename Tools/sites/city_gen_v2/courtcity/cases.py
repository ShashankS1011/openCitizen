"""Display depth on the otherwise sealed workshop fronts.

Reachable rooms have their own doors. These cabinet windows have full
sills, stops and real stock behind a brass rail. They never use a portal
or claim a room on the public route network.
"""

from __future__ import annotations

from .catalog import SOFFIT
from .fabric import pair, panel, CLAY
from .workshop import bolts, tools
from ..shops import stock, future
from ..homes.forms import fern
from ..windward.panes import window


CLOSED = {
    "cove_08": "orchid",
    "loom_08": "outfitter",
    "delta_08": "nursery",
    "crest_08": "bakery",
    "forge_08": "model",
    "keel_10": "porcelain",
    "crest_10": "parlour",
    "loom_10": "weaving",
    "forge_16": "depot",
    "hall_08": "porcelain",
    "yard_08": "model",
}


def display(p, width, theme, seed):
    if theme == "model":
        future.orbiter(p, p.steel)
        for s in (-1, 1):
            p.elevation(x=0.145 * s, z=0.972).drum(0.0, 0.0, 0.0, 0.041, 0.041, 0.091, p.steel, 8)
        p.elevation(-0.781, 0.216, 0.648).drum(0.0, 0.0, 0.0, 0.182, 0.182, 0.197, p.steel, 12)
        p.box(-0.781, 0.245, 0.319, 0.117, 0.097, 0.722, p.steel)
        p.box(0.69, 0.13, 0.238, 0.348, 0.371, 0.479, p.armour, cut=0.046)
        p.box(0.69, -0.059, 0.413, 0.194, 0.084, 0.043, p.cyan)
    elif theme == "outfitter":
        future.pressure(p, p.sage)
        for s in (-1, 1):
            p.box(0.137 * s, -0.158, 0.743, 0.142, 0.025, 0.053, p.graphite)
        for q in pair(p, 0.794):
            q.box(0.0, 0.0, 0.641, 0.318, 0.427, 1.29, p.indigo, cut=0.082)
            q.box(0.0, -0.182, 0.757, 0.358, 0.126, 0.176, p.timber, cut=0.044)
            q.box(0.0, -0.073, 1.273, 0.383, 0.29, 0.092, p.steel)
    elif theme == "nursery":
        future.pod(p)
        for sign in (-1, 1):
            fern(p, 0.734 * sign, 0.011, 0.559 + 0.16 * sign, seed + sign, p.armour)
    elif theme == "orchid":
        for s in (-1, 1):
            k = s if seed % 2 else -s
            u = p.moved(x=0.586 * s, z=0.0)
            u.drum(0.0, 0.0, 0.186 + 0.111 * k, 0.349, 0.349, 0.389 + 0.221 * k, p.timber, 12)
            fern(u, 0.0, 0.0, 0.739 - 0.16 * k, seed + 13 * k, p.hull, 0.374 + 0.22 * k)
            u.box(0.0, -0.278, 0.151, 0.222, 0.108, 0.068, p.brass)
        p.box(0.0, 0.116, 0.169, 0.147, 0.246, 0.322, p.armour)
        p.elevation(0.0, 0.116, 0.313).ring(0.0, 0.611, 0.0, 0.638, 0.638, 0.031, 0.084, p.brass, 19)
    elif theme == "weaving":
        bolts(p.moved(-0.244, 0.0, 0.0), width, seed)
        q = p.moved(x=0.966)
        for i in range(5):
            q.box(
                0.0,
                0.0,
                i * 0.128 + 0.063,
                0.633 - 0.016 * i,
                0.427,
                0.136,
                (p.sage, p.indigo, p.linen)[i % 3],
                cut=0.079,
            )
    elif theme in ("porcelain", "parlour"):
        for i in range(3):
            h = (0.07, 0.391, 0.184)[i]
            q = p.moved(x=(i - 1) * width * 0.261)
            q.box(0.0, 0.0, 0.5 * h, width * 0.262, 0.569, h, p.timber)
            stock.vessel(
                q, 0.0, 0.0, h, 0.493 + 0.18 * ((seed + i) % 3), 0.191, p.hull if i != 1 else p.blue, seed + i
            )
    elif theme == "bakery":
        for i in range(3):
            z = i * 0.392 + 0.072
            p.box(0.0, 0.0, z, width * 0.79, 0.416, 0.052, p.timber)
            for j in range(4):
                x = (j - 1.5) * width * 0.172
                stock.loaf(p, x, 0.0, z + 0.023, j + i)
        for s in (-1, 1):
            p.box(0.365 * width * s, 0.127, 0.596, 0.067, 0.095, 1.212, p.steel)
    elif theme == "depot":
        tools(p.moved(y=0.221, z=1.043), width - 0.882)
        p.box(0.0, 0.262, 0.683, width - 0.937, 0.124, 1.393, p.timber)
        stock.lens(p, -width * 0.206, 0.061, 0.0, 21.0)
        for i in range(3):
            q = p.moved(x=0.24 * width, z=i * 0.234)
            q.box(0.0, 0.0, 0.114, 1.139, 0.637, 0.235, p.slate, cut=0.092)
            q.box(0.0, -0.303, 0.139, 0.228, 0.065, 0.091, p.orange)


def cabinet(p, b, span, recipe):
    w = span - 0.362
    edge = (
        p.blue
        if recipe in ("nursery", "outfitter", "weaving")
        else CLAY
        if recipe == "porcelain"
        else p.armour
    )
    # Reveal extends past both inner nibs of the back core.
    p.box(0.0, 0.468, 0.45, span - 0.301, 0.998, 0.844, edge, True)
    p.box(0.0, 0.221, 0.868, span - 0.212, 0.786, 0.171, p.armour, True, cut=0.085)
    p.box(0.0, 0.51, 0.897, w, 0.987, 0.191, p.timber)
    p.box(0.0, 0.464, 3.866, span - 0.333, 0.988, 2.147, p.hull, True)
    p.box(0.0, 0.03, 2.841, w + 0.166, 0.347, 0.226, p.graphite)
    p.box(0.0, 0.126, 2.733, w - 0.288, 0.107, 0.066, p.lit)
    p.box(0.0, -0.014, 0.384, w - 0.073, 0.193, 0.414, p.graphite)
    for j in range(3):
        p.box((j - 1) * (w - 0.137) / 3, -0.063, 0.423, (w - 0.137) / 3 - 0.064, 0.173, 0.367, edge)
    for a in pair(p, x=w * 0.5 - 0.147):
        a.box(0.0, 0.331, 1.879, 0.224, 1.017, 1.921, p.steel, True)
        a.box(0.017, -0.117, 1.834, 0.144, 0.204, 2.086, p.brass)
        a.box(0.0, -0.204, 1.741, 0.056, 0.053, 1.117, p.lit)
    p.box(0.0, -0.067, 1.132, w - 0.187, 0.072, 0.066, p.brass)
    p.box(0.0, 0.306, 0.934, w - 0.109, 0.954, 0.141, p.hull, cut=0.069)
    p.box(0.0, 0.092, 3.167, w + 0.086, 0.631, 0.241, edge, cut=0.098)
    if recipe in ("outfitter", "weaving", "bakery", "nursery", "model"):
        window(p, 0.0, 0.821, 1.933, w - 0.342, 1.959, 3 + b.ordinal % 9, 1)
        # The pane meets the rear uprights. It faces the viewer through the stock.
        p.box(0.0, 0.788, 1.248, w - 0.179, 0.137, 0.114, p.steel)
    else:
        panel(p, 0.0, 0.817, 1.841, w - 0.162, 1.961, 0.356, p.blue, 0.181)
        p.box(0.0, 0.659, 2.586, w - 0.224, 0.174, 0.103, p.lit)
    display(p.moved(0.0, 0.316, 1.0), w, recipe, b.ordinal)
    if recipe in ("model", "weaving", "nursery", "parlour"):
        left = recipe == "model" or recipe == "nursery"
        x = w * 0.237 * (-1 if left else 1)
        p.box(x, -0.164, 2.452, w * 0.404, 0.154, 0.763, edge, cut=0.055)
        for j in range(4):
            p.box(x, -0.241, 2.174 + j * 0.157, w * 0.362, 0.051, 0.042, p.steel)
    # Salons have matching structural heads. Fixed windows have their own
    # slimmer, external rail with independent angled guards.
    n = max(3, round(w / 0.53))
    for j in range(n):
        x = ((j + 0.5) / n - 0.5) * w
        p.box(x, -0.041, 3.756, 0.093, 0.327, 0.968, p.timber if b.design == "cove" else p.steel)
    p.box(0.0, -0.034, 4.153, w + 0.041, 0.361, 0.126, edge)
    p.box(0.0, -0.219, 3.395, w - 0.584, 0.083, 0.126, p.brass)


def sealed(p, b, recipe):
    d = b.retail_depth
    w = b.retail_width
    p.box(0.0, 0.5 * (d + 0.861), 2.467, w - 0.461, d - 0.861, SOFFIT - 0.007, p.graphite, True)
    if recipe == "depot":
        for s in (-1, 1):
            cabinet(p.moved(x=w * 0.25 * s), b, w * 0.5, "depot" if s > 0 else "model")
        p.box(0.0, 0.367, 2.449, 0.491, 1.198, 4.866, p.steel, True, cut=0.166)
    else:
        cabinet(p, b, w, recipe)
