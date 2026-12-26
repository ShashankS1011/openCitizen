"""The five machines of the armoured Wyvern's cabin, in the kit of her hold: each stands in a plain dark case and has one large shape that
tells it from the others across the room. Power: an upright vessel with a cold blue-white core behind bars. Shield: a wound ring round a
lens. Cooling: a block of fins over two fans. Avionics: a rack of blades. Air, on the other side: two strapped bottles.

They stand where the first ship's stood (wyv7_bay_*, SpaceWyvernDeckLight.h has a lamp for each); collision is that of the hull.
Metres, +X forward, +Y port, +Z up. In a bay: a to the right as one stands before it, b up, d into the wall.
"""
from __future__ import annotations

import math

import numpy as np

import wyvern2_dash as was
import wyvern3_stow as stow
from armour_kit import Plating, Ring, X, Y, Z, bar, block, bolts, flush, hose, lathe, plane, prism, rect, relief, round_hole, route, shaped, sunk, tube, unit
from seat_kit import key, knob, word
from wyvern_refit_mesh import Mesh

FRONT, DEEP = 1.170, .560
PLATE = [Ring(.003, -.008, dirt=.8), Ring(.003, .004, rub=.4, dirt=.2), Ring(.007, .008, rub=.8), Ring(.03, .008)]
# side, middle, width and height of the first ship's bay
PLACES = {"power_plant": (1., .180, 1.), "shield": (1., 1.380, 1.), "cooler": (1., 2.580, 1.), "avionics": (1., 3.780, 1.), "life_support": (-1., 3.960, .959)}


class Bay:
    def __init__(self, skin, marks, name):
        self.s, self.x, self.k = PLACES[name]
        self.skin, self.marks = skin, marks
        self.half = .590*self.k

    def p(self, a, b, d):
        return np.array((self.x+self.s*a*self.k, self.s*(FRONT+d), b*self.k))

    @property
    def right(self):
        return X*self.s

    @property
    def out(self):
        return -Y*self.s

    def chart(self, d, at=(0., 0.)):
        """The upright plane at depth d, its middle at `at`."""
        return plane(self.p(*at, d), self.right, Z)

    def rows(self, spots):
        return [self.p(*q) for q in spots]

    def case(self, wide=.500):
        """A frame, a lined recess, a head with the state of the machine, a foot with slots."""
        skin, k = self.skin, self.k
        face, top = self.chart(0.), 1.842
        hole = rect(-wide*k, wide*k, .150*k, 1.6050*k, .045)
        relief(face, skin, rect(-self.half, self.half, 0., top*k, .012), [Ring(0., -.060), Ring(0., -.006, rub=.5, dirt=.3), Ring(.006, 0., rub=1.), Ring(.03, 0.)], "Mid",
               [(hole, sunk(0., -.050, .007), None)])
        # The recess: back, sides, floor and ceiling as plates with a joint between them.
        h, lo, hi, mid = wide*k+.004, .146*k, 1.609*k, (.146+1.609)*k/2.
        back = self.chart(DEEP)
        for a0, a1 in ((-h, -.004), (.004, h)):
            relief(back, skin, rect(a0, a1, lo, hi, .004), PLATE, "Deck")
        for q in (-1., 1.):
            side = plane(self.p(q*(wide+.004), 0., (DEEP+.045)/2.)+Z*mid, self.out*q, Z)
            n = (DEEP-.045)/2.
            for b0, b1 in ((lo-mid, -.246), (-.240, hi-mid)):
                relief(side, skin, rect(-n, n, b0, b1, .008), PLATE, "Dim")
            flush(side, skin, [(u, v) for u in (-n+.03, n-.03) for v in (lo-mid+.04, -.28, -.20, hi-mid-.04)], .008, .0046)
        for z, up in ((lo, 1.), (hi, -1.)):
            flat = plane(self.p(0., 0., (DEEP+.045)/2.)*(1., 1., 0.)+Z*z, self.right, -self.out*up)
            relief(flat, skin, rect(-h, h, -(DEEP-.045)/2., (DEEP-.045)/2.), [Ring(0., -.004), Ring(0., 0.)], "Dim", shade=False)
        # Head: under the name (wyvern3_cabin.named) a dark strip with the load in ten steps.
        relief(face, skin, rect(-.440*k, -.020*k, 1.700*k, 1.758*k, .010), [Ring(0., -.002), Ring(0., .003, rub=.6), Ring(.003, .005, rub=.9), Ring(.008, .005)], "Carbon")
        strip = self.chart(-.0052)
        for i in range(10):
            block(strip, skin, ((-.407+.0395*i)*k, 1.729*k), (.029, .011), "Faint" if i < 7 else "Seal", foot=-.001, top=.0010, bevel=.0004)
        # (The plate with the sign beside it and the one over the foot are those of the room, wyvern_service.py.) A step rubbed bright, screws.
        bar(face, skin, [(-.505*k, .134*k), (.505*k, .134*k)], shaped(.0060, -.004, .0050, .002), "Steel", rub=.7)
        flush(face, skin, [(q*(self.half-.030), z*k) for q in (-1., 1.) for z in (.05, .42, .80, 1.18, 1.56, 1.80)], 0., .0052)
        for q in (-1., 1.):
            stow.pull(face, skin, (q*(self.half-.048), 1.02*k), .30, 0.)

    def dial(self, a, b, d, r, turn=.7):
        """A round gauge on a dark plate."""
        o = self.p(a, b, d)
        lathe(self.skin, o, self.out, [(r*1.14, -.030), (r*1.14, .004), (r*1.05, .010), (r*.96, .010), (r*.96, .004), (0., .004)], "Carbon", 28, .5)
        face = plane(o+self.out*.0045, self.right, Z)
        for i in range(9):
            t = -2.1+4.2*i/8.
            w = np.array((math.sin(t), math.cos(t)))
            bar(face, self.skin, [w*r*.66, w*r*.86], shaped(r*.035, -.001, .0008, .0002), "Mark", rub=0.)
        w = np.array((math.sin(turn), math.cos(turn)))
        bar(face, self.skin, [-w*r*.16, w*r*.70], shaped(r*.045, -.001, .0022, .0004), "Faint", rub=0.)

    def ring(self, o, axis, big, r, paint, n=48, m=14):
        x = unit(np.cross(axis, Z if abs(axis[2]) < .9 else X))
        y = np.cross(axis, x)
        t = np.linspace(0., 2.*math.pi, n+1)
        tube(self.skin, [o+big*(x*math.cos(q)+y*math.sin(q)) for q in t], r, paint, m, caps=False)


