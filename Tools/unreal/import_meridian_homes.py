"""Validate or import the independent Meridian homes package.

Offline: python3 Tools/unreal/import_meridian_homes.py [--source dir]
Editor: -ExecutePythonScript=.../Tools/unreal/import_meridian_homes.py
Optional MERIDIAN_HOMES_SOURCE sets a noncanonical input directory in either mode.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import check_glb,import_kit,validate_kit

SOURCE=Path(os.environ.get("MERIDIAN_HOMES_SOURCE",HERE.parents[1]/"SourceAssets/generated/meridian_homes"))
FOLDER="/Game/Art/Modular/MeridianHomes"
MANIFEST="meridian_homes_manifest.json"
VERSION="meridian-homes-v1-"
SHELLS=("cdi_stepped_terrace_apartments_32m","cdi_brutalist_concrete_tenement_32m",
        "cdi2_artdeco_residential_crescent_32m","cdi3_interior_walkin_apartment_block_18m")
MODULES={"mh01_"+name for name in (
    "step","step_glass","block","block_glass","deco","deco_glass",
    "sail_l","sail_r","loom_l","loom_r","kestrel_l","kestrel_r","rail_l","rail_r",
    "desk_west","desk_east","table_west","table_east","seed_west","seed_east","radio_west","radio_east",
    "number_1","number_2","number_3","number_4","oven","observatory","press","arboretum","workshop",
    "spill","reed","sun","post","leaf")}


def validate(directory,inventory=None):
    parts=validate_kit(directory,MANIFEST,"meridian_homes_v1",FOLDER,r"mh01_[a-z0-9_]+",MODULES,inventory)
    hosts=json.loads((directory/MANIFEST).read_text())["hosts"]
    if len(parts)!=len(MODULES) or tuple(h["id"] for h in hosts)!=SHELLS:
        raise ValueError("Incomplete or unexpected inventory")
    for p in parts:
        pid=p["id"]
        solid=not p["glass"] and not pid.startswith("mh01_number_")
        if bool(p.get("collision_triangles"))!=solid or (pid=="mh01_leaf")!=p["moving"]:
            raise ValueError(f"Unexpected contact or movement in {pid}")
    for h,suffix in zip(hosts,("","","_w2","_w3")):
        pid=h["id"]
        expected=f"/Game/Art/Modular/city_diversity_interiors_kit{suffix}/SM_{pid}.SM_{pid}"
        names=h["materials"]
        if h["source_mesh"]!=expected or not (0<len(names)<=64) or not h.get("collision_triangles"):
            raise ValueError(f"Invalid architectural dependency {pid}")
        if [m for m in h["source_materials"] if m not in h["shared"]]!=names:
            raise ValueError(f"Old to new material order changed in {pid}")
        d=directory/"hosts"
        sig=hashlib.sha256(check_glb(d/(pid+".glb"),names,h["triangles"]))
        sig.update(check_glb(d/(pid+"_c.glb"),None,h["collision_triangles"]))
        if sig.hexdigest()!=h["signature"]:
            raise ValueError(f"Source signature mismatch in {pid}")
    return parts,hosts


def mapping(mesh,names):
    """Only accept explicit names or the complete original, anonymous order."""
    slots=list(mesh.get_editor_property("static_materials"))
    actual=[str(s.get_editor_property("material_slot_name")) for s in slots]
    if len(actual)!=len(names):
        raise RuntimeError(f"{mesh.get_path_name()} has {len(slots)} slots, expected {len(names)}")
    anonymous={"","none","default","worldgridmaterial"}
    order=[]
    for i,name in enumerate(actual):
        if name.lower() in anonymous:
            order.append(names[i])
            continue
        candidates=[n for n in names if re.fullmatch(re.escape(n)+r"(?:_\d+)?",name,re.IGNORECASE)]
        if len(candidates)!=1:
            raise RuntimeError(f"Unknown slot {i} {name!r} in {mesh.get_path_name()}")
        order.append(candidates[0])
    if sorted(order)!=sorted(names):
        raise RuntimeError(f"Ambiguous slot order {actual}")
    return order,slots


def proxy_name(mesh):
    obj=mesh.get_editor_property("complex_collision_mesh")
    return obj.get_path_name().partition(".")[0] if obj else None


def check_body(unreal,mesh,final):
    setup=mesh.get_editor_property("body_setup")
    mode=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    if not setup or setup.get_editor_property("collision_trace_flag")!=mode or proxy_name(mesh)!=final+"_c":
        raise RuntimeError(f"{final} lost its walkable collision mesh")


def originals(unreal,h):
    mesh=unreal.EditorAssetLibrary.load_asset(h["source_mesh"])
    if not mesh:
        raise RuntimeError(f'Missing original {h["source_mesh"]}')
    order,slots=mapping(mesh,h["source_materials"])
    lookup={name:s.get_editor_property("material_interface") for name,s in zip(order,slots)}
    for name,mi in lookup.items():
        if not mi or mi.get_name() in ("WorldGridMaterial","DefaultMaterial"):
            raise RuntimeError(f"Missing original material {mesh.get_name()}.{name}")
    for old,new in h["shared"].items():
        if lookup[old].get_path_name()!=lookup[new].get_path_name():
            raise RuntimeError(f"Re-survey {mesh.get_name()}. {old} and {new} now differ")
    body=mesh.get_editor_property("body_setup")
    profile=body.get_editor_property("collision_trace_flag") if body else None
    unreal.log(f"[MeridianHomes] original {mesh.get_name()} slots={len(slots)} "
               f"proxy={proxy_name(mesh)} collision={profile}")
    return lookup


def hosts_editor(unreal,records,source):
    import import_modular_kits as mk
    assets=unreal.EditorAssetLibrary
    if not assets.does_directory_exist(FOLDER):
        assets.make_directory(FOLDER)
    for h,materials in records:
        name=h["id"]
        final=f"{FOLDER}/SM_{name}"
        digest="|".join(materials[n].get_path_name() for n in h["materials"])
        stamp=VERSION+hashlib.sha256((h["signature"]+digest).encode()).hexdigest()
        if mk._is_up_to_date([final,final+"_c"],stamp):
            check_body(unreal,assets.load_asset(final),final)
            unreal.log(f"[MeridianHomes] current {name}")
            continue

        def save(obj,path):
            assets.set_metadata_tag(obj,"SourceStamp",stamp)
            if not assets.save_asset(path,only_if_is_dirty=False):
                raise RuntimeError(f"Save failed: {path}")

        folder=source/"hosts"
        unreal.log(f"[MeridianHomes] importing {name} with new companion")
        proxy=mk._import_glb_static_mesh(folder/(name+"_c.glb"),FOLDER+"/_StagingCol",final+"_c")
        mk._configure_collision_only_mesh(proxy)
        save(proxy,final+"_c")
        mesh=mk._import_glb_static_mesh(folder/(name+".glb"),FOLDER+"/_StagingVis",final)
        order,_=mapping(mesh,h["materials"])
        for i,key in enumerate(order):
            mesh.set_material(i,materials[key])
        mk._attach_walkable_collision(mesh,proxy,force_complex=True)
        mk._configure_nanite_mesh(mesh,fallback_pct=.25)
        checked,slots=mapping(mesh,h["materials"])
        if any(materials[key].get_path_name()!=m.get_editor_property("material_interface").get_path_name()
               for key,m in zip(checked,slots)):
            raise RuntimeError(f"Failed to preserve source binding on {name}")
        check_body(unreal,mesh,final)
        save(mesh,final)
        unreal.log(f"[MeridianHomes] saved {name} slots={len(order)} proxy={proxy_name(mesh)}")


def main():
    try:
        import unreal
    except ImportError:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source",type=Path,default=SOURCE)
        parser.add_argument("--materials",type=Path)
        args=parser.parse_args()
        materials={Path(n.strip()).stem for n in args.materials.read_text().splitlines()} if args.materials else None
        parts,hosts=validate(args.source,materials)
        print(f"OK {len(parts)} home modules and {len(hosts)} architectural pairs, "
              f"{sum(m['triangles'] for m in hosts+parts):,} triangles")
    else:
        parts,hosts=validate(SOURCE)
        records=[(h,originals(unreal,h)) for h in hosts]
        hosts_editor(unreal,records,SOURCE)
        import_kit(unreal,parts,SOURCE,FOLDER,VERSION+"kit","MeridianHomes")
        for p in parts:
            if p.get("collision_triangles"):
                key=f"{FOLDER}/SM_{p['id']}"
                check_body(unreal,unreal.EditorAssetLibrary.load_asset(key),key)
        unreal.log("[MeridianHomes] verified 4 paired host meshes, 36 modules, 29 module contacts")


if __name__=="__main__":
    main()
