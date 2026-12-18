"""Assign each surveyed portico a distinct set of neighbours.

World coordinates are in site space. Tenant coordinates are in the original
arcade frame with local -Y looking at the public walk. The portals lead to
a common through-aisle behind the showcases and in front of the back bars.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import blake2b
import math
from pathlib import Path

from Tools.sites.city_gen_v2.walkin_survey import ROOT

ARCADE="urb_shopfront_arcade_24m"
BAZAAR="cdi2_interior_covered_market_bazaar_24m"
PREFIX="ms01_"
KIT=ROOT/"SourceAssets/generated/meridian_shops"
SOURCE=ROOT/"SourceAssets/generated/loc_kit"
PLACES=ROOT/"Content/Places/meridian_next_shops_v1.json"
SITE="meridian_next_v2"
BASE=PLACES.with_name(SITE+".json")
FOLDER="/Game/Art/Modular/MeridianShops"
MANIFEST="meridian_shops_manifest.json"
SCHEMA="meridian_shops_v1"
FLOOR=.22
CENTRES=(-8.7,-2.9,2.9,8.7)

# Confirmed collisions in the interior or under the canopy when tested
# against the original city and the prepared overlays. Keep metal shutters
# on these specific lots. They still receive their own signs and displays.
SHUT=frozenset((
    1072,1096,1116,1163,1191,1192,1406,1462,1515,1522,1600,1670,
    1679,1725,1765,1866,2254,3687,5678,6676,6887,10874,
))
RUNS=("ribbon","petal","switch","wicker")
HALLS=("spice","foundry","gallery","garden")
# The name, trade and the workshop's own legend have separate sight distances.
SHOPS=(
    ("optic","LONG VIEW","OPTICS","SURVEY   AND   REPAIR"),
    ("sound","LOW TIDE","RECORDS","NIGHT   SIGNALS"),
    ("bread","HEARTH","BAKERY","WARM   FROM   SIX"),
    ("leaf","LEAF LAB","NURSERY","CUTTING   ROOM"),
    ("orbit","EPICYCLE","ORRERIES","STARS   IN   MOTION"),
    ("clock","DAYMARK","WATCHES","TIME   ON   ARDEN"),
    ("kiln","CONE TEN","POTTERY","STONEWARE"),
    ("tea","CASSIA","TEAHOUSE","LEAVES   AND   FLOWERS"),
    ("folio","MARGIN","BOOKS","LOCAL   EDITIONS"),
    ("radio","RELAY","RADIOS","RECEPTION   AND   AUDIO"),
    ("loom","BOBBIN","TEXTILES","DYED   IN   THE   PORT"),
    ("lamp","PENUMBRA","LIGHTS","LAMPS   AND   FITTINGS"),
    ("kite","SKY FIN","KITES","FOILS   AND   SAILS"),
    ("harp","OCTAVE","STRINGS","INSTRUMENTS"),
    ("gauge","ISOBAR","WEATHER","PRESSURE   AND   WIND"),
    ("sugar","SUGAR ICE","SWEETS","SPUN   CONFECTIONS"),
)
# Two different shops at the Hillside arrival, a shared court with the
# tenement at 5222 and a compact block along a working street path.
STUDIES={
    6021:(0,(0,1,2,3)),
    6022:(1,(8,6,4,13)),
    5222:(3,(11,10,7,5)),
    8875:(2,(14,9,12,15)),
}
TRADE=tuple(q[0] for q in SHOPS)


@dataclass(frozen=True)
class Schedule:
    host:int
    frame:tuple[float,...]
    run:int
    trades:tuple[int,...]

    @property
    def closed(self):
        return self.host in SHUT

    def pieces(self):
        """All fittings are local to the existing floor."""
        yield ("shut" if self.closed else RUNS[self.run]),.0,.0,FLOOR,.0
        for x,trade in zip(CENTRES,self.trades):
            yield "case_"+TRADE[trade],x,.0,FLOOR,.0
        for j,x in ((0,-5.8),(1,5.8)):
            yield "blade_"+TRADE[self.trades[1+j]],x,-1.95,5.55,.0


def score(host,stream):
    key=f"Meridian Next shops 1 {host} {stream}"
    return int.from_bytes(blake2b(key.encode("ascii"),digest_size=8).digest(),"little")


def addresses(base,kind):
    if base["name"]!=SITE or base["version"]!="meridian_next_v9" or base["seed"]!=202612:
        raise ValueError("Unexpected base city version")
    block=base["block_part_ids"].index(kind)
    return {i:tuple(r[2:])for i,r in enumerate(base["instances"])if r[0]==block}


def assign(base):
    rows=addresses(base,ARCADE)
    if len(rows)!=1001 or not set(STUDIES).union(SHUT)<=rows.keys() or any(len(f)!=4 for f in rows.values()):
        raise ValueError("Unexpected shop inventory")
    # Place the surveyed landmarks first. The rest prefer a new trade on the
    # next frontage over. A variant always contains four independent trades.
    # A rare corner has four other fronts within 60 m. Peel the local
    # graph so that a row is never assigned after more than three of them.
    # Four trades per row times three earlier rows leaves at least four
    # new trades. Independent poses break ties, including opposite walks.
    nearby={host:set() for host in rows}
    for host,f in rows.items():
        for peer,g in rows.items():
            if peer<host and (f[0]-g[0])**2+(f[1]-g[1])**2<60.**2:
                nearby[host].add(peer)
                nearby[peer].add(host)
    pending=rows.keys()-STUDIES.keys()
    orderkey={i:score(i,"first") for i in rows}
    stack=[]
    while pending:
        host=min(pending,key=lambda i:(len(nearby[i]),orderkey[i],i))
        if len(nearby[host])>3:
            raise ValueError("Street blocks have changed. Re-evaluate trade variety.")
        for peer in nearby[host]:
            nearby[peer].discard(host)
        pending.remove(host)
        stack.append(host)
    ordered=[*STUDIES,*reversed(stack)]
    used=set()
    fitted=[]
    counts=[0]*len(TRADE)
    for host in ordered:
        f=rows[host]
        nearby=[]
        for old in fitted:
            d2=(f[0]-old.frame[0])**2+(f[1]-old.frame[1])**2
            if d2<152.**2:
                nearby.append((d2,old))
        if host in STUDIES:
            run,trades=STUDIES[host]
        else:
            style=[0]*len(RUNS)
            costs=[0]*len(TRADE)
            for d2,old in nearby:
                w=10000 if d2<60.**2 else 26 if d2<108.**2 else 5
                for i in old.trades:
                    costs[i]+=w
                style[old.run]+=w
            run=min(range(len(RUNS)),key=lambda i:(style[i],score(host,"canopy"+str(i))))
            for attempt in range(100):
                order=sorted(range(len(TRADE)),key=lambda i:(
                    costs[i]*9+counts[i]+score(host,f"{attempt}/trade/{i}")%107,i))
                trades=tuple(sorted(order[:4],key=lambda i:score(host,f"{attempt}/pos/{i}")))
                if trades not in used:
                    break
        if trades in used or len(set(trades))!=4:
            raise ValueError("Duplicate tenant row")
        used.add(trades)
        for i in trades:
            counts[i]+=1
        fitted.append(Schedule(host,f,run,trades))
    yield from sorted(fitted,key=lambda plan:plan.host)


def halls(base):
    rows=addresses(base,BAZAAR)
    if len(rows)!=34 or any(len(f)!=4 for f in rows.values()):
        raise ValueError("Unexpected market inventory")
    for i,(k,f)in enumerate(sorted(rows.items(),key=lambda v:(v[0]!=50642,score(v[0],"hall")))):
        yield k,f,HALLS[i%len(HALLS)]
