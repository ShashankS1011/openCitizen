"""What stands behind the port service hatch of the Wyvern: a rack of flight-computer blades and the cooling loop.

Drawn on (u, v, out): right and up as seen by somebody standing before the open hatch, and towards them, in metres
from the middle of the opening. Everything stays within .088 of the frame, so that the cover can slide down over it.
"""
from __future__ import annotations

import math

import numpy as np

if __package__:
    from . import wyvern_panelwork as pw
    from .wyvern_refit_mesh import disc
else:
    import wyvern_panelwork as pw
    from wyvern_refit_mesh import disc

X, Y, Z = np.eye(3)
BASIS = np.array([-X, Z, Y])
BLADES = ("FC1", "FC2", "NAV", "SEN", "COM", "ECM", "AUX")


class Bay:
    def __init__(self, m, point, mark):
        self.m, self.p, self.mark = m, point, mark

    def slab(self, u, v, out, width, height, depth, finish, bevel=0., edge=.002):
        self.m.box(self.p(u, v, out-depth/2.), (width, height, depth), finish, bevel, edge, BASIS)

    def text(self, label, u, v, out, height, finish="Ceramic", upright=False):
        if upright:
            self.mark(self.m, label, self.p(u, v, out), Z, X, height, finish, .10)
        else:
            self.mark(self.m, label, self.p(u, v, out), -X, Z, height, finish, .10)

    def knob(self, u, v, out, profile, finish, n=28):
        """Turned part standing out of the panel."""
        self.m.lathe(self.p(u, v, out), Y, profile, finish, n)

    def screw(self, u, v, out, radius=.0075):
        """Quarter-turn fastener in a dark dimple."""
        self.knob(u, v, out-.002, [(0., radius*1.45), (.0025, radius*1.45), (.0025, 0.)], "Seal", 20)
        self.knob(u, v, out, [(0., radius), (.0022, radius), (.0034, radius*.80), (.0034, 0.)], "Steel", 20)
        turn = math.radians(31.+977.*u+313.*v)
        d = -X*math.cos(turn)+Z*math.sin(turn)
        a = self.p(u, v, out+.0030)
        self.m.beam(a-d*radius*.72, a+d*radius*.72, radius*.30, .0014, "Seal", Y)

    def nut(self, a, axis, radius, length=.018):
        """Union nut with a thin collar on each side."""
        axis = np.asarray(axis, dtype=float)
        a = np.asarray(a)
        self.m.pipe(a-axis*length*.5, a+axis*length*.5, radius*1.62, "Steel", 6)
        for s in (-1., 1.):
            self.m.lathe(a+axis*(s*length*.62-.002), axis, [(0., 0.), (0., radius*1.36), (.004, radius*1.36), (.004, 0.)], "Bronze", 24)

    def lamp(self, u, v, out, width, finish):
        self.slab(u, v, out, width+.018, .024, .012, "Seal", .008)
        self.slab(u, v, out+.003, width, .010, .008, finish, .0045, .0015)

    def header(self, u, v, width, label, finish):
        """Title strip: a small sign, and the health lamp of the system at its end."""
        self.slab(u, v, .030, width, .044, .05, "Keel", .010, .003)
        self.slab(u, v-.0185, .031, width-.03, .0022, .003, "Copper", 0., .0005)
        pw.sign(self.m, label, self.p(u-width*.5+.040, v+.002, .0308), -X, Z, .026, "Ceramic", .08)
        self.lamp(u+width*.5-.052, v+.002, .033, .056, finish)
        for s in (-1., 1.):
            self.screw(u+s*(width*.5-.011), v+.002, .030, .0042)

    # ---- flight computers

    def rack(self):
        mid, low, high = -.352, -.128, .214
        self.slab(mid, .043, -.034, .716, .372, .028, "Seal", .012)
        for v in (low-.004, high+.004):
            self.slab(mid, v, .026, .716, .020, .066, "Slate", .004, .003)
            self.slab(mid, v, .0275, .700, .0042, .004, "Seal")
        for s in (-1., 1.):
            self.slab(mid+s*.3495, .043, .026, .017, .352, .066, "Slate", .004, .003)
        pitch = .0966
        for i, name in enumerate(BLADES):
            u = mid+(i-3)*pitch
            spare = i == 6
            body = "Carbon" if spare else "Wave" if i == 2 else "Keel"
            self.slab(u, .043, .012, .0905, .322, .05, "Seal", .003)
            self.slab(u, .043, .020, .0885, .318, .012, body, .004, .0025)
            for v in (-.103, .189):
                self.screw(u-.032, v, .020, .0052)
            pw.ticks(self.m, self.p(u+.008, .188, .0206), -X, Z, i+1, .0105, "Ceramic")
            if spare:
                # Blanking plate, ribbed to match.
                for k in range(11):
                    self.slab(u, -.062+.0205*k, .0235, .062, .0085, .006, "Seal", .003, .0015)
                continue
            # Louvres: a dark slot under a small sloping lip.
            for k in range(8):
                v = .154-.0125*k
                self.slab(u, v, .0206, .066, .0062, .002, "Seal", .002, .0004)
                a = self.p(u, v+.0040, .0212)
                self.m.beam(a+X*.033, a-X*.033, .0022, .0034, body, Y)
            self.knob(u-.026, .042, .0195, [(0., .0062), (.003, .0062), (.0036, .0052), (.0036, 0.)], "Steel", 20)
            self.knob(u-.026, .042, .0225, [(0., .0040), (.0014, .0036), (.0026, .0021), (.0030, 0.)], "Lock", 16)
            self.slab(u+.012, .042, .0212, .034, .0085, .003, "Seal", .002, .0006)
            for k in range(3+i % 3):
                self.slab(u+.0005+.0052*k, .042, .0218, .003, .0046, .002, "Cool", 0., .0003)
            # Wire pull on two bosses, and the coloured catch that frees it.
            for v in (.017, -.066):
                self.knob(u+.012, v, .019, [(0., .0078), (.0035, .0078), (.0055, .0058), (.0055, 0.)], "Steel", 20)
            self.m.tube([self.p(u+.012, .017, .020), self.p(u+.012, .017, .051), self.p(u+.012, -.066, .051),
                         self.p(u+.012, -.066, .020)], .0036, "Steel", .013, 12)
            self.m.lathe(self.p(u+.012, -.049, .051), Z, [(0., .0037), (.0008, .0062), (.0490, .0062), (.0498, .0037)], "Seal", 18)
            self.slab(u-.024, -.024, .0225, .019, .064, .006, "Seal", .004)
            self.slab(u-.024, -.036, .0290, .0145, .030, .009, "Copper", .003, .0025)
            for k in range(3):
                self.slab(u-.024, -.043+.007*k, .0297, .0105, .0018, .002, "Seal", 0., .0004)
            self.slab(u, -.084, .0208, .056, .0016, .002, "Steel", 0., .0004)

    def sockets(self):
        """Test and data sockets below the rack, some of them patched together."""
        mid, v = -.352, -.226
        self.slab(mid, v-.004, .006, .716, .150, .04, "Slate", .010, .003)
        self.slab(mid, v-.004, .008, .690, .124, .003, "Keel", .006, .001)
        for s in (-1., 1.):
            for t in (-1., 1.):
                self.screw(mid+s*.336, v-.004+t*.052, .008, .0052)
        at = [mid-.268+.1072*i for i in range(6)]
        for i, u in enumerate(at):
            self.knob(u, v+.018, .007, [(0., .0290), (.004, .0290), (.006, .0268), (.006, 0.)], "Steel", 36)
            self.knob(u, v+.018, .012, [(0., .0218), (.010, .0218), (.012, .0198), (.012, .0165), (.004, .0165), (.004, 0.)], "Bronze", 32)
            self.text("J"+str(i+1), u, v+.056, .0086, .0095)
            for k in range(4):
                turn = math.pi*(.25+.5*k)
                self.screw(u+.0242*math.cos(turn), v+.018+.0242*math.sin(turn), .0125, .0022)
        def plug(u, tint):
            self.knob(u, v+.018, .018, [(0., .0150), (.004, .0190), (.020, .0190), (.023, .0165), (.030, .0120), (.036, .0085), (.036, 0.)], "Seal", 30)
            for k in range(3):
                self.knob(u, v+.018, .024+.0045*k, [(0., .0190), (.0006, .0198), (.0022, .0198), (.0028, .0190)], "Keel", 30)
            self.knob(u, v+.018, .0405, [(0., .0168), (.0004, .0174), (.0026, .0168)], tint, 30)
        for a, b, drop, tint in ((0, 2, .078, "Copper"), (3, 4, .058, "Ceramic")):
            for i in (a, b):
                plug(at[i], tint)
            ends = [self.p(at[i], v+.018, .050) for i in (a, b)]
            run = [ends[0]]
            for f in np.linspace(0., 1., 9):
                hang = drop*(1.-(2.*f-1.)**2)
                run.append(self.p(at[a]+(at[b]-at[a])*f, v+.018-hang-.004, .071-.012*math.sin(math.pi*f)))
            run.append(ends[1])
            self.m.tube(run, .0068, "Seal", .016, 14)
        for i in (1, 5):
            # Dust caps on short chains of the sockets nobody uses.
            self.knob(at[i], v+.018, .018, [(0., .0205), (.010, .0205), (.013, .0180), (.013, .0070), (.016, .0055), (.016, 0.)], "Keel", 32)

    # ---- cooling loop

    def exchanger(self):
        u, v, wide, tall = .200, -.012, .246, .272
        self.slab(u, v, -.040, wide+.05, tall+.06, .022, "Seal", .010)
        for s in (-1., 1.):
            self.slab(u+s*(wide*.5+.007), v, .038, .014, tall+.018, .074, "Slate", .003, .002)
            for t in (-1., 0., 1.):
                self.screw(u+s*(wide*.5+.007), v+t*.116, .038, .0040)
            self.m.lathe(self.p(u-wide*.5-.020, v+s*(tall*.5+.012), .002), -X,
                         [(0., 0.), (0., .014), (.005, .0195), (wide+.035, .0195), (wide+.040, .014), (wide+.040, 0.)], "Steel", 28)
        count = 33
        for i in range(count):
            self.slab(u-wide*.5+wide*(i+.5)/count, v, .030, .0021, tall-.006, .058, "Steel", 0., .0006)
        # The tubes pass through the fins and turn back at each side.
        for k in range(6):
            w = v+tall*(.5*(-5.+2.*k)/6.)
            self.m.lathe(self.p(u-wide*.5, w, .0315), -X, [(0., .0052), (wide, .0052)], "Bronze", 16)
        self.slab(u, v+.004, .043, .104, .040, .009, "Keel", .005, .0015)
        pw.sign(self.m, "cooling", self.p(u, v+.004, .0436), -X, Z, .024, "Ceramic", .08)

    def tank(self):
        u, out, r = .512, -.014, .083
        base = self.p(u, -.206, out)
        self.slab(u, 0., -.050, .230, .470, .020, "Seal", .012)
        self.m.lathe(base, Z, [(0., 0.), (0., .030), (.004, .052), (.014, .070), (.030, .080), (.046, r), (.366, r),
                               (.382, .080), (.398, .070), (.408, .052), (.412, .030), (.412, 0.)], "Ceramic", 64)
        for h, tint in ((.052, "Wave"), (.338, "Wave")):
            self.m.lathe(base+h*Z, Z, [(0., r), (.0004, r+.0008), (.0216, r+.0008), (.022, r)], tint, 64)
        for h in (.098, .300):
            # Clamp band with its draw bolt.
            self.m.lathe(base+h*Z, Z, [(0., r), (.0008, r+.0032), (.0032, r+.0040), (.0148, r+.0040), (.0172, r+.0032), (.018, r)], "Steel", 64)
            for s in (-1., 1.):
                self.slab(u-.050+s*.011, -.206+h+.009, out+.0765, .006, .024, .024, "Steel", .002, .001)
            a = self.p(u-.050, -.206+h+.009, out+.0705)
            self.m.lathe(a+X*.021, -X, [(0., 0.), (0., .0036), (.042, .0036), (.042, 0.)], "Bronze", 14)
        pw.sign(self.m, "drop", self.p(u, .012, out+r+.0014), -X, Z, .034, "Keel", .08)
        self.slab(u+.030, .012, out+r-.0042, .0030, .150, .004, "Copper", 0., .0004)
        # Sight glass on two blocks at the side of the tank.
        w = .636
        for v in (-.132, .132):
            self.slab(w, v, .036, .034, .034, .062, "Steel", .006, .003)
            self.m.tube([self.p(u+.070, v, .004), self.p(w, v, .004)], .0075, "Steel", .01, 16)
            self.screw(w, v, .036, .0058)
        self.m.lathe(self.p(w, -.116, .016), Z, [(0., .0088), (.150, .0088)], "Cool", 22)
        self.m.lathe(self.p(w, .034, .016), Z, [(0., .0088), (.082, .0088)], "Seal", 22)
        for s in (-1., 1.):
            self.slab(w+s*.0135, 0., .030, .0040, .232, .030, "Slate", .001, .001)
        self.slab(w+.0235, 0., .0245, .0170, .214, .026, "Keel", .002, .001)
        for k in range(7):
            self.slab(w+.0225, -.090+.030*k, .026, .012 if k % 3 == 0 else .007, .0018, .003, "Ceramic", 0., .0004)

    def plumbing(self):
        p, m = self.p, self.m
        hot = [p(.345, .136, .002), p(.392, .136, .002), p(.392, .240, .002), p(.512, .240, -.010), p(.512, .200, -.012)]
        m.tube(hot, .0135, "Copper", .034, 20, 8)
        self.nut(p(.366, .136, .002), -X, .0135)
        self.nut(p(.392, .190, .002), Z, .0135)
        self.nut(p(.448, .240, -.004), -X, .0135)
        cold = [p(.512, -.200, -.012), p(.512, -.262, -.006), p(.392, -.262, .006), p(.392, -.160, .002), p(.345, -.160, .002)]
        m.tube(cold, .0135, "Steel", .034, 20, 8)
        self.nut(p(.476, -.262, -.003), -X, .0135)
        self.nut(p(.366, -.160, .002), -X, .0135)
        # Shut-off valve: turned body on the return line and a hand wheel.
        c = p(.424, -.262, .002)
        m.lathe(c+X*.022, -X, [(0., 0.), (0., .018), (.006, .021), (.038, .021), (.044, .018), (.044, 0.)], "Bronze", 28)
        m.lathe(c+Y*.012, Y, [(0., .015), (.014, .015), (.018, .010), (.040, .0065), (.052, .0065), (.052, 0.)], "Steel", 24)
        hub, ring = c+Y*.061, []
        for i in range(49):
            t = 2.*math.pi*i/48.
            ring.append(hub+.031*(math.cos(t)*X+math.sin(t)*Z))
        m.tube(ring, .0046, "Copper", .001, 14, 1)
        for i in range(5):
            t = 2.*math.pi*(i+.25)/5.
            m.tube([hub, hub+.031*(math.cos(t)*X+math.sin(t)*Z)], .0030, "Copper", .001, 10)
        m.lathe(hub-Y*.005, Y, [(0., 0.), (0., .0085), (.009, .0085), (.011, .006), (.011, 0.)], "Steel", 20)
        # Thin drain line and its clips.
        m.tube([p(.430, -.262, -.016), p(.330, -.262, -.022), p(.10, -.262, -.022), p(.082, -.235, -.022), p(.082, -.175, -.006)], .0058, "Seal", .022, 14)
        for u in (.150, .280):
            self.slab(u, -.262, -.006, .014, .030, .034, "Bronze", .004, .002)
            self.screw(u, -.262, -.006, .0034)
        self.gauge(.246, .238)

    def gauge(self, u, v):
        """Loop pressure. The needle rests in the green."""
        r = .0365
        self.m.tube([self.p(u, v-.022, .004), self.p(u, .150, .004)], .0085, "Steel", .01, 16)
        self.nut(self.p(u, .176, .004), Z, .0085, .014)
        self.knob(u, v, -.004, [(0., 0.), (0., r*.86), (.004, r), (.034, r), (.038, r*.96), (.038, r*.86), (.032, r*.84), (.032, 0.)], "Steel", 48)
        self.knob(u, v, .0283, [(0., r*.838), (.0004, r*.838), (.0004, 0.)], "Ceramic", 48)
        for i in range(13):
            t = math.radians(225.-22.5*i)
            d = -X*math.cos(t)+Z*math.sin(t)
            a = self.p(u, v, .0293)
            wide = i % 3 == 0
            self.m.beam(a+d*r*(.60 if wide else .68), a+d*r*.78, .0016 if wide else .0009, .0004, "Seal", Y)
        for i in range(7):
            t0, t1 = (math.radians(112.-11.*(i+k)) for k in (0, 1))
            q = [self.p(u, v, .0290)+r*f*(-X*math.cos(t)+Z*math.sin(t)) for f, t in ((.52, t0), (.52, t1), (.57, t1), (.57, t0))]
            self.m.face(q, "Wave", Y)
        t = math.radians(74.)
        d = -X*math.cos(t)+Z*math.sin(t)
        a = self.p(u, v, .0305)
        self.m.beam(a-d*r*.20, a+d*r*.70, .0017, .0008, "Copper", Y)
        self.knob(u, v, .0290, [(0., .0036), (.0028, .0036), (.0036, .0026), (.0036, 0.)], "Seal", 20)

    def plate(self):
        """Maker's plate: serial number and three lines too small to read from the ground."""
        u, v = .640, -.262
        self.slab(u, v, -.002, .104, .058, .06, "Slate", .004)
        self.slab(u, v, .0005, .094, .048, .003, "Steel", .003, .0008)
        self.text("TY-07 / 114", u, v+.0135, .0010, .0068, "Seal")
        for k, width in enumerate((.074, .066, .070, .041)):
            self.slab(u-.037+width*.5, v+.002-.0065*k, .0009, width, .0017, .001, "Keel", 0., .0002)


def fill(m, point, mark):
    bay = Bay(m, point, mark)
    bay.header(-.352, .283, .716, "avionics", "Lock")
    bay.header(.372, .305, .640, "cooling", "Amber")
    bay.rack()
    bay.sockets()
    bay.exchanger()
    bay.tank()
    bay.plumbing()
    bay.plate()
