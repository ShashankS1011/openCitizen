"""Generation of the undercroft and its actual fitted counter itineraries."""
from __future__ import annotations

from dataclasses import dataclass
import math

from ...quarters import wards
from ...urban_blocks.plans import Axis
from .. import vendors
from . import banks, survey
from .piers import WALK


@dataclass(frozen=True)
class Lobby:
    address: int
    bid: int
    key: str
    district: str
    pose: tuple

    @property
    def section(self):
        return survey.HOSTS[self.key]

    @property
    def axis(self):
        return Axis(*self.pose[:2], self.pose[3])

    @property
    def climate(self):
        return wards.local(self.district, self.bid, *self.pose[:2])

    def xyz(self, x, y, z=WALK):
        a, b = self.axis.xy(x, y)
        return tuple(round(float(c),5) for c in (a, b, z+self.pose[2]))

    def light(self):
        trade = self.climate.trade
        style = ("forge" if trade in ("works","kiln","freight","hangar","tackle") else
                 "indigo" if trade in ("after","spark") else
                 "opal" if trade in ("council","bourse","pier","quay") else "brass")
        return ("ub49_lantern_"+self.section.tag+"_"+style, style)

    def tenants(self):
        return list(banks.lettings(self.section, self.address, self.district))

    def placements(self):
        yield [self.light()[0], list(self.pose)]
        for lease in self.tenants():
            x,y,z,yaw = lease.origin
            pose = [*self.xyz(x,y,z), (yaw+self.pose[3]) % 360.]
            yield [lease.name, pose]
            if lease.name == "nl41_optic":
                yield [lease.name+"_glass", list(pose)]

    def portals(self):
        r = self.section
        return [(s*(r.x-1.248), 0.) for s in (-1.,1.)] + [(0., s*(r.y-1.248)) for s in (-1.,1.)]


def _room(lobby, lease):
    q = lease
    # Keep room axes right handed even when the front faces the street.
    x, width, reach, floor = vendors.BOOTHS[q.name]
    def local(u, v):
        return q.x-q.facing*u, q.y-q.facing*v
    def point(u,v,z=floor):
        return lobby.xyz(*local(u,v), q.origin[2]+z)

    arrival = (x, reach-.68)
    joint = local(x,-1.68)
    public = [lobby.xyz(*joint), point(x,-.471), point(x,0.), point(*arrival)]
    probe = [point(x,-.18,0.), point(x,reach,0.)]

    def slot(use, p, a, reverse=False):
        angle = math.radians(lobby.pose[3]+q.origin[3]+180.*reverse)
        return dict(use=use, point=list(point(*p)), approach=list(point(*a)),
                    facing=[round(-math.sin(angle),6), round(math.cos(angle),6), 0.], seat_height=0.)
    seats = [slot("customer", (x, reach-.46), arrival)]
    side = 1. if x<0 else -1.
    if width >= 1.48 and reach >= 2.7:
        u = x+.32*side
        seats.append(slot("queue", (u,reach-1.56), (u,reach-2.01)))
    if q.name in ("tn50_dive","tn50_chandler"):
        seats.append(slot("staff", (x,reach+.85), (x+.58*side,reach+.85), True))
    return joint, public, probe, seats, local(*arrival)


def branches(lobby):
    """Knot every aisle at a door approach and at each transverse turn."""
    r = lobby.section
    result = dict(bid=lobby.bid, placements=list(lobby.placements()), walks=[], labels=[], counters=[], activity=[])
    def make(group, points, title):
        index = len(result["walks"])
        result["walks"].append([lobby.bid, group, *(c for p in points for c in p)])
        result["labels"].append(title)
        return index

    def aisle(points):
        return make(15, [lobby.xyz(x,y) for x,y in points], f"arcade {lobby.address}")

    rails = {}
    for j, lease in enumerate(lobby.tenants()):
        join, public, probe, slots, xy = _room(lobby, lease)
        name = lease.name
        i = make(14, public, f"{lobby.address}.{j} {name} booth")
        counter = make(4, probe, name+" at counter")
        result["counters"].append([counter, name])
        ident = f"arcade/{lobby.address}/{j}"
        result["activity"].append(vendors._place(lobby, ident, "counter", name, xy, i, slots))
        rails.setdefault((lease.spine,lease.outer),[]).append(join)
    cross_x, cross_y = {0.}, {0.}
    for index, wall in enumerate(banks.design(r)):
        outside = wall.side*(wall.start+wall.length+2.27)
        cross_x.add(round(outside, 9))
        turns = []
        for outer in (False,True):
            line = sorted(rails[index,outer], key=lambda xy:abs(xy[0]))
            y = line[0][1]
            if any(abs(p[1]-y)>.001 for p in line):
                raise ValueError("Different doorway rows on a single arcade")
            cross_y.add(round(y, 9))
            turns.append((outside,y))
            aisle([(0.,y), *line, turns[-1]])
        aisle([(outside,0.), *turns])
    x1,x2,y1,y2 = lobby.portals()
    aisle([x1,*[(x,0.)for x in sorted(cross_x)],x2])
    aisle([y1,*[(0.,y)for y in sorted(cross_y)],y2])
    return result