def power(bay):
    """An upright vessel. Its waist is open: ten posts, and behind them the core."""
    skin, d = bay.skin, .300
    foot = bay.p(0., .150, d)
    lathe(skin, foot, Z, [(.235, 0.), (.235, .030), (.225, .040), (.205, .040), (.205, .120), (.195, .150), (.195, .370), (.205, .380), (.205, .425), (.195, .435), (.060, .435)], "Fastener", 40, .6)
    lathe(skin, foot+Z*.925, Z, [(.060, 0.), (.195, 0.), (.205, .010), (.205, .055), (.195, .065), (.195, .250), (.170, .300), (.120, .330), (.085, .335), (.085, .395), (.070, .405), (0., .405)], "Fastener", 40, .6)
    # The core: one smooth glass, whose paint looks through it at the column inside (ship_core_material.py).
    lathe(skin, foot+Z*.430, Z, [(.100, 0.), (.100, .500)], "Power", 48, 0., 0.)
    for i in range(10):
        t = 2.*math.pi*(i+.5)/10.
        w = np.array((math.cos(t), math.sin(t), 0.))
        tube(skin, [foot+w*.176+Z*.428, foot+w*.176+Z*.932], .0135, "Dim", 10, .6, caps=False)
    for z in (.595, .770):
        bay.ring(foot+Z*z, Z, .176, .0115, "Steel")
    for z in (.200, .320, 1.010, 1.120):                          # (bands round the casing)
        bay.ring(foot+Z*z, Z, .1965, .0055, "Dim", 40, 8)
    bolts(plane(foot+Z*.030, X, Y), skin, [(.222*math.cos(t), .222*math.sin(t)) for t in np.arange(12)*math.pi/6.+.13], .008, .009)
    # Two saddles hold it to the back wall.
    for z in (.27, 1.07):
        for q in (-1., 1.):
            tube(skin, [foot+Z*z+bay.right*q*.150-bay.out*.120, foot+Z*z+bay.right*q*.230-bay.out*(DEEP-d)], .020, "Dim", 12, .5)
    # Left: three cables from the head down the wall, in clips. Right: the feed pipe with its valve and gauge.
    for i in range(3):
        hose(skin, bay.rows([(-.055+.030*i, 1.520, d-.02), (-.250-.030*i, 1.545-.035*i, d+.04), (-.375-.034*i, 1.38, d+.13), (-.375-.034*i, .36, d+.13), (-.300-.025*i, .230, d+.06), (-.200, .230+.030*i, d)]), .0125, "Seal", .07)
    for z in (.62, .98, 1.26):
        block(bay.chart(d+.108, (-.408, z)), skin, (0., 0.), (.120, .034), "Mid", foot=-.045, top=.006, r=.008, bevel=.003)
    tube(skin, route(bay.chart(d), [(.175, .40, .0), (.375, .40, .0), (.375, 1.30, .0), (.175, 1.30, .0)], .05), .0210, "Steel", 16, .5)
    for z in (.62, 1.10):
        lathe(skin, bay.p(.375, z, d), Z, [(.021, -.030), (.032, -.030), (.032, .030), (.021, .030)], "Dim", 6, .7)
    lathe(skin, bay.p(.375, .86, d), Z, [(.021, -.055), (.036, -.045), (.036, .045), (.021, .055)], "Gun", 20, .6)
    lathe(skin, bay.p(.375, .86, d-.030), bay.out, [(.012, 0.), (.012, .060), (0., .060)], "Steel", 12)
    bay.ring(bay.p(.375, .86, d-.085), bay.out, .052, .0070, "Dim", 28, 8)
    for i in range(3):
        t = 2.*math.pi*i/3.+.4
        o = bay.p(.375, .86, d-.085)
        tube(skin, [o, o+.052*(bay.right*math.cos(t)+Z*math.sin(t))], .0050, "Dim", 8, caps=False)
    bay.dial(.375, 1.200, d-.040, .040)


