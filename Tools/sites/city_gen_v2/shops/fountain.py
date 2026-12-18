"""The four falls at the covered market.

The original coping, lower drum and upper gold lamp are retained. Four new
closed struts contain the old luminous rods, which are entirely inside them.
The adjacent water ribbons are independent, non-Nanite refractive surfaces.
The physical footprint stays entirely inside the surveyed octagonal basin.
"""

from __future__ import annotations

import math
import numpy as np

from Tools.sites.city_gen_v2.chunk_mesh import _GLB
from Tools.sites.city_gen_v2.waterfront_mesh import oval
from .layout import PREFIX

LOW=.632
HIGH=2.043
START=1.24
END=1.724
SPILL=2.053
STOP=.603


def body(p):
    """Stone-set brackets, a shell around the delivery column and four broad weirs."""
    # The inlay references the true 8-sided rim. The outermost point
    # remains inside the radius of the existing coping.
    p.ring(.0,.0,.674,2.487,2.487,.049,.019,p.brass,8)
    p.ring(.0,.0,.679,2.348,2.348,.017,.021,p.timber,8)
    p.ring(.0,.0,.67,2.163,2.163,.054,.023,p.bronze,8)
    for i in range(8):
        q=p.moved(yaw=i*45.+22.5)
        q.box(2.085,.0,.679,.17,.303,.026,p.bronze,cut=.041)
        for j in range(5):
            q.box(2.084,(j-2)*.05,.697,.114,.022,.018,p.graphite)
        for sign in (-1.,1.):
            q.drum(2.089,.207*sign,.681,.021,.021,.021,p.steel,9)
    p.ring(.0,.0,.812,.608,.608,.091,.118,p.graphite,24)
    p.ring(.0,.0,.862,.649,.649,.077,.04,p.brass,24)
    p.ring(.0,.0,1.667,.649,.649,.101,.049,p.steel,24)
    p.ring(.0,.0,1.72,.723,.723,.161,.076,p.bronze,24)
    p.ring(.0,.0,1.79,.865,.865,.219,.106,p.graphite,24)
    for k in range(20):
        q=p.moved(yaw=k*18.)
        q.beam((.53,.0,.824),(.531,.0,1.692),.104,p.brass if k%2 else p.timber,depth=.053)
        q.beam((.583,.0,.967),(.583,.0,1.597),.026,p.bronze if k%2 else p.blue,depth=.033)
        q.beam((.557,.0,1.643),(.871,.0,1.862),.076,p.steel)
    for k in range(4):
        # Fully jacket each old 42 mm-radius emissive diagonal. The shell
        # axis extends into the basin below and the upper tray above.
        q=p.moved(yaw=45.+k*90.)
        q.beam((.938,.0,2.),(1.501,.0,.463),.154,p.bronze,n=12)
        q.beam((.99,.0,1.90),(1.12,.0,1.545),.202,p.brass,n=12)
        q.beam((1.34,.0,.916),(1.477,.0,.54),.207,p.brass,n=12)
        q.beam((1.161,.0,1.628),(1.413,.0,.918),.041,p.cobalt,n=8)
        q.drum(1.416,.0,.714,.182,.182,.158,p.slate,14)
        q.ring(1.416,.0,.803,.19,.19,.038,.052,p.steel,14)
        for s in (-1.,1.):
            q.beam((1.049,s*.091,1.869),(1.415,s*.091,.749),.039,p.brass)
        mouth=p.moved(yaw=k*90.)
        mouth.box(1.083,.0,1.997,.473,.662,.149,p.bronze,cut=.072,segments=3)
        mouth.box(1.116,.0,2.057,.393,.609,.046,p.steel,cut=.047)
        mouth.box(1.209,.0,2.048,.215,.465,.053,p.graphite,cut=.024)
        for side in (-1.,1.):
            mouth.box(1.153,.269*side,2.082,.351,.071,.112,p.brass,cut=.027)
    # Radial ribs clamp the old upper rim without whitening the whole edge.
    p.ring(.0,.0,1.871,1.133,1.133,.091,.052,p.graphite,24)
    p.ring(.0,.0,1.925,1.157,1.157,.074,.023,p.brass,24)
    p.ring(.0,.0,2.027,1.169,1.169,.054,.031,p.bronze,24)
    for k in range(16):
        q=p.moved(yaw=11.25+22.5*k)
        q.box(1.136,.0,1.952,.048,.04,.152,p.steel)
    p.ring(.0,.0,2.118,.358,.358,.086,.141,p.graphite,24)
    p.ring(.0,.0,2.209,.382,.382,.061,.073,p.brass,24)


