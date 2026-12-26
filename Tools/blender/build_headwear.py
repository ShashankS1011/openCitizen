"""Headwear for the ports, the outposts and the working decks, one fit per head.

    wrap   a long cloth wound around the head and knotted behind one ear (outposts, travellers)
    cap    soft flat-topped field cap with a short bill and a guard over ears and nape (yards, cargo)
    knit   ribbed cap with a turned-up band and goggles pushed up on the brow (mechanics, cold decks)
    brim   wide woven hat over a close scarf (stalls, growers)

Every style covers the hairline, the ears and the nape: the game takes the hair off underneath, and no
hairstyle can come through. Nothing here bends, so each is a plain mesh that hangs on the head bone:
its origin is that bone, its axes are those of the body (left +X, front -Y, up +Z), in centimetres.

    blender --background -P Tools/blender/build_headwear.py -- --styles wrap,cap --forms averagemale [--preview]
"""
from __future__ import annotations

import argparse
from math import cos, exp, pi, sin, tau
from pathlib import Path
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import bpy  # noqa: E402
from mathutils import Vector as V  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import build_orbital_workwear as atelier  # noqa: E402
import orbital_fabrics as fabrics  # noqa: E402

OUT = HERE.parents[1] / "SourceAssets/generated/headwear"
STYLES = {      # line, drill, shell, accent, second, signal; trouser, hide
    "wrap": ("frontier", "8d8068", "6d6251", "b5622f", "a2937a", "ffcf8f"),
    "cap": ("frontier", "5b6353", "434a40", "b5622f", "7c8272", "ffcf8f"),
    "knit": ("frontier", "4f5f66", "3b484e", "c08a3e", "6c7b80", "ffcf8f"),
    "brim": ("frontier", "7d8a80", "6d6251", "a5502f", "5f7d80", "ffcf8f"),
}
FORMS = tuple(dict.fromkeys(fabrics.FRONTIER_FORMS + fabrics.AID_FORMS))
X, Y, Z = V((1., 0., 0.)), V((0., 1., 0.)), V((0., 0., 1.))
ON_HEAD = {"head": 1.}


def smooth(v, a, b):
    t = min(1., max(0., (v-a)/(b-a)))
    return t*t*(3.-2.*t)


def front(a):
    """1 on the brow, 0 at the back."""
    return .5+.5*cos(a)


class Head:
    """How far the head and its ears reach from the middle of the skull, by bearing and height."""
    COLS, ROWS, LOW = 144, 72, -1.15

    def __init__(self, face):
        j = face.joints
        self.bone = j["head"]
        self.eye = .5*(j["FACIAL_L_Eye"].z+j["FACIAL_R_Eye"].z)
        self.top = max(p.z for p in face.points)
        self.s = (self.top-self.eye)/11.6
        band = [p for p in face.points if self.eye+3.*self.s < p.z < self.eye+6.*self.s]
        self.c = V((0., .5*(min(p.y for p in band)+max(p.y for p in band)), self.eye+1.*self.s))
        tree = BVHTree.FromPolygons(face.points, face.faces)
        raw = np.zeros((self.ROWS, self.COLS))
        for r in range(self.ROWS):
            for k in range(self.COLS):
                d = self.way(tau*k/self.COLS, self.height(r))
                hit = tree.ray_cast(self.c+d*40., -d, 40.)[0]
                raw[r, k] = (hit-self.c).length if hit else 0.
        for r in range(1, self.ROWS):           # (the neck is open below)
            raw[r] = np.where(raw[r] > 0., raw[r], raw[r-1])
        for r in range(self.ROWS-2, -1, -1):
            raw[r] = np.where(raw[r] > 0., raw[r], raw[r+1])
        # Cloth spans the hollows behind the ears and never dips into them.
        wide = raw
        for _ in range(3):
            wide = np.maximum(wide, np.maximum(np.roll(wide, 1, 1), np.roll(wide, -1, 1)))
            up = np.pad(wide, ((1, 1), (0, 0)), mode="edge")
            wide = np.maximum(wide, np.maximum(up[:-2], up[2:]))
        for _ in range(10):
            wide = .5*wide+.25*(np.roll(wide, 1, 1)+np.roll(wide, -1, 1))
            up = np.pad(wide, ((1, 1), (0, 0)), mode="edge")
            wide = .5*wide+.25*(up[:-2]+up[2:])
        self.r = np.maximum(wide, raw)

    def height(self, r):
        return self.LOW+(pi/2.-self.LOW)*r/(self.ROWS-1)

    @staticmethod
    def way(a, e):
        return (X*sin(a)-Y*cos(a))*cos(e)+Z*sin(e)

    def reach(self, a, e):
        q = (a/tau % 1.)*self.COLS
        r = min(max((e-self.LOW)/(pi/2.-self.LOW), 0.), 1.)*(self.ROWS-1)
        k, i = int(q) % self.COLS, min(int(r), self.ROWS-2)
        u, v = q-int(q), r-i
        n = (k+1) % self.COLS
        g = self.r
        return (g[i, k]*(1.-u)+g[i, n]*u)*(1.-v)+(g[i+1, k]*(1.-u)+g[i+1, n]*u)*v

    def at(self, a, e, off=0.):
        return self.c+self.way(a, e)*(self.reach(a, e)+off*self.s)

    def level(self, a, z, off=0.):
        """The elevation at which the cloth stands z above the eyes."""
        lo, hi = self.LOW, 1.45
        want = self.eye+z*self.s
        for _ in range(22):
            mid = .5*(lo+hi)
            if self.at(a, mid, off).z < want:
                lo = mid
            else:
                hi = mid
        return .5*(lo+hi)

    def rim(self, a, brow=4.1, ear=-1.6, nape=-6.2):
        """The lower edge every style shares: above the brows, across the ear, under the hair at the back."""
        side = sin(a)**2
        z = (brow if cos(a) > 0. else nape)*(1.-side)+ear*side
        return z


