"""Garden courts for the city's rim: the ground of a plot between low rows of houses, or a plot that is mostly garden.
One part per plot size, pivot in the middle, x along the front, -y the street side; z = 0 is the floor the houses stand on.
A stone kerb goes 1.7 m down, so that no plate hangs in the air where the land falls away."""
from __future__ import annotations

import math
import random

from . import AMBER_L, BRONZE, CHALK, CONCRETE, GRATE, GREEN, LANTERN, RUST, SLATE, TEAL, TITAN, WHITE_L


def bed(m, x0, x1, y0, y1, r):
    """A raised bed: stone edge, planting that is not flat, a few round shrubs."""
    w, d, x, y = x1-x0, y1-y0, (x0+x1)/2, (y0+y1)/2
    if w < 1 or d < .9:
        return
    for s in (-1, 1):
        m.box(x, y+s*(d/2-.09), .19, w, .18, .38, CONCRETE, solid=True, cut=.03); m.box(x+s*(w/2-.09), y, .19, .18, d-.3, .38, CONCRETE, solid=True, cut=.03)
    n, k = max(2, round(w/1.3)), max(2, round(d/1.1)); h = [[.3+.16*r.random()*(0 < i < n and 0 < j < k) for j in range(k+1)] for i in range(n+1)]; P = lambda i, j: (x0+.16+(w-.32)*i/n, y0+.16+(d-.32)*j/k, h[i][j])
    for i in range(n):
        for j in range(k): m.face([P(i, j), P(i+1, j), P(i+1, j+1), P(i, j+1)], 33 if (i*3+j) % 4 == 0 else GREEN)
    for _ in range(int(w*d/3.2)):
        a, b, q = r.uniform(x0+.5, x1-.5), r.uniform(y0+.45, y1-.45), r.uniform(.22, .42); m.drum(a, b, .38+q*.6, q*1.15, q, q*1.3, GREEN, 7)


def pergola(m, x, y, w, d, r):
    for a in (-1, 1):
        for b in (-1, 1): m.beam((x+a*w/2, y+b*d/2, 0), (x+a*w/2, y+b*d/2, 2.7), .13, BRONZE, n=8, solid=True); m.drum(x+a*w/2, y+b*d/2, .1, .16, .16, .2, CONCRETE, 8)
    for b in (-1, 1): m.box(x, y+b*d/2, 2.76, w+.9, .1, .16, BRONZE, cut=.02)
    n = int(w/.42)
    for i in range(n+1): m.box(x-w/2+i*w/n, y, 2.89, .07, d+1.0, .11, CHALK if i % 5 else TEAL)
    for i in range(n):                                                                        # leaves have taken half the slats
        if r.random() < .55: m.box(x-w/2+(i+.5)*w/n, y+r.uniform(-.25, .25)*d, 2.98, .5, r.uniform(.5, .9)*d*.6, .13, GREEN, cut=.05)
    for b in (-1, 1):
        m.box(x, y+b*(d/2-.42), .45, w-.9, .42, .07, RUST, cut=.02, solid=True)
        for a in (-.36, .36): m.box(x+a*w, y+b*(d/2-.42), .21, .09, .36, .42, SLATE, solid=True)
    m.drum(x, y, .37, .42, .36, .74, CONCRETE, 12, True); m.drum(x, y, .75, .5, .5, .05, SLATE, 12)
    m.box(x, y, 2.62, .5, .12, .09, LANTERN)


def lamp(m, x, y):
    m.drum(x, y, .4, .075, .06, .8, SLATE, 8, True); m.drum(x, y, .86, .1, .1, .13, LANTERN, 8); m.drum(x, y, .95, .13, .1, .05, BRONZE, 8)


def court(m, W, T, garden=False, park=False):
    r = random.Random(int(W*100+T*7+garden)); hw, hd = W/2, T/2
    m.box(0, 0, -.42, W-.5, T-.5, .8, CONCRETE, solid=True)                                    # the floor
    for s in (-1, 1):                                                                         # the kerb and its wall below
        m.box(0, s*(hd-.2), -.83, W, .4, 1.74, CONCRETE, solid=True, cut=.04); m.box(s*(hw-.2), 0, -.83, .4, T-.8, 1.74, CONCRETE, solid=True, cut=.04)
    y0 = -(hd-9.4) if T >= 19 else 0.; y1 = hd-1. if garden else hd-9.4                        # the open middle between the rows
    if park: y0, y1 = -(hd-1.), hd-1.
    if y1-y0 < 3.2: y0, y1 = -1.7, 1.7
    mid = (y0+y1)/2
    n = int((W-2)/1.45)
    for i in range(n): m.box(-W/2+1+(i+.5)*(W-2)/n, mid+.03*math.sin(i*2.3), .005, (W-2)/n-.07, 1.5, .05, CHALK if i % 4 else GRATE, cut=.01)      # the long path
    xs = [-W*.27, W*.27]
    for x in xs:
        k = max(2, int((y1-y0)/1.2))
        for j in range(k):
            y = y0+(j+.5)*(y1-y0)/k
            if abs(y-mid) > 1.2: m.box(x, y, .005, 1.25, (y1-y0)/k-.07, .05, CHALK, cut=.01)
    pw = 4.6 if y1-y0 > 4 else 3.4; pd = min(3.4, y1-y0-.2)
    pergola(m, 0, mid, pw, pd, r)
    cuts = [-hw+1., xs[0]-.8, xs[0]+.8, -pw/2-.7, pw/2+.7, xs[1]-.8, xs[1]+.8, hw-1.]
    for a, b in zip(cuts[::2], cuts[1::2]):
        if b-a < 1: continue
        for u, v in ((y0+.2, mid-.95), (mid+.95, y1-.2)): bed(m, a, b, u, v, r)
    for x in xs: lamp(m, x-.85, mid+.85); lamp(m, x+.85, mid-.85)
    if garden:                                                                                 # a tank, a frame for young plants and a low wall to the lane
        m.drum(hw-2.2, y1-1.5, .95, .95, .95, 1.8, TEAL, 14, True); m.drum(hw-2.2, y1-1.5, 1.9, .98, .5, .22, TITAN, 14); m.beam((hw-2.2, y1-2.5, .3), (hw-4.6, y1-2.5, .3), .07, SLATE)
        for i in range(3): m.box(-hw+3+i*2.3, y1-1.3, .35, 2.1, 1.1, .6, CHALK, solid=True, cut=.03); m.box(-hw+3+i*2.3, y1-1.3, .68, 1.95, .95, .05, GREEN)


def build(name):
    from ...urban_blocks import kit
    kind, size = name.split('_')[1:]; W, T = map(int, size.split('x')); m = kit.studio()
    if kind == 'pitch':
        from .yards import pitch
        pitch(m, float(W), float(T))
    else: court(m, W, T, kind == 'garden', kind == 'park')
    return m
