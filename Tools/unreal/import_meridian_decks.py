"""Build Nanite visuals for graded pads, keeping original collision and materials.

Prepare inputs with Tools.sites.city_gen_v2.publish_berths first. The receipt
can be validated on its own on the authoring machine with --receipt-only.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_meridian_homes import mapping
from import_orbital_decks import check_glb

GENERATED=HERE.parents[1]/"SourceAssets/generated"
SOURCE=GENERATED/"meridian_decks"
VISUALS="/Game/Art/Modular/MeridianDecks"
IDS={f"meridian_next_chunk_{i:02d}" for i in (2,6,10,14,17,20,24,28)}|{"th01_pier"}


def check(source=SOURCE, receipt_only=False):
    source=Path(source)
    payload=(source/"meridian_decks.json").read_bytes()
    if payload != (SOURCE/"meridian_decks.json").read_bytes():
        raise ValueError("Rebaked pad assets differ from the checked-in recipe")
    doc=json.loads(payload)
    parts=doc["parts"]
    if (doc["schema"]!="meridian_decks_v1" or {p["id"] for p in parts}!=IDS
            or len(parts)!=len(IDS)):
        raise ValueError("Incomplete or duplicated harbour inventory")
    for row in parts:
        name=row["id"]
        hotel=name=="th01_pier"
        base=GENERATED/"loc_kit"/("tern_house" if hotel else "meridian_next_chunks_kit")
        omit="MI_PBR_AsphaltPad" if hotel else "mn_street_road"
        before=row["source_materials"]
        after=row["materials"]
        if (not before or len(set(before))!=len(before) or omit not in before
                or after!=[key for key in before if key!=omit]):
            raise ValueError("Only the asphalt slot should change on "+name)
        for suffix,key in ((".glb","base"),("_c.glb","collision")):
            if sha256((base/(name+suffix)).read_bytes()).hexdigest()!=row[key]:
                raise ValueError("Rebuild after source change to "+name+suffix)
        if not receipt_only:
            visual=check_glb(source/(name+".glb"),after,row["triangles"])
            if sha256(visual).hexdigest()!=row["signature"]:
                raise ValueError("Damaged harbour mesh "+name)
    return parts


def original(u,row):
    name=row["id"]
    kit="TernHouse" if name=="th01_pier" else "meridian_next_ground_kit"
    package=f"/Game/Art/Modular/{kit}/SM_{name}"
    mesh=u.EditorAssetLibrary.load_asset(package)
    if not mesh:
        raise RuntimeError("Missing street "+package)
    proxy=mesh.get_editor_property("complex_collision_mesh")
    if not proxy or proxy.get_path_name().partition(".")[0].lower()!=(package+"_c").lower():
        raise RuntimeError("Original collision not found for "+package)
    names,slots=mapping(mesh,row["source_materials"])
    materials={k:v.get_editor_property("material_interface") for k,v in zip(names,slots)}
    if any(not mi or mi.get_name() in ("WorldGridMaterial","DefaultMaterial") for mi in materials.values()):
        raise RuntimeError("Unassigned finish on "+name)
    fallback=mesh.get_editor_property("nanite_settings").get_editor_property("fallback_percent_triangles")
    return proxy, materials, fallback


def verify(u,row,mesh,proxy,materials):
    mode=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    if (not mesh or not mesh.get_editor_property("nanite_settings").get_editor_property("enabled")
            or mesh.get_editor_property("complex_collision_mesh")!=proxy
            or mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag")!=mode):
        raise RuntimeError("Bad imported geometry "+row["id"])
    names,slots=mapping(mesh,row["materials"])
    for key,slot in zip(names,slots):
        if slot.get_editor_property("material_interface")!=materials[key]:
            raise RuntimeError("Wrong surface "+row["id"]+" "+key)


def install(u,parts,*,source=SOURCE,visuals=VISUALS,label="meridian-decks",revision="deck-v1-"):
    import import_modular_kits as mk
    assets=u.EditorAssetLibrary
    if not assets.does_directory_exist(visuals):
        assets.make_directory(visuals)
    sources=[original(u,row) for row in parts]
    for row,(proxy,materials,fallback) in zip(parts,sources):
        name=row["id"]
        final=visuals+"/SM_"+name
        keys=row["materials"]
        digest=sha256((row["signature"]+row["collision"]+
                       "|".join(materials[k].get_path_name() for k in keys)).encode()).hexdigest()
        stamp=revision+digest
        if mk._is_up_to_date([final],stamp):
            mesh=assets.load_asset(final)
        else:
            mesh=mk._import_glb_static_mesh(source/(name+".glb"),visuals+"/_Staging",final)
            names,_=mapping(mesh,keys)
            for i,key in enumerate(names):
                mesh.set_material(i,materials[key])
            mk._attach_walkable_collision(mesh,proxy,force_complex=True)
            mk._configure_nanite_mesh(mesh,fallback_pct=fallback,apply_changes=False)
            settings=mesh.get_editor_property("nanite_settings")
            settings.set_editor_property("position_precision",3)
            u.get_editor_subsystem(u.StaticMeshEditorSubsystem).set_nanite_settings(mesh,settings,True)
            assets.set_metadata_tag(mesh,"SourceStamp",stamp)
            if not assets.save_asset(final,only_if_is_dirty=False):
                raise RuntimeError("Could not save "+final)
        verify(u,row,mesh,proxy,materials)
        u.log(f"[{label}] verified {name} reuses {proxy.get_name()} and {len(keys)} surfaces")
    u.log(f"[{label}] Complete {len(parts)}")


def main():
    directory=Path(os.environ.get("SPACEGAME_DECK_SOURCE",str(SOURCE)))
    try:
        import unreal
    except ImportError:
        p=argparse.ArgumentParser()
        p.add_argument("--source",type=Path,default=directory)
        p.add_argument("--receipt-only",action="store_true")
        args=p.parse_args()
        n=len(check(args.source,args.receipt_only))
        print("Verified",n,"receipts" if args.receipt_only else "visuals")
        return
    install(unreal,check(directory),source=directory)


if __name__=="__main__":
    main()
