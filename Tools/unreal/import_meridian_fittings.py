"""Import the opt-in Meridian NEXT fittings, or validate the export without Unreal."""

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import import_kit, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import import_kit, validate_kit

KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_fittings"
FOLDER = "/Game/Art/Modular/MeridianFittings"
NAMES = {"ft01_arch_lamp", "ft01_boulevard_lamp", "ft01_signal_lamp", "ft01_promenade_lamp"}


def validate(source, inventory=None):
    parts = validate_kit(
        source, "meridian_fittings.json", "meridian_fittings_v1", FOLDER, r"ft01_[a-z]+_lamp", NAMES, inventory
    )
    if len(parts) != len(NAMES) or any(p["moving"] or not p.get("collision_triangles") for p in parts):
        raise ValueError("Expected four fixed street fittings with collision companions")
    return parts


def run_editor(unreal):
    import_kit(unreal, validate(KIT), KIT, FOLDER, "mn-fittings-v1", "MeridianFittings")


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
        print("Checked", len(parts), "visual and", len(parts), "physical lamp meshes")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
