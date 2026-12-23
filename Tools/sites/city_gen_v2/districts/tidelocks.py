"""Pressure ribs, drain covers, cable ladders and curb lights for the lower street.

Each run has level structure at the coping and an independent lower service
trunk following the street gradient. All relief fits beneath the existing
190 mm terrace lip. Only the actual backing and tank covers block movement.
"""
from __future__ import annotations

from itertools import pairwise
from math import ceil, pi, sin, cos

from ..nightlane.metal import AMBER, COOL, MINT, PETAL
from ..quarters.wards import unit
from ..urban_blocks.fabrication import at, GRATE, SHALE


def intake(q, r, accent):
    """Wall-normal return grilles. The stator vanes sit behind the struts."""
    q.drum(0,0,.067,r,r,.059,q.black,24)
    q.ring(0,0,.088,r+.04,r+.04,.077,.092,q.steel,24)
    for i in range(15):
        a=2*pi*i/15
        b=a+.19
        q.beam((.25*r*cos(a),.25*r*sin(a),.11),
               (.89*r*cos(b),.89*r*sin(b),.1),.128*r,q.slate,.035)
    for i in range(3):
        p=q.moved(yaw=i*120.+90.)
        p.box(.53*r,0.,.144,.92*r,.049,.046,q.hull)
        p.box(.96*r,0.,.15,.145,.112,.047,accent,cut=.013)
    q.drum(0.,0.,.146,r*.218,r*.218,.06,q.graphite,10)
    q.drum(0.,0.,.175,r*.133,r*.133,.012,accent,10)


def exchanger(p,w,h,accent,lamp):
    r=min(.63,(h-.12)*.42,(w-.41)*.221)
    width=min(w,4.*r+.47)
    p.box(0.,0.,.045,width,2*r+.262,.082,p.graphite,cut=.124)
    for s in (-1,1):
        intake(p.moved(s*(r+.122)),r,accent)
        p.box(0.,s*(r+.075),.103,r,.052,.037,lamp if s==1 else p.steel)


def gate(p,w,h,accent,lamp,seed):
    """Bolted valve box with three returned hose lines."""
    side=1 if seed>.43 else -1
    d=min(h,1.83)
    w=min(w,3.53)
    x=side*w*.257
    p.box(x,0.,.045,w*.432,d,.081,p.tire,cut=.05)
    q=p.moved(x)
    q.box(.023,0.,.104,w*.383,d-.083,.084,p.hull,cut=.034)
    for j in (-1,1):
        q.box(-.02,j*.37*d,.15,w*.35,.079,.028,p.graphite)
        q.box(.046,j*.37*d,.167,w*.175,.037,.009,accent)
    q.box(x*.21,0,.152,w*.14,d*.46,.019,p.graphite,cut=.02)
    for j in range(6):
        q.box(x*.21,.145-j*.055,.165,.135-.011*j,.02,.014,lamp if j<2 else p.steel)
    for j in range(3):
        a=.04*j+.21
        y=(j-1)*.132
        p.cable([(-side*(w*.49-.02),y-.13,.104),
                 (-side*(w*.34+a),y-.13,.104),
                 (-side*w*.32,y-.11,.104),
                 (-side*w*.252,y,.104),
                 (-side*w*.207,y+.025,.104),
                 (x*.51,y+.025,.104)],.079,p.bronze if j==2 else p.steel)
    p.box(-side*w*.133,.012,.086,.101,.567,.151,p.graphite)
    p.box(-side*w*.133,.183,.167,.072,.095,.022,accent)


def slotted(p,w,h,trim):
    w=min(w,3.1)
    h=min(h,1.88)
    p.box(0,0,.038,w,h,.071,p.tire,cut=.064)
    p.box(0,0,.086,w-.086,h-.079,.076,p.slate,cut=.032)
    p.box(0,0,.13,w-.28,h-.263,.025,GRATE)
    count=max(5,ceil(w/.245))
    for j in range(count):
        x=(w-.357)*(j/(count-1)-.5)
        p.box(x,0.,.15,.053,h-.22,.059,p.steel if j%4 else trim)
    p.box(0.,0.,.166,w-.198,.041,.023,p.graphite)


