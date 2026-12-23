"""Validate or import original, planted street modules for Port Meridian.

Offline: python3 Tools/unreal/import_meridian_topiary.py --source ... [--hosts ...] [--nursery ...]
Editor: -ExecutePythonScript=.../Tools/unreal/import_meridian_topiary.py
Run after the original modular kits, Meridian Nursery and Meridian Bark.
Set MERIDIAN_TOPIARY_SOURCE to use an isolated input folder.
"""

from __future__ import annotations

import argparse
import json
import struct
import tempfile
import os
from pathlib import Path
import sys

if __package__:
    from . import meridian_topiary_receipt as receipt
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import meridian_topiary_receipt as receipt

HERE = Path(__file__).resolve().parent
SOURCE = Path(
    os.environ.get(
        "MERIDIAN_TOPIARY_SOURCE", HERE.parents[1] / "SourceAssets/generated/districts/meridian_topiary"
    )
)
VERSION = "meridian-topiary-2"
GLASS = "MK_studio_none_72_glass"
GLAZING = "/Game/Materials/PBR/Instances/MI_PBR_ArchGlass_CurtainWall"
# Copy the host's authored primitives, not an automatically fitted hull
# around the new leaves. The source of triangle queries remains unchanged.
BODY = ("agg_geom", "collision_trace_flag", "double_sided_geometry", "phys_material")


def required(lib, path):
    item = lib.load_asset(path)
    if not item or item.get_path_name().partition(".")[0] != path:
        raise RuntimeError("Missing prerequisite " + path)
    return item


def body(mesh):
    setup = mesh.get_editor_property("body_setup")
    if not setup:
        raise RuntimeError("Missing collision on " + mesh.get_path_name())
    return setup


def provider(mesh):
    # UE 5.8 resolves only one level of ComplexCollisionMesh.
    return mesh.get_editor_property("complex_collision_mesh") or mesh


def attach(target, original):
    if target == original:
        raise RuntimeError("Refusing to edit original " + original.get_path_name())
    target.set_editor_property("complex_collision_mesh", provider(original))
    src, dst = body(original), body(target)
    if src == dst:
        raise RuntimeError("Aliased collision body")
    for k in BODY:
        dst.set_editor_property(k, src.get_editor_property(k))


def civic_v1(original, row):
    # The first shipped bench predates the inset glass. Its 14 authored
    # slots still address the collision body and any component overrides.
    return (
        row["kind"] == "civic"
        and len(row["materials"]) == 15
        and row["materials"][5] == GLASS
        and len(original.get_editor_property("static_materials")) == 14
    )


def materials(original, row, mapping, leaf, bark, lib=None):
    host = receipt.KINDS[row["kind"]]
    names = row["materials"]
    by_name = {}
    if civic_v1(original, row):
        # Match every old primitive by name. Put the new section AFTER the
        # original ones so material 5 is still the emissive strip.
        order, slots = mapping(original, [n for n in names if n != GLASS])
        order = [*order, GLASS]
        by_name[GLASS] = required(lib, GLAZING)
    else:
        order, slots = mapping(original, names)
    for name, slot in zip(order, slots):
        material = slot.get_editor_property("material_interface")
        if not material or material.get_name() in ("DefaultMaterial", "WorldGridMaterial"):
            raise RuntimeError("Unassigned original finish " + host.id + "." + name)
        by_name[name] = material
    for i in host.crowns:
        by_name[names[i]] = leaf
    if host.wood is not None:
        by_name[names[host.wood]] = bark
    return order, by_name


def fit(mesh, original, mapping, row, plan):
    before, by_name = plan
    order, slots = mapping(mesh, row["materials"])
    # The original collision triangle indices and any slot overrides
    # at placement still refer to the original material order.
    if order != before:
        raise RuntimeError("Changed material order on " + row["id"])
    for k, slot in zip(order, slots):
        slot.set_editor_property("material_interface", by_name[k])
    mesh.set_editor_property("static_materials", slots)
    attach(mesh, original)


def source_bounds(ue, mesh):
    # get_bounding_box() reports extended render bounds on a reloaded
    # Nanite mesh. A simplified fallback may overshoot by tens of cm.
    # Compare actual asset vertices in the same local frame at LOD 0.
    dyn = ue.DynamicMesh()
    options = ue.GeometryScriptCopyMeshFromAssetOptions()
    lod = ue.GeometryScriptMeshReadLOD()
    _, result = ue.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(mesh, dyn, options, lod)
    if result != ue.GeometryScriptOutcomePins.SUCCESS:
        raise RuntimeError("Cannot inspect source vertices of " + mesh.get_path_name())
    return ue.GeometryScript_MeshQueries.get_mesh_bounding_box(dyn)


