"""What the land round Port Meridian needs and the city does not have: a long glasshouse, a rig that waters a circle, a water tower, a relay mast,
and the studs and posts of the main roads. Metres, x along the part, z up, z = 0 is the ground; feet go below it, because fields are not level."""
from __future__ import annotations

import json
import math

from ...urban_blocks import kit

RECESS, IRON, RIB, SLATE, BLUE, CHALK, TRIM, TITAN = range(8)
AERO, RUST, PAINT, GUNSHIP, LIGHT, TEAL, AMBERP, BRONZE = 9, 10, 11, 13, 16, 17, 19, 20
WHITE_L, CYAN_L, LANTERN, AMBER_L, RED_L, CLEAR, GREEN, OLIVE = 26, 27, 28, 29, 30, 31, 36, 37
ROSE, FROST, CURTAIN, CONCRETE, GRATE = 42, 46, 48, 51, 52
FOLDER = "/Game/Art/Modular/EdgeWorks"
SPAN = 40.


def path(m, pts, w, mat, n=6, solid=False):
    for a, b in zip(pts, pts[1:]): m.beam(a, b, w, mat, n=n, solid=solid)


# ---------------------------------------------------------------- glasshouse, 36 x 9.6 m
L, W, WALL, RISE, BAY = 36., 9.6, 1.9, 2.9, 3.


def hoop(x, k=10, off=0.):
    """The arch of one rib: up the wall, over the vault, down again."""
    out = [(x, -W/2+off, .5)]
    for i in range(k+1):
        t = math.pi*i/k; out.append((x, -(W/2-off)*math.cos(t), WALL+(RISE-off)*math.sin(t)**.9))
    return out+[(x, W/2-off, .5)]


def glasshouse(m):
    for y in (-W/2, W/2):                                  # a low wall with a sill and a gutter pipe on it
        m.box(0, y, -.05, L, .28, 1.1, CONCRETE, solid=True, cut=.03); m.box(0, y, .53, L+.1, .36, .07, SLATE, cut=.02)
        m.beam((-L/2, y*1.055, 1.84), (L/2, y*1.055, 1.84), .15, RIB, n=8)
        for i in range(-2, 3): m.beam((i*7.5+1.5, y*1.055, 1.84), (i*7.5+1.5, y*1.055, .1), .09, RIB, n=6)
    for x in (-L/2, L/2):
        for s in (-1, 1): m.box(x, s*3.02, -.05, .28, 3.55, 1.1, CONCRETE, solid=True, cut=.03)
    n = int(L/BAY); arch = hoop(0.)
    for i in range(n+1):
        x = -L/2+i*BAY; path(m, hoop(x), .13 if i in (0, n) or i % 3 == 0 else .085, CHALK if i in (0, n) else TITAN, n=4)
    for j in (2, 4, 6, 8, 10): m.beam((-L/2, arch[j][1], arch[j][2]), (L/2, arch[j][1], arch[j][2]), .06, TITAN, n=4)
    m.box(0, 0, WALL+RISE+.04, L+.3, .5, .1, CHALK, cut=.03)                                                    # the ridge walk
    inner = hoop(0., off=.05)
    for i in range(n):                                     # part of the panes are dark coated glass, the rest is open to the separate clear glass
        x0, x1 = -L/2+i*BAY+.07, -L/2+(i+1)*BAY-.07
        for j in ((4, 5) if i % 3 else (7,)) + ((7, 8) if i % 4 == 1 else ()):
            a, b = inner[j], inner[j+1]; q = [(x0, a[1], a[2]), (x1, a[1], a[2]), (x1, b[1], b[2]), (x0, b[1], b[2])]; m.face(q, CURTAIN); m.face(q[::-1], CURTAIN)
    for i in (2, 6, 9):                                    # vents that stand open along the ridge
        x = -L/2+(i+.5)*BAY; m.beam((x-1.35, .3, WALL+RISE+.02), (x-1.35, 2.1, WALL+RISE+.34), .06, TITAN); m.beam((x+1.35, .3, WALL+RISE+.02), (x+1.35, 2.1, WALL+RISE+.34), .06, TITAN)
        q = [(x-1.35, .3, WALL+RISE+.05), (x+1.35, .3, WALL+RISE+.05), (x+1.35, 2.1, WALL+RISE+.37), (x-1.35, 2.1, WALL+RISE+.37)]; m.face(q, CURTAIN); m.face(q[::-1], CURTAIN)
    for s in (-1, 1):                                      # ends: a frame with a sliding door
        x = s*L/2
        for y in (-3., -1.25, 1.25, 3.): m.beam((x, y, .5), (x, y, WALL+RISE*math.sin(math.acos(min(1, abs(y)/(W/2))))**.9), .08, TITAN)
        m.beam((x, -W/2, 2.55), (x, W/2, 2.55), .09, TITAN); m.box(x+s*.09, .55*s, 1.25, .07, 1.35, 2.45, SLATE, cut=.03, solid=True); m.box(x+s*.14, .55*s, 1.55, .03, .8, .9, CURTAIN); m.box(x+s*.12, 0, 2.62, .14, 3., .12, RIB)
        m.box(x+s*.2, 1.75, 2.2, .12, .22, .3, GUNSHIP); m.box(x+s*.27, 1.75, 2.1, .03, .14, .08, LANTERN)
    m.box(0, 0, -.02, L-.4, 1.3, .1, GRATE, solid=True)                                                        # the walk between the beds
    for k, y in enumerate((-3.55, -1.65, 1.65, 3.55)):
        m.box(0, y, .33, L-1.6, 1.25, .75, RIB, cut=.03, solid=True); m.box(0, y, .70, L-1.8, 1.08, .06, RECESS)
        sec = []; count = 26
        for i in range(count+1):                           # a full row of leaves, uneven as plants are
            x = -(L-2.)/2+(L-2.)*i/count; h = .42+.16*math.sin(i*1.9+k*2.1)+.10*math.sin(i*4.3+k)+(.55 if k in (0, 3) else .0); w = .50+.07*math.sin(i*2.7+k*1.3)
            sec.append([(x, y+w*math.cos(t), .72+h*max(0., math.sin(t))**.7) for t in (math.pi*v/6 for v in range(7))])
        m.loft(sec, GREEN)
        m.beam((-L/2+1, y, 3.0), (L/2-1, y, 3.0), .07, TITAN)
        for i in range(6): x = -15+6*i; m.box(x, y, 2.93, 4.2, .16, .06, ROSE); m.beam((x, y, 3.), (x, y, 3.55), .02, IRON)


