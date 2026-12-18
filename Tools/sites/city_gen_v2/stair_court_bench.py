"""Furniture assembled at the working scale of the accessible rooms."""

from __future__ import annotations
from .courtcity.fabric import deck, pair, panel


def table(p, w, h, d, skin, *, open_frame=False, drawers=0):
    """A heavy top, with enough toe room and a shallow display lip.

    The origin is on the floor, under the middle of the table. The returned
    frame is at the supporting face of its top, not a floating stock anchor.
    """
    bath = p.mesh.lot.bath
    trim = p.brass if bath else p.steel
    legs = p.timber if bath else p.armour
    p.box(0.0, 0.0, h * 0.5, w, d, h, -1, True)
    d0 = d * 0.5
    face = -d0 + 0.047
    deck(p, 0.0, 0.0, h - 0.079, w, d, 0.079, skin, 0.066, 0.018)
    p.box(0.0, 0.0, h - 0.084, w - 0.061, d - 0.052, 0.039, trim)
    p.box(0.0, d0 - 0.043, h - 0.041, w - 0.096, 0.061, 0.154, legs)
    if open_frame:
        for a in pair(p, x=0.5 * w - 0.116):
            for s in (-1.0, 1.0):
                q = a.moved(y=(d0 - 0.084) * s)
                q.box(0.0, 0.0, 0.5 * h, 0.112, 0.086, h - 0.031, legs, cut=0.021)
                q.box(0.0, 0.0, 0.039, 0.146, 0.119, 0.108, trim, cut=0.026)
                q.box(0.0, 0.0, h - 0.171, 0.138, 0.122, 0.13, trim)
            a.box(0.0, 0.0, 0.251, 0.106, d - 0.134, 0.089, legs)
        p.box(0.0, 0.153, 0.246, w - 0.138, 0.078, 0.069, legs)
        p.box(0.0, face, h - 0.149, w - 0.217, 0.068, 0.134, skin)
        p.box(0.0, face - 0.021, h - 0.149, w - 0.429, 0.066, 0.042, trim)
    else:
        p.box(0.0, 0.0, 0.089, w - 0.197, d - 0.127, 0.199, legs, cut=0.051)
        p.box(0.0, 0.0, 0.5 * h, w - 0.102, d - 0.104, h - 0.211, p.graphite)
        count = max(drawers, 2 if w > 1.42 else 1)
        pitch = (w - 0.148) / count
        for j in range(count):
            k = p.moved((j + 0.5 - 0.5 * count) * pitch, face)
            nf = 3 if j % 2 == 0 and drawers > 0 else 1
            height = (h - 0.288) / nf
            for i in range(nf):
                t = k.moved(z=0.164 + height * (i + 0.5))
                panel(t, 0.0, 0.0, 0.0, pitch - 0.014, height - 0.016, 0.083, skin if nf > 1 else legs, 0.036)
                t.box(0.0, -0.051, 0.173 * height, 0.367 * pitch, 0.059, 0.029, trim)
                if nf > 1:
                    t.box(-0.328 * pitch, -0.046, 0.136 * height, 0.048, 0.044, 0.051, p.hull)
                elif w > 1.46:
                    t.box(0.0, -0.043, -0.11, 0.684 * pitch, 0.024, 0.087, p.graphite)
                    t.box(0.0, -0.049, -0.114, 0.527 * pitch, 0.031, 0.036, trim)
        p.box(0.0, face - 0.008, 0.152, w - 0.153, 0.072, 0.053, trim)
    return p.moved(z=h)


def counter(p, x0, x1, h=1.013, mat=None, drawers=0, open_frame=False):
    mat = mat if mat is not None else p.timber if p.mesh.lot.bath else p.weathered
    return table(
        p.moved(x=(x0 + x1) * 0.5, y=3.938), x1 - x0, h, 0.593, mat, drawers=drawers, open_frame=open_frame
    )


def far(p, h, shade, drawers=0, open_frame=False):
    """A deeper terminal bench. Its front turns through 90 degrees."""
    return table(
        p.moved(x=7.952, y=3.168, yaw=-90.0), 1.641, h, 1.213, shade, drawers=drawers, open_frame=open_frame
    )


def board(p, x, w, z=1.721, h=1.409, mat=None, lit=None):
    """A work panel let into a framed opening, with a shadow above the lamp."""
    q = p.moved(x=x, y=4.209, z=z)
    trim = p.brass if p.mesh.lot.bath else p.steel
    tone = p.timber if p.mesh.lot.bath else p.graphite
    slot = mat if mat is not None else p.blue if p.mesh.lot.bath else p.armour
    panel(q, 0.0, 0.0, 0.0, w, h, 0.121, tone, 0.079)
    panel(q, 0.0, -0.067, 0.0, w - 0.101, h - 0.126, 0.052, slot, 0.051)
    for a in pair(q, x=0.5 * w - 0.043):
        a.box(0.0, -0.061, 0.0, 0.047, 0.062, h - 0.048, trim)
    if lit is not None:
        q.box(0.0, -0.083, 0.5 * h, w, 0.297, 0.129, tone, cut=0.033)
        q.box(0.0, -0.144, 0.5 * h - 0.06, w - 0.154, 0.137, 0.053, trim)
        q.box(0.0, -0.147, 0.5 * h - 0.09, w - 0.257, 0.118, 0.031, lit)
    return q.moved(y=-0.089)


def shelf(p, w, skin, d=0.32, lip=True):
    """Return the middle of the stock surface, 47 mm above the brackets."""
    p.box(0.0, -0.463 * d, 0.0, w, d, 0.094, skin, cut=0.029)
    metal = p.brass if p.mesh.lot.bath else p.steel
    if lip:
        p.box(0.0, -d * 0.951, 0.03, w - 0.076, 0.037, 0.103, metal)
    for q in pair(p, x=0.5 * w - 0.112):
        q.beam((0.0, -0.721 * d, 0.0), (0.0, 0.0, -0.246), 0.036, metal)
        q.box(0.0, 0.0, -0.146, 0.097, 0.06, 0.273, skin)
    return p.moved(y=-0.448 * d, z=0.046)


def daybed(p, w, h, shade):
    """A two-cushion bench with a timber cradle. The back faces the wall."""
    trim = p.timber if p.mesh.lot.bath else p.weathered
    q = p.moved(z=h)
    p.box(0.0, 0.0, h * 0.5, w - 0.039, 0.517, h, -1, True)
    for a in pair(p, x=0.5 * w - 0.091):
        a.box(0.0, 0.0, 0.151, 0.083, 0.502, 0.329, trim, cut=0.019)
        a.box(0.0, 0.0, 0.047, 0.127, 0.528, 0.113, p.brass, cut=0.04)
        a.box(0.0, 0.204, h + 0.048, 0.069, 0.135, h + 0.481, trim)
    deck(q, 0.0, 0.0, -0.221, w, 0.563, 0.108, trim, 0.079)
    for a in pair(q, x=0.244 * w):
        deck(a, 0.0, -0.046, -0.119, 0.475 * w, 0.489, 0.121, shade, 0.07, 0.033, 2)
        panel(a, 0.0, 0.186, 0.169, 0.462 * w, 0.506, 0.161, shade, 0.091, n=2)
        panel(a, 0.0, 0.099, 0.194, 0.329 * w, 0.277, 0.127, p.blue if a.flip else p.hull, 0.073, n=2)
    q.box(0.0, 0.204, 0.363, w, 0.073, 0.056, p.brass)