def verify(ue, mesh, original, editor, mapping, row, plan, *, bounds=None):
    name = row["id"]
    ns = mesh.get_editor_property("nanite_settings")
    if (
        not ns.get_editor_property("enabled")
        or ns.get_editor_property("position_precision") != 6
        or ns.get_editor_property("shape_preservation") != ue.NaniteShapePreservation.PRESERVE_AREA
    ):
        raise RuntimeError("Invalid Nanite settings on " + name)
    order, _ = mapping(mesh, row["materials"])
    before, by_name = plan
    if order != before or any(mesh.get_material(i) != by_name[k] for i, k in enumerate(order)):
        raise RuntimeError("Changed finishes on " + name)
    src, dst = body(original), body(mesh)
    if (
        provider(mesh) != provider(original)
        or any(src.get_editor_property(k) != dst.get_editor_property(k) for k in BODY[1:])
        or editor.get_simple_collision_count(original) != editor.get_simple_collision_count(mesh)
        or editor.get_convex_collision_count(original) != editor.get_convex_collision_count(mesh)
    ):
        raise RuntimeError("Changed collision on " + name)
    if bounds is None:
        a, b = original.get_bounding_box(), mesh.get_bounding_box()
    else:
        a, b = bounds, source_bounds(ue, mesh)
    if any(
        abs(getattr(x, k) - getattr(y, k)) > 0.1 for x, y in ((a.min, b.min), (a.max, b.max)) for k in "xyz"
    ):
        raise RuntimeError("Changed centimetre-scale pivot or bounds on " + name)


def ordered_file(path, folder, order):
    """Change only the GLB section table, never the signed mesh payload."""
    doc, payload = receipt.read(path)
    materials = {m["name"]: m for m in doc["materials"]}
    primitives = {
        doc["materials"][p["material"]]["name"]: p for p in doc["meshes"][0]["primitives"]
    }
    if set(order) != materials.keys() or set(order) != primitives.keys():
        raise RuntimeError("Unexpected section table on " + path.name)
    doc["materials"] = [materials[name] for name in order]
    doc["meshes"][0]["primitives"] = [dict(primitives[n], material=i) for i, n in enumerate(order)]
    raw = json.dumps(doc, separators=(",", ":")).encode()
    raw += b" " * (-len(raw) % 4)
    output = Path(folder) / path.name
    header = struct.pack("<4sIII4s", b"glTF", 2, 28 + len(raw) + len(payload), len(raw), b"JSON")
    output.write_bytes(header + raw + struct.pack("<I4s", len(payload), b"BIN\0") + bytes(payload))
    return output


def run_editor(ue, source=SOURCE):
    sys.path.insert(0, str(HERE))
    import import_modular_kits as mk
    from import_meridian_homes import mapping

    rows = receipt.validate(source)
    lib = ue.EditorAssetLibrary
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    leaf, bark = required(lib, receipt.LEAF), required(lib, receipt.BARK)
    plans, bounds = {}, {}
    for row in rows:
        if row["kind"] not in plans:
            original = required(lib, row["host"])
            body(original)
            bounds[row["kind"]] = source_bounds(ue, original)
            plans[row["kind"]] = (original, materials(original, row, mapping, leaf, bark, lib))
    for row in rows:
        host = receipt.KINDS[row["kind"]]
        original, plan = plans[row["kind"]]
        final = receipt.asset(host, row["variant"])
        folder = final.rsplit("/", 1)[0]
        stamp = (
            VERSION
            + "-"
            + receipt.digest(
                [
                    row["signature"],
                    str(lib.get_metadata_tag(original, "SourceStamp")),
                    provider(original).get_path_name(),
                    [plan[1][k].get_path_name() for k in plan[0]],
                ]
            )
        )
        if mk._is_up_to_date([final], stamp):
            verify(ue, required(lib, final), original, editor, mapping, row, plan, bounds=bounds[row["kind"]])
            continue
        if not lib.does_directory_exist(folder):
            lib.make_directory(folder)
        path = source / (row["id"] + ".glb")
        with tempfile.TemporaryDirectory(prefix="MeridianTopiary_") as staging:
            if civic_v1(original, row):
                path = ordered_file(path, staging, plan[0])
            mesh = mk._import_glb_static_mesh(path, receipt.FOLDER + "/_Import", final)
        fit(mesh, original, mapping, row, plan)
        ns = mesh.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", True)
        ns.set_editor_property("position_precision", 6)
        ns.set_editor_property("shape_preservation", ue.NaniteShapePreservation.PRESERVE_AREA)
        ns.set_editor_property("fallback_target", ue.NaniteFallbackTarget.PERCENT_TRIANGLES)
        ns.set_editor_property("fallback_percent_triangles", 0.54)
        editor.set_nanite_settings(mesh, ns, True)
        verify(ue, mesh, original, editor, mapping, row, plan, bounds=bounds[row["kind"]])
        lib.set_metadata_tag(mesh, "SourceStamp", stamp)
        if not lib.save_asset(final, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + final)
        ue.log("[MeridianTopiary] saved " + final + " collision=" + provider(original).get_path_name())
    ue.log(f"[MeridianTopiary] verified {len(rows)}/{len(rows)}")


def main():
    try:
        import unreal
    except ModuleNotFoundError:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("--source", type=Path, default=SOURCE)
        cli.add_argument("--hosts", type=Path)
        cli.add_argument("--nursery", type=Path)
        args = cli.parse_args()
        rows = receipt.validate(args.source, args.hosts, args.nursery)
        print(f"Verified {len(rows)} grafts on {len(receipt.KINDS)} hosts")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
