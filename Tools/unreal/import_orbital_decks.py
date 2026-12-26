"""Import only the new orbital terminal kit. Existing V3/V4/V6 kits stay untouched.

In the Unreal editor use -ExecutePythonScript=.../Tools/unreal/import_orbital_decks.py
Outside Unreal use the script to validate all paths, hashes, slots and GLB counts
before uploading a batch. --source and --materials apply to this dry run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
DEFAULT = PROJECT/"SourceAssets/generated/loc_kit/orbital_decks"
FOLDER = "/Game/Art/Modular/OrbitalDecks"
MI_ROOT = "/Game/Materials/PBR/Instances"
SCHEMA = "orbital_decks_v1"
STAMP = "orbital-v1b"
BAR = "mkhs_upscale_cocktail_bar_4m"
NOODLES = "mku_noodle_bar_counter_4m"
GLASS = "MI_Glass_CanopyClear"


def check_glb(path, names, tris):
    data = path.read_bytes()
    magic,version,total,length,kind = struct.unpack_from("<4sIIII",data)
    if (magic,version,total,kind)!=(b"glTF",2,len(data),0x4E4F534A):
        raise ValueError(f"Invalid GLB {path}")
    glb = json.loads(data[20:20+length])
    prim = glb["meshes"][0]["primitives"]
    count = sum(glb["accessors"][p["indices"]]["count"] for p in prim)
    if tris*3!=count or count<=0 or len(glb["meshes"])!=1:
        raise ValueError(f"Invalid geometry {path}")
    if names is not None:
        declared = [glb["materials"][p["material"]]["name"] for p in prim]
        if declared!=names or len(set(names))!=len(names):
            raise ValueError(f"Incorrect material list for {path}")
    return data


def validate(directory,inventory=None):
    return validate_kit(directory,"orbital_decks.json",SCHEMA,FOLDER,
        r"(?:od01_[a-z0-9_]+|"+re.escape(BAR)+r"|"+re.escape(NOODLES)+r")",
        {"od01_berth","od01_car","od01_leaf","od01_galleria","od01_works","od01_desk","od01_insulation",BAR,NOODLES},inventory)


def validate_kit(directory,manifest,schema,folder,pattern,required,inventory=None):
    """Common GLB and package contract for the additive Nanite kits."""
    src = json.loads((directory/manifest).read_text())
    if src["schema"]!=schema or src["folder"]!=folder:
        raise ValueError(f"Unsupported kit {manifest}")
    seen = set()
    for p in src["parts"]:
        name = p["id"]
        if not re.fullmatch(pattern,name) or name.endswith("_c") or name in seen:
            raise ValueError(f"Unexpected or duplicate module name {name}")
        seen.add(name)
        names = p["materials"]
        if p["glass"]!=(names==[GLASS]) or p["glass"]!=name.endswith("_glass"):
            raise ValueError(f"Invalid glass overlay {name}")
        if p["glass"] and (p.get("collision_triangles") or name[:-6] not in seen):
            raise ValueError(f"Unexpected collision or detached glass {name}")
        for material in names:
            if not re.fullmatch("MI_[A-Za-z0-9_]+",material):
                raise ValueError(f"Bad material name {material}")
            if inventory is not None and material not in inventory:
                raise ValueError(f"Material not present in inventory: {material}")
        sig = hashlib.sha256(check_glb(directory/(name+".glb"),names,p["triangles"]))
        if p.get("collision_triangles"):
            sig.update(check_glb(directory/(name+"_c.glb"),None,p["collision_triangles"]))
        if sig.hexdigest()!=p["signature"]:
            raise ValueError(f"Source signature mismatch for {name}")
    if required-seen:
        raise ValueError(f"Missing required modules {sorted(required-seen)}")
    return src["parts"]


def assign(mesh,p,instances):
    """Resolve Interchange's imported order, falling back only for unnamed slots."""
    materials = list(mesh.get_editor_property("static_materials"))
    expected = p["materials"]
    if len(materials)!=len(expected):
        raise RuntimeError(f"{p['id']} {len(materials)} imported slots, expected {len(expected)}")
    resolved = []
    for i,slot in enumerate(materials):
        name = str(slot.get_editor_property("material_slot_name"))
        # Interchange occasionally appends a numeric suffix for a staging collision.
        matches = [s for s in expected if re.fullmatch(re.escape(s)+r"(?:_\d+)?",name,re.IGNORECASE)]
        target = matches[0] if len(matches)==1 else expected[i]
        resolved.append(target)
    if sorted(resolved)!=sorted(expected):
        raise RuntimeError(f"Ambiguous material order for {p['id']}: {resolved!r}")
    for i,name in enumerate(resolved):
        mesh.set_material(i,instances[name])
    actual = [str(slot.get_editor_property("material_interface").get_name())
              for slot in mesh.get_editor_property("static_materials")]
    if actual!=resolved:
        raise RuntimeError(f"Material application failed for {p['id']}: {actual!r}")
    return len(resolved)


