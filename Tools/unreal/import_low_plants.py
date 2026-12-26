"""Import job `lowplants`: heather, bilberry, bracken, greasewood and verbena of Epic's Megaplants as plain Nanite meshes.

The trees must stay assemblies (one twig stored, a thousand placed), and those need a setting that is part of every shader's key.
A plant below the knee does not: its twigs are laid out once into one mesh, each thinned to its share of a budget. Materials and
pictures are ours, below /Game/Planet/Wild (build_wild_plants.py), as for the trees. It shares its turn with other jobs: if
anything goes wrong what it made is taken away again and the build goes on without the plants, as before."""
from pathlib import Path
import re
import sys
import time

import unreal

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import build_wild_plants as wild

LIBRARY, HOME = "/Game/Megaplant_Library", wild.HOME
FOLDERS = ("Shrub_Heather", "Plant_Bilberry", "Plant_Bracken_Fern", "Shrub_Greasewood", "Plant_Sand_Verbena")
BUDGET = {"Shrub_Greasewood": 420000, "Plant_Bracken_Fern": 260000}  # triangles of one plant; the others:
USUAL = 200000
MOST = 4000000  # more than this is a plant read wrongly, not a rich one
lib = unreal.EditorAssetLibrary
YES, EDITS, ASSETS = unreal.GeometryScriptOutcomePins.SUCCESS, unreal.GeometryScript_MeshEdits, unreal.GeometryScript_AssetUtils


def need(good, what):
    if not good:
        raise RuntimeError("[lowplants] " + what)


def numbers(text, name, axes, usual):
    """One bracket of a transform; what the engine leaves out is as usual."""
    found = re.search(name + r"=\(([^)]*)\)", text)
    values = dict(re.findall(r"([XYZW])=([-+.\deE]+)", found.group(1))) if found else {}
    return [float(values.get(axis, usual[i])) for i, axis in enumerate(axes)]


def placed(text):
    """The twigs of a plant: {part: [where each stands]}."""
    out = {}
    pieces = re.split(r"PartIndex=", text)[1:]
    for piece in pieces:
        part = int(re.match(r"\d+", piece).group())
        t = unreal.Transform()
        t.set_editor_property("rotation", unreal.Quat(*numbers(piece, "Rotation", "XYZW", (0, 0, 0, 1))))
        t.set_editor_property("translation", unreal.Vector(*numbers(piece, "Translation", "XYZ", (0, 0, 0))))
        t.set_editor_property("scale3d", unreal.Vector(*numbers(piece, "Scale3D", "XYZ", (1, 1, 1))))
        out.setdefault(part, []).append(t)
    return out, len(pieces)


def read(asset, skeletal):
    mesh = unreal.DynamicMesh()
    how, lod = unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD()
    if skeletal:
        _, result = ASSETS.copy_mesh_from_skeletal_mesh(asset, mesh, how, lod)
        slots = asset.materials
    else:
        _, result = ASSETS.copy_mesh_from_static_mesh_v2(asset, mesh, how, lod, use_section_materials=False)
        slots = asset.static_materials
    need(result == YES and mesh.get_triangle_count() > 0, "nothing read from " + asset.get_name())
    return mesh, [wild.ours(s.material_interface) for s in slots]


