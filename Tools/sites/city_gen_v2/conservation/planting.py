"""Evergreen bay and fan palms for the existing street planter kit."""
from __future__ import annotations
from functools import lru_cache
from random import Random
import json
import math

from ..streets import plan as p
from ..arcades.plan import BASE
from . import quay
from .detail import frond

KINDS={"mkl_potted_palm_planter":"palm","mkf_sculpted_planter_tree":"bay",
       "mkhs_sculpted_olive_tree_planter_3m":"olive","mkst_tree_grate_planter_bed_4m":"olive"}
BOUNDS=((*quay.FRAME[:3],155.),(*p.LIBRARY[:3],86.),(*p.SIGNALS[1],64.),
        (*p.TEA[:3],67.),(*p.CIVIC[:3],66.))


@lru_cache(maxsize=1)
def placements():
    base=json.loads(BASE.read_text())
    streets=json.loads(p.OUT.read_text())
    changes={q["host"] for q in streets["streets"]}
    positions={key:[] for key in KINDS.values()}
    occupied=set()
    for group in (base,streets):
        for index,row in enumerate(group["instances"]):
            if group is base and index in changes:
                continue
            key=group["block_part_ids"][row[0]]
            if key not in KINDS or len(row)!=6:
                continue
            x,y,z,yaw=row[2:6]
            if not any(math.dist((x,y),point[:2])<=point[3] and abs(z-point[2])<4.21 for point in BOUNDS):
                continue
            # Leave through-building palms on their existing lower
            # shelf, clear of circulation and the clerestory lights.
            if abs(y-p.LIBRARY[1])<14.1 and abs(x-p.LIBRARY[0])<16.2:
                continue
            if abs(y-p.TEA[1]-4.731)<4.956 and abs(x-p.TEA[0])<8.821:
                continue
            if KINDS[key]=="palm" and any(
                math.dist((x,y,z),pose["point"])<1.45
                for job in streets["npc_spots"] for pose in [job,*job.get("windows",[])]
            ):
                # Parcel sorters and café guests lean into neighbouring
                # planters. Retain their authored clearance envelopes.
                continue
            if (x,y,z) in occupied:
                continue
            positions[KINDS[key]].append((x,y,z,yaw))
            occupied.add((x,y,z))
    return positions


def polar(angle,radius,h):
    return (math.cos(angle)*radius,math.sin(angle)*radius,h)


def leaf(m,start,end,width,angle,slot):
    # A cupped, twisted blade. The silhouette is cut out by geometry,
    # avoiding masked and translucent sorting at eye level.
    sx,sy,sz=start
    ex,ey,ez=end
    t=.56
    x=(1.-t)*sx+t*ex
    y=(1.-t)*sy+t*ey
    z=(1.-t)*sz+t*ez
    dx=width*math.cos(angle)
    dy=width*math.sin(angle)
    dz=.39*width*math.sin(3.*angle)
    ridge=(x,y,z+width*.774)
    for sign in (1.,-1.):
        flank=(x+dx*sign,y+dy*sign,z+dz*sign)
        for patch in ((start,flank,ridge),(ridge,flank,end)):
            m.face(patch,slot)
            m.face(patch[::-1],slot)


def pinnule(m,root,angle,length,width,arc,dip,twist,slot):
    """Narrow bent leaflet with a folded ridge and a fine drooping tip.

    The shoulder emerges from the exact stem point. The two sides twist
    together along the vein instead of ending in a broad planar diamond.
    """
    c,s=math.cos(angle),math.sin(angle)
    last=None
    for t in (.0,.186,.411,.681,.857,1.):
        offset=length*t*(1.-.292*t*t)
        drift=length*(.086*math.sin(math.pi*t)+twist*.181*t*t)
        x=root[0]+c*offset-s*drift
        y=root[1]+s*offset+c*drift
        z=root[2]+arc*math.sin(math.pi*t)-dip*t**1.61
        roll=twist*(t*1.48-.47)
        w=width*(.022+.977*math.sin(math.pi*(.108+.892*t))**.77)
        row=[]
        for side in (-1.,.0,1.):
            ww=w*side
            row.append((x-s*ww*math.cos(roll),y+c*ww*math.cos(roll),z+ww*math.sin(roll)-abs(ww)*.493))
        if last:
            for i in range(2):
                pts=(last[i],row[i],row[i+1],last[i+1])
                m.face(pts,slot)
                m.face(pts[::-1],slot)
        last=row


