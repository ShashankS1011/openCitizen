"""Validate the two installed addresses and import only their eight fixed visuals.

Before overlaying the SourceAssets tree, use --overlay <staged> --snapshot <new-dir>
with plain Python against a stopped project. Snapshot files are root-relative.
Run the same script from the editor commandlet after deploying SourceAssets.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from shutil import copy2
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import import_meridian_archive as archive
import import_meridian_finishes as finishes
import import_meridian_streets as streets
from import_orbital_decks import MI_ROOT, import_kit

ROOT=HERE.parents[1]
LOC=Path("SourceAssets/generated/loc_kit")
GROUPS=(
    (streets,"meridian_streets","MeridianStreets",("sl01_pavilion","sl01_library","sl01_exchange")),
    (finishes,"meridian_finishes","MeridianFinishes",("mf01_canopy","mf01_bell","mf01_garden","mf01_reading")),
    (archive,"meridian_archive","MeridianArchive",("ma01_cornice",)),
)


class Overlay:
    def __init__(self,source,patch):
        self.source=source
        self.patch=patch

    def __truediv__(self,suffix):
        path=self.patch/suffix
        return path if path.is_file() else self.source/suffix


def validate(root,overlay=None):
    batches=[]
    for module,key,label,ids in GROUPS:
        rel=LOC/key
        source=root/rel
        before={p["id"]:p for p in module.validate(source)}
        if overlay:
            names={s+".glb" for s in ids}|{key+"_manifest.json"}
            if {p.name for p in (overlay/rel).iterdir()}!=names:
                raise ValueError(f"Unexpected stage contents in {rel}")
            current={p["id"]:p for p in module.validate(Overlay(source,overlay/rel))}
            if set(before)!=set(current) or any(current[k]!=before[k] for k in before.keys()-set(ids)):
                raise ValueError(f"An unrelated module has changed in {rel}. Rebuild on current sources.")
        else:
            current=before
        parts=[current[pid] for pid in ids]
        for p in parts:
            if p["glass"] or p["moving"] or p.get("collision_triangles")!=before[p["id"]].get("collision_triangles"):
                raise ValueError(f"Unexpected physical change to {p['id']}")
        batches.append((module,key,label,parts))
    return batches


def backup_files(root,batches):
    for module,key,_,parts in batches:
        yield LOC/key/(key+"_manifest.json")
        directory=Path("Content")/module.FOLDER.removeprefix("/Game/")
        for p in parts:
            yield LOC/key/(p["id"]+".glb")
            for tag in (("", "_c") if p.get("collision_triangles") else ("",)):
                stem=directory/("SM_"+p["id"]+tag)
                if not (root/stem.with_suffix(".uasset")).is_file():
                    raise FileNotFoundError(root/stem.with_suffix(".uasset"))
                for file in sorted((root/directory).glob(stem.name+".*")):
                    if file.is_file():
                        yield file.relative_to(root)


def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for buf in iter(lambda:f.read(1024*1024),b""):
            h.update(buf)
    return h.hexdigest()


def backup(root,batches,dest):
    copies=list(backup_files(root,batches))
    if any(dest.resolve().is_relative_to((root/forbidden).resolve()) for forbidden in ("Content","SourceAssets")):
        raise ValueError("Use a fresh directory outside the live assets")
    dest.mkdir(parents=True,exist_ok=False)
    rows=[]
    for rel in copies:
        src,dst=root/rel,dest/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        sig=digest(src)
        copy2(src,dst)
        if sig!=digest(dst):
            raise IOError(f"Bad copy of {src}")
        rows.append(f"{sig}  {rel.as_posix()}\n")
    (dest/"snapshot.sha256").write_text("".join(rows))
    print("Verified snapshot:",len(copies),"files in",dest)


def install(unreal):
    batches=validate(ROOT)
    assets=unreal.EditorAssetLibrary
    for name in sorted({m for _,_,_,parts in batches for p in parts for m in p["materials"]}):
        path=MI_ROOT+"/"+name
        if not assets.does_asset_exist(path) or not assets.load_asset(path):
            raise RuntimeError(f"Missing material {path}")
    for module,key,label,parts in batches:
        import_kit(unreal,parts,ROOT/LOC/key,module.FOLDER,key.replace("_","-")+"-v1",label)


def main():
    try:
        import unreal
    except ImportError:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--root",type=Path,default=ROOT)
        parser.add_argument("--overlay",type=Path)
        parser.add_argument("--snapshot",type=Path)
        args=parser.parse_args()
        root=args.root.resolve()
        batches=validate(root,args.overlay)
        print("Validated",sum(len(rows) for _,_,_,rows in batches),"fitted visuals")
        if args.snapshot:
            backup(root,batches,args.snapshot)
    else:
        install(unreal)


if __name__=="__main__":
    main()
