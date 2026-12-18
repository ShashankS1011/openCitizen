"""Replace missing Bridge-only placeholders in three installed master materials.

The UE loader cannot resolve the optional Bridge plugin in a standalone Linux
cook. Touch only orphaned texture inputs and the known decal source sampler.
Existing texture overrides on instances are never touched.
"""
from pathlib import Path
import shutil

import unreal


FAB = "/Game/Fab/Materials/Standard/"
ASSETS = unreal.EditorAssetLibrary
EDIT = unreal.MaterialEditingLibrary


def backup(path):
    relative = path.removeprefix("/Game/") + ".uasset"
    src = Path(unreal.Paths.project_content_dir()) / relative
    dest = Path(unreal.Paths.project_saved_dir()) / "OriginalMaterials" / relative
    if not dest.is_file():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)


def repair(path):
    material = ASSETS.load_asset(path)
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"Expected a material at {path}")
    changed = False
    sampler = unreal.MaterialSamplerType
    nodes = [node for node in unreal.ObjectIterator(unreal.MaterialExpressionTextureBase)
             if node.get_outer() == material]
    if not nodes:
        # Some UE5 editors outer the expressions directly to the editor data.
        nodes = [node for node in unreal.ObjectIterator(unreal.MaterialExpressionTextureBase)
                 if node.get_path_name().startswith(material.get_path_name() + ":")]
    if not nodes:
        raise RuntimeError(f"No texture nodes for {path}")
    decal = path.endswith("DecalMaster")
    for node in nodes:
        texture = node.get_editor_property("texture")
        kind = node.get_editor_property("sampler_type")
        if not texture and "M_MS_Fabric" in path and kind == sampler.SAMPLERTYPE_NORMAL:
            texture = ASSETS.load_asset("/Engine/EngineMaterials/DefaultNormal")
        elif not texture and path.endswith("_Glass"):
            texture = ASSETS.load_asset("/Engine/EngineResources/Black")
        elif decal and texture:
            if "ScifiPadMarkings" not in texture.get_name():
                continue
            srgb = texture.get_editor_property("srgb")
            vt = texture.get_editor_property("virtual_texture_streaming")
            expected = ((sampler.SAMPLERTYPE_VIRTUAL_COLOR if srgb else sampler.SAMPLERTYPE_VIRTUAL_LINEAR_COLOR)
                        if vt else (sampler.SAMPLERTYPE_COLOR if srgb else sampler.SAMPLERTYPE_LINEAR_COLOR))
            if kind != expected:
                node.set_editor_property("sampler_type", expected)
                changed = True
                unreal.log(f"[MaterialAudit] {path} decal sampler {kind} -> {expected}")
            continue
        else:
            continue
        if not texture:
            raise RuntimeError(f"Missing engine fallback for {node.get_path_name()}")
        node.set_editor_property("texture", texture)
        changed = True
        unreal.log(f"[MaterialAudit] {path} {kind} -> {texture.get_path_name()}")
    if decal:
        def children(kind):
            prefix = material.get_path_name() + ":"
            return [n for n in unreal.ObjectIterator(kind)
                    if n.get_outer() == material or n.get_path_name().startswith(prefix)]

        # Retain the existing graph, its GUIDs and all instance overrides.
        # A default vector-parameter output drops W. The atlas offset needs
        # all four channels, including the Y offset in alpha.
        uv = [n for n in children(unreal.MaterialExpressionVectorParameter)
              if str(n.get_editor_property("parameter_name")) == "UVScaleOffset"]
        shader = [n for n in children(unreal.MaterialExpressionCustom)
                  if "UVScaleOffset.zw" in str(n.get_editor_property("code"))]
        if len(uv) != 1 or len(shader) != 1:
            raise RuntimeError("Unexpected decal graph layout")
        if not EDIT.connect_material_expressions(uv[0], "RGBA", shader[0], "UVScaleOffset"):
            raise RuntimeError("Cannot wire the complete decal atlas transform")
        unreal.log("[MaterialAudit] UVScaleOffset uses all four channels")
        changed = True
    if changed:
        backup(path)
        EDIT.recompile_material(material)
        if not ASSETS.save_loaded_asset(material, only_if_is_dirty=False):
            raise RuntimeError(f"Unable to save {path}")
    unreal.log(f"[MaterialAudit] {path} nodes={len(nodes)} changed={changed}")


if __name__ == "__main__":
    for name in ("M_MS_Fabric", "M_MS_Fabric_Masked", "M_MS_Glass"):
        repair(FAB + name)
    repair("/Game/Materials/PBR/M_SpaceGame_DecalMaster")
    unreal.log("[MaterialAudit] Audit complete")
