"""Choose inspection views from the surviving skyline and surveyed landmark shells.

The cameras use the same city coordinates as the street layer. A view id is
assigned to the nearest occupied block for the review map alone. No parked ship,
pedestrian position or player start is required underneath an aerial view.
"""
from __future__ import annotations

import json
import math

import numpy as np
import shapely as s

from ..quarters import renewal, survey
from ..streets.curbs import FIT
from .views import Skyline


# Labels refer to the source addresses on the immutable base tape.
LANDMARKS = {
    35: "Concord Spire", 36: "Eastern arch", 37: "Western arch",
    38: "Terraced exchange", 39: "Upper terraces",
    40: "Arcology gardens", 41: "Northern gardens",
    54: "Carrier berth", 74: "Lens tower",
    468: "North louvers", 469: "South louvers",
}


def coverage(sky, eye, targets):
    """Test each ray at both ends of its cut through every occluding volume."""
    rays = s.linestrings(np.stack((np.broadcast_to(eye[:2],targets[:,:2].shape),targets[:,:2]),axis=1))
    index, solids = sky.tree.query(rays,predicate='intersects')
    active = (sky.high[solids]+.75 >= np.minimum(eye[2],targets[index,2])) & (
             sky.low[solids]-.75 <= np.maximum(eye[2],targets[index,2]))
    index, solids = index[active], solids[active]
    seen = np.ones(len(targets),dtype=bool)
    if len(index):
        cuts = s.intersection(rays[index],sky.tree.geometries[solids])
        points, row = s.get_coordinates(cuts,return_index=True)
        delta = targets[index[row]]-eye
        t = (delta[:,:2] * (points-eye[:2])).sum(1) / np.maximum((delta[:,:2]**2).sum(1),1e-7)
        z = eye[2]+t*delta[:,2]
        lo, hi = np.full(len(index),np.inf), np.full(len(index),-np.inf)
        np.minimum.at(lo,row,z)
        np.maximum.at(hi,row,z)
        seen[index[(lo<=sky.high[solids]+.75)&(hi>=sky.low[solids]-.75)]]=False
    return seen


def vantage(sky, centre, foot, height, radius, sweep=False):
    """Prioritize a legible silhouette and its ground contact in the same view."""
    target = np.array([*centre,foot + height*(.15 if sweep else .41)])
    distance = max(83., radius*2.25, height*(.69 if sweep else 1.23))
    best = None
    for j in range(32):
        turn = (j+.24)*math.tau/32
        c,u = math.cos(turn),math.sin(turn)
        marks = np.array([[centre[0]-u*w*radius,centre[1]+c*w*radius,
                           foot+height*z] for z in (.03,.27,.65,.89) for w in (-.31,0.,.31)])
        for tilt in ((.68,1.1,.37) if sweep else (.18,-.08,.48,.84)):
            eye = target+[c*distance,u*distance,tilt*distance]
            # Overfly quarter rooflines even at the berth or a low dome.
            if eye[2]<foot+38. or not sky.open_eye(eye):
                continue
            visible = coverage(sky,eye,marks).reshape((4,3)).mean(1)
            score = np.dot([2.8,1.4,.9,.3] if sweep else [1.8,2.,1.5,1.1],visible)
            score += .11*abs(c*u) - .075*abs(tilt-(.68 if sweep else .1))
            if best is None or score > best[0]:
                best = score,eye
    if best is None:
        raise ValueError(f"No open flight sightline at {centre}")
    return best[1],target


def frames(jobs, plans, chapter):
    if not plans:
        return [],[]
    active,_ = survey.instances(survey.load())
    extents = {k:v['extent'] for k,v in json.loads(renewal.CATALOGUE.read_bytes()).items()}
    # Omit only the measured subject. Other fitted landmarks continue to
    # occlude it. Cache the much larger non-landmark index across all views.
    fixed = Skyline.retained([*jobs,dict(removed=list(FIT))])
    ids = list(FIT)
    shapes,low,high = survey.obbs([active[i] for i in ids],extents)
    views, notes = [],[]
    for i in [*ids,35,74]:
        keep = np.asarray(ids)!=i
        sky = Skyline(np.r_[fixed.tree.geometries,shapes[keep]],np.r_[fixed.low,low[keep]],
                      np.r_[fixed.high,high[keep]])
        j = ids.index(i)
        centre = shapes[j].centroid.coords[0]
        radius = math.sqrt(shapes[j].area)*.55
        foot = active[i][1][4]
        near = len(views)>=len(ids)
        eye,aim = vantage(sky,centre,foot,max(4.,high[j]-foot),radius,near)
        bid = min(plans,key=lambda p:math.dist(centre,p['centre'][:2]))['bid']
        shot = 564+len(views)
        frame = [round(float(x),5) for x in (*eye,*aim)]
        views.append([shot+1000*(chapter-1),bid,*frame,*([0]*6),70 if near else 77,-1.])
        notes.append(dict(id=shot,bid=bid,subject=LANDMARKS[i]+(" · approach" if near else ""),
                          route="landmark "+str(i),district=chapter))
    return views,notes
