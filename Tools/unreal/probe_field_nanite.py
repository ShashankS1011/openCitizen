#!/usr/bin/env python3
"""Read CPU Nanite products via FieldNaniteAudit (UE 5.8), no package or streaming changes.

Editor default: write Saved/FullField_Nanite27.json and a gzip copy of the wire data.
Standalone Python: use --from-wire FullField_Nanite27.wire.gz --output report.json.
"""
from __future__ import annotations

import argparse
import base64
import gzip
import json
import math
from pathlib import Path
import struct

SPECIES = ("WildGrassVlkhcbxia", "RoughMeadowGrassSkfjj", "WildGrassVczndjqja")
ROOT = 0x8               # all pages for this group are resident
ROOT_LEAF = 0x1          # no finer children resident in the root-only case
FULL_LEAF = 0x4          # no finer children even after all streaming
HAS_STREAMING = 1 << 30
MAX_ERROR = 65504.0     # UE stores min/parent in float16; 1e10 root sentinel
MAGIC = 0x464E


def require(test, msg):
    if not test:
        raise ValueError(msg)


def half(word):
    value, = struct.unpack("<e", struct.pack("<H", word & 0xffff))
    require(not math.isnan(value), "NaN in Nanite error")
    return max(-MAX_ERROR,min(MAX_ERROR,value))


