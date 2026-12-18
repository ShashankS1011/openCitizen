"""Acceptance checks on final binary geometry, including existing market fit.

Clearances use a 42 cm radius capsule test over the separate visual and
contact layers. The four main pilots cover every trade, one per showcase.
The 22 excluded addresses keep locked rolling shutters at both portals.
"""
from __future__ import annotations

from collections import Counter
import json
import math

import numpy as np

from Tools.sites.city_gen_v2.guesthouse.layout import at
from Tools.sites.city_gen_v2.homes.verify import Deck
from Tools.sites.city_gen_v2.walkin_survey import read_triangles

from . import carve,fountain,layout,marks


def require(condition,message):
    if not condition:
        raise ValueError(message)


def check_hall(data):
    """Check face direction and position, not just the source file signature."""
    doc,groups=carve.read_glb(data)
    targets=list(marks.TARGETS)
    rods=rings=0
    for primitive,group in zip(doc["meshes"][0]["primitives"],groups):
        name=doc["materials"][primitive["material"]]["name"]
        if not name.endswith(("SignagePlate","cdi_emi_cyan")):
            continue
        faces=carve.xyz(group["POSITION"])[group["INDEX"]]
        for ids in carve.connected(faces):
            v=faces[ids].reshape(-1,3)
            if name.endswith("SignagePlate"):
                require(len(ids)==2,"Unrecognized sign topology")
                centre=(v.min(0)+v.max(0))*.5
                panel=min(targets,key=lambda p:math.dist(centre,p[:3]))
                targets.remove(panel)
                _,_,_,yaw,w,h=panel
                normal=np.cross(v[1]-v[0],v[2]-v[0])
                normal/=np.linalg.norm(normal)
                angle=math.radians(yaw)
                width=np.linalg.norm(np.ptp(v[:,:2],axis=0))
                require(math.dist(centre,panel[:3])<.0001 and abs(w-width)<.0001
                        and abs(h-np.ptp(v[:,2]))<.0001,"Unmatched sign plate")
                require(np.allclose(normal,[math.sin(angle),-math.cos(angle),.0],atol=.0001),
                        "Reversed sign plate")
            elif np.max(abs(v))<3.:
                if np.max(v[:,2])<fountain.LOW-.01:
                    rings+=1
                    continue
                x,y,z=v.T
                radial=(abs(x)+abs(y))/math.sqrt(2.)
                side=(abs(x)-abs(y))/math.sqrt(2.)
                spoke=.938+(1.501-.938)*(2.-z)/1.537
                require(np.hypot(side,radial-spoke).max()<.049 and 2.>z.max()>1.9 and z.min()>.46,
                        "A diagonal would protrude from its sleeve")
                rods+=1
    require(not targets and rods==4 and rings==2,"Missing or extra plates, diagonals or rings")


def check_sidecar(plan,base):
    keys=plan["block_part_ids"]
    require((plan["schema"],plan["site"])==(layout.SCHEMA,layout.SITE),"Unexpected layer")
    require(len(keys)==len(set(keys))==45 and keys[0]==carve.ROOT_NAME,"Inventory")
    require([layout.FOLDER+"/SM_"+key for key in keys]==plan["required"],"Wrong package")
    require([f"{a}.SM_{b}" for a,b in zip(plan["required"],keys)]==plan["blocks"],"Wrong object")
    old=layout.addresses(base,layout.ARCADE)
    expected=layout.addresses(base,layout.BAZAAR)
    shops,halls,rows=(plan[n] for n in ("shops","markets","instances"))
    require(len(shops)==len(old)==1001 and len(halls)==len(expected)==34 and len(rows)==8144,"Missing placements")
    require([p["host"] for p in shops]==sorted(old),"Address drift")
    require(set(h["host"] for h in halls)==expected.keys(),"Missing hall")
    require(len({tuple(r["trades"])for r in shops})==len(old),"Duplicate tenant row")
    require({r["host"]for r in shops if r["run"]=="shut"}==layout.SHUT,"Closed lots changed")
    for i,d in enumerate(shops):
        host=d["host"]
        frame=old[host]
        require(rows[i]==[0,*base["instances"][host][1:]],f"Relocated {host}")
        trades=tuple(layout.TRADE.index(k)for k in d["trades"])
        require(len(trades)==len(set(trades))==4,"Repeated shop")
        run=0 if d["run"]=="shut" else layout.RUNS.index(d["run"])
        for j,(key,x,y,z,yaw)in enumerate(layout.Schedule(host,frame,run,trades).pieces()):
            value=rows[len(old)+i*7+j]
            require(value==[keys.index(layout.PREFIX+key),0,*at(frame,(x,y,z)),round((frame[3]+yaw)%360.,5)],
                    f"Detached {key} at {host}")
    for i,d in enumerate(halls):
        for j,key in enumerate(("hall_"+d["hall"],"basin","pool","pool_glass")):
            require(rows[8*len(old)+4*i+j]==[keys.index(layout.PREFIX+key),0,*expected[d["host"]]],
                    f"Detached market {key}")