def glasshouse_glass(m):
    n = int(L/BAY); inner = hoop(0., off=.03)
    for i in range(n):
        x0, x1 = -L/2+i*BAY+.05, -L/2+(i+1)*BAY-.05; dark = set((4, 5) if i % 3 else (7,)) | set((7, 8) if i % 4 == 1 else ())
        for j in range(len(inner)-1):
            if j in dark: continue
            a, b = inner[j], inner[j+1]
            if j == 0: a = (a[0], a[1], .56)
            if j == len(inner)-2: b = (b[0], b[1], .56)
            m.face([(x0, a[1], a[2]), (x1, a[1], a[2]), (x1, b[1], b[2]), (x0, b[1], b[2])], CLEAR)
    for s in (-1, 1):
        x = s*L/2; ys = [-W/2+.1, -3., -1.25, 1.25, 3., W/2-.1]; top = lambda y: WALL+RISE*max(0., math.sin(math.acos(min(1, abs(y)/(W/2)))))**.9
        for a, b in zip(ys, ys[1:]): m.face([(x, a, 2.6 if a == -1.25 else .56), (x, b, 2.6 if a == -1.25 else .56), (x, b, max(top(b)-.05, 1.)), (x, a, max(top(a)-.05, 1.))], CLEAR)


# ---------------------------------------------------------------- the rig: a pivot and spans of 40 m that walk round it
def bow(x): return 3.75+.55*(1-(2*x/SPAN)**2)


def tower_leg(m, x):
    """Two legs, two wheels that run across the pipe, a motor on each."""
    for s in (-1, 1):
        m.beam((x, 0, 3.75), (x, s*1.9, .8), .11, TITAN, n=6); m.beam((x, s*.85, 2.35), (x, -s*1.75, .82), .05, TITAN)
        w = m.section(x, s*1.9, .62); w.drum(0, 0, 0, .66, .66, .30, IRON, 20); w.drum(0, 0, 0, .40, .40, .33, CHALK, 14); w.drum(0, 0, 0, .14, .14, .44, RIB, 10)
        for k in range(12): t = k*math.tau/12; w.box(.66*math.cos(t), .66*math.sin(t), 0, .07, .07, .3, IRON)
        m.box(x+.32, s*1.55, .86, .26, .5, .3, AMBERP, cut=.03)
    m.beam((x, -1.9, .84), (x, 1.9, .84), .12, TITAN, n=6, solid=True); m.box(x, 0, 1.25, .36, .3, .5, GUNSHIP, cut=.03)


