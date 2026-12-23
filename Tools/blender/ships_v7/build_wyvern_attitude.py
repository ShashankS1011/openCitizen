"""Wyvern flight instruments. Gyro, drift ball and overheads.

The moving parts use their physical axes as origins. The housing uses
the hull frame. X is forward, Y port, Z up, metres throughout.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

if __package__:
    from . import wyvern_panelwork as pw
    from .build_wyvern_refit import PALETTE, YARD, crest, mark, mfd_frame
    from .wyvern_refit_mesh import Glb, Mesh, disc, norm, ring
    from .wyvern_ink import engrave
    from .wyvern_coaming import casing
else:
    import wyvern_panelwork as pw
    from build_wyvern_refit import PALETTE, YARD, crest, mark, mfd_frame
    from wyvern_refit_mesh import Glb, Mesh, disc, norm, ring
    from wyvern_ink import engrave
    from wyvern_coaming import casing

OUTPUT = YARD / "wyvern_attitude"
X, Y, Z = np.eye(3)
CENTRE = np.array([7.653, 0., 1.034])
TILT = math.radians(23.65)
RADIUS = .078
RIGHT = -Y
FRONT = -X*math.cos(TILT) + Z*math.sin(TILT)
UP = X*math.sin(TILT) + Z*math.cos(TILT)
BASIS = (RIGHT, UP, FRONT)
BOWL = (-.094, .065)
BALL_RADIUS = .0068
BALL_TRAVEL = .038
BOWL_LIFT = .0032


def on_dial(u, v, depth):
    return CENTRE + u*RIGHT + v*UP + depth*FRONT


def _sphere(m, radius, count, lower, upper):
    n = count//4
    for half in (-1., 1.):
        a = np.linspace(0., math.pi*.5, n+1)
        circles = [disc(Z*half*(radius*math.sin(t)), Z, radius*math.cos(t), count) for t in a[:-1]]
        paint = lower if half < 0 else upper
        m.loft(circles, paint, cap=False)
        for i in range(count):
            m.face([circles[-1][i-1], circles[-1][i], half*Z*radius], paint, half*Z)


def _patch(m, x0, x1, y0, y1, paint, height=.00031):
    """Longitude and latitude in degrees, measured from the pilot's meridian."""
    def point(x, y):
        phi, theta = math.radians(x), math.radians(y)
        across = -X*math.cos(phi) + RIGHT*math.sin(phi)
        return (across*math.cos(theta) + Z*math.sin(theta)) * (RADIUS+height)
    lon = np.linspace(x0, x1, int(math.ceil((x1-x0)/3.))+1)
    lat = np.linspace(y0, y1, int(math.ceil((y1-y0)/3.))+1)
    for a, b in zip(lon, lon[1:]):
        for c, d in zip(lat, lat[1:]):
            points = [point(a, c), point(b, c), point(b, d), point(a, d)]
            m.face(points, paint, points[0])


def _face_value(m, value, sign):
    """Project each corner of a numeral onto the enamel."""
    a = math.radians(value)
    l = math.radians(27.5*sign)
    x = -X*math.cos(l) + RIGHT*math.sin(l)
    axis = RIGHT*math.cos(l) + X*math.sin(l)
    normal = x*math.cos(a) + Z*math.sin(a)
    upright = Z*math.cos(a) - x*math.sin(a)
    digits = Mesh()
    engrave(digits,str(int(abs(value))),normal*RADIUS,axis,upright,.0142,"Cool",18.,.17,2)
    for stroke in digits.groups["Cool"]:
        m.face([norm(p)*(RADIUS+.00085) for p in stroke], "Cool", normal)


