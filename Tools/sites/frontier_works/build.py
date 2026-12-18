"""Rebuild just the Frontier Works GLBs and their opt-in sidecar, or verify a delivery."""

from __future__ import annotations

import argparse
from hashlib import sha1
import json
from pathlib import Path

from Tools.unreal import import_frontier_works as importer
from . import clearance
from .plan import KIT, PLAN, ROOT, SCHEMA, SOURCES, generate, prepare


def validate(kit: Path, target: Path, places: Path, inventory=None):
    """Authenticate the geometry and compare every proposed placement to the approved reports."""
    parts = importer.validate(kit, inventory)
    sites = prepare(places)
    expected = {s.name: s.record(importer.SOLID) for s in sites}
    if json.loads(target.read_bytes()) != dict(schema=SCHEMA, sites=expected):
        raise ValueError("Outdated Frontier Works placement plan")
    emitted = {part["id"] for part in parts}
    if {k for site in sites for k in site.parts} != emitted:
        raise ValueError("Placement plan and module list disagree")
    fingerprint = sha1(target.read_bytes()).hexdigest()
    runtime = ROOT / "Source/SpaceGame/Private/SpaceFrontierWorks.cpp"
    if runtime.is_file() and f'Matches(Path, TEXT("{fingerprint}"))' not in runtime.read_text():
        raise ValueError(f"Review changed placement plan before updating runtime digest to {fingerprint}")
    return {s.name: clearance.check(s, expected[s.name], kit) for s in sites}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=KIT)
    parser.add_argument("--output", type=Path, default=PLAN)
    parser.add_argument("--places", type=Path, default=SOURCES)
    parser.add_argument("--check", action="store_true", help="Verify existing files without writing")
    args = parser.parse_args(argv)
    if not args.check:
        generate(args.kit, args.output, args.places)
    results = validate(args.kit, args.output, args.places)
    for name, stats in results.items():
        print(
            f"{name}  {stats['visual']} placements and {stats['solid']} physical instances, "
            f"{stats['visual_tris']:,} visual triangles and {stats['solid_tris']:,} collision triangles, "
            f"{stats['volumes']} clear volumes covering {stats['paths']} walks, "
            f"{stats['people']} NPC spots and {stats['pads']} landing pads"
        )
    print(f"Verified {args.output.name} SHA1 {sha1(args.output.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
