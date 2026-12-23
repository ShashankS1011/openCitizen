"""The two switch pods either side of the pilot's knees, under the displays.

The first build kept the pods of the old ship kit: a bare box, a plate with a stretched piece of another picture on it,
and pins for switches. The casing here stands 8 mm outside that box on every side and closes over it, so nothing of it
is left to be seen. Port carries the electrical buses, starboard the systems of the hull.
Hull space in metres: +X forward, +Y port, +Z up. On a pod: a to the pilot's right, d away from the pilot, z up.
"""
from __future__ import annotations

import math
import numpy as np

if __package__:
    from . import wyvern_panelwork as pw
    from .wyvern_refit_mesh import Mesh, norm, ring
else:
    import wyvern_panelwork as pw
    from wyvern_refit_mesh import Mesh, norm, ring

Z = np.array((0., 0., 1.))
TURN = math.radians(24.2)
EDGE = np.array((7.2595, .420, 0.))        # middle of the edge towards the pilot, port pod
WIDE, LONG = .258, .330                    # the old box
LOW, HIGH, TOP = .272, .702, .742
GAP = .008
COLUMNS, ROWS = (-.084, -.028, .028, .084), (.070, .150)
LABELS = {1: (("PUMP 1", "PUMP 2", "INV A", "INV B"), ("BATT", "EXT", "TIE", "DUMP")),
          -1: (("PITOT", "DE-ICE", "FAN 1", "FAN 2"), ("NAV", "STROBE", "SEALS", "PURGE"))}
TITLES = {1: ("charge", "ELECTRICAL"), -1: ("cooling", "SYSTEMS")}