def shield(bay):
    """A wound ring that faces the room; inside it a lens with a thin lit rim."""
    skin, d = bay.skin, .270
    o = bay.p(0., .960, d)
    big = .292
    bay.ring(o, bay.out, big, .052, "Seal", 60, 16)
    for i in range(18):
        t = 2.*math.pi*(i+.5)/18.
        w = bay.right*math.cos(t)+Z*math.sin(t)
        along = np.cross(bay.out, w)
        lathe(skin, o+w*big, along, [(.050, -.036), (.071, -.036), (.076, -.031), (.076, .031), (.071, .036), (.050, .036)], "Fastener" if i % 3 else "Steel", 24, .5)
    # The lens and its spokes.
    lathe(skin, o, bay.out, [(.128, -.10), (.128, .020), (.120, .030), (.108, .030)], "Dim", 44, .7)
    lathe(skin, o, bay.out, [(.106, .024), (.106, .031), (.094, .031), (.094, .024)], "Shield", 44, 0., 0.)
    lathe(skin, o, bay.out, [(.092, .020), (.092, .034), (.084, .040), (.060, .046), (.030, .050), (0., .051)], "Seal", 40, .2, 0.)
    for i in range(3):
        t = 2.*math.pi*i/3.+math.pi/2.
        w = bay.right*math.cos(t)+Z*math.sin(t)
        tube(skin, [o+w*.120-bay.out*.03, o+w*.250-bay.out*.03], .016, "Steel", 12, .5, caps=False)
    # Four struts to the corners of the case, each on a foot with two bolts.
    for a in (-1., 1.):
        for b in (-1., 1.):
            w = unit(bay.right*a+Z*b*1.12)
            end = bay.p(a*.455, .960+b*.500, DEEP-.02)
            tube(skin, [o+w*(big+.055)-bay.out*.01, end], .0190, "Dim", 14, .6, caps=False)
            block(bay.chart(DEEP-.008, (a*.440, .960+b*.490)), skin, (0., 0.), (.110, .130), "Mid", foot=-.004, top=.018, r=.014, bevel=.004)
    # Below: five storage cells on a tray, joined by one rail.
    tray = bay.chart(d-.115, (0., .230))
    relief(tray, skin, rect(-.430, .430, -.052, .010, .008), [Ring(0., -.260), Ring(0., -.004, rub=.5), Ring(.004, 0., rub=1.), Ring(.012, 0.)], "Mid")
    for i in range(5):
        c = bay.p(-.320+.160*i, .238, d+.015)
        lathe(skin, c, Z, [(.058, 0.), (.062, .006), (.062, .170), (.056, .184), (.030, .188), (.030, .206), (0., .206)], "Fastener", 28, .5)
        lathe(skin, c+Z*.050, Z, [(.0630, 0.), (.0640, .002), (.0640, .020), (.0630, .022)], "Steel", 28, .6)
    tube(skin, bay.rows([(-.320, .452, d+.015), (.320, .452, d+.015)]), .0100, "Steel", 12, .5)
    for q in (-1., 1.):
        hose(skin, bay.rows([(q*.320, .452, d+.015), (q*.430, .470, d+.03), (q*.430, .640, d+.10), (q*.330, .760, d+.09)]), .0130, "Seal", .06)


