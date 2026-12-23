#!/usr/bin/env python3
"""Landing pad paint, stencil plates, wayfinding plates and the trim band, all without words or numbers.

Same files, sizes and cells as before (generate_scifi_ui_decals.py, fetch_pbr_library.py, generate_location_textures.py),
so that every mesh keeps its coordinates. A plate says what it is about with one drawing, and where with an arrow.

    python3 Tools/assets/generate_plain_markings.py [--out DIR]
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

try:
    from .generate_scifi_ui_decals import SIGNAGE_REGIONS
except ImportError:
    from generate_scifi_ui_decals import SIGNAGE_REGIONS

ROOT = Path(__file__).resolve().parents[2]
SIZE = 2048
WHITE, AMBER, INK = (222, 221, 212), (214, 148, 40), (30, 33, 38)
CYAN, RED, GREEN = (92, 178, 196), (190, 62, 46), (84, 160, 112)


def noise(size, seed, grid, octaves=4):
    rng, total, out = np.random.default_rng(seed), 0., np.zeros((size, size))
    for k in range(octaves):
        n = grid*2**k
        small = rng.random((n, n))
        out += ndimage.zoom(np.pad(small, 2, mode="wrap"), size/n, order=1)[int(2*size/n):, int(2*size/n):][:size, :size]*.5**k
        total += .5**k
    out /= total
    return (out-out.min())/(out.max()-out.min())


class Sheet:
    """Drawn at double size and reduced, with weathering that eats the paint from its edges."""
    def __init__(self):
        self.image = Image.new("RGBA", (SIZE*2, SIZE*2), (0, 0, 0, 0))
        self.pen = ImageDraw.Draw(self.image)

    @staticmethod
    def at(points):
        return [(x*2., y*2.) for x, y in points]

    def poly(self, points, tint, alpha=255):
        self.pen.polygon(self.at(points), fill=(*tint, alpha))

    def line(self, points, wide, tint, alpha=255, close=False):
        p = self.at(points)
        if close:
            p = p+p[:2]
        self.pen.line(p, fill=(*tint, alpha), width=int(round(wide*2)), joint="curve")

    def disc(self, x, y, r, tint, alpha=255):
        self.pen.ellipse([2*(x-r), 2*(y-r), 2*(x+r), 2*(y+r)], fill=(*tint, alpha))

    def ring(self, x, y, r, wide, tint, alpha=255, a=0., b=360.):
        self.pen.arc([2*(x-r-wide/2), 2*(y-r-wide/2), 2*(x+r+wide/2), 2*(y+r+wide/2)], a, b, fill=(*tint, alpha), width=int(round(wide*2)))

    def plate(self, box, r, tint, alpha=255, edge=None, wide=3):
        x0, y0, x1, y1 = (2*v for v in box)
        self.pen.rounded_rectangle([x0, y0, x1, y1], r*2, fill=(*tint, alpha) if tint else None, outline=(*edge, 255) if edge else None, width=wide*2)

    def finish(self, seed, wear, grit=7., soft=0.):
        a = np.asarray(self.image.resize((SIZE, SIZE), Image.LANCZOS), float).copy()
        solid = a[..., 3]/255.
        inner = np.clip(ndimage.gaussian_filter(solid, 9.)*1.7-.5, 0., 1.)          # 0 at an edge of the paint, 1 inside it
        eaten = noise(SIZE, seed, 11)*.55+noise(SIZE, seed+1, 90, 3)*.45
        chips = np.clip((eaten-(.70-.30*(1.-inner)*wear)-(1.-wear)*.22)*9., 0., 1.)
        a[..., 3] *= (1.-chips*min(1., wear*1.15))*(1.-soft*noise(SIZE, seed+2, 5))
        a[..., :3] += ((noise(SIZE, seed+3, 70, 3)-.5)*2.*grit+(noise(SIZE, seed+4, 6)-.5)*2.*grit)[..., None]
        return Image.fromarray(np.clip(a, 0, 255).astype("u1"), "RGBA")


def octagon(x, y, r):
    return [(x+r*math.cos(math.radians(22.5+45.*k)), y+r*math.sin(math.radians(22.5+45.*k))) for k in range(8)]


def pad():
    """A landing circle a pilot can use: ring, centre line, wheel boxes, touch-down cross and an apron edge."""
    s, c = Sheet(), SIZE/2.
    s.line(octagon(c, c, 590), 22, AMBER, 225, True)
    s.line(octagon(c, c, 492), 7, WHITE, 215, True)
    # Centre line through the ring, broken at the target. The bow stops at the bar.
    for a, b in ((96, 330), (400, 520), (600, 800), (1248, 1448), (1528, 1648), (1718, 1952)):
        s.line([(c, a), (c, b)], 13, WHITE, 225)
    s.line([(c-150, 330), (c+150, 330)], 15, WHITE, 225)
    for y in (238, 282):
        s.line([(c-58, y+44), (c, y), (c+58, y+44)], 11, AMBER, 220)
    # Target and the four places for the gear, with tie-down rings.
    s.ring(c, c, 128, 13, WHITE, 225)
    s.ring(c, c, 62, 7, AMBER, 225)
    for k in range(4):
        t = math.radians(90.*k)
        s.line([(c+math.cos(t)*150, c+math.sin(t)*150), (c+math.cos(t)*206, c+math.sin(t)*206)], 11, WHITE, 225)
    for x in (-1, 1):
        for y in (-1, 1):
            u, v = c+x*268, c+y*250
            for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                s.line([(u+p*62, v+q*32), (u+p*62, v+q*62), (u+p*32, v+q*62)], 8, WHITE, 215)
            s.ring(c+x*392, c+y*250, 17, 6, AMBER, 215)
    # Quiet edge: one thin line, a short band of stripes only where people walk in at the corners.
    lo, hi = 190, SIZE-190
    for a, b in (((lo+260, lo), (c-170, lo)), ((c+170, lo), (hi-260, lo)), ((lo+260, hi), (c-170, hi)), ((c+170, hi), (hi-260, hi)),
                 ((lo, lo+260), (lo, hi-260)), ((hi, lo+260), (hi, hi-260))):
        s.line([a, b], 8, WHITE, 205)
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        u, v = c+x*(c-190), c+y*(c-190)
        s.line([(u-x*230, v), (u-x*66, v), (u, v-y*66), (u, v-y*230)], 20, AMBER, 225)
        for k in range(7):
            q = 92+k*22
            s.poly([(u-x*(q+14), v-y*(q*.0+84)), (u-x*(q+25), v-y*84), (u-x*(q+5), v-y*114), (u-x*(q-6), v-y*114)], AMBER, 205)
    # Distance ticks to both sides of the centre line.
    for k in range(-5, 6):
        if abs(k) > 1:
            for x in (-1, 1):
                s.line([(c+x*640, c+k*84), (c+x*(676 if k % 2 else 700), c+k*84)], 6, WHITE, 205)
    return s.finish(11, .62, 6., .22)


def arrow(s, x, y, size, tint, turn=0., count=1, step=.8, wide=.16):
    """Open chevrons, pointing right at turn 0."""
    c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for i in range(count):
        o = (i-(count-1)/2.)*size*step
        s.line([(x+c*(o+u)-d*v, y+d*(o+u)+c*v) for u, v in ((-size*.24, -size*.5), (size*.24, 0.), (-size*.24, size*.5))], size*wide, tint)


def picture(s, what, x, y, r, tint, ground):
    """One drawing in a circle of radius r."""
    w = r*.13
    if what == "ship":
        half = [(0., -.96), (.13, -.80), (.18, -.30), (.34, -.12), (.40, .02), (.96, .44), (.96, .66), (.52, .60), (.46, .86), (.24, .86), (.20, .66), (0., .66)]
        s.poly([(x+u*r, y+v*r) for u, v in half]+[(x-u*r, y+v*r) for u, v in half[::-1]], tint)
        s.poly([(x-r*.07, y-r*.56), (x+r*.07, y-r*.56), (x+r*.09, y-r*.24), (x-r*.09, y-r*.24)], ground)
    elif what == "airlock":
        s.ring(x, y, r*.88, w, tint)
        s.line([(x, y-r*.66), (x, y+r*.66)], w*.8, tint)
        arrow(s, x-r*.38, y, r*.44, tint)
        arrow(s, x+r*.38, y, r*.44, tint, 180.)
    elif what == "bolt":
        s.poly([(x+r*.20, y-r*.95), (x-r*.50, y+r*.14), (x-r*.06, y+r*.14), (x-r*.22, y+r*.95), (x+r*.52, y-r*.20), (x+r*.08, y-r*.20)], tint)
    elif what == "pad":
        s.line(octagon(x, y, r*.92), w, tint, close=True)
        s.ring(x, y, r*.34, w, tint)
        for k in range(4):
            t = math.radians(90.*k)
            s.line([(x+math.cos(t)*r*.50, y+math.sin(t)*r*.50), (x+math.cos(t)*r*.76, y+math.sin(t)*r*.76)], w, tint)
    elif what == "stop":
        s.disc(x, y, r*.92, tint)
        s.plate((x-r*.58, y-r*.15, x+r*.58, y+r*.15), r*.05, ground)
    elif what == "tram":
        s.plate((x-r*.58, y-r*.86, x+r*.58, y+r*.52), r*.20, tint)
        s.plate((x-r*.42, y-r*.62, x+r*.42, y-r*.06), r*.08, ground)
        for k in (-1, 1):
            s.disc(x+k*r*.32, y+r*.23, r*.105, ground)
            s.line([(x+k*r*.32, y+r*.60), (x+k*r*.60, y+r*.94)], w, tint)
    elif what == "leaf":
        n = 20
        half = [(x+r*.62*math.sin(math.pi*t/n)**1.2, y-r*.92+r*1.5*t/n) for t in range(n+1)]
        s.poly(half+[(2*x-p, q) for p, q in half[::-1]], tint)
        s.line([(x, y-r*.45), (x, y+r*.95)], w*.7, ground)
        s.line([(x, y+r*.56), (x, y+r*.95)], w, tint)
        for k in (-1, 1):
            s.line([(x, y+r*.18), (x+k*r*.32, y-r*.12)], w*.55, ground)
    elif what == "bore":
        for k, a in enumerate((.86, .62, .38)):
            v = y-r*.80+k*r*.44
            s.poly([(x-r*a, v), (x+r*a, v), (x+r*(a-.10), v+r*.27), (x-r*(a-.10), v+r*.27)], tint)
        s.poly([(x-r*.20, y+r*.54), (x+r*.20, y+r*.54), (x, y+r*.98)], tint)
    elif what == "flame":
        s.poly([(x-r*.02, y-r*.95), (x+r*.30, y-r*.42), (x+r*.42, y-r*.62), (x+r*.66, y+r*.02), (x+r*.60, y+r*.48), (x+r*.26, y+r*.86),
                (x-r*.26, y+r*.86), (x-r*.60, y+r*.48), (x-r*.64, y+r*.0), (x-r*.34, y-r*.40)], tint)
        s.poly([(x, y-r*.10), (x+r*.26, y+r*.32), (x+r*.16, y+r*.70), (x-r*.16, y+r*.70), (x-r*.26, y+r*.32)], ground)
    elif what == "crate":
        s.line([(x-r*.80, y-r*.62), (x+r*.80, y-r*.62), (x+r*.80, y+r*.72), (x-r*.80, y+r*.72)], w, tint, close=True)
        s.line([(x-r*.80, y-r*.20), (x+r*.80, y-r*.20)], w, tint)
        s.line([(x-r*.24, y-r*.20), (x-r*.24, y+r*.22), (x+r*.24, y+r*.22), (x+r*.24, y-r*.20)], w, tint)
    elif what == "way":
        s.disc(x-r*.62, y+r*.62, r*.24, tint)
        s.line([(x-r*.62, y+r*.62), (x-r*.62, y-r*.30), (x+r*.20, y-r*.30)], w*1.2, tint)
        arrow(s, x+r*.44, y-r*.30, r*.86, tint, wide=.17)


def stencils():
    """Six bolted plates: one drawing on worn enamel."""
    s = Sheet()
    for k, (what, tint) in enumerate((("way", WHITE), ("airlock", WHITE), ("flame", AMBER), ("pad", WHITE), ("bore", AMBER), ("crate", WHITE))):
        x0, y0 = 45+1024*(k % 2), 45+682*(k//2)
        x1, y1 = x0+934, y0+590
        s.plate((x0, y0, x1, y1), 26, INK, 238)
        s.plate((x0+20, y0+20, x1-20, y1-20), 14, None, 255, (96, 101, 106), 3)
        for u in (x0+48, x1-48):
            for v in (y0+48, y1-48):
                s.disc(u, v, 12, (112, 117, 122))
                s.disc(u, v, 5, INK)
        cx, cy = (x0+x1)/2, (y0+y1)/2
        picture(s, what, cx, cy, 172, tint, INK)
        for side in (-1, 1):
            s.line([(cx+side*262, cy), (cx+side*372, cy)], 7, tint, 190)
    return s.finish(23, .46, 7.)


def signage():
    """Lit wayfinding plates: the drawing in its frame, and beside it the way or the state, as a diagram."""
    s = Sheet()
    looks = (("ship", AMBER), ("airlock", CYAN), ("bolt", AMBER), ("pad", WHITE), ("stop", RED), ("tram", CYAN), ("leaf", GREEN), ("bore", AMBER))
    for k, (what, tint) in enumerate(looks):
        x0, y0, x1, y1 = SIGNAGE_REGIONS[k]["px_rect"]
        s.plate((x0, y0, x1, y1), 22, INK, 246)
        split = x0+(y1-y0)
        # (The plate glows by its own colour: the field stays dark and only the drawing is bright.)
        s.plate((x0+14, y0+14, split-6, y1-14), 14, (42, 47, 53), 250, tint, 5)
        picture(s, what, (x0+split)/2+4, (y0+y1)/2, (y1-y0)*.31, tint, (42, 47, 53))
        cy, a, b = (y0+y1)/2, split+64, x1-64
        if what in ("ship", "pad"):
            s.line([(a, cy), (b-150, cy)], 9, WHITE)
            arrow(s, b-62, cy, 118, WHITE, count=2, step=.42, wide=.11)
        elif what == "airlock":
            for i in range(5):
                u = a+34+i*(b-a-68)/4
                s.disc(u, cy, 22, tint if i < 3 else (70, 76, 82))
            s.line([(a, cy+64), (b, cy+64)], 5, WHITE, 190)
        elif what in ("bolt", "stop"):
            n = 9
            for i in range(n):
                u = a+(i+.5)*(b-a)/n
                s.poly([(u-6, cy+38), (u+24, cy+38), (u+44, cy-38), (u+14, cy-38)] if what == "bolt" else
                       [(u-18, cy+9), (u+18, cy+9), (u+18, cy-9), (u-18, cy-9)], tint)
        elif what == "tram":
            s.line([(a+16, cy), (b-16, cy)], 11, tint)
            for i in range(5):
                u = a+16+i*(b-a-32)/4
                s.disc(u, cy, 24, WHITE if i != 2 else tint)
                s.disc(u, cy, 13, INK if i != 2 else WHITE)
        elif what == "leaf":
            for i in range(12):
                h = 22+48*math.sin(math.pi*(i+.5)/12)
                u = a+(i+.5)*(b-a)/12
                s.line([(u, cy+52), (u, cy+52-h)], 13, tint)
            s.line([(a, cy+66), (b, cy+66)], 5, WHITE, 190)
        else:
            for i in range(6):
                s.line([(a+i*(b-a)/6, cy-60+i*24), (a+(i+1)*(b-a)/6, cy-60+i*24), (a+(i+1)*(b-a)/6, cy-36+i*24)], 9, WHITE)
            arrow(s, a+60, cy+44, 74, tint, 90., wide=.14)
    # The two running bands keep their places. The first one is a quiet rail with a chevron now and then.
    x0, y0, x1, y1 = SIGNAGE_REGIONS[8]["px_rect"]
    s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], INK, 244)
    for v in (y0+16, y1-16):
        s.line([(x0, v), (x1, v)], 5, CYAN, 220)
    for i in range(8):
        arrow(s, 128+256*i, (y0+y1)/2, 84, AMBER if i % 4 else CYAN, count=2, step=.5, wide=.12)
    x0, y0, x1, y1 = SIGNAGE_REGIONS[9]["px_rect"]
    s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], INK, 246)
    step, rise = 64, y1-y0
    for i in range(-4, 34):
        u = i*step*2-rise
        clip = [(u, y1), (u+step, y1), (u+step+rise, y0), (u+rise, y0)]
        s.poly(clip, AMBER, 246)
    return s.finish(37, .30, 5.)


def band(folder, out):
    """Rewrites band 8 of the location trim (colour, normal, height-free) from its own plain ground."""
    import json
    y0, y1 = json.loads((folder/"trim_bands.json").read_text())["bands"][8]["rows_px"]
    col = np.asarray(Image.open(folder/"loc_trim_arch_col.png").convert("RGB"), float).copy()
    size, high = col.shape[1], y1-y0
    ground = np.median(col[y0+4:y0+14, :], axis=(0, 1))
    wear = noise(size, 5, 24)[:high]
    face = np.broadcast_to(ground, (high, size, 3))*(1.+(wear[..., None]-.5)*.16)
    hh = np.zeros((high, size))
    v = (np.arange(high)+.5)/high
    u = (np.arange(size)+.5)/size
    hh[(v > .12) & (v < .88)] = 1.
    cell = (u*6.) % 1.
    seam = np.minimum(cell, 1.-cell) < .012
    hh[:, seam] = 0.
    paint = Image.new("L", (size*2, high*2), 0)
    pen = ImageDraw.Draw(paint)
    amber = Image.new("L", (size*2, high*2), 0)
    pena = ImageDraw.Draw(amber)
    for i in range(6):
        x, y, w = (i+.5)*size/3., float(high), size/3.
        if i in (0, 3):                     # louvres
            for k in range(7):
                a = int((i+.24+.08*k)*size/6.)
                hh[int(high*.30):int(high*.70), a:a+int(size*.0055)] = .25
        elif i in (1, 4):                   # thin bars, one longer
            for k in range(5):
                a = x-w*.16+k*w*.08
                pen.line([(a, y-high*(.34 if k else .52)), (a, y+high*(.34 if k else .52))], fill=230, width=int(size*.0052))
        else:
            for k in range(2):
                a = x-w*.05+k*w*.10
                pena.line([(a-high*.22, y-high*.42), (a+high*.22, y), (a-high*.22, y+high*.42)], fill=235, width=int(size*.007), joint="curve")
    keep = np.clip(1.25-noise(size, 9, 60, 3)[:high]*.85, 0., 1.)
    painted = np.zeros((high, size))
    for mask, tint in ((paint, WHITE), (amber, AMBER)):
        a = np.asarray(mask.resize((size, high), Image.LANCZOS), float)/255.*keep
        painted = np.maximum(painted, a)
        face = face*(1.-a[..., None])+np.asarray(tint, float)*a[..., None]
    soft = ndimage.gaussian_filter(hh, 1.6, mode=("nearest", "wrap"))
    face *= (.62+.38*np.clip(ndimage.gaussian_filter(hh, 5., mode=("nearest", "wrap"))*1.15, 0., 1.))[..., None]
    col[y0:y1] = face
    Image.fromarray(np.clip(col, 0, 255).astype("u1")).save(out/"loc_trim_arch_col.png")
    nor = np.asarray(Image.open(folder/"loc_trim_arch_nor.png").convert("RGB"), float).copy()
    dx = (np.roll(soft, -1, 1)-np.roll(soft, 1, 1))*1.7
    dy = np.gradient(soft, axis=0)*3.4          # (DirectX: green points down the picture)
    n = np.dstack((-dx, -dy, np.ones_like(dx)))
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    nor[y0:y1] = n*127.5+127.5
    Image.fromarray(np.clip(nor, 0, 255).astype("u1")).save(out/"loc_trim_arch_nor.png")
    # Occlusion, roughness, metal: the old words stood in the gloss as well.
    orm = np.asarray(Image.open(folder/"loc_trim_arch_orm.png").convert("RGB"), float).copy()
    plain = np.median(orm[y0+high//2-3:y0+high//2+3, int(size*.004):int(size*.012)].reshape(-1, 3), axis=0)
    dull = plain*np.array((1., 1.08, .15))
    fresh = plain*(1.-painted[..., None])+dull*painted[..., None]
    fresh[..., 1] *= 1.+(wear-.5)*.12
    fresh[..., 0] *= .70+.30*np.clip(ndimage.gaussian_filter(hh, 5., mode=("nearest", "wrap"))*1.15, 0., 1.)
    orm[y0:y1] = fresh
    Image.fromarray(np.clip(orm, 0, 255).astype("u1")).save(out/"loc_trim_arch_orm.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, help="write everything into this folder instead of over the sources")
    args = parser.parse_args()
    decals, trim = ROOT/"SourceAssets/pbr_library/decals", ROOT/"SourceAssets/generated/location_textures"
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
    for name, make in (("scifi_pad_markings", pad), ("decal_stencils", stencils), ("scifi_signage_atlas", signage)):
        make().save((args.out or decals)/f"{name}.png")
        print(name)
    band(trim, args.out or trim)
    print("loc_trim_arch")


if __name__ == "__main__":
    main()