def span(m, end=False):
    k = 16; xs = [-SPAN/2+SPAN*i/k for i in range(k+1)]
    path(m, [(x, 0, bow(x)) for x in xs], .17, CHALK, n=8)
    low = [(x, s, bow(x)-1.05) for s in (-.42, .42) for x in xs[1:-1]]
    for s in (-.42, .42):
        p = [(xs[0], 0, bow(xs[0]))]+[(x, s, bow(x)-1.05*min(1, i/2, (k-i)/2)) for i, x in enumerate(xs) if 0 < i < k]+[(xs[-1], 0, bow(xs[-1]))]; path(m, p, .035, TITAN, n=4)
        for i in range(1, k): a = p[i]; m.beam((xs[i], 0, bow(xs[i])), a, .045, TITAN); m.beam((xs[i-1], 0, bow(xs[i-1])), a, .028, TITAN)
    for i in range(1, k, 2): m.beam((xs[i], -.42, bow(xs[i])-1.05), (xs[i], .42, bow(xs[i])-1.05), .04, TITAN)
    for i in range(20):                                    # hoses with a nozzle just over the crop
        x = -SPAN/2+1+2*i; s = .3 if i % 2 else -.3; m.cable([(x, 0, bow(x)+.08), (x, s*.6, bow(x)+.16), (x, s, bow(x)-.2), (x, s, 1.45)], .028, RECESS, n=5, caps=False); m.drum(x, s, 1.40, .05, .05, .12, TEAL, 8)
    tower_leg(m, SPAN/2)
    if end:
        path(m, [(SPAN/2, 0, 3.75), (SPAN/2+3.5, 0, 3.68), (SPAN/2+7, 0, 3.5)], .11, CHALK, n=6); m.beam((SPAN/2, 0, 4.7), (SPAN/2+6.5, 0, 3.56), .02, TITAN); m.beam((SPAN/2, 0, 3.75), (SPAN/2, 0, 4.7), .07, TITAN); m.box(SPAN/2, 0, 4.78, .12, .12, .14, AMBER_L); m.drum(SPAN/2+7, 0, 3.42, .09, .09, .22, TEAL, 8)


def rig_span(m): span(m)


def rig_end(m): span(m, True)


def rig_pivot(m):
    m.drum(0, 0, -.2, 2.1, 2.1, .7, CONCRETE, 24, solid=True)
    for a in range(4):
        t = math.pi/4+a*math.pi/2; c, s = math.cos(t), math.sin(t); m.beam((1.55*c, 1.55*s, .12), (.28*c, .28*s, 3.7), .12, TITAN, n=6, solid=True)
        u = t+math.pi/2; d, e = math.cos(u), math.sin(u)
        for z in (1.1, 2.2): q = 1.55-1.27*z/3.6; m.beam((q*c, q*s, z), (q*d, q*e, z), .06, TITAN)
    m.drum(0, 0, 2.0, .16, .16, 3.8, CHALK, 12, solid=True); m.drum(0, 0, 3.75, .34, .34, .36, RIB, 16); m.drum(0, 0, 4.05, .2, .2, .3, BLUE, 12)
    m.box(1.2, -1.15, 1.05, .5, .7, 1.3, BLUE, cut=.04, solid=True); m.box(1.46, -1.15, 1.3, .03, .4, .3, CYAN_L); m.cable([(1.2, -1.15, 1.7), (.8, -.7, 2.1), (.2, -.1, 2.6)], .05, RECESS)


