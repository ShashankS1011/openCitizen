"""Door travel, secure guest access, seat approaches and all six stair flights.

Survey the exported art and its collision partners separately. A floor whose
render mesh is navigable but whose collision partner is not fails the build.
"""
from __future__ import annotations

import json
import math

import numpy as np
from scipy import ndimage

from ....world.orbital_decks import clearance as cc, deck_survey as ds
from ..sightlines import obstruction
from ..walkin_survey import INTERACTIONS
from ..winter_garden.survey import Volume
from . import kit,layout,plan,routes


def frame(directory,index=0,locked=()):
    src=ds.MeshDirectory(directory)
    leaf="th01_door"
    ids=[]
    site=dict(block_part_ids=ids,instances=[])
    def place(name,pos,yaw=0.,scale=1.):
        if name not in ids:
            ids.append(name)
        site["instances"].append([ids.index(name),0,*pos,yaw,.0,.0,scale])
    for pid,pos in kit.components(index):
        place(pid,pos)
        if pid+"_glass" in src.sources:
            place(pid+"_glass",pos)
    for prop in kit.furniture(index):
        place(prop["part_id"],prop["local_pos"],prop["yaw_deg"])
    for g in plan.GATES:
        rec=layout.gate(50646,(.0,.0,.0,.0),g)
        nx,ny,_=rec["world_normal"]
        angle=math.degrees(math.atan2(nx,-ny))
        d=.0 if g.code in locked else g.width*.92*rec["swing_sign"]
        p=(g.x-ny*d,g.y+nx*d,g.z)
        place(leaf,p,angle,(g.width/1.6,1.,g.height/2.4))
    return src,site


def exterior(base,host,frame,directory):
    """Include possible intruding cables, buildings, raised streets and pads."""
    src=ds.MeshDirectory(directory)
    for path in (plan.ROOT/"SourceAssets/generated/cities/arden_meridian").glob("*.glb"):
        src.sources[path.stem]=path
    ids=list(base["block_part_ids"])
    ids[ids.index("meridian_next_chunk_17")]="th01_pier"
    rows=[]
    for n,r in enumerate(base["instances"]):
        if n==host:
            continue
        pid=ids[r[0]]
        distance=936. if pid.startswith("meridian_next_chunk_") or pid=="th01_pier" else 97.
        if math.dist(frame[:2],r[2:4])<distance:
            rows.append([*r[:2],*layout.relative(frame,r[2:5]),r[5]-frame[-1],*r[6:]])
    # The two newer street layers also reach Crown Quay. Test the
    # actual fit with their storefronts and platforms installed as well.
    for suffix in ("winter_garden","saffron"):
        path=plan.SITE.with_name(f"meridian_next_{suffix}_v1.json")
        if not path.is_file():
            continue
        neighbours=json.loads(path.read_text())
        for group in [neighbours,*([neighbours["street"]] if "street" in neighbours else [])]:
            offset=len(ids)
            ids.extend(group["block_part_ids"])
            for r in group["instances"]:
                if math.dist(frame[:2],r[2:4])<117.:
                    rows.append([offset+r[0],r[1],*layout.relative(frame,r[2:5]),r[5]-frame[-1],*r[6:]])
    return src,dict(block_part_ids=ids,instances=rows)


def pier(base,directory,verbose=False):
    count=0
    worst=0.
    for index,host,unit,f in layout.hosts(base):
        src,site=exterior(base,host,f,directory)
        for pid in ("th01_house","th01_house_glass"):
            site["block_part_ids"].append(pid)
            site["instances"].append([len(site["block_part_ids"])-1,0,.0,.0,.0,.0])
        for solid in (True,False):
            lo=(-10.3,-14.852,-.534)
            hi=(10.3,9.266,18.7)
            block=Volume(src,site,lo,hi,solid)
            for idx,t,mn,mx,*_ in block.modules:
                pid=site["block_part_ids"][site["instances"][idx][0]]
                if pid.startswith("th01_house"):
                    continue
                mask=np.all((mx>[-9.86,-8.839,.134])&(mn<[9.86,8.839,18.71]),axis=1)
                if not np.any(mask):
                    continue
                # Thin triangles that span a frontage can overlap the bounding
                # rectangle without intersecting the bit of street it covers.
                for face in t[mask]:
                    if clipped(face,(-9.856,-8.836,.138),(9.856,8.835,18.71)):
                        message=f'Shell {host} {pid} intrudes, solid={solid}: {face.round(3)}'
                        if not verbose:
                            raise ValueError(message)
                        print(message)
                        break
            approaches=[((.0,-13.08,.0),(.0,-7.66,.0),.507)]
            if host==50646:
                approaches.append(((3.496,-14.1,.0),(.0,-11.33,.0),.413))
            for start,end,offset in approaches:
                profile=cc.Profile(block,site,cc.Rise("street",start,end,1.7,.0,.0),solid)
                for side in (-offset,.0,offset):
                    a=profile.sample(side,.05)
                    diff=np.r_[.0,np.abs(np.diff(a[:,3]))]
                    bad=(diff>.295)|(a[:,4]-a[:,3]<2.04)|(a[:,3]<-.38)
                    if bad.any():
                        message=f'Street {host} {side} solid={solid}: {a[bad][:1].round(3)}'
                        if not verbose:
                            raise ValueError(message)
                        print(message)
                    worst=max(worst,float(diff.max()))
                    count+=len(a)
    return dict(street_samples=count,street_max_step=round(worst,4))


