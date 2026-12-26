"""Three rooms whose stairs led nowhere: the covered market and the lounge get their openings, the den a catwalk.

    Check without an editor: python3 Tools/unreal/import_meridian_stairs.py
    In the editor:           -ExecutePythonScript=.../Tools/unreal/import_meridian_stairs.py

The rooms are replaced in place, so every town that uses them gains too. Slots keep their materials.
Afterwards a person collides with what is seen: the market's separate collision mesh still has the closed
floor and is no longer used. The old packages are copied to Saved/StairsBefore first; copy them back to undo.
"""
from __future__ import annotations

import json
import shutil
import struct
import sys
from hashlib import md5
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
SOURCE = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_stairs"
# package: (sum of the file the installed room was made from, sum of the new file)
ROOMS = {
    "city_diversity_interiors_kit_w2/cdi2_interior_covered_market_bazaar_24m": ("27dd484f01ab9a1080cb61f6abe94d05", "c42a0ec8c852bca88462bb52643c2eb5"),
    "city_diversity_interiors_kit_w3/cdi3_interior_starport_observation_lounge_24m": ("83e7a3d349523d846d9a2e499f1b1e99", "f1d0a0db24ebd0664eec4bb635c10d69"),
    "city_diversity_interiors_kit_w3/cdi3_interior_blackmarket_smuggler_den_18m": ("4db84f612aea7dc89a1bef89f60b1849", "e521e35b17f789b5e99238c2a6d6e781"),
}
VERSION = "meridian-stairs-1"


def source_of(key):
    path = SOURCE / (key.split("/")[1] + ".glb")
    if md5(path.read_bytes()).hexdigest() != ROOMS[key][1]:
        raise RuntimeError(f"{path} is not the file that was looked at")
    return path


def slots_of(path):
    raw = path.read_bytes()
    doc = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
    prims = [p for m in doc["meshes"] for p in m["primitives"]]
    return {doc["materials"][p["material"]]["name"] for p in prims}, sum(
        doc["accessors"][p["indices"]]["count"] // 3 for p in prims)


def run_editor(ue):
    import import_modular_kits as mk

    lib = ue.EditorAssetLibrary
    meshes = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    full = ue.Paths.convert_relative_path_to_full
    content, saved = Path(full(ue.Paths.project_content_dir())), Path(full(ue.Paths.project_saved_dir()))
    for key, (was, now) in ROOMS.items():
        folder, name = key.split("/")
        target, source = f"/Game/Art/Modular/{folder}/SM_{name}", source_of(key)
        stamp = VERSION + ":" + now
        old = lib.load_asset(target)
        if not old:
            raise RuntimeError("Not installed: " + target)
        if lib.get_metadata_tag(old, "MeridianStairs") == stamp:
            ue.log(f"[stairs] current {name}")
            continue
        package = (content / target.replace("/Game/", "")).with_suffix(".uasset")
        if was.encode() not in package.read_bytes():
            raise RuntimeError(f"{name} was installed from another source; left alone")
        slots = {str(s.get_editor_property("material_slot_name")): s.get_editor_property("material_interface")
                 for s in old.get_editor_property("static_materials")}
        names, count = slots_of(source)
        if set(slots) != names or None in slots.values():
            raise RuntimeError(f"{name} has other surfaces than its source: {sorted(set(slots) ^ names)[:6]}")
        body = old.get_editor_property("body_setup")
        carried = {k: body.get_editor_property(k) for k in ("collision_trace_flag", "phys_material")}
        simple = len(body.get_editor_property("agg_geom").get_editor_property("box_elems"))
        proxy = old.get_editor_property("complex_collision_mesh")
        before = saved / "StairsBefore" / folder
        before.mkdir(parents=True, exist_ok=True)
        for part in package.parent.glob(package.stem + ".*"):
            if not (before / part.name).exists():
                shutil.copy2(part, before / part.name)
        old = body = None
        mesh = mk._import_glb_static_mesh(source, f"/Game/Art/Modular/{folder}/_Stairs", target)
        settings = mesh.get_editor_property("nanite_settings")
        settings.set_editor_property("enabled", True)
        # Collision reads the fallback mesh: all triangles, so that every tread is there to step on.
        settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.PERCENT_TRIANGLES)
        settings.set_editor_property("fallback_percent_triangles", 1.0)
        meshes.set_nanite_settings(mesh, settings, True)
        for i, slot in enumerate(mesh.get_editor_property("static_materials")):
            mesh.set_material(i, slots[str(slot.get_editor_property("material_slot_name"))])
        setup = mesh.get_editor_property("body_setup")
        for k, value in carried.items():
            setup.set_editor_property(k, value)
        setup.set_editor_property("collision_trace_flag", ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        lib.set_metadata_tag(mesh, "MeridianStairs", stamp)
        # The package still names the source it came from, for the scripts that ask.
        if not lib.save_asset(target, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + target)
        box = mesh.get_bounding_box()
        ue.log(f"[stairs] {name}: {count} triangles, collision before {carried['collision_trace_flag']}, simple boxes "
               f"before {simple}, own collision mesh before {proxy.get_name() if proxy else 'none'}, box {box.min} {box.max}")


if __name__ == "__main__":
    try:
        import unreal
    except ImportError:
        for item in ROOMS:
            print("ok", item, slots_of(source_of(item))[1], "triangles")
    else:
        run_editor(unreal)