def palm(m):
    """Three frond clusters on the actual multi-stem ceramic planter."""
    rng=Random(4685)
    for i in range(13):
        az=i*2.4
        x=.331*math.cos(az)
        y=.331*math.sin(az)
        frond(m,(x,y,.708),polar(az+.177,.558,.736+rng.random()*.237),
              rng.uniform(.221,.351),rng.uniform(.034,.052),m.sage if i%4==1 else m.leaf)
    # Pick up the three diverging crown shafts in mkl_potted_palm_planter.
    # Diameters and offsets are measured at the top of their last ring.
    for index,(yaw,r,z,count,reach) in enumerate(((25.,.22,2.06,10,1.029),
                                                  (152.,.28,1.72,6,.819),
                                                  (278.,.26,1.38,4,.641))):
        x,y,_=polar(math.radians(yaw),r*(math.sin(math.pi*.72)+.2),z)
        for i in range(count):
            az=i*2.4+.28*index
            radius=reach*rng.uniform(.83,1.061)
            spread=math.hypot(x,y)+radius
            if spread>1.224:
                radius*=1.224/spread
            angle=az+rng.uniform(-.09,.09)
            lift=1.076 if index==0 else .794 if index==1 else .543
            rise=lift*rng.uniform(.362,.549)
            arch=lift*rng.uniform(.352,.565)
            wind=rng.uniform(-.227,.25)
            if i%5==0:
                radius*=.533
                rise+=lift*.613
            # Age and weight show most on the oldest, lowest leaves.
            def stem(t):
                a=angle+wind*t
                return (x+math.cos(a)*radius*t, y+math.sin(a)*radius*t,
                        z+.057+rise*t+arch*math.sin(math.pi*t))
            last=stem(.0)
            for j in range(1,10):
                u=j/9.
                point=stem(u)
                m.beam(last,point,.025-.017*u,m.sage,n=5)
                if j>=3 and (index==0 or j%3):
                    for side in (-1.,1.):
                        s=u-rng.uniform(.012,.081)
                        root=tuple(a+(b-a)*(1.-(u-s)*9.) for a,b in zip(last,point))
                        direction=angle+wind*s+side*rng.uniform(.979,1.332)
                        length=(.271+.108*math.sin(math.pi*s))*(1.-.241*s)*rng.uniform(.78,1.071)
                        if index==2:
                            length*=.719
                        pinnule(m,root,direction,length,rng.uniform(.022,.042),
                                rng.uniform(.006,.041),length*(.481+.461*u),
                                rng.uniform(-.928,.943),m.sage if rng.random()<.213 else m.leaf)
                last=point
            pinnule(m,last,angle+wind,.239,.024,.004,.182,.61,m.leaf)


def _growth(m,bark,points,radii,angle,n):
    """A continuous taper through the bends. The first cap starts inside its parent."""
    from ..waterfront_mesh import cross,minus,unit
    frame=(-math.sin(angle),math.cos(angle),0.)
    sections=[]
    for i,(p,r) in enumerate(zip(points,radii)):
        axis=unit(minus(points[min(i+1,len(points)-1)],points[max(0,i-1)]))
        u=unit(cross(frame,axis))
        v=cross(axis,u)
        ring=[]
        for j in range(n):
            c,s=r*math.cos(j*math.tau/n),r*math.sin(j*math.tau/n)
            ring.append(tuple(a+b*c+d*s for a,b,d in zip(p,u,v)))
        sections.append(ring)
    m.loft(sections,bark)


