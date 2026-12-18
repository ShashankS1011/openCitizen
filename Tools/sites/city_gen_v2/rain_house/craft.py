"""Fired tile, ribbed copper, split timber and cut-stone work for Kharis.

The walls use the same plaster, flagstone and sandstone as the adjoining
Medina homes. There is a separate damp finish only on the wash floor.
"""
from __future__ import annotations

import math
from random import Random

from ....world.orbital_decks.parts import Part, PALETTE
from ..chunk_mesh import ChunkMesh
from ..public_places.medina import rosette
from ..waterfront_mesh import oval, rect


def new():
    materials=dict(PALETTE)
    materials.update(
        deck=("MI_PBR_KharisDampFlagstone",(.247,.215,.183)),
        stone=("MI_PBR_KharisSandstoneFlag",(.584,.407,.246)),
        hull=("MI_PBR_SandstoneBlock",(.621,.45,.283)),
        graphite=("MI_PBR_CharredTimber",(.094,.061,.044)),
        slate=("MI_PBR_CeramicSlateTile",(.132,.176,.193)),
        wall=("MI_PBR_CeramicBathTile",(.815,.817,.736)),
        trim=("MI_PBR_RustyGrate",(.266,.194,.132)))
    mesh = ChunkMesh(tuple(materials.values()))
    mesh.lettering_style = "copper"
    return Part(mesh)


def block(p,x0,y0,z0,x1,y1,z1,mat,solid=False,cut=.0):
    assert min(x1-x0,y1-y0,z1-z0)>1.e-4
    p.box((x0+x1)*.5,(y0+y1)*.5,(z0+z1)*.5,x1-x0,y1-y0,z1-z0,mat,solid,cut)


def prism(p,xy,h,thick,material,solid=False):
    """Extrude a convex section with outward normals."""
    area=sum((xy[j-1][0]*v-xy[j-1][1]*u) for j,(u,v) in enumerate(xy))
    if abs(area)<.000001:
        return
    seq=xy if area>0. else xy[::-1]
    p.loft([[(x,y,h+i*thick) for x,y in seq] for i in (-.5,.5)],material,solid)


def pot(p,x,y,z,r,h,base,trim,solid=False,edges=19,neck=.622):
    """Vessel with a dark mouth, turned lip and irregular slip rings."""
    q=p.moved(x,y,z)
    profile=((0.,.661),(.066,.693),(.26,.922),(.534,1.),(.725,.921),(.857,neck+.06),(.902,neck),
             (.955,neck),(.966,neck+.078),(.986,neck+.078),(1.,neck+.036),(1.,neck-.055),(.843,neck-.052))
    shapes=[oval(.0,.0,a*h,b*r,b*r,edges) for a,b in profile]
    q.loft(shapes,base,solid,caps=False)
    q.drum(.0,.0,h*.843,r*(neck-.051),r*(neck-.051),.013,p.black,edges)
    for k,v in enumerate((.066,.725,.902)):
        u=profile[(1,4,6)[k]][1]
        q.ring(.0,.0,h*v,r*(u+.028),r*(u+.028),r*.067,.043*h,trim,edges)
    q.ring(.0,.0,h*.925,r*(neck+.013),r*(neck+.013),r*.044,.009*h,p.brass,edges)


def tile_band(p,x,y,z,w,h,base,ink,n=None):
    """Glazed lozenges with a half-drop inset and two return lines."""
    q=p.elevation(x,y,z)
    n=n or max(1,round(w/h))
    span=w/n
    q.box(.0,.0,.0,w,h,.026,base)
    for side in (-1.,1.):
        q.box(.0,side*h*.481,.011,w,.039*h,.031,p.brass)
    for i in range(n):
        u=(i-(n-1)*.5)*span
        rhombus=[(u+a*.451*span,b*.396*h) for a,b in ((1,0),(0,1),(-1,0),(0,-1))]
        prism(q,rhombus,.016,.013,ink)
        if i%3==0:
            q.drum(u,.0,.025,.116*h,.116*h,.01,p.brass,8)
        else:
            q.moved(x=u,yaw=45.).box(.0,.0,.024,h*.24,h*.24,.01,base)


def quatrefoil(p,x,y,z,r,brass,paint):
    """Four almond petals around a copper rivet."""
    q=p.elevation(x,y,z)
    q.drum(.0,.0,.0,r,r,.053,paint,16)
    q.ring(.0,.0,.034,r*1.03,r*1.03,r*.088,.033,brass,24)
    for j in range(4):
        u=q.moved(yaw=45.+90.*j)
        prism(u,[(.0,r*.116),(-.208*r,.43*r),(-.126*r,.654*r),
                  (.0,.846*r),(.126*r,.654*r),(.208*r,.43*r)],.037,.02,brass)
    q.drum(.0,.0,.046,.107*r,.107*r,.032,p.brass,12)


