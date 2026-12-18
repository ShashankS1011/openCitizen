"""Validate the Meridian NEXT harbour exports or import the fixed Nanite pairs."""

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import import_kit, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import import_kit, validate_kit

KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_harbour"
FOLDER = "/Game/Art/Modular/MeridianHarbour"
NAMES = {
    "hp38_" + k
    for k in (
        "steps",
        "wing",
        "tide",
        "davit",
        "hoist",
        "canal",
        "braces",
        "return",
        "keys",
        "crest",
        "forebay",
        "seagate",
        "littoral",
        "shelf",
    )
}


def validate(source, inventory=None):
    parts = validate_kit(
        source, "meridian_harbour.json", "meridian_harbour_v1", FOLDER, r"hp38_[a-z]+", NAMES, inventory
    )
    if len(parts) != len(NAMES) or any(
        p["moving"] or p["glass"] or not p.get("collision_triangles") for p in parts
    ):
        raise ValueError("Expected only paired fixed harbour assets")
    return parts


def run_editor(ue):
    # Small garden foliage is reused from the earlier court import.
    for plant in ("iris", "rush", "cascade"):
        path = "/Game/Art/Modular/MeridianCivic/SM_cp36_plant_" + plant
        if not ue.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError("Import Meridian Civic first. Missing " + path)
    import_kit(ue, validate(KIT), KIT, FOLDER, "mn-harbour-v1", "MeridianHarbour")


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=KIT)
        parser.add_argument("--materials", type=Path)
        args = parser.parse_args()
        palette = (
            None if not args.materials else {Path(v.strip()).stem for v in args.materials.read_text().splitlines()}
        )
        parts = validate(args.source, palette)
        print(f"Validated {len(parts)} harbour pairs and {sum(p['triangles'] for p in parts)} visual triangles")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
