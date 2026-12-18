"""Install the plinths used only when Meridian NEXT loads its original props."""

from pathlib import Path
import argparse
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import import_kit, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import import_kit, validate_kit

KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_supports"
FOLDER = "/Game/Art/Modular/MeridianSupports"
NAME = "mn32_legacy_plinths"


def validate(source, inventory=None):
    parts = validate_kit(
        source, "meridian_supports.json", "meridian_supports_v1", FOLDER, NAME, {NAME}, inventory
    )
    (part,) = parts
    if part.get("collision_triangles") != 100 or part["triangles"] != 100 or part["moving"]:
        raise ValueError("Wrong legacy-bearing mesh")
    return parts


def run_editor(unreal):
    import_kit(unreal, validate(KIT), KIT, FOLDER, "mn-supports-v1", "MeridianSupports")


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=KIT)
        parser.add_argument("--materials", type=Path)
        args = parser.parse_args()
        names = (
            {Path(r.strip()).stem for r in args.materials.read_text().splitlines()} if args.materials else None
        )
        print("Checked", len(validate(args.source, names)), "legacy support mesh")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
