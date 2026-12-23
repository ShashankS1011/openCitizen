"""Outfit the raised service decks and reflecting pools of a public court.

A deck already has a bearing wall, an edge facing a particular walk and an
equipment-free perimeter. Share the fabricated parts across lots, aligning
the working side to that edge. Nothing new stands on the circulation floor.
"""
from __future__ import annotations

from math import ceil, cos, pi, sin, tau

from ..nightlane.metal import AMBER, MINT, cubic, strip
from ..urban_blocks.plans import Axis
from .formation import LIFT


def skid(m):
    """Common marine quick-release base, with fork pockets and bolted feet."""
    m.taper(0,0,0,2.42,1.44,.13,[(-.018,.03),(.084,0.),(.15,.02),(.192,.07)],m.graphite)
    m.solid(0,0,.092,2.37,1.39,.216,cut=.12)
    for side in (-1.,1.):
        f=m.moved(yaw=0 if side==1 else 180)
        for x in (-.65,.65):
            f.elevation(x,-.707,.09).plate(.33,.134,.021,f.tire)
            f.elevation(x,-.727,.09).plate(.251,.085,.009,f.black)
        for y in (-.53,.53):
            f.drum(1.05,y,.183,.082,.082,.045,f.steel,10)
            f.drum(1.05,y,.219,.042,.042,.029,f.tire,6)
        f.box(0.,-.709,.158,.68,.026,.021,f.orange)


def manifold(m):
    """Twin membrane housings, common intake, hand valves and a status panel."""
    skid(m)
    for side in (-1.,1.):
        q=m.moved(.607*side,.078,.17)
        q.lathe([(.0,.429),(.144,.478),(.25,.481),(.328,.425),(1.785,.425),
                 (1.86,.412),(1.94,.365),(2.02,.274),(2.067,.151)],m.blue if side<0 else m.weathered,22)
        q.drum(0.,0.,1.02,.452,.452,2.04,-1,12,True)
        for h in (.257,.378,1.41,1.774):
            q.ring(0,0,h,.477,.477,.068,.079,m.graphite,22)
            q.ring(0,0,h+.027,.481,.481,.014,.016,m.steel,22)
        for i in range(13):
            a=i*tau/13.
            q.beam((.439*cos(a),.439*sin(a),.34),(.439*cos(a),.439*sin(a),1.414),
                   .042,m.brass if i%4==0 else m.slate,n=6)
        q.drum(0.,0.,2.09,.181,.181,.115,m.tire)
        q.drum(0.,0.,2.18,.112,.112,.1,m.brass)
        control=q.elevation(0.,-.448,1.046)
        control.drum(0.,0.,.055,.114,.114,.216,m.steel,13)
        control.ring(0.,0.,.171,.19,.19,.032,.056,m.orange,18)
        for i in range(4):
            arm=control.moved(yaw=i*90.)
            arm.box(.098,0.,.168,.158,.033,.034,m.red)
        q.solid(0.,-.545,1.047,.368,.212,.38,cut=.05)
        # Braided line bends into the long common header behind both tanks.
        q.cable(cubic((0.,0.,2.19),(0.,0.,2.645),(-side*.18,.42,2.46),
                      (-side*.38,.42,2.46)),.144,m.tire,12)
        q.cable(cubic((0.,-.369,.53),(0.,-.798,.53),(-side*.315,-.65,.18),
                      (-side*.57,-.65,.18)),.069,m.brass,8)
    m.beam((-.255,.498,2.63),(.255,.498,2.63),.156,m.graphite,n=12)
    m.solid(0.,.328,2.406,1.43,.516,.48,cut=.14)
    m.box(0.,-.492,.87,.342,.448,1.42,m.slate,cut=.065)
    m.solid(0.,-.456,.91,.39,.478,1.42,cut=.037)
    d=m.elevation(0.,-.718,1.188)
    d.banding(.336,.722,.023,.029,m.steel)
    d.plate(.289,.679,.009,m.black)
    for i in range(9):
        d.box(-.06,.224-i*.055,.014,.079,.029,.014,m.arc if i<6 else m.slate)
        d.box(.061,.224-i*.055,.014,.078,.029,.014,m.honey if i<4 else m.slate)
    strip(m.elevation(0.,-.716,.655),'mark',.239,m.honey,AMBER,230,1.65)


