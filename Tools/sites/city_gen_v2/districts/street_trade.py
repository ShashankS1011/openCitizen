"""Meridian street use at three scales, from a port ward to a single doorstep."""

from __future__ import annotations

from dataclasses import dataclass
from math import log

from ..quarters.wards import field, unit


# An arterial and the back of the very same building have different uses.
# Keep the district legible without repeating the same assembly on every lot.
TRADES = {
    "promenade": ("pier", "quay"),
    "business": ("bourse", "council"),
    "freight": ("freight", "hangar", "tackle"),
    "foundry": ("works", "kiln"),
    "night": ("after", "spark"),
    "market": ("kitchen", "bazaar", "pottery"),
    "residential": ("lantern", "terrace"),
}

FRONTS = {
    "promenade": ("coffee", "bench", "sculpture", "bollard", "trolley"),
    "business": ("sculpture", "coffee", "bench", "bollard", "recycler"),
    "freight": ("haul", "bundles", "bollard", "perch", "service"),
    "foundry": ("haul", "service", "perch", "return", "pails"),
    "night": ("supper", "shrine", "perch", "trolley", "coffee"),
    "market": ("supper", "trolley", "coffee", "bundles", "shrine"),
    "residential": ("bench", "shrine", "coffee", "perch", "recycler"),
}
SERVICE = ("return", "trolley", "pails", "service", "bundles", "haul")
FOOD = frozenset(("supper","coffee"))
SEATING = FOOD | {"bench","perch"}


@dataclass(frozen=True)
class Character:
    family: str
    wealth: float
    wear: float
    seediness: float
    industry: float
    activity: float


def sample(site, x=0., y=0.):
    """Maintenance and informal use can vary independently of house prices."""
    c = site.climate
    family = next(name for name, trades in TRADES.items() if c.trade in trades)
    east,north = site.axis.xy(x,y)
    service = field(east,north,91.,'late shift')
    local = field(east,north,28.,'passage')
    nights = {"night":.94,"market":.66,"foundry":.55,"freight":.47,
              "residential":.34,"promenade":.31,"business":.10}[family]
    seedy = min(.99, max(.01, .45*nights + .30*c.wear + .36*service + .26*local - .18))
    activity = min(1., .44*c.density + .27*service + .29*field(east,north,56.,'rush'))
    return Character(family,c.wealth,c.wear,round(seedy,4),c.industry,round(activity,4))


def menu(mood,seed,*,back=False,cafe=False,square=False):
    """Weighted sampling without replacement. Small fittings can claim short edges."""
    primary = SERVICE if back else FRONTS[mood.family]
    weights = {key: 3.-.45*i for i,key in enumerate(primary)}
    def add(key,weight):
        if weight>0.:
            weights[key] = weights.get(key,0.)+weight
    if back:
        add('recycler',4.*mood.wealth)
        add('pails',3.*mood.seediness)
        add('return',2.*mood.wear)
        add('haul',4.*mood.industry)
    else:
        add('bench',1.25*mood.wealth)
        add('recycler',.32+1.45*mood.wealth)
        add('bollard',.72)
        add('perch',1.55*mood.wear)
        if mood.seediness>.52:
            add('bundles',mood.seediness)
            add('pails',mood.seediness)
        if square and mood.wealth>.49:
            add('sculpture',3.*mood.wealth)
        if cafe:
            add('supper',5.*(1-mood.wealth)+2.5)
            add('coffee',6.*mood.wealth+1.2)
            add('trolley',1.35)
    return sorted(weights, key=lambda role: -log(max(1.e-10,unit(seed,role)))/weights[role])


def companion(role,mood,seed):
    """Dress a place as a small operation, keeping the customer side open."""
    if role in ('bollard','coffee','supper') and unit(seed,'pair')<.62:
        return role
    if unit(seed,'unattended')>.21+.63*mood.seediness:
        return None
    return {
        'haul':'bundles','bundles':'pails','service':'pails','return':'pails',
        'supper':'trolley','perch':'return','trolley':'bundles','bench':'recycler',
    }.get(role)