class Headwear(atelier.Atelier):
    """Borrows the tailor's lofts, plates, shading and surface keys, without a body under them."""

    def __init__(self, role, face):
        self.role, self.line = role, "frontier"
        self.p, self.w, self.f, self.mat, self.smooth = [], [], [], [], []
        self.hands, self.pack, self.thread, self.seams = {}, range(0), set(), []
        self.j = face.joints
        self.h = Head(face)
        self.s = self.h.s
        self.style, _, form = role.partition("_")
        self.seed = sum(map(ord, form))
        self.side = 1. if self.seed % 2 else -1.
        getattr(self, self.style)()
        self.cloth = len(self.p)

    # --- cloth ---------------------------------------------------------------------------------

    def shell(self, point, colour, nu, nv, thick=.35, around=True, crown=False, inner=None):
        """A closed or open sheet with turned edges; point(u, v) is its outer face."""
        cols = nu if around else nu+1
        vs = [0., .3/nv]+[k/nv for k in range(1, nv)]+([1.] if crown else [1.-.3/nv, 1.])
        us = [k/nu for k in range(cols)]
        grid = [[point(u, v) for u in us] for v in vs]
        if crown:
            tip = sum(grid[-1], V())/cols
            grid.pop()
        rows, normals = len(grid), []
        for r in range(rows):
            line = []
            for k in range(cols):
                left, right = (grid[r][k-1], grid[r][(k+1) % cols]) if around else (grid[r][max(k-1, 0)], grid[r][min(k+1, cols-1)])
                n = (right-left).cross(grid[min(r+1, rows-1)][k]-grid[max(r-1, 0)][k])
                line.append(n.normalized() if n.length > 1.e-9 else Z)
            normals.append(line)
        r, k = rows//2, cols//2
        out = normals[r][k].dot(grid[r][k]-self.h.c)
        if inner is not None:
            out = -normals[r][k].dot(inner)
        flip = 1. if out > 0. else -1.
        top, under = [], []
        for r in range(rows):
            a, b = [], []
            for k in range(cols):
                n = normals[r][k]*flip
                edge = r == 0 or (r == rows-1 and not crown) or (not around and k in (0, cols-1))
                a.append(self.vert(grid[r][k]-n*(.4*thick*self.s if edge else 0.), ON_HEAD))
                b.append(self.vert(grid[r][k]-n*(thick*self.s), ON_HEAD))
            top.append(a)
            under.append(b)

        def quad(*q):
            self.face(q if flip > 0. else q[::-1], colour)
        span = cols if around else cols-1
        for r in range(rows-1):
            for k in range(span):
                n = (k+1) % cols
                quad(top[r][k], top[r][n], top[r+1][n], top[r+1][k])
                quad(under[r+1][k], under[r+1][n], under[r][n], under[r][k])
        for k in range(span):
            n = (k+1) % cols
            quad(under[0][k], under[0][n], top[0][n], top[0][k])
            if not crown:
                quad(top[-1][k], top[-1][n], under[-1][n], under[-1][k])
        if not around:
            for r in range(rows-1):
                quad(top[r][0], top[r+1][0], under[r+1][0], under[r][0])
                quad(under[r][-1], under[r+1][-1], top[r+1][-1], top[r][-1])
        if crown:
            peak, low = self.vert(tip, ON_HEAD), self.vert(tip-Z*thick*self.s, ON_HEAD)
            for k in range(span):
                n = (k+1) % cols
                quad(top[-1][k], top[-1][n], peak)
                quad(under[-1][n], under[-1][k], low)

    def line_over(self, path, r, colour, n=96, closed=True):
        pts = [path(k/n) for k in range(n+1)]
        self.duct(pts, r*self.s, colour, ON_HEAD, 6, capped=not closed)

    def stitches(self, path, n, colour="Web", r=.045):
        for k in range(n):
            self.duct([path((k+.15)/n), path((k+.72)/n)], r*self.s, colour, ON_HEAD, 4)

    def hood(self, colour, off=.55, gather=.0, brow=4.1, crease=1., under=None):
        """Close cloth over the whole of the hair."""
        h, q = self.h, self.seed*.37

        def lie(u, v):
            a = tau*u
            e = h.level(a, h.rim(a, brow))
            e += (pi/2.-e)*v
            fold = (abs(sin(2.5*a+7.*v+q))**.7-.6)*.22+(abs(sin(4.*a-5.*v+2.*q))**.7-.6)*.12
            p = h.at(a, e, off+max(-.12, crease*fold*smooth(v, .02, .15)*(1.-smooth(v, .86, 1.)))+gather*v)
            if under:       # (a stiff hat presses the cloth flat)
                p.z = min(p.z, under(p))
            return p
        self.shell(lie, colour, 120, 34, .3, crown=True)

    # --- styles --------------------------------------------------------------------------------

    def wrap(self):
        h, s, q, k = self.h, self.s, self.seed*.61, self.side
        self.hood("Shell", .55, crease=2.6)
        # Each turn lies over the one before: low behind, high on the brow, crossing at the temples.
        turns = (   # brow, nape (cm over the eyes), lean, width (radians), lift
            (7.4, .2, .9, .50, .85), (6.4, -2.6, -.8, .46, 1.15), (9.4, 3.6, -1.6, .52, 1.25),
            (5.7, -3.9, .7, .40, 1.65), (8.2, 1.4, 1.7, .44, 1.85), (10.6, 7.6, -2.3, .62, 1.05))
        for i, (brow, nape, lean, wide, lift) in enumerate(turns):
            def wind(u, v, i=i, brow=brow, nape=nape, lean=lean, wide=wide, lift=lift):
                a = tau*u
                mid = nape+(brow-nape)*front(a)**1.1+lean*k*sin(a)+.35*sin(3.*a+q+i)
                low = h.level(a, h.rim(a)-.25+.25*i % .5)
                e = h.level(a, mid)+wide*(v-.5)*(1.+.16*sin(2.*a+i+q))
                # Cloth gathered on the brow, spread behind.
                e = max(low+.05*v, e)
                pleat = (abs(sin(pi*(3.*v+.35*sin(2.*a+i*1.7+q))))**.65-.55)*.34
                pleat += (abs(sin(pi*(6.5*v+.8*sin(a+i)+q)))**.8-.5)*.10
                bulge = sin(pi*min(1., max(0., v)))**.55
                return h.at(a, min(e, 1.5), .35+lift*bulge+pleat*bulge)
            self.shell(wind, ("Drill", "Second", "Drill", "Drill", "Second", "Drill")[i], 150, 18, .3)
        # The knot behind one ear, and the two ends that are left over.
        a = k*2.35
        e = h.level(a, -1.4)
        c = h.at(a, e, 2.7)
        out = h.way(a, e)
        along = V((cos(a), sin(a), 0.))
        rows = []
        for i in range(29):
            t = tau*i/28.
            mid = c+(along*cos(t)*1.35+Z*sin(t)*.95+out*.35*sin(2.*t))*s
            axis = (along*-sin(t)*1.35+Z*cos(t)*.95).normalized()
            side = axis.cross(out).normalized()
            rows.append([mid+(side*cos(tau*n/14.)*(.78+.1*sin(3.*tau*n/14.+t))+out*sin(tau*n/14.)*.92)*s for n in range(14)])
        self.outward(rows)
        self.loft(rows, ON_HEAD, "Drill")
        for i, (lean, long, wide) in enumerate(((.30, 9.5, 4.6), (-.55, 6.8, 3.9))):
            def end(u, v, lean=lean, long=long, wide=wide, i=i):
                x = (u-.5)*wide*(.42+.75*smooth(v, 0., .55))
                fall = out*(.5+1.3*sin(pi*min(v, .62))-.9*v)+along*(lean*long*v*.55+x)-Z*(long*v**1.05)
                return c+(fall+out*(.30*sin(u*9.+i+3.*v)*smooth(v, .05, .4)))*s
            self.shell(end, "Drill", 12, 16, .22, around=False, inner=-out)
            for band in (.86, .91):
                self.duct([end(n/12., band)+out*.10*s for n in range(13)], .09*s, "Accent", ON_HEAD, 5)

    def outward(self, rows):
        middle = sum(rows[0], V())/len(rows[0])
        if (rows[0][1]-rows[0][0]).cross(rows[1][0]-rows[0][0]).dot(rows[0][0]-middle) < 0.:
            for r in rows:
                r.reverse()

    def band(self, a, z, off):
        """A point on the upright wall of a hat whose band sits z above the eyes."""
        h = self.h
        base = max(5.2+.4*front(a), 0.)
        p = h.at(a, h.level(a, base), off)
        return V((p.x, p.y, h.eye+z*self.s))

    def cap(self):
        h, s = self.h, self.s
        crown = (h.top-h.eye)/s+1.0

        def low(a):
            return 4.3+.5*front(a)-1.3*(1.-front(a))

        def body(u, v):
            a = tau*u
            e = h.level(a, low(a))
            e += (pi/2.-e)*v**.86
            # A little more cloth than head: it stands at the brow, folds in over the band and sinks behind.
            full = smooth(v, .04, .34)*(1.-smooth(v, .62, 1.)*.72)
            slump = (abs(sin(3.*a+8.*v+self.seed*.4))**.65-.55)*.42*full+(abs(sin(7.*v+1.5*sin(a*2.+self.seed))))**.7*.22*full
            # Each panel fills out between its seams, or the cap looks like a bare skull.
            pinch = .34*(abs(sin(2.*a))**.45-.75)*smooth(v, .06, .3)*(1.-smooth(v, .84, 1.))
            p = h.at(a, e, .95+(1.05+.55*front(a))*full+slump+pinch)
            flat = h.eye+(crown+.9)*s
            if p.z > flat-1.6*s:                # flattened on top, with a soft shoulder
                p.z = flat-1.6*s+1.6*s*(1.-exp(-(p.z-flat+1.6*s)/(1.6*s)))
            return p
        self.shell(body, "Drill", 132, 40, .3, crown=True)
        for a in (0., .5*pi, pi, 1.5*pi):       # seams of the four panels, up to the button
            self.duct([body((a/tau) % 1., v)+(body((a/tau) % 1., v)-h.c).normalized()*.02*s for v in np.linspace(.10, .985, 34)], .08*s, "Shell", ON_HEAD, 5)
            for side in (-.011, .011):
                self.stitches(lambda q, a=a, side=side: (lambda p: p+(p-h.c).normalized()*.035*s)(body((a/tau+side/max(cos(.5*pi*(.12+.70*q)), .3)) % 1., .12+.70*q)), 30)
        self.drum(body(0., 1.)+Z*.10*s, Z, .4*s, .62*s, .62*s, "Shell", ON_HEAD, n=16)

        def strip(u, v):
            a = tau*u
            return self.band(a, low(a)-.1+2.1*v, 1.42+.10*sin(pi*v)+.20*(1.-front(a)))
        self.shell(strip, "Shell", 132, 6, .3)
        for v in (.12, .88):
            self.stitches(lambda q, v=v: strip(q, v)+(strip(q, v)-h.c).normalized()*.03*s, 76)
        # A short bill, curved down at the temples.
        reach = 1.02

        def bill(u, v):
            a = reach*(2.*u-1.)
            root = self.band(a, 4.5+.4*front(a), 1.15)
            grow = 5.4*(1.-abs(2.*u-1.)**2.6)**.62
            p = root+(X*sin(a)*.45-Y)*(grow*v*s)
            p.z -= (1.05*v*v+1.25*v*(2.*u-1.)**2+.15*v)*s
            return p
        self.shell(bill, "Shell", 34, 10, .34, around=False, inner=-Z)
        self.line_over(lambda q: bill(.02+.96*q, .985)-Z*.12*s, .17, "Hide", 40, False)
        for v in (.35, .55, .75):
            self.stitches(lambda q, v=v: bill(.06+.88*q, v)+Z*.03*s, 26)
        # The guard: over the ears and down the nape, and open to the face.
        edge = 1.12

        def guard(u, v):
            a = edge+(tau-2.*edge)*u
            z = low(a)+.4
            foot = -5.6+1.5*exp(-((u-.0)/.10)**2)+1.5*exp(-((u-1.)/.10)**2)-.9*sin(pi*u)
            z += (foot-z)*v
            e = h.level(a, z)
            flare = .75*v*v*sin(pi*u)**2+.30*(abs(sin(4.5*a+1.2*v+self.seed))**.7-.5)*smooth(v, .1, .8)
            return h.at(a, e, .62+flare)
        self.shell(guard, "Drill", 96, 18, .3, around=False)
        self.line_over(lambda q: guard(q, .99), .13, "Shell", 80, False)
        self.line_over(lambda q: guard(.004, q), .13, "Shell", 20, False)
        self.line_over(lambda q: guard(.996, q), .13, "Shell", 20, False)
        for v in (.90,):
            self.stitches(lambda q, v=v: guard(.02+.96*q, v)+(guard(.02+.96*q, v)-h.c).normalized()*.03*s, 60)
        # A stamped tab and its rivets on one temple.
        a = .55*self.side
        p = strip((a/tau) % 1., .5)
        n = V((sin(a), -cos(a), 0.))
        self.plate(p+n*.22*s, 2.3*s, 1.15*s, .24*s, "Metal", ON_HEAD, n, V((cos(a), sin(a), 0.)), .25*s)
        self.plate(p+n*.38*s, 1.2*s, .32*s, .16*s, "Accent", ON_HEAD, n, V((cos(a), sin(a), 0.)), .1*s)

    def knit(self):
        h, s, q = self.h, self.s, self.seed*.43
        ribs = 46

        def cap(u, v):
            a = tau*u
            e = h.level(a, h.rim(a)+.5)
            e += (pi/2.-e)*v
            rib = .19*(abs(sin(ribs*.5*a))**.8-.5)*(1.-smooth(v, .72, .96))
            slack = smooth(v, .30, .75)
            roll = (abs(sin(9.*v+1.3*sin(a+q)+q))**.7-.6)*.45*slack*(1.-smooth(v, .8, 1.))
            p = h.at(a, e, .75+rib+roll+.75*slack)
            # The empty end of it stands up a little and falls back.
            p += (Y*1.5+Z*1.2)*s*smooth(v, .55, 1.)
            return p
        self.shell(cap, "Drill", ribs*6, 34, .35, crown=True)

        def turned(u, v):
            a = tau*u
            low = h.level(a, h.rim(a)-.1)
            high = h.level(a, h.rim(a)+4.6+.35*sin(2.*a+q))
            rib = .26*(abs(sin(ribs*.5*a))**.8-.5)
            return h.at(a, low+(high-low)*v, 1.22+rib+.30*sin(pi*v)**.6)
        self.shell(turned, "Second", ribs*6, 12, .45)
        self.goggles()

    def goggles(self):
        """Pushed up on the brow: a padded frame around one lens, on a broad strap."""
        h, s = self.h, self.s
        wide, tall, mid = .60, 1.7, 8.5

        def lie(a):
            return mid*front(a)**.8+2.2*(1.-front(a)**.8)

        def on(a, dz, off):
            return h.at(a, h.level(a, lie(a)+dz), off)
        self.shell(lambda u, v: on(tau*u, 2.1*(v-.5), 1.28+.72*front(tau*u)**1.5+.12*sin(pi*v)), "Leather", 108, 6, .3)

        def rim(b, grow=1.):
            c, d = cos(b), sin(b)
            x = abs(c)**.62*(1. if c > 0. else -1.)*grow
            y = abs(d)**.72*(1. if d > 0. else -1.)*grow
            return wide*x, tall*y*(1.-(.24 if d < 0. else .0)*(1.-smooth(abs(x), 0., .42)))
        for colour, at, fat, deep, high in (("Leather", 1.02, .13, 2.35, .75), ("Metal", .93, .085, 3.15, .42)):
            rows = []
            for i in range(65):
                b = tau*i/64.
                row = []
                for n in range(10):
                    a, dz = rim(b, at+fat*cos(tau*n/10.))
                    row.append(on(a, dz, deep+high*sin(tau*n/10.)))
                rows.append(row)
            self.outward(rows)
            self.loft(rows, ON_HEAD, colour)

        def lens(u, v):
            x, y = 2.*u-1., 2.*v-1.
            r = max(abs(x), abs(y))
            a, dz = rim(np.arctan2(y, x) if r else 0., .90*r)
            return on(a, dz, 3.25+.45*(1.-r*r))
        self.shell(lens, "Panel", 28, 10, .2, around=False)
        for k in (-1., 1.):
            a = k*(wide+.12)
            p = on(a, 0., 2.6)
            n = (p-h.c).normalized()
            self.plate(p, 1.3*s, 2.5*s, .5*s, "Metal", ON_HEAD, n, V((cos(a), sin(a), 0.)), .25*s)

    def brim(self):
        h, s, q = self.h, self.s, self.seed*.29
        top = (h.top-h.eye)/s
        far, tilt = 19.5, .07

        def dome(r):
            return top+2.5-6.4*smooth(r, 1.6, 11.2)

        def pressed(p):
            q = p-h.c
            r = np.hypot(q.x, q.y/1.12)/s
            return h.eye+(dome(r)-.75)*s
        self.hood("Second", .60, brow=4.3, crease=2.2, under=pressed)
        # The scarf goes on down behind and lies on the nape. (It moves with the head alone: longer and looser it stood off the neck like a
        # plate as soon as its owner looked down.)
        edge = 1.25

        def fall(u, v):
            a = edge+(tau-2.*edge)*u
            top = 3.5-1.5*(1.-front(a))
            z = top+(-6.7+2.4*(1.-sin(pi*u)**.5)-top)*v
            loose = .80+(.35*v**1.5)*sin(pi*u)**.6
            flute = (abs(sin(5.*a+.9*sin(3.*v+q)+q))**.65-.5)*.60*smooth(v, .05, .8)
            return h.at(a, h.level(a, max(z, -8.8), 0.), loose+flute)
        self.shell(fall, "Second", 110, 22, .25, around=False)
        self.line_over(lambda t: fall(t, .985), .10, "Accent", 90, False)

        def tie(u, v):
            a = tau*u
            z = 5.3+.7*front(a)-2.0*(1.-front(a))+2.2*(v-.5)
            return h.at(a, h.level(a, z), 1.12+.35*sin(pi*v)**.6+.16*(abs(sin(pi*(2.5*v+.3*sin(3.*a+q))))-.5))
        self.shell(tie, "Shell", 110, 10, .25)

        def straw(u, v, plait=1.):
            a = tau*u
            r = far*(1.-v)
            long = 1.12            # (a head is longer than it is wide)
            z = dome(r)-max(0., r-9.6)*.30-.55*smooth(r, far-1.4, far)
            z += plait*.10*sin(r*tau/.95)*smooth(r, .8, 2.)                          # rows of plait
            z += (.32*sin(2.*a+q)+.18*sin(5.*a+1.7*q))*smooth(r, 9., far)      # it has been sat on
            d = X*sin(a)-Y*cos(a)*(long if r < 9.6 else 1.+(long-1.)*9.6/r)
            z += tilt*r*cos(a)*smooth(r, 6., 14.)*.55
            return V((h.c.x, h.c.y, h.eye))+(d*r+Z*z)*s
        self.shell(straw, "Hide", 132, 84, .32, crown=True, inner=-Z)
        self.line_over(lambda u: straw(u, .004), .20, "Leather")

        def ribbon(u, v):
            a = tau*u
            p = straw(u, 1.-(10.5-2.3*v)/far, 0.)
            return p+((X*sin(a)-Y*cos(a))*.20+Z*(.22+.06*sin(8.*a+4.*v)))*s
        self.shell(ribbon, "Accent", 120, 6, .22)
        # Two ends of the band hang over the edge behind.
        for i, a in enumerate((pi-.16*self.side, pi+.10*self.side)):
            def tail(u, v, a=a, i=i):
                r = 9.6+7.3*v
                p = straw(((a+(u-.5)*(.16-.05*v))/tau) % 1., 1.-r/far, 0.)
                return p+Z*(.50+.10*sin(5.*u+6.*v+i)+.12*i)*s
            self.shell(tail, "Accent", 6, 18, .16, around=False, inner=-Z)


