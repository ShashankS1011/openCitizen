"""Survey the space outside Mos Karris from its real gates and farm anchors.

Writes a linear RGBA *data field* in the same metre frame as modular site
instances. R carries wheel and foot wear, G the wide dust fan, B packed gravel
and A individual work yards. No lighting or color is baked. Every site instance
in the sidecar reuses an original prop and is grounded on the live planet.
"""
import argparse
import json
import math
from pathlib import Path
import random

import numpy as np
from PIL import Image
from scipy.interpolate import CubicHermiteSpline
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT/"Content/Places/mos_karran_v2.json"
TEX = ROOT/"SourceAssets/generated/kharis/Wayfield.png"
LAYOUT = ROOT/"Content/Data/Caravan.json"
WIDTH, SIDE = 3584., 4096
CELL = WIDTH / SIDE


def path(points, radius, grade=1.):
    """C1 trail through waypoints. Keep bends wider than a vehicle."""
    knots = np.array(points, dtype=float)
    ds = np.linalg.norm(np.diff(knots, axis=0), axis=1)
    assert ds.min() > 4
    s = np.r_[0., ds.cumsum()]
    curve = CubicHermiteSpline(s, knots, np.gradient(knots, s, axis=0))
    t = np.linspace(0., s[-1], math.ceil(s[-1]/1.15)+1)
    xy = curve(t)
    r = radius * (1 + .055*np.sin(.131*t) + .12*np.sin(.023*t+knots[0,0]))
    r[:10] = radius
    return xy, r, grade


def layout(data):
    gates = data["fortified_perimeter_wall"]["gates"]
    farms = [tuple(a["centre"][:2]) for a in data['outer_homesteads']]
    east,north,west,breaker,south,caravan = gates
    def approach(gate, points):
        x,y = gate["centre"][:2]
        dx,dy = gate["out_normal"]
        return path([(x-dx*6,y-dy*6),(x,y),(x+34*dx,y+34*dy), *points],gate["clear_width_m"]*.47)
    # Follows the postern, watchgate, convoy gate, salvage yard, market and
    # caravan arch. The ridge work yards branch off the wider through routes.
    routes = [
        approach(east, [(611,91),(642,247),(680,360),farms[3]]),
        approach(north, [(16,431),(22,510),farms[2]]),
        approach(west, [(-477,285),(-538,365),farms[1],(-885,492),(-1190,680),(-1630,703)]),
        approach(breaker, [(-498,-208),(-592,-313),(-619,-417),farms[0],(-804,-614),(-1026,-691),(-1580,-1104)]),
        approach(south, [(-180,-460),farms[5]]),
        approach(caravan, [(102,-437),(227,-545),(302,-724),(514,-1104),(548,-1310),(793,-1670)]),
        path([(227,-545),(313,-572),(469,-526),(560,-536),farms[4],(892,-440),(1280,-555),(1712,-482)],4.3,.87),
        path([farms[4],(629,-385),(606,-265),(570,-100),(611,91)],2.7,.78),
        path([(-180,-460),(-3,-492),(102,-437)],2.6,.81),
        path([(-592,-313),(-472,-344),(-337,-450),(-180,-460)],3.3,.74),
        path([(-498,-208),(-538,-90),(-529,48),(-477,145),(-477,285)],3.5,.75),
        path([(-477,285),(-367,369),(-272,393),(-95,373),(16,431)],2.7,.78),
        path([farms[2],(137,524),(267,448),(421,456),(555,399),(680,360)],2.3,.68),
        path([(16,431),(118,402),(200,375),(267,448)],2.3,.7),
        path([farms[2],(-62,774),(-93,1093),(-422,1557)],2.65,.61),
        path([(642,247),(758,236),(1012,359),(1345,285),(1680,306)],2.4,.53),
    ]
    return routes


def strokes(routes):
    """One centreline for worn material, tyre furrows and the cover exclusion."""
    for route, (xy, rs, grade) in enumerate(routes):
        for idx in range(0, len(xy)-1, 5):
            yield route, idx, xy[idx], xy[min(idx+5,len(xy)-1)], rs[idx], grade