def cooler(bay):
    """Fins above, two fans below, and between them the pipe that joins both, with a dim sight glass."""
    skin, d = bay.skin, .200
    for z in (.915, 1.560):
        prism(skin, bay.p(0., z, d+.130), X, Y, rect(-.455, .455, -.125, .125, .012), .052, "Mid", .006)
    n = 44
    for i in range(n):
        o = bay.p(-.435+.870*i/(n-1), 1.2375, d+.130)
        prism(skin, o, bay.out, Z, rect(-.112, .112, -.300, .300), .0050, "Mid" if i % 11 else "Steel", .0012, rub=.6)
    for z in (1.075, 1.2375, 1.400):                                 # (tubes through the fins)
        for w in (.075, .185):
            tube(skin, bay.rows([(-.470, z, d+w), (.470, z, d+w)]), .0090, "Steel", 10, .3)
    for q in (-1., 1.):
        prism(skin, bay.p(q*.470, 1.2375, d+.130), bay.out, Z, rect(-.128, .128, -.350, .350, .012), .020, "Mid", .004)
    # The pipe.
    z = .800
    for q in (-1., 1.):
        tube(skin, bay.rows([(q*.440, .900, d+.060), (q*.440, z+.03, d+.060), (q*.405, z, d+.060), (q*.130, z, d+.060)]), .0260, "Steel", 18, .5)
        for a in (.150, .375):
            lathe(skin, bay.p(q*a, z, d+.060), bay.right, [(.026, -.020), (.038, -.020), (.041, -.016), (.041, .016), (.038, .020), (.026, .020)], "Dim", 24, .6)
    lathe(skin, bay.p(-.132, z, d+.060), bay.right, [(.020, 0.), (.022, .002), (.022, .262), (.020, .264)], "Coolant", 24, 0., 0.)
    for b in (-1., 1.):
        tube(skin, bay.rows([(-.135, z+b*.034, d+.060), (.135, z+b*.034, d+.060)]), .0060, "Dim", 8, .5, caps=False)
    bay.dial(.262, z+.004, d+.020, .036, -.5)
    # The fans: a shroud, nine blades, a hub, a guard of two rings and four wires.
    for q in (-1., 1.):
        o = bay.p(q*.235, .455, d+.090)
        lathe(skin, o, bay.out, [(.226, -.14), (.226, .080), (.218, .090), (.206, .090), (.198, .078), (.194, .040), (.194, -.14)], "Dim", 48, .7)
        lathe(skin, o, bay.out, [(.194, -.115), (0., -.115)], "Seal", 32, 0.)
        lathe(skin, o, bay.out, [(.062, -.080), (.062, .012), (.054, .024), (.030, .030), (0., .031)], "Mid", 28, .4)
        blades = Plating()
        for i in range(9):
            t0 = 2.*math.pi*i/9.+.2*q
            rows = []
            for r, turn, wide in ((.058, .95, .30), (.110, .70, .27), (.155, .50, .25), (.188, .38, .22)):
                w = [bay.right*math.cos(t0+e)+Z*math.sin(t0+e) for e in (-wide, wide)]
                rows.append([o+w[j]*r+bay.out*((-.028)+(-1., 1.)[j]*q*.030*turn) for j in (0, 1)])
            for (a, b), (c, e) in zip(rows, rows[1:]):
                t = np.array(((a, b, e), (a, e, c)))
                m = unit(np.cross(b-a, c-a))
                m = m*np.sign(m@bay.out)
                if np.cross(t[0, 1]-t[0, 0], t[0, 2]-t[0, 0])@m < 0.:
                    t = t[:, ::-1]
                blades.tris("Mid", t, np.tile(m, (2, 3, 1)))
        skin.add(blades.both())
        for r in (.095, .150):
            bay.ring(o+bay.out*.082, bay.out, r, .0032, "Steel", 40, 6)
        for i in range(4):
            t = math.pi*i/4.+.39
            w = bay.right*math.cos(t)+Z*math.sin(t)
            tube(skin, [o+bay.out*.085-w*.204, o+bay.out*.085+w*.204], .0032, "Steel", 6, .4)
        bolts(plane(o+bay.out*.088, bay.right, Z), skin, [(.211*math.cos(t), .211*math.sin(t)) for t in np.arange(8)*math.pi/4.+.39], 0., .006)


