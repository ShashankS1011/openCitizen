"""Evergreen foliage at Crown Quay and the central civic boulevards.

A cluster contains an opaque irregular core and overlapping sprigs. The
volumes keep their silhouette beyond pedestrian distance, where Nanite
would otherwise collapse the thin leaves into the branches.
"""
from __future__ import annotations

import math
from random import Random

if __package__:
    from .skyline import object_path
    from .waterfront_mesh import Model, oval
else:
    from skyline import object_path
    from waterfront_mesh import Model, oval


CROWN = "meridian_next_olive_crown"
SHADE = "meridian_next_linden"
PLANTING = (CROWN,SHADE)
# Existing planter trunks converge at almost the same level. Add exactly
# one crown, leaving the authored planter, roots and branching in place.
TRUNKS = {
    "mkhs_sculpted_olive_tree_planter_3m": (0.,1.),
    "mkst_tree_grate_planter_bed_4m": (.12,1.12),
    "mkf_sculpted_planter_tree": (.10,.94),
}


def plant(site,geometry,dock):
    from .capitol_walk import LEVEL
    rows = site["instances"]
    kinds = site["block_part_ids"]
    layers = []
    ids = {}
    for pid in PLANTING:
        ids[pid] = len(kinds)
        kinds.append(pid)
        site["blocks"].append(object_path(pid))
        geometry["waterfront_modules"].append(pid)
    rng = Random(45077)
    sources = (row for row in rows if kinds[row[0]] in TRUNKS)
    def distance(row):
        return math.dist(row[2:4],dock["centre"][:2])
    for r in sorted(sources,key=distance):
        if distance(r)>1580. or len(rows)+len(layers)>=61918:
            break
        offset,size = TRUNKS[kinds[r[0]]]
        scale = size*rng.uniform(.943,1.048)
        # Keep the base of the graft fixed while varying the canopy size.
        z = round(r[4]+offset+2.27*(1.-scale),3)
        layers.append([ids[CROWN],r[1],r[2],r[3],z,round(rng.uniform(0.,360.),2),0.,0.,round(scale,4)])
    for x in (14.23,50.6,94.44):
        for y in (282.,285.2):
            layers.append([ids[SHADE],layers[0][1],x,y,round(LEVEL+.88,3),round(rng.uniform(0.,360.),2)])
    report = site["streetscape"]
    start = report["first_forecourt"]
    rows[start:start] = layers
    report["first_forecourt"] += len(layers)
    report["canopies"] = len(layers)
    site["counts"].update(total_instances=len(rows),unique_blocks=len(kinds))


def _sprig(m,p,a,length,rng):
    """A whorl of curled broad leaves around a woody shoot."""
    xy = math.cos(a),math.sin(a)
    dz = rng.uniform(-.31,.65)
    tip = (p[0]+xy[0]*length,p[1]+xy[1]*length,p[2]+length*dz)
    for i in range(7):
        k = i/7.
        x,y,z = [u+k*(v-u) for u,v in zip(p,tip)]
        angle = a+(-1. if i%2 else 1.)*rng.uniform(.59,1.41)*(1.-.5*k)
        u,v = math.cos(angle),math.sin(angle)
        h = length*rng.uniform(.53,.95)
        w = h*rng.uniform(.23,.42)
        b = rng.uniform(-.28,.47)
        def leaf(f,g,vertical):
            return (x+u*h*f-v*w*g, y+v*h*f+u*w*g, z+h*(b*f+vertical))
        stem = leaf(0.,0.,0.)
        q = leaf(.56,0.,.115)
        end = leaf(1.,0.,-.071)
        left,right = leaf(.46,1.,.231),leaf(.46,-1.,.192)
        material = m.green if i!=1 or rng.random()<.47 else m.olive
        # Folded opaque two-sided leaf silhouette. Overlapping triangles
        # with opposing normals are avoided using a convex underside.
        for face in ((stem,q,left),(q,end,left),(stem,right,q),(q,right,end),
                     (stem,left,end),(stem,end,right)):
            m.face(face,material)


def _tuft(m,p,r,rng):
    x,y,z = p
    radii = r,r*rng.uniform(.82,1.19),r*rng.uniform(.61,.85)
    def point(a,b,f):
        u = math.cos(b)*f
        return (x+radii[0]*math.cos(a)*u, y+radii[1]*math.sin(a)*u,
                z+radii[2]*math.sin(b)*f)
    n = 9
    phase = rng.uniform(0.,math.pi)
    rings = []
    for k in range(5):
        b = (k-2)*.686
        rings.append([point(phase+i*math.tau/n,b,rng.uniform(.71,.95)) for i in range(n)])
    m.loft(rings,m.green if rng.random()<.82 else m.olive)
    for i in range(15):
        a = phase+i*2.39996
        b = math.asin(2*(i+.34)/15.-1.)
        _sprig(m,point(a,b,.72),a,r*rng.uniform(.30,.52),rng)


def _trunk(m,rng):
    levels = [(-.16,.42,0.,0.),(.4,.31,.06,.11),(1.42,.245,.09,.02),
              (1.92,.194,.03,.09),(2.67,.163,-.1,.09),(3.6,.137,0.,0.),
              (4.66,.086,.19,.08),(5.74,.045,.27,.13)]
    m.loft([oval(x,y,z,r,r*.86,12,i*.082) for i,(z,r,x,y) in enumerate(levels)],m.bark,True)
    for i in range(11):
        a = i*math.tau/11
        x,y = .74*math.cos(a),.74*math.sin(a)
        m.beam((x,y,-.02),(.1*x,.1*y,rng.uniform(.43,.93)),rng.uniform(.11,.19),m.bark,n=7)


def make_tree(mesh,slots,pid,*,sockets=None):
    full = pid==SHADE
    if not full and pid!=CROWN:
        raise ValueError(pid)
    m = Model(mesh,slots)
    rng = Random(1566 if full else 917)
    if full:
        _trunk(m,rng)
    else:
        # Collision belongs to the existing planter. Only the material at
        # the graft, directly inside the current trunk, needs a solid body.
        m.drum(0.,0.,2.235,.041,.041,.247,m.bark,8,True)
    for i in range(19 if full else 12):
        f = i/(18 if full else 11)
        a = i*2.39996
        direction = math.cos(a),math.sin(a)
        length = (2.18 if full else 1.04)*math.sqrt(1.-f*f)*rng.uniform(.83,1.05)
        x,y = direction[0]*length,direction[1]*length
        z0 = 2.34+f*2.72 if full else 2.24+f*.32
        z = (3.88+2.41*f if full else 3.06+.91*f)+rng.uniform(-.15,.14)
        r = .62 if full else .365
        start = (.05,.064,z0)
        middle = (x*.53+.19*rng.uniform(-1.,1.),y*.52,z0+.66*(z-z0))
        end = (x,y,z)
        m.beam(start,middle,.17*r,m.bark,n=7)
        m.beam(middle,end,.102*r,m.bark,n=6)
        for j in range(4 if full else 3):
            phi = a+2.18*j
            q = (x+r*.74*math.cos(phi),y+r*.74*math.sin(phi),z+r*rng.uniform(-.35,.5))
            m.beam(end,q,.06*r,m.bark,n=5)
            radius=r*rng.uniform(.79,1.16)
            if sockets is not None:
                sockets.append((start,middle,end,q,radius))
            _tuft(m,q,radius,rng)