def _blade(m,root,angle,length,width,rise,roll,curve):
    # Asymmetric shoulders with a raised vein that flattens at the tip.
    c,s=math.cos(angle),math.sin(angle)
    def pt(t,x,z):
        u=t*length
        v=x+curve*length*t*t
        return root[0]+c*u-s*v,root[1]+s*u+c*v,root[2]+rise*t+length*.122*math.sin(math.pi*t)+z
    tip=pt(1.,0.,-.024*length)
    vein=pt(.483,.0,.109*width)
    a=pt(.321,-.487*width,-.487*width*roll)
    b=pt(.279,.444*width,.444*width*roll)
    d=pt(.693,-.418*width,-.418*width*(roll+.221))
    e=pt(.758,.353*width,.353*width*(roll+.221))
    outline=(root,a,d,tip,e,b)
    for i,v in enumerate(outline):
        m.face((outline[i-1],v,vein),m.leaf)
        m.face((vein,v,outline[i-1]),m.leaf)


def _along(a,b,t):
    return tuple(x+t*(y-x) for x,y in zip(a,b))


def _shaft(z,olive):
    # The two olive hosts diverge higher up. This is inside both trunk sections.
    if olive:
        return (.026,.0,z)
    stem=((.04,.04,1.64),(-.08,.09,1.94),(-.02,.02,2.24),(.04,-.02,2.48))
    for a,b in zip(stem,stem[1:]):
        if a[2]<=z<=b[2]:
            return _along(a,b,(z-a[2])/(b[2]-a[2]))
    raise ValueError(z)