def check_walkway(deck,sealed):
    find=deck.island
    inside=find(.0,1.558)
    require(inside!=0,"Missing public aisle")
    minimum=min(deck.check(inside,x,y) for y in (1.20,1.965) for x in np.arange(-10.24,10.25,.02))
    require(minimum>=.42,"Narrow aisle")
    entry=math.inf
    for x in (-2.9,2.9):
        foot=find(x,-3.74)
        require(foot!=0,"Missing approach")
        if sealed:
            require(foot!=inside and find(x,0.)==0,"Open portal on closed lot")
        else:
            entry=min(entry,min(deck.check(inside,x,y) for y in np.arange(-3.74,1.612,.02)))
    require(entry>=.70,"Narrow entrance")
    return round(minimum,3),round(entry,3)


def verify(output,places,manifest):
    base=json.loads(layout.BASE.read_bytes())
    plan=json.loads(places.read_bytes())
    check_sidecar(plan,base)
    require([r["id"]for r in manifest["parts"]]==plan["block_part_ids"],"Manifest divergence")
    require(Counter(bool(r.get("collision_triangles")) for r in manifest["parts"])[True]==6,
            "Expected one arcade and five fitout proxies")

    def read(label,proxy=False):
        name=layout.PREFIX+label+("_c.glb" if proxy else ".glb")
        v=read_triangles((output/name).read_bytes())
        require(len(v)>0 and np.isfinite(v).all(),"Invalid mesh "+name)
        return v

    for label in ("pool","pool_glass","basin"):
        t=read(label)
        require(np.linalg.norm(t[:,:,:2],axis=-1).max()<=2.51,"Exterior basin spill")
    hosts=[p for p in plan["shops"] if p["host"] in layout.STUDIES]
    require({t for p in hosts for t in p["trades"]}==set(layout.TRADE),"Study coverage")
    hosts.append(next(p for p in plan["shops"] if p["run"]=="shut"))
    for proxy in (True,False):
        shell=read("arcade",proxy)
        for p in hosts:
            run=p["run"]
            pieces=[shell,read(run,proxy)+[0.,0.,layout.FLOOR]]
            if not proxy:
                for x,key in zip(layout.CENTRES,p["trades"]):
                    shape=read("case_"+key)
                    # This independent limit makes it safe to permute the four trades.
                    occupied=shape[(shape[:,:,2].max(1)>.18)&(shape[:,:,2].min(1)<2.)]
                    display=occupied[occupied[:,:,1].min(1)<1.56]
                    bar=occupied[occupied[:,:,1].max(1)>1.56]
                    require(np.abs(display[:,:,0]).min()>1.0 and display[:,:,1].max()<.75 and
                            bar[:,:,1].min()>2.43,"Occupied route at "+key)
                    pieces.append(shape+[x,0.,layout.FLOOR])
            values=check_walkway(Deck(np.concatenate(pieces),layout.FLOOR,.02),run=="shut")
            print("proxy" if proxy else "visual",run,"two lanes and entries",values)
