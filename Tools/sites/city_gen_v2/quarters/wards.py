"""Meridian's local trades, upkeep, drainage and colour after dark.

The older micro-neighbourhood field used wealth, seediness and industry at
different spatial frequencies. Here each block keeps its surveyed district.
A smooth field affects a handful of neighbouring blocks at a time. Side streets
then take a separate variation around that value, stable across regeneration.
"""
from dataclasses import dataclass
from math import cos,floor,pi
from hashlib import blake2s

import shapely as s


@dataclass(frozen=True)
class Quarter:
    trade: str
    wealth: float
    wear: float
    industry: float
    rain: float
    density: float
    light: float
    colour: float

    def weather(self):
        return [self.wealth,self.wear,self.industry,self.rain]


# The last four columns tune water retention, ledge occupancy, light intensity
# and the fraction of a fixture's source colour supplied by local trade lights.
# Streets rising to the west catch wind. Stone dries faster than a covered lane.
STYLES={
    'council': Quarter('council', .937,.046,.047,.67,.36,1.07,.08),
    'bourse':  Quarter('bourse',  .879,.098,.102,.84,.45,1.19,.18),
    'terrace': Quarter('terrace', .842,.123,.088,.78,.54,1.07,.19),
    'quay':    Quarter('quay',    .765,.201,.246,1.01,.73,1.26,.31),
    'lantern': Quarter('lantern', .642,.326,.156,.83,.78,1.32,.37),
    'kitchen': Quarter('kitchen', .512,.487,.268,1.02,.94,1.33,.48),
    'pottery': Quarter('pottery', .581,.367,.392,.77,.84,1.08,.28),
    'bazaar':  Quarter('bazaar',  .357,.595,.465,.88,.95,1.17,.44),
    'pier':    Quarter('pier',    .454,.577,.694,1.08,.84,1.16,.36),
    'tackle':  Quarter('tackle',  .294,.723,.879,1.11,.95,1.12,.54),
    'freight': Quarter('freight', .546,.398,.815,.96,.67,1.14,.19),
    'hangar':  Quarter('hangar',  .394,.611,.928,1.00,.85,1.11,.32),
    'works':   Quarter('works',   .331,.685,.983,1.05,.92,1.33,.54),
    'kiln':    Quarter('kiln',    .194,.827,.961,.82,1.,1.33,.63),
    'after':   Quarter('after',   .196,.879,.487,1.16,1.,1.54,.87),
    'spark':   Quarter('spark',   .139,.941,.762,1.17,.98,1.46,.91),
}

NEIGHBOURS={
    'capitol_civic':('council','bourse','terrace'),
    'neon_underworld':('after','spark','kitchen'),
    'midtown_residential':('lantern','terrace','kitchen'),
    'hillside_oldtown':('pottery','lantern','bazaar'),
    'maritime_harbor':('pier','tackle','quay'),
    'grand_starport':('freight','bourse','hangar'),
    'east_foundry':('works','kiln','hangar'),
}

SPECTRUM={
    'council':((1.,.816,.542),(.668,.848,1.)),
    'bourse':((.537,.867,1.),(1.,.644,.29)),
    'terrace':((1.,.702,.468),(.386,.903,.797)),
    'quay':((1.,.414,.14),(.083,.817,1.)),
    'lantern':((1.,.379,.088),(1.,.65,.204)),
    'kitchen':((1.,.173,.072),(.079,.737,.704)),
    'pottery':((1.,.311,.123),(.704,.807,.355)),
    'bazaar':((1.,.291,.048),(.076,.621,.688)),
    'pier':((.03,.612,.762),(1.,.55,.14)),
    'tackle':((1.,.361,.035),(.043,.46,1.)),
    'freight':((.462,.694,1.),(1.,.441,.092)),
    'hangar':((.036,.672,1.),(1.,.28,.056)),
    'works':((1.,.225,.032),(.043,.541,.921)),
    'kiln':((1.,.095,.017),(.044,.384,.92)),
    'after':((1.,.022,.197),(.011,.713,1.)),
    'spark':((.526,.033,1.),(1.,.046,.091)),
}


def unit(*key):
    return int.from_bytes(blake2s(str(key).encode(),digest_size=4).digest(),'little')/4294967296.


def field(x,y,period,key):
    u,v=x/period,y/period
    a,b=floor(u),floor(v)
    def blend(r):
        return .5-.5*cos(r*pi)
    i,j=blend(u-a),blend(v-b)
    return sum(wx*wy*unit(a+dx,b+dy,key) for dx,wx in ((0,1-i),(1,i))
               for dy,wy in ((0,1-j),(1,j)))


def local(district,block,x,y):
    # A continuous sweep through workshops and serviced freight yards. Keep
    # courts beside the exchange and both edges of Crown Quay recognisable.
    grade=field(x,y,347.,'maker')*.68+unit(block,'maker')*.32
    a,b,c=NEIGHBOURS[district]
    trade=b if grade<.38 else c if grade>.643 else a
    if district=='neon_underworld' and grade>.643 and grade<.76:
        trade='spark'
    focus={42:'quay',43:'quay',729:'council',782:'bourse',689:'after',
           713:'spark',113:'works',47:'kiln',928:'works',223:'tackle'}
    trade=focus.get(block,trade)
    basis=STYLES[trade]
    age=(field(x,y,178.,'upkeep')-.50)*.26+(unit(block,29)-.5)*.096
    def cap(v):
        return round(min(.997,max(.016,v)),4)
    return Quarter(trade,cap(basis.wealth-age*.84),cap(basis.wear+age),
                   cap(basis.industry+age*.18),round(basis.rain+age*.14,4),
                   cap(basis.density+age*.16),basis.light,basis.colour)


def describe(site):
    return {b['block_id']:local(b['district'],b['block_id'],*p.centroid.coords[0])
            for b,p in zip(site.blocks,site.poly,strict=True)}


def document(site,book):
    out=[]
    for i,b in enumerate(site.blocks):
        bid=b['block_id']
        q=book[bid]
        # Five clipped lots comprise two separate islands.
        for p in s.get_parts(site.poly[i]):
            if p.interiors:
                raise ValueError('Unsupported district hole on '+str(bid))
            coords=[round(float(d),3) for pos in list(p.exterior.coords)[:-1] for d in pos]
            a,b=SPECTRUM[q.trade]
            out.append([bid,*q.weather(),q.light,q.colour,*a,*b,*coords])
    return out