def avionics(bay):
    """Six blades in a rack, one of them drawn out a little; above them the looms, below the supply."""
    skin, d = bay.skin, .110
    face = bay.chart(d)
    wide, z0, z1 = .1500, .500, 1.300
    relief(face, skin, rect(-.480, .480, z0-.040, z1+.040, .010), [Ring(0., -.300), Ring(0., -.006, rub=.5), Ring(.005, 0., rub=.9), Ring(.012, 0.)], "Dim",
           [(rect(-.458, .458, z0-.010, z1+.010, .004), sunk(0., -.030, .003), "Seal")])
    for i in range(6):
        a, high = -.375+wide*i, .030 if i == 3 else .004
        chart = bay.chart(d, (a, 0.))
        h = wide/2.-.0025
        relief(chart, skin, rect(-h, h, z0-.004, z1+.004, .005), [Ring(0., -.028), Ring(0., high-.004, rub=.6, dirt=.2), Ring(.0035, high, rub=.9), Ring(.012, high)], ("Mid", "Mid", "Gun")[i % 3])
        stow.pull(chart, skin, (0., z1-.110), .120, high)
        stow.slots(chart, skin, -.045, .045, z0+.030, z0+.250, high, 9)
        for j in range(4):
            block(chart, skin, (-.036+.024*j, z1-.225), (.010, .010), "Faint" if (i*3+j*5) % 7 < 4 else "Seal", foot=high-.001, top=high+.0018, bevel=.0006)
        relief(chart, skin, rect(-.046, .046, .800, .990, .004), [Ring(0., high-.001), Ring(0., high+.001), Ring(.002, high+.0025, rub=.7), Ring(.005, high+.0025)], "Carbon")
        word(bay.marks, plane(bay.p(a, 0., d)+bay.out*(high+.0027), bay.right, Z), ("NAV", "SEN", "COM", "FLT", "ECM", "AUX")[i], (0., .962), .0170, "Mark")
        for j in range(3):
            bar(bay.chart(d, (a, 0.)), skin, [(-.034, .915-.032*j), (.034-.012*((i+j) % 3), .915-.032*j)], shaped(.0022, high, high+.0032, .0004), "Mark" if j else "Faint", rub=0.)
        flush(chart, skin, [(x, z) for x in (-.060, .060) for z in (z0+.012, z1-.012)], high, .0040)
    # Looms: from every blade a cable up into one tray.
    tray = bay.chart(d+.060, (0., 1.500))
    relief(tray, skin, rect(-.470, .470, -.040, .036, .008), [Ring(0., -.180), Ring(0., -.004, rub=.5), Ring(.005, 0., rub=.9), Ring(.012, 0.)], "Mid")
    for i in range(6):
        a = -.375+wide*i
        for j in (-1., 1.):
            hose(skin, bay.rows([(a+j*.026, z1+.020, d+.070), (a+j*.026, z1+.070, d+.040), (a+j*.020, 1.445, d+.050), (a+j*.020, 1.480, d+.110)]), .0100, "Seal" if j < 0. else "Gun", .03)
    # Supply: two drawers with a latch each.
    for q in (-1., 1.):
        low = bay.chart(d, (q*.2425, .305))
        relief(low, skin, rect(-.2350, .2350, -.130, .130, .010), [Ring(0., -.300), Ring(0., -.004, rub=.5, dirt=.3), Ring(.005, 0., rub=1.), Ring(.014, 0.)], "Mid",
               [(rect(-.190, .010, -.080, .080, .008), sunk(0., -.010, .003), "Carbon")])
        stow.slots(plane(low.frame([(0., 0.)])[0][0]-bay.out*.010, bay.right, Z), skin, -.175, -.005, -.060, .060, 0., 6)
        knob(low, skin, (.080, .050), .016, .6*q)
        knob(low, skin, (.160, .050), .016, -.9)
        for i in range(3):
            key(low, skin, (.075+.045*i, -.050), "Lamp" if i == 0 else "Pale", (.032, .026))


