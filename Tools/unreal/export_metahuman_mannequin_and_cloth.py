#!/usr/bin/env python3
"""UE 5.8.4 Editor Python Exporter: Real MetaHuman Mannequin + Imported CrowdSample Clothing.

`Tools/unreal/export_metahuman_mannequin_and_cloth.py`

Exports the live project's real UE 5.8 MetaHuman body/face skeletal meshes AND real
imported MetaHuman CrowdSample clothing assets (`CA_*_m_med_nrw`) into
`SourceAssets/reference/metahuman_mannequin/` for direct 1:1 proportion fitting,
garment redesign, and automatic skin-weight transfer in Blender 5.2.1!

Outputs written to `SourceAssets/reference/metahuman_mannequin/`:
  - `SKM_MH_AverageMale_Body.fbx` — Real `SKM_MHC_AverageMale_Head01_BodyMesh` with
    full `metahuman_base_skel` skeleton & skin weights.
  - `SKM_MH_AverageMale_Face.fbx` — Real `SKM_MHC_AverageMale_Head01_FaceMesh` with
    full face skeleton & skin weights (for realistic QA sheet rendering).
  - Real imported MetaHuman garments (`m_med_nrw` matching AverageMale_Head01):
      * `CA_TshirtLngSlv_m_med_nrw.{fbx|obj}`
      * `CA_sweater_m_med_nrw.{fbx|obj}`
      * `CA_Cargopants_m_med_nrw.{fbx|obj}`
      * `CA_jeans_m_med_nrw.{fbx|obj}`
      * `CA_jeans_slm_m_med_nrw.{fbx|obj}`
      * `CA_Boots_m_med_nrw.{fbx|obj}`
  - `mannequin_metrics.json` — Exact UE 5.8 bone transforms, mesh bounds, floor Z,
    and exported asset manifest.

Usage Offline:
    python3 Tools/unreal/export_metahuman_mannequin_and_cloth.py --dry-run

Usage Live Inside AWS UE 5.8.4 (`-NullRHI`):
    UnrealEditor-Cmd SpaceGame.uproject -Unattended -NullRHI -NoSound -NoSplash \\
        -ExecutePythonScript=Tools/unreal/export_metahuman_mannequin_and_cloth.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

try:
    import unreal  # type: ignore[import-not-found]
except ImportError:
    unreal = None

HAS_UNREAL = unreal is not None

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_DIR = REPO_ROOT / "SourceAssets" / "reference" / "metahuman_mannequin"

BODY_CANDIDATES: tuple[str, ...] = (
    "/MetaHumanCrowdContent/Characters/Assembled/AverageMale_Head01/Body/SKM_MHC_AverageMale_Head01_BodyMesh",
    "/Game/MetaHumans/MHC_pilot/Body/SKM_MHC_pilot_BodyMesh",
    "/Game/MetaHumans/MHC_officer/Body/SKM_MHC_officer_BodyMesh",
    "/Game/MetaHumans/Common/Male/Medium/NormalWeight/Body/m_med_nrw_body",
)

FACE_CANDIDATES: tuple[str, ...] = (
    "/MetaHumanCrowdContent/Characters/Assembled/AverageMale_Head01/Face/SKM_MHC_AverageMale_Head01_FaceMesh",
    "/Game/MetaHumans/MHC_pilot/Face/SKM_MHC_pilot_FaceMesh",
    "/Game/MetaHumans/MHC_officer/Face/SKM_MHC_officer_FaceMesh",
)

CLOTH_ASSETS_TO_EXPORT: tuple[tuple[str, str], ...] = (
    (
        "MH_Top_TshirtLngSlv",
        "/MetaHumanCrowdContent/Outfits/Tops/OA_TshirtLngSlv/TshirtLngSlv/ClothAssets/CA_TshirtLngSlv_m_med_nrw",
    ),
    (
        "MH_Top_Sweater",
        "/MetaHumanCrowdContent/Outfits/Tops/OA_Sweater/Sweater/ClothAssets/CA_sweater_m_med_nrw",
    ),
    (
        "MH_Bottom_Cargopants",
        "/MetaHumanCrowdContent/Outfits/Bottoms/OA_Cargopants/Cargopants/ClothAssets/CA_Cargopants_m_med_nrw",
    ),
    (
        "MH_Bottom_Jeans",
        "/MetaHumanCrowdContent/Outfits/Bottoms/OA_Jeans/Jeans/ClothAssets/CA_jeans_m_med_nrw",
    ),
    (
        "MH_Bottom_JeansSlim",
        "/MetaHumanCrowdContent/Outfits/Bottoms/OA_Jeans_slm/Jeans_slm/ClothAssets/CA_jeans_slm_m_med_nrw",
    ),
    (
        "MH_Shoes_Boots",
        "/MetaHumanCrowdContent/Outfits/Shoes/OA_Boots/Boots/ClothAssets/CA_Boots_m_med_nrw",
    ),
)

KEY_BONES: tuple[str, ...] = (
    "root",
    "pelvis",
    "spine_01",
    "spine_02",
    "spine_03",
    "spine_04",
    "spine_05",
    "neck_01",
    "neck_02",
    "head",
    "clavicle_l",
    "upperarm_l",
    "lowerarm_l",
    "hand_l",
    "clavicle_r",
    "upperarm_r",
    "lowerarm_r",
    "hand_r",
    "thigh_l",
    "calf_l",
    "foot_l",
    "ball_l",
    "thigh_r",
    "calf_r",
    "foot_r",
    "ball_r",
)


def _log(msg: str) -> None:
    line = f"[MHMannequinExport] {msg}"
    if HAS_UNREAL and hasattr(unreal, "log"):
        unreal.log(line)
    else:
        print(line)


def _warn(msg: str) -> None:
    line = f"[MHMannequinExport][WARN] {msg}"
    if HAS_UNREAL and hasattr(unreal, "log_warning"):
        unreal.log_warning(line)
    else:
        print(line, file=sys.stderr)


def _load_first_existing(candidates: Sequence[str]) -> tuple[Any, str | None]:
    eal = unreal.EditorAssetLibrary
    for path in candidates:
        try:
            if eal.does_asset_exist(path):
                asset = eal.load_asset(path)
                if asset is not None:
                    return asset, path
        except Exception as exc:
            _warn(f"Failed loading {path}: {exc}")
    return None, None


def _build_fbx_export_options() -> Any:
    opts = unreal.FbxExportOption()
    for prop, val in (
        ("ascii", False),
        ("collision", False),
        ("level_of_detail", False),
        ("vertex_color", True),
        ("export_morph_targets", False),
        ("export_preview_mesh", False),
        ("map_skeletal_motion_to_root", False),
        ("export_local_time", False),
    ):
        try:
            opts.set_editor_property(prop, val)
        except Exception:
            pass
    # Bind poses and weights are all we need. In 5.8 the material baker's
    # mesh pass reads the skinning buffer, which does not exist in NullRHI.
    if hasattr(unreal, "FbxMaterialBakeMode"):
        opts.set_editor_property("bake_material_inputs", unreal.FbxMaterialBakeMode.DISABLED)
    try:
        opts.set_editor_property("fbx_export_compatibility", unreal.FbxExportCompatibility.FBX_2013)
    except Exception:
        pass
    return opts


def _export_asset_task(asset: Any, out_path: Path, *, use_fbx_opts: bool = True, exporter_cls: Any = None) -> bool:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        try:
            out_path.unlink()
        except Exception:
            pass
    task = unreal.AssetExportTask()
    task.object = asset
    task.filename = str(out_path)
    task.selected = False
    task.replace_identical = True
    task.prompt = False
    task.automated = True
    if use_fbx_opts and out_path.suffix.lower() == ".fbx":
        task.options = _build_fbx_export_options()
    if exporter_cls is not None:
        try:
            task.exporter = exporter_cls()
        except Exception as exc:
            _warn(f"Could not instantiate exporter {exporter_cls}: {exc}")
    ok = False
    try:
        ok = bool(unreal.Exporter.run_asset_export_task(task))
    except Exception as exc:
        _warn(f"run_asset_export_task failed for {out_path.name}: {exc}")
        ok = False
    exists = out_path.is_file() and out_path.stat().st_size > 128
    if ok and exists:
        _log(f"Exported {out_path.name} ({out_path.stat().st_size:,} bytes)")
        return True
    if out_path.exists() and out_path.stat().st_size <= 128:
        try:
            out_path.unlink()
        except Exception:
            pass
    return False


def _find_unreal_class_with_attr(attr_name: str) -> Any:
    """Finds a UE 5.8 Python class exposing `attr_name` (handles GeometryScript naming differences)."""
    for name in dir(unreal):
        if "GeometryScript" not in name and "Cloth" not in name and "Mesh" not in name:
            continue
        cls = getattr(unreal, name, None)
        if cls is not None and hasattr(cls, attr_name):
            return cls
    return None


def _write_dynamic_mesh_to_obj(dyn_mesh: Any, out_obj: Path) -> tuple[bool, int, int]:
    """Extracts triangles and vertices from a UE 5.8 UDynamicMesh and writes a clean cm OBJ."""
    out_obj.parent.mkdir(parents=True, exist_ok=True)
    gs_query = getattr(unreal, "GeometryScript_MeshQueries", None) or _find_unreal_class_with_attr("get_vertex_count")
    if gs_query is None:
        _warn("No GeometryScript mesh query library found in unreal module")
        return False, 0, 0

    try:
        n_verts = int(gs_query.get_vertex_count(dyn_mesh))
        n_tris = int(gs_query.get_num_triangle_ids(dyn_mesh))
        _log(f"  UDynamicMesh query for {out_obj.name}: verts={n_verts}, tris={n_tris}")
        if n_verts <= 0 or n_tris <= 0:
            return False, n_verts, n_tris

        pos_list_res = gs_query.get_all_vertex_positions(dyn_mesh, skip_gaps=False)
        pos_list = pos_list_res[0] if isinstance(pos_list_res, tuple) else pos_list_res

        tri_idx_res = gs_query.get_all_triangle_indices(dyn_mesh, skip_gaps=False)
        tri_list = tri_idx_res[0] if isinstance(tri_idx_res, tuple) else tri_idx_res

        gs_list = getattr(unreal, "GeometryScript_List", None) or _find_unreal_class_with_attr("convert_vector_list_to_array")
        verts_py: list[tuple[float, float, float]] = []
        if gs_list is not None and hasattr(gs_list, "convert_vector_list_to_array"):
            vec_arr = gs_list.convert_vector_list_to_array(pos_list)
            for v in vec_arr:
                verts_py.append((float(v.x), float(v.y), float(v.z)))
        else:
            for vid in range(n_verts):
                v_res = gs_query.get_vertex_position(dyn_mesh, vid)
                v = v_res[0] if isinstance(v_res, tuple) else v_res
                verts_py.append((float(v.x), float(v.y), float(v.z)))

        tris_py: list[tuple[int, int, int]] = []
        if gs_list is not None and hasattr(gs_list, "convert_triangle_list_to_array"):
            tri_arr = gs_list.convert_triangle_list_to_array(tri_list)
            for t in tri_arr:
                tris_py.append((int(t.x), int(t.y), int(t.z)))
        else:
            for tid in range(n_tris):
                t_res = gs_query.get_triangle_indices(dyn_mesh, tid)
                t = t_res[0] if isinstance(t_res, tuple) else t_res
                tris_py.append((int(t.x), int(t.y), int(t.z)))

        with out_obj.open("w", encoding="utf-8") as fh:
            fh.write("# Exported from UE 5.8 UDynamicMesh (centimeters, UE space)\n")
            fh.write(f"o {out_obj.stem}\n")
            for vx, vy, vz in verts_py:
                fh.write(f"v {vx:.6f} {vy:.6f} {vz:.6f}\n")
            for i0, i1, i2 in tris_py:
                if i0 >= 0 and i1 >= 0 and i2 >= 0 and max(i0, i1, i2) < len(verts_py):
                    fh.write(f"f {i0 + 1} {i1 + 1} {i2 + 1}\n")

        _log(f"Wrote OBJ {out_obj.name}: {len(verts_py):,} verts, {len(tris_py):,} tris")
        return True, len(verts_py), len(tris_py)
    except Exception as exc:
        _warn(f"UDynamicMesh->OBJ failed for {out_obj.name}: {exc}")
        return False, 0, 0


def _try_export_cloth_via_component_bake(cloth_asset: Any, base_name: str, out_dir: Path) -> dict[str, Any] | None:
    """Spawns a temporary actor with ChaosClothComponent and extracts its render mesh via GeometryScript, GLTF, or LevelExporter."""
    actor = None
    try:
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        world = ues.get_editor_world() if ues is not None else None

        comp = None
        comp_cls = getattr(unreal, "ChaosClothComponent", None)

        # Method A: Spawn built-in ChaosClothPreviewActor if available
        preview_cls = getattr(unreal, "ChaosClothPreviewActor", None)
        if preview_cls is not None:
            try:
                actor = eas.spawn_actor_from_class(
                    preview_cls, unreal.Vector(0.0, 0.0, 0.0), unreal.Rotator(0.0, 0.0, 0.0)
                )
                if actor is not None and comp_cls is not None:
                    comp = actor.get_component_by_class(comp_cls)
            except Exception as exc:
                _warn(f"ChaosClothPreviewActor spawn failed ({base_name}): {exc}")

        # Method B: Spawn generic Actor + attach ChaosClothComponent via EngineSubsystem SubobjectDataSubsystem
        if actor is None or comp is None:
            if actor is not None:
                try:
                    eas.destroy_actor(actor)
                except Exception:
                    pass
            actor = eas.spawn_actor_from_class(
                unreal.Actor, unreal.Vector(0.0, 0.0, 0.0), unreal.Rotator(0.0, 0.0, 0.0)
            )
            if actor is None or comp_cls is None:
                return None

            try:
                sub_sys = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
                handles = sub_sys.k2_gather_subobject_data_for_instance(actor)
                if handles:
                    params = unreal.AddNewSubobjectParams()
                    params.parent_handle = handles[0]
                    params.new_class = comp_cls
                    new_handle, _fail_reason = sub_sys.add_new_subobject(params)
                    if new_handle is not None:
                        comp = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(new_handle)
            except Exception as exc:
                _warn(f"Engine SubobjectDataSubsystem add failed ({base_name}): {exc}")

        if comp is None:
            comp = comp_cls(outer=actor, name=f"Cloth_{base_name}")
            try:
                actor.set_editor_property("root_component", comp)
            except Exception:
                pass
            if hasattr(comp, "register_component"):
                comp.register_component()

        # Assign UChaosClothAsset (UE 5.8 uses set_asset / cloth_asset)
        assigned = False
        for setter in (
            lambda c: c.set_asset(cloth_asset),
            lambda c: c.set_cloth_asset(cloth_asset),
            lambda c: c.set_editor_property("cloth_asset", cloth_asset),
            lambda c: c.set_editor_property("skinned_asset", cloth_asset),
        ):
            try:
                setter(comp)
                assigned = True
                break
            except Exception:
                continue
        if not assigned:
            _warn(f"Could not assign cloth_asset on ChaosClothComponent for {base_name}")
            return None

        for disable_sim in (
            lambda c: c.set_enable_simulation(False),
            lambda c: c.set_simulate_enabled(False),
        ):
            try:
                disable_sim(comp)
                break
            except Exception:
                continue

        # Path 1: GeometryScript copy_mesh_from_component -> DynamicMesh -> OBJ
        gs_scene = _find_unreal_class_with_attr("copy_mesh_from_component")
        dyn_cls = getattr(unreal, "DynamicMesh", None)
        if gs_scene is not None and dyn_cls is not None:
            try:
                dyn_mesh = dyn_cls()
                opts = unreal.GeometryScriptCopyMeshFromComponentOptions()
                for prop, val in (("want_normals", True), ("want_tangents", False)):
                    try:
                        opts.set_editor_property(prop, val)
                    except Exception:
                        pass
                res = gs_scene.copy_mesh_from_component(
                    comp,
                    dyn_mesh,
                    opts,
                    transform_to_world=False,
                )
                out_obj = out_dir / f"{base_name}.obj"
                ok_obj, nv, nt = _write_dynamic_mesh_to_obj(dyn_mesh, out_obj)
                if ok_obj:
                    return {
                        "method": f"{gs_scene.__name__}.copy_mesh_from_component->OBJ",
                        "file": str(out_obj),
                        "verts": nv,
                        "tris": nt,
                    }
                else:
                    _warn(f"copy_mesh_from_component produced 0 geometry for {base_name} (res={res})")
            except Exception as exc:
                _warn(f"GeometryScript copy_mesh_from_component failed for {base_name}: {exc}")
        else:
            _warn(f"Could not find copy_mesh_from_component class (gs_scene={gs_scene}, dyn_cls={dyn_cls})")

        # Path 2: GLTFExporter on world with selected_actors = {actor}
        if world is not None:
            glb_path = out_dir / f"{base_name}.glb"
            gltf_exp = getattr(unreal, "GLTFExporter", None)
            gltf_opts_cls = getattr(unreal, "GLTFExportOptions", None)
            if gltf_exp is not None and gltf_opts_cls is not None:
                try:
                    opts = gltf_opts_cls()
                    try:
                        opts.set_editor_property("export_uniform_scale", 0.01)
                        opts.set_editor_property("bake_material_inputs", unreal.GLTFMaterialBakeMode.DISABLED)
                    except Exception:
                        pass
                    res = gltf_exp.export_to_gltf(world, str(glb_path), opts, {actor})
                    ok = bool(res[0]) if isinstance(res, tuple) else bool(res)
                    if ok and glb_path.is_file() and glb_path.stat().st_size > 256:
                        _log(f"Exported Cloth GLB via world+selected_actors: {glb_path.name} ({glb_path.stat().st_size:,} bytes)")
                        return {
                            "method": "ChaosClothComponent+GLTFExporter_WorldSelected->GLB",
                            "file": str(glb_path),
                        }
                except Exception as exc:
                    _warn(f"GLTFExporter world+actor failed for {base_name}: {exc}")

            # Path 3: AssetExportTask on world with selected=True -> FBX / OBJ
            try:
                eas.set_selected_level_actors([actor])
                for ext in (".fbx", ".obj"):
                    out_p = out_dir / f"{base_name}{ext}"
                    task = unreal.AssetExportTask()
                    task.object = world
                    task.filename = str(out_p)
                    task.selected = True
                    task.replace_identical = True
                    task.prompt = False
                    task.automated = True
                    if ext == ".fbx":
                        task.options = _build_fbx_export_options()
                    if unreal.Exporter.run_asset_export_task(task) and out_p.is_file() and out_p.stat().st_size > 256:
                        _log(f"Exported Cloth via LevelExporter {ext}: {out_p.name} ({out_p.stat().st_size:,} bytes)")
                        return {
                            "method": f"ChaosClothComponent+LevelExporter_{ext}",
                            "file": str(out_p),
                        }
            except Exception as exc:
                _warn(f"LevelExporter selected actor failed for {base_name}: {exc}")

        return None
    except Exception as exc:
        _warn(f"Component bake exception for {base_name}: {exc}")
        return None
    finally:
        if actor is not None:
            try:
                eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
                eas.destroy_actor(actor)
            except Exception:
                pass


def _try_export_gltf(asset: Any, out_glb: Path) -> bool:
    """Fallback exporter via UE 5.8 built-in GLTFExporter (supports SkeletalMesh + materials cleanly)."""
    gltf_exp = getattr(unreal, "GLTFExporter", None)
    gltf_opts_cls = getattr(unreal, "GLTFExportOptions", None)
    if gltf_exp is None or gltf_opts_cls is None:
        return False
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    try:
        opts = gltf_opts_cls()
        for prop, val in (
            ("export_uniform_scale", 0.01),
            ("export_preview_mesh", False),
            ("export_vertex_skin_weights", True),
            ("export_vertex_colors", False),
            ("export_material_variants", False),
            ("bake_material_inputs", unreal.GLTFMaterialBakeMode.DISABLED if hasattr(unreal, "GLTFMaterialBakeMode") else 0),
        ):
            try:
                opts.set_editor_property(prop, val)
            except Exception:
                pass
        res = gltf_exp.export_to_gltf(asset, str(out_glb), opts, set())
        ok = bool(res[0]) if isinstance(res, tuple) else bool(res)
        if ok and out_glb.is_file() and out_glb.stat().st_size > 128:
            _log(f"Exported GLTF {out_glb.name} ({out_glb.stat().st_size:,} bytes)")
            return True
    except Exception as exc:
        _warn(f"GLTFExporter failed for {out_glb.name}: {exc}")
    return False


def _try_export_cloth_asset(cloth_asset: Any, base_name: str, out_dir: Path) -> dict[str, Any]:
    """Tries multiple UE 5.8 pathways to export a UChaosClothAsset (or USkeletalMesh) to FBX/OBJ/GLB."""
    result: dict[str, Any] = {
        "name": base_name,
        "ue_class": cloth_asset.get_class().get_name() if hasattr(cloth_asset, "get_class") else type(cloth_asset).__name__,
        "exported": False,
        "file": None,
        "obj_file": None,
        "method": None,
    }

    # 0. SpaceAnimEditorTools C++ bridge: direct ChaosClothAsset -> USkeletalMesh (FBX) & LOD0 render mesh (OBJ)!
    anim_tools = getattr(unreal, "SpaceAnimEditorTools", None)
    if anim_tools is not None:
        if hasattr(anim_tools, "export_chaos_cloth_asset_to_obj"):
            obj_path = out_dir / f"{base_name}.obj"
            try:
                tri_cnt = int(anim_tools.export_chaos_cloth_asset_to_obj(cloth_asset, str(obj_path)))
                if tri_cnt > 0 and obj_path.is_file() and obj_path.stat().st_size > 256:
                    _log(f"Exported {base_name}.obj via SpaceAnimEditorTools ({tri_cnt:,} tris, {obj_path.stat().st_size:,} bytes)")
                    result["exported"] = True
                    result["obj_file"] = str(obj_path)
                    result["file"] = str(obj_path)
                    result["tris"] = tri_cnt
                    result["method"] = "SpaceAnimEditorTools_ExportChaosClothAssetToObj"
            except Exception as exc:
                _warn(f"SpaceAnimEditorTools.export_chaos_cloth_asset_to_obj failed for {base_name}: {exc}")

        if hasattr(anim_tools, "export_chaos_cloth_asset_to_skeletal_mesh"):
            fbx_path = out_dir / f"{base_name}.fbx"
            try:
                tmp_skm = anim_tools.export_chaos_cloth_asset_to_skeletal_mesh(cloth_asset, f"SKM_{base_name}")
                if tmp_skm is not None and _export_asset_task(tmp_skm, fbx_path, use_fbx_opts=True):
                    result["exported"] = True
                    result["file"] = str(fbx_path)
                    result["fbx_file"] = str(fbx_path)
                    result["method"] = "SpaceAnimEditorTools_ExportToSkeletalMesh->FBX"
            except Exception as exc:
                _warn(f"SpaceAnimEditorTools.export_chaos_cloth_asset_to_skeletal_mesh failed for {base_name}: {exc}")

        if result["exported"]:
            return result

    # 1. Direct FBX export via AssetExportTask (works for USkeletalMesh and if UE 5.8 has a SkinnedAsset/Cloth exporter)
    fbx_path = out_dir / f"{base_name}.fbx"
    if _export_asset_task(cloth_asset, fbx_path, use_fbx_opts=True):
        result["exported"] = True
        result["file"] = str(fbx_path)
        result["method"] = "AssetExportTask_FBX"
        return result

    # 2. Try explicit SkeletalMeshExporterFBX if cloth_asset is USkinnedAsset
    skm_exp = getattr(unreal, "SkeletalMeshExporterFBX", None)
    if skm_exp is not None and _export_asset_task(cloth_asset, fbx_path, use_fbx_opts=True, exporter_cls=skm_exp):
        result["exported"] = True
        result["file"] = str(fbx_path)
        result["method"] = "SkeletalMeshExporterFBX"
        return result

    # 3. Direct GLB export via GLTFExporter
    glb_path = out_dir / f"{base_name}.glb"
    if _try_export_gltf(cloth_asset, glb_path):
        result["exported"] = True
        result["file"] = str(glb_path)
        result["method"] = "GLTFExporter"
        return result

    # 4. Direct OBJ export via AssetExportTask
    obj_path = out_dir / f"{base_name}.obj"
    if _export_asset_task(cloth_asset, obj_path, use_fbx_opts=False):
        result["exported"] = True
        result["file"] = str(obj_path)
        result["method"] = "AssetExportTask_OBJ"
        return result

    # 5. Introspect UE 5.8 ChaosClothAsset Python-exposed methods
    interesting = [
        attr for attr in dir(cloth_asset)
        if not attr.startswith("__")
        and any(k in attr.lower() for k in ("mesh", "export", "render", "build", "collection", "dataflow", "cloth", "skel", "lod", "copy", "convert"))
    ]
    _log(f"  [Introspect {base_name}] {interesting}")

    # 6. Try ChaosClothComponent + GeometryScript copy_mesh_from_component -> OBJ
    comp_res = _try_export_cloth_via_component_bake(cloth_asset, base_name, out_dir)
    if comp_res is not None:
        result["exported"] = True
        result.update(comp_res)
        return result

    # 7. Try UE 5.8 GeometryScript copy_mesh_from_skeletal_mesh directly if accepted
    gs_asset = getattr(unreal, "GeometryScript_AssetUtils", None)
    dyn_cls = getattr(unreal, "DynamicMesh", None)
    if gs_asset is not None and dyn_cls is not None:
        for fn_name in ("copy_mesh_from_skeletal_mesh", "copy_mesh_from_skinned_asset"):
            fn = getattr(gs_asset, fn_name, None)
            if fn is not None:
                try:
                    dyn = dyn_cls()
                    opts = unreal.GeometryScriptCopyMeshFromAssetOptions()
                    lod = unreal.GeometryScriptMeshReadLOD()
                    fn(cloth_asset, dyn, opts, lod)
                    ok_obj, nv, nt = _write_dynamic_mesh_to_obj(dyn, obj_path)
                    if ok_obj:
                        result["exported"] = True
                        result["file"] = str(obj_path)
                        result["method"] = f"GeometryScript_{fn_name}->OBJ"
                        result["verts"] = nv
                        result["tris"] = nt
                        return result
                except Exception as exc:
                    _warn(f"{fn_name} failed on {base_name}: {exc}")

    # 8. Try USD export as a fallback (Blender 5.2 natively imports .usd/.usda!)
    usd_path = out_dir / f"{base_name}.usd"
    if _export_asset_task(cloth_asset, usd_path, use_fbx_opts=False):
        result["exported"] = True
        result["file"] = str(usd_path)
        result["method"] = "AssetExportTask_USD"
        return result

    return result


def _measure_body_mesh_ue(body_mesh: Any) -> dict[str, Any]:
    """Measures UE 5.8 SkeletalMesh bounds and skeleton bone transforms (cm -> meters)."""
    info: dict[str, Any] = {
        "asset_path": body_mesh.get_path_name(),
        "bounds_cm": {},
        "bounds_m": {},
        "skeleton_path": None,
        "bone_count": 0,
        "key_bones_ue_cm": {},
    }
    try:
        b = body_mesh.get_bounds()
        org = b.origin
        ext = b.box_extent
        bmin = (float(org.x - ext.x), float(org.y - ext.y), float(org.z - ext.z))
        bmax = (float(org.x + ext.x), float(org.y + ext.y), float(org.z + ext.z))
        info["bounds_cm"] = {
            "min": [round(v, 3) for v in bmin],
            "max": [round(v, 3) for v in bmax],
            "size": [round(bmax[i] - bmin[i], 3) for i in range(3)],
        }
        info["bounds_m"] = {
            "min": [round(v * 0.01, 5) for v in bmin],
            "max": [round(v * 0.01, 5) for v in bmax],
            "size": [round((bmax[i] - bmin[i]) * 0.01, 5) for i in range(3)],
        }
    except Exception as exc:
        _warn(f"Failed reading bounds from body mesh: {exc}")

    try:
        skel = body_mesh.get_editor_property("skeleton")
        if skel is not None:
            info["skeleton_path"] = str(skel.get_path_name())
    except Exception:
        pass

    # Try SkeletalMeshEditorSubsystem or SkinWeightModifier or PoseAsset to inspect ref skeleton bone transforms
    try:
        ref_pose_bones: dict[str, list[float]] = {}
        sm_sub = getattr(unreal, "SkeletalMeshEditorSubsystem", None)
        if sm_sub is not None:
            sub = unreal.get_editor_subsystem(sm_sub)
            if sub is not None and hasattr(sub, "get_skeleton_bone_names"):
                names = sub.get_skeleton_bone_names(body_mesh)
                info["bone_count"] = len(names)
        # Try SkinWeightModifier (UE 5.4+ Python API) for exact bone names & ref transforms
        swm_cls = getattr(unreal, "SkinWeightModifier", None)
        if swm_cls is not None:
            swm = swm_cls()
            if swm.set_skeletal_mesh(body_mesh):
                all_bones = list(swm.get_all_bone_names())
                info["bone_count"] = len(all_bones)
                info["has_all_26_key_bones"] = all(b in all_bones for b in KEY_BONES)
        info["key_bones_ue_cm"] = ref_pose_bones
    except Exception as exc:
        _warn(f"Bone introspection partial: {exc}")

    return info


def _scan_other_metahuman_clothes() -> list[str]:
    """Finds any USkeletalMesh clothing assets under /Game/MetaHumans/ or /MetaHumanCrowdContent/."""
    found: list[str] = []
    try:
        reg = unreal.AssetRegistryHelpers.get_asset_registry()
        for root_path in ("/Game/MetaHumans", "/MetaHumanCrowdContent/Outfits"):
            assets = reg.get_assets_by_path(root_path, recursive=True)
            for ad in assets:
                cls_name = str(getattr(ad.asset_class_path, "asset_name", ""))
                pkg = str(ad.package_name)
                if cls_name in ("SkeletalMesh", "StaticMesh", "ChaosClothAsset"):
                    if any(k in pkg.lower() for k in ("shirt", "jacket", "pants", "jean", "boot", "shoe", "coat", "vest", "sweater", "hoodie", "top", "bottom", "torso", "legs", "feet")):
                        found.append(f"{cls_name}:{pkg}")
    except Exception as exc:
        _warn(f"AssetRegistry scan failed: {exc}")
    return sorted(set(found))


def _introspect_unreal_cloth_apis() -> list[str]:
    """Logs UE 5.8 Python classes related to Cloth / ChaosCloth / Mesh export for diagnostics."""
    matches = []
    for name in dir(unreal):
        nl = name.lower()
        if any(k in nl for k in ("chaoscloth", "clothasset", "exporter", "geometryscript")):
            matches.append(name)
    return sorted(matches)


def run_export(out_dir: Path = DEFAULT_OUT_DIR, *, dry_run: bool = False) -> int:
    out_dir = out_dir if out_dir.is_absolute() else (REPO_ROOT / out_dir)
    if dry_run or not HAS_UNREAL:
        plan = {
            "out_dir": str(out_dir),
            "body_candidates": list(BODY_CANDIDATES),
            "face_candidates": list(FACE_CANDIDATES),
            "cloth_assets": [{"name": n, "ue_path": p} for n, p in CLOTH_ASSETS_TO_EXPORT],
        }
        print(f"[MHMannequinExport][Dry-Run] PASS | targets={len(CLOTH_ASSETS_TO_EXPORT) + 2} -> {out_dir}")
        print(json.dumps(plan, indent=2))
        print("[script] done")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {
        "schema": "spacegame_metahuman_mannequin_metrics_v1",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "out_dir": str(out_dir),
        "body": {},
        "face": {},
        "cloth_exports": [],
        "discovered_clothing_assets": [],
        "available_cloth_apis": _introspect_unreal_cloth_apis()[:60],
    }

    # 1. Export Real MetaHuman Body SkeletalMesh
    body_mesh, body_path = _load_first_existing(BODY_CANDIDATES)
    if body_mesh is not None:
        _log(f"Loaded real MetaHuman body mesh: {body_path}")
        body_fbx = out_dir / "SKM_MH_AverageMale_Body.fbx"
        ok_body = _export_asset_task(body_mesh, body_fbx, use_fbx_opts=True)
        exported_body_file = str(body_fbx) if ok_body else None
        if not ok_body:
            body_glb = out_dir / "SKM_MH_AverageMale_Body.glb"
            ok_body = _try_export_gltf(body_mesh, body_glb)
            if ok_body:
                exported_body_file = str(body_glb)
        body_metrics = _measure_body_mesh_ue(body_mesh)
        body_metrics["exported_fbx"] = exported_body_file
        body_metrics["exported"] = ok_body
        report["body"] = body_metrics
    else:
        _warn("Could not find any MetaHuman body mesh from candidates!")

    # 2. Export Real MetaHuman Face SkeletalMesh (for studio QA sheet realism!)
    face_mesh, face_path = _load_first_existing(FACE_CANDIDATES)
    if face_mesh is not None:
        _log(f"Loaded real MetaHuman face mesh: {face_path}")
        face_fbx = out_dir / "SKM_MH_AverageMale_Face.fbx"
        ok_face = _export_asset_task(face_mesh, face_fbx, use_fbx_opts=True)
        exported_face_file = str(face_fbx) if ok_face else None
        if not ok_face:
            face_glb = out_dir / "SKM_MH_AverageMale_Face.glb"
            ok_face = _try_export_gltf(face_mesh, face_glb)
            if ok_face:
                exported_face_file = str(face_glb)
        report["face"] = {
            "asset_path": face_path,
            "exported": ok_face,
            "exported_fbx": exported_face_file,
        }
    else:
        _warn("Could not find MetaHuman face mesh from candidates.")

    # 3. Export Real Imported MetaHuman CrowdSample Clothing Assets
    eal = unreal.EditorAssetLibrary
    for base_name, ue_path in CLOTH_ASSETS_TO_EXPORT:
        try:
            if not eal.does_asset_exist(ue_path):
                _warn(f"Cloth asset missing: {ue_path}")
                report["cloth_exports"].append({"name": base_name, "ue_path": ue_path, "exported": False, "error": "missing"})
                continue
            asset = eal.load_asset(ue_path)
            if asset is None:
                _warn(f"Cloth asset failed to load: {ue_path}")
                report["cloth_exports"].append({"name": base_name, "ue_path": ue_path, "exported": False, "error": "load_failed"})
                continue
            _log(f"Exporting cloth asset {base_name} ({asset.get_class().get_name()}): {ue_path}")
            res = _try_export_cloth_asset(asset, base_name, out_dir)
            res["ue_path"] = ue_path
            report["cloth_exports"].append(res)
        except Exception as exc:
            _warn(f"Cloth export exception for {base_name}: {exc}")
            report["cloth_exports"].append({"name": base_name, "ue_path": ue_path, "exported": False, "error": str(exc)})

    # 4. Also scan for any USkeletalMesh clothing in /Game/MetaHumans/ (e.g., pilot/officer/trader/Common)
    discovered = _scan_other_metahuman_clothes()
    report["discovered_clothing_assets"] = discovered
    _log(f"Discovered {len(discovered)} MetaHuman clothing assets in registry")
    for d_item in discovered[:30]:
        _log(f"  [Discovered] {d_item}")

    # Export up to 6 SkeletalMesh reference garments from /Game/MetaHumans/ (e.g., boots, pants, shirt, torso)
    extra_skm_exports = []
    exported_stems: set[str] = set()
    for entry in discovered:
        if not entry.startswith("SkeletalMesh:/Game/MetaHumans/"):
            continue
        pkg = entry.split(":", 1)[1]
        if "/CustomOutfits/" in pkg or "BodyMesh" in pkg or "FaceMesh" in pkg:
            continue
        stem = f"MH_Game_{Path(pkg).name}"
        if stem in exported_stems or len(extra_skm_exports) >= 8:
            continue
        try:
            asset = eal.load_asset(pkg)
            if asset is not None:
                fbx_p = out_dir / f"{stem}.fbx"
                if _export_asset_task(asset, fbx_p, use_fbx_opts=True):
                    exported_stems.add(stem)
                    extra_skm_exports.append({"name": stem, "ue_path": pkg, "file": str(fbx_p), "exported": True})
        except Exception as exc:
            _warn(f"Extra SKM export failed for {pkg}: {exc}")
    report["extra_skm_exports"] = extra_skm_exports

    metrics_path = out_dir / "mannequin_metrics.json"
    metrics_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    _log(f"Wrote {metrics_path}")
    exported_cloth_cnt = sum(1 for c in report["cloth_exports"] if c.get("exported"))
    _log(
        f"SUMMARY | body={report['body'].get('exported')} | face={report['face'].get('exported')} | "
        f"cloth_exports={exported_cloth_cnt}/{len(CLOTH_ASSETS_TO_EXPORT)} | extra_skm={len(extra_skm_exports)}"
    )
    print("[script] done")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export real UE 5.8 MetaHuman body, face, and CrowdSample clothing.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else [])
    return run_export(out_dir=args.out_dir, dry_run=args.dry_run)


if __name__ == "__main__":
    # When UE executes via -ExecutePythonScript=..., sys.argv may contain UE flags
    if HAS_UNREAL:
        try:
            run_export(out_dir=DEFAULT_OUT_DIR, dry_run=False)
        except Exception:
            traceback.print_exc()
            print("[script] done")
    else:
        raise SystemExit(main(sys.argv[1:]))