def bay(m,width,a,b,kind,colour,trim,signal,seed,index):
    """One structural interval. Equal heights are a special case of the slope."""
    low=min(a,b)
    w=width-.24
    h=low-.54
    # A continuous fall to the low-side gutter, with rebates between slabs.
    l,r=width*.5-.009,width*.5
    m.loft([[(x,y,-z) for x,z in ((-l,a),(l,b),(l,.11),(-l,.11))]
            for y in (.003,-.046)],colour,True)
    m.beam((-r,-.072,-a+.108),(r,-.072,-b+.108),.148,m.graphite,.124)
    m.beam((-r,-.126,-a+.137),(r,-.126,-b+.137),.043,trim,.039)
    m.box(0.,-.083,-.15,width,.137,.172,m.graphite)
    m.box(0.,-.152,-.139,width,.04,.052,trim)
    for side,drop in ((-1,a),(1,b)):
        x=side*(width*.5-.062)
        m.box(x,-.073,-.5*(drop+.103),.097,.145,drop-.103,m.armour)
        m.box(x,-.148,-.5*(drop+.19),.054,.031,drop-.294,m.steel)
        for z in (-.316,-drop+.293):
            m.box(x,-.137,z,.11,.072,.164,trim)
    p=m.elevation(z=-(low+.061)*.5)
    # The back panel stays visible between fittings. The different systems
    # share horizontal service levels along a run, even over a sloping street.
    if kind=='fan' and h>1.23:
        exchanger(p,w,h,trim,signal)
    elif kind=='hoses' and h>1.16:
        gate(p,w,h,trim,signal,seed)
    elif kind=='vent' and h>.90:
        slotted(p,w,h,trim)
    elif kind=='rib':
        for side in (-1,1):
            start=side*(w*.42)
            end=side*(w*.24)
            p.beam((start,h*.46,.079),(end,-h*.46,.079),.177,m.graphite,.103)
            p.beam((start,h*.46,.14),(end,-h*.46,.14),.067,trim,.037)
        p.box(0.,0.,.064,w*.352,.147,.055,trim)
    else:
        for j in range(3):
            half=(1.-j*.251)
            p.box(.17*w*(1.-half),.061-j*.066,.062,.32*w*half,.028,.025,trim)
    if index%3==0 and low>2.11:
        m.box(0.,-.124,-.286,w*.52,.109,.108,m.armour,cut=.034)
        m.box(0.,-.154,-.345,w*.484,.051,.022,signal)
        return True
    return False


def build(m,runs,bid,zone):
    # Neighbourhood-specific construction, using the same measured bands.
    for i, run in enumerate(runs):
        q=at(m,run.axis)
        count=len(run.drops)-1
        width=run.length/count
        tone=unit(bid,i,'tide')
        if zone=='neon_underworld':
            colour,trim,signal,tint=m.slate,m.bronze,m.rose,PETAL
            if tone>.54:
                trim,signal,tint=m.steel,m.jade,MINT
            pattern=('fan','hoses','rib','vent','seal','hoses')
        elif zone in ('east_foundry','industrial','grand_starport'):
            colour,trim,signal,tint=m.armour,m.orange,m.honey,AMBER
            pattern=('rib','fan','vent','vent','rib','seal','hoses','seal')
        elif zone=='maritime_harbor':
            colour,trim,signal,tint=m.hull,m.cobalt,m.arc,COOL
            pattern=('seal','rib','vent','hoses','vent','seal')
        else:
            colour,trim,signal,tint=SHALE,m.brass,m.warm,AMBER
            pattern=('seal','rib','seal','vent','seal')
        offset=int(unit(bid,i,'offset')*len(pattern))
        for j,(left,right) in enumerate(pairwise(run.drops)):
            seed=unit(bid,i,j,'drop')
            p=q.moved((j-(count-1)*.5)*width)
            lamp=bay(p,width,left,right,pattern[(j+offset)%len(pattern)],colour,
                     trim,signal,seed,j+offset)
            if lamp:
                p.fixture('bay',(0.,-.174,-.37),(0.,-.41,-.91),
                          (width*.45,.069),1530,4.7,tint)