def track_bed(routes):
    """A small uncompressed RGBA8 station field in the same frame as Wayfield.

    RG encode unit cross-road direction, B gives half the wheel gauge in
    metres/2 and A is signed distance to the middle over +/- 9 metres.
    Interpolate local coordinates first. The shader can then shade a 20 cm rut
    inside a 3.5 m texel without baking subpixel stripes into the texture.
    Cancel orientation near junctions so disjoint routes cannot bridge.
    """
    size = 1024
    step = WIDTH / size
    nearest = np.full((size, size), 256., np.float32)
    crossing = nearest.copy()
    owner = np.full((size, size), -1, np.int16)
    image = np.full((size, size, 4), 128, np.uint8)
    image[:, :, 2] = 0
    for route, idx, a, b, r, grade in strokes(routes):
        # Extend the field several texels beyond the road. Fade only at
        # the very outside, beyond the reach of the traffic mask.
        i, j = np.floor(a / step + size/2).astype(int)
        l, t = max(0, i-7), max(0, j-7)
        h, w = min(size, j+8), min(size, i+8)
        region = np.s_[t:h,l:w]
        x = ((np.arange(l,w)+.5)*step-WIDTH/2-a[0])[None,:]
        y = ((np.arange(t,h)+.5)*step-WIDTH/2-a[1])[:,None]
        length = np.linalg.norm(b-a)
        dx, dy = (b-a)/length
        signed = y*dx-x*dy
        along = x*dx+y*dy
        d2 = signed**2+(along-np.clip(along,0.,length))**2
        old, ids = nearest[region], owner[region]
        keep = d2 < old
        different = ids != route
        cross = crossing[region]
        cross[different] = np.minimum(cross, np.maximum(d2,old))[different]
        old[keep] = d2[keep]
        ids[keep] = route
        pixels = image[region]
        pixels[keep, :3] = np.rint([127.5*(1-dy),127.5*(1+dx),127.5*(min(.53*r,1.54)+.25*math.sin(idx*.019))]).astype(np.uint8)
        pixels[keep, 3] = np.rint(np.clip(127.5+signed[keep]*(127.5/9), 0, 255)).astype(np.uint8)
    confidence = np.clip((np.sqrt(crossing)-np.sqrt(nearest)-1.)/4., 0., 1.)
    image[:, :, :2] = np.rint((image[:, :, :2]-127.5)*confidence[:, :, None]+127.5).astype(np.uint8)
    return image


def lane_segments(routes):
    # Store 1 cm resolution. CPU uses the exact same chord and brush radius.
    return [[round(float(v), 2) for v in (*a, *b, r)]
            for _, _, a, b, r, _ in strokes(routes)]


def raster(data, routes):
    result = np.zeros((SIDE,SIDE,4),np.uint8)
    def rect(x,y,r):
        bounds = np.clip(np.array([x-r,x+r,y-r,y+r])/CELL+SIDE/2,0,SIDE-1).astype(int)
        x0,x1,y0,y1 = bounds
        return (result[y0:y1+1,x0:x1+1], ((np.arange(x0,x1+1)+.5)*CELL-WIDTH/2)[None,:]-x,
                ((np.arange(y0,y1+1)+.5)*CELL-WIDTH/2)[:,None]-y)
    def mark(dst,i,mask):
        np.maximum(dst[:,:,i],(255*np.clip(mask,0.,1.)+.5).astype(np.uint8),out=dst[:,:,i])

    # Broad wear survives junctions as the deepest rut of either route.
    for _,idx,start,end,r,grade in strokes(routes):
        step=end-start
        length=np.linalg.norm(step)
        dx,dy=step/length
        dst,x,y=rect(*start,22+r*4)
        along=x*dx+y*dy
        d=np.hypot(x*dy-y*dx,along-np.clip(along,0.,length))
        meander=.25*np.sin(.019*idx)
        t0=min(r*.53,1.54) + meander
        rut=np.exp(-((d-t0)/.55)**2)
        lane=np.clip((r+.68-d)/1.24,0,1)
        mark(dst,0,grade*(lane*.62+rut*.38))
        mark(dst,1,grade*np.exp(-(d/(r*3+4))**2))
        mark(dst,2,grade*(.37*lane+.42*max(0,math.sin(.018*idx+2))*np.exp(-(d/(r+2))**2)))

    def pad(x,y,yaw,hx,hy,power):
        dst,s,t=rect(x,y,max(hx,hy)*2.4)
        u=(s*math.cos(yaw)+t*math.sin(yaw))/hx
        v=(-s*math.sin(yaw)+t*math.cos(yaw))/hy
        dist=(u**4+v**4)**.25
        mark(dst,3,power*np.clip(1.6-1.1*dist,0.,1.))
        mark(dst,1,power*np.maximum(0,1.-.45*dist))
    for farm in data["outer_homesteads"]:
        pad(*farm["centre"][:2],math.radians(farm['yaw_deg']),43,31,.92)
    for g in data["fortified_perimeter_wall"]["gates"]:
        x,y=g["centre"][:2]
        dx,dy=g["out_normal"]
        pad(x+12*dx,y+12*dy,math.atan2(dy,dx),32,18,.75)
    # Buttresses, drifts of spoil and swept flats at the base of the wall.
    for row in data['instances']:
        if data['block_part_ids'][row[0]].startswith(('kwg_curtain','kwg_outer_dune','kwg_wall_corner')):
            pad(row[2],row[3],math.radians(row[5]),17,11,.59)
    return result,pad