def close_ups(sc, role, samples):
    """The tailor's own studio, with the lens on the head."""
    from math import atan2  # noqa: F401
    cam = sc.camera
    folder = atelier.REVIEW
    head = sc["hat_middle"]
    made = []
    for name, yaw, pitch in (("face", .42, .06), ("side", 1.45, .10), ("behind", 2.65, .22), ("above", -.55, .75)):
        target = V(head)
        cam.location = target+V((sin(yaw), -cos(yaw), pitch))*385.
        cam.rotation_euler = (target-cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.ortho_scale = 46. if role.startswith("brim") else 36.
        sc.render.resolution_x, sc.render.resolution_y = 640, 640
        sc.render.filepath = str(folder / f"{role}_{name}.png")
        bpy.ops.render.render(write_still=True)
        made.append(name)
    return made


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--styles", default=",".join(STYLES))
    parser.add_argument("--forms", default="averagemale")
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--samples", type=int, default=12)
    args = parser.parse_args(argv)
    forms = FORMS if args.forms == "all" else args.forms.split(",")
    OUT.mkdir(parents=True, exist_ok=True)
    for form in forms:
        source = fabrics.FORMS.get(form, form)
        for style in args.styles.split(","):
            role = f"{style}_{form}"
            fabrics.PROFILES[role] = STYLES[style]
            fabrics.FRONTIER_WEAR[role] = ("4a4a41", "b39a6b" if style == "brim" else "4b3a2c")
            sc = atelier.scene()
            face = atelier.Form.load(atelier.SHAPES / f"{source}_Face.fbx", keep=args.preview)
            arm = None
            if args.preview:
                face, arm = face
            work = Headwear(role, face)
            tris = sum(len(f)-2 for f in work.f)
            low = min(p.z for p in work.p)-work.h.eye
            obj = work.mesh(None, args.preview)
            print(f"[Atelier] {role} {len(work.p)} vertices, {tris} triangles, lowest {low:.1f} cm from the eyes", flush=True)
            if args.preview:
                atelier.form_name = lambda _, source=source: source
                sc["hat_middle"] = tuple(work.h.c+Z*2.)
                atelier.preview(sc, role, ["bust"], 1, 20, arm)
                sc.cycles.samples = args.samples
                sc.render.resolution_percentage = 100
                close_ups(sc, role, args.samples)
                continue
            rest = np.array([tuple(p-work.h.bone) for p in work.p])*(1., -1., 1.)       # the game faces +Y
            box = [round(float(v), 3) for v in (*rest.min(0), *rest.max(0))]
            for v in obj.data.vertices:
                v.co = (v.co-work.h.bone)*.01          # glTF is in metres
            obj.data.update()
            bpy.ops.object.select_all(action="DESELECT")
            for other in list(bpy.data.objects):
                if other != obj:
                    bpy.data.objects.remove(other, do_unlink=True)
            obj.select_set(True)
            path = OUT / f"SM_Head_{role}.glb"
            bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_yup=True,
                                      export_animations=False, export_skins=False, export_tangents=True)
            (OUT / f"{role}.json").write_text(json.dumps(dict(role=role, form=source, triangles=tris, bone=[round(c, 4) for c in work.h.bone], box=box), indent=1)+"\n")
    print("[Atelier] headwear done", flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