def globe():
    """Ball with a continuous horizon. The climb ladder is solid, the
    descent ladder broken. A second meridian carries the inverted horizon.

    The ball is about 100 pixels across from the pilot's eye at 1080p, 1.6 mm
    of enamel to a pixel. Figures every 20 degrees at 14 mm are legible there;
    every 10 degrees at 8 mm they were specks.
    """
    m = Mesh()
    _sphere(m, RADIUS, 96, "Amber", "Drive")
    _patch(m, -180., 180., -1.2, 1.2, "Cool")
    for s in (-1., 1.):
        for side in (-1., 1.):
            # Turning over the pole brings the rear ladder into view.
            for angle in range(5, 90, 5):
                latitude = s*angle
                major = angle % 10 == 0
                def bar(a, b, v0, v1, paint):
                    u = sorted((a*side, b*side))
                    _patch(m, *u, v0, v1, paint)
                if major:
                    figure = angle % 20 == 0 and angle <= 60
                    begin, end = (3., 15.) if figure else (3., 11.) if angle <= 50 else (5., 25.)
                    if s < 0:
                        for offset in (0., .58):
                            start = begin + offset*(end-begin)
                            bar(start, start+.42*(end-begin), latitude-.85, latitude+.85, "Cool")
                    else:
                        bar(begin, end, latitude-.85, latitude+.85, "Cool")
                    if figure:
                        _face_value(m, latitude, side)
                    bar(162., 176., latitude-.46, latitude+.46, "Steel")
                elif angle <= 15:
                    bar(3., 6.5, latitude-.6, latitude+.6, "Steel")
            for latitude in (44.4, 59.4):
                t = s*(latitude+.6)
                bar(29., 46., t-.7, t+.7, "Lamp")
    for side in (-1., 1.):
        pole = Z * side * (RADIUS + .0004)
        m.face(disc(pole, side*Z, .0038, 24), "Lamp", side*Z)
    return m


def gimbal():
    """Rotating indexed ring around the pitch globe. Local X is the spindle."""
    m = Mesh()
    def circle(d, r):
        return disc(-X*d, -X, r, 72)
    m.sleeve([circle(.054, .0621), circle(.059, .0621), circle(.0604, .0608)],
             [circle(.054, .058), circle(.059, .058), circle(.0604, .059)], "Steel", "Carbon")
    for sign in (-1., 1.):
        p = Z*sign
        m.beam(-X*.0605+p*.0573, -X*.0605+p*.0611, .009, .002, "Seal", -X, .0007)
        m.face([-X*.0619 + .0526*p, -X*.0619 + .0608*p - RIGHT*.004,
                -X*.0619 + .0608*p + RIGHT*.004], "Lamp" if sign>0 else "Copper", -X)
    for angle in (-60, -30, 30, 60):
        a = math.radians(angle)
        n = Z*math.cos(a) + RIGHT*math.sin(a)
        m.pipe(-X*.060+n*.0597, -X*.0608+n*.0597, .0011, "Bronze", 10)
    return m


def drift():
    """Ceramic ball with a luminous band riding in the transverse trough."""
    m = Mesh()
    _sphere(m, BALL_RADIUS, 32, "Ceramic", "Ceramic")
    m.pipe(-Y*.002, Y*.002, BALL_RADIUS+.00014, "Lamp", 32)
    return m


def _guide(m):
    """The drift ball runs under two thin index wires."""
    v0, d0 = BOWL
    def at(t, dz, d):
        return on_dial(t*BALL_TRAVEL, v0 + BOWL_LIFT*t*t + dz, d0+d)
    def track(height, depth, reach, paint):
        m.loft([ring(at(t, 0., reach), UP, FRONT, height, depth, .001)
                for t in np.linspace(-1.31, 1.31, 19)], paint)
    track(.026, .016, -.017, "Slate")
    track(.022, .012, -.013, "Seal")
    for p in (-1., 1.):
        m.loft([ring(at(t, p*.01065, -.001), UP, FRONT, .0035, .008, .0007)
                for t in np.linspace(-1.35, 1.35, 19)], "Bronze")
        for i in (1, 2, 3, 4):
            a = .24*i*p
            m.beam(at(a, .009, .002), at(a, .0117, .002), .0014, .002, "Cool", FRONT)
        m.pipe(at(.247*p, -.0104, .0076), at(.247*p, .0104, .0076), .00092, "Lamp", 10)
        m.box(at(p*1.289, 0., -.002), (.007, .024, .011), "Steel", .002, .002, BASIS)
        m.keeper(at(p*1.289, 0., .0036), FRONT, .0022, "Bronze")
        m.keeper(on_dial(p*.067, v0+.003, d0-.008), FRONT, .0059, "Steel")
    engrave(m,"DRIFT",on_dial(0.,v0-.0177,d0-.008),RIGHT,UP,.0061,"Cool",16.,.255)