def portal(p,width,height,opening=1.984,rise=.677,head=2.185,depth=.376,
           offset=0.,base=None,frame=None,tile=None,ornate=True):
    """An arched opening with individual wedge joints and cut jambs.

    Top and bottom faces share a common soffit curve. The collision
    follows the load-bearing masonry, leaving brass and glaze unblocking.
    """
    base=p.adobe if base is None else base
    frame=p.sand if frame is None else frame
    tile=p.blue if tile is None else tile
    r=opening*.5
    assert r+abs(offset)<width*.5 and head+rise<height
    for s in (-1.,1.):
        w=width*.5-r-s*offset
        cx=offset+s*(r+w*.5)
        p.box(cx,.0,height*.5,w,depth,height,base,True)
        bevel=min(.188,w*.572)
        foot=p.moved(offset+s*(r+.5*bevel),.0,.0)
        foot.box(.0,.0,head*.5,bevel,depth+.128,head,frame,True,.028)
        foot.box(.0,.0,.177,bevel+.11,depth+.224,.354,p.hull,True,.045)
        for z,t,v,m in ((.421,.082,.037,p.bronze),(1.861,.048,.024,tile),
                        (head-.181,.102,.06,p.stone),(head-.058,.129,.147,p.hull)):
            foot.box(.0,.0,z,bevel+v,depth+.142+v,t,m,cut=.022)
        if ornate:
            for a in (-1.,1.):
                foot.box(.0,a*(depth*.5+.068),1.151,.064,.039,1.334,tile)
                for z in (.779,1.573):
                    rosette(foot.moved(yaw=90.+a*90.),.0,-depth*.5-.092,z,.107,p.brass,tile)
    def arc(j,dr=.0):
        th=j*math.pi/16.
        return (offset+(r+dr)*math.cos(th),head+(rise+dr)*math.sin(th))
    q=p.elevation()
    for i in range(16):
        a,b=arc(i),arc(i+1)
        prism(q,(a,(a[0],height),(b[0],height),b),.0,depth,base,True)
        c0=arc(i-.018,-.008) if i else arc(i,-.008)
        c1=arc(i+1-.036,-.008)
        u0=arc(i-.018,.22) if i else arc(i,.22)
        u1=arc(i+1-.036,.22)
        prism(q,(c0,u0,u1,c1),.0,depth+.153,frame if i%4 else p.hull)
        if ornate:
            prism(q,(arc(i,.054),arc(i,.124),arc(i+.96,.124),arc(i+.96,.054)),.0,
                  depth+.165,tile if i%2 else p.wall)
    for s in (-1.,1.):
        q=p.moved(yaw=90.+90.*s)
        q.box(-offset*s,-depth*.5-.082,head+rise+.109,.184,.11,.258,p.stone,cut=.023)
        if ornate:
            quatrefoil(q,-offset*s,-depth*.5-.144,head+rise+.11,.117,p.brass,tile)


def sign(p,x,y,z,w,h,label,ink=None,paint=None,sub="",open_top=False):
    """Inset lettering legible both under the awnings and at night."""
    ink=p.lit if ink is None else ink
    paint=p.cobalt if paint is None else paint
    q=p.moved(x,y,z)
    v=q.elevation()
    v.box(.0,.0,.0,w,h,.076,p.woodgrain,cut=min(.093,.135*h),segments=2)
    v.rim(.0,.0,.047,w-.044,h-.044,.018,min(.066,.111*h),.04,p.brass)
    v.box(.0,.0,.043,w-.082,h-.082,.043,paint,cut=min(.066,.104*h),segments=2)
    q.text(label,.0,-.069,.091*h if sub else .0,w-.37*h-.127,(.372 if sub else .468)*h,ink)
    if sub:
        q.text(sub,.0,-.071,-.245*h,w-.513*h,.145*h,p.wall)
    if w>h*2.4:
        for s in (-1.,1.):
            quatrefoil(q,s*(w*.5-.148*h-.039),-.068,.0,.085*h,p.brass,paint)
    if open_top:
        for s in (-1.,1.):
            q.beam((s*w*.346,.0,h*.46),(s*w*.346,.0,h*.5+.329),.036,p.bronze,n=8)


def lantern(p,x,y,z,r,h,ink=None,stem=.0,metal=None):
    q=p.moved(x,y,z)
    glow=p.warm if ink is None else ink
    coat=p.bronze if metal is None else metal
    profile=((.0,-.5),(.374,-.464),(.87,-.347),(1.,-.189),(.925,.212),(.592,.36),(.461,.371),(.178,.477))
    edges=9
    def cut(a,b):
        return oval(.0,.0,h*b,r*max(a,.063),r*max(a,.063),edges)
    band=[cut(*v) for v in profile]
    q.loft(band[:3],coat)
    q.loft(band[2:6],glow)
    q.loft(band[5:],coat)
    for i in range(edges):
        for j in range(2,5):
            q.beam(band[j][i],band[j+1][i],.052*r,coat)
    for i in (2,3,5,6):
        a,b=profile[i]
        q.ring(.0,.0,b*h,r*(a+.052),r*(a+.052),r*.131,h*.046,p.brass,edges)
    if stem>0.:
        q.drum(.0,.0,h*.5+.5*stem,.013,.013,stem+.048,p.bronze,8)
        q.drum(.0,.0,h*.5+stem,.068,.068,.049,coat,12)


