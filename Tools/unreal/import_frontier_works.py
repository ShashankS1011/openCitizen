"""Verify or install the three optional Frontier Works kits.

Dry run as a standalone Python script. The Unreal editor commandlet imports
only the FrontierWorks directory, using existing project materials.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import import_kit, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import import_kit, validate_kit

SOURCE = HERE.parents[1] / "SourceAssets/generated/loc_kit/frontier_works"
FOLDER = "/Game/Art/Modular/FrontierWorks"
DOC = "frontier_works_manifest.json"
SCHEMA = "frontier_works_v1"

# These are independent import-time checks. Keep the solids separate to prevent
# a truncated publish from pairing a delicate frame with an automatic hull.
SOLID = {
    "fw01_" + module
    for module in """
    aperture_track arcade booster bottles bus catwalk dish dock drip eaves fan
    gallery garden guide gull head helm hood keel leaf lee lily lock louvre
    permafrost pier prism radiator recovery reel register reservoir rib shear
    shield shutters sinter siphon skid spring still tidefoot trade trunks
    vortex winding liners saddle
    """.split()
}
DECORATIVE = {
    "fw01_" + module
    for module in """
    access approach basin berth boot bulrush capsule deicer dewar drill flash
    heating jacket promenade road tributary cowl vane sump gutter
    """.split()
}


def validate(directory, inventory=None):
    records = validate_kit(directory, DOC, SCHEMA, FOLDER, "fw01_[a-z_]+", SOLID | DECORATIVE, inventory)
    for p in records:
        key = p["id"]
        if key not in SOLID | DECORATIVE or p["glass"] or p["moving"]:
            raise ValueError(f"Unexpected Frontier Works fitting {key}")
        if bool(p.get("collision_triangles")) != (key in SOLID):
            raise ValueError(f"Wrong collision recipe for {key}")
        if not 1 <= len(p["materials"]) <= 10:
            raise ValueError(f"Slot budget exceeded for {key}")
    return records


def verify_installed(unreal, records):
    """Verify saved visuals, including a SourceStamp hit on a repeat import."""
    for p in records:
        key = "SM_" + p["id"]
        mesh = unreal.EditorAssetLibrary.load_asset(f"{FOLDER}/{key}")
        if not mesh or not mesh.get_editor_property("nanite_settings").get_editor_property("enabled"):
            raise RuntimeError(f"Missing Nanite mesh {key}")
        actual = sorted(
            s.get_editor_property("material_interface").get_name()
            for s in mesh.get_editor_property("static_materials")
        )
        if actual != sorted(p["materials"]):
            raise RuntimeError(f"Stale material assignment on {key}")
        if p["id"] in SOLID:
            col = mesh.get_editor_property("complex_collision_mesh")
            body = mesh.get_editor_property("body_setup")
            if not col or col.get_path_name() != f"{FOLDER}/{key}_c.{key}_c":
                raise RuntimeError(f"Missing collision partner for {key}")
            if (
                not body
                or body.get_editor_property("collision_trace_flag")
                != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
            ):
                raise RuntimeError(f"Wrong collision mode on {key}")
    unreal.log(f"[FrontierWorks] verified {len(records)} Nanite modules and {len(SOLID)} collision meshes")


def run_editor(unreal):
    records = validate(SOURCE)
    import_kit(unreal, records, SOURCE, FOLDER, "frontier-works-v1", "FrontierWorks")
    verify_installed(unreal, records)


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=SOURCE)
        parser.add_argument("--materials", type=Path, help="A list of target material assets, one per line")
        args = parser.parse_args()
        inventory = None
        if args.materials:
            inventory = {Path(s.strip()).stem for s in args.materials.read_text().splitlines()}
        parts = validate(args.source, inventory)
        print(
            f"Verified {len(parts)} visual meshes, {len(SOLID)} collision companions, "
            f"{sum(p['triangles'] for p in parts)} visual triangles and "
            f"{len({m for p in parts for m in p['materials']})} existing materials"
        )
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
