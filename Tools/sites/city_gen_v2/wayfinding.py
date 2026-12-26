"""Opaque pier lettering and venue markers, baked into the street tiles."""
from __future__ import annotations

import math

if (__package__ or "").startswith("Tools."):
    from Tools.site_letters import face_letters
else:
    from pathlib import Path as _Path
    import sys as _sys
    _tools = str(_Path(__file__).resolve().parents[2])
    if _tools not in _sys.path:
        _sys.path.insert(0, _tools)
    from site_letters import face_letters


def lettering(mesh, loc, title, width, height, slot, *, style=None):
    """The horizontal and vertical axes form a right-handed basis facing out.

    A mesh with signage = "quiet" (every Port Meridian kit) gets a designed sign
    for anything taller than a small plate. Its small print is unchanged.
    """
    if title and getattr(mesh, "signage", None) == "quiet":
        if __package__:
            from .quiet_signs import replaces, draw
        else:
            from quiet_signs import replaces, draw
        style = style or getattr(mesh, "lettering_style", "civic")
        if replaces(title, width, height, style):
            return draw(mesh, loc, title, width, height, slot, style=style)
    if title:
        face_letters(mesh, loc, title, width, height, slot,
                     style or getattr(mesh, "lettering_style", "civic"))


def add_marker(mesh, slots, mark, origin):
    x, y, z = [a - b for a, b in zip(mark["base"], origin)]
    a = math.radians(mark["yaw_deg"])
    c, s = math.cos(a), math.sin(a)
    dark = slots["mn_drain_grate"]
    trim = slots["mer_gold_trim"]
    accent = slots["sub_emi_warm"] if mark["warm"] else slots["sub_emi_cyan"]
    pearl = slots["mn_sidewalk_curb"]

    def point(u, v, h):
        return x + u*c - v*s, y + u*s + v*c, z+h

    def box(left, right, radius, lo, hi, material, solid=False):
        top = [point(u, v, hi) for u, v in ((left, -radius), (right, -radius),
                                              (right, radius), (left, radius))]
        bottom = [(a, b, h-hi+lo) for a, b, h in top]
        mesh.face(top, material, collide=solid)
        mesh.face(bottom[::-1], material, collide=solid)
        for k in range(4):
            mesh.face((top[k-1], bottom[k-1], bottom[k], top[k]), material, collide=solid)

    box(-.74, .74, .19, -.30, .17, pearl, True)
    box(-.65, .65, .105, .17, .82, dark, True)
    box(-.70, .70, .14, .82, .90, trim)
    box(-.79, .79, .12, .90, 1.90, dark, True)
    box(-.83, .83, .16, 1.90, 1.98, trim)
    box(-.765, -.715, .135, .95, 1.85, accent)

    def word(text, center_u, center_h, w, h, slot):
        lettering(mesh, lambda u, dh: point(center_u+u, -.134, center_h+dh), text, w, h, slot)

    word(mark["label"], .005, 1.54, 1.35, .195, accent)
    word(mark["code"], -.22, 1.155, .80, .135, pearl)
    # Brushed brass chevron points from the marker to the door.
    sign = mark["pointer"]
    for h in (-1., 1.):
        verts = [point(.5+u*sign, -.138, 1.15+dz*h) for u, dz in
                 ((-.1, .08), (.06, -.015), (.12, .015), (-.04, .11))]
        mesh.face(verts if h*sign > 0 else verts[::-1], accent, collide=False)