def grille(p,w,h,n=5,m=3,mat=None,solid=False):
    """Open diamonds with cross-grain joints at the corners."""
    ink=p.woodgrain if mat is None else mat
    q=p.elevation()
    q.rim(.0,.0,.0,w,h,.055,.067,.112,ink,1)
    if solid:
        q.box(.0,.0,.0,w,h,.043,-1,True)
    off=.022 if m<=3 else .033
    for j in range(m):
        for i in range(n):
            x=(i-(n-1)*.5)*(w-.075)/n
            z=(j-(m-1)*.5)*(h-.075)/m
            a=(w-.075)*.5/n
            b=(h-.075)*.5/m
            for s in (-1.,1.):
                for b0 in (-1.,1.):
                    q.beam((x+s*a,z,.0),(x,z+b0*b,.0),off,ink,.043)
            if j and (i+j)%2==0:
                q.drum(x,z-b,.025,.04,.04,.024,p.brass,8)


def rug(p,x,y,z,w,d,palette=0):
    body,ink,ground=(
        (p.indigo,p.linen,p.blue),
        (p.wine,p.linen,p.fabric),
        (p.fabric,p.linen,p.indigo),
        (p.hide,p.linen,p.wine),
    )[palette%4]
    q=p.moved(x,y,z)
    q.box(.0,.0,.008,w,d,.016,body,cut=.026)
    for j in range(2):
        q.rim(.0,.0,.019,w-.104-j*.094,d-.104-j*.094,.016+j*.006,.022,.007,
              ground if j else ink)
    n=max(1,round((d-.26)/w))
    span=(d-.282)/n
    for i in range(n):
        v=(i-(n-1)*.5)*span
        for j,k in enumerate((.445,.367,.314,.145)):
            prism(q,[(s*(w-.262)*k,t*span*k+v) for s,t in ((0,1),(1,0),(0,-1),(-1,0))],
                  .019+.0026*j,.003,(ground,ink,body,ground)[j])
        for side in (-1.,1.):
            for end in (-1.,1.):
                a=(w-.252)*side*.356
                b=v+end*span*.296
                m=min(span,w)
                q.moved(a,b,yaw=45.).box(.0,.0,.02,m*.082,m*.082,.005,ground)
    for j in range(round(w/.054)):
        t=(j+.5)*.054-w*.5
        for s in (-1.,1.):
            q.box(t,d*.5*s,.008,.022,.112+.027*math.sin(j*5.),.012,ink)


def cloth(p,x,y,z,w,d,sag,mat,trim,seed=0):
    """Cut and hem a windblown shade on four raised corners."""
    q=p.moved(x,y,z)
    def pos(i,j):
        u=i/18.
        v=j/13.
        edge=math.sin(math.pi*u)*math.sin(math.pi*v)
        length=.096*(math.sin(math.pi*u)+math.sin(math.pi*v))
        return ((u-.5)*w,(v-.5)*d,
                -.6*sag*edge-length+.043*math.sin(seed+8.*math.pi*u+.71*v)+.083*(u-.38)*(v-.17))
    for i in range(18):
        for j in range(13):
            pts=[pos(i+a,j+b) for a,b in ((0,0),(1,0),(1,1),(0,1))]
            m=trim if i in (1,16) or j in (1,11) else mat
            q.face(pts,m)
            q.face([(u,v,h-.012) for u,v,h in pts[::-1]],m)
    for i in (0,18):
        for j in range(13):
            q.beam(pos(i,j),pos(i,j+1),.033,trim,n=6)
    for j in (0,13):
        for i in range(18):
            q.beam(pos(i,j),pos(i+1,j),.033,mat,n=6)


def courses(p,x,y,z,width,height,seed=0,paint=None):
    """Weathered offset coursing on an existing wall, visible from -Y."""
    rng=Random(seed)
    stone=paint if paint is not None else p.hull
    n=max(1,round(height/.317))
    h=height/n
    for j in range(n):
        u=-width*.5
        while u<width*.5-.024:
            span=min(width*.5-u,rng.uniform(.36,.79))
            if width*.5-u-span<.139:
                span=width*.5-u
            d=rng.uniform(.025,.054)
            p.box(x+u+.5*span,y-d*.5,z+(j+.5)*h,span-.016,d,h-.014,stone if rng.random()>.17 else p.stone,
                  cut=min(.012,d*.349))
            u+=span


def arrow(p,x,y,z,angle,r,paint):
    q=p.elevation(x,y,z).moved(yaw=angle)
    q.box(.0,.0,.0,r*1.536,r*.147,.023,paint)
    for s in (-1.,1.):
        q.beam((r*.801,.0,.0),(r*.209,r*.526*s,.0),r*.148,paint,.022)

