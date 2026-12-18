"""Opaque site lettering in metres. Standard library only, also usable in Blender.

Coordinates are (reader's right, up), centered on the requested sign box. The
source drawings, mesh table and this layout code are original to this game.
"""
from __future__ import annotations

from functools import lru_cache
import json
import math
from pathlib import Path

# Optical adjustments between open shapes, in hundredths of the cap height.
_KERN = {
    **dict.fromkeys(("AV", "VA", "AY", "YA", "LA", "AT", "TA", "AW", "WA"), -8),
    **dict.fromkeys(("LT", "LY", "LV", "LW", "FA", "PA", "TY", "TO", "OT", "YO", "RY"), -5),
    **dict.fromkeys(("AO", "OA", "AC", "RA", "RT", "RU", "RO", "TT"), -3),
}


@lru_cache(None)
def _table():
    return json.loads(Path(__file__).with_name("contours.json").read_text(encoding="ascii"))


@lru_cache(None)
def _shape(form, detail, char):
    vertices, faces = _table()[form + "_" + detail][char]
    return (tuple((x*.0001,y*.0001) for x,y in vertices),
            tuple(tuple(f) for f in faces))


def _type(title, style):
    if style not in ("civic", "copper", "transit"):
        raise ValueError(f"Unknown sign style {style!r}")
    return "copper" if style == "copper" else "civic", (
        style == "transit" or all(c.isdigit() or c in " -./:" for c in title))


@lru_cache(2048)
def _run(title, style, detail):
    face,route = _type(title,style)
    copper = face == "copper"
    tracking = .146 if copper else .192
    vertices,indices = [],[]
    pen = 0.
    previous = ""
    for ch in title:
        if ch == " ":
            pen += (.29 if not previous else .66)
            previous = ""
            continue
        if ch.isdigit():
            family = "heavy" if route else "route"
        else:
            family = face if "A" <= ch <= "Z" else "route"
        pts,tris = _shape(family,detail,ch)
        xmin = min(p[0] for p in pts)
        xmax = max(p[0] for p in pts)
        span = xmax - xmin
        tab = .85 if ch.isdigit() else span
        pen += _KERN.get(previous+ch,0) * (.006 if copper else .01)
        # Repeated coats leave a slight lean to the painted bazaar letters.
        # Keep numbers perfectly upright on both sides of a direction sign.
        slant = .024 if copper and family == "copper" else 0.
        x0 = pen - xmin + (tab-span)*.5
        base = len(vertices)
        indices.extend((a+base,b+base,c+base) for a,b,c in tris)
        vertices.extend((x0+x+y*slant,y) for x,y in pts)
        pen += tab + tracking
        previous = ch
    xmin = min(p[0] for p in vertices)
    xmax = max(p[0] for p in vertices)
    ymin = min(0.,min(p[1] for p in vertices))
    ymax = max(1.,max(p[1] for p in vertices))
    midx,midy = (xmin+xmax)*.5,(ymin+ymax)*.5
    return tuple((x-midx,y-midy) for x,y in vertices),tuple(indices),xmax-xmin,ymax-ymin


def outline(title, width, height, style="civic"):
    """Return vertices and counterclockwise faces, excluding the panel itself."""
    title = title.upper().strip()
    if not title:
        return (),()
    if not (math.isfinite(width) and math.isfinite(height) and width>0 and height>0):
        raise ValueError("Expected positive finite signage dimensions")
    detail = "display" if height >= .30 else "title" if height >= .082 else "text"
    pts,faces,w,h = _run(title,style,detail)
    sy = min(height*.983/h,width*.981/(.785*w))
    sx = min(sy,width*.981/w)
    return tuple((x*sx,y*sy) for x,y in pts),faces


def face_letters(mesh, loc, title, width, height, slot, style="civic"):
    """Emit only the ink and reuse the existing slot, shader, UVs and batch."""
    points,indices = outline(title,width,height,style)
    coords = [loc(x,y) for x,y in points]
    for a,b,c in indices:
        mesh.face((coords[a],coords[b],coords[c]),slot,collide=False)


def relief(points, faces, bottom, top):
    """Make closed castings with perimeter walls around islands and counters.

    Local Z points out of the face. Straight seams between adjacent triangles
    stay internal, including inside the counters of A, 8 and 0.
    """
    if not top > bottom:
        raise ValueError("Expected positive casting thickness")
    out = [(x,y,z) for z in (bottom,top) for x,y in points]
    n = len(points)
    walls = {}
    shell = []
    for a,b,c in faces:
        shell.append((c,b,a))
        shell.append((n+a,n+b,n+c))
        for i,j in ((a,b),(b,c),(c,a)):
            key = (min(i,j),max(i,j))
            if key in walls:
                del walls[key]
            else:
                walls[key] = (i,j)
    shell.extend((i,j,j+n,i+n) for i,j in walls.values())
    return out,shell
