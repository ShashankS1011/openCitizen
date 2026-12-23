"""Refit the public streets of a completed terrace survey before district assembly.

    python3 -B -m Tools.sites.city_gen_v2.quarters.street_courses WORK OUT

OUT must be new. Use its meridian_paving/ and finished/ together. All existing
terrace models are copied byte for byte. The stamped input survey is immutable.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace

from .....unreal.import_meridian_paving import validate
from .. import finish, survey, wards
from . import build


def stage(work: Path, out: Path):
    if out.exists() or out.is_symlink():
        raise ValueError("Stage street courses into a fresh folder")
    parent = finish.source().read_bytes()
    base = (work / finish.LAYOUT.name).read_bytes()
    old = work / "meridian_paving"
    layout = work / "finished" / finish.LAYOUT.name
    validate(old, layout)
    doc = finish.read(old / finish.MANIFEST)
    prior = json.loads(base)
    finish.attach(prior, doc)
    if (
        doc["layout"] != hashlib.sha256(base).hexdigest()
        or (work / finish.STAMP.name).read_text() != finish.header(parent, base)
        or layout.read_bytes() != finish.packed(prior)
        or (work / "finished" / finish.STAMP.name).read_text() != finish.header(parent, layout.read_bytes())
    ):
        raise ValueError("Stale paving survey or modified finished layout")

    world = finish.read(survey.GEOMETRY)
    blocks, shapes = survey.terraces(world)
    site = SimpleNamespace(world=world, blocks=blocks, poly=shapes)
    book = wards.describe(site)
    plan = json.loads(base)
    if plan["wards"] != wards.document(site, book):
        raise ValueError("Survey wards have changed")
    # Re-fitting an already finished plan must not duplicate street geometry.
    terrace = [p for p in doc["parts"] if p["blocks"]]
    if any(not p["blocks"] and not p.get("streets") for p in doc["parts"]):
        raise ValueError("Unrecognised empty terrace sector")

    out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        staged = Path(folder) / "survey"
        target = staged / old.name
        target.mkdir(parents=True)
        streets = build(site, book, target, first=max(100, len(terrace)), active=plan.get("sections", ()))
        for p in terrace:
            name = p["id"] + ".glb"
            shutil.copy2(old / name, target / name)
        doc["parts"] = terrace + streets
        (target / finish.MANIFEST).write_bytes(finish.packed(doc))
        finish.attach(plan, doc)
        raw = finish.packed(plan)
        signed = staged / "finished"
        signed.mkdir()
        (signed / layout.name).write_bytes(raw)
        (signed / finish.STAMP.name).write_text(finish.header(parent, raw))
        validate(target, signed / layout.name)
        if parent != finish.source().read_bytes():
            raise ValueError("Base city changed during street refit")
        staged.rename(out)
    return streets


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    parts = stage(args.work, args.out)
    print(len(parts), "street sectors,", sum(row["triangles"] for row in parts), "visual triangles")
