"""Test the real street meshes twice, with and without collision proxies."""
from __future__ import annotations
import json
import math
import numpy as np
from ....world.orbital_decks import clearance as cc,deck_survey as ds
from ..sightlines import obstruction
from ..walkin_survey import INTERACTIONS
from ..winter_garden.survey import Volume
from . import access,kit,layout,plan as a,routes,citysigns,post,keepsakes


def interior(directory,index=0):
    src=ds.MeshDirectory(directory)
    for path in (a.ROOT/"SourceAssets/generated/arch_interior_furniture").glob("*.glb"):
        src.sources[path.stem]=path
    house=a.HOUSES[index]
    ids=[]
    site=dict(block_part_ids=ids,instances=[])
    def add(pid,x=.0,y=.0,z=.0,yaw=.0):
        ids.append(pid)
        site["instances"].append([len(ids)-1,0,x,y,z,yaw])
    for pid,frame in kit.components(index):
        add(pid,*frame)
        if pid+"_glass" in src.sources:
            add(pid+"_glass",*frame)
    for pid,_,_,pos,yaw in layout.furniture(house.tenant):
        add(pid,*pos,yaw)
        if pid==a.CHECKOUT:
            add("pp01_harbour_till",*pos,yaw)
    return src,site


def poses(index):
    reg={p["part_id"]:p["slots"] for p in json.loads(INTERACTIONS.read_text())["props"]}
    for pid,_,_,pos,yaw in layout.furniture(a.HOUSES[index].tenant):
        for slot in reg[pid]:
            q=layout.at((*pos,yaw),slot["entry_stand_local_m"])
            yield slot["slot_name"],q,.344
    for name,_,pos,_,_,visits in routes.posts(index):
        yield name,pos,.36
        for at,_,_ in visits:
            yield name,at,.36
    for side in (-1.,1.):
        for key,point in (("order",a.CUSTOMER),("collect",a.COLLECT)):
            yield key,(point[0]*side,*point[1:]),.38
    yield "balance",routes.STUDIO,.38
    yield "model",routes.BRIDGE,.38


def eyes(index):
    for side in (-1.,1.):
        eye=(side*a.CUSTOMER[0],a.CUSTOMER[1],1.594)
        yield "clerk",eye,(side*(a.TILL[0]+.836),a.TILL[1],1.613)
        eye=(side*a.COLLECT[0],a.COLLECT[1],1.594)
        yield "parcel",eye,(side*a.ORDER[0],a.ORDER[1],a.ORDER[2]+.154)
        eye=(side*keepsakes.EYE[0],keepsakes.EYE[1],keepsakes.EYE[2]+1.594)
        # The case, screw press and title are visible from the same stance.
        for dy,h in ((.271,.0),(-.444,.0),(.0,-.531),(.0,.454)):
            x,y,z=keepsakes.LETTER
            yield "letterpress",eye,(side*(x-.051),y+dy,z+h)
    if "tempo" in a.HOUSES[index].tenant:
        yield "balance",(*routes.STUDIO[:2],a.FLOOR+1.593),a.BALANCE
    yield "model",(*routes.BRIDGE[:2],a.TOP+1.593),(9.541,6.292,9.585)


def indoors(directory,index=0,verbose=False):
    src,site=interior(directory,index)
    def fail(*problem):
        if not verbose:
            raise ValueError(problem)
        print(*problem)
    samples=0
    worst=.0
    actors=list(poses(index))
    for solid in (True,False):
        v=Volume(src,site,(-15,-11,-1),(15,10,17),solid)
        for name,path in routes.wings():
            for j,(start,end) in enumerate(zip(path,path[1:])):
                rise=cc.Rise(name,start,end,.92,.0,.0)
                profile=cc.Profile(v,site,rise,solid)
                for side in (-.381,.0,.381):
                    pts=profile.sample(side,.054)
                    floor=pts[:,3]
                    delta=np.abs(np.diff(floor,prepend=floor[0]))
                    samples+=len(floor)
                    worst=max(worst,float(delta.max()))
                    bad=(floor<-3.)|(delta>.279)|(pts[:,4]-floor<1.988)
                    if bad.any():
                        fail(name,solid,j,side,pts[bad][0,:5].round(3))
        for name,point,r in actors:
            lo=np.array(point)-[r,r,-.116]
            hi=np.array(point)+[r,r,1.965]
            for key,t in v.query(site,lo,hi,solid):
                if cc.intersects(t,lo,hi):
                    fail("blocked",name,point,solid,site["block_part_ids"][site["instances"][key][0]])
        for key,eye,pos in eyes(index):
            occluder=obstruction(v,site,eye,pos,solid)
            if occluder:
                fail("hidden",key,solid,occluder)
    return samples,round(worst,4),len(actors)


def fit(city,layer):
    for b in layer["arcades"]:
        frame=b["origin"]
        site=city.local(frame,22.,True)
        low=np.array([-13.925,-9.68,.137])
        high=np.array([13.925,9.671,19.706])
        for solid in (True,False):
            for i,t in city.src.query(site,low,high,solid):
                if cc.intersects(t,low,high):
                    pid=site["block_part_ids"][site["instances"][i][0]]
                    raise ValueError(f"{pid} overlaps {b['id']} solid={solid}")


