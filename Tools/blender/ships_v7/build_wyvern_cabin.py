"""Tessel Yards Wyvern V7. Six removable stowage cases, freight reader and crew berth.

Build with Python and NumPy. The cabin fits over the existing walkable interior
and uses the refit's existing palette. Coordinates in hull metres, +Y port.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

if __package__:
    from . import wyvern_panelwork as pw
    from .build_wyvern_refit import PALETTE, YARD, crest, mark
    from .wyvern_refit_mesh import Glb, Mesh, disc, norm, ring
else:
    import wyvern_panelwork as pw
    from build_wyvern_refit import PALETTE, YARD, crest, mark
    from wyvern_refit_mesh import Glb, Mesh, disc, norm, ring

X, Y, Z = np.eye(3)
OUTPUT = YARD / "wyvern_cabin"
CASE_STATIONS = (-4.254, -3.38, -2.506)
CASE_HEIGHTS = (.427, .93)
SCREEN_CENTER = np.array((-4.039, .945, 1.634))
SCREEN_RIGHT = np.array((math.cos(math.radians(12)), -math.sin(math.radians(12)), 0.))
SCREEN_SIZE = (.672, .420)
SHADE_STEPS = 4


def _panel(m, p, w, h, d, material, cut=.006, bevel=.002, right=X):
    # Height is in the local vertical. Construction depth runs away from the viewer.
    normal = np.cross(right, Z)
    m.plate(ring(p, right, Z, w, h, cut), normal, d, material, bevel)


def _handle(m, centre, right, length, radius, paint="Bronze"):
    n = np.cross(right, Z)
    a = centre - right * (length*.5)
    b = centre + right * (length*.5)
    for p in (a, b):
        m.pipe(p-n*.042, p, radius, paint)
        m.pipe(p-n*.009, p+n*.009, radius*1.34, "Steel")
    m.pipe(a, b, radius, paint)
    m.pipe(a+right*radius*1.8, b-right*radius*1.8, radius*1.19, "Seal", 14)


def _serial(m, p, right, code, size=1., paint="Ceramic"):
    """Enamel ID plate: nothing on it but a pattern of dark etched bars, told apart by its code."""
    n = np.cross(right, Z)
    _panel(m, p, .157*size, .068*size, .005*size, paint, .005*size, .001*size, right)
    seed = sum(ord(c)*(k+3) for k, c in enumerate(code))
    for i in range(22):
        w = .0018*(1 + (i*i + 23*i + seed) % 3)
        a = p+right*((i-10.5)*.0062*size) + n*.0009
        m.face(ring(a, right, Z, w*size, .030*size, 0.), "Seal", n)
    for i in range(3):
        a = p+right*((i-1)*.012*size) - Z*(.025*size) + n*.0009
        m.face(ring(a, right, Z, .006*size, .003*size, 0.), "Seal", n)


def _buckles(m, p, right, strap=True):
    n = np.cross(right, Z)
    # Twin-stage clasp with a dark recessed finger pull and captive pins.
    _panel(m, p, .079, .133, .021, "Seal", .012, .004, right)
    _panel(m, p+n*.009, .061, .113, .013, "Steel", .006, .002, right)
    _panel(m, p+n*.013, .049, .076, .008, "Keel", .004, .002, right)
    _panel(m, p+n*.018+Z*.007, .035, .043, .008, "Copper", .004, .002, right)
    for z in (-.045, .046):
        a = p + n*.014 + Z*z
        m.pipe(a-right*.034, a+right*.034, .006, "Bronze", 10)
    if strap:
        for sign in (-1, 1):
            a = p+Z*(sign*.116)-n*.012
            _panel(m, a, .055, .126, .027, "Seal", .003, .003, right)
            _panel(m, a+n*.004, .041, .119, .009, "Copper", .002, .001, right)


def _cargo_frame(m, cold):
    for s in (-1., 1.):
        # A load spine on the side, two shoes and a rectangular catch.
        _panel(m, (s*.365, -.158, 0.), .052, .397, .352, "Keel", .011, .004)
        for t in (-1., 1.):
            corner = np.array((s*.348, -.193, t*.163))
            _panel(m, corner, .09, .087, .398, "Slate", .014, .006)
            _panel(m, corner-Y*.005, .064, .063, .02, "Seal", .01, .003)
            m.keeper(corner-Y*.006, -Y, .016, "Bronze", 10)
        _panel(m, (.0, -.173, s*.182), .716, .043, .364, "Steel", .01, .004)
        _panel(m, (.0, -.175, s*.183), .466, .028, .005, "Wave" if cold else "Keel", .004, .001)
    _panel(m, (.269, -.188, .117), .071, .019, .035, "Seal", .003)
    _panel(m, (.269, -.191, .117), .055, .009, .006, "Lock", .002)


def case():
    m = Mesh()
    _cargo_frame(m, False)
    _panel(m, (0., -.146, 0.), .708, .357, .338, "Ceramic", .032, .008)
    _panel(m, (0., -.15, -.019), .684, .017, .015, "Seal", .003)
    for s in (-1., 1.):
        _buckles(m, np.array([s*.187, -.17, 0.]), X)
        for k in (-1., 1.):
            _panel(m, (s*.265, -.151, k*.064), .065, .052, .015, "Slate", .009)
            for z in (-.013, 0., .013):
                _panel(m, (s*.265, -.154, k*.064+z), .048, .005, .004, "Seal", .001, .001)
    _serial(m, np.array([0., -.149, -.09]), X, "7253", 1.09, "Steel")
    _panel(m, (0., -.156, .065), .225, .098, .018, "Seal", .02, .003)
    _handle(m, np.array((0., -.196, .068)), X, .146, .014)
    return m


def cold_cell():
    """Insulated triad with individual feed couplers and retaining rail."""
    m = Mesh()
    _cargo_frame(m, True)
    _panel(m, (.0, .078, .0), .693, .361, .114, "Wave", .014, .004)
    for i in (-1., 0., 1.):
        p = np.array((i*.201, -.035, .0))
        m.loft([disc(p+Z*z, Z, r, 24) for z,r in (
            (-.163,.071),(-.15,.087),(-.13,.094),(.128,.094),(.148,.075),(.153,.046))], "Ceramic")
        for a, b, r, paint in (
            (-.17,-.149,.079,"Seal"),(-.089,-.067,.097,"Slate"),
            (.048,.071,.097,"Wave"),(.129,.149,.089,"Steel"),(.149,.166,.049,"Bronze")):
            m.pipe(p+Z*a, p+Z*b, r, paint, 24)
        _panel(m, p-Y*.095+Z*.09, .042, .018, .006, "Keel", .003)
        _panel(m, p-Y*.099+Z*.09, .032, .007, .005, "Cool", .002)
    for s in (-1., 1.):
        m.pipe((-.36, -.16, s*.04), (.36, -.16, s*.04), .015, "Steel")
        for k in (-1., 1.):
            m.pipe((k*.325, -.16, s*.04), (k*.351, -.16, s*.04), .028, "Keel")
    _serial(m, np.array((.0, -.179, .0)), X, "COLD", 1.24)
    return m


def soft_case():
    """Folded supply roll under a pair of woven straps."""
    m = Mesh()
    _cargo_frame(m, False)
    profiles = []
    for x in np.linspace(-.332, .332, 31):
        grip = (abs(x)-.175)/.034
        h = .304 - .061*math.exp(-grip*grip) + math.sin(101*x)*.007
        d = .332 - .035*math.exp(-grip*grip) + math.cos(76*x)*.006
        profiles.append(ring((x, .016, .0), Y, Z, d, h, .048))
    m.loft(profiles, "Copper")
    for s in (-1., 1.):
        p = np.array([s*.175, -.159, 0.])
        _buckles(m, p, X, False)
        m.sleeve([ring((p[0]+a, .014, .0), Y, Z, .352, .323, .047) for a in (-.023,.023)],
                 [ring((p[0]+a, .014, .0), Y, Z, .33, .307, .039) for a in (-.023,.023)], "Seal")
    _panel(m, (.0, -.169, .0), .211, .255, .045, "Keel", .024, .004)
    _panel(m, (.0, -.18, .0), .185, .228, .014, "Wave", .019, .004)
    _serial(m, np.array((0., -.185, -.053)), X, "KIT", .83)
    crest(m, np.array((0., -.183, .042)), X, Z, .12, "Ceramic", "Bronze")
    return m


def _rack(m):
    # The lower pair of rails ride clear of the original cargo grid stops.
    # Leave the starboard service bays and both junction boxes accessible.
    for i in range(4):
        x = CASE_STATIONS[0] - .437 + .874*i
        for y in (.705, 1.09):
            m.box((x, y, .674), (.061, .084, 1.132), "Keel", .013, .008)
            if y < 1.:
                _panel(m, (x, .659, .675), .029, 1.075, .011, "Steel", .006, .002)
                for z in (.315, .528, .81, 1.032):
                    m.keeper(np.array([x, .658, z]), -Y, .009, "Bronze")
        m.box((x, .895, .092), (.079, .447, .182), "Slate", .013, .01)
        for z in (.17, .675, 1.183):
            m.box((x, .9, z), (.067, .489, .061), "Steel", .009, .003)
    for z in (.173, .677, 1.182):
        _panel(m, (-3.38, .642, z), 2.709, .069, .487, "Slate", .013, .007)
        _panel(m, (-3.38, .635, z), 2.656, .041, .012, "Keel", .008, .002)
        for x in CASE_STATIONS:
            _panel(m, (x, .633, z), .682, .023, .009, "Bronze", .004, .001)
            for s in (-1., 1.):
                a = np.array((x+s*.366, .627, z))
                _panel(m, a, .052, .044, .022, "Keel", .009)
                m.keeper(a-Y*.001, -Y, .011, "Steel", 10)
    for col, x in enumerate(CASE_STATIONS):
        for row,z in enumerate(CASE_HEIGHTS):
            _panel(m, (x, .625, z-.253), .127, .063, .013, "Seal", .009)
            pw.ticks(m, (x, .622, z-.253), X, Z, row*3+col+1, .034, "Ceramic")
            for s in (-1., 1.):
                rail = x + s*.269
                m.box((rail, .894, z-.208), (.038, .433, .027), "Seal", .008)
                # Diagonal white alignment arrows line up with a case's feet.
                a = np.array([rail, .629, z-.253])
                m.face((a-X*.015-Z*.008, a+X*.015-Z*.008, a+Z*.009), "Ceramic", -Y)
            # Backs of empty slots carry a dark retention plate, plugs and
            # a spring-loaded centre pin. They're visible as stores are moved.
            _panel(m, (x, 1.139, z), .809, .435, .031, "Carbon", .031, .005)
            _panel(m, (x, 1.128, z), .742, .361, .015, "Keel", .041, .004)
            for s in (-1., 1.):
                a = np.array((x+s*.234, 1.117, z))
                _panel(m, a, .097, .303, .014, "Slate", .015, .003)
                for t in (-1., 1.):
                    _panel(m, a+Z*(t*.072)-Y*.004, .042, .095, .009, "Seal", .012)
            p = np.array((x, 1.125, z))
            m.pipe(p, p-Y*.009, .103, "Seal", 16)
            m.pipe(p-Y*.009, p-Y*.011, .079, "Steel", 16)
            m.pipe(p-Y*.011, p-Y*.013, .058, "Keel", 16)
            m.keeper(p-Y*.013, -Y, .031, "Bronze", 12)
    # Wide padded ledge and recessed cargo strip. Bevelled corners stay out
    # of the aisle at the front and back of the rack.
    m.box((-3.38, .90, 1.229), (2.73, .547, .046), "Seal", .056, .008)
    for x in CASE_STATIONS:
        _panel(m, (x, .627, 1.23), .738, .024, .012, "Wave", .005)
        m.box((x,.769,1.252),(.465,.124,.006),"Keel",.012,.002)
        for t in (-1.,1.):
            for k in range(6):
                m.box((x+t*(.093+k*.021),.768,1.256),(.009,.068,.003),"Steel",.002)
        crest(m,np.array([x,.769,1.257]),X,Y,.096,"Slate","Copper")
        for s in (-1., 1.):
            _panel(m, (x+s*.292, .623, 1.23), .089, .009, .007, "Cool", .002)
        for s in (-1., 1.):
            p = np.array((x+s*.318, .69, 1.252))
            m.keeper(p, Z, .012, "Steel")
    # Side shields provide a handhold for a pilot coming up the ramp.
    for sign in (-1.,1.):
        r = Y*sign
        n = X*sign
        p = np.array((-3.38, .894, .657)) + n*1.349
        _panel(m,p,.482,1.114,.043,"Slate",.039,.007,r)
        _panel(m,p+n*.005,.419,1.056,.017,"Wave",.024,.005,r)
        _panel(m,p+n*.01,.365,.989,.014,"Keel",.019,.003,r)
        a = p+n*.012-Y*.097
        for z in (-.21,.21):
            m.pipe(a+Z*z,a+n*.068+Z*z,.018,"Steel")
            m.pipe(a+Z*z,a+n*.007+Z*z,.031,"Bronze")
        m.pipe(a+n*.068-Z*.217,a+n*.068+Z*.217,.018,"Steel")
        m.pipe(a+n*.068-Z*.163,a+n*.068+Z*.163,.024,"Seal",14)
        for z in (-.174,.165):
            m.pipe(a+n*.068+Z*z,a+n*.068+Z*(z+.011),.023,"Copper",14)
        _serial(m,p+n*.012-Z*.32,r,"C 06",1.24)
        crest(m,p+n*.014+Z*.339,r,Z,.195,"Ceramic","Copper")
        for i in range(6):
            _panel(m,p+n*.015+Y*.062+Z*((i-2.5)*.054),.15,.023,.012,"Steel",.004,.002,r)
        pw.arrows(m,p+n*.015-Z*.428,r,Z,.034,3,"Ceramic")
        for i in (-1.,1.):
            for j in (-1.,1.):
                m.keeper(p+n*.008+Y*(i*.201)+Z*(j*.511),n,.011,"Bronze",12)
    # Contrasting markings at the deck give the rack a readable footprint.
    p = np.array([-3.38,.615,.012])
    m.box(p,(2.778,.095,.017),"Keel",.015,.003)
    for i in range(22):
        a = p+X*((i-10.5)*.121)+Z*.009
        m.face([a + X*x + Y*y for x,y in ((-.05,-.035),(-.003,-.035),(.05,.035),(.003,.035))],
               "Copper" if 1 < i < 20 else "Ceramic", Z)


def _terminal(m):
    # The reader toes toward a pilot just inside the cargo entrance. It is
    # painted in engine on a 67.2 x 42 cm quad at exactly this front plane.
    right = SCREEN_RIGHT
    front = np.cross(right, Z)
    c = SCREEN_CENTER

    def pt(u, v, depth):
        return c+right*u+Z*v+front*depth

    def plate(w, h, d, depth, paint, u=0., v=0., cut=.014):
        _panel(m, pt(u, v, depth), w, h, d, paint, cut, .004, right)

    plate(.908, .679, .132, -.078, "Seal", cut=.045)
    plate(.851, .624, .089, -.013, "Slate", cut=.046)
    plate(.794, .533, .037, -.007, "Keel", cut=.023)
    m.sleeve([ring(pt(0.,0.,d), right, Z, .738, .483, .018) for d in (-.015,.013)],
             [ring(pt(0.,0.,d), right, Z, .678, .426, .004) for d in (-.015,.013)], "Steel", "Seal")
    plate(.682, .433, .017, -.004, "Carbon", cut=.005)
    for s in (-1., 1.):
        for t in (-1., 1.):
            p = pt(s*.389, t*.24, -.006)
            m.keeper(p, front, .011, "Bronze", 12)
        for v in (-.154, -.112, -.07, -.028, .014, .056, .098, .14):
            plate(.032, .011, .005, -.004, "Seal", s*.383, v, .003)
        plate(.084, .024, .019, -.006, "Copper", s*.329, -.28, .005)
        plate(.108, .033, .021, -.004, "Keel", s*.286, .279, .005)
        plate(.077, .01, .006, -.001, "Cool", s*.286, .279, .003)
    pw.sign(m, "crate", pt(0., .280, -.008), right, Z, .046, "Ceramic")
    # Captive lower bracket and the pair of pivots bolted to the shelf.
    for s in (-1.,1.):
        a = pt(s*.244, -.315, -.093)
        m.box(a-Z*.031, (.123,.147,.111), "Keel", .014, .006)
        m.pipe(a-X*.074, a+X*.074, .041, "Steel", 16)
    # Scanner and lever beside the reader.
    p = np.array((-3.286, 1.103, 1.548))
    _panel(m, p, .309, .493, .101, "Seal", .029, .004)
    _panel(m, p-Y*.019, .267, .456, .036, "Wave", .027, .005)
    _panel(m, p-Y*.025+Z*.096, .228, .199, .011, "Keel", .013)
    for i in range(6):
        for j in range(2):
            a = p+X*((i-2.5)*.033)+Z*(.066+j*.074)-Y*.031
            _panel(m, a, .018, .044, .015, "Slate", .003)
            _panel(m, a-Y*.002, .01, .025, .004, "Lock" if i<4 else "Copper", .002)
    _serial(m, p-Y*.023-Z*.103, X, "C-12", 1.12)
    _handle(m, p-Y*.069-Z*.173, X, .169, .015)
    # A flexible cable bends around the screen edge to the upper service loom.
    line = [pt(.426,.061,-.109), (-3.518,1.054,1.71), (-3.406,1.05,1.886),
            (-3.342,1.079,1.896), (-3.22,1.109,1.849), (-3.218,1.142,1.694)]
    for i, (a,b) in enumerate(zip(line,line[1:])):
        v = norm(np.subtract(b,a))
        m.pipe(a-v*.009,b+v*.009,.019,"Seal",12)
        m.pipe(a-v*.011,a+v*.017,.023,"Bronze" if i%2 else "Steel",12)
    # The independent safety handle is usable with the reader powered down.
    p = np.array((-2.492,1.077,1.602))
    _panel(m,p,.636,.328,.135,"Keel",.032,.008)
    _panel(m,p-Y*.013,.598,.286,.028,"Wave",.026,.005)
    _panel(m,p-Y*.025,.315,.21,.018,"Seal",.024,.004)
    _handle(m,p-Y*.079,X,.233,.026,"Copper")
    for s in (-1.,1.):
        a = p+X*(.226*s)-Y*.017
        pw.sign(m,"ramp",a+Z*.061,X,Z,.044,"Ceramic")
        for z,paint in ((.012,"Lock"),(-.02,"Amber")):
            _panel(m,a+Z*z,.074,.019,.011,paint,.003)
        m.keeper(a-Z*.086,-Y,.013,"Steel")


def _relay_doors(m, *, hab_reader=False):
    # Existing kit junction doors sit open at 148 degrees. Fit identification
    # cards and catches to the blank inner faces without displacing the hinges.
    for x, z, s, size, label in ((-5.55,.92,1.,.86,"air"), (-5.55,.92,-1.,.86,"air"),
                                  (-1.26,.86,1.,.92,"crate"), (1.48,.92,-1.,.84,"bed")):
        if label == "bed" and hab_reader:
            continue
        r = math.radians(32.)
        right = np.array((math.cos(r), math.sin(r), 0.))*s
        n = np.cross(right, Z)
        p = np.array((x, s*1.18, z)) + (np.array((-.275*s,-.18*s,.36))-right*.265)*size
        _panel(m,p+n*.009,.35,.421,.017,"Keel",.032,.004,right)
        _panel(m,p+n*.016,.305,.365,.011,"Carbon",.022,.003,right)
        pw.sign(m, label, p+n*.018+Z*.122, right, Z, .054, "Ceramic")
        for i in range(5):
            a = p-Z*(.027*i-.063)+n*.017
            _panel(m,a,.245,.016,.006,"Slate",.002,.001,right)
            for j in range(2+i%3):
                _panel(m,a+right*(j*.052-.086)+n*.002,.033,.008,.004,
                       "Copper" if j<1 else "Steel",.001,.001,right)
        _serial(m, p-Z*.113+n*.02, right, "TY-35", 1.15)
        for h in (-1.,1.):
            m.keeper(p+n*.009+right*(.149*h)+Z*(.181*h),n,.01,"Steel",10)
        # Recess-mounted signal repeater sits above the original open box.
        base = np.array((x,s*1.02,z+.891))
        if label.startswith("AIR"):
            _panel(m,base,.699,.138,.178,"Carbon",.021,.003,X*s)
            for a in range(8):
                q = base+X*(s*(a-3.5)*.073)+Y*(-s*.009)
                _panel(m,q,.049,.054,.018,"Wave",.007,.002,X*s)
                _panel(m,q+Y*(-s*.005),.032,.032,.01,"Lock" if a<6 else "Amber",.003,.001,X*s)


def _services(m):
    # Each panel sits just to the right of the original service indicators.
    for x,s,y,z,label in (
            (.18,1,1.146,1.746,"power"),(1.38,1,1.146,1.746,"shield"),
            (2.58,1,1.146,1.746,"cooling"),(3.78,1,1.146,1.746,"avionics"),
            (3.96,-1,1.148,1.682,"air"),(-3.85,-1,1.146,1.746,"charge"),
            (-2.25,-1,.921,1.475,"jump")):
        right = X*s
        n = -Y*s
        p = np.array((x, s*y, z))+right*(0. if label == "jump" else .229)
        _panel(m,p,.300,.072,.040,"Keel",.013,.004,right)
        _panel(m,p+n*.003,.250,.047,.007,"Seal",.006,.002,right)
        pw.sign(m,label,p+n*.005-right*.088,right,Z,.036,"Ceramic",.075)
        for i in range(8):
            _panel(m,p+n*.005+right*(-.040+i*.0205),.0135,.007,.003,"Slate",.002,.0008,right)
        for sign in (-1.,1.):
            m.keeper(p+n*.001+right*.1375*sign,n,.005,"Bronze")
    # Small index labels, clipped service cable and upper status strip.
    for i, x in enumerate((.18,1.38,2.58,3.78)):
        p = np.array((x,1.144,.088))
        _panel(m,p,.914,.097,.066,"Carbon",.011,.004)
        _serial(m, p-X*.292-Y*.005, X, f"SYS {i+1}", 1.1)
        for j in range(5):
            a = p+X*(.069*j+.063)-Y*.004
            _panel(m,a,.046,.028,.009,"Copper" if j<2 else "Slate")
        for sign in (-1.,1.):
            m.keeper(p+X*(.43*sign),-Y,.009)
        base = np.array((x,1.021,1.935))
        m.pipe(base-X*.563,base+X*.563,.023,"Seal",12)
        for t in (-.485, -.441, .197, .243):
            m.pipe(base+X*t,base+X*(t+.018),.03,"Bronze",12)
        m.pipe(base-X*.114,base+X*.114,.026,"Wave",12)
        _panel(m,base-Y*.028,.102,.011,.007,"Cool",.002,.001)
    # Vertical grip with insulating sleeve at the flight bulkhead.
    for x in (.775, 1.983, 3.186):
        for z in (.473,1.29):
            a = np.array((x,1.124,z))
            _panel(m,a,.101,.147,.065,"Keel",.012,.004)
            m.pipe(a,a-Y*.075,.023,"Bronze")
            for h in (-.054,.054):
                m.keeper(a+Z*h,-Y,.008)
        m.pipe((x,1.049,.46),(x,1.049,1.303),.017,"Steel")
        m.pipe((x,1.049,.638),(x,1.049,1.125),.024,"Seal")
        for z in (.638,1.116):
            m.pipe((x,1.049,z),(x,1.049,z+.012),.026,"Copper")
    # Thin light diffusers trace the lower foot rail.
    for s in (-1.,1.):
        for left, right in ((-.46,.625),(.798,1.878),(2.006,3.085),(3.249,4.327)):
            c = np.array(((left+right)*.5, s*.934, .014))
            m.box(c,(right-left,.041,.022),"Seal",.005,.003)
            m.box(c+Z*.012,(right-left-.058,.012,.007),"Bronze",.003,.001)
            for k in range(-2,3):
                m.box(c+X*(k*.179)+Z*.018,(.041,.01,.006),"Lamp",.002,.001)


def _berth(m, *, fitted_linen=False):
    right = -X
    # Mechanical privacy screen running behind the original upper fascia.
    for side in (-1.,1.):
        a = np.array((2.55+side*.887,-1.032,1.141))
        _panel(m,a,.052,1.39,.202,"Slate",.012,.004,right)
        _panel(m,a+Y*.004,.018,1.278,.012,"Carbon",.003,.002,right)
        for z in (-.65,-.393,.423,.617):
            m.keeper(a+Z*z,Y,.008,"Bronze")
    # Leave the exposed handwheel of the pressure feed clear of the sign.
    p = np.array((3.031,-.97,2.049) if fitted_linen else (2.541,-.97,2.043))
    _panel(m,p,.698 if fitted_linen else .862,.138 if fitted_linen else .165,.039,"Keel",.022,.005,right)
    pw.sign(m,"bed",p+Y*.003,right,Z,.086,"Ceramic")
    for s in (-1.,1.):
        m.keeper(p+X*(s*(.319 if fitted_linen else .394)),Y,.013)
        if fitted_linen:
            continue
        for i in range(3):
            _panel(m,p+X*(s*(.504+.058*i)),.036,.083,.023,"Wave" if i<2 else "Copper",.009,.003,right)
    # A vent and two shallow bins above the sleeper.
    _panel(m,(2.548,-1.736,1.268),1.657,.842,.068,"Keel",.064,.01,right)
    for i in range(7):
        _panel(m,(2.189,-1.715,1.153+.046*i),.539,.028,.028,"Slate",.006,.003,right)
    _panel(m,(2.862,-1.713,1.302),.618,.416,.04,"Wave",.024,.005,right)
    for i,(w,h,paint) in enumerate(((.12,.31,"Ceramic"),(.08,.313,"Keel"),(.097,.365,"Copper"),
                                  (.083,.277,"Slate"),(.106,.346,"Seal"))):
        v=np.array((2.633+.111*i,-1.622+(i%3)*.008,1.076+h*.5))
        _panel(m,v,w,h,.089,paint,.006,.002,right)
        _panel(m,v+Y*.004+Z*(.49*h-.035),w*.79,.016,.012,"Steel",.003,.001,right)
        _panel(m,v+Y*.005+Z*(.49*h-.076),w*.52,.030,.004,"Keel" if i==0 else "Ceramic",.004,.001,right)
    _panel(m,(2.851,-1.574,1.062),.655,.055,.183,"Steel",.007,.003,right)
    _panel(m,(2.851,-1.589,1.178),.653,.062,.043,"Keel",.006,.003,right)
    for x in (2.551,3.147):
        _panel(m,(x,-1.596,1.178),.042,.207,.136,"Steel",.006,.003,right)
        m.keeper(np.array([x,-1.589,1.178]),Y,.011,"Bronze",10)
    # A warm reading lamp and a thermal flask. Keep the occupied bed surface
    # untouched so the blanket and bolster remain visible.
    p=np.array((3.147,-1.506,1.49))
    m.pipe(p-X*.219,p+X*.084,.042,"Bronze",18)
    m.pipe(p-X*.193,p+X*.058,.044,"Drive",18)
    for s in (-.216,.073):
        a=p+X*s
        m.pipe(a,a-Y*.25,.019,"Steel")
    _panel(m,(3.213,-1.449,.932),.292,.064,.324,"Slate",.016,.005,right)
    p=np.array((3.24,-1.527,.966))
    m.loft([disc(p+Z*z,Z,r,20) for z,r in ((0.,.044),(.007,.049),(.183,.049),(.204,.034))],"Steel")
    m.pipe(p+Z*.037,p+Z*.143,.051,"Wave",20)
    m.pipe(p+Z*.2,p+Z*.23,.038,"Seal",20)
    m.pipe(p+Z*.207,p+Z*.214,.04,"Copper",20)
    m.pipe(p-Z*.004,p+Z*.028,.064,"Seal",20)
    if not fitted_linen:
        _folded_blanket(m)
    _switches(m)
    if not fitted_linen:
        _fixed_drawers(m)


def _folded_blanket(m):
    right = -X
    # Folded travel blanket. Curved loft sections at varying widths create
    # wrinkles, pinched seams at the ends and a soft rolled edge on each fold.
    for i in range(2):
        profiles = []
        c = np.array([2.076+i*.009,-1.509,.623+i*.096])
        for x in np.linspace(-.217,.217,24):
            crimp = 1.-.32*math.pow(x/.217,10)
            y = .004*math.sin(64*x) + .002*math.cos(117*x)
            height = .099*crimp + .007*math.sin(76*x + i*.76)
            profiles.append(ring(c+X*x+Y*y+Z*(y*.65),Y,Z,.421+.009*math.cos(54*x),height,.032))
        m.loft(profiles,"Slate" if not i else "Wave")
        line = [a[0]+Y*.0015+Z*.009 for a in profiles]
        for a,b in zip(line,line[1:]):
            m.pipe(a,b,.003,"Ceramic",6)
    for x in (1.962,2.184):
        m.sleeve([ring((x+a,-1.51,.67),Y,Z,.447,.22,.047) for a in (-.018,.018)],
                 [ring((x+a,-1.51,.67),Y,Z,.424,.206,.039) for a in (-.018,.018)], "Seal")
        _panel(m,(x,-1.281,.658),.056,.058,.017,"Bronze",.004,.002,right)
        _panel(m,(x,-1.277,.658),.039,.027,.011,"Seal",.002,.001,right)


def _switches(m):
    right = -X
    # Physical switches are in reach from the aisle, even when shut.
    p=np.array((3.508,-.949,1.384))
    _panel(m,p,.148,.469,.113,"Keel",.022,.005,right)
    for s,label,color in ((1.,"lamp","Drive"),(-1.,"bed","Cool")):
        a = p+Z*(.098*s)
        _panel(m,a+Y*.008,.107,.144,.014,"Seal",.012,.003,right)
        _panel(m,a+Y*.016-Z*.016,.076,.056,.015,"Wave",.009,.004,right)
        _panel(m,a+Y*.018-Z*.016,.039,.007,.006,color,.002,.001,right)
        pw.sign(m,label,a+Y*.011+Z*.039,right,Z,.038,"Ceramic",.075)
        m.keeper(p+Z*(.209*s),Y,.011,"Bronze")


def _fixed_drawers(m):
    right = -X
    # Ordinary drawers under the bunk are a second access to the same hold.
    for x, label in ((2.03,"wrench"),(3.07,"jar")):
        p=np.array((x,-.95,.183))
        _panel(m,p,.732,.142,.084,"Keel",.021,.004,right)
        _panel(m,p+Y*.003,.674,.117,.013,"Carbon",.016,.003,right)
        pw.sign(m,label,p+Y*.006-X*.171,right,Z,.058,"Ceramic")
        _handle(m,p+Y*.044+X*.148,right,.213,.016)


def shade():
    # One telescoping leaf. The cabin rig instantiates four identical pieces.
    m=Mesh()
    _panel(m,(.0,.0,.0),1.77,.353,.018,"Keel",.009,.003,-X)
    _panel(m,(.0,.003,.0),1.711,.304,.011,"Slate",.023,.003,-X)
    _panel(m,(.0,.006,.0),1.63,.233,.008,"Wave",.032,.002,-X)
    for sign in (-1.,1.):
        _panel(m,(.0,.005,sign*.158),1.726,.012,.009,"Steel",.003,.001,-X)
        for k in range(3):
            _panel(m,(sign*.636,.008,(k-1)*.051),.186,.018,.006,"Keel",.006,.002,-X)
        for k in (-1.,1.):
            m.keeper(np.array([sign*.835,.003,k*.081]),Y,.007)
    crest(m,np.array([0.,.009,.0]),-X,Z,.203,"Steel","Bronze")
    return m


def _workstation(m, *, tools=True):
    # Ship status and kit checks beside the cot. The central fold-down shelf
    # shares its hinge position with the runtime rig.
    r=-X
    p=np.array((.572,-1.134,1.432))
    _panel(m,p-Y*.014,.906,.523,.131,"Keel",.055,.011,r)
    _panel(m,p-Y*.006,.807,.479,.032,"Slate",.029,.005,r)
    _panel(m,p-Y*.003,.686,.427,.012,"Seal",.009,.003,r)
    _panel(m,p+Z*.305,.729,.126,.147,"Seal",.013,.005,r)
    pw.sign(m,"turbine",p+Y*.003+Z*.306-r*.285,r,Z,.074,"Ceramic")
    for i in range(12):
        _panel(m,p+Y*.004+Z*.306+r*(-.195+i*.044),.030,.013,.006,"Slate",.004,.0015,r)
    for s in (-1.,1.):
        a = p+X*(s*.366)
        for t in (-1.,1.):
            m.keeper(a+Z*(t*.192)-Y*.006,Y,.013,"Bronze")
        for i in range(6):
            _panel(m,a+Z*((i-2.5)*.041),.041,.02,.018,"Slate",.005,.001,r)
            _panel(m,a+Z*((i-2.5)*.041)+Y*.003,.031,.008,.004,"Cool" if i<4 else "Copper",.002,.001,r)
    # Captive tool board revealed with the shelf lowered.
    p=np.array([.573,-1.154,.927])
    _panel(m,p,.922,.432,.15,"Seal",.036,.007,r)
    for i in range(6 if tools else 0):
        a=p+X*(.127*(i-2.5))
        _panel(m,a+Y*.006,.101,.314,.018,"Keel",.016,.004,r)
        for s in (-1.,1.):
            m.keeper(a+Y*.006+Z*(s*.126),Y,.007,"Steel")
        a+=Y*.025
        m.pipe(a-Z*.106,a+Z*.103,.013,"Steel")
        m.pipe(a-Z*.085,a+Z*.025,.024,"Wave" if i%2 else "Copper")
        for h in (-.094,.016):
            m.pipe(a+Z*h,a+Z*(h+.014),.026,"Bronze")
    for s in (-1.,1.):
        p=np.array((.573+s*.429,-1.087,.724))
        _panel(m,p,.089,.126,.171,"Slate",.015,.004,r)
        m.pipe(p-X*.03+Y*.015,p+X*.03+Y*.015,.028,"Bronze",16)
        a=p+Z*.229+X*(s*.038)
        _panel(m,a,.07,.351,.134,"Keel",.016,.004,r)
        _panel(m,a+Y*.006,.048,.303,.021,"Steel",.009,.003,r)
        for t in (-1.,1.):
            m.keeper(a+Y*.009+Z*(.133*t),Y,.01,"Bronze")
        _panel(m,a+Y*.013,.023,.145,.018,"Wave",.005,.002,r)
    # Kick plate, lower cable vents and a small index card.
    p=np.array((.572,-1.173,.357))
    _panel(m,p,1.084,.5,.063,"Keel",.045,.006,r)
    for i in range(12):
        a=p+X*((i-5.5)*.052)
        _panel(m,a+Y*.006,.026,.296,.013,"Seal",.011,.003,r)
        _panel(m,a+Y*.01,.011,.237,.009,"Steel",.005,.003,r)
    _serial(m,p-X*.431+Y*.005,r,"SVC")


def desk():
    m=Mesh()
    z=.20
    _panel(m,(0.,.022,z),.804,.399,.045,"Keel",.034,.006,-X)
    _panel(m,(0.,.027,z),.718,.342,.013,"Wave",.041,.004,-X)
    _panel(m,(0.,.029,z),.599,.258,.012,"Carbon",.032,.002,-X)
    pw.sign(m,"wrench",(.0,.032,z-.056),-X,Z,.060,"Ceramic")
    _handle(m,np.array([0.,.074,z+.061]),-X,.242,.019,"Copper")
    m.pipe((-.419,.0,.0),(.419,.0,.0),.024,"Slate",16)
    for s in (-1.,1.):
        for t in (-1.,1.):
            m.keeper(np.array([s*.328,.027,z+t*.129]),Y,.01,"Bronze")
        p=np.array([s*.291,0.,0.])
        m.pipe(p-X*.052,p+X*.052,.026,"Steel",16)
    # The reverse face becomes the upper surface with the desk down.
    _panel(m,(0.,-.025,z),.735,.34,.016,"Slate",.027,.004)
    _panel(m,(0.,-.028,z),.693,.292,.007,"Seal",.023,.002)
    for s in (-1.,1.):
        _panel(m,(s*.3,-.031,z),.015,.239,.006,"Bronze",.003,.001)
        for j in range(10):
            _panel(m,(s*(.268-j*.021),-.03,z-.112),.007,.018,.004,"Steel",.001,.001)
    crest(m,np.array([0.,-.031,z]),-X,-Z,.189,"Slate","Copper")
    for s in (-1.,1.):
        p = np.array([s*.354,-.043,z])
        m.pipe(p-Z*.127,p+Z*.127,.01,"Steel",12)
        for t in (-1.,1.):
            a = p+Z*.117*t
            m.pipe(a,a+Y*.023,.014,"Bronze",12)
    return m


def cabin():
    m=Mesh()
    for kit in (_relay_doors, _rack, _terminal, _services, _berth, _workstation):
        kit(m)
    return m


def build(output=OUTPUT):
    report = {"palette": PALETTE, "meshes": {}, "reader_center_bl": SCREEN_CENTER.tolist(),
              "cases_x_m": list(CASE_STATIONS), "cases_z_m": list(CASE_HEIGHTS)}
    for suffix, factory in (("cabin", cabin), ("case", case), ("cell", cold_cell), ("satchel", soft_case),
                             ("desk", desk), ("shade", shade)):
        mesh = factory()
        doc = Glb()
        name = "wyvern_" + suffix
        stats = mesh.add_to(doc, name, PALETTE)
        filename = name + ".glb"
        if len(doc.slots)>14:
            raise ValueError(f"{filename} exceeds the material budget")
        doc.write(output / filename)
        stats.update(filename=filename, triangles=doc.triangles(), slots=len(doc.slots))
        report["meshes"][suffix] = stats
        print(f"{filename}  {stats['triangles']:,} triangles  {len(doc.slots)} slots")
    (output/"manifest.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",encoding="utf8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    build(parser.parse_args().output)
