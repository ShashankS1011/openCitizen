"""Upper works of the retained foundry district."""

PREFIX = "ub49_shift_"
WORKERS = "indc_stepped_workers_block_96m"
EXHAUST = "indc_exhaust_spire_tower_240m"
RESIDENCES = ("loom", "kiln", "cistern")
STACKS = ("purge", "catalyst")


def extend(district, data, pieces, poses):
    from collections import Counter

    from ...urban_blocks import kit
    from .survey import select

    fitted, tests = select(data, district.jobs, poses, district.folders)
    accepted = [f for f in fitted if not f.blocked]
    parts = {f.part.name: f.part.body for f in accepted}
    folder = district.work / "meridian_works"
    if folder.resolve() == kit.DEST.resolve():
        raise ValueError("Build the shift houses in a staging area")
    for name, m in sorted(parts.items()):
        pieces.append(kit.export(m, name, folder, window_bays=m.mesh.bays))
    poses.extend([f.part.name, list(f.pose)] for f in accepted)
    print(
        "Foundry sky rooms",
        len(accepted),
        "of",
        len(fitted),
        "models",
        dict(Counter(f.part.name for f in accepted)),
        "checks",
        tests,
        "held",
        [(f.row, f.blocked) for f in fitted if f.blocked],
        flush=True,
    )