def public(city,verbose=False):
    samples=0
    worst=.0
    faces=0
    for key,path in routes.PUBLIC.items():
        frame=(*path[0],.0)
        road=np.array([layout.relative(frame,p) for p in path])
        site=city.local(frame,max(map(np.linalg.norm,road)))
        lo,hi=road.min(0)-[3.,3.,1.],road.max(0)+[3.,3.,4.]
        for solid in (True,False):
            v=Volume(city.src,site,lo,hi,solid)
            ok,report=access.station(v,site,road,solid,.067)
            if not ok:
                if verbose:
                    print("route",key,solid,report)
                    continue
                raise ValueError((key,solid,report))
            if key in citysigns.POSTS and not solid:
                faces+=signage(v,site,frame,key,road)
            if key=="freight":
                clerk=np.array(layout.relative(frame,post.CLERK))
                low=clerk+[-.381,-.381,.106]
                high=clerk+[.381,.381,1.962]
                for row,t in v.query(site,low,high,solid):
                    if cc.intersects(t,low,high):
                        raise ValueError(("Luggage post occupied",row,solid))
                for eye,aim in ((road[1],clerk+[.0,.0,1.577]),(road[2],layout.relative(frame,post.READER))):
                    if obstruction(v,site,eye+[.0,.0,1.603],np.array(aim)-[.0,.035,.0],solid):
                        raise ValueError(("Sorting office obstructed",eye,solid))
            if key=="express":
                eye=road[-1]+[.0,.0,1.591]
                aim=np.asarray(layout.relative(frame,routes.READER))
                mark=aim+(eye-aim)*(.067/np.linalg.norm(eye-aim))
                if obstruction(v,site,eye,mark,solid):
                    raise ValueError("Crown Arcade Express screen obstructed")
            samples+=report[0]
            worst=max(worst,report[1])
    return samples,round(worst,4),faces


def audit(city,layer,directory):
    checks=[indoors(directory,i) for i in range(len(a.HOUSES))]
    fit(city,layer)
    samples,outside,faces=public(city)
    return dict(hosts=len(layer["arcades"]),indoor_samples=sum(c[0] for c in checks),
                indoor_step_m=max(c[1] for c in checks),poses=sum(c[2] for c in checks),
                outdoor_samples=samples,outdoor_step_m=outside,
                wayposts=sum(map(len,citysigns.POSTS.values())),readable=faces)

def gates(city,layer,records):
    samples=0
    worst=.0
    for row in layer["arcades"]:
        frame,plot=row["origin"],row["plot"]
        if plot==a.POINT:
            continue
        trail=np.array([layout.relative(frame,p) for p in records[plot]])
        bounds=trail.min(0)-[1.,1.,.75],trail.max(0)+[1.,1.,2.5]
        site=city.local(frame,max(np.linalg.norm(p) for p in trail))
        for solid in (True,False):
            block=Volume(city.src,site,*bounds,solid)
            ok,result=access.station(block,site,trail,solid)
            if not ok:
                raise ValueError(f"Street access {plot} solid={solid}: {result}")
            samples+=result[0]
            worst=max(worst,result[1])
    return dict(stairs=len(records),gate_samples=samples,gate_step_m=round(worst,4))


def signage(v,site,frame,key,road):
    """Find views from eye height to both edges of every painted arrow.
    Check both incoming routes, including on the far side of a junction.
    """
    offsets=[]
    for start,end in zip(road,road[1:]):
        offsets.extend(np.linspace(start,end,int(math.dist(start,end)/.224)+2)[:-1])
    positions=np.array([*offsets,road[-1]])
    views=0
    for j,((x,y,z,yaw),front,back) in enumerate(citysigns.POSTS[key]):
        pole=np.array(layout.relative(frame,(x,y,z)))
        a=math.radians(yaw)
        n=np.array([math.sin(a),-math.cos(a),.0])
        right=np.array([math.cos(a),math.sin(a),.0])
        head=pole+[.0,.0,3.396 if (key,j)==("tern",0) else 2.533]
        gap=np.linalg.norm(positions[:,:2]-head[:2],axis=1)
        nearest=gap.argmin()
        for sign,display in ((1,front),(-1,back)):
            seen=0
            best=.0
            # All three points in the lettering must be visible from
            # the same pedestrian position, not a free camera.
            target=head+n*(.132*sign)
            candidates=[i for i,d in enumerate(gap) if 2.<d<12.5 and sign*(nearest-i)>0]
            for i in sorted(candidates,key=lambda k:abs(7.-gap[k])):
                eye=positions[i]+[0.,0.,1.61]
                cosine=sign*(eye-head).dot(n)/np.linalg.norm(eye-head)
                if cosine<.45:
                    continue
                best=max(cosine,best)
                if any(obstruction(v,site,eye,target+s*right*.75,False) for s in (-1.,.0,1.)):
                    continue
                seen+=1
                if seen>=2:
                    break
            if seen<2:
                raise ValueError(("No readable view of post",key,j,sign,display[0],round(best,2)))
            views+=1
    return views
