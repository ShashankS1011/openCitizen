"""Many .glb meshes into the editor at once, for importers with more than a handful of parts.

In our project a move to the final name (rename_asset) costs about 2.9 s, whatever the size of the mesh, and the same for forty
meshes in one call. import_modular_kits._import_glb_static_mesh moves one by one; this does the same work with one move for all.

    from import_together import bring_in
    meshes = bring_in([(Path("a.glb"), "/Game/Art/X/_Staging", "/Game/Art/X/SM_a"), ...])      # about 20 at a time

The import options are the engine's own, as in the single way: 68 city meshes made both ways were the same. Nothing is saved here:
set collision, Nanite, materials and stamps first, then save_asset. Drop references to old meshes of the same names before.

The move slows down with every mesh made in the same editor: 3.5 s at first, 30 s after 600 parts. Many hundreds: a fresh editor every 150 or so.
"""
import unreal


def bring_in(files):
    """[(file, staging folder, final path)] -> the static meshes at their final paths, in the same order."""
    assets, tools, tasks = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), []
    if len({final for _, _, final in files}) != len(files):
        raise RuntimeError("The same final path twice")
    for n, (source, staging, final) in enumerate(files):
        if assets.does_asset_exist(final):
            assets.delete_asset(final)
        task = unreal.AssetImportTask()       # a folder each: meshes and bare materials of two files may have the same name
        for key, value in dict(filename=str(source.resolve()), destination_path=f"{staging}/{n}", automated=True, replace_existing=True, save=False).items():
            task.set_editor_property(key, value)
        tasks.append(task)
    tools.import_asset_tasks(tasks)
    moves = []
    for task, (source, _, final) in zip(tasks, files):
        found = [a for a in map(assets.load_asset, task.get_editor_property("imported_object_paths")) if isinstance(a, unreal.StaticMesh)]
        if len(found) != 1:
            raise RuntimeError(f"{source.name}: {len(found)} meshes")
        moves.append(unreal.AssetRenameData(found[0], *final.rsplit("/", 1)))
    if moves and not tools.rename_assets(moves):
        raise RuntimeError("Could not move the imported meshes")
    return [assets.load_asset(final) for _, _, final in files]
