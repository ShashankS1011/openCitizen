"""Site-scale masonry, ventilated shade and bolted metalwork for Kharis.

The first plane of every part is seated *inside* the measured host collar.
No extra foundation, offset plinth or duplicated roof is required.
"""
from hashlib import sha256
from math import cos, pi, sin

import numpy as np

from ..kharis_windworks.clay import Kiln, point
from ..kharis_windworks.canopy import cloth


class Structure:
    def __init__(self, name):
        self.name = "ksky_"+name
        self.visual = Kiln()
        self.body = Kiln()

    def export(self, kit):
        visual = self.visual.export(self.name, kit)
        shell = self.body.export(self.name+"_c", kit)
        visual["collision_triangles"] = shell["triangles"]
        visual["signature"] = sha256((kit/(self.name+".glb")).read_bytes()
                                     +(kit/(self.name+"_c.glb")).read_bytes()).hexdigest()
        return visual


def band(p, z, radius, depth, tint, bevel=.045, n=32):
    p.disc((0.,0.,z), radius, depth, tint, n=n, b=bevel)


def ring(p, z, radius, width, tint, count=40, sides=7):
    theta = np.arange(count)*2.*pi/count
    p.tube(point(radius*np.cos(theta),radius*np.sin(theta),z),width,tint,sides,loop=True)


def cap(p, z, height, radius, coat, stripe=None, n=36):
    profile = [(z+height*sin(t),radius*cos(t)) for t in np.linspace(0.,pi*.493,14)]
    if stripe is None:
        p.pot((0.,0.,0.),profile,coat,n)
    else:
        p.pot((0.,0.,0.),profile,[stripe if i in (1,10) else coat for i in range(13)],n)
    p.disc((0.,0.,z+height),radius*.079,.052,"bronze",n=16)


def rails(p, z, radius, height=1., count=28, coat="iron"):
    for i in range(count):
        w = i*2.*pi/count
        foot = (radius*cos(w),radius*sin(w))
        p.rod((*foot,z-.08),(*foot,z+height),.054,coat,7)
    for h in (height,height*.49):
        ring(p,z+h,radius,.044,coat,count)


def shades(p,z,r0,r1,rise,fall,parts,dyes,trim="linen",cable="timber"):
    """A woven annulus with catenary edges. Press ribs continue into the drum."""
    angle = 2.*pi/parts
    u,v = np.meshgrid(np.linspace(0.,1.,11),np.linspace(0.,1.,8))
    theta = (u-.5)*angle
    gap = 4.*u*(1.-u)
    r = r0+(r1-r0)*(v-.045*v*gap)
    height = z+v*rise-(.22+.78*v)*gap*fall-4.*v*(1.-v)*.24*fall
    surface = point(np.cos(theta)*r,np.sin(theta)*r,height)
    for i in range(parts):
        q = p.place(yaw=i*360./parts)
        cloth(q,surface,dyes[i%len(dyes)],.035)
        q.tube(surface[-1],.041,trim,n=7)
        q.tube(surface[:,0],.087,cable,n=9)
        q.rod(surface[0,0]-[0.,0.,.37],surface[0,0]+[0.,0.,.37],.078,"brass",7)
        if i%2==0:
            q.rod(np.array([.945*r0,0.,z-.63]),surface[4,0],.075,"bronze",7)


def horn(p, z, radius, h, base="bronze", neck="brass", n=16):
    """Insulated ceramic head and telescoped conductor with retaining rings."""
    p.pot((0.,0.,z),[(0.,radius),(.19*h,radius),(.23*h,.71*radius),(.33*h,.71*radius),
                      (.36*h,.41*radius),(.70*h,.32*radius),(.72*h,.53*radius),
                      (.78*h,.53*radius),(.81*h,.18*radius),(.98*h,.15*radius),
                      (h,.22*radius)], [base,neck,base,base,base,neck,"slip",neck,base,neck],n)


def iris(p, at, radius, coat, n=24):
    """Functional-looking concentric condenser with a deep bank of louvers."""
    q=p.place(at,pitch=90.)
    q.disc((0.,0.,0.),radius,.14,"iron",n)
    ring(q,.092,radius*.91,radius*.093,coat,n,8)
    q.disc((0.,0.,.092),radius*.77,.065,"coal",n)
    for j in range(9):
        x=(j-4)*.165*radius
        half=radius*np.sqrt(.75**2-(x/radius)**2)
        q.tile((x,0.,.141),(.072*radius,2.*half,.09),"bronze",.009,.002,1)
    q.disc((0.,0.,.192),radius*.25,.067,"lagoon",16)
    q.disc((0.,0.,.248),radius*.125,.065,"brass",12)


def ribs(p, low, high, rlo, rhi, count, coat, width=.29, depth=.18):
    for i in range(count):
        q = p.place(yaw=i*360./count)
        q.brace((rlo,0.,low),(rhi,0.,high),width,depth,coat,bevel=.019)


def service(p, z, radius, count, color="bronze"):
    """Inset repeating cassettes, relieved end plates and a clamp belt."""
    band(p,z,radius,.71,"iron",.035,count*2)
    size=2.*radius*sin(pi/count)
    for i in range(count):
        q=p.place(yaw=i*360./count)
        q.tile((radius-.057,0.,z),(.22,.84*size,.54),color,.07,.025,2)
        q.tile((radius+.059,0.,z),(.024,.51*size,.106),"brass" if i%4 else "lagoon",.008,.002,1)
    for y in (-.35,.35):
        ring(p,z+y,radius-.02,.075,"bronze",count*2)
