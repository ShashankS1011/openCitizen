"""Quiet edge rails for pavements that end above a lower yard: one 2.8 m module in the manner of each quarter.

A module carries its posts at a quarter and three quarters of its length and its rails right to both ends, so any number of
them makes one unbroken line. Its upper and one lower rail stop whoever walks into them. The ornate roadside guards of the quarters stand between them now and then: two make one module.
"""
from __future__ import annotations

import hashlib
import json
import math

import numpy as np

from ...urban_blocks import kit

RECESS, IRON, RIB, SLATE, BLUE, CHALK, TRIM, TITAN = range(8)
RUST, PAINT, WARM, GUNSHIP, AMBER, BRONZE, BRASS, TEAK, OLIVE = 10, 11, 12, 13, 19, 20, 21, 23, 37
ROSE, JADE, FROST, LAMP = 42, 45, 46, 29
LONG, POSTS = 2.8, (-.7, .7)
FOLDER = "/Game/Art/Modular/MeridianMends"


def foot(m, x, mat):
    """A plate with four bolts; its skirt goes 25 cm into the ground, for pavements that slope."""
    m.box(x, 0, -.115, .15, .13, .27, RECESS); m.box(x, 0, .022, .20, .17, .028, mat, cut=.012)
    for a in (-1, 1):
        for b in (-1, 1): m.drum(x+.078*a, .062*b, .042, .011, .011, .016, TITAN, 6)


def post(m, x, w0, w1, d0, d1, high, mat):
    """An upright that narrows towards its head."""
    m.loft([[(x-w/2, -d/2, z), (x+w/2, -d/2, z), (x+w/2, d/2, z), (x-w/2, d/2, z)] for w, d, z in ((w0, d0, .03), (w0*.8+w1*.2, d0*.9+d1*.1, .3), (w1, d1, high))], mat)


def line(m, z, r, mat, y=0., n=8, solid=False): m.beam((-LONG/2, y, z), (LONG/2, y, z), 2*r, mat, n=n, solid=solid)


def wharf(m):                                             # three rods between plain double posts
    for x in POSTS:
        foot(m, x, GUNSHIP); post(m, x-.024, .016, .014, .10, .06, .97, GUNSHIP); post(m, x+.024, .016, .014, .10, .06, .97, GUNSHIP)
        m.box(x, 0, .965, .07, .07, .03, GUNSHIP)
    line(m, 1.02, .026, GUNSHIP, n=10, solid=True)
    for z in (.2, .42, .64): line(m, z, .009, GUNSHIP, n=6, solid=z == .42)


def garden(m):                                            # a light mesh in a flat frame, all of one dull bronze
    for x in POSTS: foot(m, x, BRONZE); post(m, x, .05, .04, .07, .055, .99, BRONZE)
    m.box(0, 0, 1.015, LONG, .075, .026, BRONZE, cut=.008, solid=True); m.box(0, 0, .15, LONG, .03, .03, BRONZE, solid=True); m.box(0, 0, .90, LONG, .03, .022, BRONZE)
    low, high, k = .165, .889, 20; w = LONG/k; rise = high-low
    for i in range(-5, k):                                # wires both ways; what leaves the module goes on in the next one
        for a, b, y in ((i*w, (i+5)*w, .005), ((i+5)*w, i*w, -.005)):
            t0, t1 = 0., 1.
            for q in (0., LONG):                          # cut at both ends
                if (a-q)*(b-q) < 0:
                    t = (q-a)/(b-a)
                    if (a < q) == (q == 0.): t0 = max(t0, t)
                    else: t1 = min(t1, t)
            if max(a, b) <= 0 or min(a, b) >= LONG or t1-t0 < .05: continue
            f = lambda t: (a+(b-a)*t-LONG/2, y, low+rise*t); m.beam(f(t0), f(t1), .0075, BRONZE, n=4)


def pearl(m):                                             # a frosted pane between slim posts
    for x in POSTS: foot(m, x, TITAN); post(m, x, .03, .026, .10, .07, .99, TITAN)
    m.box(0, 0, 1.012, LONG, .06, .03, TITAN, cut=.008, solid=True); m.box(0, 0, .17, LONG, .035, .02, TITAN, solid=True)
    for a, b in ((-1.4, -.725), (-.675, .675), (.725, 1.4)): m.box((a+b)/2, 0, .515, b-a-.012 if b-a > 1 else b-a, .014, .65, FROST)


def dusk(m):
    for x in POSTS:
        foot(m, x, RIB); post(m, x, .055, .034, .085, .06, .98, BLUE); m.box(x, 0, .55, .058, .012, .20, BRONZE)
    m.box(0, 0, 1.015, LONG, .062, .04, SLATE, solid=True); m.box(0, 0, .989, LONG*.5-.08, .012, .010, ROSE)
    for z in (.18, .50): line(m, z, .012, BRONZE, n=6, solid=z == .50)
    for a, b in ((-1.4, -.7), (-.7, 0.), (0., .7), (.7, 1.4)):
        up = round((a+1.4)/.7) % 2 == 0; m.beam((a, 0, .18 if up else .50), (b, 0, .50 if up else .18), .014, TITAN, n=5)


RISES = (0., .015, .03, .045, .06, .08, .10, .125, .15)


RAILS = dict(wharf=wharf, garden=garden, pearl=pearl, dusk=dusk)


def end(m, name):
    """One upright that closes a rail at its end or beside a step in the pavement."""
    mat = dict(wharf=GUNSHIP, garden=BRONZE, pearl=TITAN, dusk=BLUE)[name]
    foot(m, 0, mat); post(m, 0, .062, .052, .10, .075, 1.03, mat); m.box(0, 0, 1.04, .064, .085, .022, mat, cut=.006, solid=True)
    m.box(0, 0, .52, .05, .06, .96, RECESS, solid=True)


def shear(m, rise):
    """Raise every point by its place along the rail; uprights stay upright."""
    if not rise: return
    flat = m.mesh.triangles

    def steep():
        out = {}
        for k, t in flat().items():
            t = np.array(t, dtype=float); t[..., 2] += rise*t[..., 0]; out[k] = t
        return out
    m.mesh.triangles = steep


def export(folder):
    folder.mkdir(parents=True, exist_ok=True); parts = []
    for name, make in sorted(RAILS.items()):
      for rise in RISES:                                  # along a slope the rails follow the ground and the posts stay upright
        m = kit.studio(); make(m); key = "ub49_edgerail_"+name+("" if not rise else f"_r{round(rise*1000):03d}"); shear(m, rise)
        r = kit.export(m, key, folder); r["path"] = f"{FOLDER}/SM_{key}.SM_{key}"; parts.append(r)
    for name in sorted(RAILS):
        m = kit.studio(); end(m, name); key = f"ub49_edgerail_{name}_end"
        r = kit.export(m, key, folder); r["path"] = f"{FOLDER}/SM_{key}.SM_{key}"; parts.append(r)
    (folder/"meridian_mends.json").write_text(json.dumps(dict(schema="meridian_mends_kit_v1", folder=FOLDER, parts=parts), indent=1)); return parts