class Pod:
    def __init__(self, m: Mesh, s, mark):
        self.m, self.s, self.mark = m, s, mark
        self.away = np.array((math.cos(TURN), s*math.sin(TURN), 0.))
        self.right = np.cross(self.away, Z)
        self.o = EDGE*(1., s, 1.)

    def p(self, a, d, z):
        return self.o+self.right*a+self.away*d+Z*z

    def slab(self, a, d, top, wide, long, deep, paint, cut=0., edge=.0015):
        """Something lying on the pod."""
        self.m.box(self.p(a, d, top-deep/2.), (wide, long, deep), paint, cut, edge, (self.right, self.away, Z))

    def panel(self, face, across, z, wide, high, out, deep, paint, cut=0., edge=.0015):
        """Something standing on one of the upright sides: 'front' towards the pilot, 'knee' towards the middle."""
        q, side, n = self.on(face, across, z)
        self.m.plate(ring(q+n*out, side, Z, wide, high, cut), n, deep, paint, edge)

    def on(self, face, across, z):
        if face == "front":
            return self.p(across, -GAP, z), self.right, -self.away
        inner = self.right*self.s              # (starboard of the port pod, port of the starboard one)
        return self.p(0., across, z)+inner*(WIDE/2.+GAP), self.away*self.s, inner

    def screw(self, q, n, radius=.0042):
        self.m.lathe(q-n*.0012, n, [(0., radius*1.4), (.0016, radius*1.4), (.0016, 0.)], "Seal", 14)
        self.m.lathe(q, n, [(0., radius), (.0014, radius), (.0022, radius*.8), (.0022, 0.)], "Steel", 14)
        side = norm(np.cross(n, Z) if abs(n[2]) < .9 else self.right)
        turn = 37.*q[0]+91.*q[1]+53.*q[2]
        slot = side*math.cos(turn)+np.cross(n, side)*math.sin(turn)
        self.m.beam(q+n*.0021-slot*radius*.7, q+n*.0021+slot*radius*.7, radius*.3, .0008, "Seal", n)

    def casing(self):
        w, l = WIDE+2.*GAP, LONG+2.*GAP
        middle = LONG/2.
        self.slab(0., middle, HIGH, w, l, HIGH-LOW, "Slate", .010, .004)
        # A shadow gap, then the lid, which stands proud all round.
        self.slab(0., middle, HIGH+.007, w-.012, l-.012, .012, "Seal", .010, 0.)
        self.slab(0., middle-.004, TOP, w+.020, l+.022, TOP-HIGH-.006, "Keel", .020, .006)
        # Padding along the edge the wrist comes to rest on.
        a, b = self.p(-w/2.+.012, -GAP-.013, TOP-.014), self.p(w/2.-.012, -GAP-.013, TOP-.014)
        run = norm(b-a)
        self.m.lathe(a, run, [(0., 0.), (.002, .008), (.006, .0125), (np.linalg.norm(b-a)-.006, .0125),
                              (np.linalg.norm(b-a)-.002, .008), (np.linalg.norm(b-a), 0.)], "Seal", 18)
        for t in (.25, .5, .75):
            self.m.lathe(a+(b-a)*t-run*.0012, run, [(0., .0118), (0., .0131), (.0024, .0131), (.0024, .0118)], "Carbon", 18)

    def front(self):
        for across, wide in ((0., .226),):
            self.panel("front", across, .575, wide, .176, .0040, .010, "Keel", .014, .002)
            self.panel("front", across, .546, wide-.040, .092, .0046, .004, "Seal", .006, 0.)
        # Louvres, each with a lip that catches the light from above.
        q, side, n = self.on("front", 0., 0.)
        for k in range(7):
            c = q+Z*(.5105+.0118*k)+n*.0062
            self.m.beam(c-side*.090, c+side*.090, .0075, .0032, "Slate", norm(Z*.62+n), .0008)
        pw.sign(self.m, TITLES[self.s][0], q+n*.0046+Z*.634-side*.078, side, Z, .0230, "Ceramic", .08)
        self.panel("front", .062, .634, .060, .014, .0056, .004, "Seal", .003, .0005)
        for k in range(4):
            self.panel("front", .041+.014*k, .634, .0095, .0072, .0064, .003, ("Lock", "Lock", "Lock", "Amber")[k], .001, .0004)
        self.panel("front", 0., .618, .186, .0016, .0046, .002, "Copper", 0., 0.)
        for a in (-.104, .104):
            for z in (.498, .652):
                self.screw(self.on("front", a, z)[0]+n*.0040, n)
        # Below it a closed door with a turn-latch, and the scuff plate shoes find.
        self.panel("front", 0., .402, .226, .132, .0040, .010, "Keel", .014, .002)
        self.panel("front", 0., .402, .206, .112, .0050, .004, "Slate", .010, .001)
        c = q+Z*.402+n*.0050+side*.072
        self.m.lathe(c, n, [(0., .0155), (.0022, .0155), (.0034, .0140), (.0034, 0.)], "Steel", 28)
        self.m.beam(c+n*.0052-Z*.0105, c+n*.0052+Z*.0105, .0052, .0040, "Carbon", n, .001)
        pw.sign(self.m, "power", q+Z*.402+n*.0051-side*.072, side, Z, .0260, "Ceramic", .08)
        for k in range(3):
            self.panel("front", -.078+.0098*k, .366, .0060, .0100, .0056, .002, "Copper", 0., 0.)
        for a in (-.104, .104):
            for z in (.345, .459):
                self.screw(self.on("front", a, z)[0]+n*.0040, n)
        self.panel("front", 0., .303, .238, .036, .0034, .006, "Carbon", .006, .001)

    def knee(self):
        """The side a knee leans on: a stitched pad in a frame, and ribs under it."""
        self.panel("knee", .118, .585, .216, .150, .0036, .008, "Keel", .018, .002)
        self.panel("knee", .118, .585, .196, .130, .0082, .008, "Seal", .022, .0036)
        q, side, n = self.on("knee", .118, .585)
        for u in (-.050, 0., .050):
            self.m.beam(q+side*u-Z*.058+n*.0080, q+side*u+Z*.058+n*.0080, .0022, .0016, "Carbon", n)
        for k in range(5):
            self.panel("knee", .118, .478-.026*k, .200, .012, .0032, .004, "Keel" if k % 2 else "Carbon", .003, .001)
        for u in (.020, .216):
            for z in (.520, .650):
                self.screw(self.on("knee", u, z)[0]+n*.0036, n, .0036)

    def toggle(self, a, d, on, light, guard):
        base = self.p(a, d, TOP+.0014)
        lean = norm(Z+self.away*(.31 if on else -.31))
        self.m.pipe(base, base+Z*.0042, .0088, "Steel", 6)
        self.m.lathe(base+Z*.0040, Z, [(0., .0064), (.0046, .0064), (.0058, .0052), (.0058, 0.)], "Steel", 18)
        self.m.lathe(base+Z*.0082, lean, [(0., .0024), (.0130, .0029), (.0215, .0043), (.0262, .0045), (.0290, .0036), (.0302, .0016), (.0303, 0.)], "Steel", 16)
        lamp = self.p(a+.0170, d-.0030, TOP+.0012)
        self.m.lathe(lamp, Z, [(0., .0046), (.0016, .0046), (.0016, .0034)], "Seal", 16)
        self.m.lathe(lamp, Z, [(0., .0034), (.0018, .0034), (.0030, .0024), (.0036, 0.)], light, 16)
        if guard:
            for s in (-1., 1.):
                x = a+s*.0122
                self.m.tube([self.p(x, d-.0185, TOP), self.p(x, d-.0185, TOP+.0200), self.p(x, d+.0165, TOP+.0200), self.p(x, d+.0165, TOP)],
                            .0017, "Copper", .010, 8, 4)

    def switches(self):
        middle = .5*(ROWS[0]+ROWS[1])
        self.slab(0., middle, TOP+.0008, .250, .166, .006, "Slate", .012, .0008)
        self.slab(0., middle, TOP+.0014, .242, .158, .004, "Carbon", .010, .0004)
        for s in (-1., 1.):
            for t in (-1., 1.):
                self.screw(self.p(s*.114, middle+t*.072, TOP+.0014), Z, .0036)
        for row, d in enumerate(ROWS):
            names = LABELS[self.s][row]
            for col, a in enumerate(COLUMNS):
                last = row == 1 and col == 3
                on = not last and (row*4+col) % 5 != 2
                self.toggle(a, d, on, "Lock" if on else ("Port" if last else "Amber"), last or (row == 1 and col == 2))
                # On the near side: seen from the seat a lever covers what is behind it.
                high = .0080
                self.mark(self.m, names[col], self.p(a, d-.0240, TOP+.0016), self.right, self.away, high, "Ceramic", .13, .24)
            if row == 0:
                self.slab(0., middle-.0010, TOP+.0017, .226, .0008, .001, "Steel", 0., 0.)

    def back(self):
        """Behind the switches, outboard of the display's housing: what the pod is called, a selector and a dial."""
        out = -self.s
        self.slab(out*.052, .2795, TOP+.0010, .152, .088, .006, "Slate", .010, .0008)
        self.mark(self.m, TITLES[self.s][1], self.p(out*.052, .2445, TOP+.0012), self.right, self.away, .0086, "Ceramic", .12, .24)
        # Selector: a knurled skirt, a pointer and its marks.
        c = self.p(out*.010, .278, TOP+.0010)
        for k in range(7):
            t = math.radians(-120.+40.*k)
            ray = self.away*math.cos(t)+self.right*math.sin(t)
            self.m.beam(c+ray*.0190+Z*.0004, c+ray*.0228+Z*.0004, .0011, .0006, "Ceramic", Z)
        self.m.lathe(c, Z, [(0., .0165), (.0030, .0165), (.0040, .0150), (.0040, 0.)], "Seal", 32)
        self.m.lathe(c+Z*.0040, Z, [(0., .0122), (.0098, .0114), (.0116, .0098), (.0116, 0.)], "Keel", 32)
        for k in range(16):
            t = 2.*math.pi*k/16.
            ray = self.away*math.cos(t)+self.right*math.sin(t)
            self.m.beam(c+ray*.0120+Z*.0050, c+ray*.0113+Z*.0130, .0018, .0016, "Slate", ray)
        t = math.radians(-40.)
        ray = self.away*math.cos(t)+self.right*math.sin(t)
        self.m.beam(c+Z*.0160+ray*.0010, c+Z*.0160+ray*.0096, .0018, .0010, "Copper", Z)
        # Dial: bezel, face below the rim, scale and needle.
        c = self.p(out*.086, .287, TOP+.0010)
        self.m.lathe(c, Z, [(0., .0330), (.0050, .0330), (.0078, .0306), (.0078, .0282), (.0030, .0268)], "Bronze", 44)
        self.m.lathe(c+Z*.0028, Z, [(0., .0272), (.0004, .0272), (.0004, 0.)], "Carbon", 44)
        for k in range(13):
            t = math.radians(-120.+20.*k)
            ray = self.away*math.cos(t)+self.right*math.sin(t)
            long = k % 3 == 0
            self.m.beam(c+ray*(.0186 if long else .0208)+Z*.0036, c+ray*.0240+Z*.0036, .0014 if long else .0009, .0005,
                        "Port" if k > 10 else "Lamp" if long else "Ceramic", Z)
        t = math.radians(34. if self.s > 0 else -12.)
        ray = self.away*math.cos(t)+self.right*math.sin(t)
        self.m.beam(c-ray*.0050+Z*.0050, c+ray*.0205+Z*.0050, .0016, .0008, "Amber", Z)
        self.m.lathe(c+Z*.0040, Z, [(0., .0036), (.0020, .0036), (.0026, .0024), (.0026, 0.)], "Steel", 18)

    def light(self):
        """A strip under the lid that falls on the front."""
        q, side, n = self.on("front", 0., HIGH-.013)
        self.m.beam(q-side*.098+n*.004, q+side*.098+n*.004, .010, .009, "Carbon", n, .002)
        self.m.beam(q-side*.092+n*.006-Z*.0035, q+side*.092+n*.006-Z*.0035, .0055, .005, "Lamp", n, .001)


def dress(m: Mesh, mark):
    for s in (1, -1):
        pod = Pod(m, s, mark)
        pod.casing()
        pod.front()
        pod.knee()
        pod.switches()
        pod.back()
        pod.light()
    return m
