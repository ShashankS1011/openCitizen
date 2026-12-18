"""Reconstruct the missing joist decks from the built adobe walls.

A 12 by 8 row can be a full second story, a small rear room or one
single-floor workshop. Use the surviving wall and terrace records to pick
the weather deck instead of predicting it from the city seed.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import dist
import numpy as np

from ..kharis_craft import homes
from ..kharis_windworks import clearance as C
from ..medina_routes import transform
from . import layout


@dataclass(frozen=True, order=True)
class Deck:
    width: int
    depth: int
    # Pockets include reoriented terraces and half-bay offsets.
    terraces: tuple[tuple[int,int],...] = ()

    @property
    def name(self):
        cuts = "".join(f"_{'w' if x < 0 else 'e'}{abs(x)}{'s' if y < 0 else 'n'}{abs(y)}"
                       for x,y in self.terraces)
        return f"ke01_roof_{self.width}x{self.depth}"+cuts


@dataclass(frozen=True)
class Seat:
    house: int
    anchor: int
    part: Deck
    pose: tuple
    ring: int


def _frame(site,street,h):
    rows,parts=site["instances"],site["block_part_ids"]
    # Several streets were reoriented to open onto a walkable approach.
    # A quarter-turned door on an 8x8 house does not rotate its upper room.
    # Read the original frame from the first end buttress instead.
    anchor=start=max(h.walls)+1
    r=rows[anchor]
    if parts[r[0]]!="fs_corner_buttress_4m":
        return
    ring,yaw=r[1],r[5]
    center=transform(r[2:5],yaw,(h.width*.5,h.depth*.5,0))
    if (dist(center,h.center)>.034 or street.ids[street.rows[anchor][0]]!=parts[r[0]]
            or street.rows[anchor][1:]!=r[1:]):
        return  # Gallery and landmark compounds with custom floors.
    first=start+(1 if h.depth==4 else 2)
    if any(parts[r[0]]!="fs_corner_buttress_4m" for r in rows[start:first]):
        return
    kind=parts[rows[first][0]]
    if kind=="fs_int_floor_4m":
        return
    tier=kind=="sh2_cantilever_balcony_wall_4m"
    upper=kind=="fs_wall_window_shutter_4m" or (
        h.width==8 and h.depth==8 and parts[rows[first+1][0]]=="fs_wall_window_shutter_4m")
    if tier and h.width!=12:
        raise ValueError(f"Unexpected upper arcades {h.index}")
    base=7.2 if tier else 3.6
    cuts=[]
    axes=C.turn(yaw)
    for row in rows[first:first+26]:
        pid=parts[row[0]]
        if not pid.startswith(("fs_wall_","fs_roof_","sh2_cantilever_","sh2_salvage_")):
            break
        if pid!="fs_roof_terrace_4m":continue
        q=(np.asarray(row[2:5])-center)@axes
        x,y=round(q[0]),round(q[1])
        if dist(q,(x,y,base))>.038 or abs(x)>h.width//2-2 or abs(y)>h.depth//2-2:
            raise ValueError(f"Unexpected landing {h.index} {q}")
        cuts.append((x,y))

    def plate(dx,dy,z,w,d,cuts=()):
        point=transform(center,yaw,(dx,dy,z))
        return Seat(h.index,anchor,Deck(w,d,tuple(sorted(cuts))),(*point,yaw),ring)

    # A continuous header over the occupied storey. Keep the floor inside
    # the full second storey open, as well as all public stairs and wells.
    yield plate(0,0,base,h.width,h.depth,cuts)
    if tier:
        yield plate(-2,2,10.8,8,4)
    elif upper:
        yield plate({16:4,12:2,8:-2}[h.width],2,7.2,min(h.width-4,8),4)


def exclusions(site):
    """Preserve both the world-aligned and the rotated authored boxes.

    The diagonal corners of the broad-phase envelopes contain entire
    houses. Test the two real footprints separately, including the tall
    vertical volumes reserved for the docking approaches.
    """
    for box in site["clear_boxes"]:
        lo,hi=np.array(box["min"]),np.array(box["max"])
        yield (lo+hi)*.5,(hi-lo)*.5,np.eye(3)
        yield np.array(box["centre"]),np.array(box["extent"]),C.turn(box["yaw_deg"])
    for pad in site["pads"]:
        half=np.array([*pad["size_m"],pad["clear_height_m"]])*.5
        yield np.array(pad["centre"])+[0.,0.,half[2]],half,C.turn(pad.get("yaw_deg",0.))


def conflict(origin,extent,axes,reserved):
    for center,size,frame in reserved:
        distance=origin-center
        if np.any(np.abs(distance@axes)>extent+np.abs(axes.T@frame)@size+.03):
            continue
        if np.any(np.abs(distance@frame)>size+np.abs(frame.T@axes)@extent+.03):
            continue
        return True
    return False


def reason(city,seat,reserved):
    origin=np.array(seat.pose[:3])
    axes=C.turn(seat.pose[3])
    size=np.array([seat.part.width/2,seat.part.depth/2,.0])
    low,high=-size-[0.,0.,.2],size+[0.,0.,.027]
    reach=np.abs(axes)@size
    lo,hi=origin-reach+[0.,0.,low[2]],origin+reach+[0.,0.,high[2]]
    if (any(np.all(a < hi+.04) and np.all(b > lo-.04) for a,b in city.reserved)
            and conflict(origin+(low+high)*.5,(high-low)*.5,axes,reserved)):
        return "landing"
    for i in city.paths.find(lo,hi):
        a,b,radius,height=city.routes[i]
        a,b=(a-origin)@axes,(b-origin)@axes
        # Test from just above planted feet through the full headroom.
        # A standing foot can sit on the deck, never inside the joists.
        if C._slab(a,b,(low-[radius,radius,height])[None,:],(high+[radius,radius,-.045])[None,:]):
            return "passage"
    return ""


def survey():
    site,units,_=homes.catalog()
    city,_=layout.street_with_fittings()
    reserved=list(exclusions(site))
    units={int(k.split("_")[-1]):u for k,u in units.items() if k.startswith("medina_")}
    parts=defaultdict(list)
    keep=Counter()
    total=0
    for h in homes.adobe_houses(site):
        total+=1
        u=units.get(h.index,{})
        if h.cantina or u.get("floor_count",1)>1:
            keep["full_interior"]+=1
            continue
        if any(city.ids[city.rows[i][0]].startswith("rh01_") for i in h.walls):
            keep["rain_house"]+=1
            continue
        seats=list(_frame(site,city,h))
        if not seats:
            keep['custom']+=1
        for seat in seats:
            why=reason(city,seat,reserved)
            if why=="landing" and seat.part.width==16 and seat.part.terraces==((0,-2),):
                # Beside a pad an end wing can still be roofed all the way
                # from the terrace to the outer wall. Never bridge the pad.
                for dx in (-5,5):
                    center=transform(seat.pose[:3],seat.pose[3],(dx,0,0))
                    wing=Seat(h.index,seat.anchor,Deck(6,8),(*center,seat.pose[3]),seat.ring)
                    if not reason(city,wing,reserved):
                        parts[wing.part].append(wing)
            if why:
                keep[why]+=1
            else:
                parts[seat.part].append(seat)
    return dict(sorted(parts.items())),dict(houses=total, paths=len(city.routes), reserved=len(city.reserved),kept=keep)

