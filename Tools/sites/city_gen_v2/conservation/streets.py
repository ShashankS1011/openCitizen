"""Street joinery derived from the exact kerb, crossing and camber survey.

A finish lives on the actual triangles which form its road. Interpolating
across the diagonals as if they were planar would bury drains and leave
tactile surfaces floating at the corners of the dropped kerbs.
"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache,partial
import math
from random import Random
from ..street_surface import StreetNetwork
from ..streets import plan
from ....world.orbital_decks.parts import Part
from .detail import LIME, SEAL, AGED, TILE, IRON

TILES={
    "archive":(400.,880.,11.39,.0),
    "courts":(520.,880.,11.50,.0),
    "civic":(-80.,352.,3.78,.0),
    "market":(-320.,808.,20.72,.0)
}


class PickFaces:
    # Only these complete top spans survive the host's plaza cuts.
    def __init__(self):
        self.pairs=[]
        self.lane=None

    def face(self,corners,kind,collide=True):
        if kind=="mn_street_road" and len(corners)==4 and collide:
            self.lane=corners
        if kind=="mn_sidewalk_curb" and collide:
            self.pairs.append((self.lane,corners))


@dataclass(frozen=True)
class Surface:
    a: tuple
    b: tuple
    c: tuple
    d: tuple

    def position(self,u,v,h=.0):
        base=self.a
        if u>=v:
            pos=[a*(1.-u)+b*(u-v)+c*v for a,b,c in zip(base,self.b,self.c)]
        else:
            pos=[a*(1.-v)+d*(v-u)+c*u for a,d,c in zip(base,self.d,self.c)]
        pos[2]+=h
        return tuple(pos)

    @property
    def length(self):
        return math.dist(self.a[:2],self.b[:2])

    @property
    def width(self):
        return (math.dist(self.b[:2],self.c[:2])+math.dist(self.a[:2],self.d[:2]))*.5

    def local(self,m):
        a=self.length
        b=self.width
        return Part(m.mesh,lambda x,y,z:m.pt(*self.position(x/a,y/b,z)),m.flip)


@lru_cache(maxsize=1)
def survey():
    chunks=plan.chunks()
    net=StreetNetwork(chunks)
    slots={key:key for key in ("mn_stair_stone","mn_street_road","mn_sidewalk_curb","mn_drain_grate",
                               "mn_retaining_wall","mn_road_marking","tactile_yellow")}
    tiles={name:[] for name in TILES}
    for cell in chunks:
        for road in cell["streets"]:
            if road["is_bridge"] or road["is_stair"]:
                continue
            a,b=road['p0'],road['p1']
            mid=tuple((x+y)*.5 for x,y in zip(a,b))
            key=min(TILES,key=lambda k:math.dist(mid,TILES[k][:3]))
            centre=TILES[key][:3]
            if math.dist(mid,centre)>62. or (mid[1]!=centre[1] and mid[0]!=centre[0]):
                continue
            # The four quarters have continuous roads in the two
            # surveyed axes. The south arm here stops at the quay.
            if key=="civic" and (mid[1]<295. or mid[0]>-62.):
                continue
            record=PickFaces()
            net.emit(record,road,slots)
            for lane,kerb in record.pairs:
                tag=all(abs(x[2]-y[2]-.025)<.0001 for x,y in ((kerb[0],lane[3]),(kerb[1],lane[2])))
                tiles[key].append((Surface(*lane),Surface(*kerb),tag))
    return tiles


def patch(m,x,y,w,d,z,mat):
    m.face([(x-w*.5,y-d*.5,z),(x+w*.5,y-d*.5,z),
            (x+w*.5,y+d*.5,z),(x-w*.5,y+d*.5,z)],mat)


def grid(m,x,y,width,seed,dots=True):
    # Serrated access grille, three different widths to suit the opening.
    m.box(x,y,.011,width,.392,.017,m.black,cut=.067)
    m.rim(x,y,.012,width-.009,.376,.028,.063,.009,m.trim,2)
    interval=width-.066
    for k in range(int(interval/.071)):
        u=x-.5*interval+.05+k*.071
        patch(m,u,y,.032,.326,.022,m.slate if (seed+k)%8 else IRON)
    patch(m,x,y,interval,.029,.023,m.tire)
    if not dots:
        return
    for side in (-1.,1.):
        for v in (-.139,.139):
            m.drum(x+side*(.5*width-.063),y+v,.023,.019,.019,.006,m.weathered,6)


def inspection(m,x,y,seed):
    q=m.moved(x,y,yaw=seed%360.)
    q.drum(.0,.0,.008,.519,.519,.011,m.tire,24)
    q.drum(.0,.0,.014,.482,.482,.008,m.trim,24)
    q.drum(.0,.0,.018,.446,.446,.006,m.graphite,24)
    for j in range(12):
        u=q.moved(yaw=j*30.)
        u.drum(.461,.0,.021,.017,.017,.008,m.bronze,6)
    for h in range(-6,7):
        d=h*.058
        span=math.sqrt(.411**2-d*d)*2
        patch(q,.0,d,span,.023,.023,m.weathered)
    q.drum(.0,.0,.024,.179,.179,.006,m.tire,20)
    q.ring(.0,.0,.026,.139,.139,.019,.004,m.bronze,20)
    patch(q,.0,.0,.141,.033,.028,m.steel)


def signal(m,x,y,n):
    # Cast brass tactile buttons on replacement tiles. A grating runs
    # along their back edge. These follow both faces of the dipped kerb.
    gap=x/n
    for j in range(n):
        u=(j+.5)*gap
        w=gap-.022
        patch(m,u,.0975*y,w,.124*y,.021,m.bronze)
        for k in range(3):
            v=(.058+.04*k)*y
            for offset in (-.128,.0,.128):
                m.drum(u+offset,v,.027,.028,.028,.012,m.orange,n=8)
    grid(m,x*.5,.238*y,x-.074,n)


def coping(m,top,dip,rnd):
    w=top.width
    x=top.length
    if dip:
        signal(m,x,w,max(2,round(x/.456)))
        return
    if x<1.:
        return
    n=max(1,round(x/1.218))
    for j in range(n):
        pitch=x/n
        u=(j+.5)*pitch
        finish=rnd.choice([LIME,LIME,LIME,SEAL,AGED])
        patch(m,u,w*.026,pitch-.019,w*.049,.009,finish)
        patch(m,u,w*.094,pitch-.019,w*.018,.012,SEAL)
        cut=(j+1)*pitch
        if j<n-1:
            patch(m,cut,w*.545,.019,w*.878,.013,m.tire)
            if j%3==0:
                patch(m,cut-.031,w*.554,.019,w*.853,.014,AGED)
        if j%5==1:
            patch(m,u,w*.954,pitch-.035,w*.084,.012,TILE)
        if j%5==2:
            patch(m,u,w*.954,pitch-.035,w*.084,.012,AGED)
    for side in (.137,.886):
        patch(m,x*.5,w*side,x,.026,.013,AGED)
        patch(m,x*.5,w*side+.033,x,.017,.014,m.bronze)
    if x>5.:
        y=.578*w
        if rnd.random()>.52:
            inspection(m,.37*x,y,round(x*111))
        else:
            grid(m,x*.549,y,1.145,n)
        # Inset service runs have occasional replacement panels.
        patch(m,x*.5,w*.323,x,.019,.014,m.slate)
        for j in range(n):
            u=(j+.5)*x/n
            if rnd.random()<.29:
                patch(m,u,.224*w,x/n-.038,.142*w,.013,rnd.choice((LIME,AGED)))
            if j%7==2:
                for k in range(4):
                    m.drum(u-.22+k*.133,.065*w,.023,.031,.031,.014,m.brass,n=8)


def roadway(m, road, dip, rnd):
    """Serviceable, bolted cover frames on the spine and crossing flanks."""
    width = road.width
    length = road.length
    if dip:
        if length < .79:
            return
        # Two countersunk warning studs by each walker approach.
        for end in (.232, .768):
            for j in range(3):
                x, y = end*length, width-.29-.18*j
                m.drum(x,y,.007,.068,.068,.014,m.bronze,n=6)
                m.drum(x,y,.018,.049,.049,.008,m.graphite,n=6)
        return
    if length < 2.9 or width < 3.5:
        return
    n = max(1,round(length/5.88))
    for j in range(n):
        # The shoulder of each lifting clamp is flush to within 2 cm.
        x = (j+.5)*length/n
        m.box(x,.342,.009,.168,.657,.018,m.slate,cut=.032)
        for y in (.14,.551):
            m.drum(x,y,.021,.043,.043,.009,m.brass,n=6)
        if j%3 == 1:
            # Periodic inspection grate in the shoulder, clear of the
            # sidewalk slot and the steel rail along the centre channel.
            grid(m,x,width-.913,1.016,j,False)
    if length > 8.:
        # A splice panel sits across the long brass and light inlay.
        x = rnd.uniform(.38,.59)*length
        m.box(x,3.003,.009,.437,.476,.018,m.graphite,cut=.051)
        for direction in (-1.,1.):
            patch(m,x+direction*.113,3.003,.053,.39,.021,m.steel)
        patch(m,x,3.003,.114,.228,.022,m.bronze)


def finish(m,key):
    x,y,z,_=TILES[key]
    u=m.moved(-x,-y,-z)
    for j,(road,kerb,dip) in enumerate(survey()[key]):
        if min(road.length,kerb.length)<.127:
            continue
        rnd=Random(3721+round(x)*97+j*13)
        coping(kerb.local(u),kerb,dip,rnd)
        roadway(road.local(u),road,dip,rnd)


def pieces():
    for name,where in TILES.items():
        yield name,partial(finish,key=name),where

