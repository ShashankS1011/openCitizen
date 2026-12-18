"""Seat the revised roofs against the actual assembled city.

The old dome stays inside every site query even after a roof is accepted.
This is conservative but allows the other optional streets, windows,
skyline and windworks layers to be switched independently. Any new
volume above a roof also joins the clearance index at its installed size.
"""
from collections import Counter
from hashlib import blake2s
import json
import math

import numpy as np

from ..kharis_craft import homes
from ..kharis_skyline import layout as sky, build as skyline
from ..kharis_street import build as lanes
from ..kharis_windows import build as windows
from ..kharis_windworks import clearance as C
from .bay import HOST


# Relative frequencies. Families overlap adjacent districts. The two
# open-air roof colours are tied to households, the taller pieces to trades.
DISTRICTS={
    "grand_bazaar":dict(madder=6,indigo=3,awl=4,malqaf=3,cupola=3,vault=4,basin=2,sail=2,loft=1),
    "central_starport":dict(loft=6,receiver=3,spar=4,venturi=5,indigo=2,vault=3,basin=1,cupola=2),
    "old_medina":dict(vault=7,cupola=4,malqaf=4,awl=4,madder=2,sail=3,basin=3,furnace=1),
    "south_freight":dict(venturi=4,loft=4,furnace=4,awl=2,vault=5,madder=3,indigo=2,receiver=1,spar=2),
    "scrapper":dict(furnace=6,venturi=7,loft=5,awl=2,spar=2,receiver=2,vault=3,madder=1),
    "moisture_guild":dict(still=7,basin=4,sail=4,indigo=4,venturi=2,malqaf=3,vault=3,cupola=1),
    "smuggler":dict(cupola=3,indigo=6,malqaf=2,receiver=3,spar=2,loft=3,awl=4,vault=5,venturi=1)
}
# A mat or a vault can repeat on both wings of a house. Elevation changes,
# sail towers and exposed aerials need more room to read against the sky.
SEPARATION=dict(malqaf=16.,spar=18.,sail=14.,receiver=12.,still=8.,furnace=12.,venturi=9.,loft=8.)
TALL={"malqaf","spar","sail","furnace"}
CHIMNEYS=TALL|{"receiver"}


def chance(i,channel):
    key=f"roofs/{i}/{channel}".encode("utf8")
    return (int.from_bytes(blake2s(key,digest_size=4).digest(),"little")+.5)/2**32


def order(i,district,row):
    """Weighted sampling without replacement and a broad, soft neighbourhood bias."""
    x,y=row[2:4]
    a=math.floor((x+.21*y)/36.)
    b=math.floor((y-.21*x)/36.)
    weights=DISTRICTS[district]
    def key(name):
        local=.59+1.51*chance(f"{a}~{b}",name)**2
        return -math.log(chance(i,name))/(weights[name]*local)
    return sorted(weights,key=key)


def street_with_fittings():
    street,protected=sky._prepare(None,[])
    for kit in (skyline,lanes,windows):
        data=json.loads(kit.OUT.read_bytes())
        if kit==lanes:
            links=data.pop("mounts")
            data["instances"]=[[*r,m[2],0.,m[3]] for r,m in zip(data["instances"],links,strict=True)]
        sky._add_layer(street,data,kit.KIT)
        protected.update(r[0] for r in data["anchors"])
    return street,protected


def _register(street, directory, name, faces):
    # Including the mounting plate in the query would reject houses whose
    # original parapets intentionally meet. Split the *new* geometry by
    # quadrant and height and retain the full extent of each triangle.
    c=faces.mean(axis=1)
    key=4*np.floor(c[:,2]*1.58)+2*(c[:,0]>0.)+(c[:,1]>0.)
    part="krf_roof_"+name
    street.boxes[name]=np.asarray([C._bounds(faces[key==t]) for t in np.unique(key)])
    street.parts[name]=directory/(part+".glb")
    street.index[name]=len(street.files)
    street.files.append(street.parts[name])
    street.ids.append(part)


def plan(directory,envelopes):
    street,protected=street_with_fittings()
    src=homes.catalog()[0]
    for name,faces in envelopes.items():
        _register(street,directory,name,faces)
    keys=list(DISTRICTS)
    regions=src["districts"]
    if any(k not in d["id"] for k,d in zip(keys,regions,strict=True)):
        raise ValueError("Resurvey Mos Karris districts")
    centres=np.array([d["centre"][:2] for d in regions])
    roofs=[i for i,r in enumerate(street.rows) if street.ids[r[0]]==HOST]
    placed=[]
    used=C.Index()
    unchanged=Counter()
    groups={k:Counter() for k in keys}
    for i in sorted(roofs,key=lambda j:chance(j,"priority")):
        if i in protected:
            unchanged["supports"]+=1
            continue
        row=street.rows[i]
        if (i>=len(src["instances"]) or src["instances"][i][1:]!=row[1:]
                or len(row) not in (6,9) or (len(row)==9 and row[6:8]!=[0.,0.])):
            unchanged["existing_edits"]+=1
            continue
        scale=row[8] if len(row)==9 else 1.
        x,y,z=row[2:5]
        d=keys[int(np.argmin(np.linalg.norm(centres-[x,y],axis=1)))]
        # Leave larger original clusters and intact roof groups in the old
        # quarter. Thin out repetitive caps the most near the noisy starport.
        district_rate={"old_medina":.655,"central_starport":.877,"scrapper":.871}.get(d,.804)
        rate=district_rate+.098*math.sin(x*.051+y*.021)*math.cos(y*.093-x*.013)
        if chance(i,"original")>rate:
            unchanged["heritage"]+=1
            continue
        close=used.find([x-19.,y-19.,-1000.],[x+19.,y+19.,1000.])
        near=[(placed[j][1],math.dist(placed[j][2][2:4],(x,y))) for j in close]
        for name in order(i,d,row)[:5]:
            if any((name==n and m<SEPARATION.get(name,6.05)) or
                   (name in CHIMNEYS and n in CHIMNEYS and m<7.3) for n,m in near):
                continue
            if street.consider((i,name,row[2:6],scale)):
                continue
            used.add(len(placed),[x,y,z],[x,y,z])
            placed.append((i,name,row))
            groups[d][name]+=1
            break
        else:
            unchanged["clearance"]+=1
    if len(placed)+sum(unchanged.values())!=len(roofs) or not all(groups.values()):
        raise ValueError("Incomplete roof census")
    return placed,dict(original=len(roofs),kept=unchanged,districts=groups,
                       tested_paths=len(street.routes),reservations=len(street.reserved))

