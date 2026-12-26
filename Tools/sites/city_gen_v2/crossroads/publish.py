"""Build only the eight fitted visuals at Third Bell and Archive Way.

Use python3 -m Tools.sites.city_gen_v2.crossroads.publish --output <fresh-dir>.
The staged overlay is relative to the project root. The existing sources,
playable plans, package names, original glass and colliders are read-only.
"""
from __future__ import annotations

import argparse
import gc
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from ..conservation import detail, publish as finishes
from ..reading import publish as archive
from ..streets import kit, plan
from ....world.orbital_decks.parts import Part

LOC=Path("SourceAssets/generated/loc_kit")
TIER=(
    (plan,("sl01_pavilion","sl01_library","sl01_exchange")),
    (finishes,("mf01_canopy","mf01_bell","mf01_garden","mf01_reading")),
    (archive,("ma01_cornice",)),
)


def stamp(*paths):
    h=sha256()
    for path in paths:
        with path.open("rb") as stream:
            for block in iter(lambda:stream.read(1024*1024),b""):
                h.update(block)
    return h.hexdigest()


def frames():
    primary,fitted=archive.host_info()
    if plan.TEA!=(-351.6,812.4,23.64,.0):
        raise ValueError("Third Bell datum changed")
    for src,keys in ((primary,("sl01_exchange","sl01_exchange_glass")),
                     (fitted,("mf01_bell","mf01_garden"))):
        for key in keys:
            poses=[r[1:] for r in src["instances"] if src["block_part_ids"][r[0]]==key]
            if poses!=[[0,*plan.TEA]]:
                raise ValueError(f"Expected one installed Third Bell pose for {key}")
    if json.loads(archive.PLACES.read_text())!=json.loads(json.dumps(archive.layer())):
        raise ValueError("Archival hall layout changed")


def generators():
    selected={name for _,group in TIER for name in group}
    available={f"sl01_{name}":make for name,make in kit.COMPONENTS.items()}
    available.update((f"mf01_{name}",make) for name,make,_ in finishes.pieces())
    available.update((f"ma01_{name}",make) for name,make in archive.PIECES)
    return {name:available[name] for name in selected}


def verify_sources(source, tier, names):
    doc=json.loads((source/tier.MANIFEST).read_text(encoding="utf-8"))
    if doc["schema"]!=tier.SCHEMA or doc["folder"]!=tier.FOLDER:
        raise ValueError(f"Wrong kit at {source}")
    entries={r["id"]:r for r in doc["parts"]}
    if len(entries)!=len(doc["parts"]) or not set(names).issubset(entries):
        raise ValueError(f"Missing or duplicate part at {source}")
    for name,row in entries.items():
        files=[source/(name+".glb")]
        if row.get("collision_triangles"):
            files.append(source/(name+"_c.glb"))
        if stamp(*files)!=row["signature"]:
            raise ValueError(f"Existing manifest is stale for {name}")
    return doc,entries


def generate(pid, make, m, source, target, entries):
    original=entries[pid]
    if original["moving"] or original["glass"]:
        raise ValueError(f"Expected fixed opaque visual at {pid}")
    make(m)
    # The original host code emits all companion geometry. Byte-compare
    # each companion before retaining the replacement visual by itself.
    with TemporaryDirectory(dir=target) as tmp:
        temp=Path(tmp)
        rows=m.export(pid,temp)
        expected={pid}
        if pid+"_glass" in entries:
            expected.add(pid+"_glass")
        if {r["id"] for r in rows}!=expected or rows[0]["id"]!=pid:
            raise ValueError(f"Glazing changed at {pid}")
        row=rows[0]
        if row["glass"] or row.get("collision_triangles")!=original.get("collision_triangles"):
            raise ValueError(f"Changed surface type or collision at {pid}")
        signature=[temp/(pid+".glb")]
        if original.get("collision_triangles"):
            signature.append(source/(pid+"_c.glb"))
        for file in temp.iterdir():
            if file.name!=pid+".glb" and stamp(file)!=stamp(source/file.name):
                raise ValueError(f"Unexpected change to {file.name}")
        row.update(moving=False,signature=stamp(*signature))
        signature[0].replace(target/signature[0].name)
        original.update(row)
    return row


def stage(output, source=plan.ROOT):
    output=Path(output).resolve()
    source=Path(source).resolve()
    if output.is_relative_to(source/"SourceAssets") or output.is_relative_to(source/"Content"):
        raise ValueError("Choose a scratch directory outside the deployed content")
    frames()
    makers=generators()
    output.mkdir(parents=True,exist_ok=False)
    before,after={},{}
    for tier,names in TIER:
        rel=LOC/tier.KIT.name
        old,new=source/rel,output/rel
        new.mkdir(parents=True)
        doc,entries=verify_sources(old,tier,names)
        for pid in names:
            m=Part() if tier is plan else detail.piece()
            m.mesh.signage="quiet"
            info=generate(pid,makers[pid],m,old,new,entries)
            print(f'{pid}  {info["triangles"]} triangles  {len(info["materials"])} slots',flush=True)
            del m
            gc.collect()
        total=sum(row["triangles"] for row in doc["parts"])
        if (tier is finishes and total>=650_000) or (tier is archive and total>165_000):
            raise ValueError(f"Review {rel} geometry budget ({total})")
        print(f'{tier.KIT.name}  {total} triangles across {len(doc["parts"])} visuals')
        (new/tier.MANIFEST).write_text(json.dumps(doc,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        for file in sorted(new.iterdir()):
            key=(rel/file.name).as_posix()
            before[key]=stamp(old/file.name)
            after[key]=stamp(file)
    for key,files in (("source",before),("replacement",after)):
        (output/(key+".sha256")).write_text(
            "".join(f"{digest}  {path}\n" for path,digest in files.items()),encoding="utf-8")
    print("Overlay complete. Only SourceAssets is deployment content.")
    return after


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output",type=Path,required=True)
    stage(cli.parse_args().output)


if __name__=="__main__":
    main()

