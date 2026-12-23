"""Inspect real skyway joints. Camera choice has no influence on the plan."""
from __future__ import annotations

import math
import numpy as np

from ..urban_blocks.verify.layout import Walk

# Fixed inspection addresses on the original survey include the triple crossing
# above the ore silos, two alternate tower meshes and every connection type.
SHOTS = (
    (4, "Lens tower landing"), (304, "Ore terminal crossing"), (123, "Transfer bay"),
    (141, "Glass link"), (146, "Civic gallery"), (54, "Suspended bearing"),
    (256, "Cargo pier"), (42, "Service gallery"), (86, "Lower catwalk"),
    (14, "Workshop link"), (215, "Freight siding"), (241, "Factory passage"),
    (292, "Transfer arm"),
)


def angles(span):
    a,b = (np.asarray(end["tip"]) for end in span["ends"])
    length = np.linalg.norm(b-a)
    along = (b-a)/length
    side = np.array([along[1],-along[0],0.])
    height = .42 if span.get("undertray") else 1.36
    up = np.array([0.,0.,1.])
    ends = [np.mean(e["bearings"],axis=0) if e.get("bearings") else np.asarray(e["tip"])
            for e in span["ends"]]
    centre = .5*(ends[0]+ends[1])+height*up
    targets = [centre,a+up*height,b+up*height,
               (a+ends[0])*.5,(b+ends[1])*.5,ends[0],ends[1]]
    full = max(length,np.linalg.norm(ends[1]-ends[0]))
    for angle in (.43,-.43,.15,-.15,.85,-.85):
        for sign in (-1.,1.):
            for tilt in (.26,-.22,.59):
                # Keep a clear view of the entire deck including both receivers.
                eye = centre+full*(sign*side*.82+along*angle+up*tilt)
                if eye[2] < centre[2]-min(8.,centre[2]*.6):
                    continue
                score = abs(tilt-.15)+abs(abs(angle)-.43)
                yield eye,targets,score


def choose(district, span):
    options = list(angles(span))
    paths = [Walk(i,15,np.vstack([eye,*points]),None) for i,(eye,points,_) in enumerate(options)]
    # Test the entire fan of rays to both supports, also near their outer edges.
    paths += [Walk(i,15,np.stack([eye,point]),None)
              for i,(eye,points,_) in enumerate(options) for point in points[3:5]]
    mesh = district.scene(paths)
    best = None
    for eye,targets,penalty in options:
        score = -.25*penalty
        for i,target in enumerate(targets):
            ray = target-eye
            length = np.linalg.norm(ray)
            hit,face = mesh.ray(eye,ray,length)
            if hit is not None and hit<2.:
                break
            if face is None or hit>=length-2.6 or mesh.owner(face).key==span['key']:
                score += (2.1 if i==0 else 1.)
            elif i==0:
                break
        else:
            if best is None or score > best[0]:
                best = score, eye, targets[0]
            if score>8.06:
                break
    if best is None or best[0]<3.:
        return None
    return best[1:]


def frames(district, records, plans, chapter):
    views,notes = [],[]
    spans = {span["span"]:span for span in records}
    for i,label in SHOTS:
        if i not in spans:
            continue
        result = choose(district,spans[i])
        if not result:
            continue
        eye,aim = result
        bid = min(plans,key=lambda p:math.dist(aim[:2],p["centre"][:2]))["bid"]
        shot = 564+len(views)
        views.append([shot+1000*(chapter-1),bid,*(round(float(n),5) for n in (*eye,*aim)),
                      *([0]*6),76,-1.])
        notes.append(dict(id=shot,bid=bid,subject=label,route=f"skybridge {i}",district=chapter))
    return views,notes
