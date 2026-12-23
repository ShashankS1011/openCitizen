"""Twin return flights cut into the frontage, parallel to the carriageway.

The sidewalk can climb across the frontage. Solve each flight for its own
pavement height, keeping the joint and the public door fixed in world space.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil

import numpy as np
import shapely as s

from ...urban_blocks.fabrication import ASHLAR, GRATE, SHALE

TOP = .028
SETBACK = .215
TOE = 1.12


@dataclass(frozen=True)
class Flight:
    sign: int
    steps: int
    run: float
    foot: float
    base: float
    toe: float

    @property
    def rise(self):
        return TOP-self.foot

    @property
    def pitch(self):
        return self.run/self.steps


@dataclass(frozen=True)
class Arrival:
    address: int
    portal: int
    x: float
    inside: float
    width: float
    depth: float
    outer: tuple
    wings: tuple[Flight, Flight]

    @property
    def middle(self):
        return -(SETBACK+self.depth-.136)*.5

    @property
    def margin(self):
        left, right = self.wings
        return self.x-self.width/2-left.run-1.67, self.x+self.width/2+right.run+1.67

    def walks(self, wall):
        """Both arms join the same landing before turning to the door."""
        offset = self.width*.5
        for k, f in enumerate(self.wings):
            start = self.x+f.sign*offset
            end = start+f.sign*f.run
            p = [
                wall.xyz(end+f.sign*TOE, self.middle, f.toe),
                wall.xyz(end, self.middle, f.foot),
                wall.xyz(start, self.middle, TOP),
                wall.xyz(self.x, self.middle, TOP),
                wall.xyz(self.x, .102, TOP),
                wall.xyz(self.x, .578, .006),
                self.outer,
            ]
            yield dict(bid=wall.bid, index=2_000_000+self.address*100+self.portal*2+k,
                       address=self.address, portal=self.portal, points=p)


def _wing(wall, x, sign, depth):
    """Find a nominal rise below 16 cm *at the end* of the flight."""
    y = -(SETBACK+depth-.136)*.5
    start = wall.floor(x,y)[0]
    if not -.31 >= start >= -3.45:
        return None
    count = ceil((TOP-start)/.15)
    for _ in range(5):
        pitch = .367
        end = x+sign*count*pitch
        short = np.linspace(x, end, count+1)
        xt = np.r_[short, end+sign*TOE]
        sampled = wall.floor(xt[None,:], np.array([-.229, y, -depth+.04])[:,None])
        if not np.isfinite(sampled).all() or np.ptp(sampled,axis=0).max()>.072:
            return None
        high = sampled.max(0)
        if high.max()>-.27 or np.abs(np.diff(high[:-1])).max()>.046:
            return None
        foot = high[-2]+.022
        n = ceil((TOP-foot)/.161)
        if n>count:
            count=n
            continue
        if count>23 or count<3 or (TOP-foot)/count<.091:
            return None
        return Flight(sign, count, pitch*count, foot, high[0], sampled[1,-1]+.006)
    return None


def fit(wall, host, portal, point):
    outer = host.xyz(*point)
    target = wall.axis.local_geometry(s.Point(outer[:2]))
    x, inside = target.x, target.y
    if abs(x)>wall.width*.5-6. or not 1.24<=inside<=9.5 or abs(outer[2]-wall.z)>.07:
        return
    if abs(wall.floor(x,.64)[0])>.053:
        return
    for depth, width in ((2.27,4.16),(1.91,3.72),(1.43,3.28)):
        left = _wing(wall,x-width*.5,-1,depth)
        right = _wing(wall,x+width*.5,1,depth)
        if left is None or right is None:
            continue
        place = Arrival(host.address,portal,x,inside,width,depth,outer,(left,right))
        a,b = place.margin
        if a < -wall.width/2+.35 or b > wall.width/2-.35:
            continue
        # Preserve a continuous pass on the low street outside both flights.
        if wall.cars.intersects(s.box(a,-depth-1.09,b,.01)):
            continue
        if not wall.backing().covers(s.box(a,-max(left.rise,right.rise),b,-.05)):
            continue
        yield place


def _prism(m, x, u, y, v, base, far, top, lip, coat, solid=False):
    """Closed sloping section with consistent outward normals."""
    if not (u>x and v>y and top>base and lip>far):
        raise ValueError("Invalid stair profile")
    a,b,c,d = (x,y,base), (u,y,far), (u,v,far), (x,v,base)
    e,f,g,h = (x,y,top), (u,y,lip), (u,v,lip), (x,v,top)
    for face in ((e,f,g,h),(d,c,b,a),(a,b,f,e),(b,c,g,f),(c,d,h,g),(d,a,e,h)):
        m.face(list(face),coat,solid)


def _rail(m, span, start, end, depth, metal, stripe):
    """A recessed continuous handrail following the measured nosings."""
    outer = -depth+.074
    n = max(2, ceil(span/1.32))
    for i in range(n):
        x=i*span/n
        z=start+(end-start)*(i/n)
        m.box(x, outer, z+.486, .091,.128,1.084, metal, True, cut=.019)
        m.box(x, outer, z+.121, .171,.151,.278, m.steel, cut=.022)
        m.box(x, outer-.067, z+.737, .056,.019,.218, stripe)
    for h, thickness, width, coat, solid in (
        (.147,.143,.133,m.graphite,True), (.485,.056,.081,metal,False),
        (.97,.104,.162,metal,True), (.902,.037,.134,stripe,False)):
        _prism(m,0.,span,outer-width/2,outer+width/2,start+h-thickness/2,
               end+h-thickness/2,start+h+thickness/2,end+h+thickness/2,coat,solid)


def _cast(q, f, depth, metal, stripe, stone):
    run = f.run
    dy = -depth
    # A continuous collider supports a capsule along the line bisecting the
    # physical treads. A walkable foot never catches on a visual nosing.
    _prism(q,0.,run,dy,-SETBACK, f.base-.11,f.foot-.127,TOP,f.foot,-1,True)
    _prism(q,0.,run,dy,-SETBACK, f.base-.118,f.foot-.135,TOP-.082,f.foot-.082,SHALE)
    height = f.rise/f.steps
    for j in range(f.steps+1):
        x = max(0., (j-.5)*f.pitch)
        u = min(run, (j+.5)*f.pitch)
        z = TOP-j*height
        q.box((x+u)/2, (dy-SETBACK)*.5, z-.092, u-x, depth-SETBACK, .184,stone)
        if j==f.steps:
            continue
        v = dy+.158
        # No coplanar cap strips. The rib is part of the vertical riser.
        q.box(u+.004,(v-SETBACK)*.5,z-.034,.021,-v-SETBACK,.052,metal)
        q.box(u+.005,dy+.25,z-.079,.024,.172,.032,stripe)
        for offset in (.044,.074):
            q.box(u-offset,(v-SETBACK)*.5,z+.002,.014,-v-SETBACK,.004,q.tire)
    _rail(q,run,TOP,f.foot,depth,metal,stripe)
    q.box(run,dy+.074,f.foot+.479,.157,.153,1.10,metal,True,cut=.033)
    q.box(run+.076,dy+.074,f.foot+.83,.026,.097,.17,stripe)
    # Finish the outer stringer and fit the long shadow line to the lower grade.
    _prism(q,0.,run,dy-.029,dy+.081, TOP-.115,f.foot-.115,TOP-.012,f.foot-.012,metal)
    _prism(q,0.,run,dy-.024,dy+.028, f.base-.07,f.foot-.082,f.base+.074,f.foot+.012,q.graphite)


def cast(m, arrival, district):
    civic = district in ("capitol_civic","hillside_oldtown","central_business")
    port = district in ("grand_starport","maritime_harbor")
    metal = m.bronze if civic else m.cobalt if port else m.armour
    stripe = m.rose if district=="neon_underworld" else m.arc if port else m.honey
    stone = ASHLAR if civic else m.slip
    half,depth=arrival.width/2,arrival.depth
    a,b=arrival.wings
    # The centre plinth has a sloped toe which follows the sidewalk.
    _prism(m,-half,half,-depth,.12,a.base-.095,b.base-.095,TOP,TOP,stone,True)
    _prism(m,-half,half,-depth-.023,-depth+.02,a.base-.033,b.base-.033,
           a.base+.121,b.base+.121,m.graphite)
    _prism(m,-half,half,-depth-.052,-depth+.026,TOP-.184,TOP-.184,TOP-.045,TOP-.045,metal)
    _rail(m.moved(-half),2.*half,TOP,TOP,depth,metal,stripe)
    h=min(-a.base,-b.base)-.33
    count=max(3,round(half*1.84))
    for i in range(count):
        x=half*((i+.5)*2/count-1)
        if h>.163:
            m.box(x,-depth-.018,TOP-.179-h*.5,half*2/count-.078,.057,h,m.graphite,cut=.021)
            for dx in (-.23,.23):
                m.box(x+dx,-depth-.046,TOP-.18-h*.5,.044,.051,h*.86,metal)
            if h>.47:
                m.box(x,-depth-.057,TOP-.275,.318,.048,.046,stripe)
    for f in arrival.wings:
        _cast(m.moved(half*f.sign,side=f.sign),f,depth,metal,stripe,stone)
