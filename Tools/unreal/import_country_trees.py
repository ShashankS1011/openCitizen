"""Import job `trees` (`treeproof`: two of them only): the wild plants of the planets as static Nanite assemblies.

Epic's Megaplants come as skeletal meshes: a trunk with its bones, and some hundred to four thousand placed twigs, which are
meshes of their own. Tens of thousands of trees are drawn as plain instances here, so each gets a static twin: the trunk
copied once, the same twigs at the same places. Far off, Nanite turns the crowns into voxels instead of thinning them.
Needs r.Nanite.AllowAssemblies and r.Nanite.AllowVoxels in the editor, in the cook AND in the game (they are part of every
shader's key). Without them this job stops before it makes anything. Everything a plant uses (pictures, materials, twigs) is
copied below /Game/Planet/Wild, and the job fails, before any cook, if something there still needs a thing that is not cooked."""
from pathlib import Path
import os
import re
import sys
import time

import unreal

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import build_wild_plants as wild

LIBRARY = "/Game/Megaplant_Library"
# A trial is made where nothing is ever cooked, and taken away again at its end.
TRIAL = "--proof" in sys.argv
HOME = wild.HOME = LIBRARY + "/Trial" if TRIAL else "/Game/Planet/Wild"
SAMPLES = "/ProceduralVegetationEditor/SampleAssets/StarterContent"
PROOF = ("Tree_Norway_Spruce_01_C", "Tree_English_Oak_Forest_01_B")  # first of all, so that a mistake costs minutes
lib = unreal.EditorAssetLibrary
YES = unreal.GeometryScriptOutcomePins.SUCCESS


def need(good, what):
    if not good:
        raise RuntimeError("[trees] " + what)


def dress(mesh, slots):
    """Our own materials in the slots."""
    mesh.set_editor_property("static_materials", [
        unreal.StaticMaterial(material_interface=wild.ours(s.material_interface), material_slot_name=s.material_slot_name) for s in slots])


twins = {}


THIN = 0.33  # share of the triangles a twig keeps in the thin make


def twin(path, thin=False):
    """Our copy of the static mesh beside a skeletal twig: SKM_Twig_X -> Twig_X."""
    if thin:
        full = twin(path).split(".")[0]
        spare = full + "_thin"
        if (path, thin) not in twins:
            if not lib.does_asset_exist(spare):
                need(lib.duplicate_asset(full, spare), "cannot copy twig " + full)
                mesh = lib.load_asset(spare)
                settings = mesh.get_editor_property("nanite_settings")
                settings.set_editor_property("keep_percent_triangles", THIN)
                mesh.set_editor_property("nanite_settings", settings)
                need(lib.save_asset(spare, only_if_is_dirty=False), "cannot save " + spare)
            twins[(path, thin)] = f"{spare}.{spare.split('/')[-1]}"
        return twins[(path, thin)]
    if path not in twins:
        folder, name = path.split(".")[0].rsplit("/", 1)
        name = name.removeprefix("SKM_")
        theirs = lib.load_asset(f"{folder}/{name}")
        need(isinstance(theirs, unreal.StaticMesh), "no static twin of " + path)
        new = not lib.does_asset_exist(f"{HOME}/Parts/{name}")
        mine = wild.copy(theirs, "Parts")
        if new:
            dress(mine, theirs.static_materials)
            need(lib.save_asset(f"{HOME}/Parts/{name}", only_if_is_dirty=False), "cannot save twig " + name)
        twins[path] = f"{HOME}/Parts/{name}.{name}"
    return twins[path]


def on_disk(asset):
    file = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())) / (asset.split(".")[0].removeprefix("/Game/") + ".uasset")
    return file.stat().st_size / 1048576 if file.exists() else 0.