def make(source, budget):
    began, skeletal = time.time(), lib.load_asset(source)
    name = skeletal.get_name()
    text = skeletal.get_editor_property("nanite_settings").export_text()
    need("BoneRelative" not in text, name + " places its twigs by bone")
    whole, materials = read(skeletal, True)
    trunk = whole.get_triangle_count()
    parts = re.findall(r'MeshObjectPath="([^"]+)"', text)
    where, asked = placed(text)
    need(asked > 0 and max(where) < len(parts), f"{name}: {asked} twigs of {len(parts)} kinds cannot be read")
    twigs = {}
    for index in where:
        folder, twig = parts[index].split(".")[0].rsplit("/", 1)
        still = lib.load_asset(f"{folder}/{twig.removeprefix('SKM_')}")
        need(isinstance(still, unreal.StaticMesh), "no static twin of " + parts[index])
        twigs[index] = read(still, False)
    full = trunk + sum(twigs[i][0].get_triangle_count() * len(where[i]) for i in where)
    share = min(1.0, max(0.02, (budget - min(trunk, 0.4 * budget)) / max(1, full - trunk)))
    if trunk > 0.4 * budget:
        unreal.GeometryScript_MeshSimplification.apply_simplify_to_triangle_count(whole, int(0.4 * budget), unreal.GeometryScriptSimplifyMeshOptions())
    for index, spots in where.items():
        twig, theirs = twigs[index]
        if share < 0.98:
            unreal.GeometryScript_MeshSimplification.apply_simplify_to_triangle_count(twig, max(24, int(share * twig.get_triangle_count())), unreal.GeometryScriptSimplifyMeshOptions())
        _, materials = EDITS.append_mesh_transformed_with_materials(whole, materials, twig, theirs, spots, unreal.Transform())
    count = whole.get_triangle_count()
    need(count < MOST, f"{name} still has {count} triangles")
    # Leaves are pieces of their own, which this simplifier can shrink but never take away. Nanite's can, and keeps their area.
    keep = min(1.0, max(0.2, 1.5 * budget / count))
    out = f"{HOME}/SM_{name}"
    if lib.does_asset_exist(out):
        need(lib.delete_asset(out), "cannot replace " + out)
    how = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    how.set_editor_property("enable_collision", False)
    mesh, result = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(whole, out, how)
    need(result == YES and mesh, "no mesh for " + name)
    mesh.set_editor_property("static_materials", [unreal.StaticMaterial(material_interface=m, material_slot_name=f"Slot_{i}") for i, m in enumerate(materials)])
    settings = unreal.MeshNaniteSettings()
    settings.set_editor_property("enabled", True)
    settings.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)  # (thin things would vanish far off)
    settings.set_editor_property("keep_percent_triangles", keep)
    mesh.set_editor_property("nanite_settings", settings)
    need(lib.save_asset(out, only_if_is_dirty=False), "cannot save " + out)
    box = mesh.get_bounding_box()
    need(mesh.get_num_nanite_triangles() > 0.6 * keep * count, f"{name}: Nanite holds {mesh.get_num_nanite_triangles()} of {count} triangles, asked for {keep:.2f} of them")
    unreal.log(f"[lowplants] {name}: {count} triangles of {full}, trunk {trunk}, {asked} twigs, {len(materials)} materials, "
               f"{(box.max.z - box.min.z) / 100:.2f} m high, {(box.max.x - box.min.x) / 100:.2f} m wide, foot at {box.min.z:.0f} cm, {time.time() - began:.0f} s")
    unreal.SystemLibrary.collect_garbage()
    return out


def run():
    made = []
    before = set(lib.list_assets(HOME, True)) if lib.does_directory_exist(HOME) else set()
    try:
        for folder in FOLDERS:
            plants = [p for p in lib.list_assets(f"{LIBRARY}/{folder}", True)
                      if re.search(r"/(?:Shrub|Plant)_\w+_[A-F]\.", p) and isinstance(lib.load_asset(p), unreal.SkeletalMesh)]
            need(plants, "no plants in " + folder)
            good = 0
            for path in sorted(plants):
                try:
                    made.append(make(path, BUDGET.get(folder, USUAL)))
                    good += 1
                except RuntimeError as problem:  # one plant that cannot be made must not cost the others of its kind
                    unreal.log_warning(f"[lowplants] left out: {problem}")
                    broken = f"{HOME}/SM_{path.rsplit('.', 1)[-1]}"
                    if lib.does_asset_exist(broken):
                        lib.delete_asset(broken)
            need(good, "no plant of " + folder + " could be made")
        bad = wild.strangers()
        need(not bad, "not all of it is cooked: " + "; ".join(f"{a} needs {', '.join(n)}" for a, n in list(bad.items())[:5]))
        unreal.log(f"[lowplants] {len(made)} plants made, all of them can be cooked")
    except Exception as problem:
        unreal.log_warning("[lowplants] FAILED, taken away again: %r" % problem)
        for path in set(lib.list_assets(HOME, True)) - before if lib.does_directory_exist(HOME) else ():
            lib.delete_asset(path)


run()
