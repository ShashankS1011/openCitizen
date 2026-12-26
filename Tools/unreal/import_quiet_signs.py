"""Put the designed signs of Port Meridian on the meshes that carried block letters.

Only the visible mesh is replaced, in place. Its collision, Nanite settings and
materials come from the mesh that is installed now. A finish the old mesh did not
have is taken from the common material library. Build the source folder with
Intermediate work script pack_signs40.py; run without Unreal to check it.
"""
from __future__ import annotations

import gc
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import check_glb

SOURCE = HERE.parents[1]/"SourceAssets/generated/quiet_signs"
LIBRARY = "/Game/Materials/PBR/Instances/"
VERSION = "quiet-signs-1-"


def check(source=SOURCE):
    doc = json.loads((source/"quiet_signs.json").read_bytes())
    parts = doc["parts"]
    if doc["schema"] != "quiet_signs_v1" or not parts or len({p["package"] for p in parts}) != len(parts):
        raise ValueError("Incomplete or repeated signs")
    for p in parts:
        data = check_glb(source/p["file"], p["materials"], p["triangles"])
        if sha256(data).hexdigest() != p["sha256"]:
            raise ValueError("Changed sign "+p["file"])
        if not set(p["materials"]) <= set(p["before"]) | set(p["new"]):
            raise ValueError("Unknown finish on "+p["id"])
    return parts


def look(ue, p):
    """What the installed mesh hands on to the new one, as plain values: None when the new one is in already.
    Nothing of the mesh may stay behind in a variable. Its body or slots, held by Python, keep the deleted mesh in memory under its
    name, and the new one cannot take that name (24 Dec: always the last sign of the list, after an import of 71 minutes)."""
    from import_meridian_homes import mapping
    assets, mesh = ue.EditorAssetLibrary, ue.EditorAssetLibrary.load_asset(p["package"])
    if not mesh:
        raise RuntimeError("Missing "+p["package"])
    stamp = VERSION+p["sha256"]
    if assets.get_metadata_tag(mesh, "SourceStamp") == stamp:
        return None
    names, slots = mapping(mesh, p["before"])
    finish = {k: s.get_editor_property("material_interface").get_path_name() for k, s in zip(names, slots)}
    for k in p["new"]:
        if not assets.does_asset_exist(LIBRARY+k):
            raise RuntimeError("Missing finish "+k)
        finish[k] = LIBRARY+k
    body = mesh.get_editor_property("body_setup")
    proxy = mesh.get_editor_property("complex_collision_mesh")
    settings = mesh.get_editor_property("nanite_settings")
    return dict(stamp=stamp, finish=finish, proxy=proxy.get_path_name().partition(".")[0] if proxy else None,
                trace=body.get_editor_property("collision_trace_flag") if body else None,
                fallback=float(settings.get_editor_property("fallback_percent_triangles")), nanite=bool(settings.get_editor_property("enabled")))


def dress(ue, mk, p, old, mesh):
    """Finishes, collision and settings of the installed mesh onto the new one; saved."""
    from import_meridian_homes import mapping
    assets, final = ue.EditorAssetLibrary, p["package"]
    for i, k in enumerate(mapping(mesh, p["materials"])[0]):
        mesh.set_material(i, assets.load_asset(old["finish"][k]))
    mk._attach_walkable_collision(mesh, assets.load_asset(old["proxy"]) if old["proxy"] else None, force_complex=old["proxy"] is not None)
    if old["proxy"] is None and old["trace"] is not None:
        mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag", old["trace"])
    if old["nanite"]:
        mk._configure_nanite_mesh(mesh, fallback_pct=old["fallback"])
    assets.set_metadata_tag(mesh, "SourceStamp", old["stamp"])
    if not assets.save_asset(final, only_if_is_dirty=False):
        raise RuntimeError("Could not save "+final)


def run_editor(ue):
    """A sign that fails is noted and the others go on. -> [(package, fault)]"""
    import import_modular_kits as mk
    parts, ready, wrong = check(), [], []
    # Look at every mesh first. Nothing is replaced if one of them is not as expected.
    for p in parts:
        old = look(ue, p)
        if old:
            ready.append((p, old))
    gc.collect()
    for n, (p, old) in enumerate(ready):
        folder, _, name = p["package"].rpartition("/")
        try:
            dress(ue, mk, p, old, mk._import_glb_static_mesh(SOURCE/p["file"], folder+"/_Staging", p["package"]))
            ue.log(f"[QuietSigns] {n+1}/{len(ready)} {name}")
        except Exception as fault:
            wrong.append((p["package"], repr(fault)[:300]))
            ue.log_warning(f"[QuietSigns] {n+1}/{len(ready)} {name} NOT IN: {wrong[-1][1]}")
        gc.collect()
        ue.SystemLibrary.collect_garbage()
    ue.log(f"[QuietSigns] Complete {len(parts)} signs, {len(ready)-len(wrong)} replaced, {len(wrong)} not {wrong}")
    return wrong


if __name__ == "__main__":
    try:
        import unreal
    except ImportError:
        print("Quiet signs OK", len(check(Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE)))
    else:
        run_editor(unreal)