def _index(m):
    def circle(d, r):
        return disc(on_dial(0., 0., d), FRONT, r, 96)
    m.sleeve([circle(.046, .079), circle(.060, .079), circle(.065, .0742)],
             [circle(.046, .0644), circle(.060, .0631), circle(.065, .0642)], "Slate", "Seal")
    m.sleeve([circle(.0606, .0785), circle(.0615, .0781)],
             [circle(.0606, .0776), circle(.0615, .0776)], "Cool")
    m.sleeve([circle(.0648, .0742), circle(.0662, .073)],
             [circle(.0648, .0641), circle(.0662, .0636)], "Carbon")
    # Turned rim and the two split retaining lands around the fixed
    # index. The profile returns underneath a darker rubber gasket.
    m.sleeve([circle(.053,.081),circle(.058,.081),circle(.061,.0795)],
             [circle(.053,.0788),circle(.061,.0785)],"Keel","Seal")
    m.sleeve([circle(.0621,.0776),circle(.06355,.0763)],
             [circle(.0621,.0742),circle(.06355,.0749)],"Steel","Seal")
    for sign in (-1.,1.):
        # Serrations in the relief ring give purchase when removing
        # the instrument. One bronze index marks each lock position.
        for i in range(-9,10):
            a=math.radians(i*7.5+90.*sign)
            along=UP*math.cos(a)+RIGHT*math.sin(a)
            across=RIGHT*math.cos(a)-UP*math.sin(a)
            p=on_dial(0.,0.,.0614)+along*.0803
            m.box(p,(.0037,.0017,.0021),"Bronze" if i in (-9,9) else "Slate",
                  basis=(across,along,FRONT))
    for angle in range(-180, 180, 5):
        a = math.radians(angle)
        outward = RIGHT*math.sin(a)+UP*math.cos(a)
        tangent = RIGHT*math.cos(a)-UP*math.sin(a)
        big = angle % 30 == 0
        if abs(angle)>90 and not big:
            continue
        if angle == 0:
            m.face([on_dial(u, v, .0668) for u, v in ((0., .064), (-.0049, .073), (.0049, .073))],
                   "Lamp", FRONT)
            continue
        c = on_dial(0., 0., .0667)
        inner = .0642 if big else .0662 if angle % 10 == 0 else .0692
        w = .0013 if big else .00075
        m.face([c+outward*r+tangent*x for r, x in ((inner, -w), (inner, w), (.072, w), (.072, -w))],
               "Lamp" if big else "Cool" if angle%10 == 0 else "Steel", FRONT)
    for s in (-1., 1.):
        # Fixed aircraft reference bridge, clear of the moving face and card.
        p = lambda u, v, d=.0806: on_dial(s*u, v, d)
        m.beam(p(.066, 0., .064), p(.066, 0.), .006, .005, "Bronze", UP, .001)
        m.beam(p(.069, 0.), p(.021, 0.), .006, .003, "Carbon", FRONT, .0007)
        m.beam(p(.067, 0., .0825), p(.021, 0., .0825), .003, .0015, "Port", FRONT)
        for a, b in (((.021, 0.), (.0105, -.008)), ((.0105, -.008), (0., 0.))):
            m.beam(p(*a), p(*b), .0056, .0027, "Carbon", FRONT, .001)
            m.beam(p(*a,.0821), p(*b,.0821), .003, .0017, "Port", FRONT)


