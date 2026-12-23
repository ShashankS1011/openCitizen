"""Check source meshes used to reproduce the ordinary Meridian street survey.

Most visual meshes are already pinned in survey_v37.json. The extra list
covers the collision proxies and later base exports used for the district
cook. These digests identify GLB inputs, not Unreal's cooked mesh data.
--needed writes relative source paths for rsync --files-from. It never
overwrites the installed library. Put recovered GLBs in a separate folder.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from ..quarters import renewal, survey


def folders(overrides=()):
    """Earlier street exports live apart from the current art library."""
    base = survey.ASSETS / "districts" / "meridian_survey"
    return tuple(dict.fromkeys(p.resolve() for p in (base,*overrides) if p != base or base.is_dir()))


def check(sources):
    errors = sorted(mismatches(survey.files(*sources), expected()))
    if errors:
        path, issue = errors[0]
        raise ValueError(f"{len(errors)} mismatched survey sources ({path} {issue}). "
                         "Run python3 -m Tools.sites.city_gen_v2.districts.references --help")


def expected():
    base = renewal.CATALOGUE.read_bytes()
    record = json.loads(Path(__file__).with_name("reference_sources.json").read_bytes())
    if hashlib.sha256(base).hexdigest() != record["base"]:
        raise ValueError("The Meridian source survey changed. Check the district mesh inventory.")
    meshes = {key: (Path(item["path"]),item["sha256"]) for key,item in json.loads(base).items()}
    for key,digest in record["sources"].items():
        path,_ = meshes[key.removesuffix("_c")]
        meshes[key] = path.with_name(key+".glb"),digest
    return meshes


def mismatches(files, meshes):
    for key,(path,digest) in meshes.items():
        actual = files.get(key)
        if actual is None or not actual.is_file():
            yield path,"missing"
        elif survey.digest(actual) != digest:
            yield path,"different"
        # A new proxy changes the collision used by the walker even when
        # the corresponding visible mesh remains byte-identical.
        if not key.endswith("_c") and key+"_c" not in meshes and key+"_c" in files:
            yield path.with_name(key+"_c.glb"),"unexpected proxy"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", action="append", type=Path, default=[])
    parser.add_argument("--needed", type=Path)
    args = parser.parse_args()
    for folder in args.folder:
        if not folder.is_dir():
            parser.error(f"Missing source folder {folder}")
    meshes = expected()
    failures = sorted(mismatches(survey.files(*folders(args.folder)),meshes))
    if args.needed:
        paths = [path.as_posix() for path,reason in failures if reason!="unexpected proxy"]
        args.needed.write_text("".join(path+"\n" for path in paths))
    for path,reason in failures:
        print(reason,path)
    print(f"{len(meshes)} district inputs checked, {len(failures)} differences")
    return int(bool(failures))


if __name__=="__main__":
    raise SystemExit(main())
