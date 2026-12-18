"""Common FBX import settings for single-section skeletal wardrobe assets."""


def import_skeletal_source(name, path, target, skeleton=None, paint=False):
    """Import one existing rig without updating its reference pose or creating physics."""
    import unreal
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    assets = unreal.EditorAssetLibrary
    opts = unreal.FbxImportUI()
    opts.set_editor_property("automated_import_should_detect_type", False)
    opts.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    opts.set_editor_property("import_mesh", True)
    opts.set_editor_property("import_as_skeletal", True)
    opts.set_editor_property("import_animations", False)
    opts.set_editor_property("import_materials", False)
    opts.set_editor_property("import_textures", False)
    opts.set_editor_property("create_physics_asset", False)
    if skeleton is not None:
        opts.set_editor_property("skeleton", skeleton)
    data = opts.get_editor_property("skeletal_mesh_import_data")
    data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    data.set_editor_property("import_morph_targets", False)
    data.set_editor_property("update_skeleton_reference_pose", False)
    data.set_editor_property("use_t0_as_ref_pose", False)
    if paint:
        data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(path))
    task.set_editor_property("destination_path", target)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    task.set_editor_property("factory", unreal.FbxFactory())
    task.set_editor_property("options", opts)
    tools.import_asset_tasks([task])
    for imported in task.get_editor_property("imported_object_paths"):
        obj = assets.load_asset(imported)
        if isinstance(obj, unreal.SkeletalMesh) and obj.get_name() == name:
            return obj
    raise RuntimeError(f"Unexpected Unreal import output for {name}")
