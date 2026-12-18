"""Generate only the two stamped decals and, optionally, trim band 8.

Run from the patched project root with --check to compare to the archived
original sources. --out writes a new root-relative overlay and an audit record.
Python 3.10+, NumPy, Pillow. No engine, DCC, network or material edits.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

SIZE=2048
DECALS=Path("SourceAssets/pbr_library/decals")
TRIM=Path("SourceAssets/generated/location_textures")
# Each original is checked independently so a stale projection can never
# overwrite a later artist revision or mix different map generations.
ORIGINALS={
    "decal_stencils":"7c89afa03df063791c4d430aabab5afab92099d18427b1501c13910a4a827b7c",
    "scifi_pad_markings":"dcb66e6f1a5cbb43da6aefc3e181dd83494778bc4f7b965ad7b8695a1c5531f2",
    "loc_trim_arch_col":"1da8e209c0a845b7be3582e92a7ef5bb7ce0e938d66282562092acd5f125ba58",
    "loc_trim_arch_nor":"a5c7af75c856292c08fd6bb2c1d7fd592028b0f1d82985ab2814035299802e13",
    "loc_trim_arch_orm":"eaf975cfcb53e523b9459c89680780dc789276a6cdf2119a2d0050a9a8e3c9a9",
}
ASSETS={
    "decal_stencils":"/Game/Materials/PBR/Decals/T_Decal_DecalStencils",
    "scifi_pad_markings":"/Game/Materials/PBR/Decals/T_Decal_ScifiPadMarkings",
    "loc_trim_arch_col":"/Game/Locations/Shared/Textures/T_LocTrimArch_Col",
    "loc_trim_arch_nor":"/Game/Locations/Shared/Textures/T_LocTrimArch_Nor",
    "loc_trim_arch_orm":"/Game/Locations/Shared/Textures/T_LocTrimArch_ORM",
}


def require(condition,message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def image_data(data):
    with Image.open(io.BytesIO(data)) as image:
        require(image.size==(SIZE,SIZE),"Expected a 2K decal")
        require(image.mode in ("RGB","RGBA"),"Unexpected pixel format")
        return np.asarray(image)


def original(root,relative):
    old=root/"SourceAssets/reference/lettering"/relative.relative_to("SourceAssets")
    data=(old if old.is_file() else root/relative).read_bytes()
    require(sha(data)==ORIGINALS[relative.stem],f"Expected original {relative}")
    return image_data(data)


class MemoryPng(io.BytesIO):
    """File-like target accepting the two procedural decal generators."""
    @property
    def parent(self):
        return self

    def mkdir(self,**_kw):
        pass


def decal_windows(name):
    """Bounds of the previous ink, including legacy stroke caps."""
    if name=="scifi_pad_markings":
        for x,y,width,height in ((.247,.23,384,266),(.753,.77,384,266),
                                 (.50,.706,410,88),(.50,.294,426,76),
                                 (.752,.238,430,78),(.248,.762,430,78)):
            yield round(x*SIZE-width/2),round(y*SIZE-height/2),width,height
    elif name=="decal_stencils":
        for j in range(3):
            for i in range(2):
                yield i*1024+68,j*682+220,888,270
    else:
        raise ValueError(name)


def write_entry(kind,before,after,windows,results):
    require(before.shape==after.shape,kind+" size or channels changed")
    delta=np.any(before!=after,axis=-1)
    mask=np.zeros((SIZE,SIZE),dtype=bool)
    for x,y,width,height in windows:
        window=np.s_[y:y+height,x:x+width]
        count=delta[window].sum()
        require(count>=640,kind+f" missing changed ink in {(x,y,width,height)}")
        mask[window]=True

    # A few least-significant-bit differences can occur in generated roughness
    # or noise across math libraries. Keep the actual old pixels everywhere else.
    outside=delta&~mask
    skipped=int(outside.sum())
    require(skipped<8000 and
            (not skipped or np.max(np.abs(before[outside].astype(int)-after[outside]))<=2),
            kind+f" changed {skipped} unrelated pixels, inspect source versions")
    ink=delta&mask
    count=int(ink.sum())
    require(count<.8*int(mask.sum()),kind+" whole background changed")
    out=before.copy()
    out[ink]=after[ink]
    target=io.BytesIO()
    Image.fromarray(out).save(target,format="PNG")
    data=target.getvalue()
    require(np.array_equal(image_data(data),out),kind+" output mismatch")
    print(f"[ink] {kind}: {count} pixels changed, {skipped} off-panel rounding differences excluded")
    results[kind]=(data,dict(asset=ASSETS[kind],before=ORIGINALS[kind],after=sha(data),
                             pixels=count,ignored_off_panel=skipped))


def build(root,trim):
    sys.path.insert(0,str(root))
    from Tools.assets import fetch_pbr_library as decals
    from Tools.site_letters.paint import coverage  # verifies new library present
    require(callable(coverage),"Missing lettering generator")
    results={}
    for name,draw in (("scifi_pad_markings",decals.generate_scifi_pad_markings),
                      ("decal_stencils",decals.generate_stencils)):
        before=original(root,DECALS/(name+".png"))
        stream=MemoryPng()
        regions=draw(stream,size=SIZE)
        if regions:
            manifest=root/"SourceAssets/pbr_library/manifest.json"
            if manifest.is_file():
                old=json.loads(manifest.read_text())["decals"][name]["regions"]
                require(regions==old,"Stencil UV regions changed")
        write_entry(name,before,image_data(stream.getvalue()),decal_windows(name),results)
    if trim:
        from Tools.assets import generate_location_textures as textures
        channels=textures.gen_trim_arch(SIZE)[:3]
        top=round(.8*SIZE)
        windows=[(0,top,SIZE,round(.9*SIZE)-top)]
        for array,kind in zip(channels,("col","nor","orm")):
            name="loc_trim_arch_"+kind
            before=original(root,TRIM/(name+".png"))
            write_entry(name,before,array,windows,results)
    return results


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--trim",action="store_true",help="Include optional trim band, for the old location materials.")
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check",action="store_true")
    mode.add_argument("--out",type=Path)
    args=p.parse_args()
    root=args.root.resolve()
    if not args.check:
        out=args.out.resolve()
        require(not out.exists(),"Choose a new directory")
        require(all(not out.is_relative_to(root/x) for x in ("SourceAssets","Tools","Source","Content")),
                "Use a separate staging directory")
    results=build(root,args.trim)
    if args.check:
        return
    out.mkdir(parents=True)
    report={}
    for name,(pixels,result) in results.items():
        relative=(TRIM if name.startswith("loc_trim") else DECALS)/(name+".png")
        dest=out/relative
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(pixels)
        require(sha(dest.read_bytes())==result["after"],f"Failed write to {dest}")
        report[relative.as_posix()]=result
    (out/"ink.json").write_text(json.dumps(report,indent=2)+"\n")
    (out/"ink.files").write_text("\n".join(sorted(report))+"\n")
    print(f"[done] {len(report)} textures under {out}")


if __name__=="__main__":
    main()
