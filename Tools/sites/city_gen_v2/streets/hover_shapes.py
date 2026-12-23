"""The hulls of Meridian's hovering traffic: a small car, a cab, a van and a freight sled.

Metres, +X nose, +Y left, +Z up, ground at 0, hull about 35 cm above it. Every hull is one surface at(a, b): a runs from
tail to nose (0..1), b round one side: 0 middle of the belly, .25 the sill, .5 the shoulder (both crisp edges), 1 middle of the
roof. The two ends are cut off flat and closed by faces of their own. Lines and faces are data; hover_mesh.py cuts glass, doors
and lamps into them. NumPy only.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/"blender/ships_v7"))
from shrike_skin import pchip  # noqa: E402  (as the skins of the new ships)


def bspline(points, t):
    """Clamped uniform curve through control points (k, n, 2) at t (n,): cubic, or as high as the points allow."""
    k = len(points)
    deg = min(3, k-1)
    knots = np.concatenate((np.zeros(deg), np.linspace(0., 1., k-deg+1), np.ones(deg)))
    t = np.clip(t, 0., 1.-1.e-9)
    base = [((t >= knots[i]) & (t < knots[i+1])).astype(float) for i in range(len(knots)-1)]
    for d in range(1, deg+1):
        base = [(np.where(knots[i+d] > knots[i], (t-knots[i])/max(knots[i+d]-knots[i], 1.e-12), 0.)*base[i]
                 + np.where(knots[i+d+1] > knots[i+1], (knots[i+d+1]-t)/max(knots[i+d+1]-knots[i+1], 1.e-12), 0.)*base[i+1])
                for i in range(len(base)-1)]
    return sum(b[:, None]*p for b, p in zip(base, points))


@dataclass
class Hull:
    lines: np.ndarray           # rows of x, belly, shoulder, roof, half width, roof half (share of half), roof flat (share of the height)
    nose: tuple                 # length of the rounding, 2 = ellipse and more = squarer, share of width left at the face, share of height
    tail: tuple
    rake: tuple = (-.20, .10)   # nose, tail: how far the faces lean, metres per metre of height
    belly: float = .70
    sill: float = .28           # height of the sill edge, share of belly to shoulder
    hollow: float = .05         # how far the flank is drawn in between the two edges
    shelf: float = .09          # how far the cabin stands in from the shoulder
    glass: list = field(default_factory=list)       # outlines in the side view (x, z)
    doors: list = field(default_factory=list)       # the same, as a thin line
    front: dict = field(default_factory=dict)       # on the faces (y, z): lamp, glass, door, panel
    back: dict = field(default_factory=dict)
    tints: list = field(default_factory=list)       # (paint, outline in the side view): flush bands in the accent colour

    def ends(self):
        return self.lines[0, 0], self.lines[-1, 0]

    def x(self, a):
        lo, hi = self.ends()    # closer stations where the ends round off
        a = np.asarray(a, float)
        return lo+(hi-lo)*(a-.70*np.sin(2.*np.pi*a)/(2.*np.pi))

    def at(self, a, b):
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
        shape, x, t = a.shape, self.x(a.ravel()), np.clip(b.ravel(), 0., 1.)
        lo, hi = self.ends()
        belly, shoulder, roof, half, top, flat = pchip(self.lines[:, 0], self.lines[:, 1:], x).T

        def shut(d, r, n, left):
            return left+(1.-left)*np.maximum(1.-np.clip(1.-d/r, 0., 1.)**n, 0.)**(1./n)
        (r, n, w, h), (r2, n2, w2, h2) = self.nose, self.tail
        half = half*shut(hi-x, r, n, w)*shut(x-lo, r2, n2, w2)
        tall = shut(hi-x, r*.6, n, h)*shut(x-lo, r2*.6, n2, h2)
        zb, zt = shoulder+(belly-shoulder)*tall, shoulder+(roof-shoulder)*tall
        o, up, down = np.zeros_like(x), zt-shoulder, shoulder-zb
        zs = zb+down*self.sill
        under = [np.stack(p, 1) for p in ((o, zb), (half*self.belly*.6, zb), (half*self.belly, zb), (half*(1.-self.hollow*.4), zs))]
        flank = [np.stack(p, 1) for p in ((half*(1.-self.hollow*.4), zs), (half*(1.-self.hollow*1.2), zs+(shoulder-zs)*.33),
                                          (half*(1.-self.hollow), zs+(shoulder-zs)*.72), (half, shoulder))]
        cabin = [np.stack(p, 1) for p in (
            (half, shoulder), (half*(1.-self.shelf*.8), shoulder+up*.04), (half*(1.-self.shelf-.10*(1.-top)), shoulder+up*.22),
            (half*(top*.50+.46), shoulder+up*.62), (half*top, zt-up*flat), (half*top*.62, zt), (o, zt))]
        yz = np.where((t < .25)[:, None], bspline(under, t*4.), np.where((t < .5)[:, None], bspline(flank, t*4.-1.), bspline(cabin, t*2.-1.)))
        lean = self.rake[0]*np.clip(1.-(hi-x)/(1.6*r), 0., 1.)**1.5+self.rake[1]*np.clip(1.-(x-lo)/(1.6*r2), 0., 1.)**1.5
        return np.stack((x+lean*(yz[:, 1]-shoulder), yz[:, 0], yz[:, 1]), 1).reshape(*shape, 3)


def rows(text):
    return np.array([[float(v) for v in r.split()] for r in text.strip().splitlines()])


def bar(y0, y1, z0, z1):
    return [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]


# x, belly, shoulder, roof, half width, roof half (share), roof flat (share).  Low, the glass far forward, a long tail.
CAR = Hull(rows("""
-2.10  .50  .82 1.02  .90  .86  .20
-1.50  .40  .82 1.18  .95  .78  .21
 -.75  .36  .81 1.43  .96  .70  .23
  .05  .35  .79 1.56  .96  .67  .23
  .70  .35  .77 1.50  .95  .67  .23
 1.25  .36  .74 1.26  .93  .71  .22
 1.72  .38  .72  .97  .91  .79  .20
 2.10  .43  .69  .86  .88  .86  .18"""), nose=(.55, 2.6, .80, .94), tail=(.40, 3., .84, .92), rake=(-.24, .16),
    glass=[[(-.98, .965), (.3, .93), (1.35, .905), (1.72, .945), (2.2, .97), (2.2, 1.9), (-.62, 1.9), (-1.16, 1.22)]],
    tints=[("accent", bar(-2.4, -1.02, .845, .875))],
    doors=[[(-.52, .50), (.98, .49), (1.12, .72), (.93, 1.10), (.30, 1.72), (-.34, 1.72), (-.62, .98)]],
    front=dict(lamp=[bar(-.62, .62, .665, .71)]), back=dict(panel=[bar(-.64, .64, .55, .89)], tail=[bar(-.60, .60, .715, .775)]))

# Upright and nearly the same at both ends; one tall glass, a wide door in the middle.
CAB = Hull(rows("""
-2.75  .46  .84 1.24  .92  .86  .18
-2.42  .39  .85 1.58  .97  .80  .19
-1.90  .36  .86 1.93 1.00  .78  .19
 -.90  .35  .86 2.05 1.00  .77  .19
  .90  .35  .86 2.05 1.00  .77  .19
 1.90  .36  .84 1.90  .99  .77  .19
 2.42  .39  .80 1.48  .96  .80  .19
 2.75  .44  .75 1.06  .91  .86  .18"""), nose=(.50, 2.8, .82, .95), tail=(.45, 3., .84, .95), rake=(-.22, .20), shelf=.07,
    glass=[[(-1.98, 1.10), (0., 1.06), (2.10, 1.02), (2.50, 1.12), (3.0, 1.22), (3.0, 2.6), (2.0, 2.6), (1.45, 2.0), (.9, 1.87), (.2, 1.845), (-1.30, 1.84), (-2.12, 1.52)]],
    tints=[("accent", [(-3., 1.90), (1.6, 1.90), (1.6, 1.935), (-3., 1.935)])],
    doors=[[(-.78, .50), (.78, .50), (.80, .9), (.76, 1.885), (-.76, 1.885), (-.80, .9)]],
    front=dict(lamp=[bar(-.64, .64, .745, .795)]), back=dict(panel=[bar(-.66, .66, .60, 1.10)], tail=[bar(-.62, -.40, .84, .885), bar(.40, .62, .84, .885)]))

# A box that is clearly the main thing, and a short steep cabin before it.
VAN_BOX = Hull(rows("""
-3.25  .40  .92 2.52 1.02  .95  .055
-2.90  .36  .92 2.56 1.04  .95  .055
-1.00  .35  .92 2.58 1.05  .95  .055
 1.10  .35  .92 2.58 1.05  .95  .055
 1.75  .36  .92 2.52 1.03  .95  .055"""), nose=(.42, 2.4, .90, .955), tail=(.14, 2.2, .955, .975), rake=(0., .015), shelf=.022, hollow=.035, belly=.74,
    tints=[("accent", bar(-4., 2., .955, 1.035))],
    doors=[[(-.95, .56), (.40, .56), (.40, 2.36), (-.95, 2.36)]],
    back=dict(panel=[bar(-.78, .78, .62, 2.36)], leaves=[bar(-.755, -.006, .74, 2.335), bar(.006, .755, .74, 2.335)],
              tail=[bar(-.885, -.83, 1.02, 1.62), bar(.83, .885, 1.02, 1.62)]))
VAN_CAB = Hull(rows("""
 1.30  .38  .92 2.20 1.00  .84  .15
 1.75  .36  .92 2.24 1.02  .82  .16
 2.25  .36  .92 2.12 1.02  .81  .17
 2.72  .37  .90 1.70 1.00  .82  .18
 3.02  .39  .87 1.26  .97  .86  .18
 3.25  .43  .83 1.06  .93  .90  .16"""), nose=(.42, 2.8, .84, .95), tail=(.20, 3., .9, .95), rake=(-.16, 0.), shelf=.06,
    glass=[[(1.98, 1.20), (2.6, 1.16), (2.98, 1.20), (3.5, 1.27), (3.5, 2.6), (2.42, 2.6), (2.26, 1.96), (2.02, 1.96)]],
    doors=[[(1.90, .52), (2.70, .52), (2.76, .92), (2.72, 1.24), (2.34, 2.04), (1.92, 2.04)]],
    front=dict(lamp=[bar(-.70, .70, .80, .85)]))

# The sled: a cabin of the same kind, and an open bed that is a hull of its own.
SLED_CAB = Hull(rows("""
 1.55  .42  .98 2.06 1.10  .86  .15
 1.95  .37  .98 2.18 1.14  .83  .16
 2.60  .36  .97 2.19 1.15  .81  .17
 3.15  .37  .94 1.99 1.14  .81  .18
 3.60  .40  .89 1.48 1.10  .84  .18
 4.00  .46  .84 1.14 1.05  .89  .16"""), nose=(.50, 2.8, .84, .95), tail=(.24, 3., .92, .96), rake=(-.18, .04), shelf=.07,
    glass=[[(2.02, 1.22), (3.0, 1.17), (3.55, 1.19), (4.2, 1.27), (4.2, 2.6), (2.90, 2.6), (2.68, 1.97), (2.08, 1.95)]],
    tints=[("accent", bar(1., 1.86, 1.02, 2.4))],
    doors=[[(1.92, .54), (3.02, .53), (3.12, .92), (3.06, 1.30), (2.76, 2.06), (1.94, 2.05)]],
    front=dict(lamp=[bar(-.78, .78, .80, .855)]))
SLED_BED = Hull(rows("""
-4.00  .44  .74  .88 1.14  .98  .10
-3.60  .38  .74  .88 1.19  .98  .10
 -.50  .36  .74  .88 1.20  .98  .10
 1.30  .36  .74  .88 1.20  .98  .10
 2.00  .38  .74  .87 1.12  .98  .10"""), nose=(.30, 4., .92, .95), tail=(.16, 2.6, .95, .95), rake=(0., .05), belly=.74, hollow=.03, shelf=.012, sill=.34,
    back=dict(panel=[bar(-.70, .70, .52, .70)], tail=[bar(-1.05, -.80, .60, .665), bar(.80, 1.05, .60, .665)]))

FLEET = {"car": [CAR], "cab": [CAB], "van": [VAN_BOX, VAN_CAB], "sled": [SLED_BED, SLED_CAB]}
SEAT = {"car": (-.02, .40, .50), "cab": (1.15, .44, .70), "van": (2.26, .48, .82), "sled": (2.66, .54, .86)}
PARKED = -.25       # how far a parked one is let down: its hull stands 10 cm above the ground, on its runners