# ---------------------------------------------------------------- water tower, 25 m
def water_tower(m):
    m.drum(0, 0, -.35, 3.9, 3.9, 1.1, CONCRETE, 28, solid=True)
    for a in range(3):                                     # three blades lean together and carry the bowl
        t = a*math.tau/3+.5; c, s = math.cos(t), math.sin(t); secs = []
        for r, z, w, d in ((3.35, .1, 1.05, .52), (2.05, 6., .8, .44), (1.35, 12., .72, .42), (2.3, 17.2, 1.15, .48)): secs.append([(r*c+u*d/2*c-v*w/2*s, r*s+u*d/2*s+v*w/2*c, z) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        m.loft(secs, CHALK, solid=True)
    m.drum(0, 0, 8.7, .62, .62, 17.2, SLATE, 16, solid=True)                                                    # the riser with its ladder
    for i in range(38): m.beam((.72, -.22, 1.2+.4*i), (.72, .22, 1.2+.4*i), .03, RIB)
    for y in (-.22, .22): m.beam((.72, y, .8), (.72, y, 16.4), .04, RIB)
    for z in (5.8, 11.8): m.ring(0, 0, z, 2.0 if z < 9 else 1.5, 2.0 if z < 9 else 1.5, .12, .22, RIB, segments=24)
    prof = [(1.1, 16.6), (2.6, 17.1), (3.9, 18.2), (4.45, 19.5), (4.5, 20.4), (4.1, 21.5), (2.9, 22.4), (1.2, 22.9), (.5, 23.)]
    m.lathe([(z, q) for q, z in prof], CHALK, n=40); m.solid(0, 0, 19.8, 6.4, 6.4, 5.6)
    for z, r in ((19.55, 4.50), (20.3, 4.53)): m.ring(0, 0, z, r, r, .06, .10, BRONZE, segments=40)
    m.ring(0, 0, 19.92, 4.51, 4.51, .03, .20, CYAN_L, segments=40)
    m.ring(0, 0, 17.15, 4.9, 4.9, 1.0, .1, GRATE, segments=32, solid=True); m.ring(0, 0, 18.2, 4.88, 4.88, .05, .06, TITAN, segments=32); m.ring(0, 0, 17.7, 4.88, 4.88, .03, .04, TITAN, segments=32)
    for i in range(16):
        t = i*math.tau/16; c, s = math.cos(t), math.sin(t); m.beam((4.86*c, 4.86*s, 17.15), (4.86*c, 4.86*s, 18.2), .045, TITAN)
        if i % 2 == 0: m.beam((4.6*c, 4.6*s, 17.1), (2.7*c, 2.7*s, 16.5), .08, RIB)
    m.beam((0, 0, 23.), (0, 0, 25.2), .09, TITAN); m.drum(0, 0, 25.25, .1, .1, .18, RED_L, 10); m.beam((-.5, 0, 24.2), (.5, 0, 24.2), .035, TITAN)
    m.box(2.6, -2.6, 1., 1.2, .8, 1.5, GUNSHIP, cut=.05, solid=True); m.beam((2.1, -2.1, .8), (.4, -.4, .8), .22, RIB, n=10)


# ---------------------------------------------------------------- relay mast, 22 m: power goes from ring to ring without a wire
def relay_mast(m):
    m.box(0, 0, -.35, 1.7, 1.7, 1.2, CONCRETE, solid=True, cut=.2)
    hexa = lambda r, z: [(r*math.cos(k*math.pi/3), r*math.sin(k*math.pi/3), z) for k in range(6)]
    m.loft([hexa(.52, .2), hexa(.44, 2.2), hexa(.27, 11.), hexa(.17, 18.3)], CHALK, solid=True); m.drum(0, 0, 2.35, .50, .50, .16, BRONZE, 6); m.drum(0, 0, 11., .33, .33, .14, BRONZE, 6)
    for s in (-1, 1): m.cable([(0, s*.17, 17.4), (0, s*.75, 18.0), (0, s*1.36, 18.9), (0, s*1.52, 20.2)], .10, CHALK, n=6)
    if True:
        m = m.moved(0, 0, 20.2); turn = [(0, 1.5*math.cos(k*math.tau/28), 1.5*math.sin(k*math.tau/28)) for k in range(29)]; path(m, turn, .17, SLATE, n=6); path(m, [(0, y*.9, z*.9) for _, y, z in turn], .045, CYAN_L, n=4)
        for k in range(8): t = k*math.tau/8+.2; path(m, [(-.13, 1.5*math.cos(t), 1.5*math.sin(t)), (.13, 1.5*math.cos(t), 1.5*math.sin(t))], .26, BRONZE, n=6)
    m.box(.0, -.62, 1.3-20.2, .55, .3, .95, GUNSHIP, cut=.04); m.box(.0, -.79, 1.5-20.2, .3, .03, .1, AMBER_L); m.drum(0, 0, 1.7, .06, .06, .2, RED_L, 8)


def road_stud(m):
    m.loft([[(-.17, -.09, -.12), (.17, -.09, -.12), (.17, .09, -.12), (-.17, .09, -.12)], [(-.17, -.09, .045), (.17, -.09, .045), (.17, .09, .045), (-.17, .09, .045)], [(-.11, -.05, .085), (.11, -.05, .085), (.11, .05, .085), (-.11, .05, .085)]], TITAN)
    for s in (-1, 1): m.box(s*.155, 0, .062, .04, .12, .03, AMBER_L)


def road_post(m):
    m.loft([[(-w/2, -d/2, z), (w/2, -d/2, z), (w/2, d/2, z), (-w/2, d/2, z)] for w, d, z in ((.20, .13, -.4), (.18, .11, .2), (.13, .07, 1.12))], CHALK, solid=True); m.box(0, 0, .94, .150, .092, .13, SLATE); m.box(0, 0, .94, .154, .096, .05, AMBER_L); m.box(0, 0, 1.13, .12, .065, .03, SLATE)


PARTS = dict(glasshouse=glasshouse, glasshouse_glass=glasshouse_glass, rig_span=rig_span, rig_end=rig_end, rig_pivot=rig_pivot, water_tower=water_tower, relay_mast=relay_mast, road_stud=road_stud, road_post=road_post)


def export(folder):
    folder.mkdir(parents=True, exist_ok=True); out = []
    for name, make in PARTS.items():
        m = kit.studio(); make(m); key = "ew01_"+name; r = kit.export(m, key, folder); r["path"] = f"{FOLDER}/SM_{key}.SM_{key}"; out.append(r)
    (folder/"edge_works.json").write_text(json.dumps(dict(schema="edge_works_kit_v1", folder=FOLDER, parts=out), indent=1)); return out