def housing():
    m = Mesh()
    def panel(depth, y, width, height, reach, paint, cut):
        m.box(on_dial(0., y, depth), (width, height, reach), paint, cut, .002, BASIS)
    # A tapered isolator shoe angles the flight instrument towards the seat.
    m.loft([ring(np.array((7.716, 0., 1.007)), RIGHT, Z, .155, .214, .012),
            ring(on_dial(0., -.009, .019), RIGHT, UP, .158, .219, .014),
            ring(on_dial(0., -.009, .045), RIGHT, UP, .165, .214, .010)], "Keel")
    panel(.045, -.01, .166, .211, .008, "Steel", .034)
    panel(.051, -.011, .165, .212, .009, "Carbon", .033)
    _index(m)
    _guide(m)
    # The overhead flow meter passes just in front of the top lip.
    # Keep the area it covers free of legends at every head position.
    panel(.056, .085, .099, .009, .002, "Seal", .003)
    for s in (-1., 1.):
        for z in (-.058, .058):
            # Captive screws with machined bevels and two lacquer
            # strokes, repeated around the collar, clear of the dial.
            hub=on_dial(s*.069,z,.0553)
            def rim(offset,radius):
                return disc(hub+FRONT*offset,FRONT,radius,16)
            m.loft([rim(-.0007,.0075),rim(.001,.0073)],"Seal")
            m.loft([rim(.0009,.0062),rim(.0023,.0053),rim(.0026,.0047)],"Slate")
            m.loft([rim(.0024,.0041),rim(.0029,.0039)],"Steel")
            q=norm(RIGHT+s*410.*z*z*UP)
            pt=hub+FRONT*.003
            m.beam(pt-q*.0039,pt+q*.0039,.00166,.00045,"Seal",FRONT)
            m.beam(pt+q*.0031,pt+q*.0055,.00166,.00064,"Bronze",FRONT)
        m.box(on_dial(s*.037, .084, .056), (.034,.005,.004), "Slate", .001, .0007, BASIS)
        m.box(on_dial(s*.074, -.010, .052), (.018,.126,.012), "Keel", .004, .0016, BASIS)
    return m



def _lights(m, side):
    """Mechanical four-window annunciator strip above the display bezel.
    Each luminous stencil maps to its own material on this piece only.
    """
    p, right, up, front = mfd_frame(side)
    def pt(x, z, d):
        return p + side*x*right + z*up + d*front
    basis = (right, up, front)
    def slab(x, z, d, width, height, depth, paint, cut, edge=.001):
        m.box(pt(x,z,d), (width,height,depth), paint, cut, edge, basis)
    # A shallow tapered glass edge replaces both deep warning boxes.
    # The light wells and the moving witness sit in the same plane.
    slab(0.,.124,-.005,.356,.020,.017,"Carbon",.007,.002)
    slab(0.,.124,.005,.355,.018,.009,"Keel",.006,.0015)
    slab(0.,.124,.010,.349,.015,.002,"Seal",.005,.0007)
    slab(0.,.131,.011,.333,.00087,.0004,"Steel",.0003,.00012)
    slab(.002,.1177,.011,.333,.00061,.00043,"Wave",.0002,.00011)
    for i,(label,paint) in enumerate([("HOLD","Lock"),("TERR","Port")] if side>0 else
                                      [("GEAR","Stbd"),("HEAT","Amber")]):
        a=.041+i*.079
        # A short line followed by the stencil, not an opaque key.
        slab(a-.026,.124,.01133,.016,.0052,.00062,"Slate",.0014,.00025)
        slab(a-.026,.124,.01165,.015,.0044,.00043,"Carbon",.0011,.00014)
        slab(a-.026,.124,.0121,.011,.00195,.00056,paint,.00046,.0002)
        engrave(m,label,pt(a+.005,.124,.0115),right,up,.0078,paint,15.1,.236)
    for x in (.0,.078,.158):
        m.beam(pt(x,.1197,.01131),pt(x+.0017,.1283,.01131),.00071,.00048,"Slate",front)
    # Continuous scale for the variable canopy filter and heater.
    for i in range(21):
        u=-.015-i*.00695
        slab(u,.124,.01146,.00083,.0066 if i%5==0 else .003,.00051,
             "Cool" if i in (0,20) else "Steel",.00021,.00012)
    for t in (-.171,.171):
        slab(t,.124,.01,.004,.002,.002,"Bronze",.00068,.0002)
    for x in (-.179,.179):
        for v in (-.05,.055):
            a = pt(x,v, .008)
            m.box(a, (.0075, .022, .004), "Keel", .002, .0008, basis)
            m.box(a+.002*front, (.0026, .012, .0012), "Cool", .0007, .0002, basis)
    # Recessed foot lighting above the switch rail.
    slab(-.003,-.126,.001,.301,.008,.012,"Keel",.002)
    for x in (-.11,0.,.11):
        slab(x,-.128,.007,.051,.003,.003,"Lamp",.0008,.0003)
        slab(x,-.126,.007,.078,.004,.006,"Carbon",.001,.0005)