def crown(p,style):
    """Folded ceramic sails turn around the old lamp. Each hall has a different crest."""
    count=(7,5,8,6)[style]
    h=(1.34,.932,1.187,1.513)[style]
    shade=(p.hull,p.bronze,p.cobalt,p.fabric)[style]
    for j in range(count):
        q=p.moved(z=2.187,yaw=360.*j/count+style*13.)
        ext=h*(.92+.079*math.sin(j*2.42))
        nodes=((.281,-.051,.01,.054),(.393,-.061,.16,.101),(.554,-.027,.448,.139),
               (.614,.121,.751,.136),(.563,.259,.91,.067),(.448,.368,1.,.013))
        # A closed folded leaf, tapering towards its tip. The small diagonal
        # flange catches direct daylight from the existing roof opening.
        sections=[]
        ridge=[]
        for u,v,z,width in nodes:
            v*=1. if style%2 else -1.
            x=u*(1.+.071*style)
            sections.append([(x-.037,v-width,z*ext),(x+.042,v,z*ext),
                             (x-.037,v+width,z*ext),(x-.081,v,z*ext)])
            ridge.append((x+.042,v,z*ext))
        q.loft(sections,shade if j%3 else p.brass)
        for a,b in zip(ridge,ridge[1:]):
            q.beam(a,b,.014,p.brass if j%3 else p.hull,n=6)
        q.drum(.309,.0,.081,.036,.036,.101,p.bronze,9)


def pools():
    """Octagonal and sixteen-sided water fills with a shallow radial crown."""
    xyz=[];tri=[]
    for count,sectors,radius,z in ((8,16,2.116,LOW),(16,4,.982,HIGH)):
        start=len(xyz)
        total=count*sectors
        xyz.append((.0,.0,z))
        verts=np.asarray(oval(.0,.0,z,radius,radius,count))
        for ring in range(1,9):
            for i in range(total):
                edge=i//sectors
                t=(i%sectors)/sectors
                a=verts[edge]+(verts[(edge+1)%count]-verts[edge])*t
                x,y=a[:2]*(ring/8.)
                wave=.0025*math.sin(x*17.3-y*9.)+.0011*math.cos(y*15.+x*6.)
                xyz.append((x,y,z+wave))
                k=start+1+(ring-1)*total+i
                nxt=k+1 if i+1<total else k+1-total
                if ring==1:
                    tri.append((start,k,nxt))
                else:
                    tri.extend(((k-total,k,nxt),(k-total,nxt,nxt-total)))
    points=np.asarray(xyz)
    return points,np.asarray(tri),.5+points[:,:2]/4.4


def sheets():
    """Constant outward speed and constant gravity. U is normalized fall time.

    A modest scallop in the spillway and a narrowing tongue lead to the four
    shallow impact patches. Each arc penetrates the water, hiding its endpoint.
    """
    xyz=[];tri=[];uv=[]
    n,m=30,12
    for k in range(4):
        c=math.cos(k*math.pi*.5)
        s=math.sin(k*math.pi*.5)
        start=len(xyz)
        for i in range(n+1):
            t=i/n
            for j in range(m+1):
                u=j/m
                phase=u*math.tau*3.+t*1.3+k*.7
                r=START+(END-START)*t+(.003+.006*t)*math.sin(phase)
                w=(u-.5)*(.453-.096*t+.011*math.cos(t*29.+k))
                z=SPILL-(SPILL-STOP)*t*t+.0031*math.sin(phase)
                xyz.append((c*r-s*w,s*r+c*w,z))
                uv.append((t,u))
                a=start+i*(m+1)+j
                if i<n and j<m:
                    tri.extend(((a,a+m+1,a+m+2),(a,a+m+2,a+1)))
    return np.asarray(xyz),np.asarray(tri),np.asarray(uv)


def water(directory,sheet):
    """Local UV coordinates survive placement, rotation and large world offsets."""
    points,faces,uv=sheets() if sheet else pools()
    name=PREFIX+("pool_glass" if sheet else "pool")
    material="MI_Glass_CanopyClear" if sheet else "MI_PBR_WaterBasin_Opaque"
    a,b,c=np.moveaxis(points[faces],1,0)
    normals=np.zeros_like(points)
    for indices in faces.T:
        np.add.at(normals,indices,np.cross(b-a,c-a))
    length=np.linalg.norm(normals,axis=1)
    if (length<1.e-8).any():
        raise ValueError("Singular fountain normal")
    normals/=length[:,None]
    glb=_GLB(name)

    def gl(x):
        return (x[:,[0,2,1]]*[1.,1.,-1.]).astype(np.float32)

    glb.doc["materials"]=[{"name":material}]
    glb.doc["meshes"][0]["primitives"].append({
        "material":0,
        "indices":glb.add(faces.astype(np.uint32).ravel()),
        "attributes":{
            "POSITION":glb.add(gl(points),position=True),
            "NORMAL":glb.add(gl(normals)),
            "TEXCOORD_0":glb.add(uv.astype(np.float32)),
        },
    })
    glb.write(directory/(name+".glb"))
    return dict(id=name,materials=[material],triangles=len(faces),glass=sheet)
