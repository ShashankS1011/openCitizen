#!/usr/bin/env python3
"""Hull skins and machinery trim without a word on them.

    python3 Tools/assets/generate_plain_hull_4k.py [--out DIR] [--size 4096] [--only light,dark,trim]

Replaces the three sheets of generate_sc_hull_paneling_4k.py under the same names (every ship and many buildings
project them): those carried NO STEP, CAUTION, HATCH-01 and serial numbers all over. The layouts here are drawn, not
rolled: long strakes that run fore and aft, staggered frame joints, fasteners only where a frame is, and a few access
panels gathered along one service line. Everything else stays quiet. One sheet is 4 m square (the trim 2 m), tiles in
both directions, u runs along the ship.

Heights are in millimetres until the very end, so a seam, a rivet and a louvre keep true proportions to each other.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "SourceAssets/generated/ship_textures"


def soft(x, a, b):
    t = np.clip((x-a)/(b-a), 0., 1.)
    return t*t*(3.-2.*t)


def blur(a, s):
    return ndi.gaussian_filter(a, s, mode="wrap") if s > 0 else a


class Sheet:
    def __init__(self, size, metres, seed):
        self.n, self.mm = size, metres*1000./size            # millimetres per texel
        self.rng = np.random.default_rng(seed)
        ax = np.arange(size, dtype=np.float32)*self.mm
        self.x, self.y = ax[None, :], ax[:, None]
        self.span = metres*1000.
        z = np.zeros((size, size), np.float32)
        self.h, self.tone, self.rough = z.copy(), np.ones_like(z), z.copy()
        self.dirt, self.bare, self.plain = z.copy(), z.copy(), z.copy()      # grime, metal showing, where paint does not chip

    # --- noise -------------------------------------------------------------------------------------------------

    def noise(self, cell, stretch=(1., 1.)):
        """Smooth tiling noise, about unit variance, features of `cell` mm."""
        k = max(1, int(self.n*self.mm/cell/3.2))
        small = self.rng.standard_normal((max(2, int(k/stretch[1])), max(2, int(k/stretch[0])))).astype(np.float32)
        a, b = small.shape
        yy = (np.arange(self.n)+.5)*a/self.n-.5
        xx = (np.arange(self.n)+.5)*b/self.n-.5
        out = ndi.map_coordinates(ndi.spline_filter1d(ndi.spline_filter1d(small, axis=0, mode="grid-wrap"), axis=1, mode="grid-wrap"),
                                  np.meshgrid(yy, xx, indexing="ij"), order=3, mode="grid-wrap", prefilter=False)
        return (out/max(out.std(), 1.e-6)).astype(np.float32)

    # --- shapes, as distances in mm (negative inside) ------------------------------------------------------------

    def off(self, a, c):
        d = a-c
        return d-self.span*np.round(d/self.span)

    def box(self, cx, cy, w, h, r=0., cut=0.):
        """Rounded (r) or cut (cut) rectangle."""
        dx, dy = np.abs(self.off(self.x, cx))-w/2., np.abs(self.off(self.y, cy))-h/2.
        d = np.hypot(np.maximum(dx+r, 0.), np.maximum(dy+r, 0.))+np.minimum(np.maximum(dx, dy)+r, 0.)-r
        if cut:
            d = np.maximum(d, (dx+dy+cut)*.7071)
        return d.astype(np.float32)

    def window(self, cx, cy, w, h):
        """Index of the texels in and around a small feature: everything local is done there."""
        px = lambda v: int(round(v/self.mm))
        ix = np.arange(px(cx-w/2.), px(cx+w/2.)+1) % self.n
        iy = np.arange(px(cy-h/2.), px(cy+h/2.)+1) % self.n
        return np.ix_(iy, ix)

    # --- the parts of a skin ------------------------------------------------------------------------------------

    def gap(self, d, width=3.2, deep=2.6, lip=3.4):
        """A joint between two sheets: rolled edges and a dark slot with sealant at the bottom."""
        d = np.abs(d)
        self.h -= deep*(1.-soft(d, width*.32, width*.62))
        self.h -= .55*np.exp(-np.square(np.maximum(d-width/2., 0.)/lip))
        self.dirt += (.75*np.clip(width/3.2, .45, 1.)*(1.-soft(d, width*.30, width*.95))+.13*np.exp(-np.square(d/15.))).astype(np.float32)

    def fastener(self, x, y, r=4.6, slot=True, deep=.32):
        w = self.window(x, y, r*5., r*5.)
        gx = self.off(self.x, x)[:, w[1][0]]
        gy = self.off(self.y, y)[w[0][:, 0], :]
        d = np.hypot(gx, gy)
        cutting = 1.-soft(np.abs(d-r), .35, 1.35)
        self.h[w] -= deep*1.5*cutting
        if slot:
            a = self.rng.uniform(0., np.pi)
            u, v = gx*np.cos(a)+gy*np.sin(a), -gx*np.sin(a)+gy*np.cos(a)
            groove = (1.-soft(np.abs(v), .25, 1.1))*(1.-soft(np.abs(u), r*.45, r*.68))
            self.h[w] -= deep*1.3*groove
            cutting = np.maximum(cutting, .7*groove)
        self.dirt[w] += .34*cutting
        self.rough[w] += .02*(d < r)

    def rivets(self, x0, y0, x1, y1, pitch=48., r=3.4, slot=False, deep=.22):
        length = float(np.hypot(x1-x0, y1-y0))
        k = max(1, int(round(length/pitch)))
        for i in range(k):
            t = (i+.5)/k
            self.fastener(x0+(x1-x0)*t, y0+(y1-y0)*t, r, slot, deep)

    def hatch(self, cx, cy, w, h, r=26., hinge="t", latches=2, screws=True, proud=.0, tone=0.):
        """A service panel: its own gap, a hinge along one side, flush latches opposite, screws all round if it is a rare one."""
        d = self.box(cx, cy, w, h, r)
        inside = 1.-soft(d, -.6, .6)
        self.gap(d, 2.6, 2.3, 2.6)
        self.h += proud*inside
        self.tone += tone*inside
        sx, sy = {"t": (0, -1), "b": (0, 1), "l": (-1, 0), "r": (1, 0)}[hinge]
        long = w if sx == 0 else h
        half = (h if sx == 0 else w)/2.
        if screws:
            m = 17.
            for s in (-1, 1):
                self.rivets(cx-w/2.+m, cy+s*(h/2.-m), cx+w/2.-m, cy+s*(h/2.-m), 86., 4.6, True, .34)
                self.rivets(cx+s*(w/2.-m), cy-h/2.+m+40., cx+s*(w/2.-m), cy+h/2.-m-40., 86., 4.6, True, .34)
        else:
            # piano hinge: a slim barrel in short knuckles
            along = self.off(self.x, cx) if sx == 0 else self.off(self.y, cy)
            across = self.off(self.y, cy+sy*(half+5.)) if sx == 0 else self.off(self.x, cx+sx*(half+5.))
            run = 1.-soft(np.abs(along), long*.40, long*.40+1.5)
            barrel = np.sqrt(np.maximum(0., 1.-np.square(across/5.2)))
            knuckle = 1.-.8*(1.-soft(np.abs((along/38.) % 1.-.5)*38., 0., 1.7))
            self.h += (2.6*barrel*knuckle*run).astype(np.float32)
            self.dirt += (.35*run*np.exp(-np.square((np.abs(across)-6.2)/1.8))).astype(np.float32)
            for i in range(latches):
                t = ((i+.5)/latches-.5)*long*.86
                lx, ly = (cx+t, cy-sy*(half-23.)) if sx == 0 else (cx-sx*(half-23.), cy+t)
                self.latch(lx, ly, sx == 0)
        # hands leave a polished and slightly greasy patch by the latches, and a lighter one where the paint has worn
        gx, gy = self.off(self.x, cx+(-sx)*half*.72), self.off(self.y, cy+(-sy)*half*.72)
        worn = np.exp(-np.square(gx/(w*.33))-np.square(gy/(h*.33)))*inside
        self.rough -= (.055*worn).astype(np.float32)
        self.dirt += (.035*worn).astype(np.float32)

    def latch(self, x, y, wide=True):
        w, h = (46., 19.) if wide else (19., 46.)
        d = self.box(x, y, w, h, 5.)
        self.h -= 1.5*(1.-soft(np.abs(d), .2, 1.4))
        self.h -= .5*(1.-soft(d, -1., 0.))
        inner = self.box(x+(w*.16 if wide else 0.), y+(0. if wide else h*.16), w*.46 if wide else w*.6, h*.6 if wide else h*.46, 3.)
        self.h += 1.0*(1.-soft(inner, -1.2, .4))
        self.bare += .55*(1.-soft(inner, -1., .2))
        self.dirt += .45*(1.-soft(np.abs(d), .3, 2.0))

    def louvres(self, cx, cy, w, h, slats, sideways=False):
        """Pressed louvres in a shallow tray."""
        d = self.box(cx, cy, w, h, 14.)
        tray = 1.-soft(d, -5., 0.)
        self.h -= 3.0*tray
        self.dirt += .16*tray+.35*np.exp(-np.square((d+1.)/3.))
        for i in range(slats):
            t = ((i+.5)/slats-.5)
            if sideways:
                s = self.box(cx+t*(w-26.), cy, (w-26.)/slats*.62, h-34., 7.)
                edge = self.off(self.x, cx+t*(w-26.))/((w-26.)/slats*.62)+.5
            else:
                s = self.box(cx, cy+t*(h-26.), w-34., (h-26.)/slats*.62, 7.)
                edge = self.off(self.y, cy+t*(h-26.))/((h-26.)/slats*.62)+.5
            on = 1.-soft(s, -2.4, .4)
            edge = np.broadcast_to(edge, on.shape)
            self.h += on*(5.6*np.clip(edge, 0., 1.)**1.4)
            self.dirt += (on*.9*soft(edge, .90, 1.02)+.55*np.exp(-np.square(s/1.8))*(edge > .55)).astype(np.float32)
        for sx in (-1, 1):
            for sy in (-1, 1):
                self.fastener(cx+sx*(w/2.+15.), cy+sy*(h/2.-10.), 4.6, True, .34)

    def doubler(self, cx, cy, w, h, lift=1.3, r=22., pitch=56.):
        """A reinforcing sheet riveted on top: thicker, a hair lighter where its edge has been touched."""
        d = self.box(cx, cy, w, h, r)
        self.h += lift*(1.-soft(d, -1.7, 1.2))
        self.dirt += .24*np.exp(-np.square((d-1.8)/1.9))
        m = 15.
        for s in (-1, 1):
            if w > h:
                self.rivets(cx-w/2.+m, cy+s*(h/2.-m), cx+w/2.-m, cy+s*(h/2.-m), pitch, 3.6)
            else:
                self.rivets(cx+s*(w/2.-m), cy-h/2.+m, cx+s*(w/2.-m), cy+h/2.-m, pitch, 3.6)

    def channel(self, y, height, deep=7., x0=0., x1=None):
        """A long tray sunk between two strakes, for the lines behind it. Ends are drawn by the caller's seams."""
        d = np.abs(self.off(self.y, y))-height/2.
        if x1 is not None:
            d = np.maximum(d, np.abs(self.off(self.x, (x0+x1)/2.))-(x1-x0)/2.)
        d = np.broadcast_to(d, self.h.shape)
        self.h -= deep*(1.-soft(d, -9., 0.))
        self.dirt += .18*(1.-soft(d, -9., 0.))+.18*np.exp(-np.square((d+7.)/5.))
        return d

    def bead(self, y, x0, x1, width=34., lift=5.):
        """A rub rail: a half-round pressed into the sheet, with drawn-out ends."""
        a = self.off(self.y, y)/(width/2.)
        c = (x0+x1)/2.
        run = 1.-soft(np.abs(self.off(self.x, c)), (x1-x0)/2.-60., (x1-x0)/2.)
        up = np.sqrt(np.maximum(0., 1.-np.square(a)))
        self.h += (lift*up*run).astype(np.float32)
        self.dirt += (.22*np.exp(-np.square((np.abs(a)-1.04)*width/6.))*run).astype(np.float32)

    # --- the skeleton of the skin -------------------------------------------------------------------------------

    def strakes(self, rows, joints, tones, main=(), firm=()):
        """rows: (y, [(x, shift) ...]) are the long joints; a shift steps the joint sideways at 45 degrees from x on.
        joints: for each strake below the row of the same number, where a frame crosses it.
        main and firm name the long joints and the frame joints (strake, x) where sections of the ship meet: those gape a little,
        all others are butted close. Without that order every line shouts as loud as the next."""
        lines = []
        for y, steps in rows:
            at = np.zeros(self.n, np.float32)+y
            if steps:
                xs = self.x[0]
                level = np.zeros_like(xs)
                for (a, s), (b, _) in zip(steps, steps[1:]+[(steps[0][0]+self.span, 0.)]):
                    level += s*(((xs-a) % self.span) < (b-a))
                # 45 degrees: running mean over the height of the step
                reach = max(abs(s-t) for (_, s), (_, t) in zip(steps, steps[1:]+steps[:1]))
                level = ndi.uniform_filter1d(level, max(1, int(reach/self.mm)), mode="wrap")
                at = at+ndi.gaussian_filter1d(level, 4.5/self.mm, mode="wrap")
            lines.append(at)
        self.lines = lines
        n = len(rows)
        strake = np.zeros((self.n, self.n), np.int16)
        yy = np.broadcast_to(self.y, strake.shape)
        for i in range(n):
            a, b = lines[i], lines[(i+1) % n]+(self.span if i == n-1 else 0.)
            for lap in (0., self.span, -self.span):
                strake[(yy >= a+lap) & (yy < b+lap)] = i
        near = np.full(strake.shape, 1.e4, np.float32)
        wide = np.full(strake.shape, 2.1, np.float32)
        for i, at in enumerate(lines):
            slope = np.gradient(at, self.mm)
            d = self.off(yy, at[None, :])/np.sqrt(1.+slope*slope)[None, :]
            nearer = np.abs(d) < np.abs(near)
            near = np.where(nearer, d, near)
            wide = np.where(nearer, 4.6 if i in main else 2.1, wide)
        self.gap(near.astype(np.float32), wide, 1.3+.42*wide)
        self.long = np.abs(near)
        side = np.full(strake.shape, 1.e4, np.float32)
        cell = np.zeros(strake.shape, np.int16)
        wide = np.full(strake.shape, 2.1, np.float32)
        for i, cuts in enumerate(joints):
            on = strake == i
            xs = self.x[0]
            for c in cuts:
                d = np.broadcast_to(self.off(xs, c)[None, :], strake.shape)
                nearer = on & (np.abs(d) < np.abs(side))
                side = np.where(nearer, d, side)
                wide = np.where(nearer, 4.2 if (i, c) in firm else 2.1, wide)
            index = np.searchsorted(np.sort(cuts), xs) % len(cuts)
            cell = np.where(on, i*8+index[None, :], cell)
        self.gap(side.astype(np.float32), wide, 1.3+.42*wide)
        self.cross, self.cell = np.abs(side), cell
        # No two sheets come from the same batch or sit quite level.
        for k in np.unique(cell):
            on = cell == k
            self.tone[on] += tones*self.rng.uniform(-1., 1.)
            self.rough[on] += .028*self.rng.uniform(-1., 1.)
            self.h[on] += .35*self.rng.uniform(-1., 1.)

    def frames(self, joints, fast, slow):
        """Rivet lines: a double row at the frames named in `fast`, a single one along the joints named in `slow`."""
        for i, x in fast:
            a = self.lines[i][int(x/self.mm) % self.n]
            b = self.lines[(i+1) % len(self.lines)][int(x/self.mm) % self.n]
            b += self.span*(b <= a)
            for s in (-1, 1):
                self.rivets(x+s*16., a+20., x+s*16., b-20., 44.)
        for i, side, x0, x1 in slow:
            at = self.lines[i]
            k = int((x1-x0)/52.)
            for j in range(k):
                x = x0+(j+.5)*(x1-x0)/k
                self.fastener(x, at[int(x/self.mm) % self.n]+side*16., 3.4, False, .22)

    # --- wear and output ----------------------------------------------------------------------------------------

    def finish(self, base, rough, metal, streak=1., chips=1., dents=1., grime=1., swing=.030):
        n = self
        # Thin sheet over ribs is never flat: a slow swell between the frames that only shows in a reflection.
        swell = .16*n.noise(260., (1.5, 1.))+.05*n.noise(90.)
        quiet = soft(np.minimum(n.long, n.cross), 10., 90.)
        n.h += dents*swell*quiet
        n.h += dents*.012*n.noise(5., (5., 1.))
        # Rain and slipstream drag the dirt out of a joint, mostly aft.
        seep = np.clip(n.dirt, 0., 1.)
        drag = seep.copy()
        for length in (40., 130.):
            k = int(length/n.mm)
            drag = ndi.uniform_filter1d(drag, k, axis=1, mode="wrap", origin=-(k//2-1))
        patch = soft(n.noise(420., (2., 1.)), -.3, 1.3)
        stain = drag*patch*1.5*streak+.05*soft(n.noise(700.), .2, 1.9)*streak
        # Paint goes first at the raised lips of joints and hatches, in short runs, never all along.
        fine = blur(n.h, 2.2/n.mm)
        lip = np.clip(fine-blur(n.h, 7./n.mm), 0., None)
        lip = soft(lip, .10, .42)
        where = soft(n.noise(300.)+.5*n.noise(95.), 1.05, 2.2)*(1.-n.plain)
        chip = soft(lip*(.55+.45*n.noise(9.)), .46, .70)*where*chips
        specks = soft(n.noise(7.), 3.05, 3.5)*soft(n.noise(260.), .4, 1.6)*chips
        bare = np.clip(np.maximum(np.maximum(chip, .8*specks), n.bare), 0., 1.)
        ao = np.clip(1.-.42*np.clip(blur(n.h, 5./n.mm)-n.h, 0., 2.4)-.10*np.clip(blur(n.h, 26./n.mm)-n.h, 0., 4.), .16, 1.)
        fade = 1.+swing*n.noise(900.)+.012*n.noise(150., (3., 1.))+.010*n.noise(11., (6., 1.))
        value = n.tone*fade*(1.-.55*np.clip(n.dirt, 0., 1.)*grime)*(1.-.30*np.clip(stain, 0., 1.)*grime)
        col = np.asarray(base, np.float32)[None, None, :]*value[..., None]
        soil = np.array((.93, .98, 1.06), np.float32)
        col *= 1.+(1./soil-1.)*np.clip(stain+.5*n.dirt, 0., 1.)[..., None]*.6
        metal_tone = np.array((142., 146., 150.), np.float32)*(.92+.08*n.noise(6.))[..., None]
        col = col*(1.-bare[..., None])+metal_tone*bare[..., None]
        r = rough+n.rough+.022*n.noise(520.)+.016*n.noise(38.)+.10*np.clip(stain, 0., 1.)+.12*np.clip(n.dirt, 0., 1.)-.20*bare
        m = metal*(1.-.65*np.clip(stain+n.dirt, 0., 1.))+(.88-metal)*bare
        gy, gx = np.gradient(np.pad(n.h, 1, mode="wrap"), n.mm)
        gx, gy = gx[1:-1, 1:-1], gy[1:-1, 1:-1]
        z = 1./np.sqrt(1.+gx*gx+gy*gy)
        # (DirectX: green points down the sheet)
        nor = np.stack((-gx*z, -gy*z, z), -1)
        lo, hi = -9., 6.
        return dict(col=np.clip(col, 0, 255), nor=nor*127.5+127.5, ao=ao*255., rough=np.clip(r, 0., 1.)*255., metal=np.clip(m, 0., 1.)*255.,
                    height=np.clip((n.h-lo)/(hi-lo), 0., 1.)*255.)


def light(size):
    """Pressure hull and fairings: long clean strakes, one service line with the access panels, few frames shown."""
    s = Sheet(size, 4., 41)
    rows = [(60., []), (760., [(620., 0.), (1500., 110.), (2720., 0.)]), (1230., []), (2090., [(300., 0.), (2050., -120.), (3420., 0.)]),
            (2560., []), (3420., [(1180., 0.), (2500., 90.)])]
    joints = [[380., 2060.], [1120., 3000.], [640., 1960., 3560.], [240., 2460.], [980., 3300.], [1640., 3820.]]
    s.strakes(rows, joints, .020, (0, 3), ((0, 2060.), (2, 640.), (4, 3300.)))
    s.frames(joints, [(0, 2060.), (2, 640.), (2, 1960.), (4, 3300.)],
             [(2, 1, 660., 1940.), (3, -1, 2100., 3400.), (5, 1, 1660., 3800.), (0, 1, 400., 2040.)])
    # The service line: three doors in the narrow strakes, one intake grille, one rarely opened plate.
    s.hatch(1660., 1040., 520., 250., 30., "t", 2, False)
    s.hatch(2280., 1040., 300., 250., 30., "l", 1, False)
    s.hatch(740., 2325., 640., 260., 30., "b", 3, False, tone=-.012)
    s.louvres(1660., 2320., 420., 170., 5)
    s.hatch(3040., 2325., 270., 210., 24., "t", 1, True)
    s.hatch(2700., 420., 210., 210., 105., "t", 1, True)                # a round filler
    s.doubler(3300., 3760., 620., 190.)
    s.bead(3905., 1720., 3740.)
    s.bead(3905., 80., 1560.)
    # Tie-down points and drains, single and far apart
    for x, y in ((300., 1660.), (2760., 1500.), (1500., 3030.), (3700., 3000.), (1000., 330.)):
        d = np.hypot(s.off(s.x, x), s.off(s.y, y))
        s.h -= 2.4*(1.-soft(d, 11., 15.))
        s.h += 1.6*np.exp(-np.square((d-19.)/2.4))
        s.dirt += .55*(1.-soft(d, 9., 15.))+.2*np.exp(-np.square((d-16.)/3.))
    return s.finish((132.5, 136.8, 141.8), .660, .275)


def dark(size):
    """Armour and belly: broader plates, screwed instead of riveted, a cable tray and two grilles."""
    s = Sheet(size, 4., 77)
    rows = [(180., [(900., 0.), (2100., 140.)]), (1120., []), (1420., []), (2380., [(400., 0.), (1500., 150.), (2900., 0.)]), (3260., [])]
    joints = [[520., 1700., 3260.], [1040., 2380., 3760.], [300., 2020., 3480.], [1240., 2560.], [760., 2900.]]
    s.strakes(rows, joints, .034, (1, 2, 4), ((0, 1700.), (3, 2560.), (4, 2900.)))
    for i, x in ((0, 520.), (0, 1700.), (2, 2020.), (3, 1240.), (4, 2900.)):
        a = s.lines[i][int(x/s.mm)]
        b = s.lines[(i+1) % len(rows)][int(x/s.mm)]
        b += s.span*(b <= a)
        for side in (-1, 1):
            s.rivets(x+side*24., a+30., x+side*24., b-30., 118., 6.2, True, .42)
    for i, side, x0, x1 in ((3, 1, 1300., 2500.), (0, -1, 800., 2850.), (4, 1, 900., 2800.)):
        at = s.lines[i]
        for x in np.arange(x0, x1, 122.):
            s.fastener(x, at[int(x/s.mm) % size]+side*24., 6.2, True, .42)
    # The tray lies in the narrow strake, under lids that can be lifted out one by one.
    s.channel(1270., 236., 5.)
    for c, w in ((520., 860.), (1710., 1180.), (3070., 1220.)):
        d = s.box(c, 1270., w, 178., 16.)
        s.h += 5.6*(1.-soft(d, -3.4, .3))
        s.dirt += .25*np.exp(-np.square((d-2.)/2.6))
        for t in (-.5, .5):
            s.latch(c+t*(w-130.), 1270., True)
        for k in range(1, int(w/300.)):
            groove = np.abs(s.off(s.x, c-w/2.+k*w/int(w/300.)))
            s.h -= 1.1*(1.-soft(groove, 1., 4.))*(1.-soft(d, -16., -12.))
    s.hatch(2600., 1980., 560., 420., 34., "l", 2, False, tone=.012)
    s.hatch(2230., 2840., 340., 260., 28., "t", 1, True)
    s.louvres(1120., 660., 520., 250., 6)
    s.louvres(3440., 2830., 230., 420., 7)
    s.doubler(900., 3610., 240., 560., 1.9, 26., 74.)
    for x, y in ((3300., 1800.), (420., 2700.), (2100., 3800.)):
        d = s.box(x, y, 120., 44., 22.)
        s.h -= 6.*(1.-soft(d, -8., 0.))
        s.h += 5.4*(1.-soft(np.abs(np.broadcast_to(s.off(s.y, y), s.h.shape)), 5., 9.))*(1.-soft(d, -4., -1.))
        s.dirt += .3*(1.-soft(d, -9., 2.))
    return s.finish((64.8, 69.4, 75.6), .625, .535, streak=1.2, chips=.7, swing=.045)


def trim(size):
    """What shows in recesses and between plates: ribbed pressings, a pipe run, a grille, covers with real gaps. 2 m square."""
    s = Sheet(size, 2., 105)
    dark_tone = np.zeros_like(s.h)

    def band(y0, y1):
        return (soft(np.broadcast_to(s.y, s.h.shape), y0, y0+2.)*(1.-soft(np.broadcast_to(s.y, s.h.shape), y1-2., y1)))

    def edges(*ys):
        for y in ys:
            s.gap(np.broadcast_to(s.off(s.y, y), s.h.shape), 4., 3., 4.)

    # 0-330 covers with rounded corners in a frame, one of them left off
    edges(0., 330., 620., 980., 1330., 1660.)
    s.long, s.cross = np.abs(s.off(s.y, 0.))+0.*s.x, np.full_like(s.h, 400.)
    for c, w in ((330., 560.), (930., 520.), (1560., 620.)):
        d = s.box(c, 165., w, 236., 22.)
        s.gap(d, 3., 2.6, 3.)
        s.h += 2.4*(1.-soft(d, -7., -1.))
        for sx in (-1, 1):
            s.rivets(c-w/2.+22., 165.+sx*96., c+w/2.-22., 165.+sx*96., 150., 5.2, True, .4)
    # 330-620 ribbed pressing
    b = band(352., 598.)
    rib = np.cos((s.x/62.5)*2.*np.pi)
    ends = 1.-soft(np.abs(np.broadcast_to(s.off(s.y, 475.), s.h.shape)), 86., 118.)
    s.h += (5.2*soft(np.broadcast_to(rib, s.h.shape), -.35, .75)*ends*b).astype(np.float32)
    s.dirt += (.20*(1.-soft(np.broadcast_to(rib, s.h.shape), -.8, -.1))*ends*b).astype(np.float32)
    # 620-980 open bay: three pipes and a flat loom on brackets
    tray = band(645., 955.)
    s.h -= 26.*tray
    dark_tone += .62*tray
    s.dirt += .12*tray
    for y, r, tone in ((705., 24., .10), (772., 32., .22), (842., 17., .02), (893., 17., .02)):
        a = np.broadcast_to(s.off(s.y, y), s.h.shape)
        up = np.sqrt(np.maximum(0., 1.-np.square(a/r)))
        s.h = np.maximum(s.h, np.where(np.abs(a) < r, -27.+1.05*r*up, -99.)).astype(np.float32)
        dark_tone -= tone*(np.abs(a) < r)*1.6
        joint = np.abs(s.off(s.x, 420.+11.*r))
        s.h += 3.4*(1.-soft(np.broadcast_to(joint, s.h.shape), 15., 17.))*(np.abs(a) < r*.96)
        s.dirt += .5*np.exp(-np.square((np.broadcast_to(joint, s.h.shape)-17.)/1.8))*(np.abs(a) < r)
    for x in (250., 750., 1250., 1750.):
        d = np.maximum(np.abs(np.broadcast_to(s.off(s.x, x), s.h.shape))-19., np.abs(np.broadcast_to(s.off(s.y, 800.), s.h.shape))-162.)
        on = 1.-soft(d, -3., 0.)
        s.h = np.maximum(s.h, on*8.-(1.-on)*99.).astype(np.float32)
        dark_tone = dark_tone*(1.-on)+.05*on
        for sy in (-1, 1):
            s.fastener(x, 800.+sy*146., 6., True, .5)
    # 980-1330 quiet doors
    for c, w in ((420., 760.), (1200., 720.), (1780., 360.)):
        s.hatch(c, 1155., w, 262., 24., "t" if w > 500. else "l", 2 if w > 500. else 1, False)
    # 1330-1660 grille: small slots in rows, like a radiator screen
    g = band(1360., 1630.)
    for c, w in ((500., 900.), (1500., 900.)):
        d = s.box(c, 1495., w, 262., 18.)
        on = 1.-soft(d, -10., -6.)
        u = np.abs((s.x/30.) % 1.-.5)*30.
        v = np.abs(((s.y-1495.)/62. + .5*(np.floor(s.x/30.) % 2)) % 1.-.5)*62.
        hole = np.maximum(u-8., v-21.)
        hole = 1.-soft(np.where((u > 8.-7.) & (v > 21.-7.), np.hypot(np.maximum(u-1., 0.), np.maximum(v-14., 0.))-7., hole), -1.4, .3)
        s.h -= (9.*hole*on+1.5*on).astype(np.float32)
        s.dirt += (.85*hole*on).astype(np.float32)
        dark_tone += (.45*hole*on).astype(np.float32)
        s.plain = np.maximum(s.plain, 1.-soft(d, -8., -4.)).astype(np.float32)
        s.gap(d, 2.6, 2., 2.6)
    # 1660-2000 a plain strake with one rivet line and one doubler
    s.rivets(0., 1690., 2000., 1690., 50., 3.6)
    s.rivets(0., 1970., 2000., 1970., 50., 3.6)
    s.doubler(640., 1830., 520., 170., 2., 20., 60.)
    s.gap(np.where(np.abs(np.broadcast_to(s.off(s.y, 1830.), s.h.shape)) < 168., np.broadcast_to(s.off(s.x, 1340.), s.h.shape), 1.e3).astype(np.float32))
    s.tone -= np.clip(dark_tone, -.25, .8)
    s.tone = np.clip(s.tone, .16, 1.3)
    return s.finish((82., 87.4, 94.), .635, .56, streak=.8, chips=.55, dents=.6, swing=.035)


SETS = {"light": ("sc_hull_panel_light_4k", light), "dark": ("sc_hull_panel_dark_4k", dark), "trim": ("sc_hull_greeble_trim_4k", trim)}


def save(out, name, maps):
    out.mkdir(parents=True, exist_ok=True)
    split = out/"ue_split"
    split.mkdir(exist_ok=True)
    u8 = {k: np.clip(v+.5, 0, 255).astype(np.uint8) for k, v in maps.items()}
    Image.fromarray(u8["col"]).save(out/f"{name}_col.png", compress_level=6)
    Image.fromarray(u8["nor"]).save(out/f"{name}_nor.png", compress_level=6)
    Image.fromarray(np.dstack((u8["ao"], u8["rough"], u8["metal"]))).save(out/f"{name}_orm.png", compress_level=6)
    Image.fromarray(u8["height"]).save(out/f"{name}_height.png", compress_level=6)
    for k in ("ao", "rough", "metal"):
        Image.fromarray(u8[k]).save(split/f"{name}_{k}.png", compress_level=6)
    return {k: [round(float(v.reshape(-1, v.shape[2] if v.ndim == 3 else 1).mean()), 1), round(float(v.std()), 1)] for k, v in u8.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--size", type=int, default=4096)
    ap.add_argument("--only", default="light,dark,trim")
    a = ap.parse_args()
    for k in a.only.split(","):
        name, make = SETS[k]
        print(name, json.dumps(save(a.out, name, make(a.size))), flush=True)


if __name__ == "__main__":
    main()