def place(data, routes, pad):
    rng=random.Random(38401)
    names=data["block_part_ids"]
    road=np.concatenate([a for a,b,c in routes])
    widths=np.concatenate([b for a,b,c in routes])
    tree=cKDTree(road)
    city=cKDTree([a[2:4] for a in data['instances']])
    parts=[]
    fields=[]
    def safe(q,r):
        gap,j=tree.query(q)
        return (gap>widths[j]+r+2 and city.query(q)[0]>r+15 and
                all(math.dist(q,(x,y))>r+s+.8 for x,y,s in fields))
    def add(kind,q,yaw,r,sc):
        if not safe(q,r*sc): return False
        fields.append((*q,r*sc))
        parts.append([names[kind],*map(lambda v:round(float(v),3),[*q,math.degrees(yaw),sc])])
        return True
    # Each road has a different occupation. Draw occasional tight groups
    # with an open forecourt facing the trail. Leave gaps for through views.
    yards=[
        [(105,5),(106,4.5),(107,2.6),(113,2.4),(108,2.4),(110,1.3),(34,2.5)],
        [(102,7),(109,3),(37,2.4),(79,4.8),(112,2.4),(110,1.3),(16,3.2)],
        [(103,6),(106,4.5),(102,7),(108,2.4),(110,1.3),(33,2.6),(112,2.4)],
    ]
    count=0
    for i,(xy,rs,grade) in enumerate(routes):
        kind=(0,1,2,0,1,2,2,0,1,0,0,1,1,2,1,2)[i]
        stops=([.15,.42,.7] if i in (0,1,4) else [.044,.093,.155,.223,.32] if i<6 else
               [.14,.32,.73] if i<14 else [.21])
        for at in stops:
            j=min(len(xy)-3,max(2,int(len(xy)*at)))
            center=xy[j]
            if np.linalg.norm(center)>850: continue
            along=xy[j+1]-xy[j-1]
            along/=np.linalg.norm(along)
            for sign in [1,-1]:
                if rng.random()>.70: continue
                out=sign*np.array([-along[1],along[0]])
                yaw=math.atan2(along[1],along[0]) + (math.pi if sign>0 else 0.)
                q=center+out*(rs[j]+rng.uniform(18,32))
                group=yards[kind]
                key,size=group[0]
                if not add(key,q,yaw+rng.uniform(-.1,.1),size,rng.uniform(.92,1.11)): continue
                count+=1
                pad(*q,yaw,25,19,rng.uniform(.65,.98))
                for k in range(rng.randint(9,16)):
                    key,size=rng.choice(group[1:])
                    off=q+along*rng.uniform(-25,25)+out*rng.uniform(-14,16)
                    add(key,off,yaw+rng.uniform(-.32,.32),size,rng.uniform(.84,1.13))
                # An occasional short fence on the dune side. Never block the road.
                if rng.random()<.57:
                    for n in range(-2,rng.randint(0,4)):
                        add(111,q+out*21+along*(6.6*n),yaw,2.72,1.)
                if kind==1:
                    for offset in (31,42):
                        for n in range(-2,3):
                            add(37,q+out*offset+along*(9*n),yaw,2.4,rng.uniform(.94,1.14))
    return parts,count


def generate(field=TEX, layout_path=LAYOUT):
    sidecar=layout_path
    data=json.loads(INPUT.read_text())
    assert data["seed"]==202612 and data["version"]=="mos_karran_v4"
    routes=layout(data)
    canvas,pad=raster(data,routes)
    props,yards=place(data,routes,pad)
    assert yards>=19 and len(props)>140
    # A long falloff makes the smaller routes vanish before the map boundary.
    edge=np.clip((1660-np.abs((np.arange(SIDE)+.5)*CELL-WIDTH/2))/468,0.,1.)
    edge=edge**2*(3-2*edge)
    for i in range(0,SIDE,128):
        strength=edge[i:i+128,None]*edge[None,:]
        canvas[i:i+128]=(canvas[i:i+128]*strength[:,:,None]+.5).astype(np.uint8)
    for pos in [a["centre"] for a in data["outer_homesteads"]+data["fortified_perimeter_wall"]["gates"]]:
        x,y=(np.array(pos[:2])/CELL+SIDE/2).astype(int)
        assert canvas[y,x,0]>45 and canvas[y,x,3]>80
    assert not np.any(canvas[:10]) and not np.any(canvas[-10:]) and not np.any(canvas[:,:10]) and not np.any(canvas[:,-10:])
    field.parent.mkdir(exist_ok=True,parents=True)
    Image.fromarray(canvas).save(field)
    Image.fromarray(track_bed(routes)).save(field.with_name(field.stem+'_bed.png'))
    sidecar.parent.mkdir(exist_ok=True,parents=True)
    info=dict(site='mos_karran_v2',seed=data["seed"],width=WIDTH,routes=len(routes),yards=yards,instances=props,
              lanes=lane_segments(routes))
    sidecar.write_text(json.dumps(info,separators=(',',':'))+'\n')
    print(f"{len(routes)} tracks, {yards} work yards, {len(props)} fittings. All six gates and six homesteads reached.")


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--field',type=Path,default=TEX)
    parser.add_argument('--layout',dest='layout_path',type=Path,default=LAYOUT)
    generate(**vars(parser.parse_args()))