def clipped(verts,lo,hi):
    """Clip a triangle against six halfspaces, retaining any interior sliver."""
    work=list(verts)
    for k in range(3):
        for value,side in ((lo[k],1.),(hi[k],-1.)):
            if not work:
                return False
            new=[]
            for n,b in enumerate(work):
                a=work[n-1]
                yes=(a[k]-value)*side>=0.
                now=(b[k]-value)*side>=0.
                if yes!=now:
                    new.append(a+(b-a)*((value-a[k])/(b[k]-a[k])))
                if now:
                    new.append(b)
            work=new
    return len(work)>0


def passages():
    yield from routes.public()
    for code in plan.ROOMS:
        yield from routes.room(code)
    for i in range(3):
        for name,_,p,_,pose,visits in routes.posts(i):
            if visits:
                yield name,[p,*[v[0] for v in visits],p]


def walk(src,site,solid,verbose=False):
    worst=.0
    room=4.
    samples=0
    for name,points in passages():
        for j,(a,b) in enumerate(zip(points,points[1:])):
            profile=cc.Profile(src,site,cc.Rise(name,a,b,.8,.0,.0),solid)
            for offset in (-.386,.0,.386):
                q=profile.sample(offset,.046)
                floor=q[:,3]
                head=q[:,4]-floor
                steps=np.r_[.0,np.abs(np.diff(floor))]
                err=(floor<-100.)|(steps>.251)|(head<2.031)|(np.abs(floor-q[:,2])>.251)
                if err.any():
                    s=q[err][0]
                    k=int(s[-1])
                    pid=site["block_part_ids"][site["instances"][k][0]] if k>=0 else "floor"
                    message=f"{name} {j} offset={offset} {s.round(3)} {pid} solid={solid}"
                    if not verbose:
                        raise ValueError(message)
                    print(message)
                worst=max(worst,float(steps.max()))
                room=min(room,float(head.min()))
                samples+=len(q)
    return dict(path_samples=samples,max_step=round(worst,4),min_height=round(room,4))


def seats(index):
    props={k["part_id"]:k for k in json.loads(INTERACTIONS.read_text())["props"]}
    for item in kit.furniture(index):
        frame=(*item["local_pos"],item["yaw_deg"])
        for slot in props[item["part_id"]]["slots"]:
            yield item["room"],layout.at(frame,slot["entry_stand_local_m"])


def connected(src,site,index,solid,verbose=False):
    marks=[]
    for name,q,_,_ in routes.marks():
        if name!="street":
            marks.append((name,q))
    for label,p,_,_,_ in targets(index):
        marks.append((label,p))
    for j in range(3):
        for name,_,p,_,_,visits in routes.posts(j):
            marks.append((name,p))
            marks.extend((name,v[0]) for v in visits)
    marks.extend(seats(index))
    marks.append(("clerk",plan.CLERK))
    for code in plan.ROOMS:
        for name,p in routes.room(code):
            marks.append((name,p[-1]))
    minimum=8.
    for floor in range(4):
        layer=src.project(site,ds.Section((-10.01,-9.211,10.01,9.211),floor*plan.HEIGHT,res=48),
                          solid).finish(.354)
        centre=layer.regions[layer.grid(plan.DOWN_X,plan.HALL)]
        for label,pt in marks:
            if abs(pt[2]-floor*plan.HEIGHT)>.112:continue
            x=layer.grid(*pt[:2])
            good=layer.regions[x]
            if not good or good!=centre:
                message=f"Unreachable {label} {pt} {layer.describe(site,pt)} vs {centre}, solid={solid}"
                if not verbose:
                    raise ValueError(message)
                print(message)
            minimum=min(minimum,float(layer.clear[x]))
    return dict(spots=len(marks),minimum_radius=round(minimum,4))


