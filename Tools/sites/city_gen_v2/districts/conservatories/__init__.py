"""High botanical gardens on the retained lift cores.

One ordinary Works placement carries its own steel, glazing and greenery.
Reuse the host pose exactly. No new business, entrance, ground or light.
"""

from . import galleries
from ...urban_blocks import kit

PREFIX = "ub49_gardenhouse_"


def model(style):
    m = kit.studio()
    galleries.shape(m, style)
    return m


def extend(district, data, records, poses):
    from .survey import select

    fits, checks = select(data, district.jobs, poses, district.folders)
    approved = [f for f in fits if not f.blocked]
    parts = {f.part.name: f.part.body for f in approved}
    folder = district.work / "meridian_works"
    if folder.resolve() == kit.DEST.resolve():
        raise ValueError("Build the galleries in a staging area")
    for key, body in sorted(parts.items()):
        records.append(kit.export(body, key, folder))
    poses.extend([f.part.name, list(f.pose)] for f in approved)
    print(
        "Botanical gardens",
        len(approved),
        "of",
        len(fits),
        "models",
        len(parts),
        "checks",
        checks,
        flush=True,
    )