def bay(m,olive=False):
    """Secondary growth for the three existing tree planters. All lengths in metres."""
    rng=Random(23877 if olive else 44546)
    # Match the live host trunk mapping. FoliageGreen is a matte organic
    # surface. OliveArmor is metal and belongs to painted hulls.
    bark=len(m.mesh.materials)
    m.mesh.materials=(*m.mesh.materials,("MI_PBR_WarmWood",(.50,.30,.16)))
    count=5 if olive else 4
    for k in range(count):
        a=k*math.tau/count+.217+rng.uniform(-.208,.139)
        crown=(k+.52)/count
        z0=2.104+.194*crown if olive else 1.912+.303*crown
        start=_shaft(z0,olive)
        wind=rng.uniform(-.436,.415)
        reach=rng.uniform(.445,.631) if olive else rng.uniform(.375,.659)
        x,y,_=polar(a+wind,reach,0.)
        fork=(x,y,z0+(.713 if olive else .531)+crown*.407)
        inner=_along(start,fork,.47)
        inner=(inner[0]-.091*math.sin(a),inner[1]+.086*math.cos(a),inner[2]-.051)
        _growth(m,bark,(start,inner,fork),(.048,.035,.024),a,6)
        for wing in (-1.,1.):
            angle=a+wing*.771+rng.uniform(-.28,.301)
            height=(2.951 if olive else 2.663)+crown*.45+rng.uniform(-.081,.302)
            if olive:
                height+=.136+crown*.265
            height=max(height,fork[2]+.201)
            length=rng.uniform(.549,.953)*(1.-.474*crown) if wing>0 else rng.uniform(.394,.827)
            u,v,w=polar(angle,length*1.08,height+(1.-wing)*.231)
            end=(u+x,v+y,w)
            mid=_along(fork,end,.49)
            mid=(mid[0]+.098*math.sin(a),mid[1]-.057*math.cos(a),mid[2]+.061)
            _growth(m,bark,(fork,mid,end),(.026,.018,.008),angle,5)
            for j in range(6):
                t=.424+j*.314
                node=_along(fork,mid,t) if t<1. else _along(mid,end,t-1.)
                side=1. if j%2 else -1.
                b=angle+wind*.51+side*rng.uniform(.708,1.669) if j<5 else angle+wind
                length=rng.uniform(.304,.412)
                u,v,h=polar(b,length,rng.uniform(.039,.304)-.023*j)
                elbow=(node[0]+.44*u,node[1]+.44*v,node[2]+.44*h+.126)
                top=(node[0]+u,node[1]+v,node[2]+h)
                _growth(m,bark,(node,elbow,top),(.012,.007,.003),b,4)
                _spray(m,rng,node,elbow,top,b,olive)
    if not olive:
        # One terminal replaces the bare fork in the middle of the crown.
        top=_shaft(2.27,False)
        fork=(-.221,.147,3.309)
        head=(-.144,.021,3.918)
        _growth(m,bark,(top,(-.12,.052,2.753),fork,head),(.029,.023,.012,.004),2.71,6)
        for j in range(6):
            angle=1.254+j*2.4
            t=.678+.26*j
            side=_along((-.12,.052,2.753),fork,t) if t<1. else _along(fork,head,t-1.)
            dx,dy,dz=polar(angle,rng.uniform(.264,.394),rng.uniform(.008,.244)-.032*j)
            end=(side[0]+dx,side[1]+dy,side[2]+dz)
            mid=(side[0]+.57*dx,side[1]+.57*dy,side[2]+.57*dz+.114)
            _growth(m,bark,(side,mid,end),(.011,.007,.003),angle,4)
            _spray(m,rng,side,mid,end,angle,False)
        # Secondary growth on four of the original planter's lower limbs.
        # Match the tapered branch sweep of build_mkf_sculpted_planter_tree.
        # Keep the leaves high enough to see people past the opening.
        for x0,y0,z0,az,r,lift in ((.14,-.08,1.32,-135.,.66,.42),
                                  (.04,.04,1.64,-30.,.72,.48),
                                  (-.08,.09,1.94,75.,.68,.50),
                                  (-.08,.09,1.94,170.,.62,.46)):
            a=math.radians(az)
            c,s=math.cos(a),math.sin(a)
            join=(x0+r*.76*c+.06*s,y0+r*.76*s-.06*c,z0+lift*.84)
            crown=(join[0]+c*.159,join[1]+s*.159,max(join[2]+.174,2.219))
            _growth(m,bark,(join,crown),(.019,.009),a,6)
            for side in (1.,-1.):
                b=a+side*rng.uniform(.501,.966)
                u,v,h=polar(b,rng.uniform(.213,.354),rng.uniform(.109,.234))
                node=(crown[0]+u,crown[1]+v,crown[2]+h)
                mid=(crown[0]+u*.545,crown[1]+v*.545,crown[2]+h*.545+.072)
                _growth(m,bark,(crown,mid,node),(.009,.006,.003),b,4)
                _spray(m,rng,crown,mid,node,b,False,young=True)


def _spray(m,rng,node,elbow,top,b,olive,young=False):
    for i in range(13):
        t=.134+1.866*i/12.
        base=_along(node,elbow,t) if t<1. else _along(elbow,top,t-1.)
        direction=b+(1 if i%2 else -1)*rng.uniform(.478,2.019) if i<12 else b
        size=rng.uniform(.196,.285) if olive else rng.uniform(.222,.314)
        if young:
            size*=.749
        width=size*(rng.uniform(.294,.381) if olive else rng.uniform(.342,.416))
        tilt=rng.uniform(-.78,.583) if olive or young else rng.uniform(-.883,.477)
        _blade(m,base,direction,size,width,size*tilt,rng.uniform(-.697,.591),rng.uniform(-.229,.319))


def pieces():
    for key,maker in (("bay",bay),("olive",lambda m:bay(m,True)),("palm",palm)):
        points=placements()[key]
        if points:
            yield key,maker,points

