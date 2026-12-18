"""Serviceable flight display frames, sealed keys and concentric selectors.

Build on CPU with NumPy. Sockets, throw and contact planes are shared with
SpaceWyvernHelm.h. Dimensions here are mm, in hull or switch coordinates,
with X toward the nose and Y to port. The exporter converts to metres. No
changes to the pilot, existing cockpit model, or glass plane are required.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

if __package__:
    from .build_wyvern_refit import PALETTE as SHIP_COLOURS, YARD, crest, mark, mfd_frame
    from .wyvern_helm import SWITCH_CENTRES_M, SWITCH_V_M
    from .wyvern_ink import engrave
    from .wyvern_refit_mesh import Glb, Mesh, disc, norm, ring
else:
    from build_wyvern_refit import PALETTE as SHIP_COLOURS, YARD, crest, mark, mfd_frame
    from wyvern_helm import SWITCH_CENTRES_M, SWITCH_V_M
    from wyvern_ink import engrave
    from wyvern_refit_mesh import Glb, Mesh, disc, norm, ring

OUTPUT = YARD / "wyvern_faceplate"
X, Y, Z = np.eye(3)
CENTRES = np.round(1000*np.asarray(SWITCH_CENTRES_M), 3)
ROW = round(1000*SWITCH_V_M, 3)
KEY_CONTACT = 15.
SELECTOR_CONTACT = 24.5
TRAVEL = 4.2
# Finish IDs separate these centimetre-scale objects from the exterior
# texture scales. Cool is the responsive, powered indicator on each cap.
PALETTE = {
    "Gunblue": ("243944", .365, .48),
    "Graphite": ("48606a", .32, .58),
    "Nitrile": ("11191e", .61, .045),
    "Nickel": ("a3b5b8", .26, .79),
    "Burnish": ("c58c52", .319, .68),
    "Cinnabar": ("ee6529", .437, .24),
    "Bone": ("dfded2", .49, .135),
    **{slot: SHIP_COLOURS[slot] for slot in ("Cool","Drive","Lock","Stbd","Amber")},
}


def rivet(m, p, n, r, scale=1., angle=0., band=None):
    """Low-profile slotted quarter-turn cam in a black, pressed rubber seat."""
    u = np.cross(n, r)
    a = math.radians(angle)
    axis = r*math.cos(a) + u*math.sin(a)
    across = np.cross(n, axis)

    def at(x, y, z):
        return p + scale*(axis*x + across*y + n*z)

    def land(h, size):
        return disc(at(0., 0., h), n, scale*size, 16)

    # Several different backing thicknesses bury the original hex heads.
    m.loft([land(-.91,5.52), land(.02,5.52), land(.34,4.97)], "Nitrile")
    m.loft([land(.18,4.54), land(.5,4.38), land(.89,3.98)], "Graphite")
    m.loft([land(.84,3.72), land(1.07,3.6)], "Nickel")
    # The dark slot is milled across the centre of the head. A vertical
    # cut on both sides takes the last highlight at a grazing angle.
    m.box(at(0.,0.,1.17), scale*np.array([5.84,1.44,.41]), "Nitrile", .31*scale, 0.,
          (axis,across,n))
    if band:
        # Lacquer seals laid across the head and stationary rim.
        m.box(at(3.78,0.,1.31), scale*np.array([3.51,1.24,.36]), band, .29*scale, 0.,
              (axis,across,n))


def rounded(center, a, b, width, height, radius, steps=5):
    """Tangent arcs on all corners, in the local panel basis."""
    x, y = width*.5-radius, height*.5-radius
    angles = np.linspace(0., math.pi*.5, steps)
    return np.asarray([
        center + a*(sx*x+math.cos(theta+i*math.pi*.5)*radius)
        + b*(sy*y+math.sin(theta+i*math.pi*.5)*radius)
        for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))) for theta in angles
    ])


def boot(m, p, a, b, n, profile, paint, corners=4):
    m.loft([rounded(p+n*d,a,b,w,h,c,corners) for d,w,h,c in profile],paint)


def _key():
    """Push cap on the original 66 x 29 mm carriage.

    The central contact pad stays at X=15 mm. A softer insert carries
    the non-slip ribs. The elongated window is split into two guides.
    """
    m=Mesh()
    def shell(profile, paint):
        boot(m, X*0.,Y,Z,X,profile,paint,6)
    shell(((.05,64.4,27.5,4.3),(5.9,64.4,27.5,4.3),(7.2,66.,29.,5.1)), "Nitrile")
    shell(((7.1,65.95,28.95,5.1),(11.8,65.95,28.95,5.1),(13.,63.9,27.,4.2)), "Gunblue")
    shell(((12.99,63.65,26.8,4.1),(13.56,62.,25.25,3.66)), "Nickel")
    shell(((13.48,61.3,24.53,3.6),(14.,60.8,24.,3.5)), "Graphite")
    boot(m,-Y*4.3,Y,Z,X,((13.9,46.,22.4,3.8),(14.41,44.3,20.7,3.1)), "Gunblue")
    boot(m,-Y*.6,Y,Z,X,((14.24,31.8,19.3,4.4),(14.66,30.7,18.3,4.1)), "Nitrile")
    for j in (-2,-1,0,1,2):
        q = j*Z*3.1
        w = 25.6-1.43*abs(j)
        m.beam(q+X*14.43-Y*(.5*w), q+X*14.43+Y*(.5*w), 1.43,
               2.*(KEY_CONTACT-14.43), "Graphite", X, .36)
    # Light guides sit under a black rubber hood. Their material instance
    # is animated from actual actuator state by TickWyvernHelm.
    boot(m,Y*22.75,Y,Z,X,((13.9,11.8,20.7,2.3),(14.72,10.9,19.8,2.)), "Nitrile")
    for j in (-1,1):
        m.box(X*14.72+Y*22.7+Z*j*4.1,(5.4,6.89,.54),"Cool",.83,.17,(Y,Z,X))
    for j in (-1,0,1):
        # Recesses for the lamp-test tool, outside the main finger patch.
        m.pipe((14.25,-20.,j*4.),(14.81,-20.,j*4.),1.14,"Nitrile",12)
    return m



def _selector():
    """Ribbed grip on the cabin and speed selectors with a single live index.

    A nitrile tyre wraps around the machined collet. The scallops follow
    a meridian of the grip so even at a long glancing angle the flats on
    the backs and rib tips pick up separate reflections.
    """
    m=Mesh()
    def turn(profile,paint,steps=48):
        m.loft([disc(X*d,X,r,steps) for d,r in profile],paint)
    turn(((1.,18.2),(3.8,18.2),(5.,23.),(7.4,24.1)), "Gunblue")
    turn(((7.11,23.9),(7.86,24.4),(9.,24.4),(9.53,23.7)), "Nickel")
    turn(((9.46,23.28),(10.,23.84),(19.3,23.84),(21.,22.21)), "Nitrile")
    for j in range(24):
        angle = j*math.tau / 24
        radial = Z*math.cos(angle) + Y*math.sin(angle)
        tangential = np.cross(radial,X)
        def rib(x,w,depth,outset):
            return ring(X*x+radial*outset,tangential,radial,w,depth,.54)
        m.loft([rib(9.56,2.31,1.38,23.66),rib(10.72,3.67,2.52,23.69),
                rib(18.92,3.67,2.52,23.69),rib(20.82,2.32,1.62,22.9)], "Gunblue")
    turn(((20.78,22.3),(21.77,22.24),(22.68,21.21)), "Graphite")
    turn(((22.55,20.51),(22.79,20.48),(23.39,19.94)), "Nickel")
    turn(((23.31,18.82),(23.86,18.11)), "Gunblue")
    turn(((23.71,16.9),(24.09,16.4)), "Nitrile")
    turn(((24.,13.8),(SELECTOR_CONTACT,13.3)), "Graphite")
    # The light pipe runs over the shoulder, with a narrow strip of
    # contrasting photo-luminescent paint in the last flute.
    m.box(X*23.89+Z*17.65, (5.68,8.22,1.17), "Gunblue",1.17,.32,(Y,Z,X))
    m.box(X*24.387+Z*18.01,(3.18,6.39,.55),"Cool",.71,.16,(Y,Z,X))
    m.beam((24.24,0.,20.72),(19.42,0.,24.96),2.96,.82,"Bone",Z,.25)
    m.beam((19.31,0.,24.94),(12.8,0.,24.94),2.53,.68,"Bone",Z,.22)
    # Shallow concentric turning grooves flank the core contact patch.
    for a,b in ((14.84,15.24),(10.67,11.02)):
        for theta in np.arange(1,24)*(math.tau/24):
            def polar(radians,radius):
                return X*(24.32 if a>14 else 24.65)+(Z*math.cos(radians)+Y*math.sin(radians))*radius
            end=theta+math.tau/24
            if theta<.67 or end>math.tau-.67:
                continue
            m.face([polar(theta,a),polar(end,a),polar(end,b),polar(theta,b)],
                   "Graphite" if a>14 else "Gunblue",X)
    # The index pad follows a 9.3 mm orbit while turning. A recess
    # concentric with the fingertip gives purchase on the face, above
    # the central press datum. Leave the whole lamp in view at contact.
    pad=Z*9.3
    def circle(d,r):
        return disc(X*d+pad,X,r,18)
    m.sleeve([circle(24.26,6.64),circle(24.72,6.21)],
             [circle(24.26,5.11),circle(24.72,5.72)],"Nickel","Gunblue")
    m.loft([circle(24.12,5.22),circle(24.58,5.17)],"Nitrile")
    for d in (-3.,-1.5,0.,1.5,3.):
        a=math.sqrt(4.9**2-d*d)
        c=pad+X*24.65+Z*d
        m.beam(c-Y*a,c+Y*a,.81,.18,"Gunblue",X)
    return m


class Frame:
    def __init__(self,m,side):
        c, r, u, f = mfd_frame(side)
        self.c=c*1000.
        self.up=u
        self.right=r
        self.front=f
        self.side=side
        self.inboard=side*r
        self.axes=(r,u,f)
        self.m=m

    def at(self,x,y,z):
        return self.c + self.inboard*x + self.up*y + self.front*z

    def box(self,x,y,z,w,h,d,paint,cut=.65,edge=0.):
        self.m.box(self.at(x,y,z),(w,h,d),paint,cut,edge,self.axes)

    def frame(self,w,h,cut,d):
        return ring(self.at(0.,0.,d), self.right,self.up,w,h,cut)

    def glass(self):
        """Return lip, opaline seal, powder-coated reveal. The physical
        screen and its exact 340 x 220 mm pointer plane stay untouched.
        """
        def skirt(outer,inner,paint,lining=None):
            self.m.sleeve([self.frame(*item) for item in outer],
                          [self.frame(*item) for item in inner],paint,lining)
        skirt(((345.4,225.6,2.1,-2.),(345.8,225.71,2.1,2.04)),
              ((341.62,221.52,.61,-2.),(341.64,221.55,.61,.58),(343.9,223.89,.92,2.04)),"Nitrile")
        skirt(((349.,228.8,3.1,1.64),(350.7,230.2,4.,6.64)),
              ((344.23,224.24,1.4,1.64),(349.34,228.95,3.3,6.64)),"Graphite")
        skirt(((351.08,230.94,4.12,6.),(351.78,231.7,4.18,7.37)),
              ((349.21,228.98,3.2,6.),(350.1,230.,3.24,7.37)),"Gunblue")
        # The small registration marks at cardinal positions also pick
        # up the inner edge of the framing at oblique camera angles.
        for edge in (-1,1):
            for y in (-72.,-35.,0.,34.,73.):
                self.box(174.9*edge,y,7.52,.85,5.1,.37,"Nickel",.14)
            for x in (-126.,-86.,-42.,0.,42.,86.,126.):
                self.box(x,114.8*edge,7.52,5.1,.86,.37,"Graphite",.14)

    def shoulder(self):
        """Knuckle guards, wash-light masks and service fasteners."""
        u,f,r=self.up,self.front,self.right
        m=self.m
        for edge in (-1,1):
            for x,lo,hi in ((180.23,-101.,-64.),(179.72,-35.,4.),(179.94,15.,40.),(179.76,69.,90.)):
                self.box(edge*x,(hi+lo)*.5,7.13,7.83,hi-lo,.91,"Gunblue",1.5,.26)
                self.box(edge*(x+2.03),(hi+lo)*.5,7.67,.79,hi-lo-4.,.33,"Graphite",.2)
            for i,v in enumerate((-95.,9.,84.)):
                if edge<0 and i<2:
                    continue  # these two holes sit under the handle shoe
                q=self.at(edge*179.47,v,8.6)
                rivet(m,q,f,r,.93,edge*(12.+i*19.),"Cinnabar" if i==2 and edge==1 else None)
            for v in (-50.,55.):
                # A shade on each side of the existing cyan edge light.
                for dx in (-1,1):
                    self.box(edge*179.+dx*3.2,v,9.61,1.73,18.4,3.5,"Graphite",.56,.56)
                    self.box(edge*179.+dx*3.,v,11.49,1.4,12.1,.51,"Gunblue",.5)
                for dy in (-10.,10.):
                    self.box(edge*179.,v+dy,9.46,7.2,2.17,3.43,"Gunblue",.68,.53)
            # Scuff land on the outward-facing edge of each cover.
            for y,h in ((-75.,21.),(-19.,43.),(59.,42.)):
                self.box(edge*184.57,y,7.15,1.23,h,.62,"Graphite",.32)
        for y in (-118.,118.):
            for i,x in enumerate((-104.,6.,105.)):
                q=self.at(x,y,8.55)
                rivet(m,q,f,r,.77,-12.+i*39.,"Burnish" if y>0 else None)
        for x in (-179.,179.):
            for y in (-114.,114.):
                if y<0:
                    rivet(m,self.at(x,y,8.97),f,r,.8,-44.)
                else:
                    self.box(x,y,9.42,8.4,6.32,2.3,"Gunblue",2.12,.74)
        # The field ID is punched into the original top rail. Retain the
        # marking and recess the adjacent short service-number plate.
        self.box(-25.,118.92,7.53,48.,5.18,1.41,"Graphite",1.23,.36)
        self.box(-25.,118.92,8.31,45.,4.4,.32,"Gunblue",.81)
        mark(m,"218 304" if self.side>0 else "221 009",self.at(-25.,118.92,8.59),
             r,u,3.19,"Nickel",.155,.22)
        for i,d in enumerate((.6,1.,.72,1.06,.59,.77)):
            self.box(-43.22+i*1.5,118.92,8.52,d,2.3,.38,"Nickel",.09)


    def handle(self):
        """Replace the straight exposed tube with a double strain relief.
        Two short traction sleeves span the outboard three hinge blocks.
        """
        m=self.m
        f,u,r=self.front,self.up,self.right
        blocks=np.asarray((108.44,6.288,-90.44))
        for j,y in enumerate(blocks):
            if j>0:
                self.box(-181.83,y,8.33,15.92,27.64,4.27,"Gunblue",3.31,1.)
                self.box(-181.03,y,10.71,11.4,20.3,2.12,"Graphite",2.83,.68)
                rivet(m,self.at(-178.67,y,11.7),f,r,.625,-32.+j*17.)
            self.box(-193.66,y,22.66,22.41,29.89,3.25,"Graphite",4.1,1.12)
            self.box(-193.66,y,24.41,19.85,27.48,1.38,"Gunblue",3.69,.54)
            self.box(-202.14,y,24.76,1.5,13.1,1.58,"Burnish",.45,.34)
            rivet(m,self.at(-193.,y,25.4),f,r,1.17,-31.+j*23.,"Cinnabar" if j==0 else None)
            self.box(-193.4,y+(10.4 if j!=2 else -10.4),25.26,9.23,1.65,.62,"Nickel",.32)
        for hi,lo in zip(blocks[:-1],blocks[1:]):
            a,b=hi-14.61,lo+14.61
            def band(start,end,radius,paint,cut=.51):
                def at(y):
                    return self.at(-193.,y,15.)
                def circular(y,d):
                    return disc(at(y),u,d,16)
                m.loft([circular(start,radius-cut),circular(start+cut,radius),
                        circular(end-cut,radius),circular(end,radius-cut)],paint)
            band(b-.86,a+.86,7.02,"Graphite")
            band(b+3.4,a-3.4,7.54,"Nitrile")
            # Six moulded grooves and a broad flat in the centre. Leave
            # space above each shoulder for a separate lock washer.
            step=(a-b-28.)/7.
            for i in range(7):
                c=b+14.+i*step
                band(c,c+step*.77,7.81,"Gunblue",.3)
            for end,k in ((b,1),(a,-1)):
                for offset,rad,height,paint in ((1.1,8.1,3.2,"Gunblue"),
                                                (3.69,8.8,3.23,"Nickel"),
                                                (6.6,8.27,3.6,"Gunblue"),
                                                (10.13,7.95,2.5,"Burnish")):
                    p=end+k*offset
                    band(p-height*.5,p+height*.5,rad,paint)
                # Two flats prevent the cable barrel turning in its shoe.
                self.box(-193.,end+k*6.3,23.08,6.28,3.11,1.14,"Graphite",.67,.38)
        # Hinged release flag on the inboard face of the rail. The pair
        # mirror each other's seating direction.
        self.box(184.3,-24.,5.9,8.1,36.5,4.3,"Gunblue",1.7,1.)
        self.box(183.4,-24.,8.73,6.48,34.5,2.42,"Graphite",1.72,.66)
        self.box(183.4,-25.82,10.17,4.64,22.4,1.36,"Cinnabar",1.,.38)
        for i in range(5):
            self.box(183.4,-31.68+3.1*i,10.87,4.85,1.24,.78,"Burnish",.44,.29)

    def switches(self):
        """Fit the four status lamps and etched switch legends over the original receptacles."""
        m=self.m
        r,u,f=self.right,self.up,self.front
        for h in (-170.,158.):
            for offset in (29.,-23.):
                # The large sockets retain the whole breaker cassette.
                rivet(m,self.at(h,ROW+offset,4.06),f,r,1.15,-48.+offset*.97,"Burnish")
        for j in (0,2):
            h=CENTRES[j]
            # Recessed rubber gasket and a second sealing land along
            # the key slot. The slider clears this opening at full travel.
            def outer(w,height,d,clip):
                return rounded(self.at(h,ROW,d),r,u,w,height,clip)
            m.sleeve([outer(76.02,39.11,5.2,7.21),outer(75.49,38.65,8.71,7.13)],
                     [outer(68.25,31.76,5.2,6.36),outer(68.19,31.67,8.71,6.2)], "Gunblue","Nitrile")
            m.sleeve([outer(75.3,38.42,8.51,7.32),outer(73.94,37.18,9.45,6.97)],
                     [outer(68.4,31.8,8.51,5.92),outer(70.36,33.11,9.45,6.72)], "Graphite","Nickel")
            # Smooth shoes on each side of the rolled lip, with ribs a
            # pilot can count by touch. Only START gets the orange guards.
            bright=j==0 and self.side>0
            for k in (-1,1):
                rail=h+41.*k
                self.box(rail,ROW-1.5,15.,4.93,40.31,3.12,
                         "Cinnabar" if bright else "Graphite",1.67,.89)
                for i in range(j+1):
                    self.box(rail,ROW+3.6*(i-j*.5),16.62,4.11,1.61,.86,
                             "Burnish" if bright else "Nitrile",.34,.32)
                self.box(rail,ROW-15.5,16.37,3.85,2.46,.72,"Nickel",.52)
                self.box(rail,ROW+12.9,16.37,3.85,2.46,.72,"Nitrile",.52)
            # A replaceable seal sits over the old lettering at 3 mm.
            # Consistent stroke width and open counters in the grazing sun.
            self.box(h,ROW+30.,2.89,62.1,15.86,1.85,"Gunblue",1.83,.39)
            self.box(h,ROW+30.,3.91,60.95,14.62,.61,"Nitrile",1.41,.24)
            words=("START","ASSIST") if self.side>0 else ("GEAR","RAMP")
            engrave(m,words[j//2],self.at(h,ROW+30.,4.51),r,u,9.21,"Bone",15.,.221)
            for k in (-1,1):
                self.box(h+34.54*k,ROW+28.7,3.,4.88,7.91,2.73,"Nitrile",1.81,.93)
                self.box(h+34.54*k,ROW+28.7,4.5,2.39,3.63,.79,"Graphite",.69)
            # The central light repeats the actuator indicator below
            # the index finger. No extra update or auxiliary light.
            tag=("Drive","Lock") if self.side>0 else ("Stbd","Amber")
            self.box(h,ROW-27.,5.15,60.,6.44,1.3,"Nitrile",1.31,.42)
            self.box(h,ROW-27.,5.84,25.,4.6,.79,"Graphite",.82,.31)
            self.box(h,ROW-27.,6.31,18.31,2.89,.57,tag[j//2],.63,.14)
            for offset in (-1,1):
                for idx in (0,1,2,3):
                    self.box(h+offset*(15.3+idx*3.76),ROW-27.,5.98,1.66,3.89,.67,"Gunblue",.32,.16)
            # Mechanical lock tags remain legible with the plant off.
            self.box(h,ROW-34.,2.98,58.51,2.21,1.65,"Graphite",.86,.49)
            for k in (-1,1):
                self.box(h+30.83*k,ROW-27.,4.,1.47,4.76,1.1,"Nitrile",.36)
        x=CENTRES[1]
        self.box(x-42.,ROW+28.,2.88,27.8,13.21,1.96,"Gunblue",1.27,.36)
        engrave(m,"LIM" if self.side>0 else "CAB",self.at(x-42.,ROW+28.,4.16),r,u,7.4,"Bone",15.,.218)
        def rim(d,radius):
            return disc(self.at(x,ROW,d),f,radius,52)
        m.sleeve([rim(3.73,26.08),rim(5.25,26.08),rim(7.56,27.17)],
                 [rim(3.73,25.74),rim(5.25,25.71),rim(7.56,25.71)], "Nitrile")
        m.sleeve([rim(6.42,27.51),rim(7.47,27.71),rim(7.98,27.07)],
                 [rim(6.42,26.29),rim(7.47,26.29),rim(7.98,26.93)], "Graphite")
        # Secondary scale on the outside of the 240-degree arc. Preserve
        # the governor's ten original detents, subdividing them only on
        # the speed dial. The three cabin positions sit opposite P01.
        angles=np.linspace(-120.,120.,10 if self.side>0 else 3)
        base=self.at(x,ROW,2.52)
        for i,angle in enumerate(angles):
            a=math.radians(angle)
            radial=u*math.cos(a)+r*math.sin(a)
            if self.side>0 and i+1<len(angles):
                mid=math.radians((angle+angles[i+1])*.5)
                bisector=u*math.cos(mid)+r*math.sin(mid)
                m.beam(base+bisector*33.3,base+bisector*35.61,1.19,.70,"Nickel",f)
            if self.side>0 and i in (0,4,9):
                text={0:"10",4:"50",9:"100"}[i]
                radius = 37.61 if i==4 else 41.71
                engrave(m,text,base+radial*radius+f*.24,r,u,4.96,"Bone",16.,.22)
            elif self.side<0:
                # Off, cabin white and subdued red.
                p=base+radial*38.39
                m.pipe(p-f*.62,p+f*.61,2.85,"Nitrile",12)
                m.pipe(p+f*.38,p+f*.94,1.97,("Graphite","Bone","Cinnabar")[i],12)
        # Recessed purchase on the lower flange and rubbing strip.
        for j in (-1,1):
            self.box(j*82.,ROW-41.,3.4,126.,2.64,1.36,"Gunblue",.7,.35)
            self.box(j*82.,ROW-41.,4.12,106.,.94,.56,"Nickel",.31)
        crest(m,self.at(-3.71,ROW-41.,3.83),r,u,12.9,"Nickel","Burnish")


def faceplate():
    m=Mesh()
    for side in (1,-1):
        assembly=Frame(m,side)
        assembly.glass()
        assembly.shoulder()
        assembly.handle()
        assembly.switches()
    return m


def metres(m):
    for paint,points in m.groups.items():
        m.groups[paint]=list(np.asarray(points)*.001)
    return m


def build(output=OUTPUT):
    output.mkdir(exist_ok=True,parents=True)
    report = {
        "palette": PALETTE, "meshes": {},
        "contact_mm":[KEY_CONTACT,SELECTOR_CONTACT],
        "throw_mm":TRAVEL,
        "sockets_mm":[[h,ROW] for h in CENTRES],
        "glass_mm":[340.,220.],
    }
    for suffix,make in (("faceplate",faceplate),("tactile",_key),("selector",_selector)):
        doc=Glb()
        name="wyvern_"+suffix
        record=metres(make()).add_to(doc,name,PALETTE)
        filename=name+".glb"
        doc.write(output/filename)
        record.update(filename=filename,triangles=doc.triangles(),slots=len(doc.slots))
        report["meshes"][suffix]=record
        print(f"{filename}  {record['triangles']:,} triangles  {record['slots']} slots")
    (output/"manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf8")
    return report


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    build(parser.parse_args().output)

