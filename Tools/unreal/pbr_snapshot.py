"""Local, immutable pre-change package copies for the shared PBR editor passes."""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from shutil import copy2


def package_files(content: Path, package: str):
    """Keep sidecars if present. Reject foreign mounts and paths outside Content."""
    if not re.fullmatch(r"/Game/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+", package):
        raise ValueError("Not a project package: " + package)
    root = content.resolve()
    asset = root / (package[6:] + ".uasset")
    if not asset.is_file():
        raise FileNotFoundError(asset)
    for suffix in (".uasset", ".uexp", ".ubulk", ".uptnl", ".m.ubulk"):
        source = asset.with_suffix(suffix)
        if not source.is_file():
            continue
        if source.resolve() != source:
            raise ValueError("Refusing linked package " + str(source))
        yield source


def digest(path: Path):
    hash_ = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hash_.update(chunk)
    return hash_.hexdigest()


def snapshot(content: Path, saved: Path, packages, label: str) -> Path:
    """Finish the entire backup and verify every copy before the first editor write."""
    unique = sorted(set(packages))
    if not unique or not re.fullmatch(r"[A-Za-z0-9_]+", label):
        raise ValueError("Empty package set or invalid snapshot name")
    sources = [s for package in unique for s in package_files(content, package)]
    name = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ") + "_" + label
    root = saved.resolve() / "PbrBackups" / name
    root.mkdir(exist_ok=False, parents=True)
    files = {}
    for source in sources:
        key = source.relative_to(content.resolve()).as_posix()
        dest = root / "Content" / key
        dest.parent.mkdir(exist_ok=True, parents=True)
        copy2(source, dest)
        files[key] = digest(source)
        if digest(dest) != files[key]:
            raise IOError("Backup mismatch for " + key)
    (root / "snapshot.json").write_text(json.dumps(
        {"packages": unique, "sha256": files}, indent=2), encoding="utf-8")
    return root


def editor_snapshot(ue, packages, label):
    content = Path(ue.Paths.project_content_dir())
    saved = Path(ue.Paths.project_saved_dir())
    root = snapshot(content, saved, packages, label)
    ue.log("[PBR] Before editing, verified backups at " + str(root))
    return root