def run_editor(unreal):
    import_kit(unreal,validate(DEFAULT),DEFAULT,FOLDER,STAMP,"OrbitDecks")


def import_kit(unreal,parts,source,folder,version,label,*,opaque_overlay=None,structure=None):
    sys.path.insert(0,str(HERE))
    import import_modular_kits as mk
    assets = unreal.EditorAssetLibrary
    instances = {}
    for name in sorted({m for p in parts for m in p["materials"]}):
        path = f"{MI_ROOT}/{name}"
        if not assets.does_asset_exist(path) or not (instance:=assets.load_asset(path)):
            raise RuntimeError(f"Required material absent: {path}")
        instances[name] = instance
    if not assets.does_directory_exist(folder):
        assets.make_directory(folder)
    imported = skipped = 0
    for i,p in enumerate(parts):
        name = p["id"]
        final = f"{folder}/SM_{name}"
        paired = bool(p.get("collision_triangles"))
        keys = [final,final+"_c"] if paired else [final]
        stamp = version+"-"+p["signature"]
        if mk._is_up_to_date(keys,stamp):
            skipped += 1
            unreal.log(f"[{label}] {i+1}/{len(parts)} current {name}")
            continue
        unreal.log(f"[{label}] {i+1}/{len(parts)} importing {name}")
        def save(obj,key):
            assets.set_metadata_tag(obj,"SourceStamp",stamp)
            if not assets.save_asset(key,only_if_is_dirty=False):
                raise RuntimeError(f"Could not save {key}")
        visual = mk._import_glb_static_mesh(source/(name+".glb"),folder+"/_StagingVis",final)
        if paired:
            proxy = mk._import_glb_static_mesh(source/(name+"_c.glb"),folder+"/_StagingCol",final+"_c")
            mk._configure_collision_only_mesh(proxy)
            save(proxy,final+"_c")
            mk._attach_walkable_collision(visual,proxy,force_complex=True)
        elif p["glass"] or opaque_overlay is None:
            # Even the two opaque sign-only modules must have no hull.
            mk._configure_glass_overlay_mesh(visual)
        count = assign(visual,p,instances)
        if paired and structure is not None:
            structure(unreal,mk,visual)
        elif not paired and not p["glass"] and opaque_overlay is not None:
            opaque_overlay(unreal,mk,visual)
        elif not p["glass"]:
            mk._configure_nanite_mesh(visual,fallback_pct=.85)
        save(visual,final)
        imported += 1
        if imported%100 == 0:       # A city has thousands of parts. Let the finished ones go.
            unreal.SystemLibrary.collect_garbage()
        unreal.log(f"[{label}] saved {name} materials={count} collision={int(paired)} glass={int(p['glass'])}")
    unreal.log(f"[{label}] complete imported={imported} current={skipped} parts={len(parts)}")


def main():
    try:
        import unreal
    except ImportError:
        ap = argparse.ArgumentParser(description=__doc__)
        ap.add_argument("--source",type=Path,default=DEFAULT)
        ap.add_argument("--materials",type=Path,help="Optional list of PBR material packages on target")
        args = ap.parse_args()
        inventory = None
        if args.materials:
            inventory = {Path(s.strip()).stem for s in args.materials.read_text().splitlines()}
        parts = validate(args.source,inventory)
        print(f"OK {len(parts)} visual meshes, {sum(bool(p.get('collision_triangles')) for p in parts)} "
              f"collision companions, {sum(p['glass'] for p in parts)} window meshes, "
              f"{len({n for p in parts for n in p['materials']})} different materials")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()

