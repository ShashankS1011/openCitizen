"""Generate the signage artwork beneath a new staging root, without altering input.

Launch from the project directory or pass --root. Requires Python 3.10+,
numpy, scipy and Pillow. No DCC, Unreal, service or project scripts with side
effects are launched. The import list is available only after all checks pass.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import struct
import sys
from time import monotonic

sys.dont_write_bytecode = True
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
HERE=Path(__file__).resolve().parent
ORIGINAL=Path("SourceAssets/reference/lettering")


def source(root,relative):
    relative=Path(relative)
    if relative.parts[0]=="SourceAssets":
        ref=root/ORIGINAL/relative.relative_to("SourceAssets")
        if ref.is_file():
            return ref
    return root/relative

CITY="Tools.sites.city_gen_v2."
LOC=Path("SourceAssets/generated/loc_kit")
GROUND="meridian_next_chunks_kit"
PIER="tern_house"
KITS={
    GROUND:"build_meridian_next_chunks",
    PIER:"guesthouse.kit",
    "meridian_streets":"streets.kit",
    "meridian_arcades":"arcades.kit",
    "concord":"concord.kit",
    "winter_garden":"winter_garden.kit",
    "saffron_market":"saffron.kit",
    "meridian_finishes":"conservation.publish",
    "capital_quay":"capital.kit",
    "rain_house":"rain_house.kit",
    "wall_walk":"wall_walk.kit",
    "kharis_craft":"kharis_craft.build",
    "public_places":"public_places.kit",
    "starling_post":"Tools.world.starling_post.kit",
}
PAVING={"meridian_next_chunk_%02d"%i for i in range(33)} | {
    "th01_pier","wg01_crossing","mf01_archive","mf01_civic","mf01_courts","mf01_market"}
REMOVED={"meridian_next_chunk_14":20,"meridian_next_chunk_17":50,
         "meridian_next_chunk_18":30,"th01_pier":50}


def require(test,message):
    if not test:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def stamp(path):
    return sha(path.read_bytes())


def selected_kits(only,plated):
    if only is None:
        return list(KITS)
    keys=set(only.split(","))
    require(not (keys-set(KITS)),f"Unknown kit(s): {keys-set(KITS)}")
    if keys & {GROUND,PIER}:
        keys.update((GROUND,PIER))
    if plated:
        keys.update((GROUND,PIER,"meridian_finishes","winter_garden"))
    return [name for name in KITS if name in keys]


def inspect_glb(data,total,materials):
    magic,v,size,n,t=struct.unpack_from("<4sIII4s",data,0)
    require((magic,v,size,t)==(b"glTF",2,len(data),b"JSON"),"Malformed GLB")
    g=json.loads(data[20:20+n])
    require(len(g["meshes"])==1,"Expected one mesh")
    prim=g["meshes"][0]["primitives"]
    count=sum(g["accessors"][e["indices"]]["count"] for e in prim)
    require(count==3*total and count>0,"Index/triangle count mismatch")
    if materials:
        actual=[g["materials"][p["material"]]["name"] for p in prim]
        require(materials==actual,"Inconsistent material ordering")


# The original lettering snapshot remains unchanged. The three street
# hosts and four finish layers can also use their verified fitted revisions.
FITTED={
    "mf01_bell": "62d77b4a88bfc81accd2d1fdca02baedb00b572742257afdcd49cf35ed271b88",
    "mf01_canopy": "e246c1822c46988705aa05c351f8478675986f2efa514522c96862bc3e70a011",
    "mf01_garden": "483b456dc99216004bdeeee6a9fdd1f8b43feda72e88a78d02e3609d206bf545",
    "mf01_reading": "55bc0f6de683141a94b78d0c18ce5419b468c5b2153c5d7c19e927aeacf12b65",
    "sl01_exchange": "f883982ee9e044f0d0c2f287b5fbef690669f3cfd5613a34837d6b8e78c37a29",
    "sl01_library": "b5b947b78af7eff81ca9d704bfee520d904970aad19d478739f9b7bb7b541123",
    "sl01_pavilion": "542656314002caa62ecb9a284ae350f202ee08b2cb7a9e4d6fb8f030bd0fbc8d"
}


def validate_kit(directory,kit,baseline,plated,repair):
    p=directory/baseline["manifest"]
    report=json.loads(p.read_text())
    folder=report.get("folder",report.get("ue_content_folder"))
    require((report["schema"],folder)==(baseline["schema"],baseline["folder"]),p)
    parts=report.get("parts",report.get("modules"))
    records=baseline["parts"]
    require(len(records)==len(parts) and set(records)=={e["id"] for e in parts},f"Part list changed in {p}")
    summary={}
    for item in parts:
        name=item["id"]
        old=records[name]
        road=plated and name in PAVING
        # This is a separate, fully signed frontage revision. Membership
        # is checked again below against the digest of both actual GLBs.
        fitted=name in FITTED and item.get("signature")==FITTED[name]
        require(bool(item.get("glass"))==bool(old.get("glass")),name+" glazing changed")
        require(bool(item.get("moving"))==bool(old.get("moving")),name+" motion changed")
        if not road and not fitted:
            require(item["materials"]==old["materials"],name+" unexpected material slot change")
        visual=item.get("tris",item.get("triangles"))
        original=old["triangles"]
        solids=item.get("collision_tris",item.get("collision_triangles",0))
        adjustment=REMOVED.get(name,0) if repair else 0
        require(solids==old["collision_triangles"]-adjustment,
                f"{name} collision count {solids} expected {old['collision_triangles']-adjustment}")
        data=(directory/(name+".glb")).read_bytes()
        inspect_glb(data,visual,item["materials"])
        signature=hashlib.sha256(data)
        row={"sha256":signature.hexdigest(),"triangles":visual,
             "delta":visual-original,"collision_triangles":solids}
        change=old.get("label_delta",0)
        if not road and not fitted and change:
            # Tiny legacy stroke joins can disappear at the float32 cutoff.
            # Require the expected positive change and report the exact excess.
            require(row["delta"]>=change-4,
                    f"{name}: expected label change around {change}, got {row['delta']}")
            if row["delta"]!=change:
                row["compared_to_ink"]=row["delta"]-change
        elif not road and not fitted:
            require(visual==original,f"{name} unexpected visual topology change")
        row["updated"]=row["sha256"]!=old["visual"]
        if change:
            require(row["updated"],name+" retained archived signage")
        if solids:
            data=(directory/(name+"_c.glb")).read_bytes()
            inspect_glb(data,solids,None)
            row["collision_sha256"]=sha(data)
            row["collision_updated"]=row["collision_sha256"]!=old["collision"]
            signature.update(data)
            if row["collision_updated"]:
                print("[collision-change]",name,solids,"expected removals",adjustment,flush=True)
        if "signature" in item:
            require(signature.hexdigest()==item["signature"],name+" stale signature")
        if fitted:
            require(signature.hexdigest()==FITTED[name],name+" invalid fitted frontage")
            require(not row.get("collision_updated"),name+" unexpected fitted collider")
            row["fitted_frontage"]=True
        summary[name]=row
    return summary


def modules_for(keys):
    return {k:importlib.import_module(KITS[k] if KITS[k].startswith("Tools.") else CITY+KITS[k])
            for k in keys}


def ground(module,output,plated,repair):
    if not plated:
        argv=sys.argv
        try:
            sys.argv=[argv[0],"--out-dir",str(output)]
            module.main()
        finally:
            sys.argv=argv
        return
    spec=json.loads(module.DEFAULT_SPEC.read_text(encoding="utf8"))
    chunks=spec["chunks"]
    entries=module.build_road_tiles(chunks,output,plated=True,**({"repair_plinths":True} if repair else {}))
    require(len(entries)==len(chunks)==33,"Unexpected road count")
    for pid in spec.get("waterfront_modules",()):
        mesh=module.ChunkMesh(module.SLOTS)
        if pid.startswith("meridian_next_tower_"):
            module.make_tower(mesh,module.SLOT_IDX,pid.removeprefix("meridian_next_tower_"))
        elif pid in module.PLANTING:
            module.make_tree(mesh,module.SLOT_IDX,pid)
        elif pid in module.FLEET:
            module.make_vessel(mesh,module.SLOT_IDX,pid)
        else:
            raise ValueError(pid)
        entries.append(mesh.export(pid,output))
    manifest={"schema":"spacegame_meridian_next_chunks_kit_v1",
              "city":spec.get("city","meridian_next_v2"),
              "ue_content_folder":spec.get("ue_content_folder","/Game/Art/Modular/meridian_next_ground_kit"),
              "total_chunks":len(chunks),"additional_modules":len(entries)-len(chunks),
              "visual_glbs":len(entries),"collision_glbs":len(entries),
              "total_triangles":sum(e["tris"] for e in entries),
              "all_have_uvs":all(e["has_uvs"] for e in entries),
              "all_have_color_0":all(e["has_color_0"] for e in entries),
              "modules":entries}
    (output/"meridian_next_chunks_kit_manifest.json").write_text(json.dumps(manifest,indent=2,allow_nan=False))


def preserve_chart(root,directory,kit):
    """Keep the original relief on the Letter Room's interior wall chart.

    This one old source file predates a display map simplification in the
    present generator. Restrict the change to its own lettering plane.
    """
    from Tools.world.orbital_decks.parts import Part
    from Tools.sites.city_gen_v2.walkin_survey import read_triangles
    import numpy as np
    name="mf01_letter"
    src=source(root,LOC/"meridian_finishes"/(name+".glb"))
    data=src.read_bytes()
    require(sha(data)==kit["parts"][name]["visual"],"Need the archived mf01_letter.glb")
    doc=json.loads(data[20:20+struct.unpack_from("<I",data,12)[0]])
    original=read_triangles(data)
    part=Part()
    materials=doc["materials"]
    part.mesh.materials=[(m["name"],m["pbrMetallicRoughness"]["baseColorFactor"][:3]) for m in materials]
    start=0
    found=0
    for p in doc["meshes"][0]["primitives"]:
        i=p["material"]
        end=start+doc["accessors"][p["indices"]]["count"]//3
        group=original[start:end]
        if materials[i]["name"]=="MI_PBR_AnodizedBronze":
            ink=(np.abs(group-[8.174,6.114,1.636])<[.00001,1.252,.100]).all((1,2))
            found+=int(ink.sum())
            group=group[~ink]
            chart=part.moved(8.319,6.114,2.573,yaw=-90.)
            chart.text("TIDES    HIGHPORT",.0,-.145,-.937,2.503,.168,i)
        part.mesh.faces[i,False].extend(group)
        start=end
    require(found==106 and start==len(original),"Chart footprint changed")
    record,=part.export(name,directory)
    record.update(signature=stamp(directory/(name+".glb")),moving=False)
    path=directory/kit["manifest"]
    manifest=json.loads(path.read_text())
    row,=[r for r in manifest["parts"] if r["id"]==name]
    row.update(record)
    path.write_text(json.dumps(manifest,indent=2)+"\n")
    print(f"[preserve] restored the earlier chart relief on {name}, {record['triangles']} tris")



def collect(root,keys,plated,archive):
    sys.path.insert(0,str(root))
    sys.path.insert(1,str(root/"Tools"))
    base=json.loads((HERE/"kit_inputs.json").read_text())
    require(set(KITS)==set(base["kits"]),"Kit baseline mismatch")
    missing=[p for p in base["inputs"] if not source(root,p).is_file()]
    if archive:
        missing+=[p for p in (HERE/"archive_inputs.txt").read_text().splitlines() if not source(root,p).is_file()]
    require(not missing,"Missing source files:\n"+"\n".join(missing))
    for rel,expected in base["inputs"].items():
        if stamp(source(root,rel))!=expected:
            print("[input-change]",rel,flush=True)
    import scipy,numpy,PIL
    print(f"[build] numpy={numpy.__version__} scipy={scipy.__version__} Pillow={PIL.__version__}")
    modules=modules_for(keys)
    if plated:
        require(hasattr(modules[GROUND],"build_road_tiles"),"Missing Meridian --plated patch")
    return base["kits"],modules


def run(opts):
    root=opts.root.resolve()
    require(not opts.repair_plinths or opts.plated,"--repair-plinths also requires --plated")
    keys=selected_kits(opts.kits,opts.plated)
    baseline,modules=collect(root,keys,opts.plated,opts.archive)
    if opts.repair_plinths:
        from Tools.sites.city_gen_v2.streets import plinths
        require(callable(plinths.backup) and callable(plinths.check_collision),"Missing support patch")
        chunks=json.loads(modules[GROUND].DEFAULT_SPEC.read_text())["chunks"]
        for name in REMOVED:
            key=PIER if name=="th01_pier" else GROUND
            old=source(root,LOC/key/(name+"_c.glb"))
            require(old.is_file() and stamp(old)==baseline[key]["parts"][name]["collision"],
                    f"Original collision source needed for --repair-plinths: {old}")
    conversions=None
    if opts.archive:
        import refresh_archived
        conversions=refresh_archived.convert(root)
    print("[stage]",", ".join(keys),flush=True)
    if opts.check:
        print("[check] source inputs and imports verified. No outputs requested.")
        return
    require(opts.out,"Pass --check or --out /path/to/new_stage")
    target=opts.out.resolve()
    require(not target.exists(),f"Staging directory exists: {target}")
    require(all(not target.is_relative_to(root/p) for p in ("SourceAssets","Tools","Source","Content")),
            "Choose a new scratch directory")
    target.mkdir(parents=True)
    summary={"plated":opts.plated,"repair_plinths":opts.repair_plinths,"kits":{}}
    all_files=[]
    changed_files=[]
    anomalous=[]
    for key in keys:
        clock=monotonic()
        out=target/LOC/key
        out.mkdir(parents=True)
        module=modules[key]
        if key==GROUND:
            ground(module,out,opts.plated,opts.repair_plinths)
            if opts.repair_plinths:
                safe=out.parent/"meridian_supports"
                safe.mkdir(parents=True)
                entry=plinths.backup(chunks,safe)
                require(entry["triangles"]==entry["collision_triangles"]==100,"Incorrect plinth backup")
                summary["supports"]=entry
                for path in (plinths.MANIFEST,plinths.NAME+".glb",plinths.NAME+"_c.glb"):
                    rel=(safe/path).relative_to(target).as_posix()
                    all_files.append(rel)
                    changed_files.append(rel)
        else:
            if key==PIER:
                module.quay.SOURCE=target/LOC/GROUND
            module.compile_kit(out)
            if key=="meridian_finishes":
                preserve_chart(root,out,baseline[key])
        results=validate_kit(out,key,baseline[key],opts.plated,opts.repair_plinths)
        if key=="meridian_finishes":
            triangles=sum(r["triangles"] for r in results.values())
            print("[finishes]",triangles,"triangles",flush=True)
            if opts.plated:
                require(triangles<650000,"Finish kit triangle budget exceeded")
        summary["kits"][key]=results
        manifest=(LOC/key/baseline[key]["manifest"]).as_posix()
        all_files.append(manifest)
        changed_files.append(manifest)
        for name,row in results.items():
            filename=(LOC/key/(name+".glb")).as_posix()
            all_files.append(filename)
            if row["updated"]:
                changed_files.append(filename)
            if row["collision_triangles"]:
                coll=(LOC/key/(name+"_c.glb")).as_posix()
                if opts.repair_plinths and name in REMOVED:
                    plinths.check_collision(chunks,name,source(root,coll).read_bytes(),(target/coll).read_bytes())
                all_files.append(coll)
                if row["collision_updated"]:
                    changed_files.append(coll)
                    if not (opts.repair_plinths and name in REMOVED):
                        anomalous.append(name)
        print(f"[verified] {key} {len(results)} modules, {sum(r['updated'] for r in results.values())} visuals changed, {monotonic()-clock:.2f}s",flush=True)
    if conversions:
        payload,prior=conversions
        for rel,data in payload.items():
            (target/rel).parent.mkdir(parents=True,exist_ok=True)
            (target/rel).write_bytes(data)
            all_files.append(rel.as_posix())
            changed_files.append(rel.as_posix())
        summary["archived_original"]=prior
        summary["archived_rebuilt"]={str(f):sha(d) for f,d in payload.items()}
    summary["unexpected_collision_change"]=anomalous
    (target/"review.json").write_text(json.dumps(summary,indent=2)+"\n")
    require(not anomalous,
            "Unexpected collision hash change, with triangle counts intact. Inspect before staging: "+", ".join(anomalous))
    (target/"all.files").write_text("\n".join(sorted(set(all_files)))+"\n")
    (target/"changes.files").write_text("\n".join(sorted(set(changed_files)))+"\n")
    print(f"[done] {len(all_files)} files verified, {len(changed_files)} changes at {target}",flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--out",type=Path)
    p.add_argument("--check",action="store_true",help="Verify input presence and Python imports before generating.")
    p.add_argument("--kits",help="Comma-separated output kit names. A Tern House rebuild needs the new ground tiles.")
    p.add_argument("--archive",action="store_true",help="Include 8 known mesh conversions and four complete manifests.")
    p.add_argument("--plated",action="store_true",help="Use the separate Meridian street plating patch.")
    p.add_argument("--repair-plinths",action="store_true",help="Use the new plinth patch and check exact collision counts.")
    run(p.parse_args())


if __name__=="__main__":
    main()
