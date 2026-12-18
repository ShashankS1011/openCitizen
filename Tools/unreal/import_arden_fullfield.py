"""Load full-resolution square Arden patch GLBs with their native Nanite material slots."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"assets"))
import arden_fullfield as contract
sys.path.insert(0,str(contract.ROOT/"Tools/unreal"))
import import_arden_grass_patches as native


def check_geometry(record,filename):
    with filename.open("rb") as handle:
        digest=hashlib.sha256()
        for block in iter(lambda:handle.read(1<<20),b""):digest.update(block)
        handle.seek(0)
        magic,version,size,n,tag=struct.unpack("<4sIII4s",handle.read(20))
        if ((magic,version,tag)!=(b"glTF",2,b"JSON") or not 0<n<65536 or
                size!=record["bytes"] or size!=filename.stat().st_size or digest.hexdigest()!=record["sha256"]):
            raise ValueError(f"Truncated or mismatched GLB at {filename}")
        gltf=json.loads(handle.read(n))
        length,chunk=struct.unpack("<I4s",handle.read(8))
    if (chunk!=b"BIN\0" or length!=size-n-28 or len(gltf["materials"])!=1
            or gltf["materials"][0]["alphaMode"]!="OPAQUE"):
        raise ValueError("Expected an opaque source GLB")
    node,=gltf["nodes"]; mesh,=gltf["meshes"]; prim,=mesh["primitives"]
    accessors=gltf["accessors"]
    attrs=prim["attributes"]
    face=accessors[prim["indices"]]
    if (node!={"name":record["file"][:-4],"mesh":0} or prim["material"]!=0
            or face["count"]!=record["triangles"]*3 or face["componentType"]!=5125
            or set(attrs.keys())!={"POSITION","NORMAL","TEXCOORD_0","COLOR_0"}
            or any(accessors[k]["count"]!=record["vertices"] for k in attrs.values())
            or not accessors[attrs["COLOR_0"]]["normalized"] or accessors[attrs["COLOR_0"]]["componentType"]!=5123):
        raise ValueError(f"Changed GLB primitive or attributes at {filename}")
    position=accessors[attrs["POSITION"]]
    extents=[b-a for a,b in zip(position["min"],position["max"])]
    if (len(extents)!=3 or len(record["size_m"])!=3 or not all(.1<x<8. for x in extents)
            or any(not math.isclose(a,b,abs_tol=1.e-5) for a,b in zip(extents,record["size_m"]))
            or position["min"][1]!=record["bottom_m"] or not -.2<record["bottom_m"]<0.):
        raise ValueError(f"Changed bounds or root alignment at {filename}")


def records(root,levels=None):
    manifest=json.loads((root/"manifest.json").read_text(encoding="utf8"))
    if manifest["version"]!=contract.VERSION or manifest["plan"]!=contract.plan():
        raise ValueError("Not a matching fullfield25 square patch manifest")
    rows=manifest["patches"]
    included=manifest["levels"]
    wanted=sorted(set(levels or range(1,9)))
    if not set(wanted)<=set(included):
        raise ValueError(f"Requested levels {wanted} absent from this bake {included}")
    expected={(key,d) for key in contract.SCANS for d in included}
    if len(rows)!=len(expected) or {(r["key"],r["level"]) for r in rows}!=expected:
        raise ValueError("Duplicate or missing Arden fullfield patch")
    catalog=json.loads((contract.ROOT/"Content/Data/Planets/megascans_catalog.json").read_text(encoding="utf8"))
    names={g["asset_path"].split(".")[0] for biome,data in catalog["biomes"].items()
           if biome.startswith("arden_") for g in data["grass"]}
    for r in rows:
        key,d=r["key"],r["level"]
        scan,source,target,file=contract.routes(key,d)
        info,=r["sources"]
        _,_,_,v,t,digest=contract.SCANS[key]
        size=contract.COUNTS[d-1]
        if (r["layers"]!=list(contract.counts(d)) or r["roots"]!=size
                or source not in names or (r["source"],r["target"],r["file"])!=(source,target,file)
                or (r["vertices"],r["triangles"])!=(v*size,t*size)
                or (info["file"],info["sha256"],info["count"],info["vertices"],info["triangles"])!=(scan.name,digest,size,v,t)
                or not same_placements(r["placements"],contract.placements(key,d,info["height_m"]))):
            raise ValueError(f"Wrong species, level, placement or triangle count for {target}")
        if d in wanted:check_geometry(r,root/file)
    return [r for r in rows if r["level"] in wanted]


def same_placements(actual,expected):
    # CPU Python and the editor may differ by a ULP in their float operations.
    if len(actual)!=len(expected):return False
    for a,e in zip(actual,expected):
        if a["layer"]!=e["layer"] or len(a["anchor_m"])!=3:return False
        aa=a["anchor_m"]+[a["yaw_rad"],a["lateral"],a["upright"]]
        bb=e["anchor_m"]+[e["yaw_rad"],e["lateral"],e["upright"]]
        if not all(math.isclose(x,y,abs_tol=1.e-8) for x,y in zip(aa,bb)):return False
    return True


def preflight(ue,rows):
    materials={}
    assets=ue.EditorAssetLibrary
    for r in rows:
        if r["key"] not in materials:
            material=native.source_material(ue,r)
            materials[r["key"]]=material
            source=assets.load_asset(r["source"])
            bounds=source.get_bounding_box()
            h=(bounds.max.z-bounds.min.z)*.01
            expected=r["sources"][0]["height_m"]
            # Do not re-normalize if the native source is a different mesh.
            if not math.isclose(h,expected,rel_tol=.035,abs_tol=.015):
                raise RuntimeError(f"Source height mismatch {r['source']} installed {h} m, source {expected} m")
            ue.log(f"[FullField] {r['source']} height {h:.4f}m slot {material.get_path_name()}")
        mat=materials[r["key"]]
        if assets.does_asset_exist(r["target"]):
            old=assets.load_asset(r["target"])
            stamp=f"1:{r['sha256']}:{mat.get_path_name()}"
            if assets.get_metadata_tag(old,native.STAMP)!=stamp:
                raise RuntimeError("Refusing to replace an unverified package at "+r["target"])
            native.verify(ue,old,mat,r)
    return materials


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output",type=Path,default=contract.OUTPUT)
    cli.add_argument("--levels",nargs="+",type=int,choices=range(1,9))
    cli.add_argument("--dry-run",action="store_true")
    args,_=cli.parse_known_args()
    rows=records(args.output,args.levels)
    info=f"{len(rows)} square patches, {sum(r['roots'] for r in rows)} independent roots, {sum(r['triangles'] for r in rows)} triangles"
    if args.dry_run:
        print(info);return
    import unreal as ue
    mats=preflight(ue,rows)
    ue.log("[FullField] verified manifest, file hashes and original materials. "+info)
    assets=ue.EditorAssetLibrary
    assets.make_directory(contract.TARGET)
    reports=[]
    for r in rows:
        mat=mats[r["key"]]
        report=native.import_patch(ue,args.output,r,mat)
        loaded=assets.load_asset(r["target"])
        native.verify(ue,loaded,mat,r)
        report.update(roots=r["roots"],level=r["level"],layers=r["layers"],sha256=r["sha256"])
        reports.append(report)
        ue.log(f"[FullField] installed {r['target']} {r['roots']} roots {r['triangles']} triangles")
        del loaded
        if hasattr(ue.SystemLibrary,"collect_garbage") and len(reports)%3==0:
            ue.SystemLibrary.collect_garbage()
    out=contract.ROOT/"Saved/arden_fullfield.json"
    out.write_text(json.dumps(dict(plan=contract.plan(),meshes=reports),indent=2)+"\n",encoding="utf8")
    ue.log(f"[FullField] verified {info}. Report {out}")


if __name__=="__main__":main()