def _maker_plate(m):
    """A serialized builder's plate tilted with the port wall."""
    c = np.array([6.968,1.151,.679])
    front = norm((-.222,-1.,0.))
    right = norm(np.cross(Z, front))
    def p(x, z, d):
        return c+x*right+z*Z+d*front
    basis = (right,Z,front)
    def panel(w,h,d,paint,cut=.009):
        m.box(c+front*(d-.009), (w,h,.018), paint, cut,.002,basis)
    panel(.522,.332,.026,"Keel",.032)
    panel(.487,.304,.037,"Steel",.025)
    panel(.474,.293,.041,"Carbon",.022)
    for s in (-1.,1.):
        for t in (-1.,1.):
            m.keeper(p(.217*s, .121*t,.0414),front,.0082,"Bronze",12)
    # The yard's wings, and beside them the ship in plan: outline, keel and the frames counted from the bow.
    crest(m,p(-.131,.010,.042),right,Z,.118,"Steel","Copper")
    plan = [(.190,.0),(.166,.017),(.110,.022),(.064,.036),(-.006,.066),(-.036,.066),(-.030,.030),(-.052,.026),
            (-.052,-.026),(-.030,-.030),(-.036,-.066),(-.006,-.066),(.064,-.036),(.110,-.022),(.166,-.017)]
    pw._line(m,lambda u,v: p(u,v+.004,.042),plan,.0022,"Steel",front,True)
    pw._line(m,lambda u,v: p(u,v+.004,.042),[(-.046,0.),(.184,0.)],.0010,"Copper",front)
    for u,h in ((-.028,.029),(.004,.026),(.036,.024),(.068,.031),(.104,.021),(.140,.018)):
        pw._line(m,lambda a,v: p(a,v+.004,.042),[(u,-h),(u,h)],.0010,"Slate",front)
    for u in (-.19, -.045, .159):
        m.beam(p(u,-.089,.042),p(u+.026,-.089,.042),.004,.002,"Cool",front)
    m.beam(p(-.041,.09,.042),p(.185,.09,.042),.004,.002,"Wave",front)
    for k in range(4):
        bottom = p(.130+.010*k,-.009,.042)
        m.beam(bottom,bottom+right*.014+Z*.027,.006,.002,"Slate",front)
    # Folded fabric grab sling over the leading end.
    for s in (-1.,1.):
        a = p(.304*s,.0,.019)
        for h in (-.129,.129):
            m.box(a+Z*h, (.086,.064,.058), "Keel", .019,.005,basis)
            m.keeper(a+Z*h+front*.03,front,.009,"Steel")
        for w, d, paint in ((.042,.020,"Copper"),(.026,.008,"Seal")):
            q = a + front*(.009 if paint=="Seal" else .0)
            m.loft([ring(q+front*depth+Z*z, right,front,w,d,.003)
                    for z,depth in ((-.108,.014),(-.087,.055),(-.061,.078),(.061,.078),(.087,.055),(.108,.014))],paint)


def brow():
    m = Mesh()
    _maker_plate(m)
    for side in (-1.,1.):
        _lights(m,side)
        casing(m,side)
    return m



def build(output=OUTPUT):
    report = {"palette": PALETTE, "meshes": {}, "pivot_local_m": CENTRE.tolist(),
              "tilt_deg": math.degrees(TILT), "radius_m": RADIUS, "travel_m": BALL_TRAVEL,
              "guide_m": BOWL, "lift_m": BOWL_LIFT}
    for suffix, make in (("horizon", globe), ("index", gimbal), ("drift", drift),
                         ("attitude", housing), ("brow", brow)):
        doc = Glb()
        name = "wyvern_"+suffix
        smooth = {"horizon":("Drive","Amber"),"drift":("Ceramic",)}.get(suffix,())
        stats = make().add_to(doc, name, PALETTE, smooth=smooth)
        filename = name+".glb"
        doc.write(output/filename)
        stats.update(filename=filename, triangles=doc.triangles(), slots=len(doc.slots))
        report["meshes"][suffix] = stats
        print(f"{filename}  {stats['triangles']:,} triangles  {stats['slots']} slots")
    (output/"manifest.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    build(parser.parse_args().output)
