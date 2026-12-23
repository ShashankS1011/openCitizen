"""Build and validate the shared tower shells against their actual imported geometry."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path

from .....unreal import import_meridian_podia as receiver
from ...quarters.publish import packed
from ...urban_blocks import kit
from . import banks, coffers, piers, survey, transfer


def build(path):
    key = path.stem
    if sha256(path.read_bytes()).hexdigest() != receiver.SOURCES[key]:
        raise ValueError("Provide the original high-detail tower survey for "+key)
    m = kit.studio()
    m.mesh.bays = []
    from . import aspire, ziggurat
    if key == aspire.KEY:
        aspire.build(m, path)
        return m
    if key == ziggurat.shaft.HOST:
        ziggurat.build(m, path)
        return m
    r = survey.HOSTS[key]
    survey.shaft(m, path, r)
    piers.foundation(m, r)
    transfer.midriff(m, r)
    piers.sides(m, r)
    banks.structure(m, r)
    coffers.undercroft(m, r)
    return m


def generate(work):
    dest = Path(work)/receiver.SOURCE.name
    if dest.resolve() == receiver.SOURCE.resolve() or dest.is_symlink():
        raise ValueError("Build tower replacements in a private staging folder")
    dest.mkdir(exist_ok=True, parents=True)
    parts = []
    for key, digest in sorted(receiver.SOURCES.items()):
        path = receiver.SOURCE.parent/"meridian_survey"/(key+".glb")
        mesh = build(path)
        if key in survey.HOSTS:
            from ..crowns import joints
            joints.section(mesh, survey.HOSTS[key].tag)
        part = kit.export(mesh, key, dest, window_bays=mesh.mesh.bays)
        part.update(survey=digest, path=receiver.package(key)+".SM_"+key, windows=len(mesh.mesh.bays))
        parts.append(part)
    (dest/receiver.MANIFEST).write_bytes(packed(dict(schema=receiver.SCHEMA, folder=receiver.FOLDER, parts=parts)))
    receiver.check(dest)
    return dest


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    folder = generate(parser.parse_args().work)
    for row in receiver.check(folder):
        print(row["id"], row["triangles"], row["collision_triangles"], row["windows"])

