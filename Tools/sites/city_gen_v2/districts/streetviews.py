"""Select public eye-level QA photographs of the small-scale street uses."""

from __future__ import annotations

from collections import defaultdict
from math import cos, radians, sin

import numpy as np

from ..urban_blocks.verify.layout import Walk
from .streetscape import SIZES


TITLES = {
    "supper": "Supper terrace", "coffee": "Coffee outside the shops",
    "bench": "A seat on the promenade", "perch": "Workshop bench",
    "shrine": "Street shrine", "sculpture": "Public sculpture",
    "haul": "Dock service", "trolley": "Food cart",
}


def _spots(job):
    """Identify actual street pieces, never an ornamental twin in a shop."""
    parts = [(k, pose) for k, pose in job["placements"]
             if k.startswith(("ub49_streetlife_", "ub49_streetgoods_"))]
    for place in job.get("activity",()):
        # The street designer numbers its furniture independently from
        # verge seats, terrace tables and other later layers of this block.
        if place["kind"] not in TITLES:
            continue
        owner, separator, index = place["id"].rpartition("/")
        if not separator or owner != f"{job['bid']}/bay":
            continue
        if not index.isdecimal() or int(index)>=len(parts):
            raise ValueError(f"Invalid street fixture {place['id']}")
        key, pose = parts[int(index)]
        if not key.endswith("_"+place["kind"]):
            raise ValueError(f"Lost fixture for {place['id']}")
        yield place, pose


def _samples(job):
    """Interpolate along actual surveyed traffic lanes at eye height."""
    result = []
    for row, label in zip(job["walks"],job["labels"],strict=True):
        if row[1]!=15 or not label.startswith(("avenue ","shop ","return ","lane ")):
            continue
        points = np.asarray(row[2:]).reshape(-1,3)
        for a,b in zip(points,points[1:]):
            n = max(1,int(np.linalg.norm(b-a)/.81))
            result.append(a+(np.arange(n)[:,None]+.5)/n*(b-a))
    if result:
        return np.concatenate(result) + [0.,0.,1.59]
    return np.empty((0,3))


def _prospects(job):
    samples = _samples(job)
    for venue,pose in _spots(job):
        x,y,z,yaw = pose
        name = venue["kind"]
        _,d,h = SIZES[name]
        tangent = np.array((cos(radians(yaw)),sin(radians(yaw)),0.))
        front = np.array((tangent[1],-tangent[0],0.))
        subject = np.array((x,y,z+min(1.7,h*.51))) - .5*d*front
        offset = samples-subject
        # A diagonal view includes the adjoining shop and the continuation
        # of the walk, with some separation between two people at a table.
        side, ahead = offset@tangent, offset@front
        distance = np.linalg.norm(offset,axis=1)
        radius = 4.45+.53*h
        good = (ahead>1.95)&(abs(offset[:,2])<1.36)&(distance>3.65)&(distance<8.)
        good &= (ahead>.49*distance)&(abs(side)>.19*distance)
        valid = np.flatnonzero(good)
        if not len(valid):continue
        neighbors = sum(float(np.linalg.norm(subject[:2]-q["slots"][0]["point"][:2]))<11.
                        for q in job["activity"] if q["id"]!=venue["id"])
        loss = abs(distance-radius)+.6*abs(abs(side)-.64*distance)
        for k in valid[loss[valid].argsort()[:3]]:
            eye = samples[k]
            aim = subject-1.12*np.sign(side[k])*tangent
            aim[2] = max(z+1.22,subject[2])
            score = min(6,neighbors)*.27 - loss[k]
            yield score, venue, eye, aim, subject


def _clear(district,eye,subject,aim):
    tests = [subject, subject+[0.,0.,.47], aim]
    scene = district.scene([Walk(i,15,np.stack([eye,x]),None) for i,x in enumerate(tests)])
    # The view to the middle of the fitting ends on its upholstery, canopy
    # or counter. Only check the air before it, plus the open side of frame.
    for target, back in zip(tests,(1.28,1.38,.2)):
        ray = target-eye
        if scene.ray(eye,ray,np.linalg.norm(ray)-back)[1] is not None:
            return False
    return True


def frames(district,jobs,chapter):
    """Reserve only still frames. The films remain signed physical walks."""
    groups = defaultdict(list)
    for job in jobs:
        for item in _prospects(job):
            groups[item[1]["kind"]].append(item)
    used, blocks = set(), defaultdict(int)
    views, notes = [], []
    for role in (*TITLES,"supper","coffee","haul","trolley","bench"):
        choices = sorted(groups[role],key=lambda p:2.*blocks[p[1]["block"]]-p[0])
        for _,venue,eye,aim,subject in choices[:18]:
            if venue["id"] in used or not _clear(district,eye,subject,aim):
                continue
            bid, shot = venue["block"], 564+len(views)
            title = TITLES[role]
            views.append([shot+1000*(chapter-1),bid,*(round(float(x),5) for x in (*eye,*aim)),
                          *([0]*6),69,round(float(eye[2]-1.59),5)])
            notes.append(dict(id=shot,bid=bid,subject=title,route=venue["id"],district=chapter))
            used.add(venue["id"])
            blocks[bid]+=1
            break
    return views, notes
