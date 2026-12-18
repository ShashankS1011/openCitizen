"""Metric fit between two independently terraced courtyard houses.

The first gallery's west wall starts at local (0,0). The weighing floor
is z=0 and the original outside wall is below it. Y decreases as we walk
back from that wall to the adjoining shop.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import gate
from .make import Module, solid, strip, rail, collar, dye, point


@dataclass(frozen=True)
class Pair:
    width: float = 12.
    gap: float = 1.2
    setback: float = 1.6
    gallery_lift: float = .29
    shop_lift: float = .15
    drop: float = .53
    seed: int = 28
    # Heights of the exposed ends of the ramps, relative to the respective
    # floors. They tuck into existing paving rather than resting on top.
    gallery_toe: float = -.474
    shop_toe: float = -.37

    def __post_init__(self):
        if self.width not in (12.,16.) or not .86<=self.gap<=2.6:
            raise ValueError("Unsupported house dimensions")
        if not 1.33<=self.setback<=1.66:
            raise ValueError("Second bay does not clear the cistern court")
        if abs(self.drop)>.30*(self.gap+.83) or max(abs(self.gallery_toe),abs(self.shop_toe))>.622:
            raise ValueError("Street slope needs a separate stair plan")
        if not (.09<=self.gallery_lift<=.35 and .09<=self.shop_lift<=.31):
            raise ValueError("Insufficient lintel clearance")
        if abs(self.upper-self.balcony)>.46:
            raise ValueError("Second terrace requires a return step")

    @property
    def y(self):
        return -8.-self.gap

    @property
    def link(self):
        return 6.+self.setback*.5

    @property
    def upper(self):
        return 3.61-self.gallery_lift

    @property
    def balcony(self):
        return 3.897-self.shop_lift-self.drop

    def z(self, y):
        return self.drop*(y+7.6)/(self.gap+.83)

    def arches(self):
        warm, cool = dye(self.seed), dye(self.seed, True)
        s, y, dx = self.setback, self.y, self.link-6.
        return [
            gate.cut("exchange",(0.,-6.,-self.gallery_lift),90.,-.13,self.gallery_lift,warm,street=True),
            gate.cut("ice",(s,y-6.,-self.drop-self.shop_lift),90.,.03,self.shop_lift,cool,street=True),
            gate.cut("link",(6.,-8.,-self.gallery_lift),180.,-dx,self.gallery_lift+self.z(-8.),warm),
            gate.cut("return",(6.+s,y,-self.drop-self.shop_lift),0.,-dx,
                     self.shop_lift+self.drop+self.z(y),cool),
            gate.cut("sky",(2.,-8.,self.upper-.01),180.,-.28,.01,cool,roof=True),
        ]


def _approach(p, c, y, toe, tint):
    # Generous tapers along both margins catch windblown sand below the
    # exposed sill. Thin risers here would be hard to see on the night side.
    for model in (p,c):
        strip(model,(-2.01,y,toe),(.19,y,0.),2.32,.326,"sand")
    for sign in (1,-1):
        curve = y+sign*.98
        for d,w,mat in ((0.,.111,tint.enamel),(.083,.032,"slip"),(-.087,.028,"brass")):
            y1 = curve+sign*d
            strip(p,(-1.87,y1,toe*2.06/2.2+.010),(.15,y1,toe*.04/2.2+.010),w,.018,mat)
    for i in range(9):
        x = -1.822+.211*i
        z = toe*(.19-x)/2.2+.009
        strip(p,(x,y-.866,z),(x,y+.866,z),.023,.032,"ochre")
    for ext in (-1.,1.):
        fc = p.place((0.,y,0.),yaw=180. if ext<0 else 0.)
        # Wrought cleats pin the band to the paving at high-use intervals.
        for x in (-1.46,-.842,-.211):
            fc.disc((x*ext,.98,toe*(.19-x)/2.2+.011),.026,.016,"bronze",8)


def _paving(p, c, w, gap0, gap1, front, tint):
    # Split the edge only where the ramp interrupts it. A single plane in
    # collision remains continuous under the hand-laid paving.
    split = -.43 if front else -7.60
    back = -7.89 if front else -.11
    bottom,top = (-7.89,split) if front else (split,-.11)
    for model in (p,c):
        solid(model,.19,w-.14,bottom,top,-.78,-.012 if model is p else 0.,"sand")
        for a,b in ((.19,gap0),(gap1,w-.14)):
            solid(model,a,b,min(back,split),max(back,split),-.77,0.,"sand")
    rng = np.random.default_rng(tint.seed)
    # Two irregular courses and an inlaid count line distinguish the two
    # destinations without breaking the headroom or the level walk surface.
    cols = int(np.ceil((w-.38)/.934))
    rows = 9
    for j in range(rows):
        face = bottom+(top-bottom)*(j+.5)/rows
        joints = np.linspace(.19,w-.14,cols+1)
        joints[1:-1] += (.176 if j%2 else -.176)+rng.uniform(-.064,.064,cols-1)
        for i,(a,b) in enumerate(zip(joints,joints[1:])):
            col = rng.choice(["chalk","sand","sand","sand","sand","lime","sand"])
            p.tile(((a+b)*.5,face,-.028), (b-a-.008,(top-bottom)/rows-.009,.056),
                   col,.024,.005,1)
    # Subdued enamel inset at the edges, ending at the main doorway.
    for y0 in ((-7.21,-.93) if front else (-7.137,-.887)):
        for j in range(3):
            width = (.036,.067,.019)[j]
            z = y0+.085*(j-1.)
            solid(p,.27,w-.253,z-width*.5,z+width*.5,-.012,.006,
                  ("slip",tint.enamel,"bronze")[j])
        for x in np.arange(.475,w-.301,.392):
            p.place((x,y0,.008),yaw=45.).tile((0.,0.,0.),(.069,.069,.013),"brass",.007,.002,1)


def floors(a):
    m = Module("floors",(5.,-8.,0.))
    x, y = a.link, a.y
    for i,(anchor,w,tint,street,toe) in enumerate((
            ((0.,0.,0.),a.width,dye(a.seed),-6.13,a.gallery_toe),
            ((a.setback,y,-a.drop),8.,dye(a.seed,True),-5.97,a.shop_toe))):
        p,c = m.bench(anchor)
        # The sills sit slightly inside the arch returns.
        _paving(p,c,w,x-anchor[0]-1.066,x-anchor[0]+1.066,bool(i),tint)
        _approach(p,c,street,toe,tint)
    p,c = m.bench((x,0.,0.))
    for model in (p,c):
        strip(model,(0.,-7.6,0.),(0.,y-.43,-a.drop),2.132,.604,"sand")
    for sign in (1.,-1.):
        for u,w,col in ((.72,.056,"lagoon"),(.791,.019,"slip")):
            strip(p,(sign*u,-7.6,.008),(sign*u,y-.43,-a.drop+.008),w,.021,col)
    # The third, already open gate faces a lower east plaza.
    p,c=m.bench((a.setback+8.,a.y-6.,-a.drop))
    for model in (p,c):
        strip(model,(-.141,0.,.0),(.914,0.,-.167),1.837,.243,"sand")
    # At the bend, the older bazaar paving ends 34 cm above the lane. The
    # shared lip follows that exact 12.1 degree tile edge, including its
    # real alignment relative to the neighbourhood's rotated house grid.
    p,c=m.bench((-2.451,-12.447,-.416))
    for model in (p,c):
        q=model.place(yaw=12.1)
        strip(q,(0.,.127,.023),(0.,-.074,.023),3.471,.29,"sand")
        strip(q,(0.,-.074,.023),(0.,-1.793,-.424),3.471,.29,"sand")
    q=p.place(yaw=12.1)
    for side in (-1.,1.):
        for dx,width,mat in ((1.182,.053,"slip"),(1.269,.118,"clay"),(1.46,.185,"ochre")):
            strip(q,(side*dx,-.074,.037),(side*dx,-1.793,-.413),width,.037,mat)
    for y in np.linspace(-.123,-1.575,9):
        z=.034+.447*(y+.074)/1.719
        strip(q,(-1.102,y,z),(1.102,y,z),.029,.029,"ochre")
    # A shorter 28 cm return where the alley joins the main city loop.
    # Keep this tread narrow enough for the existing sconce and stall.
    p,c=m.bench((-2.639,-2.018,-.14))
    for q in (p,c):
        strip(q,(0.,.183,.023),(0.,-.071,.023),1.278,.241,"sand")
        strip(q,(0.,-.071,.023),(0.,-1.389,-.317),1.278,.241,"sand")
    for u in (-.543,.543):
        strip(p,(u,-.071,.034),(u,-1.389,-.306),.067,.027,"clay")
    return m


def throat(a):
    m = Module("throat",(a.link,-8.,0.))
    p,c = m.bench((a.link,0.,0.))
    y = a.y
    # The shoulders seal the 1.2 m exposed gap. Louvered crawl vents under
    # the sheet-metal cap direct hot air up and away from the shop.
    for model in (p,c):
        for sign in (1,-1):
            solid(model.place(mirror=sign<0),.984,1.22,y+.187,-8.189,
                  min(0.,-a.drop)-.59,2.767,"adobe")
        solid(model,-1.244,1.244,y+.198,-8.196,2.693,2.816,"bronze")
    ymid=(y-8.)*.5
    for sign in (1,-1):
        q=p.place(mirror=sign<0)
        for k in range(15):
            z = -.147+.185*k
            q.tile((.974,ymid,z),(.076,a.gap-.604,.146),"timber" if k%4 else "bronze",.024,.007)
        for j in range(4):
            yy = y+.438+(a.gap-.876)*j/3.
            q.rod((.98,yy,2.287),(.98,yy,2.651),.021,"brass")
    for yy in np.arange(y+.29,-8.205,.119):
        solid(p,-.963,.963,yy-.031,yy+.032,2.62,2.698,"cedar",.006)
    return m


def staircase(a):
    m = Module("stair",(2.,-5.,0.))
    p,c = m.bench()
    # At the top, the gate is on the left. A pocket of half-height
    # lockers closes the dangerous head-strike space below the flight.
    x0, x1 = 1.97, 6.96
    y0,y1 = -5.913,-4.513
    ym = (y0+y1)*.5
    top = a.upper
    parts = 19
    rise, run = top/parts,(x1-x0)/parts
    for model in (p,c):
        solid(model,.21,x0,-7.866,-4.167,top-.251,top,"sand")
        solid(model,x0,3.279,-7.866,-5.906,top-.251,top,"sand")
        solid(model,3.279,7.835,-7.748,-6.158,top-.247,top,"sand")
    # Proxy follows a single smooth line through the centres of the
    # polished treads. Its first and last differences are half a riser.
    # Run it out half a tread at both ends to meet the landings flush.
    strip(c,(x1+run*.5,ym,.0),(x0+run*.5,ym,top),y1-y0,.27)
    solid(c,x0-.05,x0+run*.5,y0,y1,top-.248,top)
    strip(p,(x1,ym,-.042),(x0,ym,top-.041),y1-y0-.041,.234,"lime")
    for i in range(parts):
        x,z=x1-run*(i+.5),rise*(i+1)
        solid(p,x-run*.5-.002,x+run*.5+.003,y0,y1,z-rise-.066,z-.043,"sand")
        p.tile((x+.013,ym,z-.036),(run+.026,y1-y0+.022,.071),"ochre",.019,.009)
        p.tile((x+run*.5-.026,ym,z-.003),(.026,y1-y0-.118,.012),
               "brass" if i%4 else "lagoon",.006)
    for y in (y0,y1):
        strip(p,(x1,y,.156),(x0,y,top+.156),.096,.38,"timber")
        rail(p,c,(x1,y,.095),(x0,y,top+.095),dye(a.seed,True),.914,True)
    rail(p,c,(3.279,-6.174,top),(7.663,-6.174,top),dye(a.seed))
    # Lower wedge under the steps, closed against shoulder impacts. Open
    # at the landing where a standing visitor can turn into the gallery.
    x2 = x0+1.178
    for model in (p,c):
        model.front().polygon([(x2,-.047),(x1-.17,-.047),(x1-.17,.033),
                               (x2,top-(x2-x0)*rise/run-.171)],y0+.096,y1-.096,"adobe")
    # A stepped stringer carries the return edge of the gallery.
    for s,e,sy in ((.284,7.716,-7.45),(.249,1.98,-4.451),(2.18,7.65,-6.309)):
        solid(p,s,e,sy-.079,sy+.079,top-.381,top-.219,"timber",.011)
    for x in (.705,1.34,2.421,3.424,4.798,6.18,7.35):
        solid(p,x-.079,x+.079,-7.831,-6.135,top-.452,top-.289,"cedar",.014)
    for x in (.513,1.839,3.883,5.911,7.283):
        p.tile((x,-6.169,top-.211),(.081,.047,.224),"brass",.017)
    return m


def high_walk(a):
    """A 1.9 m bridge opens to a shaded lookout over the west lane.

    The cistern occupies most of the adjoining terrace. Stop the deck at
    the left edge of the tank rather than guiding the player around it.
    Keep a light slot either side of the bridge for the hall underneath.
    """
    x, y, z, top = a.setback, a.y, a.balcony, a.upper
    tint = dye(a.seed,True)
    m = Module("lookout",(x,y,z))
    p,c = m.bench()
    left,right = x-1.734,x+5.006
    rear,front = y-3.955,y-.848
    for model in (p,c):
        strip(model,(2.28,-7.866,top),(2.28,front,z),1.987,.263,"sand")
        solid(model,left,right,rear,front,z-.213,z,"sand")
        # End wall against the cistern remains transparent between bars.
        for u,v in ((left,1.29),(3.27,right)):
            solid(model,u,v,front-.088,front,z-.013,z+.298,"lime")
        solid(model,left,left+.099,rear,front,z-.016,z+.152,"lime")
    for u in (1.29,3.27):
        rail(p,c,(u,-8.196,top-.009),(u,front,z),tint)
    for u,v in ((left,1.29),(3.27,right)):
        rail(p,c,(u,front-.044,z),(v,front-.044,z),tint)
    rail(p,c,(left+.062,front,z),(left+.062,rear,z),tint)
    rail(p,c,(left,rear+.062,z),(x+.096,rear+.062,z),tint)
    rail(p,c,(right,rear+.062,z),(right,front,z),tint)
    rail(p,c,(x+3.883,rear+.062,z),(right,rear+.062,z),tint)
    # Laminated beams and outriggers spring from the two genuine walls
    # below the balcony. The central bay remains free of columns.
    for offset in (-.316,-1.221,-2.179,-2.976):
        v = front+offset
        solid(p,left-.072,x+4.011,v-.084,v+.084,z-.413,z-.184,"timber",.009)
        q = p.place((x,v,z))
        q.brace((-.235,0.,-1.314),(-1.395,0.,-.345),.123,.163,"cedar",bevel=.014)
        for u,d in ((-.307,-1.259),(-1.41,-.346)):
            q.tile((u,0.,d),(.188,.194,.251),"bronze",.012)
        q.front(-1.805,0.,-.299).place(axes=turn_for_cap()).disc((0.,0.,0.),.051,.025,"brass",12)
    for u in (left+.065,1.128,3.223,5.339):
        solid(p,u-.069,u+.069,rear+.007,front-.008,z-.272,z-.178,"cedar",.008)
    for v in (front-.245,rear+.335):
        solid(p,left+.16,right-.044,v-.048,v+.048,z-.014,z+.009,"lagoon")
    return m


def turn_for_cap():
    return np.array([[0.,0.,-1.],[1.,0.,0.],[0.,-1.,0.]])