def locked(directory,index,verbose=False):
    src,site=frame(directory,index,plan.ROOMS)
    checked=0
    for floor in (1,2):
        for solid in (True,False):
            sec=src.project(site,ds.Section((-10.2,-9.421,10.2,9.36),floor*plan.HEIGHT,res=29),
                                  solid).finish(.295)
            centre=sec.regions[sec.grid(plan.DOWN_X,plan.HALL)]
            for code in plan.ROOMS:
                if plan.level(code)!=floor:
                    continue
                x,y,_=plan.shell(code,plan.PASSAGE,-.91)
                guest=sec.regions[sec.grid(x,y)]
                if not centre or not guest or guest==centre:
                    message=f"Room {code} has an unsecured route to the hall, solid={solid}"
                    if not verbose:
                        raise ValueError(message)
                    print(message)
                checked+=1
    return dict(secure=checked)


def audit(base,layer,directory,verbose=False):
    summary=[]
    for index in range(4):
        src,site=frame(directory,index)
        if index==0:
            summary.append(pier(base,directory,verbose))
            summary.append(locked(directory,index,verbose))
        for solid in (True,False):
            field=Volume(src,site,(-10.3,-9.933,-.7),(10.3,9.412,18.377),solid)
            if index==0:
                summary.append(walk(field,site,solid,verbose))
            if solid:
                summary.append(controls(field,site,verbose,index))
            summary.append(connected(field,site,index,solid,verbose))
    return summary



def targets(index=0):
    """Standing interaction marks. Last value is the object's allowed surface depth."""
    yield "clerk",plan.DESK,(.0,.111,1.551),2.86,.0
    yield "bell",plan.DESK,(-.611,-.935,1.18),2.11,.27
    yield "folio",plan.DESK,(.678,-.889,1.107),2.11,.27
    yield "chart",(5.812,-4.922,.0),(7.116,-5.993,1.416),2.22,.44
    yield "tides",(-6.866,5.197,4.08),(-6.866,6.649,4.963),2.07,.27
    yield "proof",(.337,6.247,8.16),(.337,7.632,9.358),2.39,.27
    yield "photo",(.337,6.247,8.16),(.337,7.797,10.476),3.14,.27
    yield "coast",(-5.144,-4.995,12.24),(-5.169,-5.963,13.898),2.04,.27
    for code in plan.GUEST:
        def pt(x,y,z=.0):
            return plan.shell(code,x,y,z)
        yield "case",pt(plan.PASSAGE,-6.798),pt(4.419,-8.031,1.159),2.14,.27
        yield "trunk",pt(1.823,-6.858),pt(1.791,-7.684,.336),2.19,.27
        yield "bed",pt(1.639,-2.512),pt(1.614,-1.403,.862),2.33,.27
        yield "console",pt(1.639,-2.512),pt(.294,-1.414,1.536),2.18,.27
        yield "basin",pt(7.368,-.917),pt(7.311,.654,.997),2.22,.27
        kind=plan.style(index,code)
        x,y,z=((-.201,-7.481,.804),(-.362,-6.883,.949),(.0,-7.077,1.413),(.0,-7.518,.794))[kind]
        at=pt(7.776,-5.695 if kind in (1,2) else -6.066)
        yield f"folio_{kind}",at,(at[0]+x,y,at[2]+z),2.21,.325


def controls(src,site,verbose=False,index=0):
    """The on-foot F ray must meet the same surface as the line-of-sight
    rule. A working menu cannot repair an unreachable or occluded prop.
    """
    count=0
    for name,p,target,reach,radius in targets(index):
        for height in (1.521,1.612,1.748):
            for x,y in ((.0,.0),(.087,.0),(-.087,.0),(.0,.087),(.0,-.087)):
                eye=np.add(p,(x,y,height))
                d=np.subtract(target,eye)
                length=float(np.linalg.norm(d))
                hit=obstruction(src,site,eye,eye+d*3./length,collision=True)
                distance=math.dist(eye,hit[-1]) if hit else math.inf
                # A clear view of the clerk is required. All other marks
                # must actually hit a collision surface within use range.
                if length>reach or distance+radius<length or (not hit and name!="clerk"):
                    note=f"Interaction {name} from {eye.round(3)}, aim {target} ({length:.3f}), hit {hit}"
                    if not verbose:
                        raise ValueError(note)
                    print(note)
                count+=1
    return dict(usable_rays=count)

