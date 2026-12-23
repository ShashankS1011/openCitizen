"""Seating offsets and actual cushion contact for the fitted terrace kit."""
from __future__ import annotations

from math import cos, radians, sin

import numpy as np

from ...quarters import wards
from .. import aisle_clearance as ac, streetlife, streetscape
from . import shade

# Local backs project 10 to 16 cm forward of a seated torso at the cushion
# centre. Sit on the front half. Keep the two approaches off the dining table.
ADVANCE = dict(bench=.10,perch=.14,supper=0.,coffee=.16)


def seats(role):
    if role not in ADVANCE:
        return
    anchors = shade.COFFEE if role=='coffee' else streetlife.SEATS[role]
    for x,y,height,yaw in anchors:
        a = radians(yaw)
        d = ADVANCE[role]
        point = (x+d*sin(a), y-d*cos(a))
        approach = (x*(.75 if role=='coffee' else 1.),-.83)
        yield point,approach,height,yaw


def proof(m,role):
    """The upper capsule must clear both art and collision all the way in."""
    if role not in ADVANCE:
        return
    groups = m.mesh.triangles()
    for visible in (True,False):
        mesh = ac.Triangles()
        faces = [v for (slot,solid),v in groups.items() if (slot>=0 if visible else solid)]
        mesh.index_faces(np.vstack(faces))
        for point,approach,height,yaw in seats(role):
            at = np.array([*point,0.])
            stand = np.array([*approach,0.])
            leg = np.array([stand,at])+[0.,0.,height+.03]
            if next(ac.body_hits(mesh,[leg],ac.RADIUS,1.24,tolerance=0.),None) is not None:
                raise ValueError(('Blocked seated pose',role,point,visible))
            a = radians(yaw)
            f = np.array([sin(a),-cos(a),0.])
            n = np.array([f[1],-f[0],0.])
            for d in (0.*f,.05*f,-.05*f,.12*n,-.12*n):
                origin = at+d+[0.,0.,height+.15]
                dist,hit = mesh.ray(origin,[0.,0.,-1.],.18)
                if hit is None or abs(dist-.15)>.004:
                    raise ValueError(('Unsupported seat',role,point,visible))


def local(q, x, y):
    return tuple(round(float(val),5) for val in (*q.axis.xy(x,y),q.z))


def slots(q):
    for point,approach,height,yaw in seats(q.role):
        angle = radians(q.axis.angle+yaw)
        yield dict(use='seat',point=list(local(q,*point)),seat_height=height,
                   approach=list(local(q,*approach)),
                   facing=[round(sin(angle),6),round(-cos(angle),6),0.])


def venue(q,first_walk):
    day,night = streetscape.HOURS[q.mood.family]
    use = .48+.52*q.mood.activity
    ward = wards.local(q.zone,q.bid,q.axis.x,q.axis.y)
    return dict(id=f"{q.bid}/terrace/{q.edge}-{q.position}",block=q.bid,kind=q.role,
                district=q.zone,trade=ward.trade,wealth=round(q.mood.wealth,4),
                seediness=q.mood.seediness,day=round(use*day,4),night=round(use*night,4),
                walk=first_walk,slots=list(slots(q)))
