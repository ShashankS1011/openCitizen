"""Export three independent sample runs with the normal Meridian Works exporter."""

from pathlib import Path
import argparse
import json

from ....unreal.import_orbital_decks import validate_kit
from ..urban_blocks import kit
from ..urban_blocks.fabrication import studio
from . import build, plan, DETAILS

MANIFEST = "pergola_examples.json"
SCHEMA = "pergola_study_v1"


def sample_runs(detail="standard"):
    # A quay with a view, a curved planted court and a much narrower right-handed street.
    yield plan(
        [(-9.35, 0.0), (-0.62, 0.0), (7.28, -4.4)], width=5.2, family="sail", seed=8, detail=detail
    )
    yield plan(
        [(-9.6, -2.52), (-4.3, -0.38), (0.0, 0.05), (4.21, -0.55), (8.81, -2.82)],
        width=4.8,
        family="reed",
        seed=3,
        planted=True,
        detail=detail,
    )
    yield plan(
        [(9.0, -0.35), (2.21, -0.35), (-8.55, 0.71)],
        width=3.75,
        family="prism",
        seed=5,
        side=-1,
        detail=detail,
    )


def export(directory, detail="standard"):
    """Write an independently verifiable study, leaving placement to the caller."""
    directory = Path(directory)
    directory.mkdir(exist_ok=True, parents=True)
    parts = []
    runs = {}
    for p in sample_runs(detail):
        model = studio()
        build(model, p)
        key = "ub49_pergola_" + p.family
        parts.append(kit.export(model, key, directory))
        runs[key] = dict(
            family=p.family,
            seed=p.seed,
            side=p.side,
            width=p.width,
            detail=p.detail,
            planted=p.planted,
            bays=p.bays,
            xy=list(p.line.coords),
            walk=list(p.walk.coords),
            seats=p.seats,
            bounds=p.bounds,
        )
    study = dict(schema=SCHEMA, folder=kit.FOLDER, parts=parts, runs=runs)
    (directory / MANIFEST).write_text(json.dumps(study, indent=2) + "\n")
    validate_kit(directory, MANIFEST, SCHEMA, kit.FOLDER, r"ub49_pergola_[a-z]+", set(runs))
    return study


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, required=True, help="Separate scratch directory for GLBs"
    )
    parser.add_argument("--detail", choices=DETAILS, default="standard")
    args = parser.parse_args()
    study = export(args.output, args.detail)
    for part in study["parts"]:
        name = part["id"]
        print(
            name,
            study["runs"][name]["bays"],
            "bays",
            part["triangles"],
            "visible",
            part["collision_triangles"],
            "collision",
            part["signature"][:12],
        )


if __name__ == "__main__":
    main()
