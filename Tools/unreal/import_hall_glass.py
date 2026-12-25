"""Three furnished halls: the room drawn by Nanite, its clear glass a small mesh of its own.

    Check without an editor: python3 Tools/unreal/import_hall_glass.py
    In the editor:           -ExecutePythonScript=.../Tools/unreal/import_hall_glass.py

The halls held 52 million triangles in Port Meridian without Nanite, because Nanite cannot draw
clear glass. The installed one-piece halls are only read, never changed: the two parts become
new packages, <hall>_room and <hall>_glass, and SpaceHallGlass.h uses them where they exist.
To go back, delete those six packages. Materials and collision are carried over.
"""
from __future__ import annotations

import json
import os
import struct
import sys
from hashlib import md5
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
# The sources the installed halls were made from; those in loc_kit are older.
SOURCES = HERE.parents[1] / "SourceAssets/generated/districts/meridian_survey"
HALLS = {
    "starport_town_v2/st2_customs_trade_hall_interior_32m": "3ac3ba5308ec3437295fb31d0614969a",
    "city_diversity_interiors_kit_w3/cdi3_interior_concord_security_precinct_20m": "3cc256861741bbd8887985cef62e7fc5",
    "arden_outpost_v1/ard_botanical_conservatory_dome_18m": "fda59ee1ed76e317c8bb207538570d36",
}
VERSION = "hall-glass-1"


def triangles(path):
    raw = Path(path).read_bytes()
    doc = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
    mats = [m["name"] for m in doc["materials"]]
    count = {}
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            name = mats[prim["material"]]
            count[name] = count.get(name, 0) + doc["accessors"][prim["indices"]]["count"] // 3
    return count


def source_of(key):
    path = SOURCES / (key.split("/")[1] + ".glb")
    if md5(path.read_bytes()).hexdigest() != HALLS[key]:
        raise RuntimeError(f"{path} is not the file the installed hall was made from")
    return path


def split(source, clear, room, panes):
    """Every primitive goes to exactly one of the two files, unchanged."""
    import import_modular_kits as mk

    flat = mk.prepare_multimat_glb(source, source.stem, None)
    raw = flat.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20 : 20 + size])
    data = memoryview(raw)[28 + size : 28 + size + struct.unpack_from("<I", raw, 20 + size)[0]]
    names = [m["name"] for m in doc["materials"]]
    prims = [p for m in doc["meshes"] for p in m["primitives"]]
    glass = [p for p in prims if names[p["material"]] in clear]
    solid = [p for p in prims if names[p["material"]] not in clear]
    if not glass or not solid:
        raise RuntimeError("Nothing to split in " + source.name)
    a = mk._write_compacted_glb_subset(doc, data, solid, room, mesh_name=room.stem)
    b = mk._write_compacted_glb_subset(doc, data, glass, panes, mesh_name=panes.stem)
    if a["triangles"] + b["triangles"] != sum(triangles(source).values()):
        raise RuntimeError("Triangles were lost in " + source.name)
    return a["triangles"], b["triangles"]


def run_editor(ue):
    import import_modular_kits as mk

    lib = ue.EditorAssetLibrary
    meshes = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    content = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_content_dir()))
    work = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_intermediate_dir())) / "HallGlass"
    work.mkdir(parents=True, exist_ok=True)
    for key, wanted in HALLS.items():
        folder, name = key.split("/")
        source = source_of(key)
        target = f"/Game/Art/Modular/{folder}/SM_{name}"
        stamp = VERSION + ":" + wanted
        old = lib.load_asset(target)
        if not old:
            raise RuntimeError("Not installed: " + target)
        parts = [lib.load_asset(target + tail) if lib.does_asset_exist(target + tail) else None
                 for tail in ("_room", "_glass")]
        if all(p and lib.get_metadata_tag(p, "HallGlass") == stamp for p in parts):
            ue.log(f"[hall-glass] current {name}")
            continue
        if HALLS[key].encode() not in (content / target.replace("/Game/", "")).with_suffix(".uasset").read_bytes():
            raise RuntimeError(f"{name} was installed from another source; left alone")
        slots = {str(s.get_editor_property("material_slot_name")): s.get_editor_property("material_interface")
                 for s in old.get_editor_property("static_materials")}
        counted = triangles(source)
        if set(slots) != set(counted) or None in slots.values():
            raise RuntimeError(f"{name} differs from its source: {sorted(set(slots) ^ set(counted))[:6]}")
        clear = {k for k, m in slots.items() if m.get_blend_mode() not in
                 (ue.BlendMode.BLEND_OPAQUE, ue.BlendMode.BLEND_MASKED)}
        ue.log(f"[hall-glass] {name}: clear slots " + ", ".join(f"{k}={slots[k].get_name()}" for k in sorted(clear)))
        body = old.get_editor_property("body_setup")
        carried = {k: body.get_editor_property(k) for k in ("agg_geom", "collision_trace_flag", "phys_material")}
        proxy = old.get_editor_property("complex_collision_mesh")
        room, panes = work / (name + "_room.glb"), work / (name + "_glass.glb")
        solid, glass = split(source, clear, room, panes)
        parts = None
        for path, glb, nanite in ((target + "_room", room, True), (target + "_glass", panes, False)):
            mesh = mk._import_glb_static_mesh(glb, f"/Game/Art/Modular/{folder}/_HallGlass", path)
            settings = mesh.get_editor_property("nanite_settings")
            settings.set_editor_property("enabled", nanite)
            # Collision reads the fallback mesh: all triangles, so that walls and steps stay exactly as they were.
            settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.PERCENT_TRIANGLES)
            settings.set_editor_property("fallback_percent_triangles", 1.0)
            meshes.set_nanite_settings(mesh, settings, True)
            for i, slot in enumerate(mesh.get_editor_property("static_materials")):
                mesh.set_material(i, slots[str(slot.get_editor_property("material_slot_name"))])
            setup = mesh.get_editor_property("body_setup")
            for k, value in carried.items():
                if nanite or k != "agg_geom":
                    setup.set_editor_property(k, value)
            if proxy:
                # The separate collision mesh already holds the panes.
                mesh.set_editor_property("complex_collision_mesh", proxy)
            lib.set_metadata_tag(mesh, "HallGlass", stamp)
            if not lib.save_asset(path, only_if_is_dirty=False):
                raise RuntimeError("Could not save " + path)
        ue.log(f"[hall-glass] {name}: room {solid} triangles with Nanite, glass {glass}; collision "
               f"{carried['collision_trace_flag']}, own collision mesh {proxy.get_name() if proxy else 'none'}")
    for key in HALLS:
        folder, name = key.split("/")
        a = lib.load_asset(f"/Game/Art/Modular/{folder}/SM_{name}_room")
        b = lib.load_asset(f"/Game/Art/Modular/{folder}/SM_{name}_glass")
        if not a.get_editor_property("nanite_settings").get_editor_property("enabled"):
            raise RuntimeError("No Nanite on " + name)
        box, pane = a.get_bounding_box(), b.get_bounding_box()
        ue.log(f"[hall-glass] verified {name}: room {box.min} {box.max} glass {pane.min} {pane.max}")


if __name__ == "__main__":
    try:
        import unreal
    except ImportError:
        for item in HALLS:
            print("ok", item, sum(triangles(source_of(item)).values()), "triangles")
    else:
        run_editor(unreal)
