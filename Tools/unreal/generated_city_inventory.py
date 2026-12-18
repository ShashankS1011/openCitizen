"""Read-only verification of city kits produced outside the modular registry.

The editor writes Content/Data/ModularKits/*.json as an import side effect.
The source workstation can have the original GLBs and kit metadata without
those exported tables. Verify both sides of each pair and use the importer's
actual path and slot rules. This proves source coverage, never cooked presence.
"""
from __future__ import annotations

import json
from pathlib import Path
import struct

if __package__:
    from . import import_modular_kits as kits
else:
    import import_modular_kits as kits


def _mesh_slots(path: Path, *, visual: bool) -> set[str]:
    """Check indexed geometry and embedded visual slots without copying vertex data."""
    try:
        with path.open("rb") as stream:
            magic, version, length, n, tag = struct.unpack("<4sIII4s", stream.read(20))
            if (magic, version, tag) != (b"glTF", 2, b"JSON") or length != path.stat().st_size or n + 28 >= length:
                raise ValueError("invalid GLB header")
            doc = json.loads(stream.read(n))
            size, kind = struct.unpack("<I4s", stream.read(8))
            if kind != b"BIN\0" or size + n + 28 != length or not 0 < doc["buffers"][0]["byteLength"] <= size:
                raise ValueError("missing binary mesh data")

        slots = [m["name"] for m in doc.get("materials", [])] if visual else []
        used = set()
        primitives = [p for mesh in doc["meshes"] for p in mesh["primitives"]]
        if not primitives:
            raise ValueError("empty geometry")
        for p in primitives:
            pos = doc["accessors"][p["attributes"]["POSITION"]]
            indices = doc["accessors"][p["indices"]]
            if (p.get("mode", 4) != 4 or pos["type"] != "VEC3" or pos["count"] < 3
                    or indices["type"] != "SCALAR" or indices["count"] < 3 or indices["count"] % 3):
                raise ValueError("invalid triangle primitive")
            for accessor in (pos, indices):
                view = doc["bufferViews"][accessor["bufferView"]]
                if view["buffer"] != 0 or view["byteLength"] <= 0 or view.get("byteOffset", 0) + view["byteLength"] > size:
                    raise ValueError("mesh buffer out of range")
            if visual:
                used.add(p["material"])
        if visual and (not slots or not all(slots) or used != set(range(len(slots)))):
            raise ValueError("material slots disagree with geometry")
        return set(slots)
    except (OSError, struct.error, KeyError, IndexError, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid city mesh {path}: {exc}") from exc


def generated_city_rows(project: Path, *, include_next: bool):
    """Yield source paths and verified UE table rows. Never write or import assets."""
    candidates = [kits._load_meridian_seam_plazas_kit(project)]
    candidates.extend(kits._load_urban_kit(key, project) for key in kits._URBAN_KIT_ALIASES)
    if include_next:
        candidates.append(kits._load_meridian_next_chunks_kit(project))

    for kit in candidates:
        if kit is None:
            continue
        folder = Path(kit["source_dir"])
        manifest = folder / f"{kit['dir_name']}_manifest.json"
        meta = json.loads((project / manifest).read_text(encoding="utf-8"))
        if meta["ue_content_folder"] != kit["ue_content_folder"]:
            raise ValueError(f"Wrong UE package folder in {manifest}")
        source = {p["id"]: p for p in meta.get("modules") or meta["parts"]}
        table = kits.build_kit_ue_manifest(kit, project=project)
        if len(source) != len(table["rows"]):
            raise ValueError(f"Duplicate or dropped parts in {manifest}")
        for part, row in zip(kit["parts"], table["rows"], strict=True):
            pid = row["Name"]
            expected = source[pid].get("ue_static_mesh") or source[pid].get("ue_block_path")
            if expected and row["StaticMesh"] != expected:
                raise ValueError(f"Wrong package for {pid} in {manifest}")
            visual, collision = folder / f"{pid}.glb", folder / f"{pid}_c.glb"
            if (Path(part["visual_glb"]) != visual or not row["CollisionMesh"]
                    or Path(part["collision_glb"]) != collision):
                raise ValueError(f"Missing or mismatched GLB pair for {pid} in {manifest}")
            slots = _mesh_slots(project / visual, visual=True)
            _mesh_slots(project / collision, visual=False)
            if not slots.issubset(part["material_slots"]) or slots != set(row["MaterialSlotMappings"]):
                raise ValueError(f"Slot mismatch for {pid} in {manifest}")
            for slot in slots:
                path = kits.resolve_material_instance_path(slot, culture=kit["culture"], default_mi=kits.UNMAPPED_SENTINEL)
                if not path.startswith("/Game/Materials/") or path != row["MaterialSlotMappings"][slot]:
                    raise ValueError(f"Unresolved {pid} slot {slot} in {manifest}")
            yield str(manifest), row
