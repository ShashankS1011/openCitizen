"""Closed, stepped metal castings in the station's vertical design plane.

The origin is at the transfer reader projected onto the concourse floor.
Coordinates are right, height and distance back from the visitor in metres.
"""
from __future__ import annotations

import math
from ..transit_signs import Enamel


def circle(x,z,r,n=24):
    return [(x+r*math.cos(i*math.tau/n),z+r*math.sin(i*math.tau/n)) for i in range(n)]


def rim(x,z,w,h,r,n=5):
    """Convex rounded rectangle. The same sampling is used on both lips."""
    assert 0.<r<min(w,h)*.5
    return [(x+(w*.5-r)*u+r*math.cos(t),z+(h*.5-r)*v+r*math.sin(t))
            for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))
            for j in range(n+1) for t in [(i+j/n)*math.pi*.5]]


class Foundry(Enamel):
    def __init__(self,mesh,slots,item,tile):
        super().__init__(mesh,slots,item,tile)
        self.slots=slots
        self.tile=tile
        self.dark=slots["door_titanium_frame"]
        self.nickel=slots["sub_titanium_frame"]
        self.porcelain=slots["mn_stair_stone"]

    def ring(self,points,y):
        return [self.local(x,y,z) for x,z in points]

    def join(self,skin,lip,metal):
        if len(skin)!=len(lip):
            raise ValueError("Casting profile changed topology")
        for i in range(len(lip)):
            self.mesh.face((lip[i-1],skin[i-1],skin[i],lip[i]),metal,collide=False)

    def cast(self,sections,cap=None):
        """Ordered sections from far to near, each specifying incoming metal."""
        previous=None
        for points,depth,metal in sections:
            layer=self.ring(points,depth)
            if previous is None:
                self.mesh.face(layer[::-1],metal,collide=False)
            else:
                self.join(previous,layer,metal)
            previous=layer
        self.mesh.face(previous,metal if cap is None else cap,collide=False)

    def coin(self,x,z,y,steps,cap=None,n=24):
        self.cast([(circle(x,z,r,n),y+d,m) for r,d,m in steps],cap)

    def bar(self,a,b,w,front,rear,metal):
        dx,dz=b[0]-a[0],b[1]-a[1]
        k=w*.5/math.hypot(dx,dz)
        u,v=dz*k,-dx*k
        points=[(a[0]+u,a[1]+v),(b[0]+u,b[1]+v),(b[0]-u,b[1]-v),(a[0]-u,a[1]-v)]
        self.cast([(points,rear,metal),(points,front,metal)])

    def arc(self,x,z,r,w,a,b,y,metal,n=12):
        t0=math.radians(a)
        step=math.radians(b-a)/n
        for i in range(n):
            self.face([(x+rr*math.cos(t0+j*step),z+rr*math.sin(t0+j*step))
                       for rr,j in ((r-w*.5,i),(r+w*.5,i),(r+w*.5,i+1),(r-w*.5,i+1))],metal,y)