def make(source, thin=False):
    began = time.time()
    skeletal = lib.load_asset(source)
    name, out = skeletal.get_name(), f"{HOME}/SM_{skeletal.get_name()}{'_thin' if thin else ''}"
    text = skeletal.get_editor_property("nanite_settings").export_text()
    need("BoneRelative" not in text, name + " places its twigs by bone, which a static mesh has not")

    trunk = unreal.DynamicMesh()
    _, result = unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(
        skeletal, trunk, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    need(result == YES, "no trunk from " + name)
    bare = trunk.get_triangle_count()
    if lib.does_asset_exist(out):
        need(lib.delete_asset(out), "cannot replace " + out)
    how = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    how.set_editor_property("enable_collision", False)  # (trunks to bump into are laid by the planet itself)
    mesh, result = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(trunk, out, how)
    need(result == YES and mesh, "no mesh for " + name)
    dress(mesh, skeletal.materials)

    # The same twigs, by their static twins, without the bones.
    parts = re.findall(r'MeshObjectPath="([^"]+)"', text)
    for part in parts:
        text = text.replace(f'"{part}"', f'"{twin(part, thin)}"')
    text = re.sub(r",BoneInfluences=\(\(.*?\)\)(?=\))", "", text)
    need("BoneInfluences" not in text, "bones left in " + name)
    text = re.sub(r"ShapePreservation=\w+", "ShapePreservation=Voxelize", text)
    settings = unreal.MeshNaniteSettings()
    settings.import_text(text)
    mesh.set_editor_property("nanite_settings", settings)
    unreal.SystemLibrary.collect_garbage()

    placed = [int(i) for i in re.findall(r"PartIndex=(\d+)", text)]
    each = [lib.load_asset(twin(p, thin)).get_num_nanite_triangles() for p in parts]
    want, got = bare + sum(each[i] for i in placed), mesh.get_num_nanite_triangles()
    kept = mesh.get_editor_property("nanite_settings").export_text()
    need(kept.count("PartIndex=") == len(placed), f"{name} kept {kept.count('PartIndex=')} of {len(placed)} twigs")
    need("ShapePreservation=Voxelize" in kept, name + " is not set to turn into voxels")
    need(got > 0.9 * want, f"{name} holds {got} triangles, trunk {bare} and {len(placed)} twigs make {want}: not built as an assembly")
    need(lib.save_asset(out, only_if_is_dirty=False), "cannot save " + out)
    box = mesh.get_bounding_box()
    unreal.log(f"[trees] {name}: {got} triangles, trunk {bare}, {len(placed)} twigs of {len(parts)} kinds, "
               f"{(box.max.z - box.min.z) / 100:.1f} m high, foot at {box.min.z:.0f} cm, {time.time() - began:.0f} s")
    # (The twigs are stored once and placed many times: what counts in memory is trunk and twigs, not their product.)
    tags = {str(k): str(v) for k, v in unreal.EditorAssetLibrary.get_tag_values(out).items()}
    unreal.log(f"[trees] {name}{' thin' if thin else ''} on disk: tree {on_disk(out):.1f} MB, its twigs {sum(on_disk(twin(p, thin)) for p in parts):.1f} MB with {sum(each)} triangles stored; "
               + ", ".join(f"{k} {v}" for k, v in sorted(tags.items()) if "Nanite" in k or "Size" in k))


on = {n: unreal.SystemLibrary.get_console_variable_int_value(n) for n in ("r.Nanite.AllowAssemblies", "r.Nanite.AllowVoxels")}
unreal.log(f"[trees] in force: {on}")
need(all(on.values()), "the settings are not in force")

found = {}
for home in (LIBRARY, SAMPLES):
    for path in lib.list_assets(home, True):
        name = path.split("/")[-1].split(".")[0]
        if name.startswith(("SKM_", "SK_")) or not re.match(r"(Tree|Shrub|Plant)_\w+_[A-F]$|PVE_(Conifer|Deciduous_\w+)_\d+$", name):
            continue
        if isinstance(lib.load_asset(path), unreal.SkeletalMesh):
            found[name] = path
need(all(p in found for p in PROOF), "the plants of the proof are missing")
order = list(PROOF) + ([] if TRIAL else sorted(set(found) - set(PROOF)))
# (TREES_ONLY: a pattern for the names; TREES_RESUME: what an interrupted run has finished stays, on a machine that may be taken away.)
only, resume = os.environ.get("TREES_ONLY", ""), bool(os.environ.get("TREES_RESUME"))
order = [n for n in order if n in PROOF or re.search(only, n)]
unreal.log(f"[trees] {len(order)} plants asked for: {', '.join(order)}")
for i, name in enumerate(order):
    if resume and lib.does_asset_exist(f"{HOME}/SM_{name}"):
        unreal.log(f"[trees] {name} is there already")
        continue
    make(found[name])
    if i + 1 == len(PROOF):
        unreal.log("[trees] PROOF passed: assemblies are built")
if TRIAL:
    make(found[PROOF[0]], thin=True)
if "--keep" in sys.argv:
    pass  # (look_at_trees.py still wants to see them)
elif TRIAL:
    need(lib.delete_directory(HOME), "the trial folder is still there: " + HOME)
else:
    bad = wild.strangers()
    for asset, needs in sorted(bad.items()):
        unreal.log_error(f"[trees] {asset} needs {', '.join(needs)}")
    need(not bad, f"{len(bad)} assets need something that is not cooked")
unreal.log(f"[trees] {len(order)} plants made")