def unpack_page(data, size):
    """The fixups precede the raw disk page. Never decode the compressed geometry streams."""
    # 5.8 FFixupChunk::FHeader and packed fixup arrays. The part gives the target
    # page and the first cluster. Its hierarchy location supplies length and parent error.
    magic, ng, np, nc, nr, _, nf, nh, ni = struct.unpack_from("<6H3I",data)
    require(magic == MAGIC and 0 < nc <= 256,"Unexpected UE fixup header")
    part_start = 24 + ng*16
    loc_start = part_start + np*12 + nf*10
    begin = loc_start + nh*4 + nr*2 + ni
    require(begin+size == len(data) and size>=20,"Root page/fixup size mismatch")
    parts = []
    for k in range(np):
        target, first, _, loc_idx, n = struct.unpack_from("<HBBII",data,part_start+12*k)
        require(loc_idx+n<=nh,"Invalid fixup location list")
        for j in range(loc_idx,loc_idx+n):
            lane, = struct.unpack_from("<I",data,loc_start+4*j)
            parts.append((lane,target,first))
    # NaniteEncode.cpp 5 words per FPageDiskHeader and 10 per FClusterDiskHeader.
    num, float4s = struct.unpack_from("<II",data,begin)
    require(num == nc and float4s>=1+8*num,"Invalid raw cluster count")
    gpu = begin + 20 + 40*num
    require(gpu + 16*float4s <= len(data),"Raw page overruns its payload")
    count, = struct.unpack_from("<H",data,gpu)
    require(count == num,"GPU and CPU page headers differ")
    # FPackedCluster is 8 interleaved float4 streams. Read only static words.
    def uint(i,w):
        return struct.unpack_from("<I",data,gpu+16+16*((w//4)*num+i)+4*(w%4))[0]
    def radius(i):
        return struct.unpack_from("<f",data,gpu+16+16*(2*num+i)+12)[0]
    packed = []
    for i in range(num):
        row = dict(verts=uint(i,0)&0x3fff, tris=uint(i,1)&255, group=uint(i,3)>>16,
                   err=half(uint(i,15)), edge=half(uint(i,15)>>16), radius=radius(i),
                   flags=uint(i,19)&15, bricks=uint(i,25)>>22)
        require(0<=row["tris"]<=128 and 0<=row["bricks"]<=128 and
                (row["tris"]>0) != (row["bricks"]>0) and row["verts"]>0 and
                0<=row["err"] and math.isfinite(row["radius"]) and row["radius"]>=0,
                f"Unexpected unskinned scan cluster layout {row}")
        packed.append(row)
    return packed, parts


def decode(wire):
    lines=wire.splitlines()
    require(lines and lines[0].startswith("N 1 "), "Missing UE build product: "+wire[:180])
    editor, tris, vertices, clusters, pages, nroots, mask = map(int,lines[0].split()[2:])
    output=dict(input_tris=tris,input_vertices=vertices,all_clusters=clusters,pages=pages,
                root_pages=nroots,voxel_mask=mask,editor=bool(editor))
    if not editor:
        return output
    hierarchy={}
    roots={}
    fixups=[]
    resident_bytes=0
    for record in lines[1:]:
        fields=record.split()
        if fields[0]=="H":
            lane,key,count,packed=map(int,fields[1:])
            require(lane not in hierarchy and 1<=count<=511,"Unexpected group part")
            # UE 5.8 NaniteEncodeFixup.cpp:194 uses the sign of the upper
            # half as the initial leaf-state bit (including -0.0). The
            # geometric minimum is the magnitude written by
            # NaniteEncodeHierarchy.cpp:595. Preserve the entire lower half.
            hierarchy[lane]=(key,count,half((packed>>16)&0x7fff),half(packed))
        elif fields[0]=="R":
            page,size=map(int,fields[1:3])
            require(0<=page<nroots and page not in roots,"Repeated root page")
            raw=base64.b64decode(fields[3],validate=True)
            resident_bytes+=len(raw)
            roots[page],links=unpack_page(raw,size)
            fixups.extend(links)
        else:
            raise ValueError("Unknown audit row")
    require(len(roots)==nroots and hierarchy,"Missing root pages or hierarchy")
    linked={}
    for lane,target,first in fixups:
        require(lane in hierarchy and target in roots,"Missing root hierarchy reference")
        key,count,lo,hi=hierarchy[lane]
        require(0<=lo<=hi and first+count<=len(roots[target]),"Invalid part length/error")
        if key & HAS_STREAMING:
            continue
        for i in range(first,first+count):
            cluster=dict(roots[target][i],parent=hi,minimum=lo)
            require(cluster["flags"]&ROOT and lo<=cluster["err"]+.001 and cluster["err"]<=hi+.001,
                    "Mismatch in root flags or error")
            slot=(target,i)
            require(slot not in linked,"Assembly references are outside the single-mesh audit")
            linked[slot]=cluster
    nresident=sum(1 for page in roots.values() for c in page if c["flags"]&ROOT)
    require(len(linked)==nresident and sum(c for k,c,lo,hi in hierarchy.values() if not k & HAS_STREAMING)==nresident,
            "Hierarchy and root pages disagree")
    require(sum(c for k,c,lo,hi in hierarchy.values())==clusters,
            "Unexpected instanced, trimmed or incomplete cluster hierarchy")
    top=[c for c in linked.values() if c["parent"]>=MAX_ERROR]
    require(top,"No root group")
    output.update(resident_bytes=resident_bytes,
                  resident_clusters=list(linked.values()),
                  top={k:sum(c[k] for c in top) for k in ("tris","verts","bricks")},
                  top_clusters=len(top),top_err=max(c["err"] for c in top),
                  streamed=[[count,lo,hi] for key,count,lo,hi in hierarchy.values() if key & HAS_STREAMING])
    return output


def paths(folder, max_level):
    for key in SPECIES:
        for d in range(1,max_level+1):
            yield f"/Game/Planet/GrassPatches/{folder}/SM_Field_MS_{key}_D{d}"


def measure(ue, folder, max_level):
    to_wire={}
    for package in paths(folder,max_level):
        asset=ue.EditorAssetLibrary.load_asset(package)
        require(isinstance(asset,ue.StaticMesh),"Missing "+package)
        wire=ue.FieldNaniteAudit.measure(asset)
        to_wire[package]=wire
        ue.log("[FieldNanite] "+asset.get_name()+" "+wire.splitlines()[0])
    return to_wire


def main():
    cli=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    cli.add_argument("--folder",choices=("FullField","Voxel27"),default="FullField")
    cli.add_argument("--max-level",type=int,choices=range(1,9),default=8)
    cli.add_argument("--output",type=Path)
    cli.add_argument("--from-wire",type=Path,help="Parse an editor wire gzip without Unreal")
    args, _=cli.parse_known_args()
    if args.from_wire:
        with gzip.open(args.from_wire,"rt") as f:
            wire=json.load(f)
        out=args.output or args.from_wire.with_suffix("").with_suffix(".json")
        log=print
    else:
        import unreal as ue
        out=args.output or Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()))/(args.folder+"_Nanite27.json")
        log=ue.log
        require(out.suffix==".json","Use a JSON output path")
        wire=measure(ue,args.folder,args.max_level)
        with gzip.open(out.with_suffix(".wire.gz"),"wt",compresslevel=3) as f:
            json.dump(wire,f)
    report={}
    for package,raw in wire.items():
        item=decode(raw)
        report[package]=item
        tag=package.rsplit("/",1)[-1]
        require(item["editor"],"The editor build is required to read CPU root pages")
        log(f"[FieldNanite] {tag} root {item['top_clusters']} clusters {item['top']['tris']} triangles "
            f"{item['top']['bricks']} bricks {item['top']['verts']} verts, "
            f"err {item['top_err']:.3f} cm. Root cut candidates {len(item['resident_clusters'])}, "
            f"all {item['all_clusters']}")
    require(out.suffix==".json","Use a JSON output path")
    out.write_text(json.dumps(report,allow_nan=False,separators=(",",":"))+"\n")
    log(f"[FieldNanite] SUCCESS {len(report)} meshes -> {out}")


if __name__=="__main__":
    main()

