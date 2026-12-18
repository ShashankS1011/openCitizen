"""Local modelling tools for hand-detailed Nanite modules in the Meridian kit.

Sections are authored in right-handed site metres, +Z up. Render-only trim
stays separate from the simplified, walkable collision solids at export.
"""
from __future__ import annotations

import math


MATERIALS = [
    ("mer_plaza_travertine", (.82,.77,.66)),
    ("mer_seam_dark", (.028,.047,.066)),
    ("mer_maritime_timber", (.34,.18,.087)),
    ("mer_park_soil", (.24,.17,.09)),
    ("accent_teal", (.032,.33,.39)),
    ("accent_red", (.66,.14,.068)),
    ("office_window_lit_warm", (1.,.78,.53)),
    ("emi_beacon_red", (.94,.19,.075)),
    ("mer_grate_steel", (.28,.18,.11)),
    ("olive_trim", (.146,.24,.08)),
    ("mer_tree_bark", (.235,.14,.06)),
    ("door_titanium_frame", (.072,.117,.16)),
    ("sky_solar_cell", (.043,.138,.21)),
    ("crane_amber", (.85,.35,.046)),
]


def rect(x,y,z,width,depth,cut=0.,segments=1):
    """CCW outline, starting at the near left corner."""
    a,b = width*.5,depth*.5
    if cut<=0.:
        return [(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z)]
    cut = min(cut,a*.98,b*.98)
    pts = []
    for i,(u,v) in enumerate(((-1.,-1.),(1.,-1.),(1.,1.),(-1.,1.))):
        for j in range(segments+1):
            theta = math.pi*(1.+.5*(i+j/segments))
            pts.append((x+u*(a-cut)+cut*math.cos(theta),y+v*(b-cut)+cut*math.sin(theta),z))
    return pts


def oval(x,y,z,rx,ry,segments=24,phase=0.,power=1.):
    def curve(v):
        return math.copysign(abs(v)**power,v)
    return [(x+rx*curve(math.cos(t)), y+ry*curve(math.sin(t)),z)
            for t in (math.tau*i/segments+phase for i in range(segments))]


def minus(a,b):
    return tuple(x-y for x,y in zip(a,b))


def cross(a,b):
    return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]


def unit(a):
    scale = 1./math.hypot(*a)
    return tuple(x*scale for x in a)


class Model:
    def __init__(self,mesh,slots,point=None,mirror=False):
        self.mesh,self.slots = mesh,slots
        self.pt = point if point else lambda x,y,z:(x,y,z)
        self.flip = mirror
        self.ivory = slots["mer_plaza_travertine"]
        self.pearl = slots["mn_sidewalk_curb"]
        self.stone = slots["mn_retaining_wall"]
        self.chalk = slots["mn_stair_stone"]
        self.titanium = slots["mn_rail_deck"]
        self.steel = slots["mn_drain_grate"]
        self.slate = slots["door_titanium_frame"]
        self.dark = slots["mer_seam_dark"]
        self.teal = slots["accent_teal"]
        self.red = slots["accent_red"]
        self.gold = slots["mer_gold_trim"]
        self.wood = slots["mer_maritime_timber"]
        self.soil = slots["mer_park_soil"]
        self.green = slots["mn_park_turf"]
        self.olive = slots["olive_trim"]
        self.amber = slots["sub_emi_warm"]
        self.cyan = slots["sub_emi_cyan"]
        self.window = slots["office_window_lit_warm"]
        self.beacon = slots["emi_beacon_red"]
        self.rust = slots["mer_grate_steel"]
        self.bark = slots["mer_tree_bark"]
        self.ink = slots["sky_solar_cell"]
        self.orange = slots["crane_amber"]

    def moved(self,x,y,z,yaw=0.,side=1.):
        c,s = math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
        def local(u,v,h):
            return self.pt(x+side*c*u-s*v,y+side*s*u+c*v,z+h)
        return Model(self.mesh,self.slots,local,self.flip!=(side<0.))

    def face(self,pts,mat,solid=False):
        self.mesh.face([self.pt(*p) for p in (reversed(pts) if self.flip else pts)],mat,collide=solid)

    def band(self,bottom,top,mat,solid=False):
        if len(bottom)!=len(top):
            raise ValueError("Cross sections must have equal edge counts")
        for i in range(len(bottom)):
            self.face((bottom[i-1],bottom[i],top[i],top[i-1]),mat,solid)

    def loft(self,sections,mat,solid=False,caps=True):
        if caps:
            self.face(sections[0][::-1],mat,solid)
        for a,b in zip(sections,sections[1:]):
            self.band(a,b,mat,solid)
        if caps:
            self.face(sections[-1],mat,solid)

    def box(self,x,y,z,w,d,h,mat,solid=False,cut=0.,segments=1):
        self.loft([rect(x,y,z+s*h,w,d,cut,segments) for s in (-.5,.5)],mat,solid)

    def drum(self,x,y,z,rx,ry,height,mat,n=16,solid=False):
        self.loft([oval(x,y,z+s*height,rx,ry,n) for s in (-.5,.5)],mat,solid)

    def beam(self,a,b,width,mat,depth=None,solid=False,n=4):
        """A swept square spar or round tubular member on an arbitrary axis."""
        d = unit(minus(b,a))
        u = unit(cross((0.,0.,1.) if abs(d[2])<.996 else (0.,1.,0.),d))
        v = cross(d,u)
        if n==4:
            shape = ((-1.,-1.),(1.,-1.),(1.,1.),(-1.,1.))
        else:
            shape = [(math.cos(math.tau*i/n),math.sin(math.tau*i/n)) for i in range(n)]
        sections = []
        for p in (a,b):
            sections.append([tuple(p[i]+.5*(width*x*u[i]+(depth or width)*y*v[i]) for i in range(3))
                             for x,y in shape])
        self.loft(sections,mat,solid)

    def ring(self,x,y,z,rx,ry,t,h,mat,segments=24,solid=False):
        inside = [oval(x,y,z+s*h,rx-t,ry-t,segments) for s in (-.5,.5)]
        outside = [oval(x,y,z+s*h,rx,ry,segments) for s in (-.5,.5)]
        self.loft([outside[0],outside[1],inside[1],inside[0],outside[0]],mat,solid,False)
