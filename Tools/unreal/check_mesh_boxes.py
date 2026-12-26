"""The last job of an import: every static mesh that was written since a given moment is loaded again and its box is looked at. One bad box stops the build.

  check_mesh_boxes.py SINCE [report.json]     SINCE: a file; every mesh in Content that is newer is looked at

A mesh is drawn, streamed and culled by its box. One that is "not a number" or endless makes a building vanish or never be left out, and nothing says so.
So for each mesh:
  finite, and not without size;
  no bounds extension, unless the mesh had one before (ALLOWED);
  the corner points of the model it came from lie inside, to within 1 cm. Where they do not, or where there is no model, the points the editor holds
  for the mesh decide: an importer may have turned or scaled the model. If those cannot be read either, the mesh is named, but nothing is stopped.
It is NOT asked to be as small as the model. The engine puts the box of a Nanite mesh round the clusters of all its levels, the simplified ones too, and
those reach out of the mesh by up to a third of its size (seen on meshes nobody touched). More than that is reported, not refused.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import import_mended as im  # noqa: E402

unreal, PROJECT = im.unreal, im.imk.PROJECT
NEAR = 1.  # centimetres
ALLOWED: tuple[str, ...] = ()
UNREAD = ""        # the first reason why points could not be read


def fault(low, high, wider, model) -> str:
    """What is wrong with a box, or nothing. wider: the extension in both directions, six numbers. model: from .. to in x, y and z (y may be mirrored), or None."""
    numbers = (*low, *high)
    if not all(math.isfinite(v) for v in (*numbers, *wider)):
        return "its box is not finite"
    if max(abs(v) for v in numbers) > 1e7:
        return f"its box reaches {max(abs(v) for v in numbers):.3g} cm"
    size = [b-a for a, b in zip(low, high)]
    if min(size) < 0. or sorted(size)[1] <= 0.:       # (a flat sheet has one side without size, a line two)
        return "its box has no size"
    if any(abs(v) > .001 for v in wider):
        return f"it carries a bounds extension of up to {max(abs(v) for v in wider):.4g} cm"
    if model:
        out = min(max(max(p-a, b-q) for (a, b), p, q in zip((model[0], sorted(m*v for v in model[1]), model[2]), low, high)) for m in (1., -1.))
        if out > NEAR:
            return f"corners of its model stand {out:.1f} cm outside its box"
    return ""


def own_points(mesh) -> list[tuple[float, float]] | None:
    """From .. to of the points the editor holds for the full mesh, in x, y and z."""
    try:
        told = mesh.get_static_mesh_description(0)
        count = told.get_vertex_count()
        low, high, found, i = [math.inf]*3, [-math.inf]*3, 0, 0
        while found < count and i < 2*count+1000:      # (numbers of taken-out points are left free)
            mark = unreal.VertexID()
            mark.set_editor_property("id_value", i)
            i += 1
            if not told.is_vertex_valid(mark):
                continue
            found += 1
            v = told.get_vertex_position(mark)
            for k, value in enumerate((v.x, v.y, v.z)):
                low[k], high[k] = min(low[k], value), max(high[k], value)
        return list(zip(low, high)) if found == count and count else None
    except Exception as problem:  # noqa: BLE001
        global UNREAD
        UNREAD = UNREAD or f"{type(problem).__name__}: {problem}"
        return None


def room(low, high, model) -> float:
    """How much wider than the model, as a share of the model's diagonal."""
    return max((q-p)-(b-a) for (a, b), p, q in zip(model, low, high))/max(sum((b-a)**2 for a, b in model)**.5, 1e-3)


def written_since(moment: float) -> list[str]:
    found = []
    for path in (PROJECT/"Content").rglob("*.uasset"):
        if path.stat().st_mtime > moment:
            found.append("/Game/"+path.relative_to(PROJECT/"Content").with_suffix("").as_posix())
    return sorted(found)


def source(mesh) -> Path | None:
    data = mesh.get_editor_property("asset_import_data")
    name = data.get_first_filename() if data else ""
    path = Path(name) if name else None
    return path if path and path.suffix.lower() == ".glb" and path.exists() else None


def main() -> None:
    moment = Path(sys.argv[1]).stat().st_mtime
    began, bad, wide, blind, seen = time.time(), [], [], [], []
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    for name in written_since(moment):
        about = registry.get_asset_by_object_path(name+"."+name.rsplit("/", 1)[1])
        if about.is_valid() and str(about.asset_class_path.asset_name) != "StaticMesh":
            continue
        mesh = unreal.EditorAssetLibrary.load_asset(name)
        if mesh and not isinstance(mesh, unreal.StaticMesh):
            continue
        if not mesh:
            bad.append((name, "cannot be loaded"))
            continue
        low, high = im.edges(mesh)
        wider = []
        for side in ("positive_bounds_extension", "negative_bounds_extension"):
            v = mesh.get_editor_property(side)
            wider += [float(v.x), float(v.y), float(v.z)]
        try:
            glb = source(mesh)
            model = im.corners(glb) if glb else None
        except Exception:  # noqa: BLE001
            model = None
        wider_than_allowed = [0.]*6 if name in ALLOWED else wider
        wrong = fault(low, high, wider_than_allowed, None)
        if not wrong and (not model or fault(low, high, wider_than_allowed, model)):
            model = own_points(mesh)
            wrong = fault(low, high, wider_than_allowed, model)
        row = {"asset": name, "low": low, "high": high, "extension": wider, "model": model, "fault": wrong,
               "nanite_triangles": str(about.get_tag_value("NaniteTriangles") or ""), "paints": len(mesh.get_editor_property("static_materials"))}
        seen.append(row)
        if wrong:
            bad.append((name, wrong))
        elif not model:
            blind.append(name)
        elif room(low, high, model) > .5:
            wide.append((name, room(low, high, model)))
        mesh = None
        if len(seen) % 25 == 0:
            unreal.SystemLibrary.collect_garbage()
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(seen, indent=0, default=str), encoding="utf-8")
    for name, share in wide:
        unreal.log_warning(f"[boxes] {name}: the box is wider than the model by {share:.2f} of its diagonal")
    for name, wrong in bad:
        unreal.log_error(f"[boxes] {name}: {wrong}")
    unreal.log(f"[boxes] {len(seen)} meshes looked at in {time.time()-began:.0f} s, {len(bad)} bad, {len(wide)} very wide, {len(blind)} not compared with any points")
    if blind:
        unreal.log_warning(f"[boxes] NOT COMPARED ({UNREAD or 'no points'}): {', '.join(blind[:40])}")
    if bad:
        raise RuntimeError(f"{len(bad)} meshes with a bad box, nothing may be built with them: {', '.join(n for n, _ in bad[:8])}")
    if not seen:
        raise RuntimeError("no mesh was looked at: is SINCE right?")


if __name__ == "__main__":
    main()
