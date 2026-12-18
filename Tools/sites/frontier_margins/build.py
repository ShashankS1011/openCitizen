"""Build opt-in, additive Frontier yard fittings. Run from the project root.

    python3 -m Tools.sites.frontier_margins.build
    python3 -m Tools.sites.frontier_margins.build --check

No engine, DCC or remote services required. All placement heights in metres.
"""

from __future__ import annotations

import argparse
from hashlib import sha1
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from Tools.sites.frontier_works import clearance
from Tools.sites.frontier_works.plan import PARENTS, ROOT, SOURCES, Yard
from . import decks, fittings, grade, lighting, wear
from .stock import FRONTIER, HALE, PALE, TIDE, exported, verify_parent

KIT = ROOT / "SourceAssets/generated/loc_kit/frontier_margins"
FOLDER = "/Game/Art/Modular/FrontierMargins"
DOC = "frontier_margins_manifest.json"
SCHEMA = "frontier_margins_v1"
PLAN = SOURCES / (SCHEMA + ".json")


def recipes(parents):
    """Yield a single module recipe, all poses and its registered light bank."""
    for site, key, centre in ((HALE, "tailings", (122.0, 0.0, 0.0)), (PALE, "fines", (-10.0, 60.0, 0.0))):
        yield site, key, [(*centre, 0.0)], grade.banks, (site == PALE, centre), ()
    yield HALE, "wheelhouse", [(122.0, 0.0, 0.0, 0.0)], wear.ice_traces, (), ()
    yield HALE, "sill", [(94.0, 0.0, 0.0, 0.0)], decks.sill, (), ()
    yield HALE, "feed", [(113.5, 18.0, 0.06, 0.0)], decks.feed, (), ()
    yield HALE, "transfer", [(130.0, 0.0, 0.06, 0.0)], decks.transfer, (), ()
    gate = [(127.0, 40.305, 0.426, 180.0), (137.0, 40.305, 0.426, 0.0)]
    yield HALE, "reflector", gate, decks.gate_beacon, (), ()

    def on(site, key, owner, fn, lamps, *args):
        return site, key, parents[site]["parts"]["fw01_" + owner], fn, args, tuple(lamps)

    yield on(HALE, "crossbeam", "siphon", fittings.crossbeam, lighting.arch_lamps())
    yield on(HALE, "porter", "bottles", fittings.porter, lighting.porter_lamp())
    yield on(PALE, "visor", "helm", fittings.visor, (*lighting.lock_lamps(), *lighting.inspection_lamps()))
    for high, owner in ((True, "lee"), (False, "trade")):
        yield on(TIDE, "collector" if high else "basin", owner, fittings.rain, lighting.rain_lamps(high), high)


def plan(kit, places, *, baked=None):
    verify_parent(places)
    parents = json.loads((places / "frontier_works_v1.json").read_bytes())["sites"]
    sites = {s: dict(parts={}, solid=[], materials={}, lights=[]) for s in PARENTS}
    manifest = {}
    for site, key, poses, builder, args, lamps in recipes(parents):
        tag = "fm01_" + key
        part = exported(tag, kit, builder, *args) if baked is None else baked[tag]
        if tag in manifest or part["id"] != tag:
            raise ValueError(f"Unexpected module {tag}")
        manifest[tag] = part
        doc = sites[site]
        doc["parts"][tag] = [list(p) for p in poses]
        doc["materials"][tag] = sorted(part["materials"])
        if part.get("collision_triangles"):
            doc["solid"].append(tag)
        for pose in poses:
            doc["lights"].extend(lamp.mount(tag, pose) for lamp in lamps)
    for doc in sites.values():
        doc["solid"].sort()
    records = dict(schema=SCHEMA, folder=FOLDER, parts=list(manifest.values()))
    receipt = dict(schema=SCHEMA, frontier_sha1=FRONTIER, sites=sites)
    return records, receipt


def encoded(data):
    return (json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def check(kit=KIT, target=PLAN, places=SOURCES):
    """A measured site test including the actual exported collision partners."""
    from Tools.unreal.import_frontier_margins import validate

    parts = validate(kit)
    _, expected = plan(kit, places, baked={p["id"]: p for p in parts})
    content = target.read_bytes()
    if content != encoded(expected):
        raise ValueError(f"Wrong placements or schedules in {target}")
    result = {}
    for site, data in expected["sites"].items():
        counts = clearance.check(Yard(site, places), data, kit)
        result[site] = dict(counts, lamps=len(data["lights"]), modules=len(data["parts"]))
    return sha1(content).hexdigest(), result


def build(kit=KIT, target=PLAN, places=SOURCES):
    # A bad fit, incomplete kit or stale source cannot replace a good receipt.
    if target.name != "frontier_margins_v1.json" or kit.name == "frontier_works":
        raise ValueError("Use a separate directory and a frontier_margins_v1.json receipt")
    verify_parent(places)
    kit.parent.mkdir(parents=True, exist_ok=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    with (
        TemporaryDirectory(dir=kit.parent, prefix="fm01-kit-") as temp,
        TemporaryDirectory(dir=target.parent, prefix="fm01-data-") as data,
    ):
        out = Path(temp)
        stamp = Path(data) / target.name
        records, receipt = plan(out, places)
        (out / DOC).write_bytes(encoded(records))
        stamp.write_bytes(encoded(receipt))
        result = check(out, stamp, places)
        kit.mkdir(parents=True, exist_ok=True)
        for glb in sorted(out.glob("fm01_*.glb")):
            glb.replace(kit / glb.name)
        (out / DOC).replace(kit / DOC)
        stamp.replace(target)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit", type=Path, default=KIT)
    cli.add_argument("--output", type=Path, default=PLAN)
    cli.add_argument("--places", type=Path, default=SOURCES)
    cli.add_argument("--check", action="store_true", help="Validate only, without generating assets")
    args = cli.parse_args()
    sig, rows = (check if args.check else build)(args.kit, args.output, args.places)
    for site, counts in rows.items():
        print(site, counts)
    print(f"Receipt {args.output} sha1={sig}")


if __name__ == "__main__":
    main()