def air(bay):
    """Two bottles in straps, a valve block between their necks, the filter drawer below."""
    skin, d = bay.skin, .260
    for q in (-1., 1.):
        o = bay.p(q*.225, .560, d)
        lathe(skin, o, Z, [(.100, 0.), (.140, .012), (.156, .045), (.156, .600), (.140, .665), (.095, .705), (.045, .722), (.045, .760), (0., .760)], "Pale", 40, .4)
        lathe(skin, o+Z*.745, Z, [(.030, 0.), (.030, .045), (.040, .050), (.040, .085), (0., .085)], "Steel", 6, .6)
        lathe(skin, o+Z*.330, Z, [(.1570, 0.), (.1578, .002), (.1578, .060), (.1570, .062)], "Dim", 40, .1)
        for z in (.150, .520):
            bay.ring(o+Z*z, Z, .1585, .0105, "Steel", 40, 8)
            lathe(skin, o+Z*z+bay.out*.158, bay.right, [(.014, -.030), (.018, -.030), (.018, .030), (.014, .030)], "Gun", 14, .6)
        tube(skin, bay.rows([(q*.225, 1.400, d), (q*.225, 1.455, d), (q*.180, 1.490, d), (q*.060, 1.490, d)]), .0120, "Steel", 14, .5)
    prism(skin, bay.p(0., 1.490, d), bay.right, Z, rect(-.085, .085, -.055, .055, .014), .110, "Gun", .008)
    bay.dial(0., 1.492, d-.057, .036, .3)
    for q in (-1., 1.):
        block(bay.chart(DEEP-.008, (q*.225, .890)), skin, (0., 0.), (.150, .640), "Mid", foot=-.004, top=.110, r=.010, bevel=.005)
    # The filter drawer with its handle, and a bench the bottles stand on.
    low = bay.chart(.060, (0., .335))
    relief(low, skin, rect(-.450, .450, -.165, .175, .012), [Ring(0., -.420), Ring(0., -.006, rub=.5, dirt=.3), Ring(.006, 0., rub=1.), Ring(.03, 0.)], "Mid",
           [(rect(-.380, .120, -.105, .115, .010), sunk(0., -.014, .004), "Carbon")])
    stow.slots(plane(low.frame([(0., 0.)])[0][0]-bay.out*.014, bay.right, Z), skin, -.360, .100, -.085, .095, 0., 9)
    stow.pull(low, skin, (.285, -.030), .180, 0.)
    word(bay.marks, plane(bay.p(.285, .462, .060)+bay.out*.0012, bay.right, Z), "FILTER", (0., 0.), .0200, "Mark")


MAKE = {"power_plant": power, "shield": shield, "cooler": cooler, "avionics": avionics, "life_support": air}


def build():
    skin, marks = Plating(53), Mesh()
    for name, make in MAKE.items():
        bay = Bay(skin, marks, name)
        bay.case()
        make(bay)
    return skin.add(was._faced(marks))


def clear(doc):
    """The first ship's bays go."""
    gone = [n for n in doc.doc["nodes"] if "mesh" in n and n.get("name", "") in {"wyv7_bay_"+k for k in PLACES}]
    if len(gone) != len(PLACES):
        raise ValueError(f"{len(gone)} of the {len(PLACES)} old machines found")
    for node in gone:
        node.pop("mesh")
