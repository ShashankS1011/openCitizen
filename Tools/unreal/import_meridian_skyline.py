"""Validate or install only the opt-in Meridian NEXT tower kit."""

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import import_kit, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import import_kit, validate_kit

KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_skyline"
FOLDER = "/Game/Art/Modular/MeridianSkyline"
FORMS = ("exchange", "gnomon", "lens", "tern", "leeward", "trade", "shoal", "lagoon", "headland", "crescent")
NAMES = {f"mn35_{name}_tower" for name in FORMS}


def validate(source, inventory=None):
    parts = validate_kit(
        source, "meridian_skyline.json", "meridian_skyline_v1", FOLDER, r"mn35_[a-z]+_tower", NAMES, inventory
    )
    if len(parts) != len(NAMES) or any(p["moving"] or p["glass"] or not p.get("collision_triangles") for p in parts):
        raise ValueError("Expected all ten opaque static towers and their collision companions")
    return parts


def run_editor(unreal):
    import_kit(unreal, validate(KIT), KIT, FOLDER, "mn-skyline-v1", "MeridianSkyline")


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=KIT)
        parser.add_argument("--materials", type=Path)
        args = parser.parse_args()
        inventory = None
        if args.materials:
            inventory = {Path(v.strip()).stem for v in args.materials.read_text().splitlines()}
        parts = validate(args.source, inventory)
        print("Checked", len(parts), "visual and", len(parts), "physical tower meshes")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
