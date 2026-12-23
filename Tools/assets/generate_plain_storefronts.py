#!/usr/bin/env python3
"""The storefront plates of every town without a word: a trade mark in the middle of a quiet band.

Same file size and same cells as build_urban_signage_atlas.py, so every mesh keeps its coordinates. The plate glows by
its own colour, therefore the field stays dark and only the mark and a thin line are bright.

    python3 Tools/assets/generate_plain_storefronts.py [--out FILE]
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if (p/"Tools/assets/generate_plain_markings.py").exists())/"Tools/assets"))
from build_urban_signage_atlas import DEFAULT_OUT_PATH as LETTERED, URBAN_SIGNAGE_PX_RECTS as CELLS, _draw_badge
from generate_plain_markings import noise

SIZE, K = 2048, 2
CREAM = (226, 216, 196)
BRASS, TEAL, CLAY, MOSS, PLUM, SEA = (196, 156, 92), (86, 160, 158), (188, 98, 68), (112, 152, 104), (150, 104, 138), (96, 142, 176)
# cell: drawing, colour of the line, dark field, pattern
FASCIAS = {
    "noodle_ramen": ("ramen", CLAY, (38, 24, 22), "grain"), "meridian_cafe": ("coffee", BRASS, (34, 28, 24), "grain"),
    "grand_bazaar": ("bazaar", CLAY, (40, 28, 22), "tiles"), "concord_security": ("shield", SEA, (22, 30, 40), "bars"),
    "civic_archive": ("archive", BRASS, (24, 32, 36), "leaves"), "maglev_line_02": ("maglev", TEAL, (20, 32, 36), "stops"),
    "tram_concourse": ("tram", BRASS, (28, 30, 34), "stops"), "starport_lounge": ("starport", BRASS, (22, 27, 38), "orbit"),
    "blackmarket_salvage": ("salvage", PLUM, (32, 24, 32), "stitch"), "emerald_terrace": ("terrace", MOSS, (24, 34, 28), "steps"),
    "harbor_guild": ("harbor", TEAL, (20, 30, 38), "waves"), "embassy_pavilion": ("embassy", BRASS, (28, 27, 28), "orbit"),
    "apartments_01_24": ("apartments", BRASS, (32, 33, 36), "windows"), "med_clinic": ("medical", TEAL, (20, 36, 36), "pulse"),
    "optics_cybernetics": ("optics", SEA, (24, 26, 38), "bars"), "skybridge_galleria": ("skybridge", TEAL, (28, 32, 38), "arches"),
}


class Big:
    """A pen that takes the old coordinates and draws them larger, for smooth edges."""
    def __init__(self, image, scale=K, at=(0., 0.)):
        self.pen, self.scale, self.at = ImageDraw.Draw(image, "RGBA"), scale, at

    def _points(self, xy):
        flat = [v for p in xy for v in (p if isinstance(p, (tuple, list)) else (p,))]
        return [self.at[i % 2]+v*self.scale for i, v in enumerate(flat)]

    def __getattr__(self, name):
        def draw(xy, *args, **kw):
            for k in ("width", "radius"):
                if k in kw:
                    kw[k] = max(1, int(round(kw[k]*self.scale)))
            if name == "line":
                kw.setdefault("joint", "curve")
            return getattr(self.pen, name)(self._points(xy), *args, **kw)
        return draw


def pattern(pen, what, a, b, cy, tint, side):
    """One quiet motif between a and b. It fades away from the mark in the middle."""
    n = max(3, int((b-a)/46))
    step = (b-a)/n
    for i in range(n):
        x = a+(i+.5)*step
        near = i if side > 0 else n-1-i              # 0 beside the mark
        glow = int(235*(1.-.72*near/(n-1)))
        c, w = (*tint, glow), (*CREAM, glow)
        if what == "tiles":
            pen.polygon([(x-step*.44, cy), (x, cy-18), (x+step*.44, cy), (x, cy+18)], fill=w if near % 2 else c)
        elif what == "grain":
            # An ear of grain: the kernels lean away from the mark.
            for u in (-1, 1):
                pen.polygon([(x, cy+u*3), (x+side*9, cy+u*17), (x+side*24, cy+u*21), (x+side*15, cy+u*7)], fill=w if near % 3 == 0 else c)
            pen.line([(x-step/2, cy), (x+step/2, cy)], fill=c, width=2)
        elif what == "bars":
            h = 30-20*near/(n-1)
            pen.rectangle([x-4, cy-h, x+4, cy+h], fill=w if near % 4 == 0 else c)
        elif what == "leaves":
            u = -1 if near % 2 else 1
            pen.polygon([(x-side*14, cy), (x, cy-u*24), (x+side*14, cy-u*20), (x+side*4, cy-u*2)], fill=c)
        elif what == "stops":
            pen.line([(x-step/2, cy), (x+step/2, cy)], fill=c, width=6)
            if near % 2 == 1:
                pen.ellipse([x-11, cy-11, x+11, cy+11], fill=w)
        elif what == "orbit":
            pen.ellipse([x-3, cy-3, x+3, cy+3], fill=w)
            pen.arc([x-step*.5, cy-20, x+step*.5, cy+20], 200, 340, fill=c, width=3)
            pen.arc([x-step*.5, cy-20, x+step*.5, cy+20], 20, 160, fill=c, width=3)
        elif what == "stitch":
            pen.line([(x-side*10, cy-14), (x+side*10, cy), (x-side*10, cy+14)], fill=w if near % 3 == 0 else c, width=5)
        elif what == "steps":
            h = 26-20*near/(n-1)
            pen.rectangle([x-step*.4, cy+26-2*h, x+step*.4, cy+26], fill=c)
        elif what == "waves":
            for k in (-12, 8):
                pen.arc([x-step/2, cy+k-12, x+step/2, cy+k+12], 0 if near % 2 else 180, 180 if near % 2 else 360, fill=c if k < 0 else w, width=5)
        elif what == "windows":
            for k in (-16, 6):
                lit = (near*7+k) % 5 < 2
                pen.rectangle([x-12, cy+k-4, x+12, cy+k+12], fill=w if lit else (*tint, glow//3))
        elif what == "pulse":
            r = 13-8*near/(n-1)
            pen.ellipse([x-r, cy-r, x+r, cy+r], fill=w if near % 3 == 0 else c)
        else:  # arches
            pen.arc([x-step*.42, cy-26, x+step*.42, cy+26], 180, 360, fill=c, width=5)
            for u in (-1, 1):
                pen.line([(x+u*(step*.42-2), cy), (x+u*(step*.42-2), cy+24)], fill=c, width=5)


def mark(image, icon, x, y, scale, tint, field):
    _draw_badge(Big(image, K*scale, (x*K, y*K)), icon, 0, 0, (*CREAM, 255), (*tint, 255), (*field, 255))


def plate(pen, cell, tint, field, r=16):
    x0, y0, x1, y1 = cell
    pen.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=(*field, 255), outline=(*(v//3 for v in tint), 255), width=6)
    pen.rounded_rectangle([x0+13, y0+13, x1-13, y1-13], radius=max(4, r-7), outline=(*tint, 210), width=2)


def make():
    image = Image.new("RGB", (SIZE*K, SIZE*K), (14, 16, 19))      # (a pen with alpha only blends on RGB)
    pen = Big(image)
    for key, (icon, tint, field, what) in FASCIAS.items():
        x0, y0, x1, y1 = CELLS[key]
        cx, cy = (x0+x1)/2, (y0+y1)/2
        plate(pen, CELLS[key], tint, field)
        mark(image, icon, cx, cy, 1.22, tint, field)
        pattern(pen, what, x0+70, cx-104, cy, tint, -1)
        pattern(pen, what, cx+104, x1-70, cy, tint, 1)
    # Two upright blades: the mark, and three small lights below it.
    for key, icon, tint, field in (("blade_ramen_24h", "ramen", CLAY, (38, 24, 22)), ("blade_salvage_mods", "salvage", PLUM, (32, 24, 32))):
        x0, y0, x1, y1 = CELLS[key]
        plate(pen, CELLS[key], tint, field, 26)
        mark(image, icon, (x0+x1)/2, y0+150, 2., tint, field)
        for i in range(3):
            u = (x0+x1)/2+(i-1)*44
            pen.ellipse([u-9, y1-66, u+9, y1-48], fill=(*(CREAM if i == 1 else tint), 255))
    # The way to two lines, as a diagram with the mark of each.
    x0, y0, x1, y1 = CELLS["express_transit_lvl2"]
    field = (20, 30, 36)
    plate(pen, CELLS["express_transit_lvl2"], TEAL, field, 20)
    for icon, tint, cy in (("maglev", TEAL, y0+112), ("tram", BRASS, y1-112)):
        mark(image, icon, x0+110, cy, 1.05, tint, field)
        a, b = x0+210, x1-120
        pen.line([(a, cy), (b, cy)], fill=(*tint, 255), width=8)
        for i in range(5):
            u = a+(b-a)*(i+.4)/5
            pen.ellipse([u-14, cy-14, u+14, cy+14], fill=(*(tint if i == 1 else CREAM), 255))
            pen.ellipse([u-7, cy-7, u+7, cy+7], fill=(*(CREAM if i == 1 else field), 255))
        pen.line([(b+14, cy-24), (b+40, cy), (b+14, cy+24)], fill=(*CREAM, 255), width=9)
    # What the kitchen has today: a drawing for each dish, and its price in beads.
    x0, y0, x1, y1 = CELLS["cafe_menu_pastry"]
    field = (34, 28, 24)
    plate(pen, CELLS["cafe_menu_pastry"], BRASS, field, 20)
    for i, (icon, tint, price) in enumerate((("coffee", BRASS, 4), ("ramen", CLAY, 6), (None, MOSS, 5))):
        x, y = x0+(x1-x0)*(i+.5)/3, y0+140
        if icon:
            mark(image, icon, x, y, 1.45, tint, field)
        else:                                        # a sprig of something green
            pen.line([(x, y+62), (x, y-20)], fill=(*CREAM, 255), width=6)
            for u, v, z in ((-1, 34, 52), (1, 14, 52), (-1, -8, 44), (1, -26, 36)):
                pen.polygon([(x, y+v), (x+u*z*.35, y+v-z*.62), (x+u*z, y+v-z*.72), (x+u*z*.75, y+v-z*.12)], fill=(*tint, 255))
        for k in range(price):
            row = min(3, price-k//3*3)
            u, v = x+(k % 3-(row-1)/2)*30, y1-104+(k//3)*32
            pen.ellipse([u-8, v-8, u+8, v+8], fill=(*CREAM, 255))
        if i:
            pen.line([(x0+(x1-x0)*i/3, y0+60), (x0+(x1-x0)*i/3, y1-60)], fill=(*BRASS, 110), width=2)
    a = np.dstack([np.asarray(image.resize((SIZE, SIZE), Image.LANCZOS), float), np.full((SIZE, SIZE), 255.)])
    # Enamel that has hung outside for years: uneven, a little faded, dusty towards the lower edge of each plate.
    a[..., :3] *= (.86+.2*noise(SIZE, 71, 7))[..., None]
    a[..., :3] += ((noise(SIZE, 72, 90, 3)-.5)*12.)[..., None]
    for x0, y0, x1, y1 in CELLS.values():
        fall = np.linspace(0., 1., y1-y0)[:, None, None]**3
        a[y0:y1, x0:x1, :3] = a[y0:y1, x0:x1, :3]*(1.-.16*fall)+np.array([70., 62., 52.])*.1*fall
    return Image.fromarray(np.clip(a, 0, 255).astype("u1"), "RGBA")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=LETTERED.with_name("urban_storefront_plain.png"))
    out = parser.parse_args().out
    out.parent.mkdir(parents=True, exist_ok=True)
    make().save(out)
    print(out)


if __name__ == "__main__":
    main()
