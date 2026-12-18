"""Install the weathered Nanite rock kit beside the original cliffs.

In a regular Python interpreter this only checks the watertight mesh bake.
In the editor, use -ExecutePythonScript=.../Tools/unreal/import_bedrock.py.
All eight replacements must be present for runtime selection.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import check_glb

INPUT = HERE.parents[1] / "SourceAssets/generated/bedrock"
TARGET = "/Game/Planet/Bedrock"
BASE = "/Game/Planet/Cliffs/M_CliffRock"
EXPECTED = {kind + "_" + variant for kind in ("megacliff_wall", "ridgecrest_spine", "shorecliff_ledge")
            for variant in ("ab" if kind == "shorecliff_ledge" else "abc")}
REVISION = "bedrock-v1-"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def validate(root=INPUT):
    data = json.loads((root/"manifest.json").read_text())
    rows = data["meshes"]
    names = {q["name"] for q in rows}
    if (data["schema"]!="bedrock_v1" or data["units"]!="m" or names!=EXPECTED
            or len(rows)!=len(names)):
        raise ValueError("Incomplete bedrock bake")
    for record in rows:
        name = record["name"]
        if record["file"] != name + ".glb":
            raise ValueError(name)
        path = root/record["file"]
        if digest(root.parent/"cliffs"/path.name)!=record["original"]:
            raise ValueError(f"Stale source for {name}")
        visual = check_glb(path, ["cliff_rock"], record["triangles"])
        if sha256(visual).hexdigest()!=record["sha256"]:
            raise ValueError(f"Changed visual for {name}")
        meta = json.loads(visual[20:20+int.from_bytes(visual[12:16],"little")])
        attributes = meta["meshes"][0]["primitives"][0]["attributes"]
        depth = -23. if name.startswith("megacliff_") else -8.
        if (not {"NORMAL","POSITION","TEXCOORD_0"}.issubset(attributes)
                or record["vertices"]-record["triangles"]/2!=record["euler"]
                or record["bounds_min"][2]>depth or record["volume_m3"]<=0.):
            raise ValueError(f"Invalid solid or missing root on {name}")
    return rows


def install(ue, records):
    import import_modular_kits as modular
    lib = ue.EditorAssetLibrary
    material = lib.load_asset(BASE)
    if not material:
        raise ValueError(f"Missing rock master {BASE}")
    if not lib.does_directory_exist(TARGET):
        lib.make_directory(TARGET)
    for r in records:
        path = TARGET+"/SM_"+r["name"]
        stamp = REVISION+r["sha256"]
        if not modular._is_up_to_date([path], stamp):
            mesh = modular._import_glb_static_mesh(INPUT/r["file"], TARGET+"/_Import", path)
            if len(mesh.get_editor_property("static_materials"))!=1:
                raise ValueError(f"Unexpected slots on {path}")
            mesh.set_material(0, material)
            # Use the detailed fallback for Chaos so that the recessed
            # bases remain walkable and no convex lid covers the gullies.
            modular._configure_nanite_mesh(mesh, .28)
            modular._attach_walkable_collision(mesh, None, force_complex=True)
            lib.set_metadata_tag(mesh, "SourceStamp", stamp)
            if not lib.save_asset(path, only_if_is_dirty=False):
                raise RuntimeError(f"Could not save {path}")
        mesh = lib.load_asset(path)
        if (not mesh.get_editor_property("nanite_settings").get_editor_property("enabled")
                or mesh.get_material(0)!=material
                or mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag")
                !=ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE):
            raise ValueError(f"Invalid rock package {path}")
        ue.log("[bedrock] Verified "+path+" "+stamp)
    ue.log(f"[bedrock] Complete {len(records)} Nanite meshes")


if __name__=="__main__":
    parts = validate()
    try:
        import unreal
    except ImportError:
        print(f"{len(parts)} closed meshes from the original kit, {sum(r['triangles'] for r in parts):,} triangles")
    else:
        install(unreal, parts)
