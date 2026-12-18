"""Publish the fractured cliff survey with the existing eight bedrock package names.

Run outside UE to verify the sources and both signatures. In UE the old
editor importer still owns the material, Nanite settings and walkable hull.
No project package is changed until all existing ownership stamps have been
checked and the previous packages copied to Saved/PbrBackups.
"""

from __future__ import annotations

from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import import_bedrock as prior  # noqa: E402

SOURCE = prior.INPUT.with_name("bedrock_fractures")
REVISION = "bedrock-fractures-v2-"
TAG = "SourceStamp"


def validate(source=SOURCE, previous=prior.INPUT):
    doc = json.loads((source / "manifest.json").read_text())
    source_index = (previous / "manifest.json").read_bytes()
    index = json.loads(source_index)
    if (
        source.resolve() == previous.resolve()
        or prior.REVISION != "bedrock-v1-"
        or index.get("recipe")
        or index.get("step") != 0.435
        or doc.get("recipe") != "fracture_v2"
        or doc.get("step") != 0.4
        or doc.get("crease_degrees") != 33
        or doc.get("prior_manifest_sha256") != sha256(source_index).hexdigest()
    ):
        raise ValueError("Expected the matched original and fractured bedrock manifests")
    originals = {p["name"]: p for p in prior.validate(previous)}
    records = prior.validate(source)
    for r in records:
        old = originals[r["name"]]
        if (
            r["original"] != old["original"]
            or r["previous"] != old["sha256"]
            or r["sha256"] == old["sha256"]
            or r["vertices"] > r["render_vertices"]
            or r["euler"] > 2
            or r["euler"] % 2
        ):
            raise ValueError("Unexpected predecessor, unchanged or invalid geometry for " + r["name"])
    return records


def path(row):
    return prior.TARGET + "/SM_" + row["name"]


def pending(ue, records):
    """Refuse unowned meshes. Re-entry after a partial import is safe."""
    assets = ue.EditorAssetLibrary
    changed = []
    for r in records:
        package = path(r)
        if not assets.does_asset_exist(package):
            continue
        mesh = assets.load_asset(package)
        if not isinstance(mesh, ue.StaticMesh):
            raise ValueError("Expected a static mesh at " + package)
        stamp = assets.get_metadata_tag(mesh, TAG)
        if stamp == REVISION + r["sha256"]:
            continue
        if stamp != prior.REVISION + r["previous"]:
            raise ValueError("Refusing to replace unrecognised mesh or source revision at " + package)
        changed.append(package)
    return changed


def install(ue, records):
    from pbr_snapshot import editor_snapshot

    previous = pending(ue, records)
    if previous:
        editor_snapshot(ue, previous, "bedrock_fractures_v2")
    # Give the existing importer an isolated source and stamp. Leave its
    # public module untouched for the normal v1 workflow in this session.
    spec = importlib.util.spec_from_file_location("_bedrock_fracture_backend", prior.__file__)
    backend = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(backend)
    backend.INPUT = SOURCE
    backend.REVISION = REVISION
    backend.install(ue, records)
    assets = ue.EditorAssetLibrary
    for r in records:
        mesh = assets.load_asset(path(r))
        if not mesh or assets.get_metadata_tag(mesh, TAG) != REVISION + r["sha256"]:
            raise RuntimeError("Missing fractured mesh stamp at " + path(r))
    ue.log(f"[bedrock-fractures] Verified {len(records)} packages using {SOURCE}")


if __name__ == "__main__":
    records = validate()
    try:
        import unreal
    except ImportError:
        print(
            f"Verified both revisions of {len(records)} bedrock meshes with {sum(r['triangles'] for r in records):,} new triangles"
        )
    else:
        install(unreal, records)
