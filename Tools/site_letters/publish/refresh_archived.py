"""One-off, CPU-only conversion of the eight exact original sign props.

Review by default. --out creates a new overlay directory containing only
updated visual meshes and the adjacent complete manifests. No in-place mode.
Use this against the archived source data, never after a DCC regeneration.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))

from site_letters import outline, relief
from site_letters.panels import alley_signs


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_glb(data):
    magic,version,size,json_bytes,chunk = struct.unpack_from("<4s4I",data)
    require((magic,version,size,chunk)==(b'glTF',2,len(data),0x4e4f534a),"Expected GLB 2.0")
    end=20+json_bytes
    doc=json.loads(data[20:end])
    require(struct.unpack_from("<I4s",data,end)==(len(data)-end-8,b'BIN\0'),"Missing binary chunk")
    blob=data[end+8:]
    prim=doc["meshes"][0]["primitives"]
    require(len(doc["meshes"])==len(doc["nodes"])==len(doc["buffers"])==1,"Unexpected GLB layout")
    def get(i):
        a=doc["accessors"][i]
        v=doc["bufferViews"][a["bufferView"]]
        require(a.get("byteOffset",0)==0 and "byteStride" not in v,"Interleaved accessor")
        dims={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a["type"]]
        dtype={5126:"<f4",5123:"<u2",5125:"<u4"}[a["componentType"]]
        n=a["count"]*dims
        require(n*np.dtype(dtype).itemsize==v["byteLength"],"Unexpected payload size")
        return np.frombuffer(blob,dtype=dtype,count=n,offset=v["byteOffset"]).reshape(-1,dims)
    arrays=[{**{k:get(v) for k,v in g["attributes"].items()},
             "INDEX":get(g["indices"]).reshape(-1,3)} for g in prim]
    return doc,arrays


def write_glb(src,groups):
    doc=copy.deepcopy(src)
    views=doc["bufferViews"]=[]
    accessors=doc["accessors"]=[]
    binary=bytearray()
    def add(idx,arr):
        while len(binary)%4:
            binary.append(0)
        ac=src["accessors"][idx].copy()
        count=len(arr)
        view=src["bufferViews"][ac["bufferView"]].copy()
        view.update(byteOffset=len(binary),byteLength=arr.nbytes)
        ac.update(count=count,bufferView=len(views))
        if "min" in ac:
            ac.update(min=arr.min(0).tolist(),max=arr.max(0).tolist())
        views.append(view)
        binary.extend(arr.tobytes())
        accessors.append(ac)
        return len(accessors)-1
    active=[]
    for g,arr in zip(doc["meshes"][0]["primitives"],groups):
        if arr is None:
            continue
        g["attributes"]={k:add(v,arr[k]) for k,v in g["attributes"].items()}
        g["indices"]=add(g["indices"],arr["INDEX"].reshape(-1,1))
        active.append(g)
    doc["meshes"][0]["primitives"]=active
    doc["buffers"][0]["byteLength"]=len(binary)
    while len(binary)%4:
        binary.append(0)
    text=json.dumps(doc,separators=(",",":"),allow_nan=False).encode("utf8")
    text+=b' '*(-len(text)%4)
    out=struct.pack("<4sIII4s",b"glTF",2,len(text)+len(binary)+28,len(text),b"JSON")+text
    return out+struct.pack("<I4s",len(binary),b"BIN\0")+binary


def subset(group,mask):
    ids=group["INDEX"][mask]
    used,compacted=np.unique(ids.reshape(-1),return_inverse=True)
    return {**{k:v[used] for k,v in group.items() if k!="INDEX"},
            "INDEX":compacted.astype(ids.dtype).reshape(-1,3)}


def merge(dst,src):
    require(set(dst)==set(src),"Vertex attribute list changed")
    n=len(dst["POSITION"])
    require(n+len(src["POSITION"])<np.iinfo(dst["INDEX"].dtype).max,"Index overflow")
    return {k:np.concatenate((dst[k],src[k].astype(dst[k].dtype)+(n if k=="INDEX" else 0)))
            for k in dst}


def plated(points,faces,color=None):
    """Flat-shade the castings. Weld coplanar caps and retain sharp cut edges."""
    i=[(face[0],face[j],face[j+1]) for face in faces for j in range(1,len(face)-1)]
    p=np.asarray(points,dtype='<f4')[np.asarray(i)]
    normal=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    a=np.linalg.norm(normal,axis=1)
    require(np.isfinite(a).all() and a.min()>1.e-10,"Collapsed face")
    normal/=a[:,None]
    normal=np.round(normal,6)
    q=np.column_stack((p.reshape(-1,3),np.repeat(normal,3,axis=0)))
    q,idx=np.unique(q,axis=0,return_inverse=True)
    ix=np.asarray([[2,1],[0,2],[0,1]])[np.abs(q[:,3:]).argmax(1)]
    uv=np.take_along_axis(q[:,:3],ix,axis=1).copy()
    uv[:,1]*=-1
    out={"POSITION":q[:,:3],"NORMAL":q[:,3:],"TEXCOORD_0":uv,
         "INDEX":idx.astype("<u2").reshape(-1,3)}
    if color is not None:
        out["COLOR_0"]=np.tile(np.asarray(color,"<u2"),(len(q),1))
    # Signed volume detects a mirrored handedness error.
    volume=np.sum(np.einsum("ij,ij->i",np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),p[:,0]))
    require(volume>0,"Inverted casting")
    return out


def g_points(points):
    return [(x,z,-y) for x,y,z in points]


def board(name,emit):
    # outpost_kit -> Blender -> glTF is (-R,U,F). The reader's right, up
    # and depth form an outward basis in glTF even on the back of the blade.
    def fitting(title,at,right,up,pitch,slot,depth=.008,sink=.003):
        if isinstance(title,str):
            pts,faces=outline(title,(len(title)*6-1)*pitch,7*pitch)
        else:
            pts,faces=title
        cast,shell=relief(pts,faces,-sink,depth)
        xaxis=np.array(right)
        zaxis=np.array(up)/np.linalg.norm(up)
        walk=np.column_stack((xaxis,zaxis,np.cross(zaxis,xaxis)))
        fru=np.asarray(cast)@walk.T+np.asarray(at)+zaxis*(pitch*3.5)
        q=fru[:,[1,2,0]]*[-1.,1.,1.]
        emit(slot,plated(q,shell,(0,0,0,65535)))

    def strip(f,y,z,length,height):
        l=length*.5
        t=height*.5
        shape=([(-l,-t),(l,-t),(l,t),(-l,t)],[(0,1,2),(0,2,3)])
        fitting(shape,(f,y,z),F,U,0,"k_sign")

    F,U=(1.,0.,0.),(0.,0.,1.)
    if name=="sign_pylon":
        for title,z,pitch,ink in (("PORT",2.595,.034,"k_sign"),("LOCAL",2.264,.023,"k_panel"),
                                   ("TRADE",1.956,.023,"k_panel")):
            fitting(title,(0,.112,z),F,U,pitch,ink)
        shape=([(-.042,0),(0,-.06),(.042,0),(0,.06)],[(0,1,2),(0,2,3)])
        for f in (-.166,0,.166):
            fitting(shape,(f,.112,1.654),F,U,0,"k_sign")
    elif name=="sign_blade":
        for side in (-1,1):
            for title,z,pitch,ink in (("OPEN",2.945,.034,"k_sign"),("LOCAL",2.696,.019,"k_panel")):
                fitting(title,(side*.062,1,z),(0,-side,0),U,pitch,ink)
    elif name=="plaza_wall_front":
        fitting("ARCADE",(0,.345,3.063),F,U,.046,"k_sign",.009,.004)
        for x in (-1.148,1.148):
            strip(x,.345,3.225,.526,.024)
    elif name=="hab_wall_front":
        fitting("OPEN",(0,.62,2.961),F,(0,-.1,.54),.055,"k_sign",.008,.004)
        for x in (-.992,.992):
            strip(x,.585,3.15,.51,.026)
    else:
        raise ValueError(name)


def reshape(name,groups):
    """Only primitives with named sign materials are eligible for replacement."""
    def emit(slot,data):
        groups[slot]=merge(groups[slot],data)

    def remove(slot,count,filter=None):
        old=groups[slot]
        pts=old["POSITION"][old["INDEX"]]
        mask=filter(pts) if filter else np.ones(len(pts),dtype=bool)
        require(mask.sum()==count,(name,slot,mask.sum(),count))
        groups[slot]=subset(old,~mask)
        return subset(old,mask)

    if name.startswith("mk"):
        if "vertical" in name:
            require(len(groups.pop("mk_ui_screen")["INDEX"])==4,name)
        if name=="mkf_neon_blade_sign_unit":
            # The archived mesh predates the current source's deletion of two
            # opaque glass covers. Their X=±113 mm obscures the inlays at 106 mm.
            covers=groups.pop("mk_glass")
            require(len(covers["INDEX"])==24 and
                    np.allclose(np.unique(np.abs(covers["POSITION"][:,0])),
                                [.10724,.11324],atol=1.e-6),"Unexpected glass")
        n=2 if "noodle" in name else 8
        require(len(groups.pop("mk_signage_plate")["INDEX"])==n,name)
        for slot,points,faces in alley_signs(name):
            emit(slot,plated(g_points(points),faces))
    elif name=="fs_starport_pad_12m":
        slot="kharis_mos_karran__fs_painted_metal"
        # Precisely the 23 painted stroke boxes. All chevrons are retained.
        old=remove(slot,276,lambda q:np.isclose(q[:,:,1].min(1),.004) |
                   np.isclose(q[:,:,1].max(1),.016))
        require(len(groups[slot]["INDEX"])==96,"Lost one or more chevrons")
        points,faces=outline("PAD 01",16.8*.133,4*.133,"transit")
        cast,shell=relief(points,faces,-.001,.011)
        a=math.pi/8
        x,y,h=np.asarray(cast).T
        x,y=x+.48,y+4.69
        require((.98+.40*(y-2.52)-abs(x)).min()>.17,"Paint spans a deck joint")
        require(y.max()<5.42 and y.min()>2.52,"Paint not on the deck")
        u,v=x*math.cos(a)+y*math.sin(a),y*math.cos(a)-x*math.sin(a)
        require(u.min()>1.13 and v.min()>3.43,"Insufficient tie-down or chevron clearance")
        emit(slot,plated(g_points(zip(u,v,h)),shell,np.median(old["COLOR_0"],axis=0)))
    else:
        if name=="sign_pylon":
            remove("k_sign",48,lambda q:q[:,:,1].max(1)<3.)
            remove("k_panel",12)
        elif name=="sign_blade":
            remove("k_sign",104)
            remove("k_panel",24)
        elif name=="hab_wall_front":
            emit("k_dark",remove("k_sign",12))
        elif name=="plaza_wall_front":
            emit("k_trim",remove("k_sign",28,lambda q:q[:,:,1].min(1)>2.98))
        board(name,emit)



def convert(root):
    targets={}
    signatures={}
    docs={}
    for line in HERE.joinpath("archived.sha256").read_text().splitlines():
        digest,filename=line.split()
        rel=Path(filename)
        p=root/"SourceAssets/reference/lettering"/rel.relative_to("SourceAssets")
        require(p.resolve().is_relative_to(root.resolve()),filename)
        name=p.stem
        data=p.read_bytes()
        require(sha(data)==digest,f"Unexpected source for {name}. Already refreshed?")
        doc,arrays=read_glb(data)
        if p.parent.name=="blocks":
            kind="block"
            manifest=rel.parent/"blocks.json"
        elif p.parent.name=="shanty_modular":
            kind="pad"
            manifest=rel.parent/"shanty_components.json"
        else:
            kind="micro"
            manifest=rel.parent/(p.parent.name+"_manifest.json")
        if manifest not in docs:
            src=(root/"SourceAssets/reference/lettering"/Path(manifest).relative_to("SourceAssets")).read_bytes()
            signatures[str(manifest)]=sha(src)
            docs[manifest]=json.loads(src)
        source=docs[manifest]
        if kind=="block":
            metadata=source["blocks"][name]
            slots=metadata["slots"]
            require([m["name"] for m in doc["materials"]]==slots,name)
        elif kind=="pad":
            metadata=source["components"][name]
            slots=metadata["material_slots"]
        else:
            metadata=next(item for item in source["parts"] if item["id"]==name)
            slots=metadata["materials"]
        require(len(arrays)==len(set(slots))==len(slots),name)
        tri_key="tris" if kind=="micro" else "triangles"
        require(sum(len(a["INDEX"]) for a in arrays)==metadata[tri_key],name)
        originals=dict(zip(slots,arrays))
        edits=originals.copy()
        reshape(name,edits)
        new=write_glb(doc,[edits.get(slot) for slot in slots])
        revised,verify=read_glb(new)
        require(len(verify)==len(edits),name)
        for group,other in zip(edits.values(),verify):
            for k in group:
                require(np.array_equal(group[k],other[k]),(name,k))
            require(len(group["INDEX"]) and group["INDEX"].max()<len(group["POSITION"]),name)
            require(np.all(np.isfinite(group["POSITION"])),name)
        given=np.concatenate([a["POSITION"] for a in arrays])
        measured=np.concatenate([a["POSITION"] for a in verify])
        require(np.allclose(measured.min(0),given.min(0),atol=1.e-6) and
                np.allclose(measured.max(0),given.max(0),atol=1.e-6),("Asset bounds changed",name,given.min(0),measured.min(0),given.max(0),measured.max(0)))
        verts=sum(len(q["POSITION"]) for q in verify)
        tris=sum(len(q["INDEX"]) for q in verify)
        print(name,metadata[tri_key],"->",tris,"tris,",len(slots),"->",len(edits),"slots")
        metadata[tri_key]=tris
        if kind=="micro":
            metadata["materials"]=list(edits)
            metadata["verts"]=verts
            if "mkf_neon" in name:
                metadata["description"]="Double-sided cantilevered street blade sign with copper lettering and neon tubes"
            entries=source["parts"]
            source["total_unique_tris"]=sum(e["tris"] for e in entries)
            source["avg_tris_per_part"]=round(source["total_unique_tris"]/len(entries),1)
        elif kind=="pad":
            metadata["vertices"]=verts
            check=source["validation"]
            entries=source["components"].values()
            check["total_triangles"]=sum(e["triangles"] for e in entries)
            check["avg_triangles"]=round(check["total_triangles"]/len(entries),1)
        targets[rel]=new
        signatures[str(rel)]=digest
    for rel,doc in docs.items():
        targets[rel]=(json.dumps(doc,indent=2,ensure_ascii=False)+"\n").encode()
    require(len(targets)==12,"Incomplete overlay")
    return targets,signatures


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=Path.cwd())
    ap.add_argument("--out",type=Path)
    args=ap.parse_args()
    root=args.root.resolve()
    payload,prior=convert(root)
    if args.out:
        out=args.out.resolve()
        require(all(not out.is_relative_to(root/name) for name in ("SourceAssets","Content","Source","Tools")),"Choose a new isolated staging area")
        require(not out.exists(),"Output directory already exists")
        out.mkdir(parents=True)
        for rel,data in payload.items():
            (out/rel.parent).mkdir(exist_ok=True,parents=True)
            (out/rel).write_bytes(data)
        report={"original":prior,"overlay":{str(f):sha(data) for f,data in payload.items()}}
        (out/"manifest.sha256.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"Verified {len(payload)} files, {sum(map(len,payload.values())):,} bytes.",
          f"Overlay at {args.out}" if args.out else "No output requested.")


if __name__=="__main__":
    main()
