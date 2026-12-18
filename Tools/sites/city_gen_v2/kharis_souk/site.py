"""Locate a pair of existing houses without relying on district grid order."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.spatial import cKDTree

from ..kharis_craft import homes, survey
from ..medina_routes import adobe_houses, ARCH
from .make import turn, unit
from .shell import Pair

PILOT = (2161,23634)
WALL = "fs_wall_adobe_4m"


def rounded(v, digits=5):
    return [round(float(x), digits) for x in v]


@dataclass(frozen=True)
class Seats:
    gallery: int
    ice: int
    origin: tuple
    yaw: float
    pair: Pair

    def world(self, loc):
        return rounded(np.asarray(self.origin)+turn(self.yaw) @ np.asarray(loc))

    def local(self, xyz):
        return turn(-self.yaw) @ (np.asarray(xyz)-self.origin)

    def bearing(self, yaw):
        return round((self.yaw+yaw)%360.,5)

    def mark(self, at, aim):
        return {"point":self.world(at), "facing":rounded(unit(turn(self.yaw) @ (np.asarray(aim)-at)),6)}


@lru_cache(maxsize=1)
def vacant():
    base,units,_=homes.catalog()
    entrances=[u["flush_street_doorway"]["world_pos"] for u in units.values()
               if u["parent_part_id"]==ARCH and u.get("flush_street_doorway",{}).get("world_pos")]
    occupied=cKDTree(np.asarray(entrances)[:,:2])
    empty={}
    for home in adobe_houses(base):
        door=base["instances"][home.index][2:5]
        if home.cantina or any(abs(door[2]-entrances[i][2])<1.06
                              for i in occupied.query_ball_point(door[:2],.05)):
            continue
        empty[home.index]=home
    return empty


def fit(first, second, *, lift=.29, lower=.15, seed=28):
    """Map the common arch and stair system to compatible partitions.

    Only the pilot has a surveyed plaza and a cistern. Other arrangements
    must pass the support, occupancy and street survey before publishing.
    """
    if (first.width not in (12,16) or first.depth!=8 or (second.width,second.depth)!=(8,8)
            or abs((second.yaw-first.yaw+270.)%360.-180.)>.011):
        raise ValueError("House axes or dimensions incompatible")
    yaw = (first.yaw+180.)%360.
    origin=np.asarray(first.center)+turn(yaw)@np.array([-first.width*.5,4.,lift])
    corner=turn(-yaw) @ (np.asarray(second.center)-origin)-np.array([4.,-4.,-lower])
    args=Pair(first.width,round(-8.-corner[1],2),round(corner[0],2),
              lift,lower,round(-corner[2],2),seed)
    return Seats(first.index,second.index,tuple(origin),yaw,args)


def candidates():
    # Broad-phase only. Do not install an unsurveyed pair.
    empty=vacant()
    small=[u for u in empty.values() if u.width==u.depth==8]
    if not small:
        return
    index=cKDTree([s.center[:2] for s in small])
    for large in empty.values():
        if large.width>=12 and large.depth==8:
            for i in index.query_ball_point(large.center[:2],12.):
                try:
                    yield fit(large, small[i])
                except ValueError:
                    continue


def pilot():
    empty=vacant()
    return fit(*(empty[i] for i in PILOT))


def hosts(seats, modules):
    """Match every cut to a unique physical adobe panel, and record the
    intact masonry and roof fittings the new stairs and deck depend on.
    """
    s=survey.street()
    rows=s["instances"]
    ids=s["block_part_ids"]
    tree=cKDTree([r[2:5] for r in rows])

    def pick(part, loc, yaw):
        ok=[int(i) for i in tree.query_ball_point(seats.world(loc),.026)
            if ids[rows[i][0]]==part and abs((rows[i][5]-seats.bearing(yaw)+180.)%360.-180.)<.024]
        if len(ok)!=1:
            raise ValueError(f"Expected exactly one {part} at {loc}, found {ok}")
        return dict(index=ok[0],old_id=part,original=rows[ok[0]])

    cuts=[]
    for j,m in enumerate(modules):
        if m.slot:
            host=pick(WALL,m.xyz,m.yaw)
            cuts.append(dict(host,new_id=m.key,entry=j))
    a=seats.pair
    support=[pick(ARCH,(a.width-6.,0.,-a.gallery_lift),0.),
             pick(ARCH,(a.setback+8.,a.y-6.,-a.drop-a.shop_lift),270.),
             pick(WALL,(2.,-4.,a.upper-.01),0.),
             pick(WALL,(0.,-6.,a.upper-.01),90.),
             pick("fs_roof_terrace_4m",(a.setback+6.,a.y-2.,a.balcony-.297),270.),
             pick("fs_water_cistern_tank",(a.setback+5.86,a.y-2.14,a.balcony-.297),270.)]
    return cuts,support