def reel(m):
    """Copper umbilical stored on its side, with a separately clamped cable end."""
    skid(m)
    for i in (-1,1):
        end=m.moved(.929*i)
        for sign in (-1,1):
            end.beam((0.,.525*sign,.169),(0.,.055*sign,.923),.164,m.slate)
        end.solid(0.,0.,.587,.166,1.063,.836,cut=.07)
        end.beam((-.17,0.,.925),(.185,0.,.925),.36,m.graphite,n=16)
        end.beam((i*.182,0.,.925),(i*.226,0.,.925),.21,m.orange,n=8)
    q=m.along((-.811,0.,.925),(.811,0.,.925))
    q.drum(0.,0.,.811,.664,.664,1.605,-1,16,True)
    q.drum(0.,0.,.811,.303,.303,1.673,m.tire,20)
    for h in (.044,1.578):
        q.drum(0.,0.,h,.59,.59,.055,m.cobalt,24)
        q.ring(0.,0.,h,.692,.692,.114,.073,m.weathered,24)
        q.ring(0.,0.,h,.588,.588,.037,.084,m.orange,24)
        for j in range(8):
            q.moved(yaw=45*j).box(.365,0.,h,.475,.057,.111,m.graphite,cut=.016)
    for j in range(18):
        q.ring(0.,0.,.138+j*.079,.532,.532,.198,.071,m.tire if j in (2,12,13) else m.brass,26)
    m.cable(cubic((.57,-.389,1.284),(.337,-.864,1.112),(.17,-.633,.338),(-.319,-.633,.338)),.071,m.brass)
    m.beam((-.237,-.633,.338),(-.615,-.633,.338),.168,m.graphite,n=12)
    m.beam((-.574,-.633,.338),(-.703,-.633,.338),.116,m.amber,n=12)
    for x in (-.402,-.682):
        m.box(x,-.626,.275,.066,.193,.212,m.steel,cut=.013)


def vane(m):
    """Bronze tidal vanes on a submerged drum, with recessed light behind the fins."""
    m.lathe([(-.025,.69),(.052,.725),(.119,.651),(.34,.41),(.45,.26)],m.steel,24)
    m.drum(0.,0.,.195,.591,.591,.435,-1,12,True)
    m.ring(0,0,.081,.699,.699,.041,.033,m.arc,26)
    m.drum(0,0,1.049,.107,.107,1.586,m.tire)
    m.drum(0,0,1.397,.124,.124,.842,m.warm)
    for index in range(7):
        # One ruled, double-sided blade following the pitch of the tide.
        q=m.moved(yaw=index*360./7.)
        tip=1.57+.7*(1.+cos(index*tau/7.))
        profile=[]
        rail=[]
        for j in range(14):
            t=j/13.
            angle=1.475*t
            r=.267+.625*sin(pi*t*.895)+.093*t
            width=.029+.13*sin(pi*t)**.62
            depth=.021+.034*(1.-t)
            z=.302+(tip-.302)*t
            profile.append([(u*cos(angle)-v*sin(angle), u*sin(angle)+v*cos(angle),z)
                            for u,v in ((r-depth,-width),(r+depth,-width),(r+depth,width),(r-depth,width))])
            rail.append(((r-depth)*cos(angle),(r-depth)*sin(angle),z))
        q.loft(profile,m.bronze if index%3 else m.blue)
        q.cable(rail,.028,m.arc if index%3 else m.honey,6)
        q.beam((.22,0.,.278),rail[4],.103,m.tire,n=8)
        # Thin collision chords retain the negative space between vanes.
        for i,j in ((0,4),(4,8),(8,13)):
            q.beam(rail[i],rail[j],.18,-1,solid=True,n=6)
    m.fixture('shade',(0.,0.,.98),(0.,0.,-1.),(.368,.368),1310,3.2,MINT)


# Half width and depth include the controls. Heights are measured from deck.
MODELS = {
    'ub49_quay_pumps': (manifold, 1.25, .896, 2.82),
    'ub49_quay_reel': (reel, 1.25, .864, 1.69),
    'ub49_quay_vanes': (vane, 1.11, 1.11, 3.04),
}


def install(out):
    """Find an actual supported base away from the rim, canopies and stairs."""
    full = out.t.space(3.95).difference(out.ground.high)
    art = out.town.seed_at('sculpture') < .29 + .5*out.t.climate.wealth
    for bank in sorted(out.banks, key=lambda b:(-b.base.area,b.label)):
        if bank.role not in ('service','pool'):
            continue
        if bank.role=='pool':
            if not art or bank.depth<2.29 or bank.base.area < 32.:
                continue
            kinds=['ub49_quay_vanes']
        else:
            kinds=['ub49_quay_reel','ub49_quay_pumps']
            if bank.seed%3:
                kinds.reverse()
        floor=bank.base.buffer(-.468,quad_segs=3)
        a=Axis(*bank.anchor,bank.frame.angle)
        # Group at the service edge. Leave the rest of the deck for access.
        count=min(4, ceil(bank.base.area/66.)) if bank.role=='service' else 1
        fitted=0
        for offset in (0.,3.28,-3.28,6.56,-6.56,9.84,-9.84):
            if fitted==count:
                break
            key=kinds[fitted%len(kinds)]
            _,w,d,h=MODELS[key]
            origin=a.subframe(offset,0.,180. if fitted and (bank.seed+fitted)%2 else 0.)
            footprint=origin.box(-w,-d,w,d)
            if not floor.covers(footprint) or not full.covers(footprint):
                continue
            if h+bank.level+LIFT>3.95:
                raise ValueError('Courtyard headroom envelope changed')
            if bank.role=='pool':
                art=False
            yield key,origin,bank.level
            fitted+=1
